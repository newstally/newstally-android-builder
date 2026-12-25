#!/usr/bin/env python3
from pathlib import Path
import sys

ROOT = Path(sys.argv[1]).resolve()

def read(rel):
    p = ROOT / rel
    if not p.is_file():
        raise RuntimeError("Missing source file: " + rel)
    return p.read_text(encoding="utf-8")

def write(rel, content):
    (ROOT / rel).write_text(content, encoding="utf-8")

def once(text, old, new, label):
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected exactly one anchor, found {count}")
    return text.replace(old, new, 1)

def patch_recommendations():
    rel = "workers/newstally-api/recommendations.js"
    t = read(rel)
    old = """  const profile = await env.DB.prepare(
    'SELECT paused, profile_version, interest_profile_json, blocked_content_ids_json ' +
    'FROM nt_recommendation_state WHERE user_id = ? AND surface = ? LIMIT 1'
  ).bind(userId, surface).first();

  const profileVersion = Number(profile?.profile_version || 0);"""
    new = """  const profile = await env.DB.prepare(
    'SELECT COALESCE(s.paused, 0) AS paused, COALESCE(s.profile_version, 0) AS profile_version, ' +
    'COALESCE(s.interest_profile_json, \\'[]\\') AS interest_profile_json, ' +
    'COALESCE(s.blocked_content_ids_json, \\'[]\\') AS blocked_content_ids_json, ' +
    'COALESCE((SELECT json_group_array(content_id) FROM (' +
      'SELECT content_id FROM nt_recommendation_seen WHERE user_id = ? AND last_seen_ms >= ? ' +
      'ORDER BY last_seen_ms DESC LIMIT 300' +
    ')), \\'[]\\') AS seen_content_ids_json, ' +
    'COALESCE((SELECT MAX(last_seen_ms) FROM nt_recommendation_seen WHERE user_id = ?), 0) AS seen_version ' +
    'FROM (SELECT ? AS user_id, ? AS surface) k ' +
    'LEFT JOIN nt_recommendation_state s ON s.user_id = k.user_id AND s.surface = k.surface'
  ).bind(userId, now - 21 * 24 * 60 * 60 * 1000, userId, userId, surface).first();

  const profileVersion = Number(profile?.profile_version || 0);
  const seenVersion = Number(profile?.seen_version || 0);"""
    t = once(t, old, new, "cross-surface seen/profile query")
    t = once(
        t,
        "new TextEncoder().encode(userId + ':' + surface + ':' + profileVersion),",
        "new TextEncoder().encode(userId + ':' + surface + ':' + profileVersion + ':' + seenVersion),",
        "seen-aware recommendation cache key",
    )
    old = """  try {
    const parsedBlocked = JSON.parse(profile?.blocked_content_ids_json || '[]');
    if (Array.isArray(parsedBlocked)) blockedIds = new Set(parsedBlocked.map(String));
  } catch {}
  if (paused) interestRows = [];"""
    new = """  try {
    const parsedBlocked = JSON.parse(profile?.blocked_content_ids_json || '[]');
    if (Array.isArray(parsedBlocked)) blockedIds = new Set(parsedBlocked.map(String));
  } catch {}
  try {
    const parsedSeen = JSON.parse(profile?.seen_content_ids_json || '[]');
    if (Array.isArray(parsedSeen)) parsedSeen.forEach((id) => blockedIds.add(String(id)));
  } catch {}
  if (paused) interestRows = [];"""
    t = once(t, old, new, "shared seen ids merged into blocked candidates")
    old = """  const statements = [
    env.DB.prepare(
      'INSERT OR IGNORE INTO nt_recommendation_events ' +
      '(event_id, user_id, surface, content_id, event_type, duration_ms, category, topic_keys, entity_keys, weight, occurred_at_ms, created_at_ms, applied) ' +
      'VALUES ' + values.join(', ')
    ).bind(...bindings),
  ];

  for (const surface of ['FOR_YOU', 'NTQUICK']) {"""
    new = """  const statements = [
    env.DB.prepare(
      'INSERT OR IGNORE INTO nt_recommendation_events ' +
      '(event_id, user_id, surface, content_id, event_type, duration_ms, category, topic_keys, entity_keys, weight, occurred_at_ms, created_at_ms, applied) ' +
      'VALUES ' + values.join(', ')
    ).bind(...bindings),
  ];

  const seenEvents = accepted.filter((event) => [
    'ARTICLE_IMPRESSION', 'ARTICLE_OPEN', 'ARTICLE_READ',
    'SHORT_IMPRESSION', 'SHORT_VIEW', 'SHORT_OPEN_ARTICLE', 'SHORT_READ',
  ].includes(event.type));
  if (seenEvents.length) {
    const seenValues = seenEvents.map(() => '(?, ?, ?)').join(', ');
    const seenBindings = [];
    for (const event of seenEvents) {
      seenBindings.push(userId, event.contentId, event.occurredAt);
    }
    statements.push(env.DB.prepare(
      'INSERT INTO nt_recommendation_seen (user_id, content_id, last_seen_ms) VALUES ' +
      seenValues + ' ON CONFLICT(user_id, content_id) DO UPDATE SET ' +
      'last_seen_ms = MAX(nt_recommendation_seen.last_seen_ms, excluded.last_seen_ms)'
    ).bind(...seenBindings));
  }

  for (const surface of ['FOR_YOU', 'NTQUICK']) {"""
    t = once(t, old, new, "write shared seen ids from real read/impression signals")
    cleanup_old = """  await env.DB.prepare(
    'DELETE FROM nt_recommendation_events WHERE event_id IN (' +
    'SELECT event_id FROM nt_recommendation_events WHERE created_at_ms < ? ORDER BY created_at_ms ASC LIMIT 500' +
    ')'
  ).bind(cutoff).run();"""
    cleanup_new = """  await env.DB.batch([
    env.DB.prepare(
      'DELETE FROM nt_recommendation_events WHERE event_id IN (' +
      'SELECT event_id FROM nt_recommendation_events WHERE created_at_ms < ? ORDER BY created_at_ms ASC LIMIT 500' +
      ')'
    ).bind(cutoff),
    env.DB.prepare('DELETE FROM nt_recommendation_seen WHERE last_seen_ms < ?').bind(Date.now() - 30 * 24 * 60 * 60 * 1000),
  ]);"""
    t = once(t, cleanup_old, cleanup_new, "bounded seen-history retention cleanup")
    write(rel, t)

def patch_worker():
    rel = "workers/newstally-api/worker.js"
    t = read(rel)
    anchor = """const HOME_FEED_CATEGORY_LIMIT = 2;
const HOME_FEED_LOOKBACK_MS = 30 * 24 * 60 * 60 * 1000;

async function handleBalancedHomeFeed"""
    insert = """const HOME_FEED_CATEGORY_LIMIT = 2;
const HOME_FEED_LOOKBACK_MS = 30 * 24 * 60 * 60 * 1000;

function discoveryTokens(value) {
  const stop = new Set(("about after again also among and any are because been before being both but can could did does doing down each few for from had has having here how into its itself just more most news latest update says said report reports india indian world today live the a an is in on to of as at by it we us do its new their his her no per via may might be if pm am day days year years according officials sources").split(/\\s+/));
  return [...new Set((String(value || "").toLowerCase().match(/[\\p{L}\\p{N}]{3,}/gu) || []).filter(word => !stop.has(word)))];
}

async function handleDiscoveryFeed(env, url) {
  const section = String(url.searchParams.get("section") || "top50").toLowerCase();
  if (!["top50", "trending", "editors-choice"].includes(section)) {
    return json({ error: "invalid discovery section" }, 400);
  }
  const limit = boundedLimit(url.searchParams.get("limit"), section === "top50" ? 50 : 10, section === "top50" ? 50 : 20);
  const cursorRaw = url.searchParams.get("cursor") || "";
  const offsetMatch = cursorRaw.match(/^offset:(\\d+)$/);
  const offset = offsetMatch ? boundedOffset(offsetMatch[1], 180) : 0;
  const now = Date.now();
  const since = now - HOME_FEED_LOOKBACK_MS;

  const batch = await env.DB.batch(HOME_FEED_CATEGORIES.map(category => env.DB.prepare(
    "SELECT * FROM articles INDEXED BY idx_articles_category_published_feed_cursor " +
    "WHERE COALESCE(published_at_ms, saved_at_ms) >= ? AND COALESCE(published_at_ms, saved_at_ms) <= ? " +
    "AND title IS NOT NULL AND TRIM(title) <> '' AND LOWER(category) = LOWER(?) " +
    "ORDER BY COALESCE(published_at_ms, saved_at_ms) DESC, collection ASC, fid ASC LIMIT ?"
  ).bind(since, now + 5 * 60 * 1000, category, 12)));

  const merged = new Map();
  for (const result of batch) {
    for (const row of result?.results || []) {
      if (!row?.fid || !row?.collection || !String(row.title || "").trim()) continue;
      const id = row.collection === "ddnews" ? "dd_" + row.fid : row.fid;
      if (!merged.has(id)) merged.set(id, row);
    }
  }

  if (section === "editors-choice") {
    const editorial = await env.DB.prepare(
      "SELECT * FROM articles INDEXED BY idx_articles_editorial_choices " +
      "WHERE published_at_ms >= ? AND published_at_ms <= ? " +
      "AND title IS NOT NULL AND TRIM(title) <> '' " +
      "AND why_it_matters IS NOT NULL AND TRIM(why_it_matters) <> '' " +
      "ORDER BY published_at_ms DESC, saved_at_ms DESC LIMIT 20"
    ).bind(since, now + 5 * 60 * 1000).all();
    for (const row of editorial.results || []) {
      if (!row?.fid || !row?.collection) continue;
      const id = row.collection === "ddnews" ? "dd_" + row.fid : row.fid;
      merged.set(id, row);
    }
  }

  const rows = [...merged.values()];
  const tokenFrequency = new Map();
  for (const row of rows) {
    for (const token of discoveryTokens(row.title)) {
      tokenFrequency.set(token, (tokenFrequency.get(token) || 0) + 1);
    }
  }

  const candidates = [];
  const titleSeen = new Set();
  const accepted = [];
  for (const row of rows) {
    const titleKey = String(row.title).toLowerCase().replace(/[^\\p{L}\\p{N}]+/gu, " ").trim();
    if (!titleKey || titleSeen.has(titleKey)) continue;
    const published = Number(row.published_at_ms || row.saved_at_ms || 0);
    if (!published || published > now + 5 * 60 * 1000) continue;
    const tokens = discoveryTokens(row.title);
    const tokenSet = new Set(tokens);
    const duplicateStory = accepted.some(previous => {
      if (String(previous.category || "").toLowerCase() !== String(row.category || "").toLowerCase()) return false;
      const otherTime = Number(previous.published_at_ms || previous.saved_at_ms || 0);
      if (!otherTime || Math.abs(otherTime - published) > 72 * 60 * 60 * 1000) return false;
      const other = discoveryTokens(previous.title);
      let shared = 0;
      for (const word of other) if (tokenSet.has(word)) shared++;
      const union = tokenSet.size + other.length - shared;
      return tokenSet.size >= 4 && other.length >= 4 && union > 0 && shared / union >= 0.82;
    });
    if (duplicateStory) continue;
    titleSeen.add(titleKey);
    accepted.push(row);

    const ageHours = Math.max(0, now - published) / 3600000;
    const freshness = 32 * Math.exp(-ageHours / 60);
    const breaking = Number(row.is_breaking) === 1 &&
      (!Number(row.breaking_until_ms) || Number(row.breaking_until_ms) > now) ? 60 : 0;
    const priority = Math.max(0, Number(row.trending_priority || 0)) * 15;
    const editorialScore = String(row.why_it_matters || "").trim() ? 38 : 0;
    const quality = (String(row.summary || row.description || "").trim() ? 8 : 0) +
      (String(row.image || "").trim() ? 8 : 0) +
      (String(row.url || "").startsWith("https://newstally.in/") ? 4 : 0);
    const topicMomentum = Math.min(30, tokens.reduce((sum, token) =>
      sum + Math.max(0, (tokenFrequency.get(token) || 0) - 1) * 3, 0));
    candidates.push({
      row,
      id: row.collection === "ddnews" ? "dd_" + row.fid : row.fid,
      score: freshness + breaking + priority + editorialScore + quality + topicMomentum,
      trendScore: topicMomentum + priority + breaking,
      published,
    });
  }

  const ranking = candidates.slice().sort((a, b) => {
    const av = section === "trending" ? a.trendScore + a.score * 0.18 : a.score;
    const bv = section === "trending" ? b.trendScore + b.score * 0.18 : b.score;
    return bv - av || b.published - a.published || a.id.localeCompare(b.id);
  });
  const selected = section === "editors-choice"
    ? ranking.filter(entry => String(entry.row.why_it_matters || "").trim())
    : ranking;
  const page = selected.slice(offset, offset + limit);
  const items = page.map((entry, index) => ({
    ...rowToArticle(entry.row),
    discoveryRank: offset + index + 1,
    discoveryReason: String(entry.row.why_it_matters || "").trim()
      ? "NewsTally editor's choice"
      : section === "trending" ? "Trending in recent NewsTally coverage" : "Fresh, important NewsTally coverage",
  }));
  const hasMore = offset + limit < selected.length;
  return json({
    items,
    section,
    nextCursor: hasMore ? "offset:" + (offset + limit) : null,
    hasMore,
    generatedAt: new Date(now).toISOString(),
    rankingSignals: ["freshness", "breaking priority", "verified editorial context", "topic momentum", "content completeness"],
  });
}

async function handleBalancedHomeFeed"""
    t = once(t, anchor, insert, "shared discovery feed handler")
    t = once(
        t,
        'for (const key of ["limit", "category", "collection", "cursor", "order", "diversify", "q", "window", "year"]) {',
        'for (const key of ["limit", "category", "collection", "cursor", "order", "diversify", "q", "window", "year", "section"]) {',
        "discovery section cache key",
    )
    old = """      if (parts[0] === "feed" && parts.length === 1) {
        return await withEdgeCache(request, url, () => handleFeed(env, url, request.cf || {}));
      }"""
    new = """      if (parts[0] === "feed" && parts[1] === "discovery" && parts.length === 2) {
        return await withEdgeCache(request, url, () => handleDiscoveryFeed(env, url));
      }
      if (parts[0] === "feed" && parts.length === 1) {
        return await withEdgeCache(request, url, () => handleFeed(env, url, request.cf || {}));
      }"""
    t = once(t, old, new, "discovery API route")
    write(rel, t)

def patch_migration():
    write("workers/newstally-api/migrations/0010_recommendation_seen.sql", """-- Account-level shared seen history across Home, For You and NTquick.
-- Expired rows are safely pruned by the existing recommendation cleanup schedule.
CREATE TABLE IF NOT EXISTS nt_recommendation_seen (
  user_id TEXT NOT NULL,
  content_id TEXT NOT NULL,
  last_seen_ms INTEGER NOT NULL,
  PRIMARY KEY (user_id, content_id)
) WITHOUT ROWID;

CREATE INDEX IF NOT EXISTS idx_nt_recommendation_seen_user_recent
  ON nt_recommendation_seen(user_id, last_seen_ms DESC);

CREATE INDEX IF NOT EXISTS idx_articles_editorial_choices
  ON articles(published_at_ms DESC, saved_at_ms DESC)
  WHERE why_it_matters IS NOT NULL AND TRIM(why_it_matters) <> '';
""")

def patch_settings():
    rel = "native-android/app/src/main/java/in/newstally/app/settings/NativeSettingsStore.kt"
    t = read(rel)
    t = once(t, '    private val readKey = stringPreferencesKey("read_history_ids")\n',
        '    private val readKey = stringPreferencesKey("read_history_ids")\n    private val seenArticleIdsKey = stringSetPreferencesKey("seen_article_ids")\n',
        "device-level seen article key")
    anchor = """    suspend fun savedArticleIds(context: Context): Set<String> =
        context.nativeSettings.data.first()[savedKey] ?: emptySet()
"""
    insert = """    suspend fun seenArticleIds(context: Context): Set<String> =
        context.nativeSettings.data.first()[seenArticleIdsKey] ?: emptySet()

    fun seenArticleIdsChanges(context: Context): Flow<Set<String>> =
        context.nativeSettings.data.map { it[seenArticleIdsKey] ?: emptySet() }

    suspend fun markSeenArticle(context: Context, articleId: String) {
        val id = articleId.trim().take(180)
        if (id.isBlank()) return
        context.nativeSettings.edit { prefs ->
            val current = (prefs[seenArticleIdsKey] ?: emptySet()).toMutableSet()
            current.remove(id)
            current.add(id)
            prefs[seenArticleIdsKey] = current.toList().takeLast(500).toSet()
        }
    }

    suspend fun savedArticleIds(context: Context): Set<String> =
        context.nativeSettings.data.first()[savedKey] ?: emptySet()
"""
    t = once(t, anchor, insert, "device seen-state accessors")
    old = """            prefs[readPayloadsKey] = toJsonArray(items.take(100)).toString()
        }
    }

    suspend fun markRead(context: Context, articleId: String) {
        context.nativeSettings.edit { prefs ->
            val old = prefs[readKey].orEmpty().split("\\n").filter { it.isNotBlank() }
            prefs[readKey] = (listOf(articleId) + old.filterNot { it == articleId }).take(100).joinToString("\\n")
        }
    }"""
    new = """            prefs[readPayloadsKey] = toJsonArray(items.take(100)).toString()
            val seen = (prefs[seenArticleIdsKey] ?: emptySet()).toMutableSet()
            seen.remove(article.id)
            seen.add(article.id)
            prefs[seenArticleIdsKey] = seen.toList().takeLast(500).toSet()
        }
    }

    suspend fun markRead(context: Context, articleId: String) {
        context.nativeSettings.edit { prefs ->
            val old = prefs[readKey].orEmpty().split("\\n").filter { it.isNotBlank() }
            prefs[readKey] = (listOf(articleId) + old.filterNot { it == articleId }).take(100).joinToString("\\n")
            val seen = (prefs[seenArticleIdsKey] ?: emptySet()).toMutableSet()
            seen.remove(articleId)
            seen.add(articleId)
            prefs[seenArticleIdsKey] = seen.toList().takeLast(500).toSet()
        }
    }"""
    t = once(t, old, new, "read history writes shared local seen state")
    old = """    suspend fun clearReadHistory(context: Context) {
        context.nativeSettings.edit { prefs ->
            prefs[readKey] = ""
            prefs[readPayloadsKey] = "[]"
        }
    }"""
    new = """    suspend fun clearReadHistory(context: Context) {
        context.nativeSettings.edit { prefs ->
            prefs[readKey] = ""
            prefs[readPayloadsKey] = "[]"
            prefs[seenArticleIdsKey] = emptySet()
        }
    }"""
    t = once(t, old, new, "clear seen state together with read history")
    write(rel, t)

def patch_models():
    rel = "native-android/app/src/main/java/in/newstally/app/data/NewsTallyModels.kt"
    t = read(rel)
    t = once(t,
        '    val recommendationScore: Double? = null,\n',
        '    val recommendationScore: Double? = null,\n    val whyItMatters: String = "",\n    val discoveryRank: Int? = null,\n    val discoveryReason: String = "",\n',
        "editorial/discovery model fields")
    t = once(t,
        '                recommendationScore = value.opt("recommendationScore").let { if (it is Number) it.toDouble() else null },\n',
        '                recommendationScore = value.opt("recommendationScore").let { if (it is Number) it.toDouble() else null },\n                whyItMatters = text("whyItMatters", "why_it_matters"),\n                discoveryRank = value.opt("discoveryRank").let { if (it is Number) it.toInt() else null },\n                discoveryReason = text("discoveryReason", "discovery_reason"),\n',
        "editorial/discovery model parsing")
    write(rel, t)

def patch_repository():
    rel = "native-android/app/src/main/java/in/newstally/app/data/NewsTallyRepository.kt"
    t = read(rel)
    t = once(t,
        'private val recommendationQueuePrefix = "recommendation_events_"\n',
        'private val recommendationQueuePrefix = "recommendation_events_"\nprivate val ntquickFirstPageKey = stringPreferencesKey("ntquick_first_page_cache")\n',
        "NTquick local first page cache key")
    anchor = """    suspend fun shortFeed(category: String = "All", cursor: String? = null): NewsFeedPage {
        if (category.equals("All", true) || category.equals("For You", true)) {
            runCatching {
                flushRecommendationEvents(force = true)
                personalizedFeed("NTQUICK", cursor, 20)
            }.getOrNull()?.let { return it }
            return homeFeed(category = "All", cursor = cursor, limit = 20)
        }
        return homeFeed(category = category, cursor = cursor, limit = 20)
    }
"""
    insert = """    suspend fun cachedShortFeed(): NewsFeedPage? {
        val raw = context.newsTallyStore.data.first()[ntquickFirstPageKey] ?: return null
        return runCatching {
            val value = JSONObject(raw)
            NewsFeedPage(
                articles = value.articleArray(),
                nextCursor = value.optString("nextCursor").takeIf { it.isNotBlank() && it != "null" },
                hasMore = value.optBoolean("hasMore"),
                generatedAt = value.optString("generatedAt"),
            )
        }.getOrNull()
    }

    private suspend fun saveShortFeedCache(page: NewsFeedPage) {
        val value = JSONObject().put("items", JSONArray().apply {
            page.articles.forEach { put(it.toJson()) }
        }).put("nextCursor", page.nextCursor ?: "").put("hasMore", page.hasMore)
            .put("generatedAt", page.generatedAt)
        context.newsTallyStore.edit { it[ntquickFirstPageKey] = value.toString() }
    }

    suspend fun discoveryFeed(section: String, limit: Int = 50, cursor: String? = null): NewsFeedPage {
        val params = linkedMapOf(
            "section" to section,
            "limit" to limit.coerceIn(1, 50).toString(),
        )
        if (!cursor.isNullOrBlank()) params["cursor"] = cursor
        val payload = getJson(mainApi, "/feed/discovery", params)
        return NewsFeedPage(
            articles = payload.articleArray(),
            nextCursor = payload.optString("nextCursor").takeIf { it.isNotBlank() && it != "null" },
            hasMore = payload.optBoolean("hasMore"),
            generatedAt = payload.optString("generatedAt"),
        )
    }

    suspend fun shortFeed(category: String = "All", cursor: String? = null): NewsFeedPage {
        if (category.equals("All", true) || category.equals("For You", true)) {
            runCatching {
                flushRecommendationEvents(force = true)
                personalizedFeed("NTQUICK", cursor, 20)
            }.getOrNull()?.let { page ->
                if (cursor.isNullOrBlank()) runCatching { saveShortFeedCache(page) }
                return page
            }
            return homeFeed(category = "All", cursor = cursor, limit = 20)
        }
        return homeFeed(category = category, cursor = cursor, limit = 20)
    }
"""
    t = once(t, anchor, insert, "discovery endpoint and fast NTquick cache")
    write(rel, t)

def patch_home():
    rel = "native-android/app/src/main/java/in/newstally/app/ui/NewsTallyApp.kt"
    t = read(rel)
    t = once(t,
        '    var selectedDaybookDate by remember { mutableStateOf("") }\n    var trendingArticles by remember { mutableStateOf(emptyList<NewsArticle>()) }\n    var readerPreferences by remember { mutableStateOf(NativeReaderPreferences()) }\n',
        '    var selectedDaybookDate by remember { mutableStateOf("") }\n    var trendingArticles by remember { mutableStateOf(emptyList<NewsArticle>()) }\n    var discoveryTop50 by remember { mutableStateOf(emptyList<NewsArticle>()) }\n    var editorChoices by remember { mutableStateOf(emptyList<NewsArticle>()) }\n    var seenArticleIds by remember { mutableStateOf(emptySet<String>()) }\n    var readerPreferences by remember { mutableStateOf(NativeReaderPreferences()) }\n',
        "home discovery section state")
    t = once(t,
        '    LaunchedEffect(Unit) {\n        NativeSettingsStore.forYouSignalsChanges(appContext).collect { forYouSignals = it }\n    }\n',
        '    LaunchedEffect(Unit) {\n        NativeSettingsStore.forYouSignalsChanges(appContext).collect { forYouSignals = it }\n    }\n    LaunchedEffect(Unit) {\n        NativeSettingsStore.seenArticleIdsChanges(appContext).collect { seenArticleIds = it }\n    }\n',
        "home shared seen history observer")
    old = """    LaunchedEffect(Unit) {
        runCatching { repository.daybookEditions() }.onSuccess { editions ->
            daybookEditions = editions
            selectedDaybookDate = editions.firstOrNull()?.date.orEmpty()
        }
        runCatching { repository.trending("24h") }.onSuccess { trendingArticles = it.take(10) }
    }"""
    new = """    LaunchedEffect(Unit) {
        runCatching { repository.daybookEditions() }.onSuccess { editions ->
            daybookEditions = editions
            selectedDaybookDate = editions.firstOrNull()?.date.orEmpty()
        }
        val trending = runCatching { repository.trending("24h") }.getOrDefault(emptyList())
        trendingArticles = if (trending.isNotEmpty()) trending.distinctBy { it.id }.take(10)
            else runCatching { repository.discoveryFeed("trending", 10).articles }.getOrDefault(emptyList())
        val top50 = runCatching { repository.discoveryFeed("top50", 50).articles }.getOrDefault(emptyList())
        discoveryTop50 = top50.distinctBy { it.id }.take(50)
        val editorialPicks = runCatching { repository.discoveryFeed("editors-choice", 5).articles }.getOrDefault(emptyList())
        editorChoices = editorialPicks.filter { it.whyItMatters.isNotBlank() }.distinctBy { it.id }.take(5)
    }"""
    t = once(t, old, new, "load live trending and editorial discovery sections")
    anchor = """    fun updateReaderPreferences(next: NativeReaderPreferences) {"""
    insert = """    fun openHomeArticle(article: NewsArticle) {
        scope.launch {
            NativeSettingsStore.markSeenArticle(appContext, article.id)
            if (!article.isLiveNews) repository.recordRecommendationEvent("FOR_YOU", article.id, "ARTICLE_OPEN")
        }
        onArticle(article)
    }

    fun updateReaderPreferences(next: NativeReaderPreferences) {"""
    t = once(t, anchor, insert, "shared seen and open signals from every Home section")
    t = once(t,
        '                    scope.launch { repository.recordRecommendationEvent("FOR_YOU", article.id, "ARTICLE_OPEN") }\n                    onArticle(article)\n',
        '                    openHomeArticle(article)\n',
        "For You opens through shared read tracker")
    t = once(t,
        '                articles = articles,\n                preferences = readerPreferences,',
        '                articles = articles.filterNot { it.id in seenArticleIds },\n                preferences = readerPreferences,',
        "For You also removes locally seen stories")
    anchor = """    val uniqueTrending = remember(trendingArticles) { trendingArticles.distinctBy { it.id }.take(10) }
    val effectiveLocalState"""
    insert = """    val visibleArticles = remember(articles, category, seenArticleIds) {
        if (category.equals("All", true)) articles
        else articles.filterNot { it.id in seenArticleIds }
    }
    val uniqueTrending = remember(trendingArticles) {
        trendingArticles.distinctBy { it.id }.take(10)
    }
    val homeTop50 = remember(discoveryTop50, articles, seenArticleIds) {
        val alreadyInHome = articles.take(51).map { it.id }.toSet()
        discoveryTop50.filterNot { it.id in alreadyInHome || it.id in seenArticleIds }.take(10)
    }
    val visibleTrending = remember(uniqueTrending, articles) {
        val homeIds = articles.map { it.id }.toSet()
        uniqueTrending.filterNot { it.id in homeIds }.take(10)
    }
    val effectiveLocalState"""
    t = once(t, anchor, insert, "deduplicated section datasets")
    # Non-personalized category pages suppress locally read items; All remains identical.
    t = once(t,
        '                onLoadMore = ::loadMore,\n            )\n            articles.isEmpty() -> EmptyState(\n',
        '                onLoadMore = ::loadMore,\n            )\n            visibleArticles.isEmpty() -> EmptyState(\n',
        "category caught-up state uses unseen articles")
    t = once(t,
        '                    HeroArticleCard(articles.first(), onArticle)\n',
        '                    HeroArticleCard(visibleArticles.first(), ::openHomeArticle)\n',
        "home hero uses one shared article-open handler")
    t = once(t,
        '                if (category == "All" && uniqueTrending.isNotEmpty()) {',
        '                if (category == "All" && visibleTrending.isNotEmpty()) {',
        "avoid repeated home trending cards")
    t = once(t,
        '                            uniqueTrending.forEachIndexed { index, article -> TrendingRailCard(article, index + 1, onArticle) }',
        '                            visibleTrending.forEachIndexed { index, article -> TrendingRailCard(article, index + 1, ::openHomeArticle) }',
        "trending rail clicks track seen and open")
    t = once(t,
        '                if (category == "All" && articles.isNotEmpty()) {\n                    item {\n                        HomeTop50Module(\n                            articles = articles.distinctBy { it.id }.take(50),\n                            onArticle = onArticle,',
        '                if (category == "All" && homeTop50.isNotEmpty()) {\n                    item {\n                        HomeTop50Module(\n                            articles = homeTop50,\n                            onArticle = ::openHomeArticle,',
        "home Top 50 is a distinct ranked pool, not the All feed copy")
    t = once(t,
        '                if (articles.size > 1) {\n                    item { SectionHeading("Latest Updates") }\n                    items(articles.drop(1).take(20), key = { it.id }) { article ->\n                        NewsArticleRow(article, onArticle)',
        '                if (visibleArticles.size > 1) {\n                    item { SectionHeading("Latest Updates") }\n                    items(visibleArticles.drop(1).take(20), key = { it.id }) { article ->\n                        NewsArticleRow(article, ::openHomeArticle)',
        "category latest list excludes previously read articles")
    t = once(t,
        '                    if (articles.size > 21) {\n                        item { SectionHeading("More News") }\n                        items(articles.drop(21), key = { "more-" + it.id }) { article ->\n                            NewsArticleRow(article, onArticle)',
        '                    if (visibleArticles.size > 21) {\n                        item { SectionHeading("More News") }\n                        items(visibleArticles.drop(21), key = { "more-" + it.id }) { article ->\n                            NewsArticleRow(article, ::openHomeArticle)',
        "category more list excludes seen items")
    # Editorial card sits before Trending and only appears for actual editor-marked records.
    anchor = """                if (category == "All" && visibleTrending.isNotEmpty()) {"""
    editorial = """                if (category == "All" && editorChoices.isNotEmpty()) {
                    item {
                        Column(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 10.dp)) {
                            SectionHeading("Editor's Choice")
                            editorChoices.forEach { pick ->
                                Row(
                                    Modifier.fillMaxWidth().clickable { openHomeArticle(pick) }.padding(vertical = 9.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(10.dp),
                                ) {
                                    Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                                        NTText(pick.category.uppercase() + " · EDITOR'S CHOICE", color = MaterialTheme.colorScheme.primary,
                                            style = MaterialTheme.typography.labelSmall, fontWeight = FontWeight.Bold)
                                        NTText(pick.title, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold, maxLines = 2,
                                            overflow = TextOverflow.Ellipsis)
                                        NTText(pick.whyItMatters, style = MaterialTheme.typography.bodySmall,
                                            color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 2, overflow = TextOverflow.Ellipsis)
                                    }
                                    if (!pick.image.isNullOrBlank()) NewsTallyImage(pick.image, pick.title,
                                        Modifier.size(width = 84.dp, height = 66.dp).clip(RoundedCornerShape(7.dp)))
                                }
                                NtmDivider()
                            }
                        }
                    }
                }
                if (category == "All" && visibleTrending.isNotEmpty()) {"""
    t = once(t, anchor, editorial, "real editorial choice module")
    write(rel, t)

def patch_collections():
    rel = "native-android/app/src/main/java/in/newstally/app/ui/NativeDiscoveryScreens.kt"
    t = read(rel)
    # Track local seen IDs in NTquick and restore a cached page instantly.
    t = once(t,
        '    var refreshKey by remember { mutableStateOf(0) }\n    val pagerState = rememberPagerState(pageCount = { stories.size })',
        '    var refreshKey by remember { mutableStateOf(0) }\n    var seenArticleIds by remember { mutableStateOf(emptySet<String>()) }\n    val pagerState = rememberPagerState(pageCount = { stories.size })',
        "NTquick local seen state")
    t = once(t,
        '    val currentShortStory = stories.getOrNull(pagerState.currentPage)\n',
        '    LaunchedEffect(Unit) {\n        NativeSettingsStore.seenArticleIdsChanges(context).collect { seenArticleIds = it }\n    }\n\n    val currentShortStory = stories.getOrNull(pagerState.currentPage)\n',
        "NTquick observe local seen ids")
    t = once(t,
        '        repository.recordRecommendationEvent("NTQUICK", story.id, "SHORT_IMPRESSION")',
        '        NativeSettingsStore.markSeenArticle(context, story.id)\n        repository.recordRecommendationEvent("NTQUICK", story.id, "SHORT_IMPRESSION")',
        "NTquick immediate local seen marker")
    old = """        try {
            val page = repository.shortFeed(apiCategory)
            stories = page.articles.distinctBy { it.id }
            nextCursor = page.nextCursor
            hasMore = page.hasMore
            savedArticleIds = NativeSettingsStore.savedArticleIds(context)
        } catch (exception: Exception) {"""
    new = """        try {
            val currentSeen = NativeSettingsStore.seenArticleIds(context)
            seenArticleIds = currentSeen
            val cached = if (apiCategory.equals("All", true)) repository.cachedShortFeed() else null
            val cachedItems = cached?.articles.orEmpty().filterNot { it.id in currentSeen }
            if (cachedItems.isNotEmpty()) {
                stories = cachedItems.distinctBy { it.id }
                nextCursor = cached?.nextCursor
                hasMore = cached?.hasMore == true
                loading = false
            }
            val page = repository.shortFeed(apiCategory)
            val fresh = page.articles.filterNot { it.id in seenArticleIds }
            stories = (stories + fresh).distinctBy { it.id }.take(120)
            nextCursor = page.nextCursor
            hasMore = page.hasMore
            savedArticleIds = NativeSettingsStore.savedArticleIds(context)
        } catch (exception: Exception) {"""
    t = once(t, old, new, "instant cached NTquick page plus fresh unseen results")
    # Category NTquick tabs also suppress locally seen cards.
    t = once(t,
        '            stories = (stories + fresh).distinctBy { it.id }.take(120)',
        '            stories = (stories + fresh.filterNot { it.id in seenArticleIds }).distinctBy { it.id }.take(120)',
        "filter read articles from all NTquick categories")
    # Collections pages now use the ranked discovery service and read-state filtering.
    old = """    var stories by remember { mutableStateOf(emptyList<NewsArticle>()) }
    var loading by remember { mutableStateOf(true) }
    var error by remember { mutableStateOf("") }

    LaunchedEffect(mode, period, year) {"""
    new = """    var stories by remember { mutableStateOf(emptyList<NewsArticle>()) }
    var seenArticleIds by remember { mutableStateOf(emptySet<String>()) }
    var loading by remember { mutableStateOf(true) }
    var error by remember { mutableStateOf("") }
    val context = LocalContext.current.applicationContext

    LaunchedEffect(Unit) {
        NativeSettingsStore.seenArticleIdsChanges(context).collect { seenArticleIds = it }
    }

    LaunchedEffect(mode, period, year) {"""
    t = once(t, old, new, "Top50/editorial page local seen-state observer")
    old = """            stories = when (mode) {
                "trending" -> repository.trending(period)
                "year" -> repository.archive(year)
                else -> repository.homeFeed("All").articles.take(50)
            }"""
    new = """            stories = when (mode) {
                "trending" -> repository.trending(period).ifEmpty {
                    repository.discoveryFeed("trending", 10).articles
                }
                "year" -> repository.archive(year)
                else -> repository.discoveryFeed("top50", 50).articles
            }.distinctBy { it.id }.filterNot { it.id in seenArticleIds }"""
    t = once(t, old, new, "deduplicated Top50 and real editorial trending route")
    write(rel, t)

def main():
    patch_recommendations()
    patch_worker()
    patch_migration()
    patch_settings()
    patch_models()
    patch_repository()
    patch_home()
    patch_collections()
    print("Applied shared seen history, cross-surface NTquick suppression, fast cached NTquick first paint, India-wide discovery ranking, a distinct Top 50 and real Editor's Choice cards.")
    print("Source only: no D1 migration or Cloudflare deployment was performed here.")

if __name__ == "__main__":
    main()
