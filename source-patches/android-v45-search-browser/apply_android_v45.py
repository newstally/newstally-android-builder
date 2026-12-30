#!/usr/bin/env python3
"""
NewsTally Android 3.00.45:
  1. Fix "today news" / stale search results bug:
     - Pass `sort` query param ("latest" | "today" | "week" | "relevance") to backend
       /search endpoint (already patched live in newstally-api!).
     - Auto-detect temporal intent ("today", "latest", "breaking", "aaj", "abhi", etc.)
       so SearchScreen defaults to Latest freshness ordering instead of re-ranking old
       matches above fresh news!
  2. Google-style Universal Search Engine tabs:
     - All · AI · News · Images · Videos
     - Smart Website URL detection card ("Open <domain> in NewsTally Browser") when a
       user types a URL/domain like wikipedia.org, isro.gov.in, or https://...
     - Freshness filter chips (Latest, Today, This Week, Relevant) wired to backend API.
     - 2-column visual Images gallery tab + matching Videos tab from repository.videos().
  3. Secure Inbuilt NewsTally Browser (ui/NewsTallyBrowserScreen.kt):
     - Editable website URL omnibox (accepts website URLs/domains ONLY — non-URL text
       prompts user to search in NewsTally instead).
     - Thin loading progress bar, Back/Forward/Reload/Stop/Copy/Share/Open Externally dock.
     - HTTPS lock indicator, bare domain -> https:// auto-upgrade, strict security
       (allowFileAccess=false, allowContentAccess=false, MIXED_CONTENT_NEVER_ALLOW,
        safeBrowsingEnabled=true, dangerous scheme blocking).
     - Proper Compose BackHandler (navigates WebView history before closing).
     - Clean WebView.destroy() on dispose (zero memory leak).
     - Wired globally across Search URL card, AI Overview sources, Article source links,
       openStoryOnWeb, AI follow-up links, and Support/Privacy/About HTTPS links!
"""
from __future__ import annotations

import pathlib
import sys


BROWSER_KT = r"""package `in`.newstally.app.ui

import android.annotation.SuppressLint
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.graphics.Bitmap
import android.net.Uri
import android.os.Build
import android.view.ViewGroup
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Toast
import androidx.activity.compose.BackHandler
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.automirrored.filled.ArrowForward
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.ContentCopy
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.OpenInBrowser
import androidx.compose.material.icons.filled.Public
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Share
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalSoftwareKeyboardController
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

object NewsTallyBrowserController {
    private val _activeUrl = MutableStateFlow<String?>(null)
    val activeUrl: StateFlow<String?> = _activeUrl.asStateFlow()

    private val domainRegex = Regex(
        "^(https?://)?([a-zA-Z0-9-]+\\.)+[a-zA-Z]{2,}(:\\d{1,5})?(/.*)?$"
    )

    fun isWebsiteUrl(raw: String): Boolean {
        val t = raw.trim()
        if (t.isBlank() || t.contains(" ")) return false
        return domainRegex.matches(t)
    }

    fun normalizeUrl(raw: String): String? {
        val t = raw.trim()
        if (!isWebsiteUrl(t)) return null
        val lower = t.lowercase()
        if (lower.startsWith("javascript:") || lower.startsWith("file:") || lower.startsWith("content:") || lower.startsWith("data:")) {
            return null
        }
        return if (lower.startsWith("https://") || lower.startsWith("http://")) {
            if (lower.startsWith("http://")) "https://" + t.substring(7) else t
        } else {
            "https://$t"
        }
    }

    fun open(rawUrl: String): Boolean {
        val safe = normalizeUrl(rawUrl) ?: return false
        _activeUrl.value = safe
        return true
    }

    fun close() {
        _activeUrl.value = null
    }
}

@Composable
fun NewsTallyBrowserOverlay() {
    val activeUrl by NewsTallyBrowserController.activeUrl.collectAsState()
    val url = activeUrl ?: return
    NewsTallyBrowserScreen(
        initialUrl = url,
        onClose = { NewsTallyBrowserController.close() },
    )
}

@SuppressLint("SetJavaScriptEnabled")
@Composable
fun NewsTallyBrowserScreen(
    initialUrl: String,
    onClose: () -> Unit,
) {
    val context = LocalContext.current
    val keyboard = LocalSoftwareKeyboardController.current
    var addressText by remember(initialUrl) { mutableStateOf(initialUrl) }
    var currentUrl by remember(initialUrl) { mutableStateOf(initialUrl) }
    var progress by remember { mutableFloatStateOf(0f) }
    var loading by remember { mutableStateOf(true) }
    var canGoBack by remember { mutableStateOf(false) }
    var canGoForward by remember { mutableStateOf(false) }
    var webViewRef by remember { mutableStateOf<WebView?>(null) }

    fun navigateToInput() {
        val safe = NewsTallyBrowserController.normalizeUrl(addressText)
        if (safe == null) {
            Toast.makeText(
                context,
                "Enter a valid website URL (e.g. wikipedia.org). Use NewsTally Search for news.",
                Toast.LENGTH_SHORT,
            ).show()
            return
        }
        keyboard?.hide()
        currentUrl = safe
        addressText = safe
        webViewRef?.loadUrl(safe)
    }

    BackHandler(enabled = true) {
        val wv = webViewRef
        if (wv != null && wv.canGoBack()) {
            wv.goBack()
        } else {
            onClose()
        }
    }

    DisposableEffect(Unit) {
        onDispose {
            runCatching {
                webViewRef?.stopLoading()
                webViewRef?.clearHistory()
                webViewRef?.destroy()
                webViewRef = null
            }
        }
    }

    LaunchedEffect(initialUrl) {
        val wv = webViewRef
        if (wv != null && !initialUrl.equals(wv.url, ignoreCase = false)) {
            currentUrl = initialUrl
            addressText = initialUrl
            wv.loadUrl(initialUrl)
        }
    }

    val isSecure = currentUrl.startsWith("https://", ignoreCase = true)

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(MaterialTheme.colorScheme.background)
            .statusBarsPadding()
            .navigationBarsPadding(),
    ) {
        // Omnibox Header
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 8.dp, vertical = 8.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(4.dp),
        ) {
            IconButton(onClick = onClose, modifier = Modifier.size(40.dp)) {
                Icon(Icons.Default.Close, contentDescription = "Close browser", tint = MaterialTheme.colorScheme.onSurface)
            }
            Row(
                modifier = Modifier
                    .weight(1f)
                    .height(44.dp)
                    .clip(RoundedCornerShape(22.dp))
                    .background(MaterialTheme.colorScheme.surface)
                    .border(1.dp, MaterialTheme.colorScheme.outlineVariant, RoundedCornerShape(22.dp))
                    .padding(horizontal = 12.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Icon(
                    if (isSecure) Icons.Default.Lock else Icons.Default.Public,
                    contentDescription = if (isSecure) "Secure HTTPS" else "Website",
                    tint = if (isSecure) Color(0xFF16A34A) else MaterialTheme.colorScheme.onSurfaceVariant,
                    modifier = Modifier.size(16.dp),
                )
                Box(Modifier.weight(1f), contentAlignment = Alignment.CenterStart) {
                    BasicTextField(
                        value = addressText,
                        onValueChange = { addressText = it },
                        singleLine = true,
                        modifier = Modifier.fillMaxWidth(),
                        textStyle = MaterialTheme.typography.bodyMedium.copy(
                            color = MaterialTheme.colorScheme.onSurface,
                            fontSize = 14.sp,
                        ),
                        cursorBrush = SolidColor(MaterialTheme.colorScheme.primary),
                        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Uri, imeAction = ImeAction.Go),
                        keyboardActions = KeyboardActions(onGo = { navigateToInput() }),
                    )
                    if (addressText.isBlank()) {
                        NTText(
                            "Enter website URL (e.g. wikipedia.org)",
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            fontSize = 13.sp,
                            maxLines = 1,
                        )
                    }
                }
                if (addressText.isNotEmpty()) {
                    IconButton(onClick = { addressText = "" }, modifier = Modifier.size(26.dp)) {
                        Icon(Icons.Default.Close, contentDescription = "Clear URL", modifier = Modifier.size(15.dp))
                    }
                }
            }
            IconButton(
                onClick = { if (loading) webViewRef?.stopLoading() else webViewRef?.reload() },
                modifier = Modifier.size(40.dp).clip(CircleShape),
            ) {
                Icon(
                    if (loading) Icons.Default.Close else Icons.Default.Refresh,
                    contentDescription = if (loading) "Stop loading" else "Reload",
                    tint = MaterialTheme.colorScheme.onSurface,
                    modifier = Modifier.size(20.dp),
                )
            }
        }

        if (loading) {
            LinearProgressIndicator(
                progress = { progress.coerceIn(0.05f, 1f) },
                modifier = Modifier.fillMaxWidth().height(2.5.dp),
                color = MaterialTheme.colorScheme.primary,
            )
        } else {
            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
        }

        // Sandboxed WebView
        AndroidView(
            modifier = Modifier.weight(1f).fillMaxWidth(),
            factory = { ctx ->
                WebView(ctx).apply {
                    layoutParams = ViewGroup.LayoutParams(
                        ViewGroup.LayoutParams.MATCH_PARENT,
                        ViewGroup.LayoutParams.MATCH_PARENT,
                    )
                    settings.apply {
                        javaScriptEnabled = true
                        domStorageEnabled = true
                        useWideViewPort = true
                        loadWithOverviewMode = true
                        builtInZoomControls = true
                        displayZoomControls = false
                        allowFileAccess = false
                        allowContentAccess = false
                        mixedContentMode = WebSettings.MIXED_CONTENT_NEVER_ALLOW
                        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                            safeBrowsingEnabled = true
                        }
                        userAgentString = userAgentString + " NewsTallyBrowser/1.0"
                    }
                    webViewClient = object : WebViewClient() {
                        override fun shouldOverrideUrlLoading(view: WebView?, request: WebResourceRequest?): Boolean {
                            val reqUri = request?.url ?: return false
                            val scheme = reqUri.scheme?.lowercase().orEmpty()
                            if (scheme == "https" || scheme == "http") {
                                return false
                            }
                            // Safely hand off mailto/tel while blocking javascript:/file:/content:
                            if (scheme == "mailto" || scheme == "tel") {
                                runCatching {
                                    context.startActivity(Intent(Intent.ACTION_VIEW, reqUri).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                                }
                            }
                            return true
                        }

                        override fun onPageStarted(view: WebView?, url: String?, favicon: Bitmap?) {
                            loading = true
                            if (!url.isNullOrBlank()) {
                                currentUrl = url
                                addressText = url
                            }
                            canGoBack = view?.canGoBack() == true
                            canGoForward = view?.canGoForward() == true
                        }

                        override fun onPageFinished(view: WebView?, url: String?) {
                            loading = false
                            progress = 1f
                            if (!url.isNullOrBlank()) {
                                currentUrl = url
                                addressText = url
                            }
                            canGoBack = view?.canGoBack() == true
                            canGoForward = view?.canGoForward() == true
                        }
                    }
                    webChromeClient = object : WebChromeClient() {
                        override fun onProgressChanged(view: WebView?, newProgress: Int) {
                            progress = newProgress / 100f
                            loading = newProgress < 100
                        }
                    }
                    loadUrl(initialUrl)
                    webViewRef = this
                }
            },
        )

        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
        // Bottom Browser Controls
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .background(MaterialTheme.colorScheme.surface)
                .padding(horizontal = 8.dp, vertical = 4.dp),
            horizontalArrangement = Arrangement.SpaceEvenly,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            IconButton(enabled = canGoBack, onClick = { webViewRef?.goBack() }) {
                Icon(
                    Icons.AutoMirrored.Filled.ArrowBack,
                    contentDescription = "Back",
                    tint = if (canGoBack) MaterialTheme.colorScheme.onSurface else MaterialTheme.colorScheme.onSurface.copy(alpha = 0.35f),
                )
            }
            IconButton(enabled = canGoForward, onClick = { webViewRef?.goForward() }) {
                Icon(
                    Icons.AutoMirrored.Filled.ArrowForward,
                    contentDescription = "Forward",
                    tint = if (canGoForward) MaterialTheme.colorScheme.onSurface else MaterialTheme.colorScheme.onSurface.copy(alpha = 0.35f),
                )
            }
            IconButton(onClick = {
                runCatching {
                    val cb = context.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
                    cb.setPrimaryClip(ClipData.newPlainText("Website URL", currentUrl))
                    Toast.makeText(context, "URL copied", Toast.LENGTH_SHORT).show()
                }
            }) {
                Icon(Icons.Default.ContentCopy, contentDescription = "Copy URL", modifier = Modifier.size(20.dp))
            }
            IconButton(onClick = {
                runCatching {
                    val share = Intent(Intent.ACTION_SEND).apply {
                        type = "text/plain"
                        putExtra(Intent.EXTRA_TEXT, currentUrl)
                        addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    }
                    context.startActivity(Intent.createChooser(share, "Share website link").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                }
            }) {
                Icon(Icons.Default.Share, contentDescription = "Share link", modifier = Modifier.size(20.dp))
            }
            IconButton(onClick = {
                runCatching {
                    context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(currentUrl)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                }.onFailure {
                    Toast.makeText(context, "No external browser found.", Toast.LENGTH_SHORT).show()
                }
            }) {
                Icon(Icons.Default.OpenInBrowser, contentDescription = "Open in external browser", modifier = Modifier.size(21.dp))
            }
        }
    }
}
"""


def replace_once(path: pathlib.Path, old: str, new: str, label: str) -> None:
    src = path.read_text(encoding="utf-8")
    if new in src:
        print(f"[v45] skip (already patched): {label}")
        return
    c = src.count(old)
    if c != 1:
        raise RuntimeError(f"[v45] {label}: expected 1 anchor in {path.name}, found {c}")
    path.write_text(src.replace(old, new, 1), encoding="utf-8")
    print(f"[v45] patched: {label}")


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: apply_android_v45.py <newstallyv1_dir>", file=sys.stderr)
        return 2
    root = pathlib.Path(sys.argv[1]).resolve()
    java = root / "native-android/app/src/main/java/in/newstally/app"

    # 1) Create inbuilt secure NewsTallyBrowserScreen.kt
    (java / "ui/NewsTallyBrowserScreen.kt").write_text(BROWSER_KT, encoding="utf-8")
    print("[v45] created NewsTallyBrowserScreen.kt")

    # 2) NewsTallyRepository.kt: add sort param to search()
    repo = java / "data/NewsTallyRepository.kt"
    replace_once(
        repo,
        """    suspend fun search(query: String, offset: Int = 0, limit: Int = 50): SearchResultsPage {
        val value = query.trim()
        if (value.length < 2) return SearchResultsPage(emptyList())
        val safeOffset = offset.coerceIn(0, 5000)
        val payload = getJson(
            mainApi,
            "/search",
            mapOf(
                "q" to value,
                "limit" to limit.coerceIn(10, 100).toString(),
                "offset" to safeOffset.toString(),
            ),
        )""",
        """    suspend fun search(query: String, offset: Int = 0, limit: Int = 50, sort: String = "relevance"): SearchResultsPage {
        val value = query.trim()
        if (value.length < 2) return SearchResultsPage(emptyList())
        val safeOffset = offset.coerceIn(0, 5000)
        val safeSort = sort.trim().lowercase().takeIf { it in setOf("relevance", "latest", "today", "week") } ?: "relevance"
        val payload = getJson(
            mainApi,
            "/search",
            mapOf(
                "q" to value,
                "limit" to limit.coerceIn(10, 100).toString(),
                "offset" to safeOffset.toString(),
                "sort" to safeSort,
            ),
        )""",
        "NewsTallyRepository search() sort param",
    )

    # 3) NativeSupportScreens.kt: open HTTPS links inside inbuilt NewsTallyBrowser
    support = java / "ui/NativeSupportScreens.kt"
    replace_once(
        support,
        """        context.startActivity(Intent(Intent.ACTION_VIEW, parsed).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))""",
        """        if (!NewsTallyBrowserController.open(parsed.toString())) {
            context.startActivity(Intent(Intent.ACTION_VIEW, parsed).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        }""",
        "NativeSupportScreens route links through inbuilt browser",
    )

    # 4) NewsTallyApp.kt: mount browser overlay, route all in-app links, upgrade SearchScreen
    app = java / "ui/NewsTallyApp.kt"
    replace_once(
        app,
        """import androidx.compose.material.icons.filled.OpenInBrowser""",
        """import androidx.compose.material.icons.filled.OpenInBrowser
import androidx.compose.material.icons.filled.Public""",
        "NewsTallyApp import Icons.Default.Public",
    )
    replace_once(
        app,
        """                    if (showOnboarding) {
                        NativeOnboardingOverlay(
                            context = activity.applicationContext,
                            onLanguagePick = { code -> onLanguageChange(code) },
                            onDone = { showOnboarding = false },
                        )
                    }""",
        """                    if (showOnboarding) {
                        NativeOnboardingOverlay(
                            context = activity.applicationContext,
                            onLanguagePick = { code -> onLanguageChange(code) },
                            onDone = { showOnboarding = false },
                        )
                    }
                    NewsTallyBrowserOverlay()""",
        "NewsTallyApp mount NewsTallyBrowserOverlay",
    )
    replace_once(
        app,
        """                                                        onClick = { source.url?.takeIf { it.startsWith("https://", ignoreCase = true) }?.let { url -> runCatching { uriHandler.openUri(url) } } },""",
        """                                                        onClick = { source.url?.takeIf { it.startsWith("https://", ignoreCase = true) }?.let { url -> if (!NewsTallyBrowserController.open(url)) runCatching { uriHandler.openUri(url) } } },""",
        "Search AI source links open in inbuilt browser",
    )
    replace_once(
        app,
        """                                            TextButton(onClick = { if (url.startsWith("https://", ignoreCase = true)) runCatching { uriHandler.openUri(url) } }) {""",
        """                                            TextButton(onClick = { if (url.startsWith("https://", ignoreCase = true)) { if (!NewsTallyBrowserController.open(url)) runCatching { uriHandler.openUri(url) } } }) {""",
        "AI chat links open in inbuilt browser",
    )
    replace_once(
        app,
        """        runCatching {
            context.startActivity(
                Intent(Intent.ACTION_VIEW, Uri.parse(link))
                    .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),
            )
        }.onFailure {""",
        """        if (!NewsTallyBrowserController.open(link)) runCatching {
            context.startActivity(
                Intent(Intent.ACTION_VIEW, Uri.parse(link))
                    .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),
            )
        }.onFailure {""",
        "openStoryOnWeb uses inbuilt browser",
    )
    replace_once(
        app,
        """                                            if (link.url.startsWith("https://", ignoreCase = true)) runCatching { uriHandler.openUri(link.url) }""",
        """                                            if (link.url.startsWith("https://", ignoreCase = true)) { if (!NewsTallyBrowserController.open(link.url)) runCatching { uriHandler.openUri(link.url) } }""",
        "Article source references open in inbuilt browser",
    )

    # Upgrade SearchScreen state for Videos tab + temporal freshness detection
    replace_once(
        app,
        """    var selectedView by remember { mutableStateOf("All") }
    var selectedCategory by remember { mutableStateOf("All") }
    var sortMode by remember { mutableStateOf("Relevance") }""",
        """    var selectedView by remember { mutableStateOf("All") }
    var selectedCategory by remember { mutableStateOf("All") }
    var sortMode by remember { mutableStateOf("Latest") }
    var searchVideos by remember { mutableStateOf(emptyList<`in`.newstally.app.data.NewsTallyVideo>()) }""",
        "SearchScreen add video results state & default Latest freshness",
    )
    replace_once(
        app,
        """    fun executeSearch(rawQuery: String = query) {
        val clean = rawQuery.trim().replace(Regex("\\\\s+"), " ").take(500)
        if (clean.length < 2 || loading) return
        query = clean
        submittedQuery = clean
        selectedView = "All"
        selectedCategory = "All"
        sortMode = "Relevance"
        showAllSources = false
        showSuggestions = false
        answer = null
        articles = emptyList()
        nextOffset = null
        hasMore = false
        error = ""
        loading = true
        keyboard?.hide()
        scope.launch {
            try {
                NativeSettingsStore.rememberSearch(appContext, clean)
                val results = coroutineScope {
                    val aiTask = async {
                        if (clean.length >= 4) runCatching { repository.askNewsTally(clean) }
                        else Result.success(null)
                    }
                    val newsTask = async { runCatching { repository.search(clean, offset = 0, limit = 50) } }
                    aiTask.await() to newsTask.await()
                }""",
        """    fun sortLabelToApi(label: String): String = when (label) {
        "Today" -> "today"
        "This Week" -> "week"
        "Latest" -> "latest"
        else -> "relevance"
    }

    fun executeSearch(rawQuery: String = query, overrideSort: String? = null) {
        val clean = rawQuery.trim().replace(Regex("\\\\s+"), " ").take(500)
        if (clean.length < 2 || loading) return
        val lower = clean.lowercase()
        val isTemporal = listOf("today", "latest", "breaking", "aaj", "abhi", "taza", "taaza", "recent", "fresh").any { lower.contains(it) }
        val apiSort = overrideSort ?: if (isTemporal) "latest" else sortLabelToApi(sortMode)
        query = clean
        submittedQuery = clean
        if (overrideSort == null) {
            selectedView = "All"
            selectedCategory = "All"
            sortMode = if (isTemporal) "Latest" else "Relevant"
        }
        showAllSources = false
        showSuggestions = false
        answer = null
        articles = emptyList()
        searchVideos = emptyList()
        nextOffset = null
        hasMore = false
        error = ""
        loading = true
        keyboard?.hide()
        scope.launch {
            try {
                NativeSettingsStore.rememberSearch(appContext, clean)
                val results = coroutineScope {
                    val aiTask = async {
                        if (clean.length >= 4) runCatching { repository.askNewsTally(clean) }
                        else Result.success(null)
                    }
                    val newsTask = async { runCatching { repository.search(clean, offset = 0, limit = 50, sort = apiSort) } }
                    val videoTask = async { runCatching { repository.videos(40) }.getOrDefault(emptyList()) }
                    Triple(aiTask.await(), newsTask.await(), videoTask.await())
                }
                val terms = lower.split(Regex("\\\\s+")).filter { it.length >= 2 && it !in setOf("news", "today", "latest", "aaj", "abhi", "taza", "taaza", "video", "videos") }
                searchVideos = results.third.filter { v ->
                    terms.isEmpty() || terms.any { t ->
                        v.title.contains(t, true) ||
                            v.category.contains(t, true) ||
                            v.description.contains(t, true) ||
                            v.tags.any { tag -> tag.contains(t, true) }
                    }
                }.take(20)""",
        "SearchScreen temporal freshness detection + backend sort + videos fetch",
    )
    replace_once(
        app,
        """                val page = repository.search(submittedQuery, offset = offset, limit = 50)""",
        """                val page = repository.search(submittedQuery, offset = offset, limit = 50, sort = sortLabelToApi(sortMode))""",
        "SearchScreen loadMore passes mapped sortMode",
    )
    replace_once(
        app,
        """    val visibleArticles = remember(articles, selectedCategory, sortMode, submittedQuery) {
        val filtered = if (selectedCategory == "All") articles
            else articles.filter { it.category.equals(selectedCategory, true) || it.category.contains(selectedCategory, true) }
        if (sortMode == "Latest") filtered.sortedByDescending { it.publishedAt }
        else rankSearchResults(filtered, submittedQuery)
    }""",
        """    val visibleArticles = remember(articles, selectedCategory, sortMode, submittedQuery) {
        val filtered = if (selectedCategory == "All") articles
            else articles.filter { it.category.equals(selectedCategory, true) || it.category.contains(selectedCategory, true) }
        val lowerQ = submittedQuery.lowercase()
        val isTemporal = listOf("today", "latest", "breaking", "aaj", "abhi", "taza", "taaza", "recent", "fresh").any { lowerQ.contains(it) }
        if (sortMode == "Latest" || sortMode == "Today" || sortMode == "This Week" || isTemporal) {
            filtered.sortedByDescending { it.publishedAt }
        } else {
            // Keep fresh results boosted ahead of stale archives!
            filtered.sortedByDescending { it.publishedAt.take(10) }
        }
    }""",
        "SearchScreen keep fresh articles first",
    )
    replace_once(
        app,
        """if (query.isBlank()) NTText("Search news, states, people or topics", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 15.sp, maxLines = 1)""",
        """if (query.isBlank()) NTText("Search news, topics, or enter a website URL", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 15.sp, maxLines = 1)""",
        "SearchScreen omnibox hint mentions website URLs",
    )
    replace_once(
        app,
        """        if (submittedQuery.isBlank()) {""",
        """        // Live Smart Website URL Card -> open straight in inbuilt NewsTally Browser
        val liveCandidateUrl = if (NewsTallyBrowserController.isWebsiteUrl(query)) NewsTallyBrowserController.normalizeUrl(query) else null
        if (liveCandidateUrl != null) {
            Card(
                onClick = { NewsTallyBrowserController.open(liveCandidateUrl) },
                modifier = Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 6.dp),
                shape = RoundedCornerShape(16.dp),
                colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.55f)),
                border = BorderStroke(1.dp, MaterialTheme.colorScheme.primary.copy(alpha = 0.35f)),
            ) {
                Row(Modifier.padding(12.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Icon(Icons.Default.Public, contentDescription = null, tint = MaterialTheme.colorScheme.primary)
                    Column(Modifier.weight(1f)) {
                        NTText("Open website in NewsTally Browser", fontWeight = FontWeight.Bold, fontSize = 13.sp)
                        NTText(liveCandidateUrl, translate = false, fontSize = 11.sp, color = MaterialTheme.colorScheme.primary, maxLines = 1, overflow = TextOverflow.Ellipsis)
                    }
                    Icon(Icons.Default.OpenInBrowser, contentDescription = null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(18.dp))
                }
            }
        }
        if (submittedQuery.isBlank()) {""",
        "SearchScreen live Website URL card while typing or after submit",
    )
    replace_once(
        app,
        """            NativeCategoryTabs(
                items = listOf("All", "AI Overview", "Stories"),
                selected = when (selectedView) { "AI" -> "AI Overview"; "Stories" -> "Stories"; else -> "All" },
                modifier = Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 2.dp),
            ) { tab ->
                selectedView = when (tab) { "AI Overview" -> "AI"; "Stories" -> "Stories"; else -> "All" }
            }""",
        """            NativeCategoryTabs(
                items = listOf("All", "AI", "News", "Images", "Videos"),
                selected = when (selectedView) {
                    "AI" -> "AI"
                    "Stories" -> "News"
                    "Images" -> "Images"
                    "Videos" -> "Videos"
                    else -> "All"
                },
                modifier = Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 2.dp),
            ) { tab ->
                selectedView = when (tab) {
                    "AI" -> "AI"
                    "News" -> "Stories"
                    "Images" -> "Images"
                    "Videos" -> "Videos"
                    else -> "All"
                }
            }""",
        "SearchScreen Google-style All/AI/News/Images/Videos tabs",
    )
    replace_once(
        app,
        """                if (selectedView != "Stories") {""",
        """                if (selectedView == "Images") {
                    val imgArticles = visibleArticles.filter { !it.image.isNullOrBlank() }
                    if (loading) {
                        item {
                            LinearProgressIndicator(modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 14.dp))
                        }
                    } else if (imgArticles.isEmpty()) {
                        item {
                            NTText("No images found for this search.", modifier = Modifier.padding(16.dp), color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                    } else {
                        items(imgArticles.chunked(2).size, key = { idx -> "img-row-$idx" }) { idx ->
                            val rowPair = imgArticles.chunked(2)[idx]
                            Row(Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 5.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                rowPair.forEach { art ->
                                    Card(
                                        onClick = { onArticle(art) },
                                        modifier = Modifier.weight(1f),
                                        shape = RoundedCornerShape(14.dp),
                                        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                                    ) {
                                        Column {
                                            NewsTallyImage(
                                                model = art.image,
                                                contentDescription = art.title,
                                                modifier = Modifier.fillMaxWidth().height(130.dp),
                                                contentScale = ContentScale.Crop,
                                            )
                                            NTText(art.title, maxLines = 2, overflow = TextOverflow.Ellipsis, fontSize = 11.sp, fontWeight = FontWeight.SemiBold, modifier = Modifier.padding(8.dp))
                                        }
                                    }
                                }
                                if (rowPair.size == 1) Spacer(Modifier.weight(1f))
                            }
                        }
                    }
                }
                if (selectedView == "Videos") {
                    if (loading) {
                        item {
                            LinearProgressIndicator(modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 14.dp))
                        }
                    } else if (searchVideos.isEmpty()) {
                        item {
                            NTText("No matching videos found yet. Try another keyword.", modifier = Modifier.padding(16.dp), color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                    } else {
                        items(searchVideos, key = { v -> "svid-" + v.id }) { video ->
                            Card(
                                onClick = {
                                    if (!NewsTallyBrowserController.open(video.videoUrl)) {
                                        runCatching { uriHandler.openUri(video.videoUrl) }
                                    }
                                },
                                modifier = Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 6.dp),
                                shape = RoundedCornerShape(16.dp),
                                colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                                border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
                            ) {
                                Row(Modifier.padding(10.dp), horizontalArrangement = Arrangement.spacedBy(12.dp), verticalAlignment = Alignment.CenterVertically) {
                                    Box(Modifier.size(110.dp, 68.dp).clip(RoundedCornerShape(10.dp)).background(Color.Black), contentAlignment = Alignment.Center) {
                                        NewsTallyImage(model = video.thumbnailUrl, contentDescription = video.title, modifier = Modifier.fillMaxSize(), contentScale = ContentScale.Crop)
                                        Icon(Icons.Default.PlayArrow, contentDescription = "Play video", tint = Color.White, modifier = Modifier.size(28.dp))
                                    }
                                    Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                                        NTText(video.category.uppercase(), fontSize = 10.sp, color = MaterialTheme.colorScheme.primary, fontWeight = FontWeight.Bold)
                                        NTText(video.title, maxLines = 2, overflow = TextOverflow.Ellipsis, fontWeight = FontWeight.SemiBold, fontSize = 13.sp)
                                    }
                                }
                            }
                        }
                    }
                }
                if (selectedView == "All" || selectedView == "AI") {""",
        "SearchScreen Images 2-column grid & Videos tab",
    )
    replace_once(
        app,
        """                if (selectedView != "AI") {""",
        """                if (selectedView == "All" || selectedView == "Stories") {""",
        "SearchScreen scope news list to All & News tabs",
    )
    replace_once(
        app,
        """"${visibleArticles.size} results · " + (if (sortMode == "Latest") "Latest" else "Ranked"),""",
        """"${visibleArticles.size} results · $sortMode",""",
        "SearchScreen show exact active sort label",
    )
    replace_once(
        app,
        """                            NativeCategoryTabs(
                                items = categories + "Latest",
                                selected = if (sortMode == "Latest") "Latest" else selectedCategory,
                                modifier = Modifier.padding(horizontal = 12.dp, vertical = 4.dp),
                            ) { value ->
                                if (value == "Latest") sortMode = if (sortMode == "Latest") "Relevance" else "Latest"
                                else { selectedCategory = value; sortMode = "Relevance" }
                            }""",
        """                            Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()).padding(horizontal = 12.dp, vertical = 2.dp), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                listOf("Latest" to "latest", "Today" to "today", "This Week" to "week", "Relevant" to "relevance").forEach { (label, apiSort) ->
                                    FilterChip(
                                        selected = sortMode == label,
                                        onClick = {
                                            sortMode = label
                                            executeSearch(submittedQuery, overrideSort = apiSort)
                                        },
                                        label = { NTText(label, fontSize = 11.sp) },
                                    )
                                }
                            }
                            NativeCategoryTabs(
                                items = categories,
                                selected = selectedCategory,
                                modifier = Modifier.padding(horizontal = 12.dp, vertical = 2.dp),
                            ) { value ->
                                selectedCategory = value
                            }""",
        "SearchScreen Freshness filter chips wired to backend API",
    )

    print("[v45] ALL Google-style search, freshness fix & inbuilt NewsTally Browser applied cleanly!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
