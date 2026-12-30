#!/usr/bin/env python3
"""
Apply NewsTally Android 3.00.50:
Flagship NTM UI 3.0 Notifications Center:
- Upgrades NativeNotificationStore with read/unread, pinned, dismissed, imageUrl,
  isLive, isBreaking, per-item delete, undo restore, mark-all-read, clear-unpinned,
  and persistent broadcast read/pin/dismiss state (accurate unread bell badge!).
- Enriches NewsTallyMessagingService & BroadcastRepository safely with optional metadata.
- Creates ui/NativeNotificationsScreen.kt (smart filters, inline search, time-grouped
  Pinned/Today/Yesterday/Earlier sections, rich semantic cards, thumbnails, expandable
  body, swipe read/delete with Undo snackbar, pull-to-refresh, actionable tap routing
  into articles/live/inbuilt browser/app tabs, Android 13+ permission card with resume
  refresh, Clear Unpinned/All dialog, Alert Settings shortcut).
- Wires AppTab.NOTIFICATIONS in NewsTallyApp.kt and fixes Home bell navigation
  to use pushTab(AppTab.NOTIFICATIONS) so Back returns cleanly to Home.
"""
from __future__ import annotations

import pathlib
import sys


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"Expected exactly 1 match for {label}, found {count}")
    return text.replace(old, new, 1)


NOTIFICATION_STORE_KT = r'''package `in`.newstally.app.notifications

import android.content.Context
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import org.json.JSONArray
import org.json.JSONObject

data class LocalNewsNotification(
    val id: String,
    val title: String,
    val body: String,
    val category: String,
    val createdAt: Long,
    val destination: String,
    val isRead: Boolean = false,
    val isPinned: Boolean = false,
    val imageUrl: String = "",
    val isLive: Boolean = false,
    val isBreaking: Boolean = false,
)

object NativeNotificationStore {
    private const val PREFS = "newstally_notifications"
    private const val KEY = "items"
    private const val KEY_READ_BROADCASTS = "read_broadcast_ids"
    private const val KEY_PINNED_BROADCASTS = "pinned_broadcast_ids"
    private const val KEY_DISMISSED_BROADCASTS = "dismissed_broadcast_ids"
    private const val KEY_KNOWN_BROADCASTS = "known_broadcast_ids"
    private const val MAX_ITEMS = 120
    private const val MAX_IDS = 300

    private val _unreadCount = MutableStateFlow(0)
    val unreadCountFlow: StateFlow<Int> = _unreadCount.asStateFlow()

    private fun prefs(context: Context) =
        context.applicationContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE)

    private fun readIdSet(context: Context, key: String): MutableSet<String> {
        val raw = prefs(context).getStringSet(key, emptySet()).orEmpty()
        return raw.toMutableSet()
    }

    private fun writeIdSet(context: Context, key: String, ids: Set<String>) {
        val trimmed = if (ids.size > MAX_IDS) ids.toList().takeLast(MAX_IDS).toSet() else ids
        prefs(context).edit().putStringSet(key, trimmed).apply()
    }

    @Synchronized
    private fun computeUnreadCountLocked(context: Context): Int {
        val localUnread = listInternal(context).count {
            !it.isRead && !it.category.equals("test", ignoreCase = true)
        }
        val known = readIdSet(context, KEY_KNOWN_BROADCASTS)
        val readB = readIdSet(context, KEY_READ_BROADCASTS)
        val dismissedB = readIdSet(context, KEY_DISMISSED_BROADCASTS)
        val broadcastUnread = known.count { it !in readB && it !in dismissedB }
        return (localUnread + broadcastUnread).coerceIn(0, 99)
    }

    @Synchronized
    fun refreshUnreadCount(context: Context): Int {
        val count = computeUnreadCountLocked(context)
        _unreadCount.value = count
        return count
    }

    @Synchronized
    fun syncKnownBroadcastIds(context: Context, broadcastIds: Collection<String>) {
        val clean = broadcastIds.map { it.trim() }.filter { it.isNotBlank() }.take(100).toSet()
        writeIdSet(context, KEY_KNOWN_BROADCASTS, clean)
        _unreadCount.value = computeUnreadCountLocked(context)
    }

    @Synchronized
    private fun readJsonItems(context: Context): MutableList<JSONObject> {
        val raw = prefs(context).getString(KEY, "[]").orEmpty()
        val array = runCatching { JSONArray(raw) }.getOrDefault(JSONArray())
        return (0 until array.length()).mapNotNull { array.optJSONObject(it) }.toMutableList()
    }

    @Synchronized
    private fun saveJsonItems(context: Context, items: List<JSONObject>) {
        val saved = JSONArray()
        items.take(MAX_ITEMS).forEach(saved::put)
        prefs(context).edit().putString(KEY, saved.toString()).apply()
        _unreadCount.value = computeUnreadCountLocked(context)
    }

    private fun jsonToModel(item: JSONObject): LocalNewsNotification {
        val category = item.optString("category")
        val destination = item.optString("destination").ifBlank { "notifications" }
        val title = item.optString("title")
        val isLive = item.optBoolean("isLive", false) ||
            destination.startsWith("live:", ignoreCase = true) ||
            category.equals("live", ignoreCase = true)
        val isBreaking = item.optBoolean("isBreaking", false) ||
            category.contains("breaking", ignoreCase = true) ||
            title.startsWith("breaking", ignoreCase = true)
        return LocalNewsNotification(
            id = item.optString("id"),
            title = title,
            body = item.optString("body"),
            category = category,
            createdAt = item.optLong("createdAt").coerceAtLeast(0L),
            destination = destination,
            isRead = item.optBoolean("isRead", false),
            isPinned = item.optBoolean("isPinned", false),
            imageUrl = item.optString("imageUrl"),
            isLive = isLive,
            isBreaking = isBreaking,
        )
    }

    private fun modelToJson(model: LocalNewsNotification): JSONObject =
        JSONObject()
            .put("id", model.id.take(180))
            .put("title", model.title.trim().take(220))
            .put("body", model.body.trim().take(2000))
            .put("category", model.category.trim().take(60))
            .put("createdAt", model.createdAt)
            .put("destination", model.destination.take(280))
            .put("isRead", model.isRead)
            .put("isPinned", model.isPinned)
            .put("imageUrl", model.imageUrl.trim().take(600))
            .put("isLive", model.isLive)
            .put("isBreaking", model.isBreaking)

    @Synchronized
    private fun listInternal(context: Context): List<LocalNewsNotification> =
        runCatching { readJsonItems(context).map(::jsonToModel) }.getOrDefault(emptyList())

    @Synchronized
    fun add(
        context: Context,
        id: String,
        title: String,
        body: String,
        category: String = "News",
        destination: String = "notifications",
        imageUrl: String = "",
        isLive: Boolean = false,
        isBreaking: Boolean = false,
    ) {
        if (title.isBlank() && body.isBlank()) return
        val existingItems = readJsonItems(context)
        val previous = existingItems.firstOrNull { it.optString("id") == id }
        val wasPinned = previous?.optBoolean("isPinned", false) ?: false
        val filtered = existingItems.filterNot { it.optString("id") == id }.toMutableList()
        val inferredLive = isLive ||
            destination.startsWith("live:", ignoreCase = true) ||
            category.equals("live", ignoreCase = true)
        val inferredBreaking = isBreaking ||
            category.contains("breaking", ignoreCase = true) ||
            title.trim().startsWith("breaking", ignoreCase = true)
        filtered.add(
            0,
            JSONObject()
                .put("id", id.take(180))
                .put("title", title.trim().take(220))
                .put("body", body.trim().take(2000))
                .put("category", category.trim().take(60))
                .put("createdAt", System.currentTimeMillis())
                .put("destination", destination.take(280))
                .put("isRead", false)
                .put("isPinned", wasPinned)
                .put("imageUrl", imageUrl.trim().take(600))
                .put("isLive", inferredLive)
                .put("isBreaking", inferredBreaking),
        )
        saveJsonItems(context, filtered)
    }

    @Synchronized
    fun list(context: Context): List<LocalNewsNotification> = listInternal(context)

    @Synchronized
    fun markRead(context: Context, id: String, read: Boolean = true) {
        val items = readJsonItems(context)
        var changed = false
        for (obj in items) {
            if (obj.optString("id") == id) {
                if (obj.optBoolean("isRead", false) != read) {
                    obj.put("isRead", read)
                    changed = true
                }
                break
            }
        }
        if (changed) saveJsonItems(context, items)
    }

    @Synchronized
    fun togglePin(context: Context, id: String): Boolean {
        val items = readJsonItems(context)
        var nowPinned = false
        var changed = false
        for (obj in items) {
            if (obj.optString("id") == id) {
                nowPinned = !obj.optBoolean("isPinned", false)
                obj.put("isPinned", nowPinned)
                changed = true
                break
            }
        }
        if (changed) saveJsonItems(context, items)
        return nowPinned
    }

    @Synchronized
    fun delete(context: Context, id: String): LocalNewsNotification? {
        val items = readJsonItems(context)
        val match = items.firstOrNull { it.optString("id") == id }?.let(::jsonToModel)
        if (match != null) {
            saveJsonItems(context, items.filterNot { it.optString("id") == id })
        }
        return match
    }

    @Synchronized
    fun restoreDeleted(context: Context, item: LocalNewsNotification) {
        val items = readJsonItems(context).filterNot { it.optString("id") == item.id }.toMutableList()
        items.add(modelToJson(item))
        items.sortByDescending { it.optLong("createdAt", 0L) }
        saveJsonItems(context, items)
    }

    // Broadcast state helpers
    @Synchronized
    fun readBroadcastIds(context: Context): Set<String> = readIdSet(context, KEY_READ_BROADCASTS)

    @Synchronized
    fun pinnedBroadcastIds(context: Context): Set<String> = readIdSet(context, KEY_PINNED_BROADCASTS)

    @Synchronized
    fun dismissedBroadcastIds(context: Context): Set<String> = readIdSet(context, KEY_DISMISSED_BROADCASTS)

    @Synchronized
    fun markBroadcastRead(context: Context, id: String, read: Boolean = true) {
        val set = readIdSet(context, KEY_READ_BROADCASTS)
        if (read) set.add(id) else set.remove(id)
        writeIdSet(context, KEY_READ_BROADCASTS, set)
        _unreadCount.value = computeUnreadCountLocked(context)
    }

    @Synchronized
    fun toggleBroadcastPin(context: Context, id: String): Boolean {
        val set = readIdSet(context, KEY_PINNED_BROADCASTS)
        val pinned = if (id in set) {
            set.remove(id)
            false
        } else {
            set.add(id)
            true
        }
        writeIdSet(context, KEY_PINNED_BROADCASTS, set)
        return pinned
    }

    @Synchronized
    fun dismissBroadcast(context: Context, id: String) {
        val set = readIdSet(context, KEY_DISMISSED_BROADCASTS)
        set.add(id)
        writeIdSet(context, KEY_DISMISSED_BROADCASTS, set)
        val pinned = readIdSet(context, KEY_PINNED_BROADCASTS)
        if (pinned.remove(id)) writeIdSet(context, KEY_PINNED_BROADCASTS, pinned)
        _unreadCount.value = computeUnreadCountLocked(context)
    }

    @Synchronized
    fun restoreBroadcast(context: Context, id: String, wasPinned: Boolean = false) {
        val set = readIdSet(context, KEY_DISMISSED_BROADCASTS)
        set.remove(id)
        writeIdSet(context, KEY_DISMISSED_BROADCASTS, set)
        if (wasPinned) {
            val pinned = readIdSet(context, KEY_PINNED_BROADCASTS)
            pinned.add(id)
            writeIdSet(context, KEY_PINNED_BROADCASTS, pinned)
        }
        _unreadCount.value = computeUnreadCountLocked(context)
    }

    @Synchronized
    fun markAllRead(context: Context, broadcastIds: Collection<String> = emptyList()) {
        val items = readJsonItems(context)
        items.forEach { it.put("isRead", true) }
        val readB = readIdSet(context, KEY_READ_BROADCASTS)
        readB.addAll(broadcastIds)
        readB.addAll(readIdSet(context, KEY_KNOWN_BROADCASTS))
        writeIdSet(context, KEY_READ_BROADCASTS, readB)
        saveJsonItems(context, items)
    }

    @Synchronized
    fun clearReadOnly(context: Context, broadcastIds: Collection<String> = emptyList()) {
        val items = readJsonItems(context)
            .filter { !it.optBoolean("isRead", false) || it.optBoolean("isPinned", false) }
        val readB = readIdSet(context, KEY_READ_BROADCASTS)
        val pinnedB = readIdSet(context, KEY_PINNED_BROADCASTS)
        val dismissedB = readIdSet(context, KEY_DISMISSED_BROADCASTS)
        broadcastIds.forEach { id ->
            if (id in readB && id !in pinnedB) dismissedB.add(id)
        }
        writeIdSet(context, KEY_DISMISSED_BROADCASTS, dismissedB)
        saveJsonItems(context, items)
    }

    @Synchronized
    fun clearUnpinned(context: Context, broadcastIds: Collection<String> = emptyList()) {
        val items = readJsonItems(context).filter { it.optBoolean("isPinned", false) }
        val pinnedB = readIdSet(context, KEY_PINNED_BROADCASTS)
        val dismissedB = readIdSet(context, KEY_DISMISSED_BROADCASTS)
        broadcastIds.forEach { id ->
            if (id !in pinnedB) dismissedB.add(id)
        }
        writeIdSet(context, KEY_DISMISSED_BROADCASTS, dismissedB)
        saveJsonItems(context, items)
    }

    @Synchronized
    fun clear(context: Context, broadcastIds: Collection<String> = emptyList()) {
        val dismissedB = readIdSet(context, KEY_DISMISSED_BROADCASTS)
        dismissedB.addAll(broadcastIds)
        dismissedB.addAll(readIdSet(context, KEY_KNOWN_BROADCASTS))
        writeIdSet(context, KEY_DISMISSED_BROADCASTS, dismissedB)
        writeIdSet(context, KEY_PINNED_BROADCASTS, emptySet())
        prefs(context).edit().remove(KEY).apply()
        _unreadCount.value = 0
    }
}
'''


BROADCAST_REPO_KT = r'''package `in`.newstally.app.broadcasts

import com.google.firebase.FirebaseApp
import com.google.firebase.Timestamp
import com.google.firebase.firestore.FirebaseFirestore
import kotlinx.coroutines.tasks.await
import java.text.SimpleDateFormat
import java.util.Locale
import java.util.TimeZone

data class NewsTallyBroadcast(
    val id: String,
    val title: String,
    val message: String,
    val category: String,
    val createdAt: String,
    val audience: String,
    val destination: String = "",
    val imageUrl: String = "",
    val isBreaking: Boolean = false,
    val createdAtMillis: Long = 0L,
)

class BroadcastRepository(private val firebaseApp: FirebaseApp? = null) {
    suspend fun loadInbox(): List<NewsTallyBroadcast> {
        val store = if (firebaseApp == null) {
            FirebaseFirestore.getInstance()
        } else {
            FirebaseFirestore.getInstance(firebaseApp)
        }

        // Firestore rules allow readers to query only audiences they can read.
        // Never fall back to an unrestricted collection read.
        val allAudience = store.collection("broadcasts")
            .whereEqualTo("audience", "all")
            .limit(100)
            .get()
            .await()
            .documents
        val readerAudience = store.collection("broadcasts")
            .whereEqualTo("audience", "users")
            .limit(100)
            .get()
            .await()
            .documents

        return (allAudience + readerAudience)
            .distinctBy { it.id }
            .sortedByDescending { it.getTimestamp("createdAt")?.toDate()?.time ?: 0L }
            .take(100)
            .map { document ->
                val timestamp = document.getTimestamp("createdAt")
                val millis = timestamp?.toDate()?.time ?: 0L
                val category = document.getString("category").orEmpty()
                val title = document.getString("title") ?: "NewsTally update"
                val explicitDest = document.getString("destination")
                    ?: document.getString("url")
                    ?: document.getString("link")
                    ?: ""
                val articleId = document.getString("articleId")
                    ?: document.getString("article_id")
                    ?: ""
                val isLive = document.getBoolean("isLiveNews") == true ||
                    document.getString("contentType").equals("live", ignoreCase = true) ||
                    category.equals("live", ignoreCase = true)
                val resolvedDest = when {
                    explicitDest.isNotBlank() -> explicitDest.trim()
                    articleId.isNotBlank() && isLive -> "live:${articleId.trim()}"
                    articleId.isNotBlank() -> "article:${articleId.trim()}"
                    else -> ""
                }
                NewsTallyBroadcast(
                    id = document.id,
                    title = title,
                    message = document.getString("message")
                        ?: document.getString("body")
                        ?: document.getString("description").orEmpty(),
                    category = category,
                    createdAt = if (millis > 0L) {
                        SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss'Z'", Locale.US).apply {
                            timeZone = TimeZone.getTimeZone("UTC")
                        }.format(timestamp!!.toDate())
                    } else "",
                    audience = document.getString("audience").orEmpty(),
                    destination = resolvedDest,
                    imageUrl = (document.getString("imageUrl") ?: document.getString("image")).orEmpty().trim(),
                    isBreaking = document.getBoolean("isBreaking") == true ||
                        category.contains("breaking", ignoreCase = true) ||
                        title.trim().startsWith("breaking", ignoreCase = true),
                    createdAtMillis = millis,
                )
            }
    }
}
'''


NOTIFICATIONS_SCREEN_KT = r'''package `in`.newstally.app.ui

import android.Manifest
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.provider.Settings
import android.text.format.DateUtils
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.expandVertically
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.shrinkVertically
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Article
import androidx.compose.material.icons.filled.Bolt
import androidx.compose.material.icons.filled.Campaign
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Cloud
import androidx.compose.material.icons.filled.DeleteOutline
import androidx.compose.material.icons.filled.DoneAll
import androidx.compose.material.icons.filled.KeyboardArrowDown
import androidx.compose.material.icons.filled.KeyboardArrowUp
import androidx.compose.material.icons.filled.MarkEmailRead
import androidx.compose.material.icons.filled.MarkEmailUnread
import androidx.compose.material.icons.filled.Memory
import androidx.compose.material.icons.filled.MoreVert
import androidx.compose.material.icons.filled.NotificationsActive
import androidx.compose.material.icons.filled.NotificationsNone
import androidx.compose.material.icons.filled.NotificationsOff
import androidx.compose.material.icons.filled.OpenInBrowser
import androidx.compose.material.icons.filled.OpenInNew
import androidx.compose.material.icons.filled.Public
import androidx.compose.material.icons.filled.PushPin
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.Sensors
import androidx.compose.material.icons.filled.Share
import androidx.compose.material.icons.filled.SportsCricket
import androidx.compose.material.icons.filled.TrendingUp
import androidx.compose.material.icons.filled.Tune
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarDuration
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.SnackbarResult
import androidx.compose.material3.Surface
import androidx.compose.material3.SwipeToDismissBox
import androidx.compose.material3.SwipeToDismissBoxValue
import androidx.compose.material3.TextButton
import androidx.compose.material3.pulltorefresh.PullToRefreshBox
import androidx.compose.material3.rememberSwipeToDismissBoxState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.luminance
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.app.NotificationManagerCompat
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import coil3.compose.AsyncImage
import `in`.newstally.app.NewsTallyApplication
import `in`.newstally.app.broadcasts.BroadcastRepository
import `in`.newstally.app.broadcasts.NewsTallyBroadcast
import `in`.newstally.app.data.NewsArticle
import `in`.newstally.app.data.NewsTallyRepository
import `in`.newstally.app.notifications.LocalNewsNotification
import `in`.newstally.app.notifications.NativeNotificationStore
import `in`.newstally.app.notifications.NativePushManager
import kotlinx.coroutines.launch
import java.text.SimpleDateFormat
import java.util.Calendar
import java.util.Locale
import java.util.TimeZone

private enum class NotificationFilter(val label: String) {
    ALL("All"),
    UNREAD("Unread"),
    BREAKING("Breaking"),
    LIVE("Live"),
    ANNOUNCEMENTS("Updates"),
    PINNED("Pinned"),
}

private enum class NotificationTimeGroup(val label: String) {
    PINNED("Pinned"),
    TODAY("Today"),
    YESTERDAY("Yesterday"),
    EARLIER("Earlier"),
}

private data class UnifiedNotification(
    val key: String,
    val rawId: String,
    val isBroadcast: Boolean,
    val title: String,
    val body: String,
    val category: String,
    val createdAtMillis: Long,
    val destination: String,
    val imageUrl: String,
    val isRead: Boolean,
    val isPinned: Boolean,
    val isLive: Boolean,
    val isBreaking: Boolean,
    val localSnapshot: LocalNewsNotification? = null,
)

private val NTBrandBlue = Color(0xFF1769E0)
private val NTBreakingRed = Color(0xFFDC2626)
private val NTLiveCrimson = Color(0xFFE11D48)

private fun parseIsoToMillis(value: String): Long {
    val clean = value.trim()
    if (clean.isBlank()) return 0L
    val patterns = listOf(
        "yyyy-MM-dd'T'HH:mm:ss'Z'",
        "yyyy-MM-dd'T'HH:mm:ss.SSS'Z'",
        "yyyy-MM-dd'T'HH:mm:ssXXX",
    )
    for (pattern in patterns) {
        val parsed = runCatching {
            SimpleDateFormat(pattern, Locale.US).apply {
                if (pattern.endsWith("'Z'")) timeZone = TimeZone.getTimeZone("UTC")
            }.parse(clean)?.time
        }.getOrNull()
        if (parsed != null && parsed > 0L) return parsed
    }
    return 0L
}

private fun formatRelativeTime(millis: Long): String {
    if (millis <= 0L) return ""
    val now = System.currentTimeMillis()
    val diff = (now - millis).coerceAtLeast(0L)
    return when {
        diff < 60_000L -> "Just now"
        diff < 3_600_000L -> "${diff / 60_000L}m ago"
        diff < 86_400_000L -> "${diff / 3_600_000L}h ago"
        diff < 172_800_000L -> "Yesterday"
        else -> runCatching {
            DateUtils.getRelativeTimeSpanString(
                millis,
                now,
                DateUtils.DAY_IN_MILLIS,
                DateUtils.FORMAT_ABBREV_ALL,
            ).toString()
        }.getOrDefault("")
    }
}

private fun startOfDayMillis(daysAgo: Int): Long {
    val cal = Calendar.getInstance()
    cal.set(Calendar.HOUR_OF_DAY, 0)
    cal.set(Calendar.MINUTE, 0)
    cal.set(Calendar.SECOND, 0)
    cal.set(Calendar.MILLISECOND, 0)
    if (daysAgo > 0) cal.add(Calendar.DAY_OF_YEAR, -daysAgo)
    return cal.timeInMillis
}

private fun timeGroupFor(item: UnifiedNotification, todayStart: Long, yesterdayStart: Long): NotificationTimeGroup = when {
    item.isPinned -> NotificationTimeGroup.PINNED
    item.createdAtMillis >= todayStart -> NotificationTimeGroup.TODAY
    item.createdAtMillis >= yesterdayStart -> NotificationTimeGroup.YESTERDAY
    else -> NotificationTimeGroup.EARLIER
}

private data class CategoryVisual(val icon: ImageVector, val tint: Color, val badgeLabel: String)

private fun visualFor(item: UnifiedNotification): CategoryVisual {
    val cat = item.category.lowercase(Locale.US)
    return when {
        item.isLive -> CategoryVisual(Icons.Default.Sensors, NTLiveCrimson, "LIVE")
        item.isBreaking -> CategoryVisual(Icons.Default.Bolt, NTBreakingRed, "BREAKING")
        item.isBroadcast -> CategoryVisual(
            Icons.Default.Campaign,
            NTBrandBlue,
            item.category.ifBlank { "Announcement" }.uppercase(Locale.US),
        )
        "sport" in cat || "cricket" in cat || "ipl" in cat ->
            CategoryVisual(Icons.Default.SportsCricket, Color(0xFF059669), item.category.uppercase(Locale.US))
        "business" in cat || "market" in cat || "economy" in cat || "finance" in cat ->
            CategoryVisual(Icons.Default.TrendingUp, Color(0xFF0F766E), item.category.uppercase(Locale.US))
        "tech" in cat || "ai" in cat || "science" in cat ->
            CategoryVisual(Icons.Default.Memory, Color(0xFF4F46E5), item.category.uppercase(Locale.US))
        "weather" in cat ->
            CategoryVisual(Icons.Default.Cloud, Color(0xFF0284C7), item.category.uppercase(Locale.US))
        "india" in cat || "politic" in cat || "state" in cat || "world" in cat ->
            CategoryVisual(Icons.Default.Public, Color(0xFFD97706), item.category.uppercase(Locale.US))
        else -> CategoryVisual(
            Icons.Default.Article,
            NTBrandBlue,
            item.category.ifBlank { "News" }.uppercase(Locale.US),
        )
    }
}

private fun isActionableDestination(dest: String): Boolean {
    val d = dest.trim()
    if (d.isBlank()) return false
    if (d.equals("notifications", ignoreCase = true)) return false
    return d.startsWith("article:") ||
        d.startsWith("live:") ||
        d.startsWith("http://") ||
        d.startsWith("https://") ||
        d.lowercase(Locale.US) in KNOWN_APP_DESTINATIONS
}

private val KNOWN_APP_DESTINATIONS = setOf(
    "home", "live", "search", "shorts", "profile", "alerts", "settings",
    "daybook", "topics", "library", "weather", "india", "education",
    "ask", "videos", "appearance", "widgets",
)

private fun destinationActionLabel(dest: String): String {
    val d = dest.trim().lowercase(Locale.US)
    return when {
        d.startsWith("live:") -> "Watch live story"
        d.startsWith("article:") -> "Read full story"
        d.startsWith("http://") || d.startsWith("https://") -> "Open in NewsTally Browser"
        d == "daybook" -> "Open Daybook"
        d == "live" -> "Open Live Desk"
        d == "alerts" -> "Manage Alerts"
        d == "settings" -> "Open Settings"
        d in KNOWN_APP_DESTINATIONS -> "Open in app"
        else -> ""
    }
}

private fun openSystemNotificationSettings(context: Context) {
    runCatching {
        val intent = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).apply {
                putExtra(Settings.EXTRA_APP_PACKAGE, context.packageName)
            }
        } else {
            Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS).apply {
                data = Uri.fromParts("package", context.packageName, null)
            }
        }
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        context.startActivity(intent)
    }
}

private fun shareNotification(context: Context, item: UnifiedNotification) {
    val shareLink = when {
        item.destination.startsWith("http://") || item.destination.startsWith("https://") -> item.destination
        item.destination.startsWith("article:") -> "https://newstally.in/news/${item.destination.substringAfter("article:").trim()}"
        item.destination.startsWith("live:") -> "https://newstally.in/live/${item.destination.substringAfter("live:").trim()}"
        else -> "https://newstally.in"
    }
    val text = buildString {
        append(item.title.trim())
        if (item.body.isNotBlank()) {
            append("\n\n")
            append(item.body.trim().take(280))
        }
        append("\n\nRead on NewsTally: ")
        append(shareLink)
    }
    runCatching {
        val intent = Intent(Intent.ACTION_SEND).apply {
            type = "text/plain"
            putExtra(Intent.EXTRA_SUBJECT, item.title)
            putExtra(Intent.EXTRA_TEXT, text)
        }
        context.startActivity(Intent.createChooser(intent, "Share update").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
internal fun NativeNotificationsScreen(
    repository: NewsTallyRepository,
    onOpenArticle: (NewsArticle) -> Unit,
    onOpenDestination: (String) -> Unit,
    onOpenBrowser: (String) -> Unit,
    onOpenAlerts: () -> Unit,
) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val onBack = LocalSubpageBack.current
    val lifecycleOwner = LocalLifecycleOwner.current
    val snackbarHostState = remember { SnackbarHostState() }
    val isDark = MaterialTheme.colorScheme.background.luminance() < 0.5f

    var localNotices by remember { mutableStateOf(emptyList<LocalNewsNotification>()) }
    var broadcasts by remember { mutableStateOf(emptyList<NewsTallyBroadcast>()) }
    var readBroadcastIds by remember { mutableStateOf(emptySet<String>()) }
    var pinnedBroadcastIds by remember { mutableStateOf(emptySet<String>()) }
    var dismissedBroadcastIds by remember { mutableStateOf(emptySet<String>()) }

    var loading by remember { mutableStateOf(true) }
    var refreshing by remember { mutableStateOf(false) }
    var openingStory by remember { mutableStateOf(false) }
    var syncError by remember { mutableStateOf("") }

    var activeFilter by remember { mutableStateOf(NotificationFilter.ALL) }
    var searchOpen by remember { mutableStateOf(false) }
    var searchQuery by remember { mutableStateOf("") }
    var expandedKeys by remember { mutableStateOf(emptySet<String>()) }
    var menuExpanded by remember { mutableStateOf(false) }
    var showClearDialog by remember { mutableStateOf(false) }

    var permissionGranted by remember {
        mutableStateOf(NotificationManagerCompat.from(context).areNotificationsEnabled())
    }

    fun reloadLocalState() {
        localNotices = NativeNotificationStore.list(context)
            .filterNot { it.category.equals("test", ignoreCase = true) }
        readBroadcastIds = NativeNotificationStore.readBroadcastIds(context)
        pinnedBroadcastIds = NativeNotificationStore.pinnedBroadcastIds(context)
        dismissedBroadcastIds = NativeNotificationStore.dismissedBroadcastIds(context)
        NativeNotificationStore.refreshUnreadCount(context)
    }

    suspend fun loadBroadcastsFromServer(isUserRefresh: Boolean) {
        if (isUserRefresh) refreshing = true else loading = true
        try {
            reloadLocalState()
            val firebaseApp = NewsTallyApplication.initializeAccountServices(context)
            if (firebaseApp == null) {
                syncError = "Showing alerts saved on this device."
            } else {
                val loaded = BroadcastRepository(firebaseApp).loadInbox()
                broadcasts = loaded
                NativeNotificationStore.syncKnownBroadcastIds(context, loaded.map { it.id })
                syncError = ""
            }
        } catch (ex: Exception) {
            syncError = ex.message?.take(120)?.ifBlank { "Offline — showing saved alerts." }
                ?: "Offline — showing saved alerts."
        } finally {
            loading = false
            refreshing = false
        }
    }

    val permissionLauncher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.RequestPermission(),
    ) { granted ->
        permissionGranted = granted && NotificationManagerCompat.from(context).areNotificationsEnabled()
        if (permissionGranted) {
            NativePushManager.registerCurrentUser(context) { success, message ->
                scope.launch {
                    snackbarHostState.showSnackbar(
                        if (success) "Breaking alerts enabled on this device."
                        else (message ?: "Could not register for alerts right now."),
                    )
                }
            }
        }
    }

    DisposableEffect(lifecycleOwner) {
        val observer = LifecycleEventObserver { _, event ->
            if (event == Lifecycle.Event.ON_RESUME) {
                permissionGranted = NotificationManagerCompat.from(context).areNotificationsEnabled()
                reloadLocalState()
            }
        }
        lifecycleOwner.lifecycle.addObserver(observer)
        onDispose { lifecycleOwner.lifecycle.removeObserver(observer) }
    }

    LaunchedEffect(Unit) {
        loadBroadcastsFromServer(isUserRefresh = false)
    }

    val allItems = remember(
        localNotices,
        broadcasts,
        readBroadcastIds,
        pinnedBroadcastIds,
        dismissedBroadcastIds,
    ) {
        val localUnified = localNotices.map { notice ->
            UnifiedNotification(
                key = "local:${notice.id}",
                rawId = notice.id,
                isBroadcast = false,
                title = notice.title,
                body = notice.body,
                category = notice.category,
                createdAtMillis = notice.createdAt,
                destination = notice.destination,
                imageUrl = notice.imageUrl,
                isRead = notice.isRead,
                isPinned = notice.isPinned,
                isLive = notice.isLive,
                isBreaking = notice.isBreaking,
                localSnapshot = notice,
            )
        }
        val broadcastUnified = broadcasts
            .filterNot { it.id in dismissedBroadcastIds }
            .map { notice ->
                val millis = if (notice.createdAtMillis > 0L) notice.createdAtMillis else parseIsoToMillis(notice.createdAt)
                UnifiedNotification(
                    key = "broadcast:${notice.id}",
                    rawId = notice.id,
                    isBroadcast = true,
                    title = notice.title,
                    body = notice.message,
                    category = notice.category.ifBlank { "Announcement" },
                    createdAtMillis = millis,
                    destination = notice.destination,
                    imageUrl = notice.imageUrl,
                    isRead = notice.id in readBroadcastIds,
                    isPinned = notice.id in pinnedBroadcastIds,
                    isLive = notice.category.equals("live", ignoreCase = true) ||
                        notice.destination.startsWith("live:", ignoreCase = true),
                    isBreaking = notice.isBreaking,
                )
            }
        (localUnified + broadcastUnified)
            .sortedWith(compareByDescending<UnifiedNotification> { it.isPinned }.thenByDescending { it.createdAtMillis })
    }

    val unreadCount = remember(allItems) { allItems.count { !it.isRead } }
    val pinnedCount = remember(allItems) { allItems.count { it.isPinned } }
    val breakingCount = remember(allItems) { allItems.count { it.isBreaking } }
    val liveCount = remember(allItems) { allItems.count { it.isLive } }
    val announcementCount = remember(allItems) { allItems.count { it.isBroadcast } }

    val filteredItems = remember(allItems, activeFilter, searchQuery) {
        val q = searchQuery.trim().lowercase(Locale.US)
        allItems.filter { item ->
            val matchesFilter = when (activeFilter) {
                NotificationFilter.ALL -> true
                NotificationFilter.UNREAD -> !item.isRead
                NotificationFilter.BREAKING -> item.isBreaking
                NotificationFilter.LIVE -> item.isLive
                NotificationFilter.ANNOUNCEMENTS -> item.isBroadcast
                NotificationFilter.PINNED -> item.isPinned
            }
            val matchesQuery = q.isBlank() ||
                item.title.lowercase(Locale.US).contains(q) ||
                item.body.lowercase(Locale.US).contains(q) ||
                item.category.lowercase(Locale.US).contains(q)
            matchesFilter && matchesQuery
        }
    }

    val todayStart = remember(allItems.size) { startOfDayMillis(0) }
    val yesterdayStart = remember(allItems.size) { startOfDayMillis(1) }

    val groupedItems = remember(filteredItems, todayStart, yesterdayStart) {
        val groups = linkedMapOf<NotificationTimeGroup, MutableList<UnifiedNotification>>()
        NotificationTimeGroup.entries.forEach { groups[it] = mutableListOf() }
        filteredItems.forEach { item ->
            groups[timeGroupFor(item, todayStart, yesterdayStart)]?.add(item)
        }
        groups.filterValues { it.isNotEmpty() }
    }

    fun setItemRead(item: UnifiedNotification, read: Boolean) {
        if (item.isBroadcast) {
            NativeNotificationStore.markBroadcastRead(context, item.rawId, read)
        } else {
            NativeNotificationStore.markRead(context, item.rawId, read)
        }
        reloadLocalState()
    }

    fun toggleItemPin(item: UnifiedNotification) {
        val nowPinned = if (item.isBroadcast) {
            NativeNotificationStore.toggleBroadcastPin(context, item.rawId)
        } else {
            NativeNotificationStore.togglePin(context, item.rawId)
        }
        reloadLocalState()
        scope.launch {
            snackbarHostState.showSnackbar(if (nowPinned) "Pinned to top" else "Unpinned")
        }
    }

    fun deleteItemWithUndo(item: UnifiedNotification) {
        val wasPinned = item.isPinned
        val snapshot = item.localSnapshot
        if (item.isBroadcast) {
            NativeNotificationStore.dismissBroadcast(context, item.rawId)
        } else {
            NativeNotificationStore.delete(context, item.rawId)
        }
        reloadLocalState()
        scope.launch {
            val res = snackbarHostState.showSnackbar(
                message = "Alert removed",
                actionLabel = "Undo",
                duration = SnackbarDuration.Short,
            )
            if (res == SnackbarResult.ActionPerformed) {
                if (item.isBroadcast) {
                    NativeNotificationStore.restoreBroadcast(context, item.rawId, wasPinned)
                } else if (snapshot != null) {
                    NativeNotificationStore.restoreDeleted(context, snapshot)
                }
                reloadLocalState()
            }
        }
    }

    fun handleItemTap(item: UnifiedNotification) {
        if (!item.isRead) setItemRead(item, true)
        val dest = item.destination.trim()
        when {
            dest.startsWith("article:") -> {
                val id = dest.substringAfter("article:").trim()
                if (id.isNotBlank()) {
                    scope.launch {
                        openingStory = true
                        val result = runCatching { repository.articleDetails(id).article }
                        openingStory = false
                        result.onSuccess { onOpenArticle(it) }.onFailure {
                            snackbarHostState.showSnackbar("Story is no longer available.")
                        }
                    }
                }
            }
            dest.startsWith("live:") -> {
                val id = dest.substringAfter("live:").trim()
                if (id.isNotBlank()) {
                    scope.launch {
                        openingStory = true
                        val result = runCatching { repository.articleDetails(id, isLiveNews = true).article }
                        openingStory = false
                        result.onSuccess { onOpenArticle(it) }.onFailure {
                            onOpenDestination("live")
                        }
                    }
                }
            }
            dest.startsWith("http://") || dest.startsWith("https://") -> onOpenBrowser(dest)
            dest.lowercase(Locale.US) in KNOWN_APP_DESTINATIONS -> onOpenDestination(dest.lowercase(Locale.US))
            else -> {
                expandedKeys = if (item.key in expandedKeys) expandedKeys - item.key else expandedKeys + item.key
            }
        }
    }

    if (showClearDialog) {
        AlertDialog(
            onDismissRequest = { showClearDialog = false },
            title = { NTText("Clear notifications?", fontWeight = FontWeight.Bold) },
            text = {
                NTText(
                    if (pinnedCount > 0) {
                        "You have $pinnedCount pinned alert(s). Keep pinned alerts safe or clear everything."
                    } else {
                        "This removes all current notifications from your NewsTally inbox on this device."
                    },
                    style = MaterialTheme.typography.bodyMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            },
            confirmButton = {
                Button(
                    onClick = {
                        showClearDialog = false
                        NativeNotificationStore.clearUnpinned(context, broadcasts.map { it.id })
                        reloadLocalState()
                        scope.launch { snackbarHostState.showSnackbar("Cleared unpinned notifications") }
                    },
                    colors = ButtonDefaults.buttonColors(containerColor = NTBrandBlue),
                ) {
                    NTText(if (pinnedCount > 0) "Keep Pinned" else "Clear All", color = Color.White)
                }
            },
            dismissButton = {
                Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                    if (pinnedCount > 0) {
                        TextButton(
                            onClick = {
                                showClearDialog = false
                                NativeNotificationStore.clear(context, broadcasts.map { it.id })
                                reloadLocalState()
                                scope.launch { snackbarHostState.showSnackbar("All notifications cleared") }
                            },
                        ) {
                            NTText("Clear All", color = NTBreakingRed)
                        }
                    }
                    TextButton(onClick = { showClearDialog = false }) {
                        NTText("Cancel")
                    }
                }
            },
        )
    }

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        snackbarHost = {
            SnackbarHost(
                hostState = snackbarHostState,
                modifier = Modifier.padding(bottom = 78.dp),
            )
        },
    ) { _ ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .background(MaterialTheme.colorScheme.background),
        ) {
            // Top bar with Back arrow (via LocalSubpageBack), title, live unread pill & quick controls
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .height(58.dp)
                    .padding(horizontal = 6.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                if (onBack != null) {
                    IconButton(onClick = onBack, modifier = Modifier.size(40.dp)) {
                        Icon(
                            Icons.AutoMirrored.Filled.ArrowBack,
                            contentDescription = "Back",
                            modifier = Modifier.size(22.dp),
                            tint = MaterialTheme.colorScheme.onSurface,
                        )
                    }
                }
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    modifier = Modifier.weight(1f).padding(start = 4.dp),
                ) {
                    NTText(
                        "Notifications",
                        style = MaterialTheme.typography.titleLarge,
                        fontWeight = FontWeight.ExtraBold,
                        color = MaterialTheme.colorScheme.onSurface,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                    )
                    if (unreadCount > 0) {
                        Surface(
                            color = NTBrandBlue.copy(alpha = if (isDark) 0.24f else 0.12f),
                            shape = RoundedCornerShape(999.dp),
                        ) {
                            NTText(
                                "$unreadCount",
                                translate = false,
                                style = MaterialTheme.typography.labelSmall,
                                fontWeight = FontWeight.Bold,
                                color = if (isDark) Color(0xFF84B8FF) else NTBrandBlue,
                                modifier = Modifier.padding(horizontal = 8.dp, vertical = 2.dp),
                            )
                        }
                    }
                }
                IconButton(
                    onClick = {
                        searchOpen = !searchOpen
                        if (!searchOpen) searchQuery = ""
                    },
                    modifier = Modifier.size(38.dp),
                ) {
                    Icon(
                        if (searchOpen) Icons.Default.Close else Icons.Default.Search,
                        contentDescription = "Search notifications",
                        modifier = Modifier.size(21.dp),
                        tint = MaterialTheme.colorScheme.onSurface,
                    )
                }
                IconButton(
                    onClick = {
                        if (unreadCount > 0) {
                            NativeNotificationStore.markAllRead(context, broadcasts.map { it.id })
                            reloadLocalState()
                            scope.launch { snackbarHostState.showSnackbar("All marked as read") }
                        }
                    },
                    enabled = unreadCount > 0,
                    modifier = Modifier.size(38.dp),
                ) {
                    Icon(
                        Icons.Default.DoneAll,
                        contentDescription = "Mark all read",
                        modifier = Modifier.size(21.dp),
                        tint = if (unreadCount > 0) NTBrandBlue else MaterialTheme.colorScheme.onSurfaceVariant.copy(alpha = 0.4f),
                    )
                }
                IconButton(onClick = onOpenAlerts, modifier = Modifier.size(38.dp)) {
                    Icon(
                        Icons.Default.Tune,
                        contentDescription = "Alert preferences",
                        modifier = Modifier.size(21.dp),
                        tint = MaterialTheme.colorScheme.onSurface,
                    )
                }
                Box {
                    IconButton(onClick = { menuExpanded = true }, modifier = Modifier.size(38.dp)) {
                        Icon(
                            Icons.Default.MoreVert,
                            contentDescription = "More notification options",
                            modifier = Modifier.size(21.dp),
                            tint = MaterialTheme.colorScheme.onSurface,
                        )
                    }
                    DropdownMenu(
                        expanded = menuExpanded,
                        onDismissRequest = { menuExpanded = false },
                    ) {
                        DropdownMenuItem(
                            text = { NTText("Refresh inbox") },
                            leadingIcon = { Icon(Icons.Default.Refresh, contentDescription = null) },
                            onClick = {
                                menuExpanded = false
                                scope.launch { loadBroadcastsFromServer(isUserRefresh = true) }
                            },
                        )
                        DropdownMenuItem(
                            text = { NTText("Mark all read") },
                            leadingIcon = { Icon(Icons.Default.DoneAll, contentDescription = null) },
                            enabled = unreadCount > 0,
                            onClick = {
                                menuExpanded = false
                                NativeNotificationStore.markAllRead(context, broadcasts.map { it.id })
                                reloadLocalState()
                            },
                        )
                        DropdownMenuItem(
                            text = { NTText("Clear read alerts") },
                            leadingIcon = { Icon(Icons.Default.MarkEmailRead, contentDescription = null) },
                            enabled = allItems.any { it.isRead && !it.isPinned },
                            onClick = {
                                menuExpanded = false
                                NativeNotificationStore.clearReadOnly(context, broadcasts.map { it.id })
                                reloadLocalState()
                                scope.launch { snackbarHostState.showSnackbar("Cleared read alerts") }
                            },
                        )
                        DropdownMenuItem(
                            text = { NTText("Clear all…") },
                            leadingIcon = { Icon(Icons.Default.DeleteOutline, contentDescription = null, tint = NTBreakingRed) },
                            enabled = allItems.isNotEmpty(),
                            onClick = {
                                menuExpanded = false
                                showClearDialog = true
                            },
                        )
                        DropdownMenuItem(
                            text = { NTText("Alert preferences") },
                            leadingIcon = { Icon(Icons.Default.Tune, contentDescription = null) },
                            onClick = {
                                menuExpanded = false
                                onOpenAlerts()
                            },
                        )
                        DropdownMenuItem(
                            text = { NTText("System settings") },
                            leadingIcon = { Icon(Icons.Default.NotificationsActive, contentDescription = null) },
                            onClick = {
                                menuExpanded = false
                                openSystemNotificationSettings(context)
                            },
                        )
                    }
                }
            }

            if (openingStory) {
                LinearProgressIndicator(
                    modifier = Modifier.fillMaxWidth().height(2.dp),
                    color = NTBrandBlue,
                )
            } else {
                HorizontalDivider(
                    thickness = 0.7.dp,
                    color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.45f),
                )
            }

            // Expandable inline search field
            AnimatedVisibility(
                visible = searchOpen,
                enter = expandVertically() + fadeIn(),
                exit = shrinkVertically() + fadeOut(),
            ) {
                Surface(
                    color = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = if (isDark) 0.55f else 0.7f),
                    shape = RoundedCornerShape(14.dp),
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(horizontal = 14.dp, vertical = 10.dp),
                ) {
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        modifier = Modifier.padding(horizontal = 12.dp, vertical = 10.dp),
                    ) {
                        Icon(
                            Icons.Default.Search,
                            contentDescription = null,
                            tint = MaterialTheme.colorScheme.onSurfaceVariant,
                            modifier = Modifier.size(18.dp),
                        )
                        Spacer(Modifier.width(8.dp))
                        Box(Modifier.weight(1f)) {
                            if (searchQuery.isEmpty()) {
                                NTText(
                                    "Filter headlines, categories, updates…",
                                    style = MaterialTheme.typography.bodyMedium,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                                )
                            }
                            BasicTextField(
                                value = searchQuery,
                                onValueChange = { searchQuery = it },
                                singleLine = true,
                                textStyle = MaterialTheme.typography.bodyMedium.copy(
                                    color = MaterialTheme.colorScheme.onSurface,
                                ),
                                cursorBrush = SolidColor(NTBrandBlue),
                                modifier = Modifier.fillMaxWidth(),
                            )
                        }
                        if (searchQuery.isNotEmpty()) {
                            Icon(
                                Icons.Default.Close,
                                contentDescription = "Clear search",
                                tint = MaterialTheme.colorScheme.onSurfaceVariant,
                                modifier = Modifier
                                    .size(18.dp)
                                    .clip(CircleShape)
                                    .clickable { searchQuery = "" },
                            )
                        }
                    }
                }
            }

            // Smart Filter Chips Row
            LazyRow(
                contentPadding = PaddingValues(horizontal = 14.dp, vertical = 10.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                items(NotificationFilter.entries, key = { it.name }) { filter ->
                    val count = when (filter) {
                        NotificationFilter.ALL -> allItems.size
                        NotificationFilter.UNREAD -> unreadCount
                        NotificationFilter.BREAKING -> breakingCount
                        NotificationFilter.LIVE -> liveCount
                        NotificationFilter.ANNOUNCEMENTS -> announcementCount
                        NotificationFilter.PINNED -> pinnedCount
                    }
                    val selected = activeFilter == filter
                    val activeBg = when (filter) {
                        NotificationFilter.BREAKING -> NTBreakingRed
                        NotificationFilter.LIVE -> NTLiveCrimson
                        else -> NTBrandBlue
                    }
                    Surface(
                        color = if (selected) activeBg else MaterialTheme.colorScheme.surfaceVariant.copy(alpha = if (isDark) 0.55f else 0.72f),
                        shape = RoundedCornerShape(999.dp),
                        border = if (selected) null else BorderStroke(
                            0.7.dp,
                            MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.5f),
                        ),
                        modifier = Modifier
                            .clip(RoundedCornerShape(999.dp))
                            .clickable { activeFilter = filter },
                    ) {
                        Row(
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(5.dp),
                            modifier = Modifier.padding(horizontal = 13.dp, vertical = 7.dp),
                        ) {
                            NTText(
                                filter.label,
                                style = MaterialTheme.typography.labelMedium,
                                fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
                                color = if (selected) Color.White else MaterialTheme.colorScheme.onSurface,
                            )
                            if (count > 0 && filter != NotificationFilter.ALL) {
                                Surface(
                                    color = if (selected) Color.White.copy(alpha = 0.24f)
                                    else MaterialTheme.colorScheme.onSurface.copy(alpha = 0.08f),
                                    shape = RoundedCornerShape(999.dp),
                                ) {
                                    NTText(
                                        "$count",
                                        translate = false,
                                        style = MaterialTheme.typography.labelSmall.copy(fontSize = 10.sp),
                                        fontWeight = FontWeight.Bold,
                                        color = if (selected) Color.White else MaterialTheme.colorScheme.onSurfaceVariant,
                                        modifier = Modifier.padding(horizontal = 5.dp, vertical = 1.dp),
                                    )
                                }
                            }
                        }
                    }
                }
            }

            PullToRefreshBox(
                isRefreshing = refreshing,
                onRefresh = { scope.launch { loadBroadcastsFromServer(isUserRefresh = true) } },
                modifier = Modifier.fillMaxSize(),
            ) {
                LazyColumn(
                    modifier = Modifier.fillMaxSize(),
                    contentPadding = PaddingValues(bottom = 104.dp),
                ) {
                    // Android 13+ Notification permission banner
                    if (Build.VERSION.SDK_INT >= 33 && !permissionGranted) {
                        item(key = "perm-banner") {
                            Surface(
                                color = NTBrandBlue.copy(alpha = if (isDark) 0.14f else 0.07f),
                                shape = RoundedCornerShape(16.dp),
                                border = BorderStroke(1.dp, NTBrandBlue.copy(alpha = 0.26f)),
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .padding(horizontal = 14.dp, vertical = 6.dp),
                            ) {
                                Column(Modifier.padding(14.dp)) {
                                    Row(verticalAlignment = Alignment.CenterVertically) {
                                        Box(
                                            modifier = Modifier
                                                .size(38.dp)
                                                .clip(CircleShape)
                                                .background(NTBrandBlue.copy(alpha = 0.16f)),
                                            contentAlignment = Alignment.Center,
                                        ) {
                                            Icon(
                                                Icons.Default.NotificationsOff,
                                                contentDescription = null,
                                                tint = if (isDark) Color(0xFF84B8FF) else NTBrandBlue,
                                                modifier = Modifier.size(20.dp),
                                            )
                                        }
                                        Spacer(Modifier.width(12.dp))
                                        Column(Modifier.weight(1f)) {
                                            NTText(
                                                "Push alerts are turned off",
                                                style = MaterialTheme.typography.titleSmall,
                                                fontWeight = FontWeight.Bold,
                                            )
                                            NTText(
                                                "Enable notifications so breaking news & live updates reach you instantly.",
                                                style = MaterialTheme.typography.bodySmall,
                                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                            )
                                        }
                                    }
                                    Row(
                                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                                        modifier = Modifier.padding(top = 12.dp),
                                    ) {
                                        Button(
                                            onClick = { permissionLauncher.launch(Manifest.permission.POST_NOTIFICATIONS) },
                                            colors = ButtonDefaults.buttonColors(containerColor = NTBrandBlue),
                                            contentPadding = PaddingValues(horizontal = 14.dp, vertical = 8.dp),
                                            shape = RoundedCornerShape(10.dp),
                                        ) {
                                            NTText("Enable Alerts", color = Color.White, style = MaterialTheme.typography.labelLarge)
                                        }
                                        OutlinedButton(
                                            onClick = { openSystemNotificationSettings(context) },
                                            contentPadding = PaddingValues(horizontal = 14.dp, vertical = 8.dp),
                                            shape = RoundedCornerShape(10.dp),
                                        ) {
                                            NTText("Settings", style = MaterialTheme.typography.labelLarge)
                                        }
                                    }
                                }
                            }
                        }
                    }

                    // Compact status line if offline/fallback
                    if (syncError.isNotBlank() && !loading) {
                        item(key = "sync-banner") {
                            Row(
                                verticalAlignment = Alignment.CenterVertically,
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .padding(horizontal = 16.dp, vertical = 4.dp),
                            ) {
                                NTText(
                                    syncError,
                                    translate = false,
                                    style = MaterialTheme.typography.labelSmall,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                                    modifier = Modifier.weight(1f),
                                )
                                TextButton(
                                    onClick = { scope.launch { loadBroadcastsFromServer(isUserRefresh = true) } },
                                    contentPadding = PaddingValues(horizontal = 8.dp, vertical = 2.dp),
                                ) {
                                    NTText("Retry", style = MaterialTheme.typography.labelSmall, color = NTBrandBlue)
                                }
                            }
                        }
                    }

                    // Subtle inbox digest summary strip
                    if (!loading && allItems.isNotEmpty() && activeFilter == NotificationFilter.ALL && searchQuery.isBlank()) {
                        item(key = "digest-strip") {
                            Row(
                                verticalAlignment = Alignment.CenterVertically,
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .padding(horizontal = 16.dp, vertical = 4.dp),
                            ) {
                                if (unreadCount > 0) {
                                    Box(
                                        Modifier
                                            .size(7.dp)
                                            .clip(CircleShape)
                                            .background(NTBrandBlue),
                                    )
                                    Spacer(Modifier.width(6.dp))
                                    NTText(
                                        if (pinnedCount > 0) "$unreadCount unread · $pinnedCount pinned"
                                        else "$unreadCount unread",
                                        translate = false,
                                        style = MaterialTheme.typography.labelMedium,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                                        fontWeight = FontWeight.Medium,
                                    )
                                } else {
                                    Icon(
                                        Icons.Default.CheckCircle,
                                        contentDescription = null,
                                        tint = Color(0xFF059669),
                                        modifier = Modifier.size(15.dp),
                                    )
                                    Spacer(Modifier.width(5.dp))
                                    NTText(
                                        "All caught up",
                                        style = MaterialTheme.typography.labelMedium,
                                        color = Color(0xFF059669),
                                        fontWeight = FontWeight.SemiBold,
                                    )
                                }
                                Spacer(Modifier.weight(1f))
                                NTText(
                                    "Swipe → read · ← remove",
                                    translate = false,
                                    style = MaterialTheme.typography.labelSmall,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant.copy(alpha = 0.65f),
                                )
                            }
                        }
                    }

                    if (loading && allItems.isEmpty()) {
                        item(key = "loading") {
                            Box(
                                Modifier.fillMaxWidth().padding(vertical = 56.dp),
                                contentAlignment = Alignment.Center,
                            ) {
                                CircularProgressIndicator(color = NTBrandBlue, modifier = Modifier.size(28.dp), strokeWidth = 2.6.dp)
                            }
                        }
                    }

                    if (!loading && groupedItems.isEmpty()) {
                        item(key = "empty") {
                            NotificationEmptyState(
                                filter = activeFilter,
                                hasQuery = searchQuery.isNotBlank(),
                                isDark = isDark,
                                onReset = {
                                    activeFilter = NotificationFilter.ALL
                                    searchQuery = ""
                                },
                                onOpenAlerts = onOpenAlerts,
                            )
                        }
                    }

                    groupedItems.forEach { (group, groupItems) ->
                        item(key = "header-${group.name}") {
                            Row(
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(6.dp),
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .padding(horizontal = 16.dp, vertical = 10.dp),
                            ) {
                                if (group == NotificationTimeGroup.PINNED) {
                                    Icon(
                                        Icons.Default.PushPin,
                                        contentDescription = null,
                                        tint = NTBrandBlue,
                                        modifier = Modifier.size(14.dp),
                                    )
                                }
                                NTText(
                                    group.label.uppercase(Locale.US),
                                    style = MaterialTheme.typography.labelSmall,
                                    fontWeight = FontWeight.ExtraBold,
                                    letterSpacing = 0.9.sp,
                                    color = if (group == NotificationTimeGroup.PINNED) NTBrandBlue
                                    else MaterialTheme.colorScheme.onSurfaceVariant,
                                )
                                HorizontalDivider(
                                    modifier = Modifier.weight(1f).padding(start = 6.dp),
                                    thickness = 0.6.dp,
                                    color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.4f),
                                )
                            }
                        }

                        items(groupItems, key = { it.key }) { item ->
                            val isExpanded = item.key in expandedKeys
                            SwipeableNotificationRow(
                                item = item,
                                isExpanded = isExpanded,
                                isDark = isDark,
                                onTap = { handleItemTap(item) },
                                onToggleExpand = {
                                    expandedKeys = if (isExpanded) expandedKeys - item.key else expandedKeys + item.key
                                },
                                onToggleRead = { setItemRead(item, !item.isRead) },
                                onTogglePin = { toggleItemPin(item) },
                                onShare = { shareNotification(context, item) },
                                onDelete = { deleteItemWithUndo(item) },
                            )
                            HorizontalDivider(
                                modifier = Modifier.padding(start = 70.dp, end = 16.dp),
                                thickness = 0.6.dp,
                                color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.35f),
                            )
                        }
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun SwipeableNotificationRow(
    item: UnifiedNotification,
    isExpanded: Boolean,
    isDark: Boolean,
    onTap: () -> Unit,
    onToggleExpand: () -> Unit,
    onToggleRead: () -> Unit,
    onTogglePin: () -> Unit,
    onShare: () -> Unit,
    onDelete: () -> Unit,
) {
    val dismissState = rememberSwipeToDismissBoxState()
    LaunchedEffect(dismissState.currentValue) {
        when (dismissState.currentValue) {
            SwipeToDismissBoxValue.StartToEnd -> {
                onToggleRead()
                dismissState.snapTo(SwipeToDismissBoxValue.Settled)
            }
            SwipeToDismissBoxValue.EndToStart -> {
                onDelete()
                dismissState.snapTo(SwipeToDismissBoxValue.Settled)
            }
            SwipeToDismissBoxValue.Settled -> Unit
        }
    }

    SwipeToDismissBox(
        state = dismissState,
        enableDismissFromStartToEnd = true,
        enableDismissFromEndToStart = true,
        backgroundContent = {
            val dir = dismissState.dismissDirection
            val bg = when (dir) {
                SwipeToDismissBoxValue.StartToEnd -> if (item.isRead) Color(0xFF2563EB) else Color(0xFF059669)
                SwipeToDismissBoxValue.EndToStart -> NTBreakingRed
                SwipeToDismissBoxValue.Settled -> Color.Transparent
            }
            Box(
                modifier = Modifier
                    .fillMaxSize()
                    .background(bg)
                    .padding(horizontal = 22.dp),
            ) {
                if (dir == SwipeToDismissBoxValue.StartToEnd) {
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        modifier = Modifier.align(Alignment.CenterStart),
                    ) {
                        Icon(
                            if (item.isRead) Icons.Default.MarkEmailUnread else Icons.Default.MarkEmailRead,
                            contentDescription = null,
                            tint = Color.White,
                            modifier = Modifier.size(20.dp),
                        )
                        Spacer(Modifier.width(8.dp))
                        NTText(
                            if (item.isRead) "Unread" else "Read",
                            color = Color.White,
                            fontWeight = FontWeight.Bold,
                            style = MaterialTheme.typography.labelLarge,
                        )
                    }
                } else if (dir == SwipeToDismissBoxValue.EndToStart) {
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        modifier = Modifier.align(Alignment.CenterEnd),
                    ) {
                        NTText(
                            "Remove",
                            color = Color.White,
                            fontWeight = FontWeight.Bold,
                            style = MaterialTheme.typography.labelLarge,
                        )
                        Spacer(Modifier.width(8.dp))
                        Icon(
                            Icons.Default.DeleteOutline,
                            contentDescription = null,
                            tint = Color.White,
                            modifier = Modifier.size(20.dp),
                        )
                    }
                }
            }
        },
    ) {
        NotificationCardContent(
            item = item,
            isExpanded = isExpanded,
            isDark = isDark,
            onTap = onTap,
            onToggleExpand = onToggleExpand,
            onToggleRead = onToggleRead,
            onTogglePin = onTogglePin,
            onShare = onShare,
            onDelete = onDelete,
        )
    }
}

@Composable
private fun NotificationCardContent(
    item: UnifiedNotification,
    isExpanded: Boolean,
    isDark: Boolean,
    onTap: () -> Unit,
    onToggleExpand: () -> Unit,
    onToggleRead: () -> Unit,
    onTogglePin: () -> Unit,
    onShare: () -> Unit,
    onDelete: () -> Unit,
) {
    val visual = remember(item.category, item.isLive, item.isBreaking, item.isBroadcast) { visualFor(item) }
    val actionable = remember(item.destination) { isActionableDestination(item.destination) }
    val actionLabel = remember(item.destination) { destinationActionLabel(item.destination) }
    var rowMenuOpen by remember { mutableStateOf(false) }

    val rowBg = when {
        !item.isRead -> NTBrandBlue.copy(alpha = if (isDark) 0.11f else 0.055f)
        else -> MaterialTheme.colorScheme.background
    }

    Column(
        modifier = Modifier
            .fillMaxWidth()
            .background(rowBg)
            .clickable(onClick = onTap)
            .padding(start = 10.dp, end = 10.dp, top = 13.dp, bottom = 10.dp),
    ) {
        Row(verticalAlignment = Alignment.Top, modifier = Modifier.fillMaxWidth()) {
            // Unread dot gutter + Semantic category badge
            Box(
                modifier = Modifier.width(54.dp),
                contentAlignment = Alignment.TopStart,
            ) {
                Box(
                    modifier = Modifier
                        .padding(start = 11.dp, top = 2.dp)
                        .size(40.dp)
                        .clip(RoundedCornerShape(12.dp))
                        .background(visual.tint.copy(alpha = if (isDark) 0.22f else 0.12f)),
                    contentAlignment = Alignment.Center,
                ) {
                    Icon(
                        visual.icon,
                        contentDescription = null,
                        tint = if (isDark && visual.tint == NTBrandBlue) Color(0xFF84B8FF) else visual.tint,
                        modifier = Modifier.size(20.dp),
                    )
                }
                if (!item.isRead) {
                    Box(
                        modifier = Modifier
                            .padding(top = 18.dp, start = 1.dp)
                            .size(6.dp)
                            .clip(CircleShape)
                            .background(NTBrandBlue),
                    )
                }
            }

            Spacer(Modifier.width(6.dp))

            Column(modifier = Modifier.weight(1f)) {
                // Meta row: badge pill + pinned icon + relative timestamp
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(6.dp),
                    modifier = Modifier.fillMaxWidth(),
                ) {
                    if (item.isLive || item.isBreaking) {
                        Surface(
                            color = visual.tint,
                            shape = RoundedCornerShape(5.dp),
                        ) {
                            NTText(
                                visual.badgeLabel,
                                translate = false,
                                style = MaterialTheme.typography.labelSmall.copy(fontSize = 9.5.sp),
                                fontWeight = FontWeight.ExtraBold,
                                letterSpacing = 0.5.sp,
                                color = Color.White,
                                modifier = Modifier.padding(horizontal = 5.dp, vertical = 1.dp),
                            )
                        }
                    } else {
                        NTText(
                            visual.badgeLabel,
                            translate = false,
                            style = MaterialTheme.typography.labelSmall.copy(fontSize = 10.5.sp),
                            fontWeight = FontWeight.Bold,
                            color = if (isDark && visual.tint == NTBrandBlue) Color(0xFF84B8FF) else visual.tint,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis,
                        )
                    }
                    if (item.isPinned) {
                        Icon(
                            Icons.Default.PushPin,
                            contentDescription = "Pinned",
                            tint = NTBrandBlue,
                            modifier = Modifier.size(12.dp),
                        )
                    }
                    Spacer(Modifier.weight(1f))
                    val rel = remember(item.createdAtMillis) { formatRelativeTime(item.createdAtMillis) }
                    if (rel.isNotBlank()) {
                        NTText(
                            rel,
                            translate = false,
                            style = MaterialTheme.typography.labelSmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                        )
                    }
                }

                Spacer(Modifier.height(4.dp))

                NTText(
                    item.title,
                    translate = false,
                    style = MaterialTheme.typography.titleSmall.copy(lineHeight = 20.sp),
                    fontWeight = if (item.isRead) FontWeight.Medium else FontWeight.ExtraBold,
                    color = MaterialTheme.colorScheme.onSurface,
                    maxLines = if (isExpanded) 10 else 3,
                    overflow = TextOverflow.Ellipsis,
                )

                if (item.body.isNotBlank()) {
                    Spacer(Modifier.height(3.dp))
                    NTText(
                        item.body,
                        translate = false,
                        style = MaterialTheme.typography.bodySmall.copy(lineHeight = 18.sp),
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        maxLines = if (isExpanded) 25 else 2,
                        overflow = TextOverflow.Ellipsis,
                    )
                }

                // Inline destination pill + quick controls row
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(2.dp),
                    modifier = Modifier.fillMaxWidth().padding(top = 6.dp),
                ) {
                    if (actionable && actionLabel.isNotBlank()) {
                        Surface(
                            color = NTBrandBlue.copy(alpha = if (isDark) 0.18f else 0.09f),
                            shape = RoundedCornerShape(999.dp),
                        ) {
                            Row(
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(4.dp),
                                modifier = Modifier.padding(horizontal = 8.dp, vertical = 3.dp),
                            ) {
                                Icon(
                                    if (item.destination.startsWith("http")) Icons.Default.OpenInBrowser
                                    else Icons.Default.OpenInNew,
                                    contentDescription = null,
                                    tint = if (isDark) Color(0xFF84B8FF) else NTBrandBlue,
                                    modifier = Modifier.size(12.dp),
                                )
                                NTText(
                                    actionLabel,
                                    style = MaterialTheme.typography.labelSmall.copy(fontSize = 10.5.sp),
                                    fontWeight = FontWeight.SemiBold,
                                    color = if (isDark) Color(0xFF84B8FF) else NTBrandBlue,
                                )
                            }
                        }
                    } else if (item.body.length > 90) {
                        Row(
                            verticalAlignment = Alignment.CenterVertically,
                            modifier = Modifier
                                .clip(RoundedCornerShape(8.dp))
                                .clickable(onClick = onToggleExpand)
                                .padding(horizontal = 4.dp, vertical = 2.dp),
                        ) {
                            NTText(
                                if (isExpanded) "Less" else "Read more",
                                style = MaterialTheme.typography.labelSmall,
                                fontWeight = FontWeight.SemiBold,
                                color = if (isDark) Color(0xFF84B8FF) else NTBrandBlue,
                            )
                            Icon(
                                if (isExpanded) Icons.Default.KeyboardArrowUp else Icons.Default.KeyboardArrowDown,
                                contentDescription = null,
                                tint = if (isDark) Color(0xFF84B8FF) else NTBrandBlue,
                                modifier = Modifier.size(15.dp),
                            )
                        }
                    }
                    Spacer(Modifier.weight(1f))
                    IconButton(onClick = onTogglePin, modifier = Modifier.size(30.dp)) {
                        Icon(
                            Icons.Default.PushPin,
                            contentDescription = if (item.isPinned) "Unpin" else "Pin",
                            tint = if (item.isPinned) NTBrandBlue
                            else MaterialTheme.colorScheme.onSurfaceVariant.copy(alpha = 0.6f),
                            modifier = Modifier.size(15.dp),
                        )
                    }
                    IconButton(onClick = onShare, modifier = Modifier.size(30.dp)) {
                        Icon(
                            Icons.Default.Share,
                            contentDescription = "Share alert",
                            tint = MaterialTheme.colorScheme.onSurfaceVariant.copy(alpha = 0.65f),
                            modifier = Modifier.size(15.dp),
                        )
                    }
                    Box {
                        IconButton(onClick = { rowMenuOpen = true }, modifier = Modifier.size(30.dp)) {
                            Icon(
                                Icons.Default.MoreVert,
                                contentDescription = "More actions",
                                tint = MaterialTheme.colorScheme.onSurfaceVariant.copy(alpha = 0.7f),
                                modifier = Modifier.size(16.dp),
                            )
                        }
                        DropdownMenu(
                            expanded = rowMenuOpen,
                            onDismissRequest = { rowMenuOpen = false },
                        ) {
                            DropdownMenuItem(
                                text = { NTText(if (item.isRead) "Mark unread" else "Mark read") },
                                leadingIcon = {
                                    Icon(
                                        if (item.isRead) Icons.Default.MarkEmailUnread else Icons.Default.MarkEmailRead,
                                        contentDescription = null,
                                    )
                                },
                                onClick = { rowMenuOpen = false; onToggleRead() },
                            )
                            DropdownMenuItem(
                                text = { NTText(if (item.isPinned) "Unpin alert" else "Pin to top") },
                                leadingIcon = { Icon(Icons.Default.PushPin, contentDescription = null) },
                                onClick = { rowMenuOpen = false; onTogglePin() },
                            )
                            if (item.body.isNotBlank()) {
                                DropdownMenuItem(
                                    text = { NTText(if (isExpanded) "Collapse preview" else "Expand full text") },
                                    leadingIcon = {
                                        Icon(
                                            if (isExpanded) Icons.Default.KeyboardArrowUp else Icons.Default.KeyboardArrowDown,
                                            contentDescription = null,
                                        )
                                    },
                                    onClick = { rowMenuOpen = false; onToggleExpand() },
                                )
                            }
                            DropdownMenuItem(
                                text = { NTText("Share") },
                                leadingIcon = { Icon(Icons.Default.Share, contentDescription = null) },
                                onClick = { rowMenuOpen = false; onShare() },
                            )
                            DropdownMenuItem(
                                text = { NTText("Remove", color = NTBreakingRed) },
                                leadingIcon = { Icon(Icons.Default.DeleteOutline, contentDescription = null, tint = NTBreakingRed) },
                                onClick = { rowMenuOpen = false; onDelete() },
                            )
                        }
                    }
                }
            }

            if (item.imageUrl.isNotBlank()) {
                Spacer(Modifier.width(10.dp))
                AsyncImage(
                    model = item.imageUrl,
                    contentDescription = null,
                    contentScale = ContentScale.Crop,
                    modifier = Modifier
                        .padding(top = 4.dp, end = 4.dp)
                        .size(width = 72.dp, height = 72.dp)
                        .clip(RoundedCornerShape(12.dp))
                        .background(MaterialTheme.colorScheme.surfaceVariant),
                )
            }
        }
    }
}

@Composable
private fun NotificationEmptyState(
    filter: NotificationFilter,
    hasQuery: Boolean,
    isDark: Boolean,
    onReset: () -> Unit,
    onOpenAlerts: () -> Unit,
) {
    val (title, subtitle) = when {
        hasQuery -> "No matching alerts" to "Try another keyword or clear your search filter."
        filter == NotificationFilter.UNREAD -> "You’re all caught up" to "No unread breaking stories or announcements right now."
        filter == NotificationFilter.BREAKING -> "No breaking alerts" to "Urgent breaking headlines will appear here immediately."
        filter == NotificationFilter.LIVE -> "No live alerts" to "Live newsroom alerts and developments will show up here."
        filter == NotificationFilter.ANNOUNCEMENTS -> "No NewsTally updates" to "Official announcements and product notes will appear here."
        filter == NotificationFilter.PINNED -> "Nothing pinned yet" to "Tap the pin icon on any notification to keep it at the top."
        else -> "You’re all caught up" to "Breaking news, live alerts, and official NewsTally updates will appear here."
    }

    Column(
        horizontalAlignment = Alignment.CenterHorizontally,
        modifier = Modifier
            .fillMaxWidth()
            .padding(horizontal = 32.dp, vertical = 56.dp),
    ) {
        Box(
            modifier = Modifier
                .size(72.dp)
                .clip(CircleShape)
                .background(NTBrandBlue.copy(alpha = if (isDark) 0.18f else 0.10f)),
            contentAlignment = Alignment.Center,
        ) {
            Icon(
                if (filter == NotificationFilter.PINNED) Icons.Default.PushPin else Icons.Default.NotificationsNone,
                contentDescription = null,
                tint = if (isDark) Color(0xFF84B8FF) else NTBrandBlue,
                modifier = Modifier.size(34.dp),
            )
        }
        Spacer(Modifier.height(16.dp))
        NTText(
            title,
            style = MaterialTheme.typography.titleMedium,
            fontWeight = FontWeight.Bold,
            color = MaterialTheme.colorScheme.onSurface,
        )
        Spacer(Modifier.height(6.dp))
        NTText(
            subtitle,
            style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            modifier = Modifier.padding(horizontal = 8.dp),
        )
        Spacer(Modifier.height(18.dp))
        if (hasQuery || filter != NotificationFilter.ALL) {
            OutlinedButton(
                onClick = onReset,
                shape = RoundedCornerShape(999.dp),
            ) {
                NTText("Show all alerts")
            }
        } else {
            OutlinedButton(
                onClick = onOpenAlerts,
                shape = RoundedCornerShape(999.dp),
            ) {
                Icon(Icons.Default.Tune, contentDescription = null, modifier = Modifier.size(16.dp))
                Spacer(Modifier.width(6.dp))
                NTText("Customize alerts")
            }
        }
    }
}
'''


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_android_v50.py <source_repo_dir>")
    root = pathlib.Path(sys.argv[1])
    java = root / "native-android/app/src/main/java/in/newstally/app"

    # 1. Upgrade NativeNotificationStore.kt
    store_path = java / "notifications/NativeNotificationStore.kt"
    store_path.write_text(NOTIFICATION_STORE_KT, encoding="utf-8")

    # 2. Enrich NewsTallyMessagingService.kt to pass imageUrl, isLive, isBreaking
    msg_path = java / "notifications/NewsTallyMessagingService.kt"
    msg = msg_path.read_text(encoding="utf-8")
    msg = replace_once(
        msg,
        '        NativeNotificationStore.add(this, id, title, body, category, destination)',
        '''        val imageUrl = data["imageUrl"].orEmpty().ifBlank { data["image"].orEmpty() }
        val isBreaking = data["isBreaking"].equals("true", true) ||
            data["priority"].equals("high", true) ||
            category.contains("breaking", true) ||
            title.trim().startsWith("breaking", true)
        NativeNotificationStore.add(
            this,
            id,
            title,
            body,
            category,
            destination,
            imageUrl = imageUrl,
            isLive = isLive,
            isBreaking = isBreaking,
        )''',
        "NewsTallyMessagingService.add enrichment",
    )
    msg_path.write_text(msg, encoding="utf-8")

    # 3. Enrich BroadcastRepository.kt safely with optional fields
    bcast_path = java / "broadcasts/BroadcastRepository.kt"
    bcast_path.write_text(BROADCAST_REPO_KT, encoding="utf-8")

    # 4. Create flagship ui/NativeNotificationsScreen.kt
    screen_path = java / "ui/NativeNotificationsScreen.kt"
    screen_path.write_text(NOTIFICATIONS_SCREEN_KT, encoding="utf-8")

    # 5. Wire NativeNotificationsScreen + fix Home bell Back navigation in NewsTallyApp.kt
    app_path = java / "ui/NewsTallyApp.kt"
    app = app_path.read_text(encoding="utf-8")

    # Fix Home bell icons so Back returns cleanly to Home
    old_bell = 'onNotifications = { tab = AppTab.NOTIFICATIONS },'
    bell_count = app.count(old_bell)
    if bell_count != 2:
        raise RuntimeError(f"Expected 2 Home bell onNotifications sites, found {bell_count}")
    app = app.replace(old_bell, 'onNotifications = { pushTab(AppTab.NOTIFICATIONS) },')

    # Wire AppTab.NOTIFICATIONS to NativeNotificationsScreen
    app = replace_once(
        app,
        'AppTab.NOTIFICATIONS -> NotificationsScreen()',
        '''AppTab.NOTIFICATIONS -> NativeNotificationsScreen(
                                repository = repository,
                                onOpenArticle = { item ->
                                    selectedArticle = item
                                    articleOrigin = AppTab.NOTIFICATIONS
                                    tab = AppTab.ARTICLE
                                },
                                onOpenDestination = { dest ->
                                    when (dest) {
                                        "home" -> switchPrimary(AppTab.HOME) {}
                                        "live" -> switchPrimary(AppTab.LIVE) {}
                                        "search" -> switchPrimary(AppTab.SEARCH) {}
                                        "shorts" -> switchPrimary(AppTab.SHORTS) {}
                                        "profile" -> switchPrimary(AppTab.PROFILE) {}
                                        "alerts" -> pushTab(AppTab.ALERTS)
                                        "settings" -> pushTab(AppTab.SETTINGS)
                                        "daybook" -> pushTab(AppTab.DAYBOOK)
                                        "topics" -> pushTab(AppTab.TOPICS)
                                        "library" -> pushTab(AppTab.LIBRARY)
                                        "weather" -> pushTab(AppTab.WEATHER)
                                        "india" -> pushTab(AppTab.INDIA)
                                        "education" -> pushTab(AppTab.EDUCATION)
                                        "ask" -> pushTab(AppTab.ASK)
                                        "videos" -> pushTab(AppTab.VIDEOS)
                                        "appearance" -> pushTab(AppTab.APPEARANCE)
                                        "widgets" -> pushTab(AppTab.WIDGETS)
                                    }
                                },
                                onOpenBrowser = { url -> NewsTallyBrowserController.open(url) },
                                onOpenAlerts = { pushTab(AppTab.ALERTS) },
                            )''',
        "AppTab.NOTIFICATIONS route wiring",
    )

    # Remove old unused basic NotificationsScreen() cleanly
    start_marker = "@Composable\nprivate fun NotificationsScreen() {"
    end_marker = "\n@Composable\nprivate fun NativeAppLockScreen("
    s_idx = app.find(start_marker)
    e_idx = app.find(end_marker)
    if s_idx == -1 or e_idx == -1 or e_idx <= s_idx:
        raise RuntimeError(f"Could not locate old NotificationsScreen boundaries: {s_idx}, {e_idx}")
    app = app[:s_idx] + app[e_idx + 1:]

    app_path.write_text(app, encoding="utf-8")
    print("Applied NewsTally Android 3.00.50 (Flagship NTM UI 3.0 Notifications Center) successfully.")


if __name__ == "__main__":
    main()
