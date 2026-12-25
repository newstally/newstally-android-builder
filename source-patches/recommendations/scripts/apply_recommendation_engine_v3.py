#!/usr/bin/env python3
from __future__ import annotations
import pathlib, shutil, sys

SOURCE = pathlib.Path(sys.argv[1]).resolve()
BUILDER = pathlib.Path(sys.argv[2]).resolve()
PATCH = BUILDER / "source-patches" / "recommendations"

def read(rel: str) -> str:
    p = SOURCE / rel
    if not p.is_file(): raise RuntimeError("Missing source file: " + rel)
    return p.read_text(encoding="utf-8")

def write(rel: str, text: str) -> None:
    p = SOURCE / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")

def once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1: raise RuntimeError(f"{label}: expected 1 anchor, found {count}")
    return text.replace(old, new, 1)

def copy_backend() -> None:
    staged = PATCH / "workers" / "newstally-api"
    target = SOURCE / "workers" / "newstally-api"
    shutil.copy2(staged / "recommendations.js", target / "recommendations.js")
    migrations = target / "migrations"
    migrations.mkdir(parents=True, exist_ok=True)
    shutil.copy2(staged / "migrations" / "0009_personalized_recommendations.sql",
                 migrations / "0009_personalized_recommendations.sql")

def patch_repository() -> None:
    rel = "native-android/app/src/main/java/in/newstally/app/data/NewsTallyRepository.kt"
    t = read(rel)
    t = once(
        t,
        '"SHORT_VIEW", "SHORT_SWIPE", "SHORT_OPEN_ARTICLE", "SHORT_SHARE", "SHORT_BOOKMARK", "SHORT_NOT_INTERESTED"',
        '"SHORT_VIEW", "SHORT_SWIPE", "SHORT_OPEN_ARTICLE", "SHORT_READ", "SHORT_SHARE", "SHORT_BOOKMARK", "SHORT_NOT_INTERESTED"',
        "NTquick event allow-list SHORT_READ",
    )
    write(rel, t)

def patch_worker() -> None:
    rel = "workers/newstally-api/recommendations.js"
    t = read(rel)
    t = once(t, "    case 'SHORT_OPEN_ARTICLE': return 1.7;",
             "    case 'SHORT_OPEN_ARTICLE': return 1.7;\n    case 'SHORT_READ': return 2.2;",
             "SHORT_READ weight")
    t = once(
        t,
        "'SHORT_IMPRESSION', 'SHORT_VIEW', 'SHORT_SWIPE', 'SHORT_OPEN_ARTICLE',\n    'SHORT_SHARE'",
        "'SHORT_IMPRESSION', 'SHORT_VIEW', 'SHORT_SWIPE', 'SHORT_OPEN_ARTICLE', 'SHORT_READ',\n    'SHORT_SHARE'",
        "SHORT_READ server event allow-list",
    )
    write(rel, t)

def patch_article_reader() -> None:
    rel = "native-android/app/src/main/java/in/newstally/app/ui/NewsTallyApp.kt"
    t = read(rel)
    t = once(
        t,
        "                        AppTab.ARTICLE -> ArticleScreen(\n"
        "                            context = activity.applicationContext,\n"
        "                            repository = repository,\n"
        "                            selected = selectedArticle,",
        "                        AppTab.ARTICLE -> ArticleScreen(\n"
        "                            context = activity.applicationContext,\n"
        "                            repository = repository,\n"
        "                            recommendationSurface = if (articleOrigin == AppTab.SHORTS) \"NTQUICK\" else \"FOR_YOU\",\n"
        "                            selected = selectedArticle,",
        "pass reader recommendation surface",
    )
    t = once(
        t,
        "private fun ArticleScreen(\n"
        "    context: Context,\n"
        "    repository: NewsTallyRepository,\n"
        "    selected: NewsArticle?,",
        "private fun ArticleScreen(\n"
        "    context: Context,\n"
        "    repository: NewsTallyRepository,\n"
        "    recommendationSurface: String,\n"
        "    selected: NewsArticle?,",
        "article reader recommendation surface parameter",
    )
    t = once(
        t,
        "    var readMetricSent by remember(selected?.id) { mutableStateOf(false) }\n",
        "    var readMetricSent by remember(selected?.id) { mutableStateOf(false) }\n"
        "    var recommendationReadSent by remember(selected?.id) { mutableStateOf(false) }\n",
        "real read event guard state",
    )
    dwell = """    LaunchedEffect(article?.id, recommendationSurface, loading) {
        val item = article ?: return@LaunchedEffect
        if (loading || recommendationReadSent || item.isLiveNews) return@LaunchedEffect
        delay(10_000L)
        if (article?.id == item.id && !loading && !recommendationReadSent) {
            val type = if (recommendationSurface == "NTQUICK") "SHORT_READ" else "ARTICLE_READ"
            repository.recordRecommendationEvent(recommendationSurface, item.id, type)
            recommendationReadSent = true
        }
    }

"""
    t = once(
        t,
        "    fun canonicalUrl(item: NewsArticle): String =\n",
        dwell + "    fun canonicalUrl(item: NewsArticle): String =\n",
        "10 second meaningful reader dwell",
    )
    t = once(
        t,
        '    fun shareStory(item: NewsArticle) {\n'
        '        scope.launch { repository.trackArticleMetric("share", item) }',
        '    fun shareStory(item: NewsArticle) {\n'
        '        scope.launch {\n'
        '            repository.trackArticleMetric("share", item)\n'
        '            val eventType = if (recommendationSurface == "NTQUICK") "SHORT_SHARE" else "ARTICLE_SHARE"\n'
        '            repository.recordRecommendationEvent(recommendationSurface, item.id, eventType)\n'
        '        }',
        "full article share recommendation signal",
    )
    t = once(
        t,
        '                                    onClick = { scope.launch { isSaved = NativeSettingsStore.toggleSaved(context, articleItem) } },',
        '                                    onClick = {\n'
        '                                        scope.launch {\n'
        '                                            isSaved = NativeSettingsStore.toggleSaved(context, articleItem)\n'
        '                                            if (isSaved) {\n'
        '                                                val eventType = if (recommendationSurface == "NTQUICK") "SHORT_BOOKMARK" else "ARTICLE_BOOKMARK"\n'
        '                                                repository.recordRecommendationEvent(recommendationSurface, articleItem.id, eventType)\n'
        '                                            }\n'
        '                                        }\n'
        '                                    },',
        "full article bookmark recommendation signal",
    )
    write(rel, t)

def main() -> None:
    if not SOURCE.is_dir(): raise RuntimeError("Private source checkout missing")
    copy_backend()
    patch_worker()
    patch_repository()
    patch_article_reader()
    print("Added 10-second meaningful reader signals and source-aware share/bookmark events.")
    print("No D1 migration, Cloudflare deploy, APK build/sign/publish, commit or push was done by this script.")

if __name__ == "__main__":
    main()
