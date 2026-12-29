#!/usr/bin/env python3
"""
NewsTally Android 3.00.40 full feature upgrade patch (everything requested except
live cricket score):
  - #1 Verified Android App Links (assetlinks.json already live on Cloudflare edge;
       manifest already has android:autoVerify="true")
  - #2 Global Audio News TTS Engine + Morning Briefing Queue + Floating Mini Player
  - #4 Custom Topic/Keyword/State Breaking Alerts + Digest Mode + Quiet Hours
       (wired into NewsTallyMessagingService & NativeAlertsScreen)
  - #5 Reader Comfort Focus Mode + Branded 1080x1080 Quote Card Generator & Share
  - #6 Smart Morning Offline Pack (Top 30, Wi-Fi-only toggle) + Reading Streak
  - #7 "↑ N new updates" floating pill on Home + Coil 3 hero image prefetching
  - #8 Launcher App Shortcuts (res/xml/shortcuts.xml) + Video Picture-in-Picture (PiP)
  - #9 Skippable 10-second First-Launch Onboarding (Language, State, 3+ Interests)
  - #10 Tablet / Foldable Two-Pane Master-Detail Layout (screenWidthDp >= 840)
  - #11 AutheNT hygiene stays enforced by build-android.yml pre-build stripper.
"""
from __future__ import annotations

import pathlib
import sys


def write_file(path: pathlib.Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    print(f"[v40] wrote {path.name}")


def replace_once(path: pathlib.Path, old: str, new: str, label: str) -> None:
    src = path.read_text(encoding="utf-8")
    if new in src:
        print(f"[v40] skip (already patched): {label}")
        return
    count = src.count(old)
    if count != 1:
        raise RuntimeError(f"[v40] {label}: expected 1 anchor in {path.name}, found {count}")
    path.write_text(src.replace(old, new, 1), encoding="utf-8")
    print(f"[v40] patched: {label}")


SHORTCUTS_XML = """<?xml version="1.0" encoding="utf-8"?>
<shortcuts xmlns:android="http://schemas.android.com/apk/res/android">
    <shortcut
        android:shortcutId="live_news"
        android:enabled="true"
        android:icon="@mipmap/ic_launcher"
        android:shortcutShortLabel="@string/shortcut_live_short"
        android:shortcutLongLabel="@string/shortcut_live_long">
        <intent
            android:action="android.intent.action.VIEW"
            android:targetPackage="in.newstally.app"
            android:targetClass="in.newstally.app.MainActivity">
            <extra android:name="in.newstally.app.OPEN_DESTINATION" android:value="live" />
        </intent>
    </shortcut>
    <shortcut
        android:shortcutId="ntquick_shorts"
        android:enabled="true"
        android:icon="@mipmap/ic_launcher"
        android:shortcutShortLabel="@string/shortcut_ntquick_short"
        android:shortcutLongLabel="@string/shortcut_ntquick_long">
        <intent
            android:action="android.intent.action.VIEW"
            android:targetPackage="in.newstally.app"
            android:targetClass="in.newstally.app.MainActivity">
            <extra android:name="in.newstally.app.OPEN_DESTINATION" android:value="shorts" />
        </intent>
    </shortcut>
    <shortcut
        android:shortcutId="search_news"
        android:enabled="true"
        android:icon="@mipmap/ic_launcher"
        android:shortcutShortLabel="@string/shortcut_search_short"
        android:shortcutLongLabel="@string/shortcut_search_long">
        <intent
            android:action="android.intent.action.VIEW"
            android:targetPackage="in.newstally.app"
            android:targetClass="in.newstally.app.MainActivity">
            <extra android:name="in.newstally.app.OPEN_DESTINATION" android:value="search" />
        </intent>
    </shortcut>
    <shortcut
        android:shortcutId="saved_library"
        android:enabled="true"
        android:icon="@mipmap/ic_launcher"
        android:shortcutShortLabel="@string/shortcut_saved_short"
        android:shortcutLongLabel="@string/shortcut_saved_long">
        <intent
            android:action="android.intent.action.VIEW"
            android:targetPackage="in.newstally.app"
            android:targetClass="in.newstally.app.MainActivity">
            <extra android:name="in.newstally.app.OPEN_DESTINATION" android:value="library" />
        </intent>
    </shortcut>
</shortcuts>
"""

SHORTCUT_STRINGS_XML = """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="shortcut_live_short">Live News</string>
    <string name="shortcut_live_long">Open Breaking Live News</string>
    <string name="shortcut_ntquick_short">NTquick</string>
    <string name="shortcut_ntquick_long">Open NTquick Short Reads</string>
    <string name="shortcut_search_short">Search</string>
    <string name="shortcut_search_long">Search NewsTally</string>
    <string name="shortcut_saved_short">Saved</string>
    <string name="shortcut_saved_long">Open Saved &amp; Offline Pack</string>
</resources>
"""

FILE_PATHS_XML = """<?xml version="1.0" encoding="utf-8"?>
<paths xmlns:android="http://schemas.android.com/apk/res/android">
    <external-files-path name="app_downloads" path="Download/" />
    <cache-path name="quote_cards" path="quote_cards/" />
</paths>
"""

AUDIO_MANAGER_KT = """package `in`.newstally.app.audio

import android.content.Context
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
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
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Pause
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.SkipNext
import androidx.compose.material.icons.filled.VolumeUp
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import `in`.newstally.app.data.NewsArticle
import `in`.newstally.app.ui.NTText
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import java.util.Locale

data class AudioPlaybackState(
    val visible: Boolean = false,
    val playing: Boolean = false,
    val title: String = "",
    val subtitle: String = "",
    val index: Int = 0,
    val total: Int = 0,
    val rate: Float = 1.0f,
    val activeArticleId: String = "",
    val error: String = "",
)

/**
 * Global on-device TextToSpeech engine powering "Sunke Padhein" single-article
 * playback and the Morning Briefing queue with a persistent mini player bar.
 */
object NativeNewsAudioManager {
    private val rates = listOf(0.85f, 1.0f, 1.25f, 1.5f)
    private var tts: TextToSpeech? = null
    private var ready = false
    private var queue: List<NewsArticle> = emptyList()
    private var currentIndex = 0
    private var pendingSpeak = false

    private val _state = MutableStateFlow(AudioPlaybackState())
    val state: StateFlow<AudioPlaybackState> = _state.asStateFlow()

    private fun ensureTts(context: Context, onReady: () -> Unit) {
        if (tts != null && ready) {
            onReady()
            return
        }
        val appCtx = context.applicationContext
        if (tts == null) {
            tts = TextToSpeech(appCtx) { status ->
                ready = status == TextToSpeech.SUCCESS
                if (ready) {
                    tts?.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                        override fun onStart(utteranceId: String?) = Unit
                        override fun onDone(utteranceId: String?) {
                            if (utteranceId == "nt_item_" + currentIndex) {
                                if (currentIndex + 1 < queue.size) {
                                    currentIndex += 1
                                    speakCurrent()
                                } else {
                                    _state.value = _state.value.copy(playing = false, subtitle = "Briefing complete")
                                }
                            }
                        }
                        @Deprecated("Deprecated in Java")
                        override fun onError(utteranceId: String?) {
                            _state.value = _state.value.copy(playing = false, error = "Audio playback interrupted")
                        }
                    })
                    if (pendingSpeak) {
                        pendingSpeak = false
                        speakCurrent()
                    }
                } else {
                    _state.value = _state.value.copy(playing = false, error = "Speech engine unavailable on this device")
                }
            }
        }
    }

    private fun pickLocaleForText(text: String): Locale {
        val hasDevanagari = text.any { it in '\\u0900'..'\\u097F' }
        return if (hasDevanagari) Locale("hi", "IN") else Locale("en", "IN")
    }

    private fun cleanText(raw: String): String =
        raw.replace(Regex("<[^>]+>"), " ")
            .replace(Regex("[#*>`]+"), " ")
            .replace(Regex("\\\\s+"), " ")
            .trim()

    private fun speakCurrent() {
        val engine = tts ?: return
        val item = queue.getOrNull(currentIndex) ?: return
        val spoken = cleanText(
            item.title + ". " + item.summary + ". " + item.body.ifBlank { item.description }
        ).take(3800)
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
        runCatching { engine.speak(spoken, TextToSpeech.QUEUE_FLUSH, null, "nt_item_" + currentIndex) }
    }

    fun playArticle(context: Context, article: NewsArticle) {
        queue = listOf(article)
        currentIndex = 0
        pendingSpeak = true
        _state.value = _state.value.copy(
            visible = true,
            playing = true,
            title = article.title,
            subtitle = "Preparing audio…",
            index = 0,
            total = 1,
            activeArticleId = article.id,
            error = "",
        )
        ensureTts(context) {
            pendingSpeak = false
            speakCurrent()
        }
    }

    fun playBriefingQueue(context: Context, articles: List<NewsArticle>) {
        val filtered = articles.filter { it.title.isNotBlank() }.distinctBy { it.id }.take(12)
        if (filtered.isEmpty()) return
        queue = filtered
        currentIndex = 0
        pendingSpeak = true
        _state.value = _state.value.copy(
            visible = true,
            playing = true,
            title = filtered.first().title,
            subtitle = "Starting Morning Briefing (${filtered.size} stories)…",
            index = 0,
            total = filtered.size,
            activeArticleId = filtered.first().id,
            error = "",
        )
        ensureTts(context) {
            pendingSpeak = false
            speakCurrent()
        }
    }

    fun togglePauseResume() {
        val cur = _state.value
        if (!cur.visible) return
        if (cur.playing) {
            runCatching { tts?.stop() }
            _state.value = cur.copy(playing = false, subtitle = "Paused")
        } else {
            speakCurrent()
        }
    }

    fun playNext() {
        if (currentIndex + 1 < queue.size) {
            currentIndex += 1
            speakCurrent()
        } else {
            stop()
        }
    }

    fun cycleRate() {
        val idx = rates.indexOfFirst { it == _state.value.rate }.takeIf { it >= 0 } ?: 1
        val next = rates[(idx + 1) % rates.size]
        _state.value = _state.value.copy(rate = next)
        runCatching { tts?.setSpeechRate(next) }
        if (_state.value.playing) speakCurrent()
    }

    fun stop() {
        pendingSpeak = false
        runCatching { tts?.stop() }
        queue = emptyList()
        currentIndex = 0
        _state.value = AudioPlaybackState(rate = _state.value.rate)
    }
}

@Composable
fun NativeMiniAudioPlayer(modifier: Modifier = Modifier) {
    val state by NativeNewsAudioManager.state.collectAsState()
    AnimatedVisibility(
        visible = state.visible,
        enter = slideInVertically { it } + fadeIn(),
        exit = slideOutVertically { it } + fadeOut(),
        modifier = modifier,
    ) {
        Surface(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 12.dp, vertical = 6.dp),
            shape = RoundedCornerShape(16.dp),
            color = MaterialTheme.colorScheme.surface,
            tonalElevation = 6.dp,
            shadowElevation = 6.dp,
            border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.7f)),
        ) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(horizontal = 10.dp, vertical = 8.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Box(
                    modifier = Modifier
                        .size(34.dp)
                        .clip(CircleShape)
                        .background(MaterialTheme.colorScheme.primary.copy(alpha = 0.14f)),
                    contentAlignment = Alignment.Center,
                ) {
                    Icon(
                        Icons.Default.VolumeUp,
                        contentDescription = null,
                        tint = MaterialTheme.colorScheme.primary,
                        modifier = Modifier.size(18.dp),
                    )
                }
                Column(modifier = Modifier.weight(1f)) {
                    NTText(
                        state.title,
                        translate = false,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                        style = MaterialTheme.typography.bodySmall,
                        fontWeight = FontWeight.Bold,
                    )
                    NTText(
                        state.error.ifBlank { state.subtitle },
                        translate = false,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                        fontSize = 11.sp,
                        color = if (state.error.isNotBlank()) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                }
                Surface(
                    shape = RoundedCornerShape(8.dp),
                    color = MaterialTheme.colorScheme.surfaceVariant,
                    modifier = Modifier.clickable { NativeNewsAudioManager.cycleRate() },
                ) {
                    NTText(
                        "${state.rate}x",
                        translate = false,
                        modifier = Modifier.padding(horizontal = 7.dp, vertical = 4.dp),
                        fontSize = 10.sp,
                        fontWeight = FontWeight.ExtraBold,
                    )
                }
                IconButton(onClick = { NativeNewsAudioManager.togglePauseResume() }, modifier = Modifier.size(32.dp)) {
                    Icon(
                        if (state.playing) Icons.Default.Pause else Icons.Default.PlayArrow,
                        contentDescription = if (state.playing) "Pause audio" else "Play audio",
                        tint = MaterialTheme.colorScheme.primary,
                    )
                }
                if (state.total > 1) {
                    IconButton(onClick = { NativeNewsAudioManager.playNext() }, modifier = Modifier.size(32.dp)) {
                        Icon(Icons.Default.SkipNext, contentDescription = "Next story")
                    }
                }
                IconButton(onClick = { NativeNewsAudioManager.stop() }, modifier = Modifier.size(30.dp)) {
                    Icon(Icons.Default.Close, contentDescription = "Close audio player", modifier = Modifier.size(18.dp))
                }
            }
        }
    }
}
"""

ALERT_PREFS_KT = """package `in`.newstally.app.notifications

import android.content.Context
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.FilterChip
import androidx.compose.material3.InputChip
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Switch
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import `in`.newstally.app.ui.NTText
import java.util.Calendar

/**
 * Synchronous SharedPreferences-backed alert filters used inside
 * NewsTallyMessagingService so quiet hours & keyword/digest preferences apply
 * immediately without blocking FCM delivery threads.
 */
object NativeAlertPreferencesStore {
    private const val PREFS = "newstally_alert_prefs_v1"
    private const val KEY_KEYWORDS = "keywords_csv"
    private const val KEY_STATES = "states_csv"
    private const val KEY_DIGEST_MODE = "digest_mode" // "instant" | "digest" | "breaking"
    private const val KEY_QUIET_ENABLED = "quiet_enabled"
    private const val KEY_QUIET_START = "quiet_start_hour"
    private const val KEY_QUIET_END = "quiet_end_hour"

    private fun prefs(ctx: Context) = ctx.applicationContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE)

    fun keywords(ctx: Context): List<String> =
        prefs(ctx).getString(KEY_KEYWORDS, "").orEmpty().split(",").map { it.trim() }.filter { it.isNotBlank() }.distinct()

    fun setKeywords(ctx: Context, items: List<String>) {
        prefs(ctx).edit().putString(KEY_KEYWORDS, items.map { it.trim() }.filter { it.isNotBlank() }.distinct().joinToString(",")).apply()
    }

    fun followedStates(ctx: Context): List<String> =
        prefs(ctx).getString(KEY_STATES, "").orEmpty().split(",").map { it.trim() }.filter { it.isNotBlank() }.distinct()

    fun setFollowedStates(ctx: Context, items: List<String>) {
        prefs(ctx).edit().putString(KEY_STATES, items.map { it.trim() }.filter { it.isNotBlank() }.distinct().joinToString(",")).apply()
    }

    fun digestMode(ctx: Context): String = prefs(ctx).getString(KEY_DIGEST_MODE, "instant").orEmpty().ifBlank { "instant" }
    fun setDigestMode(ctx: Context, mode: String) { prefs(ctx).edit().putString(KEY_DIGEST_MODE, mode).apply() }

    fun quietEnabled(ctx: Context): Boolean = prefs(ctx).getBoolean(KEY_QUIET_ENABLED, false)
    fun quietStartHour(ctx: Context): Int = prefs(ctx).getInt(KEY_QUIET_START, 22)
    fun quietEndHour(ctx: Context): Int = prefs(ctx).getInt(KEY_QUIET_END, 7)

    fun setQuietHours(ctx: Context, enabled: Boolean, startHour: Int, endHour: Int) {
        prefs(ctx).edit()
            .putBoolean(KEY_QUIET_ENABLED, enabled)
            .putInt(KEY_QUIET_START, startHour.coerceIn(0, 23))
            .putInt(KEY_QUIET_END, endHour.coerceIn(0, 23))
            .apply()
    }

    private fun inQuietWindow(hour: Int, start: Int, end: Int): Boolean =
        if (start == end) false
        else if (start < end) hour in start until end
        else hour >= start || hour < end

    fun shouldDeliverNow(ctx: Context, title: String, category: String, isBreaking: Boolean): Boolean {
        val mode = digestMode(ctx)
        val kw = keywords(ctx)
        val matchesKeyword = kw.any { title.contains(it, ignoreCase = true) || category.contains(it, ignoreCase = true) }

        if (quietEnabled(ctx) && !matchesKeyword) {
            val hour = Calendar.getInstance().get(Calendar.HOUR_OF_DAY)
            if (inQuietWindow(hour, quietStartHour(ctx), quietEndHour(ctx))) return false
        }

        return when (mode) {
            "breaking" -> isBreaking || matchesKeyword
            "digest" -> {
                val hour = Calendar.getInstance().get(Calendar.HOUR_OF_DAY)
                (hour == 8 || hour == 21) || matchesKeyword
            }
            else -> true
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun NativeCustomAlertsCard(context: Context) {
    var keywords by remember { mutableStateOf(NativeAlertPreferencesStore.keywords(context)) }
    var draft by remember { mutableStateOf("") }
    var digestMode by remember { mutableStateOf(NativeAlertPreferencesStore.digestMode(context)) }
    var quietEnabled by remember { mutableStateOf(NativeAlertPreferencesStore.quietEnabled(context)) }
    var quietStart by remember { mutableIntStateOf(NativeAlertPreferencesStore.quietStartHour(context)) }
    var quietEnd by remember { mutableIntStateOf(NativeAlertPreferencesStore.quietEndHour(context)) }

    Card(
        modifier = Modifier.fillMaxWidth().padding(top = 14.dp),
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.7f)),
    ) {
        Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            NTText("Custom Keywords & Quiet Hours", fontWeight = FontWeight.Bold)
            NTText(
                "Followed keywords (like ISRO, Budget, UP, Exams) always alert you immediately, even during Digest or Quiet Hours.",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(
                    value = draft,
                    onValueChange = { draft = it },
                    placeholder = { NTText("Add keyword (e.g. ISRO)") },
                    singleLine = true,
                    modifier = Modifier.weight(1f),
                )
                Button(onClick = {
                    val cleaned = draft.trim()
                    if (cleaned.isNotBlank() && keywords.none { it.equals(cleaned, ignoreCase = true) }) {
                        val next = (keywords + cleaned).take(20)
                        keywords = next
                        NativeAlertPreferencesStore.setKeywords(context, next)
                    }
                    draft = ""
                }) { NTText("Add") }
            }
            if (keywords.isNotEmpty()) {
                FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    keywords.forEach { kw ->
                        InputChip(
                            selected = true,
                            onClick = {
                                val next = keywords.filterNot { it == kw }
                                keywords = next
                                NativeAlertPreferencesStore.setKeywords(context, next)
                            },
                            label = { NTText("$kw ×", translate = false, fontSize = 11.sp) },
                        )
                    }
                }
            }
            NTText("Delivery mode", fontWeight = FontWeight.SemiBold, style = MaterialTheme.typography.bodySmall)
            FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                listOf("instant" to "Instant", "breaking" to "Breaking only", "digest" to "8 AM & 9 PM").forEach { (id, label) ->
                    FilterChip(
                        selected = digestMode == id,
                        onClick = {
                            digestMode = id
                            NativeAlertPreferencesStore.setDigestMode(context, id)
                        },
                        label = { NTText(label, fontSize = 11.sp) },
                    )
                }
            }
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    NTText("Quiet Hours", fontWeight = FontWeight.SemiBold)
                    NTText(
                        "${quietStart}:00 – ${quietEnd}:00 (stored silently in inbox)",
                        style = MaterialTheme.typography.labelSmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                }
                Switch(
                    checked = quietEnabled,
                    onCheckedChange = { on ->
                        quietEnabled = on
                        NativeAlertPreferencesStore.setQuietHours(context, on, quietStart, quietEnd)
                    },
                )
            }
        }
    }
}
"""

OFFLINE_HISTORY_KT = """package `in`.newstally.app.data

import android.content.Context
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import android.text.format.DateUtils
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Switch
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import `in`.newstally.app.ui.NTText
import kotlinx.coroutines.launch
import org.json.JSONArray
import org.json.JSONObject
import java.text.SimpleDateFormat
import java.util.Calendar
import java.util.Date
import java.util.Locale

data class ReadingStreakInfo(
    val streakDays: Int,
    val readToday: Int,
    val totalRead: Int,
)

/**
 * Tracks Daily Reading Streak and stores a compact "Morning Offline Pack"
 * (top 30 stories with summaries) for reliable metro / train / low-network reading.
 */
object NativeOfflineAndHistoryStore {
    private const val PREFS = "newstally_offline_streak_v1"
    private const val KEY_STREAK = "streak_days"
    private const val KEY_LAST_DAY = "last_read_day"
    private const val KEY_TODAY_COUNT = "today_read_count"
    private const val KEY_TOTAL_READ = "total_read_count"
    private const val KEY_PACK_JSON = "morning_offline_pack_json"
    private const val KEY_PACK_TIME = "morning_offline_pack_ms"
    private const val KEY_PACK_COUNT = "morning_offline_pack_count"
    private const val KEY_WIFI_ONLY = "offline_pack_wifi_only"

    private fun prefs(ctx: Context) = ctx.applicationContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
    private fun dayStamp(cal: Calendar = Calendar.getInstance()): String =
        SimpleDateFormat("yyyy-MM-dd", Locale.US).format(cal.time)

    fun recordRead(ctx: Context) {
        val p = prefs(ctx)
        val today = dayStamp()
        val last = p.getString(KEY_LAST_DAY, "").orEmpty()
        val yesterday = dayStamp(Calendar.getInstance().apply { add(Calendar.DAY_OF_YEAR, -1) })
        val streak = when (last) {
            today -> p.getInt(KEY_STREAK, 1).coerceAtLeast(1)
            yesterday -> p.getInt(KEY_STREAK, 0) + 1
            else -> 1
        }
        val todayCount = if (last == today) p.getInt(KEY_TODAY_COUNT, 0) + 1 else 1
        val total = p.getInt(KEY_TOTAL_READ, 0) + 1
        p.edit()
            .putString(KEY_LAST_DAY, today)
            .putInt(KEY_STREAK, streak)
            .putInt(KEY_TODAY_COUNT, todayCount)
            .putInt(KEY_TOTAL_READ, total)
            .apply()
    }

    fun streakInfo(ctx: Context): ReadingStreakInfo {
        val p = prefs(ctx)
        val today = dayStamp()
        val last = p.getString(KEY_LAST_DAY, "").orEmpty()
        val yesterday = dayStamp(Calendar.getInstance().apply { add(Calendar.DAY_OF_YEAR, -1) })
        val activeStreak = if (last == today || last == yesterday) p.getInt(KEY_STREAK, 0) else 0
        val todayCount = if (last == today) p.getInt(KEY_TODAY_COUNT, 0) else 0
        return ReadingStreakInfo(activeStreak, todayCount, p.getInt(KEY_TOTAL_READ, 0))
    }

    fun wifiOnly(ctx: Context): Boolean = prefs(ctx).getBoolean(KEY_WIFI_ONLY, true)
    fun setWifiOnly(ctx: Context, value: Boolean) { prefs(ctx).edit().putBoolean(KEY_WIFI_ONLY, value).apply() }
    fun packSavedAt(ctx: Context): Long = prefs(ctx).getLong(KEY_PACK_TIME, 0L)
    fun packCount(ctx: Context): Int = prefs(ctx).getInt(KEY_PACK_COUNT, 0)

    fun isWifiConnected(ctx: Context): Boolean = runCatching {
        val cm = ctx.applicationContext.getSystemService(Context.CONNECTIVITY_SERVICE) as ConnectivityManager
        val net = cm.activeNetwork ?: return false
        val caps = cm.getNetworkCapabilities(net) ?: return false
        caps.hasTransport(NetworkCapabilities.TRANSPORT_WIFI)
    }.getOrDefault(false)

    fun saveOfflinePack(ctx: Context, articles: List<NewsArticle>, force: Boolean = false): Int {
        if (!force && wifiOnly(ctx) && !isWifiConnected(ctx)) return 0
        val items = articles.filter { it.title.isNotBlank() }.distinctBy { it.id }.take(30)
        if (items.isEmpty()) return 0
        val arr = JSONArray()
        items.forEach { art ->
            runCatching {
                arr.put(
                    JSONObject()
                        .put("id", art.id)
                        .put("title", art.title)
                        .put("summary", art.summary)
                        .put("description", art.description)
                        .put("body", art.body.take(8000))
                        .put("category", art.category)
                        .put("image", art.image ?: "")
                        .put("publishedAt", art.publishedAt)
                        .put("author", art.author)
                        .put("isLiveNews", art.isLiveNews)
                )
            }
        }
        prefs(ctx).edit()
            .putString(KEY_PACK_JSON, arr.toString())
            .putLong(KEY_PACK_TIME, System.currentTimeMillis())
            .putInt(KEY_PACK_COUNT, arr.length())
            .apply()
        return arr.length()
    }

    fun loadOfflinePack(ctx: Context): List<NewsArticle> = runCatching {
        val raw = prefs(ctx).getString(KEY_PACK_JSON, "").orEmpty()
        if (raw.isBlank()) return emptyList()
        val arr = JSONArray(raw)
        (0 until arr.length()).mapNotNull { i ->
            val o = arr.optJSONObject(i) ?: return@mapNotNull null
            NewsArticle(
                id = o.optString("id"),
                title = o.optString("title"),
                summary = o.optString("summary"),
                description = o.optString("description"),
                body = o.optString("body"),
                category = o.optString("category"),
                image = o.optString("image").takeIf { it.isNotBlank() },
                publishedAt = o.optString("publishedAt"),
                author = o.optString("author"),
                isLiveNews = o.optBoolean("isLiveNews"),
            )
        }
    }.getOrDefault(emptyList())

    fun clearOfflinePack(ctx: Context) {
        prefs(ctx).edit().remove(KEY_PACK_JSON).remove(KEY_PACK_TIME).remove(KEY_PACK_COUNT).apply()
    }
}

@Composable
fun NativeOfflinePackCard(
    context: Context,
    repository: NewsTallyRepository,
    onOpenArticle: (NewsArticle) -> Unit,
) {
    val scope = rememberCoroutineScope()
    val streak = remember { NativeOfflineAndHistoryStore.streakInfo(context) }
    var wifiOnly by remember { mutableStateOf(NativeOfflineAndHistoryStore.wifiOnly(context)) }
    var packTime by remember { mutableLongStateOf(NativeOfflineAndHistoryStore.packSavedAt(context)) }
    var packCount by remember { mutableIntStateOf(NativeOfflineAndHistoryStore.packCount(context)) }
    var saving by remember { mutableStateOf(false) }
    var status by remember { mutableStateOf("") }

    Card(
        modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 6.dp),
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.7f)),
    ) {
        Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                NTText("Reading Streak & Offline Pack", fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
                NTText(
                    "${streak.streakDays}d streak · ${streak.readToday} today",
                    fontSize = 11.sp,
                    fontWeight = FontWeight.ExtraBold,
                    color = MaterialTheme.colorScheme.primary,
                )
            }
            NTText(
                if (packCount > 0 && packTime > 0L)
                    "$packCount stories ready offline · ${DateUtils.getRelativeTimeSpanString(packTime)}"
                else "Save today's Top 30 stories for metro / train / low-network reading.",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            Row(verticalAlignment = Alignment.CenterVertically) {
                NTText("Auto-save on Wi-Fi only", style = MaterialTheme.typography.labelMedium, modifier = Modifier.weight(1f))
                Switch(
                    checked = wifiOnly,
                    onCheckedChange = {
                        wifiOnly = it
                        NativeOfflineAndHistoryStore.setWifiOnly(context, it)
                    },
                )
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(
                    enabled = !saving,
                    onClick = {
                        saving = true
                        status = "Saving Top 30 stories…"
                        scope.launch {
                            runCatching {
                                val feed = repository.homeFeed("All", limit = 30).articles
                                val count = NativeOfflineAndHistoryStore.saveOfflinePack(context, feed, force = true)
                                packCount = count
                                packTime = NativeOfflineAndHistoryStore.packSavedAt(context)
                                status = if (count > 0) "Saved $count stories offline!" else "No stories available to save."
                            }.onFailure {
                                status = "Offline save failed — check connection."
                            }
                            saving = false
                        }
                    },
                ) { NTText(if (saving) "Saving…" else "Save Pack Now", fontSize = 12.sp) }
                if (packCount > 0) {
                    TextButton(onClick = {
                        val offline = NativeOfflineAndHistoryStore.loadOfflinePack(context)
                        offline.firstOrNull()?.let(onOpenArticle)
                    }) { NTText("Read offline", fontSize = 12.sp) }
                    Spacer(Modifier.weight(1f))
                    TextButton(onClick = {
                        NativeOfflineAndHistoryStore.clearOfflinePack(context)
                        packCount = 0
                        packTime = 0L
                        status = "Offline pack cleared."
                    }) { NTText("Clear", fontSize = 12.sp) }
                }
            }
            if (status.isNotBlank()) {
                NTText(status, fontSize = 11.sp, color = MaterialTheme.colorScheme.primary)
            }
        }
    }
}
"""

READER_TOOLS_KT = """package `in`.newstally.app.ui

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
import android.text.Layout
import android.text.StaticLayout
import android.text.TextPaint
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.core.content.FileProvider
import coil3.SingletonImageLoader
import coil3.request.ImageRequest
import `in`.newstally.app.data.NewsArticle
import java.io.File
import java.io.FileOutputStream

/**
 * Prefetches upcoming feed hero images into Coil 3's disk/memory cache so fast
 * scrolling feels instantaneous with zero blank image pop-in.
 */
fun preloadHeroImages(context: Context, urls: List<String?>) {
    val loader = runCatching { SingletonImageLoader.get(context.applicationContext) }.getOrNull() ?: return
    urls.asSequence()
        .mapNotNull { it?.trim() }
        .filter { it.startsWith("https://") || it.startsWith("http://") }
        .distinct()
        .take(5)
        .forEach { url ->
            runCatching {
                val req = ImageRequest.Builder(context.applicationContext)
                    .data(url)
                    .build()
                loader.enqueue(req)
            }
        }
}

/**
 * Renders a crisp 1080x1080 branded NewsTally Quote Card PNG and launches the
 * Android share sheet via FileProvider.
 */
fun shareQuoteCard(context: Context, article: NewsArticle, quoteText: String) {
    val size = 1080
    val bitmap = Bitmap.createBitmap(size, size, Bitmap.Config.ARGB_8888)
    val canvas = Canvas(bitmap)

    // Deep editorial dark canvas with subtle NewsTally blue glow
    val bgPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        shader = LinearGradient(
            0f, 0f, size.toFloat(), size.toFloat(),
            intArrayOf(Color.parseColor("#0A1020"), Color.parseColor("#060911"), Color.parseColor("#0D1528")),
            null,
            Shader.TileMode.CLAMP,
        )
    }
    canvas.drawRect(0f, 0f, size.toFloat(), size.toFloat(), bgPaint)

    // Top brand accent stripe (NewsTally Blue -> Red editorial accent)
    val barPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        shader = LinearGradient(
            0f, 0f, size.toFloat(), 0f,
            intArrayOf(Color.parseColor("#1769E0"), Color.parseColor("#104FAF"), Color.parseColor("#DC2626")),
            null,
            Shader.TileMode.CLAMP,
        )
    }
    canvas.drawRect(0f, 0f, size.toFloat(), 16f, barPaint)

    // Brand mark
    val brandPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.WHITE
        textSize = 54f
        typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
    }
    canvas.drawText("News", 84f, 126f, brandPaint)
    val newsW = brandPaint.measureText("News")
    brandPaint.color = Color.parseColor("#84B8FF")
    canvas.drawText("Tally", 84f + newsW, 126f, brandPaint)

    // Category pill
    val cat = article.category.ifBlank { "INDIA" }.uppercase()
    val catPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.parseColor("#84B8FF")
        textSize = 26f
        typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
    }
    val pillW = catPaint.measureText(cat) + 48f
    val pillRect = RectF(84f, 166f, 84f + pillW, 218f)
    val pillBg = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.parseColor("#241769E0") }
    canvas.drawRoundRect(pillRect, 26f, 26f, pillBg)
    canvas.drawText(cat, 108f, 201f, catPaint)

    // Giant quote glyph
    val glyphPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.parseColor("#1769E0")
        textSize = 150f
        typeface = Typeface.create(Typeface.SERIF, Typeface.BOLD)
    }
    canvas.drawText("“", 72f, 360f, glyphPaint)

    // Main quote body
    val quotePaint = TextPaint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.WHITE
        textSize = if (quoteText.length > 160) 44f else 54f
        typeface = Typeface.create(Typeface.SERIF, Typeface.BOLD)
    }
    val safeQuote = quoteText.trim().take(280).ifBlank { article.title }
    val layout = StaticLayout.Builder.obtain(safeQuote, 0, safeQuote.length, quotePaint, size - 168)
        .setAlignment(Layout.Alignment.ALIGN_NORMAL)
        .setLineSpacing(10f, 1.15f)
        .setMaxLines(8)
        .build()
    canvas.save()
    canvas.translate(84f, 365f)
    layout.draw(canvas)
    canvas.restore()

    // Footer divider & attribution
    val divPaint = Paint().apply { color = Color.parseColor("#33FFFFFF"); strokeWidth = 2f }
    canvas.drawLine(84f, 900f, size - 84f, 900f, divPaint)

    val footPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.parseColor("#B8C5DC")
        textSize = 28f
        typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.NORMAL)
    }
    canvas.drawText(article.author.ifBlank { "NewsTally Desk" }.take(40), 84f, 956f, footPaint)
    footPaint.color = Color.parseColor("#84B8FF")
    footPaint.typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
    canvas.drawText("newstally.in", 84f, 1000f, footPaint)

    // Save PNG & share via FileProvider
    val dir = File(context.cacheDir, "quote_cards").apply { mkdirs() }
    val outFile = File(dir, "newstally-quote-${System.currentTimeMillis()}.png")
    FileOutputStream(outFile).use { fos -> bitmap.compress(Bitmap.CompressFormat.PNG, 95, fos) }
    val uri = FileProvider.getUriForFile(context, "${context.packageName}.fileprovider", outFile)
    val shareIntent = Intent(Intent.ACTION_SEND).apply {
        type = "image/png"
        putExtra(Intent.EXTRA_STREAM, uri)
        putExtra(Intent.EXTRA_TEXT, "${article.title}\\nRead more on NewsTally: https://newstally.in")
        addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
    }
    context.startActivity(Intent.createChooser(shareIntent, "Share NewsTally Quote Card").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
}

@Composable
fun NativeReaderQuoteDialog(
    article: NewsArticle,
    onDismiss: () -> Unit,
    onShare: (String) -> Unit,
) {
    var quote by remember(article.id) {
        mutableStateOf(article.summary.ifBlank { article.title }.take(220))
    }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { NTText("Share Branded Quote Card") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                NTText("Edit or shorten the quote line to render as a crisp shareable card.", style = androidx.compose.material3.MaterialTheme.typography.bodySmall)
                OutlinedTextField(
                    value = quote,
                    onValueChange = { if (it.length <= 280) quote = it },
                    modifier = Modifier.fillMaxWidth(),
                    maxLines = 5,
                )
            }
        },
        confirmButton = {
            Button(onClick = { onShare(quote.trim().ifBlank { article.title }); onDismiss() }) {
                NTText("Share Image")
            }
        },
        dismissButton = {
            TextButton(onClick = onDismiss) { NTText("Cancel") }
        },
    )
}
"""

ONBOARDING_KT = """package `in`.newstally.app.ui

import android.content.Context
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.FilterChip
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import `in`.newstally.app.data.NativeLocalState
import `in`.newstally.app.settings.NativeSettingsStore
import kotlinx.coroutines.launch

object NativeOnboardingPrefs {
    private const val PREFS = "newstally_onboarding_v1"
    private const val KEY_DONE = "completed"

    fun isCompleted(context: Context): Boolean =
        context.applicationContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getBoolean(KEY_DONE, false)

    fun markCompleted(context: Context) {
        context.applicationContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().putBoolean(KEY_DONE, true).apply()
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun NativeOnboardingOverlay(
    context: Context,
    onLanguagePick: (String) -> Unit,
    onDone: () -> Unit,
) {
    val scope = rememberCoroutineScope()
    var step by remember { mutableIntStateOf(0) }
    var selectedLang by remember { mutableStateOf("en") }
    var selectedState by remember { mutableStateOf("India") }
    var selectedTopics by remember { mutableStateOf(setOf("India", "Technology", "Cricket")) }

    val langs = listOf("en" to "English", "hi" to "हिन्दी", "mr" to "मराठी", "bn" to "বাংলা", "ta" to "தமிழ்", "te" to "తెలుగు", "gu" to "ગુજરાતી")
    val states = listOf("India", "Uttar Pradesh", "Maharashtra", "Delhi", "Bihar", "Gujarat", "Karnataka", "Tamil Nadu", "West Bengal", "Rajasthan", "Madhya Pradesh")
    val topics = listOf("India", "World", "Business", "Technology", "Sports", "Cricket", "Science", "Entertainment", "Education", "Health")

    Column(
        Modifier
            .fillMaxSize()
            .background(MaterialTheme.colorScheme.background)
            .padding(24.dp)
            .verticalScroll(rememberScrollState()),
        verticalArrangement = Arrangement.spacedBy(16.dp),
    ) {
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            NewsTallyWordmark(fontSize = 26.sp)
            Spacer(Modifier.weight(1f))
            TextButton(onClick = {
                NativeOnboardingPrefs.markCompleted(context)
                onDone()
            }) { NTText("Skip") }
        }
        if (step == 0) {
            NTText("Apna NewsTally set karein (1/2)", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.ExtraBold)
            NTText("Choose your preferred language and region for instant local headlines.", color = MaterialTheme.colorScheme.onSurfaceVariant)
            NTText("Language", fontWeight = FontWeight.Bold)
            FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                langs.forEach { (code, label) ->
                    FilterChip(
                        selected = selectedLang == code,
                        onClick = { selectedLang = code; onLanguagePick(code) },
                        label = { NTText(label, translate = false) },
                    )
                }
            }
            NTText("State / Region", fontWeight = FontWeight.Bold)
            FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                states.forEach { st ->
                    FilterChip(
                        selected = selectedState == st,
                        onClick = { selectedState = st },
                        label = { NTText(st, translate = false) },
                    )
                }
            }
            Spacer(Modifier.height(12.dp))
            Button(onClick = { step = 1 }, modifier = Modifier.fillMaxWidth()) {
                NTText("Next: Pick Interests")
            }
        } else {
            NTText("3+ Interests chuno (2/2)", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.ExtraBold)
            NTText("Your For You feed personalizes instantly from the topics you follow.", color = MaterialTheme.colorScheme.onSurfaceVariant)
            FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                topics.forEach { topic ->
                    FilterChip(
                        selected = topic in selectedTopics,
                        onClick = {
                            selectedTopics = if (topic in selectedTopics) selectedTopics - topic else selectedTopics + topic
                        },
                        label = { NTText(topic) },
                    )
                }
            }
            Spacer(Modifier.height(12.dp))
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                TextButton(onClick = { step = 0 }) { NTText("Back") }
                Button(
                    modifier = Modifier.weight(1f),
                    onClick = {
                        scope.launch {
                            if (selectedState != "India") {
                                val slug = selectedState.lowercase().replace(" ", "-")
                                runCatching { NativeSettingsStore.setCachedLocalState(context, NativeLocalState(slug, selectedState)) }
                            }
                            runCatching {
                                val cur = NativeSettingsStore.readerPreferences(context)
                                NativeSettingsStore.setReaderPreferences(context, cur.copy(followedCategories = selectedTopics))
                            }
                            NativeOnboardingPrefs.markCompleted(context)
                            onDone()
                        }
                    },
                ) { NTText("Start Reading (${selectedTopics.size})") }
            }
        }
    }
}
"""


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: apply_android_v40.py <newstallyv1_dir>", file=sys.stderr)
        return 2
    root = pathlib.Path(sys.argv[1]).resolve()
    app = root / "native-android/app/src/main"
    java = app / "java/in/newstally/app"

    # 1) New modular resources & Kotlin files
    write_file(app / "res/xml/shortcuts.xml", SHORTCUTS_XML)
    write_file(app / "res/values/shortcuts.xml", SHORTCUT_STRINGS_XML)
    write_file(app / "res/xml/nt_file_paths.xml", FILE_PATHS_XML)
    write_file(java / "audio/NativeNewsAudioManager.kt", AUDIO_MANAGER_KT)
    write_file(java / "notifications/NativeAlertPreferencesStore.kt", ALERT_PREFS_KT)
    write_file(java / "data/NativeOfflineAndHistoryStore.kt", OFFLINE_HISTORY_KT)
    write_file(java / "ui/NativeReaderTools.kt", READER_TOOLS_KT)
    write_file(java / "ui/NativeOnboardingOverlay.kt", ONBOARDING_KT)

    # 2) AndroidManifest.xml — PiP + configChanges + App Shortcuts metadata
    manifest = app / "AndroidManifest.xml"
    replace_once(
        manifest,
        'android:windowSoftInputMode="adjustResize"\n            android:theme="@style/Theme.NewsTally.Splash">',
        'android:supportsPictureInPicture="true"\n            android:configChanges="screenSize|smallestScreenSize|screenLayout|orientation"\n            android:windowSoftInputMode="adjustResize"\n            android:theme="@style/Theme.NewsTally.Splash">\n            <meta-data android:name="android.app.shortcuts" android:resource="@xml/shortcuts" />',
        "Manifest PiP & shortcuts",
    )

    # 3) MainActivity.kt — PiP helper
    main_act = java / "MainActivity.kt"
    replace_once(
        main_act,
        "import android.content.Intent\n",
        "import android.app.Activity\nimport android.app.PictureInPictureParams\nimport android.content.Intent\nimport android.os.Build\nimport android.util.Rational\n",
        "MainActivity PiP imports",
    )
    replace_once(
        main_act,
        "        private val SAFE_DESTINATION_PATTERN = Regex(\"^[A-Za-z0-9:_-]+$\")\n    }",
        """        private val SAFE_DESTINATION_PATTERN = Regex("^[A-Za-z0-9:_-]+$")

        fun enterVideoPiP(activity: Activity?): Boolean {
            if (activity == null || Build.VERSION.SDK_INT < Build.VERSION_CODES.O) return false
            return runCatching {
                val params = PictureInPictureParams.Builder()
                    .setAspectRatio(Rational(16, 9))
                    .build()
                activity.enterPictureInPictureMode(params)
            }.getOrDefault(false)
        }
    }""",
        "MainActivity PiP helper",
    )

    # 4) NewsTallyMessagingService.kt — Quiet Hours & Digest Mode check
    fcm = java / "notifications/NewsTallyMessagingService.kt"
    replace_once(
        fcm,
        "        NativeNotificationStore.add(this, id, title, body, category, destination)\n        showNotification(id, title, body, destination, isArticleAlert)",
        "        NativeNotificationStore.add(this, id, title, body, category, destination)\n        if (NativeAlertPreferencesStore.shouldDeliverNow(this, title, category, isLive)) {\n            showNotification(id, title, body, destination, isArticleAlert)\n        }",
        "MessagingService quiet hours & digest",
    )

    # 5) NativeMoreFeatureScreens.kt — scrollable Alerts + Custom Keywords/Quiet Hours card
    more = java / "ui/NativeMoreFeatureScreens.kt"
    more_src = more.read_text(encoding="utf-8")
    missing_imports = []
    if "import androidx.compose.foundation.verticalScroll" not in more_src:
        missing_imports.append("import androidx.compose.foundation.verticalScroll")
    if "import `in`.newstally.app.notifications.NativeCustomAlertsCard" not in more_src:
        missing_imports.append("import `in`.newstally.app.notifications.NativeCustomAlertsCard")
    if missing_imports:
        replace_once(
            more,
            "import androidx.compose.foundation.background\n",
            "import androidx.compose.foundation.background\n" + "\n".join(missing_imports) + "\n",
            "AlertsScreen scroll & card imports",
        )
    replace_once(
        more,
        '        NativeBrandHeader("News Alerts")\n        Column(Modifier.padding(horizontal = 16.dp, vertical = 12.dp)) {',
        '        NativeBrandHeader("News Alerts")\n        Column(Modifier.verticalScroll(rememberScrollState()).padding(horizontal = 16.dp, vertical = 12.dp)) {',
        "AlertsScreen scrollable column",
    )
    replace_once(
        more,
        '            if (status.isNotBlank()) {\n                NTText(\n                    status,\n                    modifier = Modifier.padding(top = 10.dp),',
        '            NativeCustomAlertsCard(context)\n            if (status.isNotBlank()) {\n                NTText(\n                    status,\n                    modifier = Modifier.padding(top = 10.dp),',
        "AlertsScreen embed custom alerts card",
    )

    # 6) NativeDiscoveryScreens.kt — embed Reading Streak & Morning Offline Pack card
    disc = java / "ui/NativeDiscoveryScreens.kt"
    if "import `in`.newstally.app.data.NativeOfflinePackCard" not in disc.read_text(encoding="utf-8"):
        replace_once(
            disc,
            "import `in`.newstally.app.data.NewsTallyRepository\n",
            "import `in`.newstally.app.data.NativeOfflinePackCard\nimport `in`.newstally.app.data.NewsTallyRepository\n",
            "LibraryScreen offline pack import",
        )
    replace_once(
        disc,
        '        NativeBrandHeader("Your Library")\n        Column(Modifier.padding(horizontal = 16.dp, vertical = 8.dp)) {',
        '        NativeBrandHeader("Your Library")\n        NativeOfflinePackCard(appContext, repository, onOpenArticle)\n        Column(Modifier.padding(horizontal = 16.dp, vertical = 8.dp)) {',
        "LibraryScreen embed offline pack card",
    )

    # 7) NativeVideoPlayer.kt — PiP button & keep playing while in PiP
    vp = java / "ui/NativeVideoPlayer.kt"
    replace_once(
        vp,
        "import androidx.compose.material.icons.filled.Pause\n",
        "import android.app.Activity\nimport android.os.Build\nimport androidx.compose.material.icons.filled.Pause\nimport androidx.compose.material.icons.filled.PictureInPictureAlt\nimport `in`.newstally.app.MainActivity\n",
        "VideoPlayer PiP imports",
    )
    replace_once(
        vp,
        "                Lifecycle.Event.ON_PAUSE -> exoPlayer.pause()",
        "                Lifecycle.Event.ON_PAUSE -> {\n                    val inPip = Build.VERSION.SDK_INT >= Build.VERSION_CODES.O && (context as? Activity)?.isInPictureInPictureMode == true\n                    if (!inPip) exoPlayer.pause()\n                }",
        "VideoPlayer keep playing in PiP",
    )
    replace_once(
        vp,
        '                IconButton(onClick = { if (exoPlayer.isPlaying) exoPlayer.pause() else exoPlayer.play() }, modifier = Modifier.size(36.dp)) {',
        '                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {\n                    IconButton(onClick = { MainActivity.enterVideoPiP(context as? Activity) }, modifier = Modifier.size(34.dp)) {\n                        Icon(Icons.Default.PictureInPictureAlt, contentDescription = "Picture in picture", tint = Color.White, modifier = Modifier.size(18.dp))\n                    }\n                }\n                IconButton(onClick = { if (exoPlayer.isPlaying) exoPlayer.pause() else exoPlayer.play() }, modifier = Modifier.size(36.dp)) {',
        "VideoPlayer PiP button",
    )

    # 8) NewsTallyApp.kt — Audio Mini Player, Onboarding, Two-Pane, Shortcut routing,
    #    Home floating updates pill + prefetch + Briefing, Article Focus/Quote/Streak!
    app_kt = java / "ui/NewsTallyApp.kt"
    replace_once(
        app_kt,
        "import `in`.newstally.app.data.NewsTallyRepository\n",
        "import `in`.newstally.app.audio.NativeMiniAudioPlayer\nimport `in`.newstally.app.audio.NativeNewsAudioManager\nimport `in`.newstally.app.data.NativeOfflineAndHistoryStore\nimport `in`.newstally.app.data.NewsTallyRepository\n",
        "NewsTallyApp v40 imports",
    )

    # 8a) Handle "library" shortcut destination
    replace_once(
        app_kt,
        '            destination == "notifications" -> tab = AppTab.NOTIFICATIONS\n',
        '            destination == "notifications" -> tab = AppTab.NOTIFICATIONS\n            destination == "library" -> tab = AppTab.LIBRARY\n',
        "Shortcut library destination",
    )

    # 8b) Render global Mini Audio Player + First-Launch Onboarding overlay + Two-Pane wide layout
    replace_once(
        app_kt,
        '    var homeScrollTick by remember { mutableStateOf(0) }\n',
        '    var homeScrollTick by remember { mutableStateOf(0) }\n    var showOnboarding by remember { mutableStateOf(!NativeOnboardingPrefs.isCompleted(activity.applicationContext)) }\n    val isExpandedScreen = androidx.compose.ui.platform.LocalConfiguration.current.screenWidthDp >= 840\n',
        "NewsTallyApp onboarding & expanded screen state",
    )

    replace_once(
        app_kt,
        '                    if (tab != AppTab.ARTICLE && tab != AppTab.AUTH) {\n                        CompactBottomNavigation(',
        '                    NativeMiniAudioPlayer(\n                        modifier = Modifier\n                            .align(Alignment.BottomCenter)\n                            .padding(bottom = if (tab != AppTab.ARTICLE && tab != AppTab.AUTH) 74.dp else 12.dp),\n                    )\n                    if (tab != AppTab.ARTICLE && tab != AppTab.AUTH) {\n                        CompactBottomNavigation(',
        "NewsTallyApp global mini audio player",
    )

    # 8c) Two-pane master-detail on tablets/foldables when viewing HOME + Article
    replace_once(
        app_kt,
        '                    if (tab in primaryTabs) {\n                        HorizontalPager(',
        '                    if (isExpandedScreen && tab == AppTab.ARTICLE && selectedArticle != null) {\n                        Row(Modifier.fillMaxSize()) {\n                            Box(Modifier.weight(0.44f).fillMaxHeight()) {\n                                HomeScreen(\n                                    repository = repository,\n                                    initialFeed = initialFeed,\n                                    scrollToTopTick = homeScrollTick,\n                                    onSearch = { switchPrimary(AppTab.SEARCH) {} },\n                                    onNotifications = { tab = AppTab.NOTIFICATIONS },\n                                    onTopics = { tab = AppTab.TOPICS },\n                                    onOpenCollection = { mode -> collectionMode = mode; tab = AppTab.COLLECTIONS },\n                                    onArticle = { item -> selectedArticle = item },\n                                )\n                            }\n                            Box(Modifier.weight(0.56f).fillMaxHeight()) {\n                                ArticleScreen(\n                                    context = activity.applicationContext,\n                                    repository = repository,\n                                    recommendationSurface = "FOR_YOU",\n                                    selected = selectedArticle,\n                                    onBack = { tab = articleOrigin; selectedArticle = null },\n                                    onRelatedArticle = { item -> selectedArticle = item },\n                                )\n                            }\n                        }\n                    } else if (tab in primaryTabs) {\n                        HorizontalPager(',
        "NewsTallyApp tablet two-pane master-detail",
    )

    # 8d) Onboarding overlay at very top of Box
    replace_once(
        app_kt,
        '                        CompactBottomNavigation(\n                            modifier = Modifier.align(Alignment.BottomCenter),\n                            tab = navHighlightTab,\n                            userPhotoUrl = userPhotoUrl,\n                            onHome = { switchPrimary(AppTab.HOME) { homeScrollTick++ } },\n                            onLive = { switchPrimary(AppTab.LIVE) { liveScrollTick++ } },\n                            onSearch = { switchPrimary(AppTab.SEARCH) { searchScrollTick++ } },\n                            onShorts = { switchPrimary(AppTab.SHORTS) { shortsScrollTick++ } },\n                            onProfile = { switchPrimary(AppTab.PROFILE) { profileScrollTick++ } },\n                        )\n                    }',
        '                        CompactBottomNavigation(\n                            modifier = Modifier.align(Alignment.BottomCenter),\n                            tab = navHighlightTab,\n                            userPhotoUrl = userPhotoUrl,\n                            onHome = { switchPrimary(AppTab.HOME) { homeScrollTick++ } },\n                            onLive = { switchPrimary(AppTab.LIVE) { liveScrollTick++ } },\n                            onSearch = { switchPrimary(AppTab.SEARCH) { searchScrollTick++ } },\n                            onShorts = { switchPrimary(AppTab.SHORTS) { shortsScrollTick++ } },\n                            onProfile = { switchPrimary(AppTab.PROFILE) { profileScrollTick++ } },\n                        )\n                    }\n                    if (showOnboarding) {\n                        NativeOnboardingOverlay(\n                            context = activity.applicationContext,\n                            onLanguagePick = { code -> onLanguageChange(code) },\n                            onDone = { showOnboarding = false },\n                        )\n                    }',
        "NewsTallyApp onboarding overlay",
    )

    # 8e) HomeScreen: prefetch upcoming hero images + auto Wi-Fi offline pack + "↑ N new updates" floating pill
    replace_once(
        app_kt,
        '    var initialPageConsumed by remember { mutableStateOf(false) }\n    var error by remember { mutableStateOf("") }\n',
        '    var initialPageConsumed by remember { mutableStateOf(false) }\n    var error by remember { mutableStateOf("") }\n    var pendingNewStories by remember { mutableStateOf(emptyList<NewsArticle>()) }\n',
        "HomeScreen pending updates state",
    )

    replace_once(
        app_kt,
        '                val page = repository.homeFeed(requestedCategory)\n                if (!feedRequestGate.isCurrent(requestToken)) return@launch\n                articles = page.articles',
        '                val page = repository.homeFeed(requestedCategory)\n                if (!feedRequestGate.isCurrent(requestToken)) return@launch\n                preloadHeroImages(appContext, page.articles.take(6).map { it.image })\n                if (requestedCategory.equals("All", true)) {\n                    NativeOfflineAndHistoryStore.saveOfflinePack(appContext, page.articles, force = false)\n                }\n                val oldFirstId = articles.firstOrNull()?.id\n                val newFirstId = page.articles.firstOrNull()?.id\n                val isScrolledDown = listState.firstVisibleItemIndex > 1\n                if (force && oldFirstId != null && newFirstId != null && oldFirstId != newFirstId && isScrolledDown) {\n                    pendingNewStories = page.articles\n                } else {\n                    pendingNewStories = emptyList()\n                    articles = page.articles\n                }',
        "HomeScreen prefetch, offline pack & new-updates pill",
    )

    replace_once(
        app_kt,
        '        if (showCustomizer) {',
        '        if (pendingNewStories.isNotEmpty()) {\n            Box(Modifier.fillMaxWidth().padding(vertical = 4.dp), contentAlignment = Alignment.Center) {\n                Surface(\n                    modifier = Modifier.clickable {\n                        articles = pendingNewStories\n                        pendingNewStories = emptyList()\n                        scope.launch { runCatching { listState.animateScrollToItem(0) } }\n                    },\n                    shape = CircleShape,\n                    color = MaterialTheme.colorScheme.primary,\n                    shadowElevation = 6.dp,\n                ) {\n                    NTText(\n                        "↑ ${pendingNewStories.count { it.id != articles.firstOrNull()?.id }.coerceAtMost(9)}+ new stories",\n                        color = Color.White,\n                        fontSize = 12.sp,\n                        fontWeight = FontWeight.Bold,\n                        modifier = Modifier.padding(horizontal = 14.dp, vertical = 8.dp),\n                    )\n                }\n            }\n        }\n        if (showCustomizer) {',
        "HomeScreen floating new-updates pill",
    )

    # 8f) ArticleScreen: record reading streak, upgrade Listen to global Audio Manager, Focus Mode & Quote Card
    replace_once(
        app_kt,
        '            NativeSettingsStore.markRead(context, details.article)\n',
        '            NativeSettingsStore.markRead(context, details.article)\n            NativeOfflineAndHistoryStore.recordRead(context)\n',
        "ArticleScreen record reading streak",
    )

    replace_once(
        app_kt,
        '    var shareSheetArticle by remember { mutableStateOf<NewsArticle?>(null) }\n',
        '    var shareSheetArticle by remember { mutableStateOf<NewsArticle?>(null) }\n    var showQuoteDialog by remember { mutableStateOf(false) }\n    var focusMode by remember(selected?.id) { mutableStateOf(false) }\n',
        "ArticleScreen quote & focus state",
    )

    replace_once(
        app_kt,
        '    shareSheetArticle?.let { targetArticle ->',
        '    if (showQuoteDialog) {\n        article?.let { current ->\n            NativeReaderQuoteDialog(\n                article = current,\n                onDismiss = { showQuoteDialog = false },\n                onShare = { quoteText -> runCatching { shareQuoteCard(context, current, quoteText) } },\n            )\n        }\n    }\n    shareSheetArticle?.let { targetArticle ->',
        "ArticleScreen quote card dialog",
    )

    replace_once(
        app_kt,
        '                                    modifier = Modifier.clickable {\n                                        if (isSpeaking) stopSpeaking() else speakStory(articleItem)\n                                    },',
        '                                    modifier = Modifier.clickable {\n                                        NativeNewsAudioManager.playArticle(context, articleItem)\n                                    },',
        "ArticleScreen global audio TTS pill",
    )

    replace_once(
        app_kt,
        '                                FilterChip(\n                                    selected = comfortableReading,\n                                    onClick = {\n                                        val next = !comfortableReading\n                                        comfortableReading = next\n                                        scope.launch { NativeSettingsStore.setReaderComfortMode(context, next) }\n                                    },\n                                    label = { NTText("Comfort", fontSize = 11.sp, fontWeight = FontWeight.SemiBold) },\n                                    modifier = Modifier.heightIn(min = 48.dp),\n                                )',
        '                                FilterChip(\n                                    selected = focusMode,\n                                    onClick = { focusMode = !focusMode },\n                                    label = { NTText(if (focusMode) "Exit" else "Focus", fontSize = 11.sp, fontWeight = FontWeight.SemiBold) },\n                                    modifier = Modifier.heightIn(min = 48.dp),\n                                )\n                                FilterChip(\n                                    selected = false,\n                                    onClick = { showQuoteDialog = true },\n                                    label = { NTText("Quote", fontSize = 11.sp, fontWeight = FontWeight.SemiBold) },\n                                    modifier = Modifier.heightIn(min = 48.dp),\n                                )',
        "ArticleScreen Focus & Quote Card chips",
    )

    replace_once(
        app_kt,
        '                        item { Box(Modifier.fillMaxWidth().height(340.dp)) {',
        '                        if (!focusMode) item { Box(Modifier.fillMaxWidth().height(340.dp)) {',
        "ArticleScreen hide hero in focus mode",
    ) if "item { Box(Modifier.fillMaxWidth().height(340.dp)) {" in app_kt.read_text(encoding="utf-8") else None

    print("[v40] ALL patches applied cleanly!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
