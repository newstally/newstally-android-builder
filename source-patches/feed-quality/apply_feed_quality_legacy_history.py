#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()
rel = "native-android/app/src/main/java/in/newstally/app/settings/NativeSettingsStore.kt"
path = root / rel
if not path.is_file():
    raise RuntimeError("Missing " + rel)
text = path.read_text(encoding="utf-8")

def once(old, new, label):
    global text
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected one anchor, found {count}")
    text = text.replace(old, new, 1)

old = """    suspend fun seenArticleIds(context: Context): Set<String> =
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
new = """    private fun mergeSeenArticleIds(seenRaw: String, legacyReadRaw: String): List<String> {
        val legacy = legacyReadRaw.split("\\\\n").filter { it.isNotBlank() }.asReversed()
        return (legacy + decodeSeenArticleIds(seenRaw)).distinct().takeLast(500)
    }

    private fun writeSeenArticleIds(prefs: androidx.datastore.preferences.core.MutablePreferences, ids: List<String>) {
        prefs[seenArticleIdsKey] = JSONArray().apply {
            ids.distinct().takeLast(500).forEach { put(it) }
        }.toString()
    }

    suspend fun seenArticleIds(context: Context): Set<String> {
        val prefs = context.nativeSettings.data.first()
        return mergeSeenArticleIds(
            prefs[seenArticleIdsKey].orEmpty(),
            prefs[readKey].orEmpty(),
        ).toSet()
    }

    fun seenArticleIdsChanges(context: Context): Flow<Set<String>> =
        context.nativeSettings.data.map { prefs ->
            mergeSeenArticleIds(prefs[seenArticleIdsKey].orEmpty(), prefs[readKey].orEmpty()).toSet()
        }

    suspend fun markSeenArticle(context: Context, articleId: String) {
        val id = articleId.trim().take(180)
        if (id.isBlank()) return
        context.nativeSettings.edit { prefs ->
            val current = mergeSeenArticleIds(
                prefs[seenArticleIdsKey].orEmpty(),
                prefs[readKey].orEmpty(),
            ).toMutableList()
            current.remove(id)
            current.add(id)
            writeSeenArticleIds(prefs, current)
        }
    }"""
once(old, new, "upgrade legacy read IDs into ordered seen history")

old = """    suspend fun markRead(context: Context, article: NewsArticle) {
        context.nativeSettings.edit { prefs ->
            val ids = prefs[readKey].orEmpty().split("\\\\n").filter { it.isNotBlank() }
            prefs[readKey] = (listOf(article.id) + ids.filterNot { it == article.id }).take(100).joinToString("\\\\n")
            val items = readArticles(prefs[readPayloadsKey].orEmpty()).toMutableList()
            items.removeAll { it.id == article.id }
            items.add(0, article)
            prefs[readPayloadsKey] = toJsonArray(items.take(100)).toString()
            val seen = (prefs[seenArticleIdsKey] ?: emptySet()).toMutableSet()
            seen.remove(article.id)
            seen.add(article.id)
            prefs[seenArticleIdsKey] = seen.toList().takeLast(500).toSet()
        }
    }

    suspend fun markRead(context: Context, articleId: String) {
        context.nativeSettings.edit { prefs ->
            val old = prefs[readKey].orEmpty().split("\\\\n").filter { it.isNotBlank() }
            prefs[readKey] = (listOf(articleId) + old.filterNot { it == articleId }).take(100).joinToString("\\\\n")
            val seen = (prefs[seenArticleIdsKey] ?: emptySet()).toMutableSet()
            seen.remove(articleId)
            seen.add(articleId)
            prefs[seenArticleIdsKey] = seen.toList().takeLast(500).toSet()
        }
    }"""
new = """    suspend fun markRead(context: Context, article: NewsArticle) {
        context.nativeSettings.edit { prefs ->
            val ids = prefs[readKey].orEmpty().split("\\\\n").filter { it.isNotBlank() }
            prefs[readKey] = (listOf(article.id) + ids.filterNot { it == article.id }).take(100).joinToString("\\\\n")
            val items = readArticles(prefs[readPayloadsKey].orEmpty()).toMutableList()
            items.removeAll { it.id == article.id }
            items.add(0, article)
            prefs[readPayloadsKey] = toJsonArray(items.take(100)).toString()
            val seen = mergeSeenArticleIds(
                prefs[seenArticleIdsKey].orEmpty(),
                prefs[readKey].orEmpty(),
            ).toMutableList()
            seen.remove(article.id)
            seen.add(article.id)
            writeSeenArticleIds(prefs, seen)
        }
    }

    suspend fun markRead(context: Context, articleId: String) {
        context.nativeSettings.edit { prefs ->
            val id = articleId.trim().take(180)
            if (id.isBlank()) return@edit
            val old = prefs[readKey].orEmpty().split("\\\\n").filter { it.isNotBlank() }
            prefs[readKey] = (listOf(id) + old.filterNot { it == id }).take(100).joinToString("\\\\n")
            val seen = mergeSeenArticleIds(
                prefs[seenArticleIdsKey].orEmpty(),
                prefs[readKey].orEmpty(),
            ).toMutableList()
            seen.remove(id)
            seen.add(id)
            writeSeenArticleIds(prefs, seen)
        }
    }"""
once(old, new, "write ordered JSON seen history from both markRead overloads")

path.write_text(text, encoding="utf-8")
print("Migrated legacy read_history_ids into ordered seen_article_ids and fixed string preference writes.")
print("Both Article and ID markRead overloads now use the same bounded 500-item ordered JSON format.")
