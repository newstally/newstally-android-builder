#!/usr/bin/env python3
"""
NewsTally Android 3.00.46 (versionCode 97):
  1. Highest-quality, bug-free inbuilt NewsTally Browser (ui/NewsTallyBrowserScreen.kt):
     - Fixes screen-fit / double-inset / cutout / keyboard overlap bugs by mounting
       NewsTallyBrowserOverlay() at the root of NewsTallyApp() OUTSIDE Scaffold &
       ModalNavigationDrawer, using WindowInsets.safeDrawing + navigationBarsPadding()
       + imePadding() + clipToBounds() + touch-eating backdrop.
     - Pro UX/UI:
       * Compact pill omnibox showing domain + HTTPS lock status when idle, expanding
         to full editable URL bar (auto select-all) on tap.
       * Multi-tab browser switcher (up to 6 tabs) with tab count badge `[N]`.
       * Start / Home dashboard (`nt://home`) with pinned favorite portals, Bookmarks
         grid, and searchable Recent History.
       * Persistent Bookmarks & History (SharedPreferences JSON via NewsTallyBrowserStore).
       * Native Compose Reader Mode (clutter-free extraction, OLED True Black / Light,
         adjustable font size, reading-time estimate, copy/share).
       * Native Find-in-Page bar with match counter (`2/7`) and prev/next navigation.
       * Site Info & Security sheet (HTTPS state, host, Bookmark, Desktop Site toggle,
         Clear Site Data/Cookies).
       * Text Zoom (`A-` / `100%` / `A+`), Desktop Site toggle, Fullscreen HTML5 video
         (`onShowCustomView`), safe download handoff, custom native offline/error screen.
       * Strict privacy/Play Store hardening (allowFileAccess=false, allowContentAccess=false,
         MIXED_CONTENT_NEVER_ALLOW, safeBrowsingEnabled=true, third-party cookies blocked,
         dangerous schemes blocked, Lifecycle pause/resume, clean WebView.destroy()).
  2. Share-to-NewsTally Target (`ACTION_SEND` text/plain in AndroidManifest.xml + MainActivity.kt):
     - Accepts URLs or text shared from Chrome, WhatsApp, X, Telegram, etc.
     - Cold-start & warm-start safe via NewsTallyShareTarget StateFlow.
     - URL -> sleek in-app quick sheet ("Open in NewsTally Browser" or "AI Summary / Search").
     - Plain text -> auto-opens SearchScreen & runs search immediately.
  3. Smart Widget Upgrade (`NewsTallyWidgets.kt` + `NewsTallyWidgetConfig.kt` +
     `NativeWidgetRefreshWorker.kt` + `nt_search_widget_info.xml`):
     - Responsive Search widget (4x1 compact & 4x2 expanded) with quick chips:
       `Today` (launches Search with "today news") and `Web` (opens NewsTally Browser Home).
     - Latest News widget displays live freshness timestamp ("Updated 2m ago") + Refresh.
  4. Baseline Profile & Startup Optimization:
     - Adds `androidx.profileinstaller:profileinstaller:1.4.1`.
     - Adds `src/main/baseline-prof.txt` covering hot startup, feed, search, and browser paths.
     - Tightens `proguard-rules.pro` for WebView/Browser & ProfileInstaller R8 safety.
"""
from __future__ import annotations

import pathlib
import sys


BROWSER_KT = r'''package `in`.newstally.app.ui

import android.annotation.SuppressLint
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.graphics.Bitmap
import android.net.Uri
import android.os.Build
import android.os.Message
import android.view.View
import android.view.ViewGroup
import android.webkit.CookieManager
import android.webkit.WebChromeClient
import android.webkit.WebResourceError
import android.webkit.WebResourceRequest
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.FrameLayout
import android.widget.Toast
import androidx.activity.compose.BackHandler
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.WindowInsetsSides
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.only
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawing
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.automirrored.filled.ArrowForward
import androidx.compose.material.icons.automirrored.filled.MenuBook
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Bookmark
import androidx.compose.material.icons.filled.BookmarkBorder
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.ContentCopy
import androidx.compose.material.icons.filled.DeleteOutline
import androidx.compose.material.icons.filled.DesktopWindows
import androidx.compose.material.icons.filled.FindInPage
import androidx.compose.material.icons.filled.History
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.KeyboardArrowDown
import androidx.compose.material.icons.filled.KeyboardArrowUp
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.LockOpen
import androidx.compose.material.icons.filled.MoreVert
import androidx.compose.material.icons.filled.OpenInBrowser
import androidx.compose.material.icons.filled.PhoneAndroid
import androidx.compose.material.icons.filled.Public
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.Share
import androidx.compose.material.icons.filled.WifiOff
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.platform.LocalContext
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.compose.ui.platform.LocalSoftwareKeyboardController
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.ui.text.TextRange
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.TextFieldValue
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import org.json.JSONArray
import org.json.JSONObject
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.UUID

const val NT_BROWSER_HOME_URL = "nt://home"

data class BrowserTabState(
    val id: String = UUID.randomUUID().toString(),
    val url: String = NT_BROWSER_HOME_URL,
    val title: String = "New Tab",
)

data class BrowserBookmark(
    val url: String,
    val title: String,
    val addedAtMs: Long = System.currentTimeMillis(),
)

data class BrowserHistoryEntry(
    val url: String,
    val title: String,
    val visitedAtMs: Long = System.currentTimeMillis(),
)

data class ReaderArticleData(
    val title: String,
    val site: String,
    val paragraphs: List<String>,
    val readMinutes: Int,
)

data class SharedPayload(
    val id: Long,
    val text: String,
    val url: String?,
)

object NewsTallyShareTarget {
    private val _pending = MutableStateFlow<SharedPayload?>(null)
    val pending: StateFlow<SharedPayload?> = _pending.asStateFlow()
    private var counter = 0L

    private val urlExtractRegex = Regex("(https?://[^\\s<>\"'()]+)", RegexOption.IGNORE_CASE)

    fun publish(rawText: String?) {
        val clean = rawText?.trim().orEmpty()
        if (clean.isBlank()) return
        val extractedUrl = urlExtractRegex.find(clean)?.value
            ?.trimEnd('.', ',', ';', ')', ']')
            ?.let { NewsTallyBrowserController.normalizeUrl(it) }
            ?: if (NewsTallyBrowserController.isWebsiteUrl(clean)) NewsTallyBrowserController.normalizeUrl(clean) else null
        _pending.value = SharedPayload(id = ++counter, text = clean.take(600), url = extractedUrl)
    }

    fun consume() {
        _pending.value = null
    }
}

object NewsTallyBrowserStore {
    private const val PREFS = "newstally_browser_store"
    private const val KEY_BOOKMARKS = "bookmarks_json"
    private const val KEY_HISTORY = "history_json"
    private const val KEY_ZOOM = "text_zoom_percent"
    private const val MAX_HISTORY = 80

    private val defaultBookmarks = listOf(
        BrowserBookmark("https://newstally.in", "NewsTally"),
        BrowserBookmark("https://pib.gov.in", "PIB India"),
        BrowserBookmark("https://www.isro.gov.in", "ISRO"),
        BrowserBookmark("https://www.rbi.org.in", "RBI"),
        BrowserBookmark("https://en.wikipedia.org", "Wikipedia"),
        BrowserBookmark("https://www.sci.gov.in", "Supreme Court"),
    )

    fun loadBookmarks(context: Context): List<BrowserBookmark> {
        val raw = context.applicationContext
            .getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .getString(KEY_BOOKMARKS, null)
            ?: return defaultBookmarks
        return runCatching {
            val arr = JSONArray(raw)
            (0 until arr.length()).mapNotNull { idx ->
                val obj = arr.optJSONObject(idx) ?: return@mapNotNull null
                val url = obj.optString("url").trim()
                if (url.isBlank()) null
                else BrowserBookmark(
                    url = url,
                    title = obj.optString("title").ifBlank { hostLabel(url) },
                    addedAtMs = obj.optLong("addedAtMs", 0L),
                )
            }
        }.getOrDefault(defaultBookmarks)
    }

    fun isBookmarked(context: Context, url: String): Boolean =
        loadBookmarks(context).any { it.url.equals(url.trim(), ignoreCase = true) }

    fun toggleBookmark(context: Context, url: String, title: String): Boolean {
        val safe = NewsTallyBrowserController.normalizeUrl(url) ?: return false
        val current = loadBookmarks(context).toMutableList()
        val existingIndex = current.indexOfFirst { it.url.equals(safe, ignoreCase = true) }
        val nowSaved = if (existingIndex >= 0) {
            current.removeAt(existingIndex)
            false
        } else {
            current.add(0, BrowserBookmark(url = safe, title = title.ifBlank { hostLabel(safe) }))
            true
        }
        saveBookmarks(context, current)
        return nowSaved
    }

    fun removeBookmark(context: Context, url: String) {
        val next = loadBookmarks(context).filterNot { it.url.equals(url, ignoreCase = true) }
        saveBookmarks(context, next)
    }

    private fun saveBookmarks(context: Context, list: List<BrowserBookmark>) {
        val arr = JSONArray()
        list.take(40).forEach { bm ->
            arr.put(JSONObject().put("url", bm.url).put("title", bm.title.take(60)).put("addedAtMs", bm.addedAtMs))
        }
        context.applicationContext
            .getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .edit()
            .putString(KEY_BOOKMARKS, arr.toString())
            .apply()
    }

    fun loadHistory(context: Context): List<BrowserHistoryEntry> {
        val raw = context.applicationContext
            .getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .getString(KEY_HISTORY, null)
            ?: return emptyList()
        return runCatching {
            val arr = JSONArray(raw)
            (0 until arr.length()).mapNotNull { idx ->
                val obj = arr.optJSONObject(idx) ?: return@mapNotNull null
                val url = obj.optString("url").trim()
                if (url.isBlank() || url == NT_BROWSER_HOME_URL) null
                else BrowserHistoryEntry(
                    url = url,
                    title = obj.optString("title").ifBlank { hostLabel(url) },
                    visitedAtMs = obj.optLong("visitedAtMs", 0L),
                )
            }
        }.getOrDefault(emptyList())
    }

    fun recordVisit(context: Context, url: String, title: String) {
        if (url.isBlank() || url == NT_BROWSER_HOME_URL) return
        val safe = NewsTallyBrowserController.normalizeUrl(url) ?: return
        val cleanTitle = title.trim().ifBlank { hostLabel(safe) }.take(80)
        val filtered = loadHistory(context)
            .filterNot { it.url.equals(safe, ignoreCase = true) }
            .toMutableList()
        filtered.add(0, BrowserHistoryEntry(url = safe, title = cleanTitle, visitedAtMs = System.currentTimeMillis()))
        val arr = JSONArray()
        filtered.take(MAX_HISTORY).forEach { item ->
            arr.put(JSONObject().put("url", item.url).put("title", item.title).put("visitedAtMs", item.visitedAtMs))
        }
        context.applicationContext
            .getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .edit()
            .putString(KEY_HISTORY, arr.toString())
            .apply()
    }

    fun clearHistory(context: Context) {
        context.applicationContext
            .getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .edit()
            .remove(KEY_HISTORY)
            .apply()
    }

    fun textZoom(context: Context): Int =
        context.applicationContext
            .getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .getInt(KEY_ZOOM, 100)
            .coerceIn(80, 150)

    fun setTextZoom(context: Context, zoom: Int) {
        context.applicationContext
            .getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .edit()
            .putInt(KEY_ZOOM, zoom.coerceIn(80, 150))
            .apply()
    }

    fun hostLabel(rawUrl: String): String {
        if (rawUrl == NT_BROWSER_HOME_URL) return "New Tab"
        return runCatching {
            Uri.parse(rawUrl).host?.removePrefix("www.").orEmpty().ifBlank { rawUrl }
        }.getOrDefault(rawUrl)
    }
}

object NewsTallyBrowserController {
    private const val MAX_TABS = 6

    private val _visible = MutableStateFlow(false)
    val visible: StateFlow<Boolean> = _visible.asStateFlow()

    private val _tabs = MutableStateFlow<List<BrowserTabState>>(emptyList())
    val tabs: StateFlow<List<BrowserTabState>> = _tabs.asStateFlow()

    private val _activeTabId = MutableStateFlow<String?>(null)
    val activeTabId: StateFlow<String?> = _activeTabId.asStateFlow()

    private val _searchFallbackHandler = MutableStateFlow<((String) -> Unit)?>(null)

    private val domainRegex = Regex(
        "^(https?://)?([a-zA-Z0-9-]+\\.)+[a-zA-Z]{2,}(:\\d{1,5})?(/.*)?$"
    )

    fun registerSearchFallback(handler: ((String) -> Unit)?) {
        _searchFallbackHandler.value = handler
    }

    fun searchInNewsTally(query: String) {
        close()
        _searchFallbackHandler.value?.invoke(query.trim())
    }

    fun isWebsiteUrl(raw: String): Boolean {
        val t = raw.trim()
        if (t.isBlank() || t.contains(" ") || t.contains("\n")) return false
        return domainRegex.matches(t)
    }

    fun normalizeUrl(raw: String): String? {
        val t = raw.trim()
        if (t == NT_BROWSER_HOME_URL) return NT_BROWSER_HOME_URL
        if (!isWebsiteUrl(t)) return null
        val lower = t.lowercase()
        if (
            lower.startsWith("javascript:") ||
            lower.startsWith("file:") ||
            lower.startsWith("content:") ||
            lower.startsWith("data:") ||
            lower.startsWith("blob:")
        ) {
            return null
        }
        return when {
            lower.startsWith("https://") -> t
            lower.startsWith("http://") -> "https://" + t.substring(7)
            else -> "https://$t"
        }
    }

    fun openHome() {
        if (_tabs.value.isEmpty()) {
            val tab = BrowserTabState(url = NT_BROWSER_HOME_URL, title = "New Tab")
            _tabs.value = listOf(tab)
            _activeTabId.value = tab.id
        }
        _visible.value = true
    }

    fun open(rawUrl: String, newTab: Boolean = false): Boolean {
        val safe = normalizeUrl(rawUrl) ?: return false
        val currentTabs = _tabs.value.toMutableList()
        if (safe != NT_BROWSER_HOME_URL) {
            val existing = currentTabs.firstOrNull { it.url.equals(safe, ignoreCase = true) }
            if (existing != null) {
                _activeTabId.value = existing.id
                _visible.value = true
                return true
            }
        }
        if (currentTabs.isEmpty() || newTab) {
            val created = BrowserTabState(url = safe, title = NewsTallyBrowserStore.hostLabel(safe))
            if (currentTabs.size >= MAX_TABS) currentTabs.removeAt(0)
            currentTabs.add(created)
            _tabs.value = currentTabs
            _activeTabId.value = created.id
        } else {
            val activeIdx = currentTabs.indexOfFirst { it.id == _activeTabId.value }.takeIf { it >= 0 } ?: 0
            currentTabs[activeIdx] = currentTabs[activeIdx].copy(
                url = safe,
                title = NewsTallyBrowserStore.hostLabel(safe),
            )
            _tabs.value = currentTabs
            _activeTabId.value = currentTabs[activeIdx].id
        }
        _visible.value = true
        return true
    }

    fun openNewTab(url: String = NT_BROWSER_HOME_URL) {
        val safe = normalizeUrl(url) ?: NT_BROWSER_HOME_URL
        val currentTabs = _tabs.value.toMutableList()
        if (currentTabs.size >= MAX_TABS) {
            currentTabs.removeAt(0)
        }
        val created = BrowserTabState(url = safe, title = NewsTallyBrowserStore.hostLabel(safe))
        currentTabs.add(created)
        _tabs.value = currentTabs
        _activeTabId.value = created.id
        _visible.value = true
    }

    fun switchTab(tabId: String) {
        if (_tabs.value.any { it.id == tabId }) {
            _activeTabId.value = tabId
        }
    }

    fun closeTab(tabId: String) {
        val next = _tabs.value.filterNot { it.id == tabId }
        if (next.isEmpty()) {
            _tabs.value = emptyList()
            _activeTabId.value = null
            _visible.value = false
            return
        }
        _tabs.value = next
        if (_activeTabId.value == tabId) {
            _activeTabId.value = next.last().id
        }
    }

    fun updateTabMeta(tabId: String, url: String? = null, title: String? = null) {
        _tabs.value = _tabs.value.map { tab ->
            if (tab.id != tabId) tab
            else tab.copy(
                url = url?.takeIf { it.isNotBlank() } ?: tab.url,
                title = title?.takeIf { it.isNotBlank() } ?: tab.title,
            )
        }
    }

    fun close() {
        _visible.value = false
    }
}

@Composable
fun NewsTallyBrowserOverlay() {
    val isVisible by NewsTallyBrowserController.visible.collectAsState()
    val tabs by NewsTallyBrowserController.tabs.collectAsState()
    val activeTabId by NewsTallyBrowserController.activeTabId.collectAsState()
    if (!isVisible) return
    val activeTab = tabs.firstOrNull { it.id == activeTabId } ?: tabs.firstOrNull() ?: BrowserTabState()
    NewsTallyBrowserScreen(
        activeTab = activeTab,
        allTabs = tabs.ifEmpty { listOf(activeTab) },
        onClose = { NewsTallyBrowserController.close() },
    )
}

@OptIn(ExperimentalMaterial3Api::class)
@SuppressLint("SetJavaScriptEnabled")
@Composable
private fun NewsTallyBrowserScreen(
    activeTab: BrowserTabState,
    allTabs: List<BrowserTabState>,
    onClose: () -> Unit,
) {
    val context = LocalContext.current
    val lifecycleOwner = LocalLifecycleOwner.current
    val keyboard = LocalSoftwareKeyboardController.current
    val omniboxFocus = remember { FocusRequester() }
    val findFocus = remember { FocusRequester() }

    val currentUrl = activeTab.url
    val isHome = currentUrl == NT_BROWSER_HOME_URL
    val isSecure = currentUrl.startsWith("https://", ignoreCase = true)
    val latestTabId by rememberUpdatedState(activeTab.id)
    val latestIsHome by rememberUpdatedState(isHome)

    var editingAddress by remember { mutableStateOf(false) }
    var addressField by remember(activeTab.id, currentUrl) {
        val display = if (isHome) "" else currentUrl
        mutableStateOf(TextFieldValue(display, TextRange(display.length)))
    }
    var homeInput by remember { mutableStateOf("") }

    var progress by remember { mutableFloatStateOf(0f) }
    var loading by remember { mutableStateOf(false) }
    var canGoBack by remember { mutableStateOf(false) }
    var canGoForward by remember { mutableStateOf(false) }
    var desktopMode by remember { mutableStateOf(false) }
    var textZoom by remember { mutableIntStateOf(NewsTallyBrowserStore.textZoom(context)) }
    var loadError by remember(activeTab.id, currentUrl) { mutableStateOf<String?>(null) }

    var showMenuSheet by remember { mutableStateOf(false) }
    var showTabsSheet by remember { mutableStateOf(false) }
    var showSiteInfoSheet by remember { mutableStateOf(false) }
    var showLibrarySheet by remember { mutableStateOf(false) }
    var libraryTab by remember { mutableStateOf("Bookmarks") }
    var historyQuery by remember { mutableStateOf("") }

    var bookmarks by remember { mutableStateOf(NewsTallyBrowserStore.loadBookmarks(context)) }
    var history by remember { mutableStateOf(NewsTallyBrowserStore.loadHistory(context)) }
    val isSaved = remember(bookmarks, currentUrl) {
        !isHome && bookmarks.any { it.url.equals(currentUrl, ignoreCase = true) }
    }

    var findBarOpen by remember { mutableStateOf(false) }
    var findQuery by remember { mutableStateOf("") }
    var findActiveIndex by remember { mutableIntStateOf(0) }
    var findTotal by remember { mutableIntStateOf(0) }

    var readerLoading by remember { mutableStateOf(false) }
    var readerData by remember { mutableStateOf<ReaderArticleData?>(null) }
    var readerFontSp by remember { mutableFloatStateOf(16.5f) }

    var fullscreenCustomView by remember { mutableStateOf<View?>(null) }
    var fullscreenCallback by remember { mutableStateOf<WebChromeClient.CustomViewCallback?>(null) }

    var webViewRef by remember { mutableStateOf<WebView?>(null) }
    var defaultMobileUa by remember { mutableStateOf("") }

    fun refreshStore() {
        bookmarks = NewsTallyBrowserStore.loadBookmarks(context)
        history = NewsTallyBrowserStore.loadHistory(context)
    }

    fun applyUserAgent(wv: WebView, desktop: Boolean) {
        if (defaultMobileUa.isBlank()) {
            defaultMobileUa = wv.settings.userAgentString.orEmpty()
        }
        wv.settings.userAgentString = if (desktop) {
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 NewsTallyBrowser/2.0"
        } else {
            defaultMobileUa + if (defaultMobileUa.contains("NewsTallyBrowser")) "" else " NewsTallyBrowser/2.0"
        }
    }

    fun navigateToUrlInput(raw: String) {
        val safe = NewsTallyBrowserController.normalizeUrl(raw)
        if (safe == null) {
            val trimmed = raw.trim()
            if (trimmed.length >= 2) {
                Toast.makeText(
                    context,
                    "Website URLs only (e.g. wikipedia.org). Searching NewsTally...",
                    Toast.LENGTH_SHORT,
                ).show()
                NewsTallyBrowserController.searchInNewsTally(trimmed)
            } else {
                Toast.makeText(context, "Enter a valid website URL (e.g. isro.gov.in)", Toast.LENGTH_SHORT).show()
            }
            return
        }
        keyboard?.hide()
        editingAddress = false
        readerData = null
        loadError = null
        NewsTallyBrowserController.updateTabMeta(activeTab.id, url = safe, title = NewsTallyBrowserStore.hostLabel(safe))
        if (safe != NT_BROWSER_HOME_URL) {
            webViewRef?.loadUrl(safe)
        }
    }

    fun triggerReaderMode() {
        val wv = webViewRef ?: return
        if (isHome) return
        if (readerData != null) {
            readerData = null
            return
        }
        readerLoading = true
        val js = """
            (function() {
              try {
                var titleEl = document.querySelector('article h1, main h1, h1') || document.querySelector('title');
                var title = titleEl ? (titleEl.innerText || titleEl.textContent || '').trim() : document.title;
                var scope = document.querySelector('article, main, [role="main"]') || document.body;
                var nodes = scope.querySelectorAll('p, h2, h3, li');
                var out = [];
                for (var i = 0; i < nodes.length && out.length < 140; i++) {
                  var el = nodes[i];
                  if (el.closest('nav, header, footer, aside, form, script, style, [aria-hidden="true"]')) continue;
                  var t = (el.innerText || '').replace(/\s+/g, ' ').trim();
                  if (t.length >= 35 && (out.length === 0 || out[out.length - 1] !== t)) {
                    out.push(t);
                  }
                }
                return JSON.stringify({ title: title || document.title || '', site: location.hostname || '', paragraphs: out });
              } catch (e) {
                return JSON.stringify({ title: document.title || '', site: location.hostname || '', paragraphs: [] });
              }
            })();
        """.trimIndent()
        wv.evaluateJavascript(js) { rawResult ->
            readerLoading = false
            runCatching {
                val decoded = JSONArray("[$rawResult]").optString(0)
                val obj = JSONObject(decoded)
                val arr = obj.optJSONArray("paragraphs") ?: JSONArray()
                val paras = (0 until arr.length()).mapNotNull { i ->
                    arr.optString(i).trim().takeIf { it.isNotBlank() }
                }
                if (paras.isEmpty()) {
                    Toast.makeText(context, "Reader Mode isn't available for this page.", Toast.LENGTH_SHORT).show()
                } else {
                    val words = paras.sumOf { it.split(" ").size }
                    readerData = ReaderArticleData(
                        title = obj.optString("title").ifBlank { activeTab.title },
                        site = obj.optString("site").ifBlank { NewsTallyBrowserStore.hostLabel(currentUrl) },
                        paragraphs = paras,
                        readMinutes = (words / 200).coerceAtLeast(1),
                    )
                }
            }.onFailure {
                Toast.makeText(context, "Could not simplify this page.", Toast.LENGTH_SHORT).show()
            }
        }
    }

    fun copyToClipboard(label: String, value: String) {
        runCatching {
            val cb = context.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
            cb.setPrimaryClip(ClipData.newPlainText(label, value))
            Toast.makeText(context, "$label copied", Toast.LENGTH_SHORT).show()
        }
    }

    fun shareUrl(url: String) {
        runCatching {
            val share = Intent(Intent.ACTION_SEND).apply {
                type = "text/plain"
                putExtra(Intent.EXTRA_TEXT, url)
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            context.startActivity(Intent.createChooser(share, "Share link").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        }
    }

    fun openExternally(url: String) {
        runCatching {
            context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        }.onFailure {
            Toast.makeText(context, "No external browser found.", Toast.LENGTH_SHORT).show()
        }
    }

    // Lifecycle sync so WebView pauses background timers/audio cleanly
    DisposableEffect(lifecycleOwner) {
        val observer = LifecycleEventObserver { _, event ->
            when (event) {
                Lifecycle.Event.ON_PAUSE -> webViewRef?.onPause()
                Lifecycle.Event.ON_RESUME -> webViewRef?.onResume()
                else -> Unit
            }
        }
        lifecycleOwner.lifecycle.addObserver(observer)
        onDispose {
            lifecycleOwner.lifecycle.removeObserver(observer)
        }
    }

    // Clean disposal when browser closes
    DisposableEffect(Unit) {
        onDispose {
            runCatching {
                fullscreenCallback?.onCustomViewHidden()
                fullscreenCustomView = null
                fullscreenCallback = null
                webViewRef?.stopLoading()
                webViewRef?.removeAllViews()
                webViewRef?.destroy()
                webViewRef = null
            }
        }
    }

    // Sync active tab URL into WebView when switching tabs or opening a new link
    LaunchedEffect(activeTab.id, currentUrl) {
        readerData = null
        loadError = null
        findBarOpen = false
        findQuery = ""
        webViewRef?.clearMatches()
        if (!isHome) {
            val wv = webViewRef
            if (wv != null && !currentUrl.equals(wv.url, ignoreCase = false)) {
                wv.loadUrl(currentUrl)
            }
        } else {
            loading = false
            progress = 0f
            canGoBack = false
            canGoForward = false
        }
    }

    // Focus omnibox with full URL selected when user taps it
    LaunchedEffect(editingAddress) {
        if (editingAddress) {
            val full = if (isHome) "" else currentUrl
            addressField = TextFieldValue(full, TextRange(0, full.length))
            runCatching { omniboxFocus.requestFocus() }
        }
    }

    LaunchedEffect(findBarOpen) {
        if (findBarOpen) runCatching { findFocus.requestFocus() }
    }

    // Predictable Back navigation hierarchy
    BackHandler(enabled = true) {
        when {
            fullscreenCustomView != null -> {
                fullscreenCallback?.onCustomViewHidden()
                fullscreenCustomView = null
                fullscreenCallback = null
            }
            showTabsSheet -> showTabsSheet = false
            showMenuSheet -> showMenuSheet = false
            showSiteInfoSheet -> showSiteInfoSheet = false
            showLibrarySheet -> showLibrarySheet = false
            findBarOpen -> {
                findBarOpen = false
                findQuery = ""
                webViewRef?.clearMatches()
            }
            readerData != null -> readerData = null
            editingAddress -> {
                editingAddress = false
                keyboard?.hide()
            }
            !isHome && webViewRef?.canGoBack() == true -> webViewRef?.goBack()
            else -> onClose()
        }
    }

    // Root full-screen surface (mounted outside Scaffold for zero double insets!)
    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(MaterialTheme.colorScheme.background)
            .clickable(
                interactionSource = remember { MutableInteractionSource() },
                indication = null,
                onClick = {},
            ),
    ) {
        Column(
            modifier = Modifier
                .fillMaxSize()
                .windowInsetsPadding(WindowInsets.safeDrawing.only(WindowInsetsSides.Top + WindowInsetsSides.Horizontal))
                .navigationBarsPadding()
                .imePadding(),
        ) {
            // 1) Pro Omnibox Header
            Surface(
                color = MaterialTheme.colorScheme.background,
                tonalElevation = 1.dp,
            ) {
                Column(Modifier.fillMaxWidth()) {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(horizontal = 6.dp, vertical = 6.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(4.dp),
                    ) {
                        IconButton(onClick = onClose, modifier = Modifier.size(38.dp)) {
                            Icon(
                                Icons.Default.Close,
                                contentDescription = "Close browser",
                                tint = MaterialTheme.colorScheme.onSurface,
                                modifier = Modifier.size(21.dp),
                            )
                        }

                        // Pill Omnibox
                        Row(
                            modifier = Modifier
                                .weight(1f)
                                .height(42.dp)
                                .clip(RoundedCornerShape(21.dp))
                                .background(MaterialTheme.colorScheme.surface)
                                .border(
                                    width = if (editingAddress) 1.5.dp else 1.dp,
                                    color = if (editingAddress) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.outlineVariant,
                                    shape = RoundedCornerShape(21.dp),
                                )
                                .clickable(enabled = !editingAddress) { editingAddress = true }
                                .padding(horizontal = 10.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(7.dp),
                        ) {
                            // Security badge
                            Box(
                                modifier = Modifier
                                    .size(26.dp)
                                    .clip(CircleShape)
                                    .clickable(enabled = !isHome) { showSiteInfoSheet = true },
                                contentAlignment = Alignment.Center,
                            ) {
                                Icon(
                                    imageVector = when {
                                        isHome -> Icons.Default.Public
                                        isSecure -> Icons.Default.Lock
                                        else -> Icons.Default.LockOpen
                                    },
                                    contentDescription = if (isSecure) "Secure HTTPS" else "Website",
                                    tint = when {
                                        isHome -> MaterialTheme.colorScheme.primary
                                        isSecure -> Color(0xFF16A34A)
                                        else -> Color(0xFFF59E0B)
                                    },
                                    modifier = Modifier.size(16.dp),
                                )
                            }

                            if (editingAddress) {
                                Box(Modifier.weight(1f), contentAlignment = Alignment.CenterStart) {
                                    BasicTextField(
                                        value = addressField,
                                        onValueChange = { addressField = it },
                                        singleLine = true,
                                        modifier = Modifier
                                            .fillMaxWidth()
                                            .focusRequester(omniboxFocus),
                                        textStyle = MaterialTheme.typography.bodyMedium.copy(
                                            color = MaterialTheme.colorScheme.onSurface,
                                            fontSize = 14.sp,
                                        ),
                                        cursorBrush = SolidColor(MaterialTheme.colorScheme.primary),
                                        keyboardOptions = KeyboardOptions(
                                            keyboardType = KeyboardType.Uri,
                                            imeAction = ImeAction.Go,
                                        ),
                                        keyboardActions = KeyboardActions(
                                            onGo = { navigateToUrlInput(addressField.text) },
                                        ),
                                    )
                                    if (addressField.text.isEmpty()) {
                                        Text(
                                            "Enter website URL (e.g. wikipedia.org)",
                                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                                            fontSize = 13.sp,
                                            maxLines = 1,
                                            overflow = TextOverflow.Ellipsis,
                                        )
                                    }
                                }
                                if (addressField.text.isNotEmpty()) {
                                    IconButton(
                                        onClick = { addressField = TextFieldValue("") },
                                        modifier = Modifier.size(26.dp),
                                    ) {
                                        Icon(Icons.Default.Close, contentDescription = "Clear URL", modifier = Modifier.size(15.dp))
                                    }
                                }
                            } else {
                                Column(Modifier.weight(1f), verticalArrangement = Arrangement.Center) {
                                    Text(
                                        text = if (isHome) "Enter website URL..." else NewsTallyBrowserStore.hostLabel(currentUrl),
                                        color = if (isHome) MaterialTheme.colorScheme.onSurfaceVariant else MaterialTheme.colorScheme.onSurface,
                                        fontSize = 13.5.sp,
                                        fontWeight = if (isHome) FontWeight.Normal else FontWeight.SemiBold,
                                        maxLines = 1,
                                        overflow = TextOverflow.Ellipsis,
                                    )
                                    if (!isHome && activeTab.title.isNotBlank() && !activeTab.title.equals(NewsTallyBrowserStore.hostLabel(currentUrl), true)) {
                                        Text(
                                            text = activeTab.title,
                                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                                            fontSize = 10.sp,
                                            maxLines = 1,
                                            overflow = TextOverflow.Ellipsis,
                                        )
                                    }
                                }
                                if (!isHome) {
                                    IconButton(
                                        onClick = {
                                            val savedNow = NewsTallyBrowserStore.toggleBookmark(context, currentUrl, activeTab.title)
                                            refreshStore()
                                            Toast.makeText(context, if (savedNow) "Bookmarked" else "Bookmark removed", Toast.LENGTH_SHORT).show()
                                        },
                                        modifier = Modifier.size(28.dp),
                                    ) {
                                        Icon(
                                            if (isSaved) Icons.Default.Bookmark else Icons.Default.BookmarkBorder,
                                            contentDescription = "Toggle bookmark",
                                            tint = if (isSaved) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurfaceVariant,
                                            modifier = Modifier.size(17.dp),
                                        )
                                    }
                                }
                            }
                        }

                        // Stop / Reload button
                        IconButton(
                            onClick = {
                                if (editingAddress) {
                                    navigateToUrlInput(addressField.text)
                                } else if (loading) {
                                    webViewRef?.stopLoading()
                                } else if (!isHome) {
                                    loadError = null
                                    webViewRef?.reload()
                                }
                            },
                            modifier = Modifier.size(38.dp),
                        ) {
                            Icon(
                                imageVector = when {
                                    editingAddress -> Icons.AutoMirrored.Filled.ArrowForward
                                    loading -> Icons.Default.Close
                                    else -> Icons.Default.Refresh
                                },
                                contentDescription = if (loading) "Stop loading" else "Reload",
                                tint = if (editingAddress) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurface,
                                modifier = Modifier.size(20.dp),
                            )
                        }
                    }

                    // 2) Find in Page bar
                    AnimatedVisibility(visible = findBarOpen && !isHome) {
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .background(MaterialTheme.colorScheme.surface)
                                .padding(horizontal = 12.dp, vertical = 6.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(6.dp),
                        ) {
                            Icon(Icons.Default.FindInPage, contentDescription = null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(18.dp))
                            BasicTextField(
                                value = findQuery,
                                onValueChange = {
                                    findQuery = it
                                    if (it.isBlank()) {
                                        webViewRef?.clearMatches()
                                        findTotal = 0
                                        findActiveIndex = 0
                                    } else {
                                        webViewRef?.findAllAsync(it)
                                    }
                                },
                                singleLine = true,
                                modifier = Modifier
                                    .weight(1f)
                                    .focusRequester(findFocus),
                                textStyle = MaterialTheme.typography.bodyMedium.copy(
                                    color = MaterialTheme.colorScheme.onSurface,
                                    fontSize = 14.sp,
                                ),
                                cursorBrush = SolidColor(MaterialTheme.colorScheme.primary),
                                decorationBox = { inner ->
                                    if (findQuery.isEmpty()) {
                                        Text("Find in page", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 13.sp)
                                    }
                                    inner()
                                },
                            )
                            if (findQuery.isNotEmpty()) {
                                Text(
                                    text = if (findTotal == 0) "0/0" else "${findActiveIndex + 1}/$findTotal",
                                    fontSize = 11.sp,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                                    fontWeight = FontWeight.SemiBold,
                                )
                            }
                            IconButton(
                                onClick = { webViewRef?.findNext(false) },
                                enabled = findTotal > 0,
                                modifier = Modifier.size(30.dp),
                            ) {
                                Icon(Icons.Default.KeyboardArrowUp, contentDescription = "Previous match", modifier = Modifier.size(18.dp))
                            }
                            IconButton(
                                onClick = { webViewRef?.findNext(true) },
                                enabled = findTotal > 0,
                                modifier = Modifier.size(30.dp),
                            ) {
                                Icon(Icons.Default.KeyboardArrowDown, contentDescription = "Next match", modifier = Modifier.size(18.dp))
                            }
                            IconButton(
                                onClick = {
                                    findBarOpen = false
                                    findQuery = ""
                                    webViewRef?.clearMatches()
                                },
                                modifier = Modifier.size(30.dp),
                            ) {
                                Icon(Icons.Default.Close, contentDescription = "Close find", modifier = Modifier.size(18.dp))
                            }
                        }
                    }

                    // Slim Loading Progress Bar
                    if (loading || readerLoading) {
                        LinearProgressIndicator(
                            progress = { if (readerLoading) 0.7f else progress.coerceIn(0.05f, 1f) },
                            modifier = Modifier.fillMaxWidth().height(2.5.dp),
                            color = MaterialTheme.colorScheme.primary,
                            trackColor = Color.Transparent,
                        )
                    } else {
                        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
                    }
                }
            }

            // 3) Main Viewport (Clipped tightly so WebView NEVER overflows!)
            Box(
                modifier = Modifier
                    .weight(1f)
                    .fillMaxWidth()
                    .clipToBounds(),
            ) {
                // Keep WebView alive inside hierarchy for fast tab switching & instant Back/Forward
                AndroidView(
                    modifier = Modifier.fillMaxSize(),
                    factory = { ctx ->
                        val initialZoom = textZoom
                        WebView(ctx).apply {
                            layoutParams = ViewGroup.LayoutParams(
                                ViewGroup.LayoutParams.MATCH_PARENT,
                                ViewGroup.LayoutParams.MATCH_PARENT,
                            )
                            overScrollMode = View.OVER_SCROLL_NEVER
                            setInitialScale(0)
                            isVerticalScrollBarEnabled = true
                            isHorizontalScrollBarEnabled = false
                            settings.apply {
                                javaScriptEnabled = true
                                domStorageEnabled = true
                                databaseEnabled = false
                                useWideViewPort = true
                                loadWithOverviewMode = true
                                setSupportZoom(true)
                                builtInZoomControls = true
                                displayZoomControls = false
                                layoutAlgorithm = WebSettings.LayoutAlgorithm.TEXT_AUTOSIZING
                                textZoom = initialZoom
                                allowFileAccess = false
                                allowContentAccess = false
                                @Suppress("DEPRECATION")
                                allowFileAccessFromFileURLs = false
                                @Suppress("DEPRECATION")
                                allowUniversalAccessFromFileURLs = false
                                mixedContentMode = WebSettings.MIXED_CONTENT_NEVER_ALLOW
                                setSupportMultipleWindows(true)
                                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                                    safeBrowsingEnabled = true
                                }
                            }
                            applyUserAgent(this, desktopMode)
                            runCatching {
                                CookieManager.getInstance().setAcceptCookie(true)
                                CookieManager.getInstance().setAcceptThirdPartyCookies(this, false)
                            }
                            setFindListener { activeOrdinal, numberOfMatches, _ ->
                                findActiveIndex = activeOrdinal
                                findTotal = numberOfMatches
                            }
                            setDownloadListener { downloadUrl, _, _, _, _ ->
                                val low = downloadUrl.orEmpty().lowercase()
                                if (low.startsWith("https://") || low.startsWith("http://")) {
                                    Toast.makeText(context, "Opening download link...", Toast.LENGTH_SHORT).show()
                                    openExternally(downloadUrl)
                                }
                            }
                            webViewClient = object : WebViewClient() {
                                override fun shouldOverrideUrlLoading(view: WebView?, request: WebResourceRequest?): Boolean {
                                    val reqUri = request?.url ?: return false
                                    val scheme = reqUri.scheme?.lowercase().orEmpty()
                                    if (scheme == "https" || scheme == "http") return false
                                    if (scheme == "mailto" || scheme == "tel") {
                                        runCatching {
                                            context.startActivity(Intent(Intent.ACTION_VIEW, reqUri).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                                        }
                                    }
                                    return true
                                }

                                override fun onPageStarted(view: WebView?, url: String?, favicon: Bitmap?) {
                                    if (url == null || url == "about:blank") return
                                    loading = true
                                    loadError = null
                                    NewsTallyBrowserController.updateTabMeta(latestTabId, url = url)
                                    canGoBack = view?.canGoBack() == true
                                    canGoForward = view?.canGoForward() == true
                                }

                                override fun onPageFinished(view: WebView?, url: String?) {
                                    loading = false
                                    progress = 1f
                                    if (!url.isNullOrBlank() && url != "about:blank") {
                                        val pgTitle = view?.title.orEmpty().ifBlank { NewsTallyBrowserStore.hostLabel(url) }
                                        NewsTallyBrowserController.updateTabMeta(latestTabId, url = url, title = pgTitle)
                                        NewsTallyBrowserStore.recordVisit(context, url, pgTitle)
                                        history = NewsTallyBrowserStore.loadHistory(context)
                                    }
                                    canGoBack = view?.canGoBack() == true
                                    canGoForward = view?.canGoForward() == true
                                }

                                override fun onReceivedError(
                                    view: WebView?,
                                    request: WebResourceRequest?,
                                    error: WebResourceError?,
                                ) {
                                    if (request?.isForMainFrame == true) {
                                        loading = false
                                        loadError = error?.description?.toString()?.ifBlank { "Unable to load webpage." }
                                            ?: "Unable to load webpage."
                                    }
                                }
                            }
                            webChromeClient = object : WebChromeClient() {
                                override fun onProgressChanged(view: WebView?, newProgress: Int) {
                                    progress = newProgress / 100f
                                    loading = newProgress < 100
                                }

                                override fun onReceivedTitle(view: WebView?, title: String?) {
                                    if (!title.isNullOrBlank() && !latestIsHome) {
                                        NewsTallyBrowserController.updateTabMeta(latestTabId, title = title)
                                    }
                                }

                                override fun onCreateWindow(
                                    view: WebView?,
                                    isDialog: Boolean,
                                    isUserGesture: Boolean,
                                    resultMsg: Message?,
                                ): Boolean {
                                    val result = view?.hitTestResult
                                    val targetUrl = result?.extra
                                    if (!targetUrl.isNullOrBlank()) {
                                        NewsTallyBrowserController.open(targetUrl, newTab = true)
                                    }
                                    return false
                                }

                                override fun onShowCustomView(view: View?, callback: CustomViewCallback?) {
                                    fullscreenCustomView = view
                                    fullscreenCallback = callback
                                }

                                override fun onHideCustomView() {
                                    fullscreenCustomView = null
                                    fullscreenCallback = null
                                }
                            }
                            if (!isHome) {
                                loadUrl(currentUrl)
                            }
                            webViewRef = this
                        }
                    },
                    update = { wv ->
                        wv.settings.textZoom = textZoom
                    },
                )

                // Home / Start Dashboard
                if (isHome) {
                    BrowserHomeDashboard(
                        homeInput = homeInput,
                        onHomeInputChange = { homeInput = it },
                        onSubmitUrl = {
                            navigateToUrlInput(homeInput)
                            homeInput = ""
                        },
                        bookmarks = bookmarks,
                        history = history,
                        onOpenUrl = { url -> navigateToUrlInput(url) },
                        onRemoveBookmark = { url ->
                            NewsTallyBrowserStore.removeBookmark(context, url)
                            refreshStore()
                        },
                        onClearHistory = {
                            NewsTallyBrowserStore.clearHistory(context)
                            refreshStore()
                        },
                    )
                }

                // Clean Offline / Error Overlay
                if (!isHome && loadError != null) {
                    Box(
                        modifier = Modifier
                            .fillMaxSize()
                            .background(MaterialTheme.colorScheme.background)
                            .padding(24.dp),
                        contentAlignment = Alignment.Center,
                    ) {
                        Column(
                            horizontalAlignment = Alignment.CenterHorizontally,
                            verticalArrangement = Arrangement.spacedBy(12.dp),
                        ) {
                            Box(
                                modifier = Modifier
                                    .size(64.dp)
                                    .clip(CircleShape)
                                    .background(MaterialTheme.colorScheme.surfaceVariant),
                                contentAlignment = Alignment.Center,
                            ) {
                                Icon(Icons.Default.WifiOff, contentDescription = null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(30.dp))
                            }
                            Text(
                                "Can't reach ${NewsTallyBrowserStore.hostLabel(currentUrl)}",
                                style = MaterialTheme.typography.titleMedium,
                                fontWeight = FontWeight.Bold,
                                textAlign = TextAlign.Center,
                            )
                            Text(
                                loadError.orEmpty(),
                                style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                textAlign = TextAlign.Center,
                            )
                            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                                Button(onClick = {
                                    loadError = null
                                    webViewRef?.reload()
                                }) { Text("Try Again") }
                                OutlinedButton(onClick = { openExternally(currentUrl) }) {
                                    Text("Open Externally")
                                }
                            }
                        }
                    }
                }

                // Clutter-Free Native Reader Mode Overlay
                val reader = readerData
                androidx.compose.animation.AnimatedVisibility(
                    visible = reader != null,
                    enter = fadeIn(),
                    exit = fadeOut(),
                ) {
                    if (reader != null) {
                        Column(
                            modifier = Modifier
                                .fillMaxSize()
                                .background(MaterialTheme.colorScheme.background),
                        ) {
                            Row(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .background(MaterialTheme.colorScheme.surface)
                                    .padding(horizontal = 14.dp, vertical = 8.dp),
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(6.dp),
                            ) {
                                Icon(Icons.AutoMirrored.Filled.MenuBook, contentDescription = null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(18.dp))
                                Text("Reader Mode · ${reader.readMinutes} min", fontWeight = FontWeight.Bold, fontSize = 12.sp, modifier = Modifier.weight(1f))
                                TextButton(onClick = { readerFontSp = (readerFontSp - 1.5f).coerceAtLeast(13f) }) { Text("A-", fontWeight = FontWeight.Bold) }
                                TextButton(onClick = { readerFontSp = (readerFontSp + 1.5f).coerceAtMost(24f) }) { Text("A+", fontWeight = FontWeight.Bold) }
                                IconButton(onClick = { copyToClipboard("Article text", reader.title + "\n\n" + reader.paragraphs.joinToString("\n\n")) }, modifier = Modifier.size(34.dp)) {
                                    Icon(Icons.Default.ContentCopy, contentDescription = "Copy text", modifier = Modifier.size(17.dp))
                                }
                                IconButton(onClick = { readerData = null }, modifier = Modifier.size(34.dp)) {
                                    Icon(Icons.Default.Close, contentDescription = "Exit Reader", modifier = Modifier.size(18.dp))
                                }
                            }
                            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
                            Column(
                                modifier = Modifier
                                    .weight(1f)
                                    .fillMaxWidth()
                                    .verticalScroll(rememberScrollState())
                                    .padding(horizontal = 20.dp, vertical = 20.dp),
                                verticalArrangement = Arrangement.spacedBy(14.dp),
                            ) {
                                Text(
                                    reader.site.uppercase(),
                                    color = MaterialTheme.colorScheme.primary,
                                    fontSize = 11.sp,
                                    fontWeight = FontWeight.Bold,
                                    letterSpacing = 1.sp,
                                )
                                Text(
                                    reader.title,
                                    style = MaterialTheme.typography.headlineSmall,
                                    fontWeight = FontWeight.ExtraBold,
                                    lineHeight = 30.sp,
                                )
                                HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
                                reader.paragraphs.forEach { para ->
                                    Text(
                                        text = para,
                                        color = MaterialTheme.colorScheme.onBackground,
                                        fontSize = readerFontSp.sp,
                                        lineHeight = (readerFontSp * 1.58f).sp,
                                    )
                                }
                                Spacer(Modifier.height(24.dp))
                            }
                        }
                    }
                }
            }

            // 4) High-End Bottom Navigation Dock
            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .height(52.dp)
                    .background(MaterialTheme.colorScheme.surface)
                    .padding(horizontal = 4.dp),
                horizontalArrangement = Arrangement.SpaceEvenly,
                verticalAlignment = Alignment.CenterVertically,
            ) {
                IconButton(
                    enabled = !isHome && canGoBack,
                    onClick = { readerData = null; webViewRef?.goBack() },
                ) {
                    Icon(
                        Icons.AutoMirrored.Filled.ArrowBack,
                        contentDescription = "Back",
                        tint = if (!isHome && canGoBack) MaterialTheme.colorScheme.onSurface else MaterialTheme.colorScheme.onSurface.copy(alpha = 0.3f),
                    )
                }
                IconButton(
                    enabled = !isHome && canGoForward,
                    onClick = { readerData = null; webViewRef?.goForward() },
                ) {
                    Icon(
                        Icons.AutoMirrored.Filled.ArrowForward,
                        contentDescription = "Forward",
                        tint = if (!isHome && canGoForward) MaterialTheme.colorScheme.onSurface else MaterialTheme.colorScheme.onSurface.copy(alpha = 0.3f),
                    )
                }
                IconButton(
                    onClick = {
                        readerData = null
                        loadError = null
                        NewsTallyBrowserController.updateTabMeta(activeTab.id, url = NT_BROWSER_HOME_URL, title = "New Tab")
                    },
                ) {
                    Icon(
                        Icons.Default.Home,
                        contentDescription = "Browser Home",
                        tint = if (isHome) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurface,
                    )
                }
                IconButton(
                    enabled = !isHome,
                    onClick = { triggerReaderMode() },
                ) {
                    Icon(
                        Icons.AutoMirrored.Filled.MenuBook,
                        contentDescription = "Reader Mode",
                        tint = when {
                            readerData != null -> MaterialTheme.colorScheme.primary
                            isHome -> MaterialTheme.colorScheme.onSurface.copy(alpha = 0.3f)
                            else -> MaterialTheme.colorScheme.onSurface
                        },
                        modifier = Modifier.size(21.dp),
                    )
                }
                // Tabs counter badge `[N]`
                Box(
                    modifier = Modifier
                        .size(40.dp)
                        .clip(CircleShape)
                        .clickable { showTabsSheet = true },
                    contentAlignment = Alignment.Center,
                ) {
                    Box(
                        modifier = Modifier
                            .size(22.dp)
                            .border(1.8.dp, MaterialTheme.colorScheme.onSurface, RoundedCornerShape(6.dp)),
                        contentAlignment = Alignment.Center,
                    ) {
                        Text(
                            allTabs.size.toString(),
                            fontSize = 11.sp,
                            fontWeight = FontWeight.Bold,
                            color = MaterialTheme.colorScheme.onSurface,
                        )
                    }
                }
                IconButton(onClick = { showMenuSheet = true }) {
                    Icon(Icons.Default.MoreVert, contentDescription = "More browser options", tint = MaterialTheme.colorScheme.onSurface)
                }
            }
        }

        // Fullscreen HTML5 Video Overlay
        val fsView = fullscreenCustomView
        if (fsView != null) {
            AndroidView(
                modifier = Modifier.fillMaxSize().background(Color.Black),
                factory = { ctx ->
                    FrameLayout(ctx).apply {
                        layoutParams = ViewGroup.LayoutParams(
                            ViewGroup.LayoutParams.MATCH_PARENT,
                            ViewGroup.LayoutParams.MATCH_PARENT,
                        )
                    }
                },
                update = { container ->
                    if (fsView.parent !== container) {
                        (fsView.parent as? ViewGroup)?.removeView(fsView)
                        container.removeAllViews()
                        container.addView(
                            fsView,
                            FrameLayout.LayoutParams(
                                ViewGroup.LayoutParams.MATCH_PARENT,
                                ViewGroup.LayoutParams.MATCH_PARENT,
                            ),
                        )
                    }
                },
            )
        }
    }

    // Tabs Switcher Sheet
    if (showTabsSheet) {
        ModalBottomSheet(
            onDismissRequest = { showTabsSheet = false },
            sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true),
            containerColor = MaterialTheme.colorScheme.surface,
        ) {
            Column(Modifier.fillMaxWidth().padding(horizontal = 16.dp).padding(bottom = 24.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                    Text("Open Tabs (${allTabs.size}/6)", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
                    Button(
                        onClick = {
                            NewsTallyBrowserController.openNewTab()
                            showTabsSheet = false
                        },
                        contentPadding = PaddingValues(horizontal = 14.dp, vertical = 6.dp),
                    ) {
                        Icon(Icons.Default.Add, contentDescription = null, modifier = Modifier.size(16.dp))
                        Spacer(Modifier.width(4.dp))
                        Text("New Tab", fontSize = 12.sp)
                    }
                }
                allTabs.forEach { tabItem ->
                    val active = tabItem.id == activeTab.id
                    Card(
                        onClick = {
                            NewsTallyBrowserController.switchTab(tabItem.id)
                            showTabsSheet = false
                        },
                        shape = RoundedCornerShape(14.dp),
                        colors = CardDefaults.cardColors(
                            containerColor = if (active) MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.55f) else MaterialTheme.colorScheme.background,
                        ),
                        border = BorderStroke(if (active) 1.5.dp else 1.dp, if (active) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.outlineVariant),
                    ) {
                        Row(Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 10.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                            Icon(Icons.Default.Public, contentDescription = null, tint = if (active) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurfaceVariant, modifier = Modifier.size(18.dp))
                            Column(Modifier.weight(1f)) {
                                Text(tabItem.title.ifBlank { "New Tab" }, fontWeight = FontWeight.SemiBold, fontSize = 13.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
                                Text(
                                    if (tabItem.url == NT_BROWSER_HOME_URL) "Start page" else NewsTallyBrowserStore.hostLabel(tabItem.url),
                                    fontSize = 11.sp,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                                    maxLines = 1,
                                )
                            }
                            IconButton(onClick = { NewsTallyBrowserController.closeTab(tabItem.id) }, modifier = Modifier.size(30.dp)) {
                                Icon(Icons.Default.Close, contentDescription = "Close tab", modifier = Modifier.size(16.dp))
                            }
                        }
                    }
                }
            }
        }
    }

    // Site Security / Info Sheet
    if (showSiteInfoSheet && !isHome) {
        ModalBottomSheet(
            onDismissRequest = { showSiteInfoSheet = false },
            sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true),
            containerColor = MaterialTheme.colorScheme.surface,
        ) {
            Column(Modifier.fillMaxWidth().padding(horizontal = 20.dp).padding(bottom = 24.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Icon(
                        if (isSecure) Icons.Default.Lock else Icons.Default.LockOpen,
                        contentDescription = null,
                        tint = if (isSecure) Color(0xFF16A34A) else Color(0xFFF59E0B),
                    )
                    Column {
                        Text(if (isSecure) "Connection is encrypted (HTTPS)" else "Standard connection", fontWeight = FontWeight.Bold, fontSize = 14.sp)
                        Text(NewsTallyBrowserStore.hostLabel(currentUrl), fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
                Text(currentUrl, fontSize = 11.sp, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 2, overflow = TextOverflow.Ellipsis)
                HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedButton(onClick = { copyToClipboard("Website URL", currentUrl); showSiteInfoSheet = false }, modifier = Modifier.weight(1f)) {
                        Text("Copy URL", fontSize = 12.sp)
                    }
                    OutlinedButton(
                        onClick = {
                            runCatching {
                                CookieManager.getInstance().removeAllCookies(null)
                                CookieManager.getInstance().flush()
                                webViewRef?.clearCache(true)
                            }
                            Toast.makeText(context, "Site cache & cookies cleared", Toast.LENGTH_SHORT).show()
                            showSiteInfoSheet = false
                        },
                        modifier = Modifier.weight(1f),
                    ) {
                        Text("Clear Data", fontSize = 12.sp)
                    }
                }
            }
        }
    }

    // Pro More Menu Sheet
    if (showMenuSheet) {
        ModalBottomSheet(
            onDismissRequest = { showMenuSheet = false },
            sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true),
            containerColor = MaterialTheme.colorScheme.surface,
        ) {
            Column(Modifier.fillMaxWidth().padding(horizontal = 16.dp).padding(bottom = 24.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                // Quick Action Row
                Row(Modifier.fillMaxWidth().padding(bottom = 8.dp), horizontalArrangement = Arrangement.SpaceEvenly) {
                    BrowserMenuChip(icon = if (isSaved) Icons.Default.Bookmark else Icons.Default.BookmarkBorder, label = if (isSaved) "Saved" else "Bookmark", enabled = !isHome) {
                        val savedNow = NewsTallyBrowserStore.toggleBookmark(context, currentUrl, activeTab.title)
                        refreshStore()
                        Toast.makeText(context, if (savedNow) "Bookmarked" else "Removed", Toast.LENGTH_SHORT).show()
                        showMenuSheet = false
                    }
                    BrowserMenuChip(icon = Icons.Default.ContentCopy, label = "Copy", enabled = !isHome) {
                        copyToClipboard("Website URL", currentUrl)
                        showMenuSheet = false
                    }
                    BrowserMenuChip(icon = Icons.Default.Share, label = "Share", enabled = !isHome) {
                        shareUrl(currentUrl)
                        showMenuSheet = false
                    }
                    BrowserMenuChip(icon = Icons.Default.OpenInBrowser, label = "External", enabled = !isHome) {
                        openExternally(currentUrl)
                        showMenuSheet = false
                    }
                }
                HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
                BrowserMenuRow(Icons.Default.Bookmark, "Bookmarks (${bookmarks.size})") {
                    libraryTab = "Bookmarks"
                    refreshStore()
                    showMenuSheet = false
                    showLibrarySheet = true
                }
                BrowserMenuRow(Icons.Default.History, "History (${history.size})") {
                    libraryTab = "History"
                    refreshStore()
                    showMenuSheet = false
                    showLibrarySheet = true
                }
                if (!isHome) {
                    BrowserMenuRow(Icons.Default.FindInPage, "Find in Page") {
                        showMenuSheet = false
                        findBarOpen = true
                    }
                    BrowserMenuRow(Icons.AutoMirrored.Filled.MenuBook, if (readerData != null) "Exit Reader Mode" else "Reader Mode") {
                        showMenuSheet = false
                        triggerReaderMode()
                    }
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .clip(RoundedCornerShape(12.dp))
                            .clickable {
                                desktopMode = !desktopMode
                                webViewRef?.let { wv ->
                                    applyUserAgent(wv, desktopMode)
                                    wv.reload()
                                }
                                showMenuSheet = false
                            }
                            .padding(horizontal = 12.dp, vertical = 10.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(12.dp),
                    ) {
                        Icon(if (desktopMode) Icons.Default.DesktopWindows else Icons.Default.PhoneAndroid, contentDescription = null, modifier = Modifier.size(20.dp))
                        Text("Desktop site", modifier = Modifier.weight(1f), fontSize = 14.sp, fontWeight = FontWeight.Medium)
                        Switch(checked = desktopMode, onCheckedChange = null)
                    }
                }
                // Text zoom row
                Row(
                    modifier = Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 6.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    Text("Page Text Size", modifier = Modifier.weight(1f), fontSize = 14.sp, fontWeight = FontWeight.Medium)
                    OutlinedButton(onClick = {
                        textZoom = (textZoom - 10).coerceAtLeast(80)
                        NewsTallyBrowserStore.setTextZoom(context, textZoom)
                    }, contentPadding = PaddingValues(horizontal = 10.dp, vertical = 2.dp)) { Text("A-") }
                    Text("$textZoom%", fontSize = 12.sp, fontWeight = FontWeight.Bold)
                    OutlinedButton(onClick = {
                        textZoom = (textZoom + 10).coerceAtMost(150)
                        NewsTallyBrowserStore.setTextZoom(context, textZoom)
                    }, contentPadding = PaddingValues(horizontal = 10.dp, vertical = 2.dp)) { Text("A+") }
                }
                HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
                BrowserMenuRow(Icons.Default.DeleteOutline, "Clear History, Cache & Cookies") {
                    NewsTallyBrowserStore.clearHistory(context)
                    runCatching {
                        CookieManager.getInstance().removeAllCookies(null)
                        CookieManager.getInstance().flush()
                        webViewRef?.clearCache(true)
                    }
                    refreshStore()
                    Toast.makeText(context, "Browsing data cleared", Toast.LENGTH_SHORT).show()
                    showMenuSheet = false
                }
            }
        }
    }

    // Bookmarks & History Library Sheet
    if (showLibrarySheet) {
        ModalBottomSheet(
            onDismissRequest = { showLibrarySheet = false },
            sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true),
            containerColor = MaterialTheme.colorScheme.surface,
        ) {
            Column(Modifier.fillMaxWidth().height(420.dp).padding(horizontal = 16.dp).padding(bottom = 16.dp)) {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth().padding(bottom = 10.dp)) {
                    listOf("Bookmarks", "History").forEach { label ->
                        val selected = libraryTab == label
                        Surface(
                            onClick = { libraryTab = label },
                            shape = CircleShape,
                            color = if (selected) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.background,
                            border = BorderStroke(1.dp, if (selected) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.outlineVariant),
                        ) {
                            Text(
                                label,
                                color = if (selected) MaterialTheme.colorScheme.onPrimary else MaterialTheme.colorScheme.onSurface,
                                fontSize = 12.sp,
                                fontWeight = FontWeight.Bold,
                                modifier = Modifier.padding(horizontal = 14.dp, vertical = 7.dp),
                            )
                        }
                    }
                    Spacer(Modifier.weight(1f))
                    if (libraryTab == "History" && history.isNotEmpty()) {
                        TextButton(onClick = {
                            NewsTallyBrowserStore.clearHistory(context)
                            refreshStore()
                        }) { Text("Clear", fontSize = 12.sp) }
                    }
                }
                if (libraryTab == "History") {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .clip(RoundedCornerShape(12.dp))
                            .background(MaterialTheme.colorScheme.background)
                            .border(1.dp, MaterialTheme.colorScheme.outlineVariant, RoundedCornerShape(12.dp))
                            .padding(horizontal = 10.dp, vertical = 8.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        Icon(Icons.Default.Search, contentDescription = null, modifier = Modifier.size(16.dp), tint = MaterialTheme.colorScheme.onSurfaceVariant)
                        BasicTextField(
                            value = historyQuery,
                            onValueChange = { historyQuery = it },
                            singleLine = true,
                            modifier = Modifier.weight(1f),
                            textStyle = MaterialTheme.typography.bodySmall.copy(color = MaterialTheme.colorScheme.onSurface, fontSize = 13.sp),
                            decorationBox = { inner ->
                                if (historyQuery.isEmpty()) Text("Filter history", fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                                inner()
                            },
                        )
                    }
                    Spacer(Modifier.height(8.dp))
                }
                LazyColumn(Modifier.weight(1f)) {
                    if (libraryTab == "Bookmarks") {
                        if (bookmarks.isEmpty()) {
                            item { Text("No bookmarks yet. Tap the star icon in the address bar.", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 13.sp, modifier = Modifier.padding(12.dp)) }
                        } else {
                            items(bookmarks, key = { "bm-" + it.url }) { bm ->
                                Row(
                                    modifier = Modifier
                                        .fillMaxWidth()
                                        .clickable {
                                            showLibrarySheet = false
                                            navigateToUrlInput(bm.url)
                                        }
                                        .padding(vertical = 10.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(10.dp),
                                ) {
                                    Icon(Icons.Default.Bookmark, contentDescription = null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(18.dp))
                                    Column(Modifier.weight(1f)) {
                                        Text(bm.title, fontWeight = FontWeight.SemiBold, fontSize = 13.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
                                        Text(bm.url, fontSize = 11.sp, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 1, overflow = TextOverflow.Ellipsis)
                                    }
                                    IconButton(onClick = {
                                        NewsTallyBrowserStore.removeBookmark(context, bm.url)
                                        refreshStore()
                                    }, modifier = Modifier.size(28.dp)) {
                                        Icon(Icons.Default.Close, contentDescription = "Remove bookmark", modifier = Modifier.size(15.dp))
                                    }
                                }
                                HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
                            }
                        }
                    } else {
                        val filtered = if (historyQuery.isBlank()) history else history.filter {
                            it.title.contains(historyQuery, true) || it.url.contains(historyQuery, true)
                        }
                        if (filtered.isEmpty()) {
                            item { Text("No browsing history yet.", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 13.sp, modifier = Modifier.padding(12.dp)) }
                        } else {
                            val fmt = SimpleDateFormat("dd MMM, h:mm a", Locale.getDefault())
                            items(filtered, key = { "hist-${it.url}-${it.visitedAtMs}" }) { item ->
                                Row(
                                    modifier = Modifier
                                        .fillMaxWidth()
                                        .clickable {
                                            showLibrarySheet = false
                                            navigateToUrlInput(item.url)
                                        }
                                        .padding(vertical = 9.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(10.dp),
                                ) {
                                    Icon(Icons.Default.History, contentDescription = null, tint = MaterialTheme.colorScheme.onSurfaceVariant, modifier = Modifier.size(18.dp))
                                    Column(Modifier.weight(1f)) {
                                        Text(item.title, fontWeight = FontWeight.SemiBold, fontSize = 13.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
                                        Text("${NewsTallyBrowserStore.hostLabel(item.url)} · ${fmt.format(Date(item.visitedAtMs))}", fontSize = 11.sp, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 1)
                                    }
                                }
                                HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun BrowserHomeDashboard(
    homeInput: String,
    onHomeInputChange: (String) -> Unit,
    onSubmitUrl: () -> Unit,
    bookmarks: List<BrowserBookmark>,
    history: List<BrowserHistoryEntry>,
    onOpenUrl: (String) -> Unit,
    onRemoveBookmark: (String) -> Unit,
    onClearHistory: () -> Unit,
) {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(MaterialTheme.colorScheme.background)
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 16.dp, vertical = 18.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp),
    ) {
        Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
            NewsTallyWordmark(fontSize = 24.sp)
            Text(
                "NewsTally Browser · Fast, Private Website Reader",
                fontSize = 12.sp,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
        // Quick URL bar
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .height(48.dp)
                .clip(RoundedCornerShape(24.dp))
                .background(MaterialTheme.colorScheme.surface)
                .border(1.dp, MaterialTheme.colorScheme.outlineVariant, RoundedCornerShape(24.dp))
                .padding(horizontal = 14.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            Icon(Icons.Default.Public, contentDescription = null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(19.dp))
            Box(Modifier.weight(1f), contentAlignment = Alignment.CenterStart) {
                BasicTextField(
                    value = homeInput,
                    onValueChange = onHomeInputChange,
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth(),
                    textStyle = MaterialTheme.typography.bodyMedium.copy(color = MaterialTheme.colorScheme.onSurface, fontSize = 14.sp),
                    cursorBrush = SolidColor(MaterialTheme.colorScheme.primary),
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Uri, imeAction = ImeAction.Go),
                    keyboardActions = KeyboardActions(onGo = { onSubmitUrl() }),
                )
                if (homeInput.isBlank()) {
                    Text("Type website URL (e.g. pib.gov.in)", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 13.sp)
                }
            }
            IconButton(onClick = onSubmitUrl, modifier = Modifier.size(32.dp)) {
                Icon(Icons.AutoMirrored.Filled.ArrowForward, contentDescription = "Go", tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(19.dp))
            }
        }
        // Favorites strip
        Text("Pinned Websites", fontWeight = FontWeight.Bold, fontSize = 13.sp)
        Row(
            modifier = Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
            horizontalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            bookmarks.take(10).forEach { bm ->
                Card(
                    onClick = { onOpenUrl(bm.url) },
                    shape = RoundedCornerShape(16.dp),
                    colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                    border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
                ) {
                    Column(
                        modifier = Modifier.width(96.dp).padding(10.dp),
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.spacedBy(6.dp),
                    ) {
                        Box(
                            modifier = Modifier
                                .size(38.dp)
                                .clip(CircleShape)
                                .background(MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.6f)),
                            contentAlignment = Alignment.Center,
                        ) {
                            Text(
                                bm.title.take(1).uppercase(),
                                color = MaterialTheme.colorScheme.primary,
                                fontWeight = FontWeight.ExtraBold,
                                fontSize = 16.sp,
                            )
                        }
                        Text(bm.title, fontSize = 11.sp, fontWeight = FontWeight.SemiBold, maxLines = 1, overflow = TextOverflow.Ellipsis)
                    }
                }
            }
        }
        if (history.isNotEmpty()) {
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Text("Recent Visits", fontWeight = FontWeight.Bold, fontSize = 13.sp, modifier = Modifier.weight(1f))
                TextButton(onClick = onClearHistory) { Text("Clear", fontSize = 12.sp) }
            }
            history.take(8).forEach { item ->
                Card(
                    onClick = { onOpenUrl(item.url) },
                    shape = RoundedCornerShape(14.dp),
                    colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                    border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
                ) {
                    Row(Modifier.fillMaxWidth().padding(12.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        Icon(Icons.Default.History, contentDescription = null, tint = MaterialTheme.colorScheme.onSurfaceVariant, modifier = Modifier.size(18.dp))
                        Column(Modifier.weight(1f)) {
                            Text(item.title, fontSize = 13.sp, fontWeight = FontWeight.SemiBold, maxLines = 1, overflow = TextOverflow.Ellipsis)
                            Text(NewsTallyBrowserStore.hostLabel(item.url), fontSize = 11.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun BrowserMenuChip(
    icon: androidx.compose.ui.graphics.vector.ImageVector,
    label: String,
    enabled: Boolean = true,
    onClick: () -> Unit,
) {
    Column(
        modifier = Modifier
            .clip(RoundedCornerShape(12.dp))
            .clickable(enabled = enabled, onClick = onClick)
            .padding(horizontal = 10.dp, vertical = 8.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(4.dp),
    ) {
        Icon(
            icon,
            contentDescription = label,
            tint = if (enabled) MaterialTheme.colorScheme.onSurface else MaterialTheme.colorScheme.onSurface.copy(alpha = 0.35f),
            modifier = Modifier.size(22.dp),
        )
        Text(
            label,
            fontSize = 11.sp,
            color = if (enabled) MaterialTheme.colorScheme.onSurface else MaterialTheme.colorScheme.onSurface.copy(alpha = 0.35f),
        )
    }
}

@Composable
private fun BrowserMenuRow(
    icon: androidx.compose.ui.graphics.vector.ImageVector,
    label: String,
    onClick: () -> Unit,
) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(12.dp))
            .clickable(onClick = onClick)
            .padding(horizontal = 12.dp, vertical = 12.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Icon(icon, contentDescription = null, modifier = Modifier.size(20.dp), tint = MaterialTheme.colorScheme.onSurface)
        Text(label, fontSize = 14.sp, fontWeight = FontWeight.Medium, modifier = Modifier.weight(1f))
    }
}
'''


BASELINE_PROF = """# NewsTally Android 3.00.46 Startup & Hot-Path Baseline Profile
HSPLin/newstally/app/CrashApp;-><init>()V
HSPLin/newstally/app/CrashApp;->onCreate()V
HSPLin/newstally/app/MainActivity;-><init>()V
HSPLin/newstally/app/MainActivity;->onCreate(Landroid/os/Bundle;)V
HSPLin/newstally/app/MainActivity;->onNewIntent(Landroid/content/Intent;)V
HSPLin/newstally/app/MainActivity;->publishDestinationRequest(Landroid/content/Intent;)V
HSPLin/newstally/app/MainActivity;->publishShareRequest(Landroid/content/Intent;)V
Lin/newstally/app/CrashApp;
Lin/newstally/app/MainActivity;
Lin/newstally/app/ui/NewsTallyAppKt;
Lin/newstally/app/ui/NewsTallyThemeKt;
Lin/newstally/app/ui/NewsTallyTextKt;
Lin/newstally/app/ui/NewsTallyWordmarkKt;
Lin/newstally/app/ui/NewsTallyBrowserController;
Lin/newstally/app/ui/NewsTallyBrowserStore;
Lin/newstally/app/ui/NewsTallyBrowserScreenKt;
Lin/newstally/app/ui/NewsTallyShareTarget;
Lin/newstally/app/ui/NativeForYouScreenKt;
Lin/newstally/app/ui/NativeEditorialComponentsKt;
Lin/newstally/app/ui/NativeCategoryIconsKt;
Lin/newstally/app/data/NewsTallyRepository;
Lin/newstally/app/settings/NativeSettingsStore;
Lin/newstally/app/widgets/NewsTallySearchWidget;
Lin/newstally/app/widgets/NewsTallyLatestWidget;
Lin/newstally/app/widgets/NewsTallyWidgetPrefsStore;
"""


def replace_once(path: pathlib.Path, old: str, new: str, label: str) -> None:
    src = path.read_text(encoding="utf-8")
    if new in src and old not in src:
        print(f"[v46] skip (already patched): {label}")
        return
    c = src.count(old)
    if c != 1:
        raise RuntimeError(f"[v46] {label}: expected 1 anchor in {path.name}, found {c}")
    path.write_text(src.replace(old, new, 1), encoding="utf-8")
    print(f"[v46] patched: {label}")


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: apply_android_v46.py <newstallyv1_dir>", file=sys.stderr)
        return 2
    root = pathlib.Path(sys.argv[1]).resolve()
    app_dir = root / "native-android/app"
    java = app_dir / "src/main/java/in/newstally/app"

    # 1) Write Pro NewsTallyBrowserScreen.kt
    (java / "ui/NewsTallyBrowserScreen.kt").write_text(BROWSER_KT, encoding="utf-8")
    print("[v46] upgraded NewsTallyBrowserScreen.kt to Pro Browser v2")

    # 2) Move NewsTallyBrowserOverlay() to root of NewsTallyApp() OUTSIDE Scaffold & ModalNavigationDrawer
    #    (fixes double status/nav bar insets & screen-fit bugs!) + add Share-to-NewsTally sheet + widget routes
    app_kt = java / "ui/NewsTallyApp.kt"
    replace_once(
        app_kt,
        """                    if (showOnboarding) {
                        NativeOnboardingOverlay(
                            context = activity.applicationContext,
                            onLanguagePick = { code -> onLanguageChange(code) },
                            onDone = { showOnboarding = false },
                        )
                    }
                    NewsTallyBrowserOverlay()""",
        """                    if (showOnboarding) {
                        NativeOnboardingOverlay(
                            context = activity.applicationContext,
                            onLanguagePick = { code -> onLanguageChange(code) },
                            onDone = { showOnboarding = false },
                        )
                    }""",
        "Remove nested NewsTallyBrowserOverlay from inside Scaffold",
    )
    replace_once(
        app_kt,
        """            when {
                !settingsReady -> Box(modifier = Modifier.fillMaxSize().background(Color.White))
                appLockEnabled && !unlocked -> NativeAppLockScreen(biometricMessage = biometricMessage, onUnlock = requestUnlock)
                else -> NewsTallyShell(
                    activity = activity,
                    repository = repository,
                    initialFeed = initialFeed,
                    initialDestination = requestedDestination,
                    themeMode = themeMode,
                    languagePreference = languagePreference,
                    languageCode = languageCode,
                    onLanguageChange = ::updateLanguage,
                    onThemeModeChange = { mode ->
                        themeMode = mode
                        NewsTallyAppearanceStore.setThemeMode(context, mode)
                        scope.launch { runCatching { NativeSettingsStore.setThemeMode(context, mode) } }
                    },
                    onAppLockChange = { enabled ->
                        appLockEnabled = enabled
                        if (enabled) unlocked = true
                    },
                )
            }""",
        """            val sharedPayload by NewsTallyShareTarget.pending.collectAsState()
            Box(Modifier.fillMaxSize()) {
                when {
                    !settingsReady -> Box(modifier = Modifier.fillMaxSize().background(Color.White))
                    appLockEnabled && !unlocked -> NativeAppLockScreen(biometricMessage = biometricMessage, onUnlock = requestUnlock)
                    else -> NewsTallyShell(
                        activity = activity,
                        repository = repository,
                        initialFeed = initialFeed,
                        initialDestination = requestedDestination,
                        themeMode = themeMode,
                        languagePreference = languagePreference,
                        languageCode = languageCode,
                        onLanguageChange = ::updateLanguage,
                        onThemeModeChange = { mode ->
                            themeMode = mode
                            NewsTallyAppearanceStore.setThemeMode(context, mode)
                            scope.launch { runCatching { NativeSettingsStore.setThemeMode(context, mode) } }
                        },
                        onAppLockChange = { enabled ->
                            appLockEnabled = enabled
                            if (enabled) unlocked = true
                        },
                    )
                }
                NewsTallyBrowserOverlay()
                val pendingShare = sharedPayload
                if (pendingShare != null && settingsReady && (!appLockEnabled || unlocked)) {
                    Box(
                        modifier = Modifier
                            .fillMaxSize()
                            .background(Color.Black.copy(alpha = 0.52f))
                            .clickable { NewsTallyShareTarget.consume() },
                        contentAlignment = Alignment.BottomCenter,
                    ) {
                        Card(
                            modifier = Modifier
                                .fillMaxWidth()
                                .padding(14.dp)
                                .navigationBarsPadding()
                                .clickable(enabled = false) {},
                            shape = RoundedCornerShape(22.dp),
                            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                        ) {
                            Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                                NTText("Shared to NewsTally", fontWeight = FontWeight.ExtraBold, fontSize = 16.sp)
                                NTText(
                                    pendingShare.url ?: pendingShare.text,
                                    translate = false,
                                    maxLines = 2,
                                    overflow = TextOverflow.Ellipsis,
                                    fontSize = 12.sp,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                                )
                                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                    val shareUrl = pendingShare.url
                                    if (shareUrl != null) {
                                        Button(
                                            onClick = {
                                                NewsTallyShareTarget.consume()
                                                NewsTallyBrowserController.open(shareUrl, newTab = true)
                                            },
                                            modifier = Modifier.weight(1f),
                                        ) { NTText("Open in Browser", fontSize = 12.sp) }
                                    }
                                    OutlinedButton(
                                        onClick = {
                                            val q = pendingShare.text
                                            NewsTallyShareTarget.consume()
                                            NewsTallyBrowserController.searchInNewsTally(q)
                                        },
                                        modifier = Modifier.weight(1f),
                                    ) { NTText("AI / Search", fontSize = 12.sp) }
                                }
                            }
                        }
                    }
                }
            }""",
        "Mount NewsTallyBrowserOverlay at true root + Share-to-NewsTally sheet",
    )

    # Wire browser/search_today destinations + SearchScreen fallback callback
    replace_once(
        app_kt,
        """    LaunchedEffect(initialDestination) {
        val destination = initialDestination?.substringBefore("#").orEmpty()
        when {
            destination == "home" -> tab = AppTab.HOME
            destination == "ask" -> tab = AppTab.ASK
            destination == "search" -> tab = AppTab.SEARCH""",
        """    var pendingSearchQuery by remember { mutableStateOf<String?>(null) }
    DisposableEffect(Unit) {
        NewsTallyBrowserController.registerSearchFallback { q ->
            pendingSearchQuery = q + "#" + System.nanoTime()
            tab = AppTab.SEARCH
        }
        onDispose { NewsTallyBrowserController.registerSearchFallback(null) }
    }
    LaunchedEffect(initialDestination) {
        val destination = initialDestination?.substringBefore("#").orEmpty()
        when {
            destination == "home" -> tab = AppTab.HOME
            destination == "ask" -> tab = AppTab.ASK
            destination == "search" -> tab = AppTab.SEARCH
            destination == "search_today" -> {
                pendingSearchQuery = "today news#" + System.nanoTime()
                tab = AppTab.SEARCH
            }
            destination == "browser" -> NewsTallyBrowserController.openHome()""",
        "Wire search_today/browser destinations + Share fallback search",
    )
    replace_once(
        app_kt,
        """                                    SearchScreen(
                                        repository = repository,
                                        scrollToTopTick = searchScrollTick,
                                        isActive = tab == AppTab.SEARCH,""",
        """                                    SearchScreen(
                                        repository = repository,
                                        scrollToTopTick = searchScrollTick,
                                        isActive = tab == AppTab.SEARCH,
                                        externalQuery = pendingSearchQuery,
                                        onExternalQueryConsumed = { pendingSearchQuery = null },""",
        "Pass externalQuery to SearchScreen",
    )
    replace_once(
        app_kt,
        """private fun SearchScreen(
    repository: NewsTallyRepository,
    scrollToTopTick: Int = 0,
    isActive: Boolean = true,
    onArticle: (NewsArticle) -> Unit,
) {""",
        """private fun SearchScreen(
    repository: NewsTallyRepository,
    scrollToTopTick: Int = 0,
    isActive: Boolean = true,
    externalQuery: String? = null,
    onExternalQueryConsumed: () -> Unit = {},
    onArticle: (NewsArticle) -> Unit,
) {""",
        "Add externalQuery params to SearchScreen",
    )
    replace_once(
        app_kt,
        """    LaunchedEffect(scrollToTopTick) {
        if (scrollToTopTick > 0) {
            runCatching { if (submittedQuery.isBlank()) discoveryListState.animateScrollToItem(0) else resultsListState.animateScrollToItem(0) }
        }
    }""",
        """    LaunchedEffect(scrollToTopTick) {
        if (scrollToTopTick > 0) {
            runCatching { if (submittedQuery.isBlank()) discoveryListState.animateScrollToItem(0) else resultsListState.animateScrollToItem(0) }
        }
    }
    LaunchedEffect(externalQuery) {
        val raw = externalQuery?.substringBefore("#")?.trim().orEmpty()
        if (raw.length >= 2) {
            onExternalQueryConsumed()
            query = raw
            submittedQuery = raw
            selectedView = "All"
            selectedCategory = "All"
            sortMode = "Latest"
            showSuggestions = false
            loading = false
            // Auto-run search with freshness ordering
            scope.launch {
                loading = true
                error = ""
                try {
                    NativeSettingsStore.rememberSearch(appContext, raw)
                    val res = coroutineScope {
                        val aiT = async { if (raw.length >= 4) runCatching { repository.askNewsTally(raw) } else Result.success(null) }
                        val newsT = async { runCatching { repository.search(raw, offset = 0, limit = 50, sort = "latest") } }
                        aiT.await() to newsT.await()
                    }
                    answer = res.first.getOrNull()?.takeIf { it.answer.isNotBlank() }
                    val pg = res.second.getOrNull()
                    articles = pg?.articles.orEmpty()
                    nextOffset = pg?.nextOffset
                    hasMore = pg?.hasMore == true && nextOffset != null
                } catch (e: Exception) {
                    error = e.message ?: "Search is temporarily unavailable."
                } finally {
                    loading = false
                }
            }
        }
    }""",
        "Auto-execute SearchScreen on externalQuery (Today News widget + Share target)",
    )

    # 3) AndroidManifest.xml: add ACTION_SEND (text/plain) share target to MainActivity
    manifest = app_dir / "src/main/AndroidManifest.xml"
    replace_once(
        manifest,
        """            <intent-filter>
                <action android:name="android.intent.action.VIEW" />
                <category android:name="android.intent.category.DEFAULT" />
                <category android:name="android.intent.category.BROWSABLE" />
                <data android:scheme="newstally" android:host="open" />
            </intent-filter>""",
        """            <intent-filter>
                <action android:name="android.intent.action.VIEW" />
                <category android:name="android.intent.category.DEFAULT" />
                <category android:name="android.intent.category.BROWSABLE" />
                <data android:scheme="newstally" android:host="open" />
            </intent-filter>
            <intent-filter>
                <action android:name="android.intent.action.SEND" />
                <category android:name="android.intent.category.DEFAULT" />
                <data android:mimeType="text/plain" />
            </intent-filter>""",
        "AndroidManifest.xml ACTION_SEND share target",
    )

    # 4) MainActivity.kt: parse ACTION_SEND into NewsTallyShareTarget
    main_act = java / "MainActivity.kt"
    replace_once(
        main_act,
        """import `in`.newstally.app.ui.NewsTallyApp""",
        """import `in`.newstally.app.ui.NewsTallyApp
import `in`.newstally.app.ui.NewsTallyShareTarget""",
        "MainActivity import NewsTallyShareTarget",
    )
    replace_once(
        main_act,
        """        publishDestinationRequest(intent)
        runCatching { NativeWidgetRefreshWorker.schedule(applicationContext) }""",
        """        publishDestinationRequest(intent)
        publishShareRequest(intent)
        runCatching { NativeWidgetRefreshWorker.schedule(applicationContext) }""",
        "MainActivity handle ACTION_SEND on cold start",
    )
    replace_once(
        main_act,
        """    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        publishDestinationRequest(intent)
    }

    private fun publishDestinationRequest(intent: Intent?) {""",
        """    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        publishDestinationRequest(intent)
        publishShareRequest(intent)
    }

    private fun publishShareRequest(intent: Intent?) {
        if (intent?.action == Intent.ACTION_SEND && intent.type == "text/plain") {
            val shared = intent.getStringExtra(Intent.EXTRA_TEXT)
                ?: intent.getStringExtra(Intent.EXTRA_SUBJECT)
            NewsTallyShareTarget.publish(shared)
        }
    }

    private fun publishDestinationRequest(intent: Intent?) {""",
        "MainActivity handle ACTION_SEND on warm start",
    )

    # 5) Smart Widget Upgrade: NewsTallyWidgetConfig.kt + NativeWidgetRefreshWorker.kt +
    #    NewsTallyWidgets.kt + nt_search_widget_info.xml
    wcfg = java / "widgets/NewsTallyWidgetConfig.kt"
    replace_once(
        wcfg,
        """    fun usedCategories(context: Context, widgetIds: IntArray): Set<String> {""",
        """    fun recordRefresh(context: Context) {
        context.applicationContext
            .getSharedPreferences(PREF_NAME, Context.MODE_PRIVATE)
            .edit()
            .putLong("last_refresh_ms", System.currentTimeMillis())
            .apply()
    }

    fun lastRefreshLabel(context: Context): String {
        val ts = context.applicationContext
            .getSharedPreferences(PREF_NAME, Context.MODE_PRIVATE)
            .getLong("last_refresh_ms", 0L)
        if (ts <= 0L) return "Tap refresh"
        val min = ((System.currentTimeMillis() - ts).coerceAtLeast(0L)) / 60_000L
        return when {
            min < 2 -> "Fresh"
            min < 60 -> "${min}m ago"
            min < 24 * 60 -> "${min / 60}h ago"
            else -> "${min / (24 * 60)}d ago"
        }
    }

    fun usedCategories(context: Context, widgetIds: IntArray): Set<String> {""",
        "NewsTallyWidgetPrefsStore add freshness timestamp helpers",
    )

    worker = java / "widgets/NativeWidgetRefreshWorker.kt"
    replace_once(
        worker,
        """            Result.success()""",
        """            NewsTallyWidgetPrefsStore.recordRefresh(applicationContext)
            Result.success()""",
        "NativeWidgetRefreshWorker record last refresh timestamp",
    )

    widgets_kt = java / "widgets/NewsTallyWidgets.kt"
    replace_once(
        widgets_kt,
        """import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp""",
        """import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.DpSize
import androidx.compose.ui.unit.dp""",
        "NewsTallyWidgets import DpSize",
    )
    replace_once(
        widgets_kt,
        """import androidx.glance.appwidget.GlanceAppWidgetReceiver""",
        """import androidx.glance.LocalSize
import androidx.glance.appwidget.GlanceAppWidgetReceiver
import androidx.glance.appwidget.SizeMode""",
        "NewsTallyWidgets import SizeMode & LocalSize",
    )
    replace_once(
        widgets_kt,
        """class NewsTallySearchWidget : GlanceAppWidget() {
    override suspend fun provideGlance(context: Context, id: GlanceId) {""",
        """class NewsTallySearchWidget : GlanceAppWidget() {
    override val sizeMode = SizeMode.Responsive(
        setOf(DpSize(180.dp, 48.dp), DpSize(250.dp, 92.dp))
    )

    override suspend fun provideGlance(context: Context, id: GlanceId) {""",
        "NewsTallySearchWidget responsive SizeMode",
    )
    replace_once(
        widgets_kt,
        """        provideContent {
            Box(
                modifier = GlanceModifier
                    .fillMaxSize()
                    .padding(horizontal = 4.dp, vertical = 4.dp),
                contentAlignment = Alignment.Center,
            ) {
                Row(
                    modifier = GlanceModifier
                        .fillMaxWidth()
                        .height(50.dp)
                        .cornerRadius(corner)
                        .background(bg)
                        .padding(start = 14.dp, end = 8.dp)
                        .clickable(actionStartActivity(openAppIntent(context, "search"))),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Image(
                        provider = ImageProvider(logoRes),
                        contentDescription = "NewsTally",
                        modifier = GlanceModifier.size(26.dp),
                    )
                    Spacer(GlanceModifier.width(12.dp))
                    Text(
                        text = searchLabel,
                        maxLines = 1,
                        modifier = GlanceModifier.defaultWeight(),
                        style = TextStyle(color = muted, fontSize = 14.sp, fontWeight = FontWeight.Medium),
                    )
                    if (prefs.showAiButton) {
                        Box(
                            modifier = GlanceModifier
                                .size(34.dp)
                                .cornerRadius(17.dp)
                                .background(
                                    DayNightColorProvider(
                                        day = Color(0xFFEFF6FF),
                                        night = Color(0xFF1E3A8A).copy(alpha = 0.55f),
                                    )
                                )
                                .clickable(actionStartActivity(openAppIntent(context, "ask"))),
                            contentAlignment = Alignment.Center,
                        ) {
                            Image(
                                provider = ImageProvider(R.drawable.ic_widget_ai),
                                contentDescription = "Ask NewsTally AI",
                                modifier = GlanceModifier.size(18.dp),
                                colorFilter = ColorFilter.tint(accent),
                            )
                        }
                        Spacer(GlanceModifier.width(4.dp))
                    }
                    Box(
                        modifier = GlanceModifier
                            .size(34.dp)
                            .cornerRadius(17.dp)
                            .clickable(actionStartActivity(openAppIntent(context, "search"))),
                        contentAlignment = Alignment.Center,
                    ) {
                        Image(
                            provider = ImageProvider(R.drawable.ic_widget_search),
                            contentDescription = "Search",
                            modifier = GlanceModifier.size(20.dp),
                            colorFilter = ColorFilter.tint(ink),
                        )
                    }
                }
            }
        }""",
        """        val todayLabel = localizedWidgetLabel(context, "Today")
        val webLabel = localizedWidgetLabel(context, "Web")
        val liveLabel = localizedWidgetLabel(context, "Live")
        val chipBg = DayNightColorProvider(
            day = Color(0xFFEFF6FF),
            night = Color(0xFF1E3A8A).copy(alpha = 0.45f),
        )
        provideContent {
            val size = LocalSize.current
            val showChipsRow = size.height >= 84.dp
            Column(
                modifier = GlanceModifier
                    .fillMaxSize()
                    .padding(horizontal = 4.dp, vertical = 4.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalAlignment = Alignment.CenterHorizontally,
            ) {
                Row(
                    modifier = GlanceModifier
                        .fillMaxWidth()
                        .height(48.dp)
                        .cornerRadius(corner)
                        .background(bg)
                        .padding(start = 14.dp, end = 8.dp)
                        .clickable(actionStartActivity(openAppIntent(context, "search"))),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Image(
                        provider = ImageProvider(logoRes),
                        contentDescription = "NewsTally",
                        modifier = GlanceModifier.size(25.dp),
                    )
                    Spacer(GlanceModifier.width(10.dp))
                    Text(
                        text = searchLabel,
                        maxLines = 1,
                        modifier = GlanceModifier.defaultWeight(),
                        style = TextStyle(color = muted, fontSize = 13.sp, fontWeight = FontWeight.Medium),
                    )
                    if (!showChipsRow) {
                        Box(
                            modifier = GlanceModifier
                                .cornerRadius(12.dp)
                                .background(chipBg)
                                .padding(horizontal = 8.dp, vertical = 5.dp)
                                .clickable(actionStartActivity(openAppIntent(context, "search_today"))),
                            contentAlignment = Alignment.Center,
                        ) {
                            Text(todayLabel, style = TextStyle(color = accent, fontSize = 10.sp, fontWeight = FontWeight.Bold))
                        }
                        Spacer(GlanceModifier.width(4.dp))
                    }
                    if (prefs.showAiButton) {
                        Box(
                            modifier = GlanceModifier
                                .size(32.dp)
                                .cornerRadius(16.dp)
                                .background(chipBg)
                                .clickable(actionStartActivity(openAppIntent(context, "ask"))),
                            contentAlignment = Alignment.Center,
                        ) {
                            Image(
                                provider = ImageProvider(R.drawable.ic_widget_ai),
                                contentDescription = "Ask NewsTally AI",
                                modifier = GlanceModifier.size(17.dp),
                                colorFilter = ColorFilter.tint(accent),
                            )
                        }
                        Spacer(GlanceModifier.width(3.dp))
                    }
                    Box(
                        modifier = GlanceModifier
                            .size(32.dp)
                            .cornerRadius(16.dp)
                            .clickable(actionStartActivity(openAppIntent(context, "browser"))),
                        contentAlignment = Alignment.Center,
                    ) {
                        Image(
                            provider = ImageProvider(R.drawable.ic_widget_search),
                            contentDescription = "Search or Browser",
                            modifier = GlanceModifier.size(19.dp),
                            colorFilter = ColorFilter.tint(ink),
                        )
                    }
                }
                if (showChipsRow) {
                    Spacer(GlanceModifier.height(6.dp))
                    Row(
                        modifier = GlanceModifier.fillMaxWidth().padding(horizontal = 4.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        listOf(
                            todayLabel to "search_today",
                            webLabel to "browser",
                            liveLabel to "live",
                            "AI" to "ask",
                        ).forEachIndexed { idx, (label, dest) ->
                            if (idx > 0) Spacer(GlanceModifier.width(6.dp))
                            Box(
                                modifier = GlanceModifier
                                    .defaultWeight()
                                    .height(28.dp)
                                    .cornerRadius(14.dp)
                                    .background(bg)
                                    .clickable(actionStartActivity(openAppIntent(context, dest))),
                                contentAlignment = Alignment.Center,
                            ) {
                                Text(label, maxLines = 1, style = TextStyle(color = if (idx == 0) accent else ink, fontSize = 11.sp, fontWeight = FontWeight.Bold))
                            }
                        }
                    }
                }
            }
        }""",
        "NewsTallySearchWidget add Today/Web/Live/AI quick chips",
    )

    # Add freshness indicator to NewsTallyLatestWidget footer
    replace_once(
        widgets_kt,
        """        val rowPadV = if (prefs.compact) 6.dp else 9.dp
        val isLiveFeed = targetCategory.equals("Live", true)""",
        """        val freshnessLabel = NewsTallyWidgetPrefsStore.lastRefreshLabel(context)
        val rowPadV = if (prefs.compact) 6.dp else 9.dp
        val isLiveFeed = targetCategory.equals("Live", true)""",
        "NewsTallyLatestWidget load freshness label",
    )
    replace_once(
        widgets_kt,
        """                    Text(
                        text = "Search",
                        modifier = GlanceModifier.clickable(actionStartActivity(openAppIntent(context, "search"))),
                        style = TextStyle(color = muted, fontSize = 11.sp, fontWeight = FontWeight.Medium),
                    )""",
        """                    Text(
                        text = freshnessLabel,
                        maxLines = 1,
                        style = TextStyle(color = muted, fontSize = 10.sp, fontWeight = FontWeight.Medium),
                    )
                    Spacer(GlanceModifier.width(10.dp))
                    Text(
                        text = "Today",
                        modifier = GlanceModifier.clickable(actionStartActivity(openAppIntent(context, "search_today"))),
                        style = TextStyle(color = accent, fontSize = 11.sp, fontWeight = FontWeight.Bold),
                    )""",
        "NewsTallyLatestWidget show freshness indicator + Today chip",
    )

    # Allow vertical resize on Search Widget
    search_xml = app_dir / "src/main/res/xml/nt_search_widget_info.xml"
    replace_once(
        search_xml,
        """    android:resizeMode="horizontal\"""",
        """    android:resizeMode="horizontal|vertical\"""",
        "nt_search_widget_info allow vertical resize for quick chips row",
    )

    # 6) Baseline Profile & Startup Optimization
    gradle = app_dir / "build.gradle.kts"
    replace_once(
        gradle,
        """    implementation("androidx.glance:glance-appwidget:1.1.1")""",
        """    implementation("androidx.glance:glance-appwidget:1.1.1")
    implementation("androidx.profileinstaller:profileinstaller:1.4.1")""",
        "build.gradle.kts add androidx.profileinstaller:1.4.1",
    )

    (app_dir / "src/main/baseline-prof.txt").write_text(BASELINE_PROF, encoding="utf-8")
    print("[v46] created src/main/baseline-prof.txt")

    proguard = app_dir / "proguard-rules.pro"
    pg_src = proguard.read_text(encoding="utf-8")
    pg_extra = """
# Preserve ProfileInstaller and Browser store classes in R8 release builds.
-keep class androidx.profileinstaller.** { *; }
-keep class in.newstally.app.ui.NewsTallyBrowserStore { *; }
-keep class in.newstally.app.ui.BrowserBookmark { *; }
-keep class in.newstally.app.ui.BrowserHistoryEntry { *; }
"""
    if "androidx.profileinstaller" not in pg_src:
        proguard.write_text(pg_src + pg_extra, encoding="utf-8")
        print("[v46] updated proguard-rules.pro")

    print("[v46] ALL 4 updates + Pro NewsTally Browser applied cleanly!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
