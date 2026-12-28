#!/usr/bin/env python3
"""NewsTally Android 3.00.32 smooth UX polish patch:
1. Smooth WhatsApp-style left/right HorizontalPager swipe (beyondViewportPageCount = 1, page key, instant tab indicator sync, rememberUpdatedState).
2. Instant normal page switching when clicking Bottom Navigation (scrollToPage instead of animateScrollToPage sliding through intermediate tabs).
3. Restore three-line hamburger icon (Icons.Default.Menu) on BrandHeader, NativeBrandHeader, and NTquick.
4. Keep drawer closed during side-swipe (gesturesEnabled = drawerOpenOrOpening) while enabling tap-outside-scrim & swipe-to-close once open.
5. Eliminate scroll/swipe lag by memoizing storyline panels and highlighted search snippets, and delaying Search keyboard focus until settle.
"""

from pathlib import Path
import sys


def replace_exact(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{path.name}: expected 1 match for [{label}], found {count}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def patch_app_kt(repo: Path) -> None:
    app = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app" / "ui" / "NewsTallyApp.kt"

    # 1. Add derivedStateOf & rememberUpdatedState imports
    replace_exact(
        app,
        "import androidx.compose.runtime.rememberCoroutineScope\n",
        """import androidx.compose.runtime.derivedStateOf
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.rememberUpdatedState
""",
        "runtime derivedStateOf + rememberUpdatedState imports",
    )

    # 2. Remove unused MoreVert import (we're restoring Icons.Default.Menu)
    replace_exact(
        app,
        "import androidx.compose.material.icons.filled.MoreVert\n",
        "",
        "remove MoreVert import",
    )

    # 3. Fix HorizontalPager <-> tab sync (no coroutine restart on tab change, no sliding intermediate pages)
    replace_exact(
        app,
        """    // Keep HorizontalPager and active primary tab synchronized on swipe & taps.
    LaunchedEffect(pagerState, tab) {
        snapshotFlow { pagerState.settledPage }.collect { page ->
            val target = primaryTabs.getOrNull(page) ?: return@collect
            if (tab in primaryTabs && tab != target) {
                tab = target
            }
        }
    }
    LaunchedEffect(tab) {
        val idx = primaryTabs.indexOf(tab)
        if (idx >= 0 && pagerState.currentPage != idx) {
            pagerState.scrollToPage(idx)
        }
    }""",
        """    val currentTabState by rememberUpdatedState(tab)
    val drawerOpenOrOpening by remember {
        derivedStateOf { drawerState.isOpen || drawerState.targetValue == DrawerValue.Open }
    }
    val navHighlightTab by remember {
        derivedStateOf {
            val active = currentTabState
            if (active in primaryTabs) primaryTabs.getOrNull(pagerState.currentPage) ?: active else active
        }
    }

    // Keep active primary tab synced with smooth WhatsApp-style HorizontalPager swipes
    // without recreating the collector coroutine on every tab switch.
    LaunchedEffect(pagerState) {
        snapshotFlow { pagerState.settledPage }.collect { page ->
            val target = primaryTabs.getOrNull(page) ?: return@collect
            val active = currentTabState
            if (active in primaryTabs && active != target) {
                tab = target
            }
        }
    }
    LaunchedEffect(tab) {
        val idx = primaryTabs.indexOf(tab)
        if (idx >= 0 && pagerState.currentPage != idx) {
            pagerState.scrollToPage(idx)
        }
    }""",
        "smooth pager sync + derivedStateOf",
    )

    # 4. Instant normal page switching on bottom-nav tap and drawer nav tap (no sliding across middle tabs)
    replace_exact(
        app,
        """    fun navigateTo(destination: AppTab) {
        tab = destination
        val idx = primaryTabs.indexOf(destination)
        scope.launch {
            drawerState.close()
            if (idx >= 0 && pagerState.currentPage != idx) {
                pagerState.animateScrollToPage(idx)
            }
        }
    }

    fun switchPrimary(destination: AppTab, onRetap: () -> Unit) {
        if (tab == destination) {
            onRetap()
        } else {
            tab = destination
            val idx = primaryTabs.indexOf(destination)
            if (idx >= 0) {
                scope.launch { pagerState.animateScrollToPage(idx) }
            }
        }
    }""",
        """    fun navigateTo(destination: AppTab) {
        tab = destination
        val idx = primaryTabs.indexOf(destination)
        scope.launch {
            if (idx >= 0 && pagerState.currentPage != idx) {
                pagerState.scrollToPage(idx)
            }
            drawerState.close()
        }
    }

    fun switchPrimary(destination: AppTab, onRetap: () -> Unit) {
        if (tab == destination) {
            onRetap()
        } else {
            tab = destination
            val idx = primaryTabs.indexOf(destination)
            if (idx >= 0 && pagerState.currentPage != idx) {
                scope.launch { pagerState.scrollToPage(idx) }
            }
        }
    }""",
        "instant scrollToPage on bottom-nav clicks",
    )

    # 5. BackHandler & ModalNavigationDrawer:
    #    - Never open drawer via side-swipe when closed (gesturesEnabled = drawerOpenOrOpening)
    #    - Once open, tapping ANYWHERE outside on the dimmed scrim closes it (plus X button & Back!)
    replace_exact(
        app,
        """    BackHandler(enabled = drawerState.isOpen || tab == AppTab.ARTICLE || isProfileSubpage) {
        when {
            drawerState.isOpen -> scope.launch { drawerState.close() }""",
        """    BackHandler(enabled = drawerOpenOrOpening || tab == AppTab.ARTICLE || isProfileSubpage) {
        when {
            drawerOpenOrOpening -> scope.launch { drawerState.close() }""",
        "BackHandler uses drawerOpenOrOpening",
    )
    replace_exact(
        app,
        """    ModalNavigationDrawer(
        drawerState = drawerState,
        gesturesEnabled = false,
        drawerContent = {""",
        """    ModalNavigationDrawer(
        drawerState = drawerState,
        gesturesEnabled = drawerOpenOrOpening,
        scrimColor = Color.Black.copy(alpha = 0.58f),
        drawerContent = {""",
        "ModalNavigationDrawer tap-outside-to-close + no closed edge-swipe",
    )

    # 6. HorizontalPager: smooth WhatsApp-style preloading (beyondViewportPageCount = 1) + stable page keys
    replace_exact(
        app,
        """                        HorizontalPager(
                            state = pagerState,
                            userScrollEnabled = drawerState.isClosed,
                            beyondViewportPageCount = 0,
                            modifier = Modifier.fillMaxSize(),
                        ) { page ->""",
        """                        HorizontalPager(
                            state = pagerState,
                            userScrollEnabled = !drawerOpenOrOpening,
                            beyondViewportPageCount = 1,
                            key = { page -> primaryTabs[page].name },
                            modifier = Modifier.fillMaxSize(),
                        ) { page ->""",
        "HorizontalPager smooth config",
    )

    # 7. Instant bottom-nav highlight tracking during swipe
    replace_exact(
        app,
        """                        CompactBottomNavigation(
                            modifier = Modifier.align(Alignment.BottomCenter),
                            tab = tab,
                            userPhotoUrl = userPhotoUrl,""",
        """                        CompactBottomNavigation(
                            modifier = Modifier.align(Alignment.BottomCenter),
                            tab = navHighlightTab,
                            userPhotoUrl = userPhotoUrl,""",
        "bottom nav instant highlight during swipe",
    )

    # 8. Restore three-line hamburger icon (Icons.Default.Menu) in BrandHeader
    replace_exact(
        app,
        '                Icon(Icons.Default.MoreVert, contentDescription = null, modifier = Modifier.size(23.dp), tint = MaterialTheme.colorScheme.onSurface)',
        '                Icon(Icons.Default.Menu, contentDescription = null, modifier = Modifier.size(23.dp), tint = MaterialTheme.colorScheme.onSurface)',
        "BrandHeader restore 3-line Menu icon",
    )

    # 9. Memoize highlighted snippet in GoogleResultCard to avoid per-frame regex during scrolling
    replace_exact(
        app,
        """                    if (snippetText.isNotBlank()) {
                        Spacer(Modifier.height(5.dp))
                        Text(
                            text = buildHighlightedSnippet(snippetText, query, highlightColor),""",
        """                    if (snippetText.isNotBlank()) {
                        val highlightedSnippet = remember(snippetText, query, highlightColor) {
                            buildHighlightedSnippet(snippetText, query, highlightColor)
                        }
                        Spacer(Modifier.height(5.dp))
                        Text(
                            text = highlightedSnippet,""",
        "memoize GoogleResultCard snippet",
    )

    # 10. SearchScreen: smoothly wait a frame before raising keyboard & hide when leaving Search
    replace_exact(
        app,
        """    LaunchedEffect(isActive) {
        if (isActive && submittedQuery.isBlank()) {
            searchFocusRequester.requestFocus()
            keyboard?.show()
        }
    }""",
        """    LaunchedEffect(isActive) {
        if (isActive && submittedQuery.isBlank()) {
            delay(140L)
            searchFocusRequester.requestFocus()
            keyboard?.show()
        } else if (!isActive) {
            keyboard?.hide()
        }
    }""",
        "SearchScreen smooth focus + hide on leave",
    )

    # 11. Memoize storyline panels in SearchScreen & LiveScreen (zero recompute during scroll)
    replace_exact(
        app,
        """    val relatedSearches = remember(articles, submittedQuery) {""",
        """    val searchPanels = remember(visibleArticles) {
        NativeForYouIntelligence.buildStorylinePanels(visibleArticles, limit = 1)
    }
    val relatedSearches = remember(articles, submittedQuery) {""",
        "remember searchPanels above LazyColumn",
    )
    replace_exact(
        app,
        """                        val searchPanels = NativeForYouIntelligence.buildStorylinePanels(visibleArticles, limit = 1)
                        if (searchPanels.isNotEmpty()) {""",
        """                        if (searchPanels.isNotEmpty()) {""",
        "reuse memoized searchPanels",
    )

    replace_exact(
        app,
        """    val listState = rememberLazyListState()
    LaunchedEffect(scrollToTopTick) {
        if (scrollToTopTick > 0) runCatching { listState.animateScrollToItem(0) }
    }""",
        """    val listState = rememberLazyListState()
    val livePanels = remember(articles) {
        NativeForYouIntelligence.buildStorylinePanels(articles, limit = 2)
    }
    LaunchedEffect(scrollToTopTick) {
        if (scrollToTopTick > 0) runCatching { listState.animateScrollToItem(0) }
    }""",
        "remember livePanels above LazyColumn",
    )
    replace_exact(
        app,
        """                val livePanels = NativeForYouIntelligence.buildStorylinePanels(articles, limit = 2)
                if (livePanels.isNotEmpty()) {""",
        """                if (livePanels.isNotEmpty()) {""",
        "reuse memoized livePanels",
    )

    print("Patched NewsTallyApp.kt -> WhatsApp-smooth pager, instant bottom-nav click, tap-outside drawer close, 3-line hamburger, zero-lag memoization")


def patch_discovery_kt(repo: Path) -> None:
    disc = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app" / "ui" / "NativeDiscoveryScreens.kt"
    replace_exact(
        disc,
        "import androidx.compose.material.icons.filled.MoreVert\n",
        "import androidx.compose.material.icons.filled.Menu\n",
        "NativeDiscoveryScreens restore Menu import",
    )
    replace_exact(
        disc,
        """                    Icons.Default.MoreVert,
                    contentDescription = "Open menu",""",
        """                    Icons.Default.Menu,
                    contentDescription = "Open navigation menu",""",
        "NTquick restore 3-line Menu icon",
    )
    replace_exact(
        disc,
        '                    Icon(Icons.Default.MoreVert, contentDescription = "Open menu", modifier = Modifier.size(22.dp), tint = MaterialTheme.colorScheme.onSurface)',
        '                    Icon(Icons.Default.Menu, contentDescription = "Open navigation menu", modifier = Modifier.size(22.dp), tint = MaterialTheme.colorScheme.onSurface)',
        "NativeBrandHeader restore 3-line Menu icon",
    )
    print("Patched NativeDiscoveryScreens.kt -> restored 3-line hamburger icon")


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_smooth_pager_drawer.py <private-repo-root>")
    repo = Path(sys.argv[1]).resolve()
    patch_app_kt(repo)
    patch_discovery_kt(repo)
    print("ALL smooth-pager-drawer patches applied successfully.")


if __name__ == "__main__":
    main()
