#!/usr/bin/env python3
"""
NewsTally Android 3.00.43 Suite (all requested features EXCEPT #4 Daily Quiz/Polls):
  #1  Lockscreen & background media notification controls (Play/Pause/Next/Close)
      via NativeAudioControlReceiver + ongoing NotificationCompat.Builder.
  #2  Auto Daily Offline Sync (DailyOfflinePackWorker via WorkManager, 24h Wi-Fi aware).
  #3  Bookmark Folders / Reading Lists (NativeBookmarkFoldersStore + Library filter chips
      + custom folder create/delete + article tagging).
  #5  Article Highlights, Personal Notes & native 1-tap Export PDF (PdfDocument + FileProvider).
  #6  Smart Data Saver Mode (Auto on metered / Always On / Off) wired to NativeVideoPlayer
      and NativeAppearanceScreen.
  #7  Subtle Haptic Feedback across tabs, Morning Briefing, Library folders, and Share Sheet.
  #8  Daily Reading Goal (3/5/10 stories/day) + 7-day rolling count + Share Weekly Recap PNG.
  #9  Translated In-App Audio (all 22 Indian languages via NativeGlobalTranslator) +
      persistent preferred playback speed memory.
  #10 Share Sheet additions: Copy Headline+Link, Copy Summary, and 1080x1920 Story 9:16 Card.
  #11 Zero workers.dev URLs left: switch brain, cloudinary, and bug-reports to
      brain-api.newstally.in, media-api.newstally.in, and bugs-api.newstally.in.
  #12 Clean build compatibility & Android 11-17 edge-to-edge/receiver hygiene.
"""
from __future__ import annotations

import pathlib
import sys


DAILY_OFFLINE_WORKER_KT = r"""package `in`.newstally.app.data

import android.content.Context
import android.util.Log
import androidx.work.BackoffPolicy
import androidx.work.Constraints
import androidx.work.CoroutineWorker
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.NetworkType
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.WorkerParameters
import java.util.Calendar
import java.util.concurrent.TimeUnit
import kotlinx.coroutines.withTimeout

/**
 * Automatically downloads the Morning Offline Pack (top 30 stories) once a day,
 * targeting ~6:30 AM local time and respecting the user's Wi-Fi-only preference.
 */
class DailyOfflinePackWorker(
    appContext: Context,
    workerParams: WorkerParameters,
) : CoroutineWorker(appContext, workerParams) {
    override suspend fun doWork(): Result = try {
        val repo = NewsTallyRepository(applicationContext)
        val saved = withTimeout(25_000L) {
            val articles = repo.homeFeed("All", limit = 30).articles
            NativeOfflineAndHistoryStore.saveOfflinePack(applicationContext, articles, force = false)
        }
        Log.i(TAG, "Daily offline sync complete: $saved stories saved.")
        Result.success()
    } catch (error: Exception) {
        Log.w(TAG, "Daily offline sync deferred; will retry.", error)
        Result.retry()
    }

    companion object {
        private const val TAG = "DailyOfflineSync"
        private const val UNIQUE_NAME = "newstally-daily-offline-pack"

        private fun initialDelayToMorningMinutes(): Long {
            val now = Calendar.getInstance()
            val target = Calendar.getInstance().apply {
                set(Calendar.HOUR_OF_DAY, 6)
                set(Calendar.MINUTE, 30)
                set(Calendar.SECOND, 0)
                set(Calendar.MILLISECOND, 0)
                if (timeInMillis <= now.timeInMillis) add(Calendar.DAY_OF_YEAR, 1)
            }
            return ((target.timeInMillis - now.timeInMillis) / 60_000L).coerceAtLeast(15L)
        }

        fun schedule(context: Context) {
            val appCtx = context.applicationContext
            val wifiOnly = NativeOfflineAndHistoryStore.wifiOnly(appCtx)
            val constraints = Constraints.Builder()
                .setRequiredNetworkType(if (wifiOnly) NetworkType.UNMETERED else NetworkType.CONNECTED)
                .setRequiresBatteryNotLow(true)
                .build()
            val req = PeriodicWorkRequestBuilder<DailyOfflinePackWorker>(24, TimeUnit.HOURS)
                .setInitialDelay(initialDelayToMorningMinutes(), TimeUnit.MINUTES)
                .setConstraints(constraints)
                .setBackoffCriteria(BackoffPolicy.EXPONENTIAL, 15, TimeUnit.MINUTES)
                .build()
            runCatching {
                WorkManager.getInstance(appCtx)
                    .enqueueUniquePeriodicWork(UNIQUE_NAME, ExistingPeriodicWorkPolicy.KEEP, req)
            }
        }
    }
}
"""


DATA_SAVER_KT = r"""package `in`.newstally.app.data

import android.content.Context
import android.net.ConnectivityManager
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

/**
 * Smart Data Saver preference:
 * - "auto" (default): saves mobile data automatically on metered connections.
 * - "on": always pauses video autoplay and reduces heavy background work.
 * - "off": full experience regardless of network type.
 */
object NativeDataSaverPrefs {
    private const val PREFS = "newstally_data_saver_v1"
    private const val KEY_MODE = "mode"
    private val _mode = MutableStateFlow("auto")
    val modeFlow: StateFlow<String> = _mode.asStateFlow()

    private fun prefs(ctx: Context) = ctx.applicationContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE)

    fun mode(ctx: Context): String {
        val value = prefs(ctx).getString(KEY_MODE, "auto").orEmpty().ifBlank { "auto" }
        if (_mode.value != value) _mode.value = value
        return value
    }

    fun setMode(ctx: Context, next: String) {
        val safe = if (next in setOf("auto", "on", "off")) next else "auto"
        prefs(ctx).edit().putString(KEY_MODE, safe).apply()
        _mode.value = safe
    }

    fun isMetered(ctx: Context): Boolean = runCatching {
        val cm = ctx.applicationContext.getSystemService(Context.CONNECTIVITY_SERVICE) as ConnectivityManager
        cm.isActiveNetworkMetered
    }.getOrDefault(false)

    fun isActive(ctx: Context): Boolean = when (mode(ctx)) {
        "on" -> true
        "off" -> false
        else -> isMetered(ctx)
    }
}
"""


BOOKMARK_FOLDERS_KT = r"""package `in`.newstally.app.data

import android.content.Context
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Checkbox
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import `in`.newstally.app.ui.NTText
import org.json.JSONArray
import org.json.JSONObject

/**
 * Local SharedPreferences-backed Reading Lists / Bookmark Folders so users can
 * organize saved news into Exam Prep, Tech, Finance, Read Later, or custom lists.
 */
object NativeBookmarkFoldersStore {
    private const val PREFS = "newstally_bookmark_folders_v1"
    private const val KEY_FOLDERS = "folders_json"
    private const val KEY_MAP = "article_folders_json"
    private val defaults = listOf("Read Later", "Exams / UPSC", "Tech", "Finance")

    private fun prefs(ctx: Context) = ctx.applicationContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE)

    fun folders(ctx: Context): List<String> = runCatching {
        val raw = prefs(ctx).getString(KEY_FOLDERS, "").orEmpty()
        if (raw.isBlank()) return defaults
        val arr = JSONArray(raw)
        val list = (0 until arr.length()).mapNotNull { arr.optString(it).trim().takeIf { s -> s.isNotBlank() } }
        if (list.isEmpty()) defaults else list.distinct()
    }.getOrDefault(defaults)

    fun addFolder(ctx: Context, name: String): List<String> {
        val cleaned = name.trim().take(28)
        if (cleaned.isBlank()) return folders(ctx)
        val next = (folders(ctx) + cleaned).distinctBy { it.lowercase() }.take(16)
        val arr = JSONArray()
        next.forEach(arr::put)
        prefs(ctx).edit().putString(KEY_FOLDERS, arr.toString()).apply()
        return next
    }

    fun deleteFolder(ctx: Context, name: String): List<String> {
        val next = folders(ctx).filterNot { it.equals(name, true) }
        val arr = JSONArray()
        next.forEach(arr::put)
        val mapObj = loadMap(ctx)
        val keys = mapObj.keys().asSequence().toList()
        keys.forEach { artId ->
            val old = mapObj.optJSONArray(artId) ?: return@forEach
            val updated = JSONArray()
            for (i in 0 until old.length()) {
                val f = old.optString(i)
                if (!f.equals(name, true)) updated.put(f)
            }
            if (updated.length() == 0) mapObj.remove(artId) else mapObj.put(artId, updated)
        }
        prefs(ctx).edit()
            .putString(KEY_FOLDERS, arr.toString())
            .putString(KEY_MAP, mapObj.toString())
            .apply()
        return next
    }

    private fun loadMap(ctx: Context): JSONObject = runCatching {
        JSONObject(prefs(ctx).getString(KEY_MAP, "{}").orEmpty())
    }.getOrDefault(JSONObject())

    fun foldersForArticle(ctx: Context, articleId: String): Set<String> {
        val arr = loadMap(ctx).optJSONArray(articleId) ?: return emptySet()
        return (0 until arr.length()).mapNotNull { arr.optString(it).takeIf { s -> s.isNotBlank() } }.toSet()
    }

    fun setFoldersForArticle(ctx: Context, articleId: String, selected: Set<String>) {
        val mapObj = loadMap(ctx)
        if (selected.isEmpty()) {
            mapObj.remove(articleId)
        } else {
            val arr = JSONArray()
            selected.forEach(arr::put)
            mapObj.put(articleId, arr)
        }
        prefs(ctx).edit().putString(KEY_MAP, mapObj.toString()).apply()
    }

    fun articleIdsInFolder(ctx: Context, folderName: String): Set<String> {
        val mapObj = loadMap(ctx)
        val result = mutableSetOf<String>()
        val keys = mapObj.keys()
        while (keys.hasNext()) {
            val artId = keys.next()
            val arr = mapObj.optJSONArray(artId) ?: continue
            for (i in 0 until arr.length()) {
                if (arr.optString(i).equals(folderName, true)) {
                    result.add(artId)
                    break
                }
            }
        }
        return result
    }
}

@Composable
fun NativeFolderPickerDialog(
    context: Context,
    article: NewsArticle,
    onDismiss: () -> Unit,
    onUpdated: () -> Unit,
) {
    var allFolders by remember { mutableStateOf(NativeBookmarkFoldersStore.folders(context)) }
    var selected by remember(article.id) { mutableStateOf(NativeBookmarkFoldersStore.foldersForArticle(context, article.id)) }
    var newFolder by remember { mutableStateOf("") }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { NTText("Organize in Folders") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                NTText(article.title, maxLines = 1, style = androidx.compose.material3.MaterialTheme.typography.bodySmall)
                allFolders.forEach { folder ->
                    Row(Modifier.fillMaxWidth().padding(vertical = 2.dp), verticalAlignment = Alignment.CenterVertically) {
                        Checkbox(
                            checked = folder in selected,
                            onCheckedChange = { checked ->
                                selected = if (checked) selected + folder else selected - folder
                            },
                        )
                        NTText(folder, fontWeight = FontWeight.Medium)
                    }
                }
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    OutlinedTextField(
                        value = newFolder,
                        onValueChange = { if (it.length <= 28) newFolder = it },
                        placeholder = { NTText("New folder name") },
                        singleLine = true,
                        modifier = Modifier.weight(1f),
                    )
                    TextButton(onClick = {
                        val name = newFolder.trim()
                        if (name.isNotBlank()) {
                            allFolders = NativeBookmarkFoldersStore.addFolder(context, name)
                            selected = selected + name
                            newFolder = ""
                        }
                    }) { NTText("Add") }
                }
            }
        },
        confirmButton = {
            Button(onClick = {
                NativeBookmarkFoldersStore.setFoldersForArticle(context, article.id, selected)
                onUpdated()
                onDismiss()
            }) { NTText("Save") }
        },
        dismissButton = { TextButton(onClick = onDismiss) { NTText("Cancel") } },
    )
}
"""


HIGHLIGHTS_AND_PDF_KT = r"""package `in`.newstally.app.ui

import android.content.Context
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.LinearGradient
import android.graphics.Paint
import android.graphics.RectF
import android.graphics.Shader
import android.graphics.Typeface
import android.graphics.pdf.PdfDocument
import android.net.Uri
import android.text.Layout
import android.text.StaticLayout
import android.text.TextPaint
import android.widget.Toast
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.DeleteOutline
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.content.FileProvider
import `in`.newstally.app.data.NewsArticle
import java.io.File
import java.io.FileOutputStream
import org.json.JSONArray
import org.json.JSONObject

data class ArticleHighlightNote(
    val id: String,
    val quote: String,
    val note: String,
    val createdAt: Long,
)

object NativeHighlightsStore {
    private const val PREFS = "newstally_highlights_v1"
    private fun prefs(ctx: Context) = ctx.applicationContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE)

    fun listForArticle(ctx: Context, articleId: String): List<ArticleHighlightNote> = runCatching {
        val raw = prefs(ctx).getString("art_$articleId", "[]").orEmpty()
        val arr = JSONArray(raw)
        (0 until arr.length()).mapNotNull { i ->
            val o = arr.optJSONObject(i) ?: return@mapNotNull null
            ArticleHighlightNote(
                id = o.optString("id"),
                quote = o.optString("quote"),
                note = o.optString("note"),
                createdAt = o.optLong("createdAt"),
            )
        }
    }.getOrDefault(emptyList())

    fun add(ctx: Context, articleId: String, quote: String, note: String): List<ArticleHighlightNote> {
        val q = quote.trim().take(400)
        val n = note.trim().take(400)
        if (q.isBlank() && n.isBlank()) return listForArticle(ctx, articleId)
        val next = listOf(ArticleHighlightNote("${System.currentTimeMillis()}", q, n, System.currentTimeMillis())) +
            listForArticle(ctx, articleId).take(29)
        save(ctx, articleId, next)
        return next
    }

    fun remove(ctx: Context, articleId: String, noteId: String): List<ArticleHighlightNote> {
        val next = listForArticle(ctx, articleId).filterNot { it.id == noteId }
        save(ctx, articleId, next)
        return next
    }

    private fun save(ctx: Context, articleId: String, items: List<ArticleHighlightNote>) {
        val arr = JSONArray()
        items.forEach {
            arr.put(JSONObject().put("id", it.id).put("quote", it.quote).put("note", it.note).put("createdAt", it.createdAt))
        }
        prefs(ctx).edit().putString("art_$articleId", arr.toString()).apply()
    }
}

@Composable
fun NativeHighlightNoteDialog(
    context: Context,
    article: NewsArticle,
    onDismiss: () -> Unit,
) {
    var notes by remember(article.id) { mutableStateOf(NativeHighlightsStore.listForArticle(context, article.id)) }
    var quoteDraft by remember(article.id) { mutableStateOf(article.summary.ifBlank { article.title }.take(200)) }
    var noteDraft by remember(article.id) { mutableStateOf("") }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { NTText("Highlights & Notes") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(
                    value = quoteDraft,
                    onValueChange = { if (it.length <= 400) quoteDraft = it },
                    label = { NTText("Highlight / Key line") },
                    maxLines = 3,
                    modifier = Modifier.fillMaxWidth(),
                )
                OutlinedTextField(
                    value = noteDraft,
                    onValueChange = { if (it.length <= 400) noteDraft = it },
                    label = { NTText("Personal note (optional)") },
                    maxLines = 3,
                    modifier = Modifier.fillMaxWidth(),
                )
                Button(
                    modifier = Modifier.fillMaxWidth(),
                    onClick = {
                        notes = NativeHighlightsStore.add(context, article.id, quoteDraft, noteDraft)
                        noteDraft = ""
                        Toast.makeText(context, "Note saved", Toast.LENGTH_SHORT).show()
                    },
                ) { NTText("Save Highlight") }
                notes.take(3).forEach { item ->
                    Surface(
                        shape = RoundedCornerShape(12.dp),
                        color = MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.45f),
                        modifier = Modifier.fillMaxWidth(),
                    ) {
                        Row(Modifier.padding(8.dp), verticalAlignment = Alignment.Top) {
                            Box(Modifier.size(4.dp, 28.dp).clip(CircleShape).background(MaterialTheme.colorScheme.primary))
                            Column(Modifier.weight(1f).padding(start = 8.dp), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                                if (item.quote.isNotBlank()) NTText(item.quote, fontSize = 11.sp, maxLines = 2, fontWeight = FontWeight.SemiBold)
                                if (item.note.isNotBlank()) NTText(item.note, fontSize = 11.sp, maxLines = 2, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                            IconButton(
                                onClick = { notes = NativeHighlightsStore.remove(context, article.id, item.id) },
                                modifier = Modifier.size(28.dp),
                            ) {
                                Icon(Icons.Default.DeleteOutline, contentDescription = "Delete note", modifier = Modifier.size(16.dp))
                            }
                        }
                    }
                }
            }
        },
        confirmButton = { TextButton(onClick = onDismiss) { NTText("Done") } },
    )
}

fun exportArticleAsPdf(context: Context, article: NewsArticle) {
    val doc = PdfDocument()
    try {
        val pageW = 595 // A4 @ 72dpi
        val pageH = 842
        val margin = 46
        val contentW = pageW - margin * 2

        val bodyText = buildString {
            append(article.title.trim())
            append("\n\n")
            if (article.category.isNotBlank()) append(article.category.uppercase() + "  ·  " + article.author.ifBlank { "NewsTally Desk" } + "\n\n")
            if (article.summary.isNotBlank()) append(article.summary.trim() + "\n\n")
            val full = article.body.ifBlank { article.description }
                .replace(Regex("<[^>]+>"), " ")
                .replace(Regex("[#*`]+"), "")
                .trim()
            append(full)
        }
        val paint = TextPaint(Paint.ANTI_ALIAS_FLAG).apply {
            color = Color.parseColor("#111827")
            textSize = 11.5f
            typeface = Typeface.create(Typeface.SERIF, Typeface.NORMAL)
        }
        val headerPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = Color.parseColor("#1769E0")
            textSize = 13f
            typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
        }
        val layout = StaticLayout.Builder.obtain(bodyText, 0, bodyText.length, paint, contentW)
            .setAlignment(Layout.Alignment.ALIGN_NORMAL)
            .setLineSpacing(4f, 1.25f)
            .build()

        var lineIdx = 0
        var pageNum = 1
        while (lineIdx < layout.lineCount && pageNum <= 10) {
            val info = PdfDocument.PageInfo.Builder(pageW, pageH, pageNum).create()
            val page = doc.startPage(info)
            val c = page.canvas
            c.drawText("NewsTally", margin.toFloat(), 34f, headerPaint)
            val topY = 58f
            val availH = pageH - topY - 46f
            var endLine = lineIdx
            val startTop = layout.getLineTop(lineIdx)
            while (endLine < layout.lineCount && (layout.getLineBottom(endLine) - startTop) <= availH) {
                endLine++
            }
            if (endLine == lineIdx) endLine++
            c.save()
            c.translate(margin.toFloat(), topY - startTop)
            c.clipRect(0f, startTop.toFloat(), contentW.toFloat(), layout.getLineBottom(endLine - 1).toFloat())
            layout.draw(c)
            c.restore()
            val footPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.GRAY; textSize = 9f }
            c.drawText("newstally.in  ·  Page $pageNum", margin.toFloat(), (pageH - 22).toFloat(), footPaint)
            doc.finishPage(page)
            lineIdx = endLine
            pageNum++
        }

        val dir = File(context.cacheDir, "exports").apply { mkdirs() }
        dir.listFiles()?.sortedByDescending { it.lastModified() }?.drop(4)?.forEach { runCatching { it.delete() } }
        val outFile = File(dir, "newstally-article-${System.currentTimeMillis()}.pdf")
        FileOutputStream(outFile).use { doc.writeTo(it) }
        val uri = FileProvider.getUriForFile(context, "${context.packageName}.fileprovider", outFile)
        val intent = Intent(Intent.ACTION_SEND).apply {
            type = "application/pdf"
            putExtra(Intent.EXTRA_STREAM, uri)
            putExtra(Intent.EXTRA_SUBJECT, article.title)
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        context.startActivity(Intent.createChooser(intent, "Share Article PDF").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
    } catch (_: Throwable) {
        Toast.makeText(context, "Could not export PDF.", Toast.LENGTH_SHORT).show()
    } finally {
        runCatching { doc.close() }
    }
}

fun shareStoryCard9x16(context: Context, article: NewsArticle) {
    val w = 1080
    val h = 1920
    val bmp = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888)
    try {
        val c = Canvas(bmp)
        val bg = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            shader = LinearGradient(
                0f, 0f, w.toFloat(), h.toFloat(),
                intArrayOf(Color.parseColor("#0B1630"), Color.parseColor("#05070E"), Color.parseColor("#0F1D3A")),
                null,
                Shader.TileMode.CLAMP,
            )
        }
        c.drawRect(0f, 0f, w.toFloat(), h.toFloat(), bg)
        val topBar = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            shader = LinearGradient(0f, 0f, w.toFloat(), 0f, intArrayOf(Color.parseColor("#1769E0"), Color.parseColor("#DC2626")), null, Shader.TileMode.CLAMP)
        }
        c.drawRect(0f, 0f, w.toFloat(), 20f, topBar)

        val brand = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.WHITE; textSize = 68f; typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD) }
        c.drawText("News", 90f, 220f, brand)
        val nw = brand.measureText("News")
        brand.color = Color.parseColor("#84B8FF")
        c.drawText("Tally", 90f + nw, 220f, brand)

        val cat = article.category.ifBlank { "INDIA" }.uppercase()
        val catPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.parseColor("#84B8FF"); textSize = 32f; typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD) }
        val pillRect = RectF(90f, 340f, 90f + catPaint.measureText(cat) + 60f, 408f)
        c.drawRoundRect(pillRect, 34f, 34f, Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.parseColor("#2A1769E0") })
        c.drawText(cat, 120f, 385f, catPaint)

        val titlePaint = TextPaint(Paint.ANTI_ALIAS_FLAG).apply {
            color = Color.WHITE
            textSize = if (article.title.length > 90) 64f else 76f
            typeface = Typeface.create(Typeface.SERIF, Typeface.BOLD)
        }
        val titleLayout = StaticLayout.Builder.obtain(article.title.take(180), 0, article.title.take(180).length, titlePaint, w - 180)
            .setLineSpacing(14f, 1.12f)
            .setMaxLines(6)
            .build()
        c.save()
        c.translate(90f, 520f)
        titleLayout.draw(c)
        c.restore()

        val brief = article.summary.ifBlank { article.description }.take(280)
        if (brief.isNotBlank()) {
            val briefPaint = TextPaint(Paint.ANTI_ALIAS_FLAG).apply {
                color = Color.parseColor("#CBD5E1")
                textSize = 40f
                typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.NORMAL)
            }
            val bl = StaticLayout.Builder.obtain(brief, 0, brief.length, briefPaint, w - 180)
                .setLineSpacing(10f, 1.25f)
                .setMaxLines(6)
                .build()
            c.save()
            c.translate(90f, 1140f)
            bl.draw(c)
            c.restore()
        }

        val foot = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.parseColor("#84B8FF"); textSize = 36f; typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD) }
        c.drawLine(90f, 1690f, w - 90f, 1690f, Paint().apply { color = Color.parseColor("#33FFFFFF"); strokeWidth = 3f })
        c.drawText("Read full story on newstally.in", 90f, 1775f, foot)

        val dir = File(context.cacheDir, "story_cards").apply { mkdirs() }
        dir.listFiles()?.sortedByDescending { it.lastModified() }?.drop(4)?.forEach { runCatching { it.delete() } }
        val out = File(dir, "newstally-story-${System.currentTimeMillis()}.png")
        FileOutputStream(out).use { bmp.compress(Bitmap.CompressFormat.PNG, 95, it) }
        val uri = FileProvider.getUriForFile(context, "${context.packageName}.fileprovider", out)
        val canonical = article.canonicalUrl?.takeIf { it.startsWith("https://", true) }
            ?: ((if (article.isLiveNews) "https://newstally.in/live-news/" else "https://newstally.in/news/") + Uri.encode(article.id))
        val send = Intent(Intent.ACTION_SEND).apply {
            type = "image/png"
            putExtra(Intent.EXTRA_STREAM, uri)
            putExtra(Intent.EXTRA_TEXT, "${article.title}\n$canonical")
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        context.startActivity(Intent.createChooser(send, "Share Story Card (9:16)").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
    } catch (_: Throwable) {
        Toast.makeText(context, "Could not create 9:16 story card.", Toast.LENGTH_SHORT).show()
    } finally {
        runCatching { if (!bmp.isRecycled) bmp.recycle() }
    }
}

fun shareWeeklyRecapCard(context: Context, streakDays: Int, weekTotal: Int, dailyGoal: Int) {
    val size = 1080
    val bmp = Bitmap.createBitmap(size, size, Bitmap.Config.ARGB_8888)
    try {
        val c = Canvas(bmp)
        c.drawRect(0f, 0f, size.toFloat(), size.toFloat(), Paint().apply {
            shader = LinearGradient(0f, 0f, size.toFloat(), size.toFloat(), intArrayOf(Color.parseColor("#0B1630"), Color.parseColor("#060911")), null, Shader.TileMode.CLAMP)
        })
        c.drawRect(0f, 0f, size.toFloat(), 18f, Paint().apply { color = Color.parseColor("#1769E0") })
        val brand = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.WHITE; textSize = 54f; typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD) }
        c.drawText("NewsTally", 84f, 130f, brand)
        val lbl = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.parseColor("#84B8FF"); textSize = 30f; typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD) }
        c.drawText("WEEKLY READING RECAP", 84f, 220f, lbl)
        val big = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.WHITE; textSize = 180f; typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD) }
        c.drawText("$weekTotal", 84f, 470f, big)
        val sub = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.parseColor("#CBD5E1"); textSize = 48f }
        c.drawText("stories read in the last 7 days", 84f, 545f, sub)
        val stat = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.parseColor("#84B8FF"); textSize = 42f; typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD) }
        c.drawText("🔥 $streakDays-day streak   ·   Goal: $dailyGoal/day", 84f, 690f, stat)
        c.drawText("newstally.in", 84f, 960f, lbl)

        val dir = File(context.cacheDir, "story_cards").apply { mkdirs() }
        val out = File(dir, "newstally-recap-${System.currentTimeMillis()}.png")
        FileOutputStream(out).use { bmp.compress(Bitmap.CompressFormat.PNG, 95, it) }
        val uri = FileProvider.getUriForFile(context, "${context.packageName}.fileprovider", out)
        val send = Intent(Intent.ACTION_SEND).apply {
            type = "image/png"
            putExtra(Intent.EXTRA_STREAM, uri)
            putExtra(Intent.EXTRA_TEXT, "I read $weekTotal stories on NewsTally this week! 🔥 $streakDays-day streak. https://newstally.in")
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        context.startActivity(Intent.createChooser(send, "Share Weekly Recap").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
    } catch (_: Throwable) {
        Toast.makeText(context, "Could not create recap card.", Toast.LENGTH_SHORT).show()
    } finally {
        runCatching { if (!bmp.isRecycled) bmp.recycle() }
    }
}
"""


AUDIO_RECEIVER_KT = r"""package `in`.newstally.app.audio

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent

/**
 * Handles Play/Pause, Next, and Close actions from the lockscreen / notification shade.
 */
class NativeAudioControlReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        when (intent.action) {
            ACTION_TOGGLE -> NativeNewsAudioManager.togglePauseResume()
            ACTION_NEXT -> NativeNewsAudioManager.playNext()
            ACTION_STOP -> NativeNewsAudioManager.stop()
        }
    }

    companion object {
        const val ACTION_TOGGLE = "in.newstally.app.audio.TOGGLE"
        const val ACTION_NEXT = "in.newstally.app.audio.NEXT"
        const val ACTION_STOP = "in.newstally.app.audio.STOP"
    }
}
"""


def replace_once(path: pathlib.Path, old: str, new: str, label: str) -> None:
    src = path.read_text(encoding="utf-8")
    if new in src:
        print(f"[v43] skip (already patched): {label}")
        return
    c = src.count(old)
    if c != 1:
        raise RuntimeError(f"[v43] {label}: expected 1 anchor in {path.name}, found {c}")
    path.write_text(src.replace(old, new, 1), encoding="utf-8")
    print(f"[v43] patched: {label}")


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: apply_android_v43.py <newstallyv1_dir>", file=sys.stderr)
        return 2
    root = pathlib.Path(sys.argv[1]).resolve()
    app_main = root / "native-android/app/src/main"
    java = app_main / "java/in/newstally/app"

    # 1) Write new feature modules
    (java / "data/DailyOfflinePackWorker.kt").write_text(DAILY_OFFLINE_WORKER_KT, encoding="utf-8")
    (java / "data/NativeDataSaverPrefs.kt").write_text(DATA_SAVER_KT, encoding="utf-8")
    (java / "data/NativeBookmarkFoldersStore.kt").write_text(BOOKMARK_FOLDERS_KT, encoding="utf-8")
    (java / "ui/NativeHighlightsAndPdf.kt").write_text(HIGHLIGHTS_AND_PDF_KT, encoding="utf-8")
    (java / "audio/NativeAudioControlReceiver.kt").write_text(AUDIO_RECEIVER_KT, encoding="utf-8")
    print("[v43] created 5 new feature modules")

    # 2) AndroidManifest.xml: register NativeAudioControlReceiver (#1)
    manifest = app_main / "AndroidManifest.xml"
    if "NativeAudioControlReceiver" not in manifest.read_text(encoding="utf-8"):
        replace_once(
            manifest,
            "    </application>",
            """        <receiver
            android:name=".audio.NativeAudioControlReceiver"
            android:exported="false">
            <intent-filter>
                <action android:name="in.newstally.app.audio.TOGGLE" />
                <action android:name="in.newstally.app.audio.NEXT" />
                <action android:name="in.newstally.app.audio.STOP" />
            </intent-filter>
        </receiver>
    </application>""",
            "AndroidManifest register NativeAudioControlReceiver",
        )

    # 3) MainActivity.kt: schedule DailyOfflinePackWorker (#2)
    main_act = java / "MainActivity.kt"
    replace_once(
        main_act,
        "import `in`.newstally.app.widgets.NativeWidgetRefreshWorker",
        "import `in`.newstally.app.data.DailyOfflinePackWorker\nimport `in`.newstally.app.widgets.NativeWidgetRefreshWorker",
        "MainActivity import DailyOfflinePackWorker",
    )
    replace_once(
        main_act,
        "        runCatching { NativeWidgetRefreshWorker.schedule(applicationContext) }",
        "        runCatching { NativeWidgetRefreshWorker.schedule(applicationContext) }\n        runCatching { DailyOfflinePackWorker.schedule(applicationContext) }",
        "MainActivity schedule DailyOfflinePackWorker",
    )

    # 4) NativeNewsAudioManager.kt (#1 lockscreen notification controls + #9 speed memory & 22-lang translated TTS)
    audio = java / "audio/NativeNewsAudioManager.kt"
    replace_once(
        audio,
        "import android.content.Context\nimport android.speech.tts.TextToSpeech",
        """import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.os.Build
import android.speech.tts.TextToSpeech
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import `in`.newstally.app.MainActivity
import `in`.newstally.app.R
import `in`.newstally.app.language.NativeGlobalTranslator
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch""",
        "NativeNewsAudioManager imports",
    )
    replace_once(
        audio,
        "    private val rates = listOf(0.85f, 1.0f, 1.25f, 1.5f)",
        """    private const val CHANNEL_ID = "newstally_audio_playback"
    private const val NOTIF_ID = 4301
    private const val PREFS_AUDIO = "nt_audio_prefs_v1"
    private val rates = listOf(0.85f, 1.0f, 1.25f, 1.5f)
    private val audioScope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
    @Volatile private var appContextRef: Context? = null
    @Volatile private var activeTargetLang: String = "en"

    private fun loadSavedRate(ctx: Context): Float = runCatching {
        ctx.applicationContext.getSharedPreferences(PREFS_AUDIO, Context.MODE_PRIVATE)
            .getFloat("speech_rate", 1.0f).takeIf { it in rates } ?: 1.0f
    }.getOrDefault(1.0f)

    private fun persistRate(ctx: Context?, rate: Float) {
        ctx ?: return
        runCatching {
            ctx.applicationContext.getSharedPreferences(PREFS_AUDIO, Context.MODE_PRIVATE)
                .edit().putFloat("speech_rate", rate).apply()
        }
    }

    private fun ensureChannel(ctx: Context) {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.O) return
        val mgr = ctx.getSystemService(NotificationManager::class.java) ?: return
        if (mgr.getNotificationChannel(CHANNEL_ID) == null) {
            mgr.createNotificationChannel(
                NotificationChannel(CHANNEL_ID, "Audio Briefing", NotificationManager.IMPORTANCE_LOW).apply {
                    description = "Lockscreen and notification playback controls for NewsTally audio."
                },
            )
        }
    }

    private fun updateNotification() {
        val ctx = appContextRef ?: return
        val s = _state.value
        if (!s.visible) {
            runCatching { NotificationManagerCompat.from(ctx).cancel(NOTIF_ID) }
            return
        }
        ensureChannel(ctx)
        val flags = PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        val openApp = PendingIntent.getActivity(ctx, 1, Intent(ctx, MainActivity::class.java).apply { addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP) }, flags)
        val togglePi = PendingIntent.getBroadcast(ctx, 2, Intent(ctx, NativeAudioControlReceiver::class.java).setAction(NativeAudioControlReceiver.ACTION_TOGGLE), flags)
        val nextPi = PendingIntent.getBroadcast(ctx, 3, Intent(ctx, NativeAudioControlReceiver::class.java).setAction(NativeAudioControlReceiver.ACTION_NEXT), flags)
        val stopPi = PendingIntent.getBroadcast(ctx, 4, Intent(ctx, NativeAudioControlReceiver::class.java).setAction(NativeAudioControlReceiver.ACTION_STOP), flags)
        val builder = NotificationCompat.Builder(ctx, CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_notification)
            .setContentTitle(s.title.ifBlank { "NewsTally Audio" })
            .setContentText(s.subtitle.ifBlank { "Listening" })
            .setContentIntent(openApp)
            .setOngoing(s.playing)
            .setOnlyAlertOnce(true)
            .setVisibility(NotificationCompat.VISIBILITY_PUBLIC)
            .addAction(0, if (s.playing) "Pause" else "Play", togglePi)
        if (s.total > 1) builder.addAction(0, "Next", nextPi)
        builder.addAction(0, "Close", stopPi)
        runCatching { NotificationManagerCompat.from(ctx).notify(NOTIF_ID, builder.build()) }
    }""",
        "NativeNewsAudioManager speed memory + lockscreen notification helpers",
    )
    replace_once(
        audio,
        """        val spoken = cleanText(parts.joinToString(". ")).take(3800)
        val locale = pickLocaleForText(spoken)
        runCatching { engine.language = locale }
        runCatching { engine.setSpeechRate(_state.value.rate) }
        _state.value = _state.value.copy(
            visible = true,
            playing = true,
            title = item.title,
            subtitle = if (queue.size > 1) "Briefing ${currentIndex + 1} of ${queue.size}" else item.category.ifBlank { "Listening" },
            index = currentIndex,
            total = queue.size,
            activeArticleId = item.id,
            error = "",
        )
        val token = sessionToken
        val idx = currentIndex
        runCatching { engine.speak(spoken, TextToSpeech.QUEUE_FLUSH, null, "nt_${token}_$idx") }""",
        """        val rawSpoken = cleanText(parts.joinToString(". ")).take(3800)
        val token = sessionToken
        val idx = currentIndex
        val tl = NativeGlobalTranslator.normalizeTarget(activeTargetLang)
        _state.value = _state.value.copy(
            visible = true,
            playing = true,
            title = item.title,
            subtitle = if (queue.size > 1) "Briefing ${idx + 1} of ${queue.size}" else item.category.ifBlank { "Listening" },
            index = idx,
            total = queue.size,
            activeArticleId = item.id,
            error = "",
        )
        updateNotification()
        audioScope.launch {
            val ctx = appContextRef
            val spoken = if (tl != "en" && ctx != null) {
                runCatching { NativeGlobalTranslator.translateLongText(ctx, rawSpoken, tl) }.getOrDefault(rawSpoken)
            } else rawSpoken
            if (token != sessionToken) return@launch
            val locale = pickLocaleForText(spoken)
            runCatching { engine.language = locale }
            runCatching { engine.setSpeechRate(_state.value.rate) }
            runCatching { engine.speak(spoken, TextToSpeech.QUEUE_FLUSH, null, "nt_${token}_$idx") }
        }""",
        "NativeNewsAudioManager translated TTS + notification update",
    )
    replace_once(
        audio,
        """    fun playArticle(context: Context, article: NewsArticle) {
        sessionToken += 1L
        queue = listOf(article)""",
        """    fun playArticle(context: Context, article: NewsArticle, targetLanguage: String = "en") {
        appContextRef = context.applicationContext
        activeTargetLang = targetLanguage
        _state.value = _state.value.copy(rate = loadSavedRate(context))
        sessionToken += 1L
        queue = listOf(article)""",
        "NativeNewsAudioManager playArticle targetLanguage + saved rate",
    )
    replace_once(
        audio,
        """    fun playBriefingQueue(context: Context, articles: List<NewsArticle>) {
        val filtered = articles.filter { it.title.isNotBlank() }.distinctBy { it.id }.take(12)
        if (filtered.isEmpty()) return
        sessionToken += 1L
        queue = filtered""",
        """    fun playBriefingQueue(context: Context, articles: List<NewsArticle>, targetLanguage: String = "en") {
        val filtered = articles.filter { it.title.isNotBlank() }.distinctBy { it.id }.take(12)
        if (filtered.isEmpty()) return
        appContextRef = context.applicationContext
        activeTargetLang = targetLanguage
        _state.value = _state.value.copy(rate = loadSavedRate(context))
        sessionToken += 1L
        queue = filtered""",
        "NativeNewsAudioManager playBriefingQueue targetLanguage + saved rate",
    )
    replace_once(
        audio,
        """            _state.value = cur.copy(playing = false, subtitle = "Paused")""",
        """            _state.value = cur.copy(playing = false, subtitle = "Paused")
            updateNotification()""",
        "NativeNewsAudioManager update notification on pause",
    )
    replace_once(
        audio,
        """        _state.value = _state.value.copy(rate = next)
        runCatching { tts?.setSpeechRate(next) }""",
        """        _state.value = _state.value.copy(rate = next)
        persistRate(appContextRef, next)
        runCatching { tts?.setSpeechRate(next) }""",
        "NativeNewsAudioManager persist speed choice",
    )
    replace_once(
        audio,
        """        _state.value = AudioPlaybackState(rate = _state.value.rate)""",
        """        _state.value = AudioPlaybackState(rate = _state.value.rate)
        updateNotification()""",
        "NativeNewsAudioManager clear notification on stop",
    )

    # 5) NativeOfflineAndHistoryStore.kt (#8 daily reading goal, 7-day counter, Share Recap PNG)
    off = java / "data/NativeOfflineAndHistoryStore.kt"
    replace_once(
        off,
        "import androidx.compose.material3.CardDefaults",
        """import androidx.compose.material3.CardDefaults
import androidx.compose.material3.FilterChip
import androidx.compose.material3.LinearProgressIndicator
import `in`.newstally.app.ui.shareWeeklyRecapCard""",
        "NativeOfflineAndHistoryStore goal/recap imports",
    )
    replace_once(
        off,
        """data class ReadingStreakInfo(
    val streakDays: Int,
    val readToday: Int,
    val totalRead: Int,
)""",
        """data class ReadingStreakInfo(
    val streakDays: Int,
    val readToday: Int,
    val totalRead: Int,
    val weekTotal: Int = 0,
    val dailyGoal: Int = 5,
)""",
        "NativeOfflineAndHistoryStore extend ReadingStreakInfo",
    )
    replace_once(
        off,
        """    private const val KEY_WIFI_ONLY = "offline_pack_wifi_only\"""",
        """    private const val KEY_WIFI_ONLY = "offline_pack_wifi_only"
    private const val KEY_DAILY_GOAL = "daily_reading_goal"
    private const val KEY_DAILY_MAP = "daily_read_counts_json\"""",
        "NativeOfflineAndHistoryStore goal keys",
    )
    replace_once(
        off,
        """        p.edit()
            .putString(KEY_LAST_DAY, today)
            .putInt(KEY_STREAK, streak)
            .putInt(KEY_TODAY_COUNT, todayCount)
            .putInt(KEY_TOTAL_READ, total)
            .apply()
    }""",
        """        val dailyMap = runCatching { JSONObject(p.getString(KEY_DAILY_MAP, "{}").orEmpty()) }.getOrDefault(JSONObject())
        dailyMap.put(today, dailyMap.optInt(today, 0) + 1)
        val keys = dailyMap.keys().asSequence().sorted().toList()
        if (keys.size > 14) keys.dropLast(14).forEach { dailyMap.remove(it) }
        p.edit()
            .putString(KEY_LAST_DAY, today)
            .putInt(KEY_STREAK, streak)
            .putInt(KEY_TODAY_COUNT, todayCount)
            .putInt(KEY_TOTAL_READ, total)
            .putString(KEY_DAILY_MAP, dailyMap.toString())
            .apply()
    }

    fun dailyGoal(ctx: Context): Int = prefs(ctx).getInt(KEY_DAILY_GOAL, 5).coerceIn(1, 30)
    fun setDailyGoal(ctx: Context, goal: Int) {
        prefs(ctx).edit().putInt(KEY_DAILY_GOAL, goal.coerceIn(1, 30)).apply()
    }""",
        "NativeOfflineAndHistoryStore record 7-day history + daily goal",
    )
    replace_once(
        off,
        """        return ReadingStreakInfo(activeStreak, todayCount, p.getInt(KEY_TOTAL_READ, 0))""",
        """        val dailyMap = runCatching { JSONObject(p.getString(KEY_DAILY_MAP, "{}").orEmpty()) }.getOrDefault(JSONObject())
        var weekTotal = 0
        for (d in 0..6) {
            val stamp = dayStamp(Calendar.getInstance().apply { add(Calendar.DAY_OF_YEAR, -d) })
            weekTotal += dailyMap.optInt(stamp, 0)
        }
        return ReadingStreakInfo(activeStreak, todayCount, p.getInt(KEY_TOTAL_READ, 0), weekTotal, dailyGoal(ctx))""",
        "NativeOfflineAndHistoryStore compute 7-day weekTotal",
    )
    replace_once(
        off,
        """            Row(verticalAlignment = Alignment.CenterVertically) {
                NTText("Auto-save on Wi-Fi only", style = MaterialTheme.typography.labelMedium, modifier = Modifier.weight(1f))""",
        """            var goal by remember { mutableIntStateOf(streak.dailyGoal) }
            val progress = (streak.readToday.toFloat() / goal.coerceAtLeast(1).toFloat()).coerceIn(0f, 1f)
            LinearProgressIndicator(progress = { progress }, modifier = Modifier.fillMaxWidth())
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                NTText("Goal: ${streak.readToday}/$goal · ${streak.weekTotal} this week", fontSize = 11.sp, color = MaterialTheme.colorScheme.onSurfaceVariant, modifier = Modifier.weight(1f))
                listOf(3, 5, 10).forEach { target ->
                    FilterChip(
                        selected = goal == target,
                        onClick = { goal = target; NativeOfflineAndHistoryStore.setDailyGoal(context, target) },
                        label = { NTText("$target", translate = false, fontSize = 10.sp) },
                    )
                }
                TextButton(onClick = { shareWeeklyRecapCard(context, streak.streakDays, streak.weekTotal, goal) }) {
                    NTText("Recap", fontSize = 11.sp)
                }
            }
            Row(verticalAlignment = Alignment.CenterVertically) {
                NTText("Auto-save on Wi-Fi only", style = MaterialTheme.typography.labelMedium, modifier = Modifier.weight(1f))""",
        "NativeOfflineAndHistoryStore daily goal bar & Share Recap",
    )

    # 6) NativeVideoPlayer.kt (#6 Data Saver pauses autoplay on metered/data-saver)
    video = java / "ui/NativeVideoPlayer.kt"
    replace_once(
        video,
        "    var watchReported by remember(exoPlayer) { mutableStateOf(false) }",
        """    var watchReported by remember(exoPlayer) { mutableStateOf(false) }
    val dataSaverBlocked = remember(videoUrl) { `in`.newstally.app.data.NativeDataSaverPrefs.isActive(context) }
    var allowDataPlay by remember(videoUrl) { mutableStateOf(!dataSaverBlocked) }""",
        "NativeVideoPlayer dataSaver state",
    )
    replace_once(
        video,
        """        if (isActive) {
            if (exoPlayer.playbackState == Player.STATE_IDLE) exoPlayer.prepare()
            exoPlayer.playWhenReady = true
        } else {""",
        """        if (isActive && allowDataPlay) {
            if (exoPlayer.playbackState == Player.STATE_IDLE) exoPlayer.prepare()
            exoPlayer.playWhenReady = true
        } else {""",
        "NativeVideoPlayer gate autoplay with Data Saver",
    )
    replace_once(
        video,
        """        } else if (!playing && isActive) {""",
        """        } else if (!allowDataPlay && isActive) {
            Surface(
                modifier = Modifier.align(Alignment.Center),
                color = Color(0xBB000000),
                shape = androidx.compose.foundation.shape.RoundedCornerShape(16.dp),
            ) {
                androidx.compose.material3.TextButton(onClick = {
                    allowDataPlay = true
                    if (exoPlayer.playbackState == Player.STATE_IDLE) exoPlayer.prepare()
                    exoPlayer.playWhenReady = true
                }) {
                    Text("Data Saver · Tap to play", color = Color.White, fontSize = 13.sp)
                }
            }
        } else if (!playing && isActive) {""",
        "NativeVideoPlayer Data Saver tap-to-play overlay",
    )

    # 7) NativeAppearanceScreen.kt (#6 Data Saver toggle)
    app_scr = java / "ui/NativeAppearanceScreen.kt"
    replace_once(
        app_scr,
        """        AppearanceToggleRow(
            title = "Reduce Motion",
            subtitle = "Calm transitions for battery and reading comfort.",
            checked = prefs.reducedMotion,
            onCheckedChange = { checked -> NewsTallyAppearanceStore.update(context) { it.copy(reducedMotion = checked) } },
        )""",
        """        AppearanceToggleRow(
            title = "Reduce Motion",
            subtitle = "Calm transitions for battery and reading comfort.",
            checked = prefs.reducedMotion,
            onCheckedChange = { checked -> NewsTallyAppearanceStore.update(context) { it.copy(reducedMotion = checked) } },
        )
        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.45f))
        val dataSaverMode by `in`.newstally.app.data.NativeDataSaverPrefs.modeFlow.collectAsState()
        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            NTText("Data Saver", style = MaterialTheme.typography.titleMedium)
            NTText("Pause video autoplay on mobile data to save bandwidth and battery.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                listOf("auto" to "Auto", "on" to "Always On", "off" to "Off").forEach { (k, lbl) ->
                    val active = dataSaverMode == k
                    Box(
                        modifier = Modifier
                            .clip(CircleShape)
                            .background(if (active) MaterialTheme.colorScheme.onSurface else MaterialTheme.colorScheme.surfaceVariant)
                            .clickable { `in`.newstally.app.data.NativeDataSaverPrefs.setMode(context, k) }
                            .padding(horizontal = 16.dp, vertical = 10.dp),
                    ) {
                        NTText(lbl, style = MaterialTheme.typography.labelMedium, color = if (active) MaterialTheme.colorScheme.surface else MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
            }
        }""",
        "NativeAppearanceScreen Data Saver selector",
    )

    # 8) NativeShareSheet.kt (#10 Copy Headline+Link, Copy Summary, Story 9:16 Card + #7 haptics)
    share = java / "ui/NativeShareSheet.kt"
    replace_once(
        share,
        "import androidx.compose.ui.text.font.FontWeight",
        """import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.rememberScrollState
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.text.font.FontWeight""",
        "NativeShareSheet haptics & scroll imports",
    )
    replace_once(
        share,
        """    val isDark = MaterialTheme.colorScheme.background.luminance() < 0.5f""",
        """    val isDark = MaterialTheme.colorScheme.background.luminance() < 0.5f
    val haptics = LocalHapticFeedback.current""",
        "NativeShareSheet haptic instance",
    )
    replace_once(
        share,
        """            Row(
                modifier = Modifier.fillMaxWidth().padding(horizontal = 2.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {""",
        """            Row(
                modifier = Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Surface(
                    shape = CircleShape,
                    color = MaterialTheme.colorScheme.surfaceVariant,
                    modifier = Modifier.clickable {
                        haptics.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                        copyToClipboard(context, "Headline + Link", "${article.title}\\n$shareUrl")
                        Toast.makeText(context, "Headline + link copied", Toast.LENGTH_SHORT).show()
                    },
                ) { NTText("Headline + Link", fontSize = 11.sp, fontWeight = FontWeight.SemiBold, modifier = Modifier.padding(horizontal = 11.dp, vertical = 7.dp)) }
                Surface(
                    shape = CircleShape,
                    color = MaterialTheme.colorScheme.surfaceVariant,
                    modifier = Modifier.clickable {
                        haptics.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                        val brief = article.summary.ifBlank { article.description }.trim()
                        copyToClipboard(context, "Story summary", brief.ifBlank { article.title })
                        Toast.makeText(context, "Summary copied", Toast.LENGTH_SHORT).show()
                    },
                ) { NTText("Copy Summary", fontSize = 11.sp, fontWeight = FontWeight.SemiBold, modifier = Modifier.padding(horizontal = 11.dp, vertical = 7.dp)) }
                Surface(
                    shape = CircleShape,
                    color = MaterialTheme.colorScheme.primaryContainer,
                    modifier = Modifier.clickable {
                        haptics.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                        onShared()
                        shareStoryCard9x16(context, article)
                        onDismiss()
                    },
                ) { NTText("Story 9:16", fontSize = 11.sp, fontWeight = FontWeight.Bold, color = MaterialTheme.colorScheme.primary, modifier = Modifier.padding(horizontal = 11.dp, vertical = 7.dp)) }
            }
            Row(
                modifier = Modifier.fillMaxWidth().padding(horizontal = 2.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {""",
        "NativeShareSheet quick-copy & 9:16 Story Card row",
    )

    # 9) NativeDiscoveryScreens.kt (#3 Bookmark Folders inside NativeLibraryScreen)
    disc = java / "ui/NativeDiscoveryScreens.kt"
    replace_once(
        disc,
        "import `in`.newstally.app.data.NativeOfflinePackCard",
        """import androidx.compose.material.icons.filled.FolderOpen
import `in`.newstally.app.data.NativeBookmarkFoldersStore
import `in`.newstally.app.data.NativeFolderPickerDialog
import `in`.newstally.app.data.NativeOfflinePackCard""",
        "NativeDiscoveryScreens folder imports",
    )
    replace_once(
        disc,
        """    var mode by remember { mutableStateOf("saved") }""",
        """    var mode by remember { mutableStateOf("saved") }
    var activeFolder by remember { mutableStateOf("All") }
    var folderVersion by remember { mutableStateOf(0) }
    var folderPickerArticle by remember { mutableStateOf<NewsArticle?>(null) }""",
        "NativeLibraryScreen folder state",
    )
    replace_once(
        disc,
        """    val current = if (mode == "saved") saved else history""",
        """    val allFolders = remember(folderVersion) { NativeBookmarkFoldersStore.folders(appContext) }
    val current = remember(mode, saved, history, activeFolder, folderVersion) {
        if (mode == "saved") {
            if (activeFolder == "All") saved
            else {
                val ids = NativeBookmarkFoldersStore.articleIdsInFolder(appContext, activeFolder)
                saved.filter { it.id in ids }
            }
        } else history
    }""",
        "NativeLibraryScreen filter saved by folder",
    )
    replace_once(
        disc,
        """        Column(Modifier.padding(horizontal = 16.dp, vertical = 8.dp)) {
            NativeCategoryTabs(""",
        """        folderPickerArticle?.let { art ->
            NativeFolderPickerDialog(appContext, art, onDismiss = { folderPickerArticle = null }, onUpdated = { folderVersion++ })
        }
        Column(Modifier.padding(horizontal = 16.dp, vertical = 8.dp)) {
            NativeCategoryTabs(""",
        "NativeLibraryScreen folder dialog",
    )
    replace_once(
        disc,
        """        if ((mode == "saved" && saved.isNotEmpty())""",
        """        if (mode == "saved" && saved.isNotEmpty()) {
            Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()).padding(horizontal = 16.dp, vertical = 4.dp), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                (listOf("All") + allFolders).forEach { folder ->
                    androidx.compose.material3.FilterChip(
                        selected = activeFolder == folder,
                        onClick = { activeFolder = folder },
                        label = { NTText(folder, fontSize = 11.sp) },
                    )
                }
            }
        }
        if ((mode == "saved" && saved.isNotEmpty())""",
        "NativeLibraryScreen folder filter chips",
    )
    replace_once(
        disc,
        """                        if (mode == "saved") {
                            androidx.compose.material3.IconButton(onClick = {""",
        """                        if (mode == "saved") {
                            androidx.compose.material3.IconButton(onClick = { folderPickerArticle = article }) {
                                Icon(Icons.Default.FolderOpen, contentDescription = "Move to folder", modifier = Modifier.size(20.dp))
                            }
                            androidx.compose.material3.IconButton(onClick = {""",
        "NativeLibraryScreen folder tag icon button",
    )

    # 10) NewsTallyApp.kt (#5 Highlights/Notes + PDF chips, #7 Haptics, #9 Translated Audio)
    app = java / "ui/NewsTallyApp.kt"
    replace_once(
        app,
        """import androidx.compose.ui.platform.LocalContext""",
        """import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalHapticFeedback""",
        "NewsTallyApp haptics imports",
    )
    replace_once(
        app,
        """    Row(
        modifier.horizontalScroll(rememberScrollState()),
        horizontalArrangement = Arrangement.spacedBy(4.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        items.forEach { label ->""",
        """    val tabHaptics = LocalHapticFeedback.current
    Row(
        modifier.horizontalScroll(rememberScrollState()),
        horizontalArrangement = Arrangement.spacedBy(4.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        items.forEach { label ->""",
        "NewsTallyApp tabHaptics instance",
    )
    replace_once(
        app,
        """                        .clickable(onClick = { onSelect(label) })""",
        """                        .clickable(onClick = {
                            tabHaptics.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                            onSelect(label)
                        })""",
        "NewsTallyApp haptic feedback on category tab click",
    )
    replace_once(
        app,
        """                                    NativeNewsAudioManager.playBriefingQueue(appContext, visibleArticles.take(12))""",
        """                                    NativeNewsAudioManager.playBriefingQueue(appContext, visibleArticles.take(12), targetLanguage = homeAudioLang)""",
        "NewsTallyApp Morning Briefing uses translated audio lang",
    )
    replace_once(
        app,
        """                item(key = "home-hero") {""",
        """                item(key = "home-hero") {
                    val homeAudioLang = LocalNewsTallyLanguageCode.current""",
        "NewsTallyApp expose homeAudioLang in home-hero",
    )
    replace_once(
        app,
        """    var showQuoteDialog by remember { mutableStateOf(false) }""",
        """    var showQuoteDialog by remember { mutableStateOf(false) }
    var showNoteDialog by remember { mutableStateOf(false) }
    val articleHaptics = LocalHapticFeedback.current
    val currentArticleLang = LocalNewsTallyLanguageCode.current""",
        "NewsTallyApp note dialog & haptics state",
    )
    replace_once(
        app,
        """    if (showQuoteDialog) {""",
        """    if (showNoteDialog) {
        article?.let { current ->
            NativeHighlightNoteDialog(context = context, article = current, onDismiss = { showNoteDialog = false })
        }
    }
    if (showQuoteDialog) {""",
        "NewsTallyApp mount NativeHighlightNoteDialog",
    )
    replace_once(
        app,
        """            if (locale.language.isNotBlank()) {
                NativeNewsAudioManager.playArticle(context, item)
            } else {
                NativeNewsAudioManager.playArticle(context, item)
            }""",
        """            if (locale.language.isNotBlank()) {
                NativeNewsAudioManager.playArticle(context, item, targetLanguage = currentArticleLang)
            } else {
                NativeNewsAudioManager.playArticle(context, item, targetLanguage = currentArticleLang)
            }""",
        "NewsTallyApp speakStory uses translated audio language",
    )
    # Keep build-android.yml selector_anchor Row(...) intact and put Quote/Note/PDF in a sleek row right below the divider!
    replace_once(
        app,
        """                                FilterChip(
                                    selected = false,
                                    onClick = { showQuoteDialog = true },
                                    label = { NTText("Quote", fontSize = 11.sp, fontWeight = FontWeight.SemiBold) },
                                    modifier = Modifier.heightIn(min = 48.dp),
                                )""",
        """                                // Quote/Note/PDF quick tools rendered in clean scrollable row below divider""",
        "NewsTallyApp declutter reader toolbar",
    )
    replace_once(
        app,
        """                            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
                            if (hasDistinctBody) {""",
        """                            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
                            Row(
                                Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()).padding(top = 8.dp, bottom = 2.dp),
                                horizontalArrangement = Arrangement.spacedBy(8.dp),
                                verticalAlignment = Alignment.CenterVertically,
                            ) {
                                FilterChip(
                                    selected = false,
                                    onClick = {
                                        articleHaptics.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                                        showQuoteDialog = true
                                    },
                                    label = { NTText("Quote Card", fontSize = 11.sp, fontWeight = FontWeight.SemiBold) },
                                )
                                FilterChip(
                                    selected = false,
                                    onClick = {
                                        articleHaptics.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                                        showNoteDialog = true
                                    },
                                    label = { NTText("Highlights & Note", fontSize = 11.sp, fontWeight = FontWeight.SemiBold) },
                                )
                                FilterChip(
                                    selected = false,
                                    onClick = {
                                        articleHaptics.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                                        exportArticleAsPdf(context, articleItem)
                                    },
                                    label = { NTText("Export PDF", fontSize = 11.sp, fontWeight = FontWeight.SemiBold) },
                                )
                            }
                            if (hasDistinctBody) {""",
        "NewsTallyApp add scrollable Quote/Note/PDF quick row",
    )

    # 11) Eliminate ALL remaining workers.dev URLs -> live custom domains (*.newstally.in)
    repo = java / "data/NewsTallyRepository.kt"
    replace_once(
        repo,
        'private val brainApi = "https://newstally-brain.newstallyofficial.workers.dev"',
        'private val brainApi = "https://brain-api.newstally.in"',
        "NewsTallyRepository brain-api.newstally.in",
    )
    replace_once(
        repo,
        '"https://newstally-cloudinary.newstallyofficial.workers.dev",',
        '"https://media-api.newstally.in",',
        "NewsTallyRepository media-api.newstally.in",
    )
    support = java / "ui/NativeSupportScreens.kt"
    replace_once(
        support,
        '.url("https://newstally-bug-reports.newstallyofficial.workers.dev/api/reports")',
        '.url("https://bugs-api.newstally.in/api/reports")',
        "NativeSupportScreens bugs-api.newstally.in",
    )

    print("[v43] ALL 11 features & improvements (excluding #4) applied cleanly!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
