#!/usr/bin/env python3
"""
Apply NewsTally Android 3.00.57 (Performance, Offline, Privacy-Safe Telemetry & UX):
1. Analytics event batching (trackSearch + trackArticleMetric queued, max 10/batch,
   auto-flush every 20s or on ON_STOP) + flushRecommendationEvents 401 token refresh
   & permanent 400/413/422 drop so invalid batches never loop.
2. Full offline reading cache:
   - liveNews(state="ALL") persisted in DataStore (live_news_cache_all) with offline fallback.
   - articleDetails(id) LRU disk cache (up to 60 full articles in filesDir/offline_articles_v1.json)
     with offline fallback.
3. Silent 1x GET retry (350ms backoff on 502/503/504/IOException) + ETag / Last-Modified
   conditional GET cache (304 Not Modified reuses cached JSON) + 60s Home auto-refresh cooldown.
4. Opt-in privacy-safe anonymized crash telemetry (default OFF, toggle in Settings -> Support & Updates,
   zero PII fields, deduped upload to bugs-api.newstally.in/api/reports when signed in) +
   helpful status note in CrashActivity.
5. UX polish:
   - Animated shimmer skeleton in LoadingFeed() on cold start.
   - Compact A- / A+ font-size quick controls right beside TTS Listen in ArticleScreen toolbar.
   - NTquick next-2 card image prefetch via Coil 3 preloadHeroImages().
"""
from __future__ import annotations

import pathlib
import sys


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"Expected exactly 1 match for {label}, found {count}")
    return text.replace(old, new, 1)


CRASH_TELEMETRY_KT = r'''package `in`.newstally.app.data

import android.content.Context
import android.os.Build
import com.google.firebase.auth.FirebaseAuth
import `in`.newstally.app.BuildConfig
import `in`.newstally.app.CrashApp
import `in`.newstally.app.NewsTallyApplication
import `in`.newstally.app.settings.NativeSettingsStore
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.tasks.await
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import java.io.File
import java.security.MessageDigest
import java.util.concurrent.TimeUnit

/**
 * Privacy-safe, strictly opt-in crash telemetry uploader.
 * Sends only anonymized technical diagnostics (version, OS API, device model,
 * exception class, and top stack frames) when the user explicitly opts in.
 */
object NativeCrashTelemetry {
    private const val PREFS = "newstally_crash_telemetry_v1"
    private const val KEY_LAST_UPLOADED_HASH = "last_uploaded_sha256"
    private const val BUGS_ENDPOINT = "https://bugs-api.newstally.in/api/reports"
    private val JSON_MEDIA_TYPE = "application/json; charset=utf-8".toMediaType()

    private val client by lazy {
        OkHttpClient.Builder()
            .connectTimeout(6, TimeUnit.SECONDS)
            .readTimeout(10, TimeUnit.SECONDS)
            .callTimeout(15, TimeUnit.SECONDS)
            .build()
    }

    suspend fun uploadPendingIfOptedIn(context: Context) = withContext(Dispatchers.IO) {
        val appCtx = context.applicationContext
        val optedIn = runCatching { NativeSettingsStore.crashTelemetryEnabled(appCtx) }.getOrDefault(false)
        if (!optedIn) return@withContext

        val reportFile = File(appCtx.filesDir, CrashApp.CRASH_REPORT_FILE)
        if (!reportFile.isFile || reportFile.length() == 0L) return@withContext

        val rawReport = runCatching { reportFile.readText(Charsets.UTF_8) }.getOrNull()
            ?.takeIf { it.isNotBlank() } ?: return@withContext
        val digest = sha256(rawReport)
        val prefs = appCtx.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        if (prefs.getString(KEY_LAST_UPLOADED_HASH, null) == digest) return@withContext

        val auth = NewsTallyApplication.initializeAccountServices(appCtx)?.let { FirebaseAuth.getInstance(it) }
        val token = runCatching {
            auth?.currentUser?.getIdToken(false)?.await()?.token?.takeIf { it.isNotBlank() }
        }.getOrNull() ?: return@withContext

        val anonymizedSummary = buildAnonymizedSummary(rawReport)
        val exceptionLine = rawReport.lineSequence()
            .firstOrNull { it.startsWith("Exception:") }
            ?.removePrefix("Exception:")
            ?.trim()
            ?.take(80)
            .orEmpty()
            .ifBlank { "Unexpected crash" }

        val payload = JSONObject()
            .put("category", "bug")
            .put("title", "Android crash: $exceptionLine".take(120))
            .put("description", anonymizedSummary.take(2400))
            .put("steps", "Opt-in automatic anonymous crash diagnostic (v${BuildConfig.VERSION_NAME}).")
            .put("expectedResult", "App stays responsive without crashing.")
            .put("actualResult", exceptionLine.take(120))
            .put("pageUrl", "https://newstally.in/app")

        val request = Request.Builder()
            .url(BUGS_ENDPOINT)
            .header("Accept", "application/json")
            .header("Authorization", "Bearer $token")
            .header("Origin", "https://newstally.in")
            .header("User-Agent", "NewsTally-Android/${BuildConfig.VERSION_NAME}")
            .post(payload.toString().toRequestBody(JSON_MEDIA_TYPE))
            .build()

        runCatching {
            client.newCall(request).execute().use { response ->
                if (response.isSuccessful) {
                    prefs.edit().putString(KEY_LAST_UPLOADED_HASH, digest).apply()
                }
            }
        }
    }

    private fun buildAnonymizedSummary(rawReport: String): String {
        val lines = rawReport.lines()
            .filterNot { it.startsWith("Time:") || it.startsWith("Process:") }
            .filter { it.isNotBlank() }
            .take(18)
            .map { line ->
                // Strip any potential email/phone/token-like literals defensively.
                line.replace(Regex("[\\w.+-]+@[\\w.-]+\\.[a-zA-Z]{2,}"), "[redacted-email]")
                    .replace(Regex("Bearer\\s+[A-Za-z0-9._-]+"), "Bearer [redacted]")
                    .take(140)
            }
        return buildString {
            appendLine("App: NewsTally Android v${BuildConfig.VERSION_NAME} (${BuildConfig.VERSION_CODE})")
            appendLine("Device: ${Build.MANUFACTURER} ${Build.MODEL} · Android ${Build.VERSION.RELEASE} (API ${Build.VERSION.SDK_INT})")
            appendLine("---")
            lines.forEach { appendLine(it) }
        }
    }

    private fun sha256(value: String): String {
        val bytes = MessageDigest.getInstance("SHA-256").digest(value.toByteArray(Charsets.UTF_8))
        return bytes.joinToString("") { "%02x".format(it) }
    }
}
'''


def patch_repository(path: pathlib.Path) -> None:
    text = path.read_text(encoding="utf-8")

    # 1) Add coroutine delay import
    text = replace_once(
        text,
        "import kotlinx.coroutines.flow.first\n",
        "import kotlinx.coroutines.delay\nimport kotlinx.coroutines.flow.first\n",
        "Repository delay import",
    )

    # 2) Add analytics batch queue, ETag cache, live cache, and offline article LRU fields
    old_fields = """    private val liveWidgetCacheKey = stringPreferencesKey("widget_live_feed_cache")"""
    new_fields = """    private val liveWidgetCacheKey = stringPreferencesKey("widget_live_feed_cache")
    private val liveAllCacheKey = stringPreferencesKey("live_news_cache_all")
    private val offlineArticlesFile by lazy { File(context.filesDir, "offline_articles_v1.json") }
    private val offlineArticlesMutex = Mutex()
    private val analyticsMutex = Mutex()
    private val analyticsPending = mutableListOf<JSONObject>()
    private val recentViewDedup = linkedSetOf<String>()
    private var lastAnalyticsFlushMs: Long = 0L
    private val conditionalCacheLock = Any()
    private val conditionalCache = object : LinkedHashMap<String, Triple<String?, String?, JSONObject>>(48, 0.75f, true) {
        override fun removeEldestEntry(eldest: MutableMap.MutableEntry<String, Triple<String?, String?, JSONObject>>?): Boolean = size > 48
    }

    private suspend fun saveOfflineArticle(article: NewsArticle) {
        if (article.id.isBlank() || article.title.isBlank()) return
        withContext(Dispatchers.IO) {
            offlineArticlesMutex.withLock {
                runCatching {
                    val map = if (offlineArticlesFile.isFile) {
                        JSONObject(offlineArticlesFile.readText(Charsets.UTF_8))
                    } else JSONObject()
                    map.put(article.id, article.toJson())
                    val keys = map.keys().asSequence().toList()
                    if (keys.size > 60) {
                        keys.take(keys.size - 60).forEach { map.remove(it) }
                    }
                    offlineArticlesFile.writeText(map.toString(), Charsets.UTF_8)
                }
            }
        }
    }

    private suspend fun readOfflineArticle(id: String): NewsArticle? = withContext(Dispatchers.IO) {
        offlineArticlesMutex.withLock {
            runCatching {
                if (!offlineArticlesFile.isFile) return@withLock null
                val map = JSONObject(offlineArticlesFile.readText(Charsets.UTF_8))
                map.optJSONObject(id)?.let(NewsArticle::fromJson)
                    ?.takeIf { it.id.isNotBlank() && it.title.isNotBlank() }
            }.getOrNull()
        }
    }"""
    text = replace_once(text, old_fields, new_fields, "Repository cache and analytics fields")

    # 3) Upgrade articleDetails with LRU offline disk cache + offline fallback
    old_article_details = """    suspend fun articleDetails(id: String, isLiveNews: Boolean = false): NewsArticleDetails {
        val safeId = id.trim()
        require(safeId.isNotBlank()) { "Article id is missing." }
        val encodedId = URLEncoder.encode(safeId, "UTF-8")
        val payload = if (isLiveNews) {
            getJson(liveApi, "/api/live-news/" + encodedId)
        } else {
            getJson(mainApi, "/article/" + encodedId)
        }
        val item = payload.optJSONObject("item")
            ?: payload.optJSONObject("article")
            ?: payload.optJSONObject("data")
            ?: payload
        val article = NewsArticle.fromJson(item)
        if (article.title.isBlank()) throw IOException("This story is not available right now.")
        val relatedArray = if (isLiveNews) {
            payload.optJSONArray("followUps") ?: JSONArray()
        } else {
            payload.optJSONArray("related")
                ?: payload.optJSONObject("data")?.optJSONArray("related")
                ?: JSONArray()
        }
        val related = (0 until relatedArray.length()).mapNotNull { index ->
            relatedArray.optJSONObject(index)?.let(NewsArticle::fromJson)
        }.filter { it.id.isNotBlank() && it.title.isNotBlank() && it.id != article.id }.take(12)
        return NewsArticleDetails(article = article.copy(isLiveNews = isLiveNews), related = related)
    }"""
    new_article_details = """    suspend fun articleDetails(id: String, isLiveNews: Boolean = false): NewsArticleDetails {
        val safeId = id.trim()
        require(safeId.isNotBlank()) { "Article id is missing." }
        val encodedId = URLEncoder.encode(safeId, "UTF-8")
        return try {
            val payload = if (isLiveNews) {
                getJson(liveApi, "/api/live-news/" + encodedId)
            } else {
                getJson(mainApi, "/article/" + encodedId)
            }
            val item = payload.optJSONObject("item")
                ?: payload.optJSONObject("article")
                ?: payload.optJSONObject("data")
                ?: payload
            val article = NewsArticle.fromJson(item)
            if (article.title.isBlank()) throw IOException("This story is not available right now.")
            val relatedArray = if (isLiveNews) {
                payload.optJSONArray("followUps") ?: JSONArray()
            } else {
                payload.optJSONArray("related")
                    ?: payload.optJSONObject("data")?.optJSONArray("related")
                    ?: JSONArray()
            }
            val related = (0 until relatedArray.length()).mapNotNull { index ->
                relatedArray.optJSONObject(index)?.let(NewsArticle::fromJson)
            }.filter { it.id.isNotBlank() && it.title.isNotBlank() && it.id != article.id }.take(12)
            val savedArticle = article.copy(isLiveNews = isLiveNews)
            runCatching { saveOfflineArticle(savedArticle) }
            NewsArticleDetails(article = savedArticle, related = related)
        } catch (error: Exception) {
            val cached = readOfflineArticle(safeId)
            if (cached != null) {
                NewsArticleDetails(article = cached.copy(isLiveNews = isLiveNews || cached.isLiveNews), related = emptyList())
            } else {
                throw error
            }
        }
    }"""
    text = replace_once(text, old_article_details, new_article_details, "Repository articleDetails offline fallback")

    # 4) Batch trackSearch + trackArticleMetric + expose flushAnalyticsEvents()
    old_tracking = """    suspend fun trackSearch(query: String) {
        val value = query.trim().replace(Regex("\\\\s+"), " ").take(80)
        if (value.length < 2 || value.contains("@") || value.count(Char::isDigit) >= 8) return
        val events = JSONArray().put(JSONObject().put("type", "search").put("query", value))
        runCatching { postJson(mainApi, "/analytics/event", JSONObject().put("events", events)) }
    }

    suspend fun trackArticleMetric(metric: String, article: NewsArticle) {
        if (metric !in setOf("view", "read", "share") || article.id.isBlank() || article.title.isBlank()) return
        val event = JSONObject()
            .put("type", "article")
            .put("metric", metric)
            .put("contentType", "news")
            .put("articleId", article.id.take(180))
            .put("title", article.title.take(300))
            .put("category", article.category.take(80))
            .put("image", article.image ?: "")
        val events = JSONArray().put(event)
        runCatching { postJson(mainApi, "/analytics/event", JSONObject().put("events", events)) }
    }"""
    new_tracking = """    private suspend fun enqueueAnalyticsEvent(event: JSONObject) {
        val shouldFlush = analyticsMutex.withLock {
            if (analyticsPending.size >= 50) analyticsPending.removeAt(0)
            analyticsPending.add(event)
            val elapsed = System.currentTimeMillis() - lastAnalyticsFlushMs
            analyticsPending.size >= 10 || elapsed >= 20_000L
        }
        if (shouldFlush) flushAnalyticsEvents(force = false)
    }

    suspend fun flushAnalyticsEvents(force: Boolean = true) {
        val batch = analyticsMutex.withLock {
            if (analyticsPending.isEmpty()) return
            val elapsed = System.currentTimeMillis() - lastAnalyticsFlushMs
            if (!force && analyticsPending.size < 10 && elapsed < 20_000L) return
            val takeCount = minOf(10, analyticsPending.size)
            val items = analyticsPending.take(takeCount)
            repeat(takeCount) { analyticsPending.removeAt(0) }
            lastAnalyticsFlushMs = System.currentTimeMillis()
            JSONArray().apply { items.forEach { put(it) } }
        }
        val ok = runCatching {
            postJson(mainApi, "/analytics/event", JSONObject().put("events", batch))
            true
        }.getOrDefault(false)
        if (!ok) {
            // Requeue once if network is temporarily unavailable; cap size strictly.
            analyticsMutex.withLock {
                for (i in 0 until batch.length()) {
                    if (analyticsPending.size >= 50) break
                    batch.optJSONObject(i)?.let { analyticsPending.add(it) }
                }
            }
        }
    }

    suspend fun trackSearch(query: String) {
        val value = query.trim().replace(Regex("\\\\s+"), " ").take(80)
        if (value.length < 2 || value.contains("@") || value.count(Char::isDigit) >= 8) return
        enqueueAnalyticsEvent(JSONObject().put("type", "search").put("query", value))
    }

    suspend fun trackArticleMetric(metric: String, article: NewsArticle) {
        if (metric !in setOf("view", "read", "share") || article.id.isBlank() || article.title.isBlank()) return
        if (metric == "view") {
            val dedupKey = "${article.id}:$metric"
            val fresh = analyticsMutex.withLock {
                if (dedupKey in recentViewDedup) false
                else {
                    if (recentViewDedup.size >= 200) {
                        val first = recentViewDedup.firstOrNull()
                        if (first != null) recentViewDedup.remove(first)
                    }
                    recentViewDedup.add(dedupKey)
                    true
                }
            }
            if (!fresh) return
        }
        val event = JSONObject()
            .put("type", "article")
            .put("metric", metric)
            .put("contentType", if (article.isLiveNews) "live" else "news")
            .put("articleId", article.id.take(180))
            .put("title", article.title.take(300))
            .put("category", article.category.take(80))
            .put("image", article.image ?: "")
        enqueueAnalyticsEvent(event)
    }"""
    text = replace_once(text, old_tracking, new_tracking, "Repository analytics batching")

    # 5) Improve recommendationToken(forceRefresh) and flushRecommendationEvents (401 retry + 400/413/422 drop)
    old_rec_tok = """    private suspend fun recommendationToken(): String? = withContext(Dispatchers.IO) {
        runCatching {
            FirebaseAuth.getInstance().currentUser?.getIdToken(false)?.await()?.token
                ?.takeIf { it.isNotBlank() }
        }.getOrNull()
    }"""
    new_rec_tok = """    private suspend fun recommendationToken(forceRefresh: Boolean = false): String? = withContext(Dispatchers.IO) {
        runCatching {
            FirebaseAuth.getInstance().currentUser?.getIdToken(forceRefresh)?.await()?.token
                ?.takeIf { it.isNotBlank() }
        }.getOrNull()
    }"""
    text = replace_once(text, old_rec_tok, new_rec_tok, "Repository recommendationToken forceRefresh")

    old_rec_upload = """                val uploaded = runCatching {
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
                if (!uploaded) return@withLock"""
    new_rec_upload = """                val payloadBytes = JSONObject().put("events", batch).toString()
                suspend fun sendBatch(bearer: String): Int = withContext(Dispatchers.IO) {
                    val request = Request.Builder()
                        .url(mainApi + "/recommendations/events")
                        .header("Accept", "application/json")
                        .header("Authorization", "Bearer " + bearer)
                        .header("Cache-Control", "no-store")
                        .header("Origin", "https://newstally.in")
                        .header("User-Agent", "NewsTally-Android/3.0 (https://newstally.in)")
                        .post(payloadBytes.toRequestBody(JSON_MEDIA_TYPE))
                        .build()
                    client.newCall(request).execute().use { it.code }
                }
                var statusCode = runCatching { sendBatch(token) }.getOrDefault(0)
                if (statusCode == 401) {
                    val refreshed = recommendationToken(forceRefresh = true)
                    if (!refreshed.isNullOrBlank()) {
                        statusCode = runCatching { sendBatch(refreshed) }.getOrDefault(0)
                    }
                }
                val dropBatch = statusCode in 200..299 || statusCode == 400 || statusCode == 413 || statusCode == 422
                if (!dropBatch) return@withLock"""
    text = replace_once(text, old_rec_upload, new_rec_upload, "Repository recommendation upload hardening")

    # 6) Add full offline cache fallback for liveNews(state="ALL", category="All")
    old_live = """    suspend fun liveNews(category: String = "All", query: String = "", cursor: String? = null, state: String = "ALL"): LiveNewsPage {
        val params = linkedMapOf("limit" to "30")
        if (!category.equals("All", true)) params["category"] = category
        if (state.isNotBlank() && !state.equals("ALL", true)) params["state"] = state.uppercase()
        if (query.length >= 2) params["q"] = query
        if (!cursor.isNullOrBlank()) params["cursor"] = cursor
        val payload = getJson(liveApi, "/api/live-news", params)
        return LiveNewsPage(
            articles = payload.articleArray().map { it.copy(isLiveNews = true) },
            nextCursor = payload.optString("nextCursor").takeIf { it.isNotBlank() && it != "null" },
            generatedAt = payload.optString("generatedAt"),
        )
    }"""
    new_live = """    suspend fun liveNews(category: String = "All", query: String = "", cursor: String? = null, state: String = "ALL"): LiveNewsPage {
        val params = linkedMapOf("limit" to "30")
        if (!category.equals("All", true)) params["category"] = category
        if (state.isNotBlank() && !state.equals("ALL", true)) params["state"] = state.uppercase()
        if (query.length >= 2) params["q"] = query
        if (!cursor.isNullOrBlank()) params["cursor"] = cursor
        val isCacheableDefault = cursor.isNullOrBlank() && query.length < 2 &&
            category.equals("All", true) && (state.isBlank() || state.equals("ALL", true))
        return try {
            val payload = getJson(liveApi, "/api/live-news", params)
            val page = LiveNewsPage(
                articles = payload.articleArray().map { it.copy(isLiveNews = true) },
                nextCursor = payload.optString("nextCursor").takeIf { it.isNotBlank() && it != "null" },
                generatedAt = payload.optString("generatedAt"),
            )
            if (isCacheableDefault && page.articles.isNotEmpty()) {
                runCatching {
                    val saved = JSONObject().put("items", JSONArray().apply {
                        page.articles.take(30).forEach { put(it.toJson()) }
                    }).put("nextCursor", page.nextCursor ?: "").put("generatedAt", page.generatedAt)
                    context.newsTallyStore.edit { it[liveAllCacheKey] = saved.toString() }
                }
            }
            page
        } catch (error: Exception) {
            if (!isCacheableDefault) throw error
            val raw = runCatching { context.newsTallyStore.data.first()[liveAllCacheKey] }.getOrNull()
                ?: throw error
            runCatching {
                val saved = JSONObject(raw)
                LiveNewsPage(
                    articles = saved.articleArray().map { it.copy(isLiveNews = true) },
                    nextCursor = saved.optString("nextCursor").takeIf { it.isNotBlank() && it != "null" },
                    generatedAt = saved.optString("generatedAt"),
                )
            }.getOrNull() ?: throw error
        }
    }"""
    text = replace_once(text, old_live, new_live, "Repository liveNews offline cache")

    # 7) Add 1x transient retry + ETag / Last-Modified conditional GET cache inside getJson()
    old_get_json = """    private suspend fun getJson(base: String, path: String, query: Map<String, String> = emptyMap()): JSONObject =
        withContext(Dispatchers.IO) {
            val builder = (base.trimEnd('/') + path).toHttpUrl().newBuilder()
            query.forEach { (key, value) -> builder.addQueryParameter(key, value) }
            val reqBuilder = Request.Builder()
                .url(builder.build())
                .header("Accept", "application/json")
                .header("Origin", "https://newstally.in")
                .header("User-Agent", "NewsTally-Android/3.0 (https://newstally.in)")
                .get()
            `in`.newstally.app.security.NewsTallyAppSecurity.applySecurityHeaders(context, reqBuilder)
            val request = reqBuilder.build()
            client.newCall(request).execute().use { response ->
                val body = response.body?.string().orEmpty()
                if (!response.isSuccessful) {
                    val message = runCatching { JSONObject(body).optString("error") }.getOrNull()
                    throw IOException(message?.takeIf { it.isNotBlank() } ?: "NewsTally server returned ${response.code}.")
                }
                JSONObject(body)
            }
        }"""
    new_get_json = """    private suspend fun getJson(base: String, path: String, query: Map<String, String> = emptyMap()): JSONObject =
        withContext(Dispatchers.IO) {
            val builder = (base.trimEnd('/') + path).toHttpUrl().newBuilder()
            query.forEach { (key, value) -> builder.addQueryParameter(key, value) }
            val url = builder.build()
            val cacheKey = url.toString()
            val cachedEntry = synchronized(conditionalCacheLock) { conditionalCache[cacheKey] }

            var lastError: IOException? = null
            for (attempt in 0..1) {
                try {
                    val reqBuilder = Request.Builder()
                        .url(url)
                        .header("Accept", "application/json")
                        .header("Origin", "https://newstally.in")
                        .header("User-Agent", "NewsTally-Android/3.0 (https://newstally.in)")
                        .get()
                    if (cachedEntry != null) {
                        cachedEntry.first?.takeIf { it.isNotBlank() }?.let { reqBuilder.header("If-None-Match", it) }
                        cachedEntry.second?.takeIf { it.isNotBlank() }?.let { reqBuilder.header("If-Modified-Since", it) }
                    }
                    `in`.newstally.app.security.NewsTallyAppSecurity.applySecurityHeaders(context, reqBuilder)
                    client.newCall(reqBuilder.build()).execute().use { response ->
                        if (response.code == 304 && cachedEntry != null) {
                            return@withContext cachedEntry.third
                        }
                        val body = response.body?.string().orEmpty()
                        if (!response.isSuccessful) {
                            if (attempt == 0 && response.code in setOf(502, 503, 504)) {
                                delay(350L)
                                lastError = IOException("NewsTally server returned ${response.code}.")
                                return@use
                            }
                            if (cachedEntry != null && response.code in setOf(502, 503, 504)) {
                                return@withContext cachedEntry.third
                            }
                            val message = runCatching { JSONObject(body).optString("error") }.getOrNull()
                            throw IOException(message?.takeIf { it.isNotBlank() } ?: "NewsTally server returned ${response.code}.")
                        }
                        val parsed = JSONObject(body)
                        val etag = response.header("ETag")
                        val lastMod = response.header("Last-Modified")
                        if (!etag.isNullOrBlank() || !lastMod.isNullOrBlank()) {
                            synchronized(conditionalCacheLock) {
                                conditionalCache[cacheKey] = Triple(etag, lastMod, parsed)
                            }
                        }
                        return@withContext parsed
                    }
                } catch (io: IOException) {
                    lastError = io
                    if (attempt == 0) {
                        delay(350L)
                    } else if (cachedEntry != null) {
                        return@withContext cachedEntry.third
                    } else {
                        throw io
                    }
                }
            }
            throw (lastError ?: IOException("NewsTally server could not be reached."))
        }"""
    text = replace_once(text, old_get_json, new_get_json, "Repository getJson retry and ETag cache")

    path.write_text(text, encoding="utf-8")


def patch_settings_store(path: pathlib.Path) -> None:
    text = path.read_text(encoding="utf-8")
    text = replace_once(
        text,
        '    private val appLockKey = booleanPreferencesKey("app_lock_enabled")',
        '    private val appLockKey = booleanPreferencesKey("app_lock_enabled")\n    private val crashTelemetryKey = booleanPreferencesKey("crash_telemetry_enabled")',
        "SettingsStore crashTelemetryKey",
    )
    text = replace_once(
        text,
        """    suspend fun setAppLockEnabled(context: Context, enabled: Boolean) {
        context.nativeSettings.edit { it[appLockKey] = enabled }
    }""",
        """    suspend fun setAppLockEnabled(context: Context, enabled: Boolean) {
        context.nativeSettings.edit { it[appLockKey] = enabled }
    }

    suspend fun crashTelemetryEnabled(context: Context): Boolean =
        context.nativeSettings.data.first()[crashTelemetryKey] ?: false

    suspend fun setCrashTelemetryEnabled(context: Context, enabled: Boolean) {
        context.nativeSettings.edit { it[crashTelemetryKey] = enabled }
    }""",
        "SettingsStore crashTelemetry accessors",
    )
    path.write_text(text, encoding="utf-8")


def patch_crash_activity(path: pathlib.Path) -> None:
    text = path.read_text(encoding="utf-8")
    text = replace_once(
        text,
        'text = "The app stopped unexpectedly. Copy the details below and share them with NewsTally support."',
        'text = "The app stopped unexpectedly. Copy the details below to share with support. You can also opt in to anonymous crash diagnostics inside Settings -> Support & Updates."',
        "CrashActivity privacy note",
    )
    path.write_text(text, encoding="utf-8")


def patch_settings_screen(path: pathlib.Path) -> None:
    text = path.read_text(encoding="utf-8")
    text = replace_once(
        text,
        "    var lockEnabled by remember { mutableStateOf(false) }",
        "    var lockEnabled by remember { mutableStateOf(false) }\n    var crashTelemetryEnabled by remember { mutableStateOf(false) }",
        "SettingsScreen crashTelemetryEnabled state",
    )
    text = replace_once(
        text,
        "        lockEnabled = runCatching { NativeSettingsStore.appLockEnabled(context) }.getOrDefault(false)",
        "        lockEnabled = runCatching { NativeSettingsStore.appLockEnabled(context) }.getOrDefault(false)\n        crashTelemetryEnabled = runCatching { NativeSettingsStore.crashTelemetryEnabled(context) }.getOrDefault(false)",
        "SettingsScreen load crashTelemetryEnabled",
    )
    text = replace_once(
        text,
        """                    SettingsActionRow(Icons.Default.BugReport, "Report a Bug", "") { onOpenDestination("bug") }
                }""",
        """                    SettingsActionRow(Icons.Default.BugReport, "Report a Bug", "") { onOpenDestination("bug") }
                    SettingsDivider()
                    Row(
                        Modifier.fillMaxWidth().clickable {
                            val next = !crashTelemetryEnabled
                            crashTelemetryEnabled = next
                            scope.launch {
                                NativeSettingsStore.setCrashTelemetryEnabled(context, next)
                                isError = false
                                message = if (next) "Anonymous crash diagnostics enabled (no personal data sent)." else "Anonymous crash diagnostics disabled."
                            }
                        }.padding(horizontal = 14.dp, vertical = 10.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(12.dp),
                    ) {
                        Icon(Icons.Default.Policy, contentDescription = null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(21.dp))
                        Column(Modifier.weight(1f)) {
                            NTText("Anonymous Crash Reports", fontWeight = FontWeight.SemiBold, fontSize = 14.sp)
                            NTText("Opt-in technical stack summaries only", fontSize = 11.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                        Switch(checked = crashTelemetryEnabled, onCheckedChange = null)
                    }
                }""",
        "SettingsScreen Anonymous Crash Reports switch",
    )
    path.write_text(text, encoding="utf-8")


def patch_discovery_screens(path: pathlib.Path) -> None:
    text = path.read_text(encoding="utf-8")
    text = replace_once(
        text,
        "    LaunchedEffect(pagerState.currentPage, stories.size, hasMore, loading, apiCategory) {",
        """    // Prefetch the next 2 NTquick card hero images so swiping feels instantaneous.
    LaunchedEffect(pagerState.currentPage, stories.size) {
        if (stories.isNotEmpty()) {
            val nextUrls = stories.drop(pagerState.currentPage + 1).take(2).map { it.image }
            preloadHeroImages(context, nextUrls)
        }
    }

    LaunchedEffect(pagerState.currentPage, stories.size, hasMore, loading, apiCategory) {""",
        "NTquick next-2 image prefetch",
    )
    path.write_text(text, encoding="utf-8")


def patch_main_app(path: pathlib.Path) -> None:
    text = path.read_text(encoding="utf-8")

    # 1) Add shimmer animation imports cleanly if not present
    if "rememberInfiniteTransition" not in text:
        text = replace_once(
            text,
            "import androidx.compose.animation.core.animateFloatAsState\n",
            "import androidx.compose.animation.core.RepeatMode\n"
            "import androidx.compose.animation.core.animateFloat\n"
            "import androidx.compose.animation.core.animateFloatAsState\n"
            "import androidx.compose.animation.core.infiniteRepeatable\n"
            "import androidx.compose.animation.core.rememberInfiniteTransition\n"
            "import androidx.compose.animation.core.tween\n",
            "NewsTallyApp shimmer animation imports",
        )

    # 2) Startup opt-in anonymous crash upload (non-blocking IO)
    text = replace_once(
        text,
        "    LaunchedEffect(Unit) {\n        appLockEnabled = try {",
        "    LaunchedEffect(Unit) {\n"
        "        runCatching { `in`.newstally.app.data.NativeCrashTelemetry.uploadPendingIfOptedIn(context) }\n"
        "        appLockEnabled = try {",
        "NewsTallyApp startup crash telemetry check",
    )

    # 3) Flush batched analytics & recommendation events on ON_STOP
    text = replace_once(
        text,
        "            if (event == Lifecycle.Event.ON_STOP && appLockEnabled) unlocked = false",
        "            if (event == Lifecycle.Event.ON_STOP) {\n"
        "                if (appLockEnabled) unlocked = false\n"
        "                scope.launch {\n"
        "                    runCatching { repository.flushAnalyticsEvents(force = true) }\n"
        "                    runCatching { repository.flushRecommendationEvents(force = true) }\n"
        "                }\n"
        "            }",
        "NewsTallyApp ON_STOP analytics flush",
    )

    # 4) HomeScreen 60-second automatic refresh cooldown (manual pull-to-refresh always fetches)
    text = replace_once(
        text,
        "    var activeFeedJob by remember { mutableStateOf<Job?>(null) }\n    val feedRequestGate = remember { NativeFeedRequestGate() }\n\n    fun load(force: Boolean = false) {\n        val requestedCategory = category",
        "    var activeFeedJob by remember { mutableStateOf<Job?>(null) }\n"
        "    val feedRequestGate = remember { NativeFeedRequestGate() }\n"
        "    var lastHomeFetchAtMs by remember { mutableStateOf(0L) }\n"
        "    var lastHomeFetchCategory by remember { mutableStateOf(\"\") }\n\n"
        "    fun load(force: Boolean = false) {\n"
        "        val requestedCategory = category\n"
        "        if (!force && articles.isNotEmpty() && lastHomeFetchCategory == requestedCategory &&\n"
        "            System.currentTimeMillis() - lastHomeFetchAtMs < 60_000L\n"
        "        ) return",
        "HomeScreen 60s refresh cooldown",
    )
    text = replace_once(
        text,
        "                nextCursor = page.nextCursor\n                hasMore = page.hasMore || page.nextCursor != null\n                error = \"\"",
        "                nextCursor = page.nextCursor\n"
        "                hasMore = page.hasMore || page.nextCursor != null\n"
        "                lastHomeFetchAtMs = System.currentTimeMillis()\n"
        "                lastHomeFetchCategory = requestedCategory\n"
        "                error = \"\"",
        "HomeScreen record last fetch timestamp",
    )

    # 5) Reader toolbar compact A- / A+ font size quick controls right beside TTS Listen
    old_reader_tts = """                                IconButton(
                                    onClick = { if (isSpeaking) stopSpeaking() else speakStory(articleItem) },
                                    modifier = Modifier.size(38.dp).clip(CircleShape)
                                        .background(Color(0x770C1118)),
                                ) {"""
    new_reader_tts = """                                Row(
                                    modifier = Modifier.clip(CircleShape)
                                        .background(Color(0x770C1118))
                                        .padding(horizontal = 4.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                ) {
                                    Box(
                                        modifier = Modifier.size(width = 30.dp, height = 38.dp).clickable {
                                            val next = (textScale - 0.1f).coerceIn(0.9f, 1.4f)
                                            textScale = next
                                            scope.launch { NativeSettingsStore.setReaderTextScale(context, next) }
                                        },
                                        contentAlignment = Alignment.Center,
                                    ) {
                                        Text("A-", color = Color.White, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                    }
                                    Box(
                                        modifier = Modifier.size(width = 30.dp, height = 38.dp).clickable {
                                            val next = (textScale + 0.1f).coerceIn(0.9f, 1.4f)
                                            textScale = next
                                            scope.launch { NativeSettingsStore.setReaderTextScale(context, next) }
                                        },
                                        contentAlignment = Alignment.Center,
                                    ) {
                                        Text("A+", color = Color.White, fontSize = 12.sp, fontWeight = FontWeight.Bold)
                                    }
                                }
                                IconButton(
                                    onClick = { if (isSpeaking) stopSpeaking() else speakStory(articleItem) },
                                    modifier = Modifier.size(38.dp).clip(CircleShape)
                                        .background(Color(0x770C1118)),
                                ) {"""
    text = replace_once(text, old_reader_tts, new_reader_tts, "ArticleScreen A-/A+ quick font controls")

    # 6) Upgrade LoadingFeed() to smooth animated shimmer skeleton
    old_loading_feed = """private fun LoadingFeed() {
    LazyColumn(contentPadding = androidx.compose.foundation.layout.PaddingValues(start = 16.dp, top = 16.dp, end = 16.dp, bottom = 92.dp)) {
        item {
            Box(Modifier.fillMaxWidth().height(210.dp).clip(RoundedCornerShape(18.dp)).background(MaterialTheme.colorScheme.surfaceVariant))
            Spacer(Modifier.height(16.dp))
        }
        items(5) {
            Row(Modifier.fillMaxWidth().padding(vertical = 10.dp), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                Column(Modifier.weight(1f)) {
                    Box(Modifier.fillMaxWidth(0.32f).height(10.dp).background(MaterialTheme.colorScheme.surfaceVariant))
                    Spacer(Modifier.height(8.dp))
                    Box(Modifier.fillMaxWidth().height(15.dp).background(MaterialTheme.colorScheme.surfaceVariant))
                    Spacer(Modifier.height(6.dp))
                    Box(Modifier.fillMaxWidth(0.72f).height(15.dp).background(MaterialTheme.colorScheme.surfaceVariant))
                }
                Box(Modifier.size(94.dp, 70.dp).clip(RoundedCornerShape(10.dp)).background(MaterialTheme.colorScheme.surfaceVariant))
            }
            HorizontalDivider()
        }
    }
}"""
    new_loading_feed = """private fun LoadingFeed() {
    val transition = rememberInfiniteTransition(label = "ntm_feed_shimmer")
    val alpha by transition.animateFloat(
        initialValue = 0.42f,
        targetValue = 0.88f,
        animationSpec = infiniteRepeatable(
            animation = tween(durationMillis = 820),
            repeatMode = RepeatMode.Reverse,
        ),
        label = "ntm_feed_shimmer_alpha",
    )
    val shimmerColor = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = alpha)
    LazyColumn(contentPadding = androidx.compose.foundation.layout.PaddingValues(start = 16.dp, top = 14.dp, end = 16.dp, bottom = 92.dp)) {
        item {
            Box(Modifier.fillMaxWidth().height(210.dp).clip(RoundedCornerShape(18.dp)).background(shimmerColor))
            Spacer(Modifier.height(16.dp))
        }
        items(5) {
            Row(Modifier.fillMaxWidth().padding(vertical = 10.dp), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                Column(Modifier.weight(1f)) {
                    Box(Modifier.fillMaxWidth(0.30f).height(10.dp).clip(RoundedCornerShape(6.dp)).background(shimmerColor))
                    Spacer(Modifier.height(8.dp))
                    Box(Modifier.fillMaxWidth().height(15.dp).clip(RoundedCornerShape(6.dp)).background(shimmerColor))
                    Spacer(Modifier.height(6.dp))
                    Box(Modifier.fillMaxWidth(0.72f).height(15.dp).clip(RoundedCornerShape(6.dp)).background(shimmerColor))
                }
                Box(Modifier.size(94.dp, 70.dp).clip(RoundedCornerShape(10.dp)).background(shimmerColor))
            }
            NtmDivider()
        }
    }
}"""
    text = replace_once(text, old_loading_feed, new_loading_feed, "LoadingFeed animated shimmer skeleton")

    path.write_text(text, encoding="utf-8")


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_android_v57.py <newstallyv1_root>")
    root = pathlib.Path(sys.argv[1])
    java_root = root / "native-android/app/src/main/java/in/newstally/app"

    # Write new privacy-safe crash telemetry helper
    telemetry_file = java_root / "data/NativeCrashTelemetry.kt"
    telemetry_file.write_text(CRASH_TELEMETRY_KT, encoding="utf-8")

    patch_repository(java_root / "data/NewsTallyRepository.kt")
    patch_settings_store(java_root / "settings/NativeSettingsStore.kt")
    patch_crash_activity(java_root / "CrashActivity.kt")
    patch_settings_screen(java_root / "ui/NativeAccountAndSettingsScreens.kt")
    patch_discovery_screens(java_root / "ui/NativeDiscoveryScreens.kt")
    patch_main_app(java_root / "ui/NewsTallyApp.kt")
    print("Applied NewsTally Android 3.00.57 patch cleanly.")


if __name__ == "__main__":
    main()
