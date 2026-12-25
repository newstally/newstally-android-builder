#!/usr/bin/env python3
from __future__ import annotations
import pathlib, shutil, sys

SOURCE = pathlib.Path(sys.argv[1]).resolve()
BUILDER = pathlib.Path(sys.argv[2]).resolve()
PATCH = BUILDER / "source-patches" / "recommendations"

def read(rel: str) -> str:
    p = SOURCE / rel
    if not p.is_file():
        raise RuntimeError(f"Required file missing: {rel}")
    return p.read_text(encoding="utf-8")

def write(rel: str, value: str) -> None:
    p = SOURCE / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(value, encoding="utf-8")

def once(text: str, old: str, new: str, label: str) -> str:
    n = text.count(old)
    if n != 1:
        raise RuntimeError(f"{label}: expected 1 anchor, found {n}")
    return text.replace(old, new, 1)

def add_import(text: str, value: str) -> str:
    if value in text:
        return text
    lines = text.splitlines()
    i = next((i for i, line in enumerate(lines) if line.startswith("package ")), -1)
    if i < 0:
        raise RuntimeError("Kotlin package declaration missing")
    i += 1
    while i < len(lines) and not lines[i].strip():
        i += 1
    lines.insert(i, value)
    return "\n".join(lines) + ("\n" if text.endswith("\n") else "")

def patch_backend() -> None:
    staged = PATCH / "workers" / "newstally-api"
    if not (staged / "recommendations.js").is_file():
        raise RuntimeError("Staged recommendations.js missing")
    if not (staged / "migrations" / "0009_personalized_recommendations.sql").is_file():
        raise RuntimeError("Staged D1 migration missing")
    target = SOURCE / "workers" / "newstally-api"
    shutil.copy2(staged / "recommendations.js", target / "recommendations.js")
    migrations = target / "migrations"
    migrations.mkdir(parents=True, exist_ok=True)
    shutil.copy2(staged / "migrations" / "0009_personalized_recommendations.sql",
                 migrations / "0009_personalized_recommendations.sql")

def patch_repository() -> None:
    rel = "native-android/app/src/main/java/in/newstally/app/data/NewsTallyRepository.kt"
    t = read(rel)
    t = once(t, "if (queuedCount >= 5) flushRecommendationEvents(force = false)",
             "if (queuedCount >= 10) flushRecommendationEvents(force = false)",
             "event batch threshold")
    t = once(
        t,
        '        surface: String, action: String, interestKey: String = "", contentId: String = "",\n    ) {',
        '        surface: String, action: String, interestKey: String = "", contentId: String = "",\n'
        '        interestType: String = "category",\n'
        '    ) {',
        "interestType argument",
    )
    t = once(t, '.put("interestType", "category")',
             '.put("interestType", interestType.lowercase())',
             "interest type request binding")
    write(rel, t)

def patch_for_you_screen() -> None:
    rel = "native-android/app/src/main/java/in/newstally/app/ui/NativeForYouScreen.kt"
    t = read(rel)
    t = once(
        t,
        "    onArticleImpression: (NewsArticle) -> Unit = {},\n) {",
        "    onArticleImpression: (NewsArticle) -> Unit = {},\n"
        "    onFollowTopic: (String) -> Unit = {},\n) {",
        "dynamic topic follow callback",
    )
    t = once(
        t,
        "                        trendingTopics.forEach { topic ->\n"
        "                            AssistChip(\n"
        "                                onClick = onEditInterests,",
        "                        trendingTopics.forEach { topic ->\n"
        "                            AssistChip(\n"
        "                                onClick = { onFollowTopic(topic.topic) },",
        "discovered topic follow action",
    )
    write(rel, t)

def patch_home() -> None:
    rel = "native-android/app/src/main/java/in/newstally/app/ui/NewsTallyApp.kt"
    t = read(rel)
    old = """    fun lessLikeThis(categoryName: String) {
        val next = readerPreferences.copy(hiddenCategories = readerPreferences.hiddenCategories + categoryName)
        updateReaderPreferences(next)
    }"""
    new = """    fun lessLikeThis(categoryName: String) {
        val next = readerPreferences.copy(hiddenCategories = readerPreferences.hiddenCategories + categoryName)
        updateReaderPreferences(next)
        scope.launch {
            runCatching {
                repository.updateRecommendationPreference(
                    surface = "FOR_YOU",
                    action = "mute_interest",
                    interestKey = categoryName,
                    interestType = "category",
                )
            }
        }
    }"""
    t = once(t, old, new, "For You mute sync")
    old_call = """                onArticleImpression = { article ->
                    scope.launch { repository.recordRecommendationEvent("FOR_YOU", article.id, "ARTICLE_IMPRESSION") }
                },
                hasMore = hasMore,"""
    new_call = """                onArticleImpression = { article ->
                    scope.launch { repository.recordRecommendationEvent("FOR_YOU", article.id, "ARTICLE_IMPRESSION") }
                },
                onFollowTopic = { topic ->
                    scope.launch {
                        runCatching {
                            repository.updateRecommendationPreference(
                                surface = "FOR_YOU",
                                action = "follow",
                                interestKey = topic,
                                interestType = "topic",
                            )
                        }
                    }
                },
                hasMore = hasMore,"""
    t = once(t, old_call, new_call, "For You follow discovered topic")
    t = once(
        t,
        "                        AppTab.TOPICS -> NativeTopicPreferencesScreen(activity.applicationContext) {",
        "                        AppTab.TOPICS -> NativeTopicPreferencesScreen(activity.applicationContext, repository) {",
        "Manage Interests repository wiring",
    )
    write(rel, t)

def patch_short_news() -> None:
    rel = "native-android/app/src/main/java/in/newstally/app/ui/NativeDiscoveryScreens.kt"
    t = add_import(read(rel), "import androidx.compose.material.icons.filled.Close")
    t = once(
        t,
        '                if (dwellMs >= 1_000L) repository.recordRecommendationEvent("NTQUICK", story.id, "SHORT_VIEW", dwellMs)\n'
        '                repository.recordRecommendationEvent("NTQUICK", story.id, "SHORT_SWIPE", dwellMs)\n'
        '                runCatching { repository.flushRecommendationEvents(force = true) }',
        '                if (dwellMs >= 1_000L) repository.recordRecommendationEvent("NTQUICK", story.id, "SHORT_VIEW", dwellMs)\n'
        '                repository.recordRecommendationEvent("NTQUICK", story.id, "SHORT_SWIPE", dwellMs)',
        "remove per-swipe event flush",
    )
    t = once(
        t,
        '                        onShare = {\n'
        '                            scope.launch { repository.recordRecommendationEvent("NTQUICK", story.id, "SHORT_SHARE") }',
        '                        onNotInterested = {\n'
        '                            scope.launch {\n'
        '                                runCatching {\n'
        '                                    repository.updateRecommendationPreference(\n'
        '                                        surface = "NTQUICK", action = "not_interested", contentId = story.id,\n'
        '                                    )\n'
        '                                }\n'
        '                            }\n'
        '                        },\n'
        '                        onShare = {\n'
        '                            scope.launch { repository.recordRecommendationEvent("NTQUICK", story.id, "SHORT_SHARE") }',
        "NTquick not interested action",
    )
    t = once(
        t,
        '    onOpen: () -> Unit,\n'
        '    onSave: () -> Unit,\n'
        '    onShare: () -> Unit,\n) {',
        '    onOpen: () -> Unit,\n'
        '    onSave: () -> Unit,\n'
        '    onShare: () -> Unit,\n'
        '    onNotInterested: () -> Unit = {},\n) {',
        "NTquick card feedback parameter",
    )
    t = once(
        t,
        '            Spacer(Modifier.weight(1f))\n'
        '            IconButton(onClick = onShare, modifier = Modifier.size(44.dp)) {',
        '            Spacer(Modifier.weight(1f))\n'
        '            IconButton(onClick = onNotInterested, modifier = Modifier.size(40.dp)) {\n'
        '                Icon(Icons.Default.Close, contentDescription = "Not interested in this short news",\n'
        '                    tint = MaterialTheme.colorScheme.onSurfaceVariant, modifier = Modifier.size(19.dp))\n'
        '            }\n'
        '            IconButton(onClick = onShare, modifier = Modifier.size(44.dp)) {',
        "NTquick feedback control",
    )
    write(rel, t)

def patch_topic_settings() -> None:
    rel = "native-android/app/src/main/java/in/newstally/app/ui/NativeDiscoveryScreens.kt"
    t = read(rel)
    t = once(
        t,
        "fun NativeTopicPreferencesScreen(\n"
        "    context: Context,\n"
        "    onDone: () -> Unit,\n"
        ") {",
        "fun NativeTopicPreferencesScreen(\n"
        "    context: Context,\n"
        "    repository: NewsTallyRepository? = null,\n"
        "    onDone: () -> Unit,\n"
        ") {",
        "topic screen repository parameter",
    )
    tick = chr(96)
    old_reset = (
        '            TextButton(\n'
        '                enabled = !saving,\n'
        '                onClick = {\n'
        '                    preferences = ' + tick + 'in' + tick + '.newstally.app.settings.NativeReaderPreferences(setupCompleted = true)\n'
        '                    save(preferences)\n'
        '                },\n'
        '                modifier = Modifier.fillMaxWidth(),\n'
        '            ) { NTText("Reset all personalisation") }'
    )
    new_reset = (
        '            TextButton(\n'
        '                enabled = !saving,\n'
        '                onClick = {\n'
        '                    preferences = ' + tick + 'in' + tick + '.newstally.app.settings.NativeReaderPreferences(setupCompleted = true)\n'
        '                    save(preferences)\n'
        '                    scope.launch { runCatching { repository?.updateRecommendationPreference("FOR_YOU", "reset") } }\n'
        '                },\n'
        '                modifier = Modifier.fillMaxWidth(),\n'
        '            ) { NTText("Reset all personalisation") }\n'
        '            TextButton(\n'
        '                enabled = !saving,\n'
        '                onClick = { scope.launch { runCatching { repository?.updateRecommendationPreference("NTQUICK", "reset") } } },\n'
        '                modifier = Modifier.fillMaxWidth(),\n'
        '            ) { NTText("Reset NTquick recommendations") }'
    )
    t = once(t, old_reset, new_reset, "independent recommendation reset controls")
    write(rel, t)

def main() -> None:
    if not SOURCE.is_dir():
        raise RuntimeError("Private source checkout is missing")
    patch_backend()
    patch_repository()
    patch_for_you_screen()
    patch_home()
    patch_short_news()
    patch_topic_settings()
    print("Applied balanced recommendation pool, explicit/entity interest learning, batch events, and user controls.")
    print("No D1 migration, Cloudflare deploy, APK build, signing or release was performed.")

if __name__ == "__main__":
    main()
