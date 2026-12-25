#!/usr/bin/env python3
from __future__ import annotations
import pathlib, shutil, sys

SOURCE = pathlib.Path(sys.argv[1]).resolve()
BUILDER = pathlib.Path(sys.argv[2]).resolve()
PATCH = BUILDER / "source-patches" / "recommendations"

def read(rel):
    p = SOURCE / rel
    if not p.is_file():
        raise RuntimeError("Missing source file: " + rel)
    return p.read_text(encoding="utf-8")

def write(rel, text):
    p = SOURCE / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")

def replace_once(text, old, new, label):
    count = text.count(old)
    if count != 1:
        raise RuntimeError(label + ": expected one exact anchor, found " + str(count))
    return text.replace(old, new, 1)

def add_import(text, value):
    if value in text:
        return text
    lines = text.splitlines()
    idx = next((i for i, line in enumerate(lines) if line.startswith("package ")), -1)
    if idx < 0:
        raise RuntimeError("Kotlin package declaration missing")
    idx += 1
    while idx < len(lines) and not lines[idx].strip():
        idx += 1
    lines.insert(idx, value)
    return "\n".join(lines) + ("\n" if text.endswith("\n") else "")

def patch_worker():
    rel = "workers/newstally-api/worker.js"
    t = read(rel)
    imp = 'import { isRecommendationRequest, isRecommendationWrite, handleRecommendationRequest, cleanupRecommendationEvents } from "./recommendations.js";'
    if imp not in t:
        t = imp + "\n" + t
    t = replace_once(t, '"access-control-allow-headers": "Content-Type, Accept",',
                     '"access-control-allow-headers": "Content-Type, Accept, Authorization",', "Worker CORS")
    t = replace_once(t, '    const isPublicRead = request.method === "GET" || request.method === "HEAD";',
                     '    const isRecommendationWriteRequest = isRecommendationWrite(request);\n    const isPublicRead = request.method === "GET" || request.method === "HEAD";',
                     "recommendation write classifier")
    t = replace_once(t,
        "    if (isAnalyticsWrite || isPublicRead) {\n      const limiter = isAnalyticsWrite ? env.ANALYTICS_WRITE_LIMITER : env.PUBLIC_API_LIMITER;",
        "    if (isAnalyticsWrite || isRecommendationWriteRequest || isPublicRead) {\n"
        "      const limiter = (isAnalyticsWrite || isRecommendationWriteRequest)\n"
        "        ? env.ANALYTICS_WRITE_LIMITER\n        : env.PUBLIC_API_LIMITER;",
        "recommendation rate limiting")
    t = replace_once(t,
        "      if (isAnalyticsWrite) {\n        return await handleAnalyticsEvents(env, request);\n      }\n      if (isRecommendationRequest(request)) {\n        return await handleRecommendationRequest(request, env);\n      }\n      if (request.method !== \"GET\" && request.method !== \"HEAD\") {",
        "      if (isAnalyticsWrite) {\n        return await handleAnalyticsEvents(env, request);\n      }\n"
        "      if (isRecommendationRequest(request)) {\n        return await handleRecommendationRequest(request, env);\n      }\n"
        "      if (request.method !== 'GET' && request.method !== 'HEAD') {",
        "recommendation routes")
    t = replace_once(t,
        '      routes: ["/feed", "/archive?year=", "/article/:id", "/hashtag/:tag", "/search?q=", "/analytics/event", "/analytics/trending"],',
        '      routes: ["/feed", "/archive?year=", "/article/:id", "/hashtag/:tag", "/search?q=", "/analytics/event", "/analytics/trending", "/recommendations/feed", "/recommendations/events", "/recommendations/preferences"],',
        "routes description")
    t = replace_once(t, "    ctx.waitUntil(refreshTrendingSnapshots(env));",
        "    ctx.waitUntil(refreshTrendingSnapshots(env));\n"
        "    ctx.waitUntil(cleanupRecommendationEvents(env).catch((error) => {\n"
        "      console.warn('[newstally-api] recommendation cleanup failed', error?.message || 'unknown error');\n"
        "    }));",
        "hourly event cleanup")
    write(rel, t)

    source_backend = PATCH / "workers" / "newstally-api"
    if not (source_backend / "recommendations.js").is_file():
        raise RuntimeError("Staged recommendations.js missing")
    if not (source_backend / "migrations" / "0009_personalized_recommendations.sql").is_file():
        raise RuntimeError("Staged recommendation migration missing")
    shutil.copy2(source_backend / "recommendations.js", SOURCE / "workers/newstally-api/recommendations.js")
    migration_dir = SOURCE / "workers/newstally-api/migrations"
    migration_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source_backend / "migrations/0009_personalized_recommendations.sql",
                 migration_dir / "0009_personalized_recommendations.sql")

def patch_repository():
    rel = "native-android/app/src/main/java/in/newstally/app/data/NewsTallyRepository.kt"
    t = read(rel)
    for imp in [
        "import com.google.firebase.auth.FirebaseAuth",
        "import kotlinx.coroutines.sync.Mutex",
        "import kotlinx.coroutines.sync.withLock",
        "import kotlinx.coroutines.tasks.await",
        "import java.util.UUID",
    ]:
        t = add_import(t, imp)
    t = replace_once(t,
        'private val Context.newsTallyStore by preferencesDataStore(name = "newstally_native_cache")',
        'private val Context.newsTallyStore by preferencesDataStore(name = "newstally_native_cache")\nprivate val recommendationQueuePrefix = "recommendation_events_"',
        "event queue key")
    t = replace_once(t,
        '    private val mainApi = "https://newstally-api.newstallyofficial.workers.dev"',
        '    private val mainApi = "https://newstally-api.newstallyofficial.workers.dev"\n    private val recommendationMutex = Mutex()',
        "event queue mutex")

    methods = r'''
    private fun recommendationQueueKey(uid: String) =
        stringPreferencesKey(recommendationQueuePrefix + uid.take(96))

    private suspend fun recommendationToken(): String? = withContext(Dispatchers.IO) {
        runCatching {
            FirebaseAuth.getInstance().currentUser?.getIdToken(false)?.await()?.token
                ?.takeIf { it.isNotBlank() }
        }.getOrNull()
    }

    suspend fun recordRecommendationEvent(
        surface: String, contentId: String, type: String, durationMs: Long = 0L,
    ) {
        val safeSurface = surface.uppercase()
        val safeType = type.uppercase()
        val safeId = contentId.trim().take(180)
        if (safeId.isBlank() || safeSurface !in setOf("FOR_YOU", "NTQUICK")) return
        val allowed = if (safeSurface == "FOR_YOU") {
            setOf("ARTICLE_IMPRESSION", "ARTICLE_OPEN", "ARTICLE_READ", "ARTICLE_SHARE", "ARTICLE_BOOKMARK", "ARTICLE_NOT_INTERESTED")
        } else {
            setOf("SHORT_IMPRESSION", "SHORT_VIEW", "SHORT_SWIPE", "SHORT_OPEN_ARTICLE", "SHORT_SHARE", "SHORT_BOOKMARK", "SHORT_NOT_INTERESTED")
        }
        if (safeType !in allowed) return
        val uid = runCatching { FirebaseAuth.getInstance().currentUser?.uid }.getOrNull()
            ?.takeIf { it.isNotBlank() } ?: return
        val key = recommendationQueueKey(uid)
        val event = JSONObject()
            .put("eventId", UUID.randomUUID().toString())
            .put("surface", safeSurface)
            .put("contentId", safeId)
            .put("type", safeType)
            .put("durationMs", durationMs.coerceIn(0L, 600_000L))
            .put("occurredAt", System.currentTimeMillis())
        var queuedCount = 0
        context.newsTallyStore.edit { preferences ->
            val queued = runCatching { JSONArray(preferences[key].orEmpty()) }.getOrDefault(JSONArray())
            queued.put(event)
            while (queued.length() > 100) queued.remove(0)
            preferences[key] = queued.toString()
            queuedCount = queued.length()
        }
        if (queuedCount >= 5) flushRecommendationEvents(force = false)
    }

    suspend fun flushRecommendationEvents(force: Boolean = true) {
        recommendationMutex.withLock {
            val uid = runCatching { FirebaseAuth.getInstance().currentUser?.uid }.getOrNull()
                ?.takeIf { it.isNotBlank() } ?: return@withLock
            val token = recommendationToken() ?: return@withLock
            val key = recommendationQueueKey(uid)
            repeat(if (force) 2 else 1) {
                val queued = runCatching {
                    JSONArray(context.newsTallyStore.data.first()[key].orEmpty())
                }.getOrDefault(JSONArray())
                if (queued.length() == 0) return@withLock
                val batch = JSONArray()
                val sentIds = mutableSetOf<String>()
                for (index in 0 until minOf(10, queued.length())) {
                    val event = queued.optJSONObject(index) ?: continue
                    batch.put(event)
                    event.optString("eventId").takeIf { it.isNotBlank() }?.let(sentIds::add)
                }
                if (batch.length() == 0) return@withLock
                val uploaded = runCatching {
                    withContext(Dispatchers.IO) {
                        val request = Request.Builder()
                            .url(mainApi + "/recommendations/events")
                            .header("Accept", "application/json")
                            .header("Authorization", "Bearer " + token)
                            .header("Cache-Control", "no-store")
                            .header("Origin", "https://newstally.in")
                            .header("User-Agent", "NewsTally-Android/2.0")
                            .post(JSONObject().put("events", batch).toString().toRequestBody(JSON_MEDIA_TYPE))
                            .build()
                        client.newCall(request).execute().use { response ->
                            val body = response.body?.string().orEmpty()
                            if (!response.isSuccessful) throw IOException(
                                runCatching { JSONObject(body).optString("error") }.getOrNull()
                                    ?.takeIf { it.isNotBlank() } ?: "Recommendation upload failed (" + response.code + ")."
                            )
                            true
                        }
                    }
                }.getOrDefault(false)
                if (!uploaded) return@withLock
                context.newsTallyStore.edit { preferences ->
                    val current = runCatching { JSONArray(preferences[key].orEmpty()) }.getOrDefault(JSONArray())
                    val remaining = JSONArray()
                    for (index in 0 until current.length()) {
                        val event = current.optJSONObject(index) ?: continue
                        if (event.optString("eventId") !in sentIds) remaining.put(event)
                    }
                    if (remaining.length() == 0) preferences.remove(key)
                    else preferences[key] = remaining.toString()
                }
            }
        }
    }

    private suspend fun personalizedFeed(surface: String, cursor: String?, limit: Int): NewsFeedPage {
        val token = recommendationToken() ?: throw IOException("Sign in to personalize recommendations.")
        val builder = (mainApi + "/recommendations/feed").toHttpUrl().newBuilder()
            .addQueryParameter("surface", surface)
            .addQueryParameter("limit", limit.coerceIn(1, 51).toString())
        if (!cursor.isNullOrBlank()) builder.addQueryParameter("cursor", cursor)
        return withContext(Dispatchers.IO) {
            val request = Request.Builder()
                .url(builder.build())
                .header("Accept", "application/json")
                .header("Authorization", "Bearer " + token)
                .header("Cache-Control", "no-store")
                .header("Origin", "https://newstally.in")
                .header("User-Agent", "NewsTally-Android/2.0")
                .get().build()
            client.newCall(request).execute().use { response ->
                val body = response.body?.string().orEmpty()
                if (!response.isSuccessful) throw IOException(
                    runCatching { JSONObject(body).optString("error") }.getOrNull()
                        ?.takeIf { it.isNotBlank() } ?: "Personalized feed unavailable (" + response.code + ")."
                )
                val payload = JSONObject(body)
                val next = payload.optString("nextCursor").takeIf { it.isNotBlank() && it != "null" }
                NewsFeedPage(
                    articles = payload.articleArray(),
                    nextCursor = next,
                    hasMore = payload.optBoolean("hasMore") || next != null,
                    generatedAt = payload.optString("generatedAt"),
                )
            }
        }
    }

    suspend fun updateRecommendationPreference(
        surface: String, action: String, interestKey: String = "", contentId: String = "",
    ) {
        val token = recommendationToken() ?: return
        val payload = JSONObject().put("surface", surface.uppercase()).put("action", action.lowercase())
            .put("interestType", "category")
        if (interestKey.isNotBlank()) payload.put("interestKey", interestKey.take(80))
        if (contentId.isNotBlank()) payload.put("contentId", contentId.take(180))
        withContext(Dispatchers.IO) {
            val request = Request.Builder()
                .url(mainApi + "/recommendations/preferences")
                .header("Accept", "application/json")
                .header("Authorization", "Bearer " + token)
                .header("Cache-Control", "no-store")
                .header("Origin", "https://newstally.in")
                .header("User-Agent", "NewsTally-Android/2.0")
                .post(payload.toString().toRequestBody(JSON_MEDIA_TYPE)).build()
            client.newCall(request).execute().use { response ->
                val body = response.body?.string().orEmpty()
                if (!response.isSuccessful) throw IOException(
                    runCatching { JSONObject(body).optString("error") }.getOrNull()
                        ?.takeIf { it.isNotBlank() } ?: "Recommendation preference request failed (" + response.code + ")."
                )
            }
        }
    }

'''
    t = replace_once(t,
        '    suspend fun liveNews(category: String = "All", query: String = "", cursor: String? = null): LiveNewsPage {',
        methods + '    suspend fun liveNews(category: String = "All", query: String = "", cursor: String? = null): LiveNewsPage {',
        "repository recommendation methods")
    t = replace_once(t,
        '    suspend fun homeFeed(category: String = "All", cursor: String? = null, limit: Int = 51): NewsFeedPage {\n        val params = linkedMapOf("limit" to limit.coerceIn(1, 51).toString())',
        '    suspend fun homeFeed(category: String = "All", cursor: String? = null, limit: Int = 51): NewsFeedPage {\n'
        '        if (category.equals("For You", true)) {\n'
        '            runCatching {\n'
        '                flushRecommendationEvents(force = true)\n'
        '                personalizedFeed("FOR_YOU", cursor, limit)\n'
        '            }.getOrNull()?.let { return it }\n'
        '        }\n'
        '        val params = linkedMapOf("limit" to limit.coerceIn(1, 51).toString())',
        "For You API integration")
    t = replace_once(t,
        '    suspend fun shortFeed(category: String = "All", cursor: String? = null): NewsFeedPage =\n        homeFeed(category = category, cursor = cursor, limit = 20)',
        '    suspend fun shortFeed(category: String = "All", cursor: String? = null): NewsFeedPage {\n'
        '        if (category.equals("All", true) || category.equals("For You", true)) {\n'
        '            runCatching {\n'
        '                flushRecommendationEvents(force = true)\n'
        '                personalizedFeed("NTQUICK", cursor, 20)\n'
        '            }.getOrNull()?.let { return it }\n'
        '            return homeFeed(category = "All", cursor = cursor, limit = 20)\n'
        '        }\n'
        '        return homeFeed(category = category, cursor = cursor, limit = 20)\n'
        '    }',
        "NTquick API integration")
    write(rel, t)

def patch_android_ui():
    rel = "native-android/app/src/main/java/in/newstally/app/data/NewsTallyModels.kt"
    t = read(rel)
    t = replace_once(t, '    val storyGroupId: String = "",\n) {',
        '    val storyGroupId: String = "",\n'
        '    val recommendationRank: Int? = null,\n'
        '    val recommendationReason: String = "",\n'
        '    val recommendationScore: Double? = null,\n) {', "recommendation model")
    t = replace_once(t, '                storyGroupId = text("storyGroupId", "story_group_id"),\n            )',
        '                storyGroupId = text("storyGroupId", "story_group_id"),\n'
        '                recommendationRank = value.opt("recommendationRank").let { if (it is Number) it.toInt() else null },\n'
        '                recommendationReason = text("recommendationReason", "recommendation_reason"),\n'
        '                recommendationScore = value.opt("recommendationScore").let { if (it is Number) it.toDouble() else null },\n'
        '            )', "recommendation model parsing")
    write(rel, t)

    rel = "native-android/app/src/main/java/in/newstally/app/data/NativeForYouIntelligence.kt"
    t = read(rel)
    t = replace_once(t, '    ): List<NativeRankedStory> {\n        val hidden = prefs.hiddenStories',
        '    ): List<NativeRankedStory> {\n'
        '        if (!prefs.personalizationPaused && items.any { it.recommendationRank != null }) {\n'
        '            return items.asSequence()\n'
        '                .filter { it.id.isNotBlank() && it.title.isNotBlank() }\n'
        '                .filterNot { it.id in prefs.hiddenStories || it.category in prefs.hiddenCategories }\n'
        '                .sortedBy { it.recommendationRank ?: Int.MAX_VALUE }\n'
        '                .mapIndexed { index, article -> NativeRankedStory(\n'
        '                    article = article,\n'
        '                    reason = article.recommendationReason.ifBlank { "Based on your interests" },\n'
        '                    score = article.recommendationScore ?: 0.0,\n'
        '                    originalIndex = index,\n'
        '                ) }\n'
        '                .take(limit.coerceAtLeast(1)).toList()\n'
        '        }\n'
        '        val hidden = prefs.hiddenStories', "server For You ranking")
    write(rel, t)

    rel = "native-android/app/src/main/java/in/newstally/app/ui/NativeForYouScreen.kt"
    t = add_import(read(rel), "import androidx.compose.runtime.snapshotFlow")
    t = replace_once(t, '    onLoadMore: () -> Unit,\n) {',
        '    onLoadMore: () -> Unit,\n    onArticleImpression: (NewsArticle) -> Unit = {},\n) {', "For You impressions callback")
    anchor = '    val continueItem = if (preferences.personalizationPaused) null else signals.history.firstOrNull()\n'
    observer = r'''
    val alreadyImpressed = remember { mutableSetOf<String>() }
    LaunchedEffect(listState, ranked) {
        val articlesById = ranked.associate { it.article.id to it.article }
        snapshotFlow {
            val layout = listState.layoutInfo
            layout.visibleItemsInfo.mapNotNull { item ->
                val key = item.key as? String ?: return@mapNotNull null
                if (!key.startsWith("recommendation-") || item.size <= 0) return@mapNotNull null
                val visiblePixels = (minOf(item.offset + item.size, layout.viewportEndOffset) -
                    maxOf(item.offset, layout.viewportStartOffset)).coerceAtLeast(0)
                if (visiblePixels * 2 < item.size) null else key.removePrefix("recommendation-")
            }.distinct()
        }.collect { ids ->
            ids.forEach { id -> if (alreadyImpressed.add(id)) articlesById[id]?.let(onArticleImpression) }
        }
    }
'''
    t = replace_once(t, anchor, anchor + observer, "For You visible card tracking")
    write(rel, t)

    rel = "native-android/app/src/main/java/in/newstally/app/ui/NewsTallyApp.kt"
    t = read(rel)
    t = add_import(t, "import kotlinx.coroutines.delay")
    t = replace_once(t,
        '                onOpenArticle = onArticle,\n                hasMore = hasMore,',
        '                onOpenArticle = { article ->\n'
        '                    scope.launch { repository.recordRecommendationEvent("FOR_YOU", article.id, "ARTICLE_OPEN") }\n'
        '                    onArticle(article)\n'
        '                },\n'
        '                onArticleImpression = { article ->\n'
        '                    scope.launch { repository.recordRecommendationEvent("FOR_YOU", article.id, "ARTICLE_IMPRESSION") }\n'
        '                },\n'
        '                hasMore = hasMore,',
        "For You event wiring")
    # Existing Manage Interests writes to DataStore; mirror changes to the server
    # from the same observed preference state so all entry points stay consistent.
    anchor = '    LaunchedEffect(Unit) {\n        NativeSettingsStore.forYouSignalsChanges(appContext).collect { forYouSignals = it }\n    }\n'
    sync = r'''
    var lastSyncedReaderPreferences by remember { mutableStateOf<NativeReaderPreferences?>(null) }
    LaunchedEffect(readerPreferences) {
        val previous = lastSyncedReaderPreferences
        if (previous != null) {
            (readerPreferences.followedCategories - previous.followedCategories).forEach { topic ->
                runCatching { repository.updateRecommendationPreference("FOR_YOU", "follow", interestKey = topic) }
            }
            (previous.followedCategories - readerPreferences.followedCategories).forEach { topic ->
                runCatching { repository.updateRecommendationPreference("FOR_YOU", "unfollow", interestKey = topic) }
            }
            if (previous.personalizationPaused != readerPreferences.personalizationPaused) {
                runCatching {
                    repository.updateRecommendationPreference(
                        "FOR_YOU", if (readerPreferences.personalizationPaused) "pause" else "resume"
                    )
                }
            }
        }
        lastSyncedReaderPreferences = readerPreferences
    }
'''
    t = replace_once(t, anchor, anchor + sync, "Manage Interests server sync")
    # Hide-story actions in For You now also persist negative feedback on the server.
    t = replace_once(t,
        '    fun hideStory(articleId: String) {\n'
        '        val next = readerPreferences.copy(hiddenStories = (readerPreferences.hiddenStories + articleId).toList().takeLast(200).toSet())\n'
        '        updateReaderPreferences(next)\n'
        '    }',
        '    fun hideStory(articleId: String) {\n'
        '        val next = readerPreferences.copy(hiddenStories = (readerPreferences.hiddenStories + articleId).toList().takeLast(200).toSet())\n'
        '        updateReaderPreferences(next)\n'
        '        scope.launch { runCatching { repository.updateRecommendationPreference("FOR_YOU", "not_interested", contentId = articleId) } }\n'
        '    }',
        "For You not interested feedback")
    write(rel, t)

    rel = "native-android/app/src/main/java/in/newstally/app/ui/NativeDiscoveryScreens.kt"
    t = read(rel)
    for imp in [
        "import android.os.SystemClock",
        "import kotlinx.coroutines.awaitCancellation",
        "import kotlinx.coroutines.NonCancellable",
        "import kotlinx.coroutines.withContext",
    ]: t = add_import(t, imp)
    anchor = "    val pagerState = rememberPagerState(pageCount = { stories.size })\n"
    observer = r'''
    val currentShortStory = stories.getOrNull(pagerState.currentPage)
    LaunchedEffect(currentShortStory?.id, loading, apiCategory) {
        val story = currentShortStory ?: return@LaunchedEffect
        if (loading) return@LaunchedEffect
        val startedAt = SystemClock.elapsedRealtime()
        repository.recordRecommendationEvent("NTQUICK", story.id, "SHORT_IMPRESSION")
        try {
            awaitCancellation()
        } finally {
            val dwellMs = (SystemClock.elapsedRealtime() - startedAt).coerceAtLeast(0L)
            withContext(NonCancellable) {
                if (dwellMs >= 1_000L) repository.recordRecommendationEvent("NTQUICK", story.id, "SHORT_VIEW", dwellMs)
                repository.recordRecommendationEvent("NTQUICK", story.id, "SHORT_SWIPE", dwellMs)
                runCatching { repository.flushRecommendationEvents(force = true) }
            }
        }
    }
'''
    t = replace_once(t, anchor, anchor + observer, "NTquick page dwell and swipe events")
    t = replace_once(t, '                        onOpen = { onOpenArticle(story) },',
        '                        onOpen = {\n'
        '                            scope.launch { repository.recordRecommendationEvent("NTQUICK", story.id, "SHORT_OPEN_ARTICLE") }\n'
        '                            onOpenArticle(story)\n'
        '                        },', "NTquick open event")
    t = replace_once(t,
        '                                savedArticleIds = if (nowSaved) {\n'
        '                                    savedArticleIds + story.id\n'
        '                                } else {\n'
        '                                    savedArticleIds - story.id\n'
        '                                }',
        '                                savedArticleIds = if (nowSaved) {\n'
        '                                    scope.launch { repository.recordRecommendationEvent("NTQUICK", story.id, "SHORT_BOOKMARK") }\n'
        '                                    savedArticleIds + story.id\n'
        '                                } else {\n'
        '                                    savedArticleIds - story.id\n'
        '                                }', "NTquick bookmark event")
    t = replace_once(t, '                        onShare = {\n                            val link = story.canonicalUrl',
        '                        onShare = {\n'
        '                            scope.launch { repository.recordRecommendationEvent("NTQUICK", story.id, "SHORT_SHARE") }\n'
        '                            val link = story.canonicalUrl', "NTquick share event")
    write(rel, t)

def main():
    if not SOURCE.is_dir(): raise RuntimeError("Source checkout directory not found")
    patch_worker()
    patch_repository()
    patch_android_ui()
    print("Personalized For You and NTquick source changes applied.")
    print("This stage does not commit, push, deploy a Worker, build/publish an APK, or publish production.")

if __name__ == "__main__":
    main()
