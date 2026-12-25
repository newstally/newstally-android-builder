#!/usr/bin/env python3
from pathlib import Path
import sys

ROOT = Path(sys.argv[1]).resolve()

def path(rel):
    p = ROOT / rel
    if not p.is_file():
        raise RuntimeError("Missing source file: " + rel)
    return p

def once(text, old, new, label):
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected exactly one anchor, found {count}")
    return text.replace(old, new, 1)

def patch_settings():
    rel = "native-android/app/src/main/java/in/newstally/app/settings/NativeSettingsStore.kt"
    p = path(rel)
    t = p.read_text(encoding="utf-8")
    t = once(
        t,
        '    private val seenArticleIdsKey = stringSetPreferencesKey("seen_article_ids")',
        '    private val seenArticleIdsKey = stringPreferencesKey("seen_article_ids")',
        "ordered seen history storage type",
    )
    old = """    suspend fun seenArticleIds(context: Context): Set<String> =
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
    }"""
    new = """    private fun decodeSeenArticleIds(raw: String): List<String> {
        if (raw.isBlank()) return emptyList()
        return runCatching {
            val json = JSONArray(raw)
            (0 until json.length()).mapNotNull { index ->
                json.optString(index).trim().takeIf { it.isNotBlank() && it != "null" }
            }.distinct().takeLast(500)
        }.getOrDefault(emptyList())
    }

    suspend fun seenArticleIds(context: Context): Set<String> =
        decodeSeenArticleIds(context.nativeSettings.data.first()[seenArticleIdsKey].orEmpty()).toSet()

    fun seenArticleIdsChanges(context: Context): Flow<Set<String>> =
        context.nativeSettings.data.map { decodeSeenArticleIds(it[seenArticleIdsKey].orEmpty()).toSet() }

    suspend fun markSeenArticle(context: Context, articleId: String) {
        val id = articleId.trim().take(180)
        if (id.isBlank()) return
        context.nativeSettings.edit { prefs ->
            val current = decodeSeenArticleIds(prefs[seenArticleIdsKey].orEmpty()).toMutableList()
            current.remove(id)
            current.add(id)
            prefs[seenArticleIdsKey] = JSONArray().apply {
                current.takeLast(500).forEach { put(it) }
            }.toString()
        }
    }"""
    t = once(t, old, new, "ordered local seen history methods")
    t = once(
        t,
        '            prefs[seenArticleIdsKey] = emptySet()',
        '            prefs[seenArticleIdsKey] = ""',
        "clear ordered seen history",
    )
    p.write_text(t, encoding="utf-8")

def patch_repository():
    rel = "native-android/app/src/main/java/in/newstally/app/data/NewsTallyRepository.kt"
    p = path(rel)
    t = p.read_text(encoding="utf-8")
    t = once(
        t,
        'private val ntquickFirstPageKey = stringPreferencesKey("ntquick_first_page_cache")',
        'private fun ntquickFirstPageKey(uid: String) = stringPreferencesKey("ntquick_first_page_cache_" + uid.take(96))',
        "account-scoped NTquick cache key",
    )
    t = once(
        t,
        """    suspend fun cachedShortFeed(): NewsFeedPage? {
        val raw = context.newsTallyStore.data.first()[ntquickFirstPageKey] ?: return null""",
        """    suspend fun cachedShortFeed(): NewsFeedPage? {
        val uid = runCatching { FirebaseAuth.getInstance().currentUser?.uid }
            .getOrNull()?.takeIf { it.isNotBlank() } ?: return null
        val raw = context.newsTallyStore.data.first()[ntquickFirstPageKey(uid)] ?: return null""",
        "read NTquick cache for current signed-in account",
    )
    t = once(
        t,
        """    private suspend fun saveShortFeedCache(page: NewsFeedPage) {
        val value = JSONObject().put("items", JSONArray().apply {
            page.articles.forEach { put(it.toJson()) }
        }).put("nextCursor", page.nextCursor ?: "").put("hasMore", page.hasMore)
            .put("generatedAt", page.generatedAt)
        context.newsTallyStore.edit { it[ntquickFirstPageKey] = value.toString() }
    }""",
        """    private suspend fun saveShortFeedCache(page: NewsFeedPage) {
        val uid = runCatching { FirebaseAuth.getInstance().currentUser?.uid }
            .getOrNull()?.takeIf { it.isNotBlank() } ?: return
        val key = ntquickFirstPageKey(uid)
        val value = JSONObject().put("items", JSONArray().apply {
            page.articles.forEach { put(it.toJson()) }
        }).put("nextCursor", page.nextCursor ?: "").put("hasMore", page.hasMore)
            .put("generatedAt", page.generatedAt)
        context.newsTallyStore.edit { it[key] = value.toString() }
    }""",
        "write NTquick cache for current signed-in account",
    )
    p.write_text(t, encoding="utf-8")

def patch_worker():
    rel = "workers/newstally-api/recommendations.js"
    p = path(rel)
    t = p.read_text(encoding="utf-8")
    t = once(
        t,
        """    env.DB.prepare('DELETE FROM nt_recommendation_seen WHERE last_seen_ms < ?').bind(Date.now() - 30 * 24 * 60 * 60 * 1000),""",
        """    env.DB.prepare(
      'DELETE FROM nt_recommendation_seen WHERE (user_id, content_id) IN (' +
      'SELECT user_id, content_id FROM nt_recommendation_seen ' +
      'WHERE last_seen_ms < ? ORDER BY last_seen_ms ASC LIMIT 500' +
      ')'
    ).bind(Date.now() - 30 * 24 * 60 * 60 * 1000),""",
        "bounded seen-history cleanup",
    )
    p.write_text(t, encoding="utf-8")

def patch_migration():
    rel = "workers/newstally-api/migrations/0010_recommendation_seen.sql"
    p = path(rel)
    t = p.read_text(encoding="utf-8")
    t = once(
        t,
        """CREATE INDEX IF NOT EXISTS idx_nt_recommendation_seen_user_recent
  ON nt_recommendation_seen(user_id, last_seen_ms DESC);""",
        """CREATE INDEX IF NOT EXISTS idx_nt_recommendation_seen_user_recent
  ON nt_recommendation_seen(user_id, last_seen_ms DESC);

CREATE INDEX IF NOT EXISTS idx_nt_recommendation_seen_expiry
  ON nt_recommendation_seen(last_seen_ms);""",
        "seen-history expiry index",
    )
    p.write_text(t, encoding="utf-8")

def main():
    patch_settings()
    patch_repository()
    patch_worker()
    patch_migration()
    print("Applied UID-isolated NTquick first-page cache, ordered local seen history, and bounded D1 seen-row cleanup.")
    print("Source only: no Cloudflare migration/deploy or APK build was performed by this script.")

if __name__ == "__main__":
    main()
