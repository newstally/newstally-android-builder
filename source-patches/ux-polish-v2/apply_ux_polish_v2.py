#!/usr/bin/env python3
"""NewsTally Android UX Polish v2 patch:
1. Restore brand blue accents on pure OLED black dark mode (#000000 canvas, blue wordmark/accents).
2. Contextual header titles on every screen except Home (which keeps NewsTally wordmark).
3. Three-dots (MoreVert) menu trigger; disable side-swipe drawer gesture; keep ONLY non-bottom-nav important pages in drawer.
4. HorizontalPager left/right swipe across the 5 primary bottom-nav tabs.
5. Signed-in user's actual profile photo in the bottom navigation Profile tab.
6. Redesigned Live News room (single header + live badge, lead breaking card, timeline cards with thumbnails & location).
7. Google Search-inspired SearchScreen (AI Overview card + citations, Top Result card, blue link-style results, highlighted snippets, smart ranking, related pills).
"""

from pathlib import Path
import sys


def replace_exact(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{path.name}: expected 1 match for [{label}], found {count}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def replace_between(path: Path, start_marker: str, end_marker: str, replacement: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    s_idx = text.find(start_marker)
    if s_idx < 0:
        raise SystemExit(f"{path.name}: start marker not found for [{label}]")
    if text.find(start_marker, s_idx + 1) >= 0:
        raise SystemExit(f"{path.name}: start marker not unique for [{label}]")
    e_idx = text.find(end_marker, s_idx + len(start_marker))
    if e_idx < 0:
        raise SystemExit(f"{path.name}: end marker not found for [{label}]")
    path.write_text(text[:s_idx] + replacement + text[e_idx:], encoding="utf-8")


def patch_theme(repo: Path) -> None:
    ntm_theme = repo / "native-android" / "ntm-design" / "src" / "main" / "java" / "in" / "newstally" / "ntmdesign" / "NtmDesignTheme.kt"
    night_xml = repo / "native-android" / "app" / "src" / "main" / "res" / "values-night" / "themes.xml"

    replace_exact(
        ntm_theme,
        """    val DarkBrand = Color(0xFFE5E5E5)
    val DarkBrandSoft = Color(0xFF1F1F1F)""",
        """    val DarkBrand = Color(0xFF84B8FF)
    val DarkBrandSoft = Color(0xFF122742)""",
        "NtmColors dark brand blue",
    )
    replace_exact(
        ntm_theme,
        """    primary = NtmColors.DarkBrand,
    onPrimary = Color(0xFF000000),
    secondary = Color(0xFFD4D4D4),
    onSecondary = Color(0xFF000000),""",
        """    primary = NtmColors.DarkBrand,
    onPrimary = Color(0xFF04142B),
    secondary = Color(0xFF84B8FF),
    onSecondary = Color(0xFF04142B),""",
        "NtmDarkScheme brand blue accents",
    )
    replace_exact(
        ntm_theme,
        """    primaryContainer = NtmColors.DarkBrandSoft,
    onPrimaryContainer = Color(0xFFF5F5F5),
    secondaryContainer = Color(0xFF1A1A1A),""",
        """    primaryContainer = NtmColors.DarkBrandSoft,
    onPrimaryContainer = Color(0xFFDCEBFF),
    secondaryContainer = Color(0xFF161616),""",
        "NtmDarkScheme containers",
    )
    print("Patched NtmDesignTheme.kt -> pure OLED black canvas + crisp NewsTally brand blue accents")

    replace_exact(
        night_xml,
        '<item name="android:colorAccent">#FFFFFF</item>',
        '<item name="android:colorAccent">#84B8FF</item>',
        "values-night colorAccent blue",
    )
    print("Patched values-night/themes.xml -> #000000 background + #84B8FF blue accent")


def patch_app_kt(repo: Path) -> None:
    app = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app" / "ui" / "NewsTallyApp.kt"

    # 1. Add missing imports
    replace_exact(
        app,
        "import androidx.compose.foundation.rememberScrollState\n",
        """import androidx.compose.foundation.pager.HorizontalPager
import androidx.compose.foundation.pager.rememberPagerState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
""",
        "NewsTallyApp pager & scroll imports",
    )
    replace_exact(
        app,
        "import androidx.compose.material3.TextButton\n",
        """import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
""",
        "NewsTallyApp material3.Text import",
    )
    replace_exact(
        app,
        "import androidx.compose.material.icons.filled.MoreHoriz\n",
        """import androidx.compose.material.icons.filled.LocationOn
import androidx.compose.material.icons.filled.MoreHoriz
import androidx.compose.material.icons.filled.MoreVert
import androidx.compose.material.icons.filled.Schedule
import androidx.compose.material.icons.outlined.BugReport
import androidx.compose.material.icons.outlined.FormatListNumbered
import androidx.compose.material.icons.outlined.HelpOutline
import androidx.compose.material.icons.outlined.Info
import androidx.compose.material.icons.outlined.Map
import androidx.compose.material.icons.outlined.MenuBook
import androidx.compose.material.icons.outlined.Notifications
import androidx.compose.material.icons.outlined.NotificationsActive
import androidx.compose.material.icons.outlined.School
import androidx.compose.material.icons.outlined.WbSunny
import androidx.compose.material.icons.outlined.Widgets
""",
        "NewsTallyApp extra icons imports",
    )

    # 2. Replace NewsTallyShell + BrandHeader
    new_shell = r'''@Composable
private fun NewsTallyShell(
    activity: FragmentActivity,
    repository: NewsTallyRepository,
    initialFeed: NewsFeedPage?,
    initialDestination: String?,
    themeMode: String,
    languagePreference: String,
    languageCode: String,
    onLanguageChange: (String) -> Unit,
    onThemeModeChange: (String) -> Unit,
    onAppLockChange: (Boolean) -> Unit,
) {
    var tab by remember { mutableStateOf(AppTab.HOME) }
    val primaryTabs = remember { listOf(AppTab.HOME, AppTab.LIVE, AppTab.SEARCH, AppTab.SHORTS, AppTab.PROFILE) }
    val pagerState = rememberPagerState(initialPage = 0, pageCount = { primaryTabs.size })
    val darkSystemBars = when (themeMode) {
        "dark" -> true
        "light" -> false
        else -> isSystemInDarkTheme()
    }
    DisposableEffect(activity, darkSystemBars, tab) {
        val controller = WindowCompat.getInsetsController(activity.window, activity.window.decorView)
        val darkCanvas = darkSystemBars
        val systemSurface = if (darkSystemBars) "#000000" else "#F8F9FA"
        activity.window.decorView.setBackgroundColor(android.graphics.Color.parseColor(systemSurface))
        controller.isAppearanceLightStatusBars = !darkCanvas
        controller.isAppearanceLightNavigationBars = !darkCanvas
        onDispose { }
    }
    var userPhotoUrl by remember { mutableStateOf<String?>(null) }
    DisposableEffect(activity) {
        val auth = runCatching {
            val firebaseApp = NewsTallyApplication.initializeAccountServices(activity.applicationContext)
            firebaseApp?.let { FirebaseAuth.getInstance(it) }
        }.getOrNull()
        userPhotoUrl = auth?.currentUser?.photoUrl?.toString()
        val listener = FirebaseAuth.AuthStateListener { firebaseAuth ->
            userPhotoUrl = firebaseAuth.currentUser?.photoUrl?.toString()
        }
        runCatching { auth?.addAuthStateListener(listener) }
        onDispose { runCatching { auth?.removeAuthStateListener(listener) } }
    }
    var selectedArticle by remember { mutableStateOf<NewsArticle?>(null) }
    var articleOrigin by remember { mutableStateOf(AppTab.HOME) }
    var collectionMode by remember { mutableStateOf("trending") }
    var selectedWebPage by remember { mutableStateOf("https://newstally.in/about") }
    val scope = rememberCoroutineScope()
    val drawerState = androidx.compose.material3.rememberDrawerState(DrawerValue.Closed)
    var homeScrollTick by remember { mutableStateOf(0) }
    var liveScrollTick by remember { mutableStateOf(0) }
    var searchScrollTick by remember { mutableStateOf(0) }
    var shortsScrollTick by remember { mutableStateOf(0) }
    var profileScrollTick by remember { mutableStateOf(0) }

    // Keep HorizontalPager and active primary tab synchronized on swipe & taps.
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
    }

    LaunchedEffect(initialDestination) {
        val destination = initialDestination?.substringBefore("#").orEmpty()
        when {
            destination == "home" -> tab = AppTab.HOME
            destination == "ask" -> tab = AppTab.ASK
            destination == "search" -> tab = AppTab.SEARCH
            destination == "shorts" -> tab = AppTab.SHORTS
            destination == "live" -> tab = AppTab.LIVE
            destination == "profile" -> tab = AppTab.PROFILE
            destination == "notifications" -> tab = AppTab.NOTIFICATIONS
            destination.startsWith("article:") -> {
                val id = destination.substringAfter("article:").trim()
                if (id.isNotBlank()) {
                    runCatching { repository.articleDetails(id).article }.onSuccess { item ->
                        selectedArticle = item
                        articleOrigin = AppTab.HOME
                        tab = AppTab.ARTICLE
                    }
                }
            }
            destination.startsWith("live:") -> {
                val id = destination.substringAfter("live:").trim()
                if (id.isNotBlank()) {
                    runCatching { repository.articleDetails(id, isLiveNews = true).article }.onSuccess { item ->
                        selectedArticle = item
                        articleOrigin = AppTab.LIVE
                        tab = AppTab.ARTICLE
                    }
                }
            }
        }
    }

    fun navigateTo(destination: AppTab) {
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
    }

    val isProfileSubpage = tab == AppTab.NOTIFICATIONS || tab == AppTab.DAYBOOK ||
        tab == AppTab.COLLECTIONS || tab == AppTab.LIBRARY || tab == AppTab.ASK ||
        tab == AppTab.TOPICS || tab == AppTab.WIDGETS || tab == AppTab.VIDEOS ||
        tab == AppTab.WEATHER || tab == AppTab.EDUCATION || tab == AppTab.INDIA ||
        tab == AppTab.ALERTS || tab == AppTab.INFO || tab == AppTab.HELP || tab == AppTab.ABOUT || tab == AppTab.BUG_REPORT || tab == AppTab.WEB_PAGE || tab == AppTab.AUTHENT

    BackHandler(enabled = drawerState.isOpen || tab == AppTab.ARTICLE || isProfileSubpage) {
        when {
            drawerState.isOpen -> scope.launch { drawerState.close() }
            tab == AppTab.ARTICLE -> {
                tab = articleOrigin
                selectedArticle = null
            }
            else -> {
                tab = if (tab == AppTab.WEB_PAGE) AppTab.ABOUT else AppTab.PROFILE
            }
        }
    }

    ModalNavigationDrawer(
        drawerState = drawerState,
        gesturesEnabled = false,
        drawerContent = {
            ModalDrawerSheet(
                modifier = Modifier.width(280.dp),
                drawerShape = RoundedCornerShape(topEnd = 28.dp, bottomEnd = 28.dp),
                drawerContainerColor = MaterialTheme.colorScheme.surface,
                drawerContentColor = MaterialTheme.colorScheme.onSurface,
                drawerTonalElevation = 0.dp,
            ) {
                Column(
                    Modifier.fillMaxWidth()
                        .verticalScroll(rememberScrollState())
                        .padding(horizontal = 12.dp, vertical = 14.dp),
                ) {
                    val drawerItemColors = NavigationDrawerItemDefaults.colors(
                        selectedContainerColor = MaterialTheme.colorScheme.primaryContainer,
                        selectedIconColor = MaterialTheme.colorScheme.primary,
                        selectedTextColor = MaterialTheme.colorScheme.onSurface,
                        unselectedContainerColor = Color.Transparent,
                        unselectedIconColor = MaterialTheme.colorScheme.onSurfaceVariant,
                        unselectedTextColor = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                    Row(
                        Modifier.fillMaxWidth().padding(horizontal = 6.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Column(Modifier.weight(1f)) {
                            NewsTallyWordmark(fontSize = 24.sp)
                            NTText(
                                "Sections, archives & tools",
                                modifier = Modifier.padding(top = 2.dp),
                                style = MaterialTheme.typography.labelSmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                            )
                        }
                        IconButton(onClick = { scope.launch { drawerState.close() } }) {
                            Icon(Icons.Default.Close, contentDescription = "Close menu", tint = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                    }
                    HorizontalDivider(Modifier.padding(vertical = 10.dp), color = MaterialTheme.colorScheme.outlineVariant)
                    NTText(
                        "DISCOVERY",
                        style = MaterialTheme.typography.labelSmall,
                        color = MaterialTheme.colorScheme.primary,
                        fontWeight = FontWeight.ExtraBold,
                        letterSpacing = 0.7.sp,
                        modifier = Modifier.padding(start = 12.dp, top = 2.dp, bottom = 4.dp),
                    )
                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 46.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("Daybook", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.DAYBOOK,
                        onClick = { navigateTo(AppTab.DAYBOOK) },
                        icon = { Icon(Icons.Outlined.MenuBook, contentDescription = null, modifier = Modifier.size(21.dp)) },
                    )
                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 46.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("Trending 10", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.COLLECTIONS && collectionMode == "trending",
                        onClick = { collectionMode = "trending"; navigateTo(AppTab.COLLECTIONS) },
                        icon = { Icon(Icons.Default.TrendingUp, contentDescription = null, modifier = Modifier.size(21.dp)) },
                    )
                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 46.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("Top 50 Headlines", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.COLLECTIONS && collectionMode == "headlines",
                        onClick = { collectionMode = "headlines"; navigateTo(AppTab.COLLECTIONS) },
                        icon = { Icon(Icons.Outlined.FormatListNumbered, contentDescription = null, modifier = Modifier.size(21.dp)) },
                    )
                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 46.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("Your Library", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.LIBRARY,
                        onClick = { navigateTo(AppTab.LIBRARY) },
                        icon = { Icon(if (tab == AppTab.LIBRARY) Icons.Filled.Bookmark else Icons.Outlined.Bookmark, contentDescription = null, modifier = Modifier.size(21.dp)) },
                    )
                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 46.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("Followed Topics", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.TOPICS,
                        onClick = { navigateTo(AppTab.TOPICS) },
                        icon = { Icon(if (tab == AppTab.TOPICS) Icons.Filled.Tune else Icons.Outlined.Tune, contentDescription = null, modifier = Modifier.size(21.dp)) },
                    )
                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 46.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("Ask NewsTally AI", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.ASK,
                        onClick = { navigateTo(AppTab.ASK) },
                        icon = { Icon(Icons.Default.AutoAwesome, contentDescription = null, modifier = Modifier.size(21.dp)) },
                    )
                    HorizontalDivider(Modifier.padding(vertical = 8.dp), color = MaterialTheme.colorScheme.outlineVariant)
                    NTText(
                        "SECTIONS & TOOLS",
                        style = MaterialTheme.typography.labelSmall,
                        color = MaterialTheme.colorScheme.primary,
                        fontWeight = FontWeight.ExtraBold,
                        letterSpacing = 0.7.sp,
                        modifier = Modifier.padding(start = 12.dp, top = 2.dp, bottom = 4.dp),
                    )
                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 46.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("India Map", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.INDIA,
                        onClick = { navigateTo(AppTab.INDIA) },
                        icon = { Icon(Icons.Outlined.Map, contentDescription = null, modifier = Modifier.size(21.dp)) },
                    )
                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 46.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("Weather", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.WEATHER,
                        onClick = { navigateTo(AppTab.WEATHER) },
                        icon = { Icon(Icons.Outlined.WbSunny, contentDescription = null, modifier = Modifier.size(21.dp)) },
                    )
                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 46.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("Education", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.EDUCATION,
                        onClick = { navigateTo(AppTab.EDUCATION) },
                        icon = { Icon(Icons.Outlined.School, contentDescription = null, modifier = Modifier.size(21.dp)) },
                    )
                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 46.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("Videos", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.VIDEOS,
                        onClick = { navigateTo(AppTab.VIDEOS) },
                        icon = { Icon(if (tab == AppTab.VIDEOS) Icons.Filled.PlayArrow else Icons.Outlined.PlayArrow, contentDescription = null, modifier = Modifier.size(21.dp)) },
                    )
                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 46.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("Widgets", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.WIDGETS,
                        onClick = { navigateTo(AppTab.WIDGETS) },
                        icon = { Icon(Icons.Outlined.Widgets, contentDescription = null, modifier = Modifier.size(21.dp)) },
                    )
                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 46.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("News Alerts", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.ALERTS,
                        onClick = { navigateTo(AppTab.ALERTS) },
                        icon = { Icon(Icons.Outlined.NotificationsActive, contentDescription = null, modifier = Modifier.size(21.dp)) },
                    )
                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 46.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("Notifications", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.NOTIFICATIONS,
                        onClick = { navigateTo(AppTab.NOTIFICATIONS) },
                        icon = { Icon(Icons.Outlined.Notifications, contentDescription = null, modifier = Modifier.size(21.dp)) },
                    )
                    if (Build.VERSION.SDK_INT >= 35) {
                        NavigationDrawerItem(
                            modifier = Modifier.heightIn(min = 46.dp),
                            shape = CircleShape,
                            colors = drawerItemColors,
                            label = { NTText("autheNT Vault", style = MaterialTheme.typography.bodyMedium) },
                            selected = tab == AppTab.AUTHENT,
                            onClick = { navigateTo(AppTab.AUTHENT) },
                            icon = { Icon(Icons.Default.Lock, contentDescription = null, modifier = Modifier.size(21.dp)) },
                        )
                    }
                    HorizontalDivider(Modifier.padding(vertical = 8.dp), color = MaterialTheme.colorScheme.outlineVariant)
                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 44.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("Help Centre", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.HELP,
                        onClick = { navigateTo(AppTab.HELP) },
                        icon = { Icon(Icons.Outlined.HelpOutline, contentDescription = null, modifier = Modifier.size(20.dp)) },
                    )
                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 44.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("Report a Bug", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.BUG_REPORT,
                        onClick = { navigateTo(AppTab.BUG_REPORT) },
                        icon = { Icon(Icons.Outlined.BugReport, contentDescription = null, modifier = Modifier.size(20.dp)) },
                    )
                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 44.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("About NewsTally", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.ABOUT,
                        onClick = { navigateTo(AppTab.ABOUT) },
                        icon = { Icon(Icons.Outlined.Info, contentDescription = null, modifier = Modifier.size(20.dp)) },
                    )
                    HorizontalDivider(Modifier.padding(vertical = 8.dp), color = MaterialTheme.colorScheme.outlineVariant)
                    NTText("Appearance", style = MaterialTheme.typography.labelLarge, fontWeight = FontWeight.Bold, modifier = Modifier.padding(horizontal = 8.dp, vertical = 6.dp))
                    NativeCategoryTabs(
                        items = listOf("System", "Light", "Dark"),
                        selected = when (themeMode) { "light" -> "Light"; "dark" -> "Dark"; else -> "System" },
                        modifier = Modifier.fillMaxWidth(),
                    ) { mode -> onThemeModeChange(mode.lowercase()) }
                    Spacer(Modifier.height(12.dp))
                }
            }
        },
    ) {
        CompositionLocalProvider(
            LocalOpenNavigationDrawer provides { scope.launch { drawerState.open() } },
        ) {
            val shellBackground = MaterialTheme.colorScheme.background
            Scaffold(
                containerColor = shellBackground,
                contentColor = MaterialTheme.colorScheme.onBackground,
            ) { padding ->
                Box(
                    Modifier.fillMaxSize().background(shellBackground).padding(padding),
                ) {
                    if (tab in primaryTabs) {
                        HorizontalPager(
                            state = pagerState,
                            userScrollEnabled = drawerState.isClosed,
                            beyondViewportPageCount = 0,
                            modifier = Modifier.fillMaxSize(),
                        ) { page ->
                            when (primaryTabs[page]) {
                                AppTab.HOME -> HomeScreen(
                                    repository = repository,
                                    initialFeed = initialFeed,
                                    scrollToTopTick = homeScrollTick,
                                    onSearch = { switchPrimary(AppTab.SEARCH) {} },
                                    onNotifications = { tab = AppTab.NOTIFICATIONS },
                                    onTopics = { tab = AppTab.TOPICS },
                                    onOpenCollection = { mode -> collectionMode = mode; tab = AppTab.COLLECTIONS },
                                    onArticle = { item ->
                                        selectedArticle = item
                                        articleOrigin = AppTab.HOME
                                        tab = AppTab.ARTICLE
                                    },
                                )
                                AppTab.LIVE -> LiveScreen(repository, scrollToTopTick = liveScrollTick) { item ->
                                    selectedArticle = item
                                    articleOrigin = AppTab.LIVE
                                    tab = AppTab.ARTICLE
                                }
                                AppTab.SEARCH -> Box(
                                    Modifier.fillMaxSize(),
                                    contentAlignment = Alignment.TopCenter,
                                ) {
                                    SearchScreen(
                                        repository = repository,
                                        scrollToTopTick = searchScrollTick,
                                        isActive = tab == AppTab.SEARCH,
                                    ) { item ->
                                        selectedArticle = item
                                        articleOrigin = AppTab.SEARCH
                                        tab = AppTab.ARTICLE
                                    }
                                }
                                AppTab.SHORTS -> NativeShortsScreen(repository, scrollToTopTick = shortsScrollTick) { item ->
                                    selectedArticle = item
                                    articleOrigin = AppTab.SHORTS
                                    tab = AppTab.ARTICLE
                                }
                                AppTab.PROFILE -> ProfileScreen(
                                    activity = activity,
                                    scrollToTopTick = profileScrollTick,
                                    onAppLockChange = onAppLockChange,
                                    languagePreference = languagePreference,
                                    languageCode = languageCode,
                                    onLanguageChange = onLanguageChange,
                                    themeMode = themeMode,
                                    onThemeModeChange = onThemeModeChange,
                                    onOpenDestination = { destination ->
                                        when (destination) {
                                            "trending", "headlines", "year" -> {
                                                collectionMode = destination
                                                tab = AppTab.COLLECTIONS
                                            }
                                            "daybook" -> tab = AppTab.DAYBOOK
                                            "library" -> tab = AppTab.LIBRARY
                                            "topics" -> tab = AppTab.TOPICS
                                            "widgets" -> tab = AppTab.WIDGETS
                                            "videos" -> tab = AppTab.VIDEOS
                                            "weather" -> tab = AppTab.WEATHER
                                            "education" -> tab = AppTab.EDUCATION
                                            "india" -> tab = AppTab.INDIA
                                            "alerts" -> tab = AppTab.ALERTS
                                            "help" -> tab = AppTab.HELP
                                            "about" -> tab = AppTab.ABOUT
                                            "bug", "report-bug" -> tab = AppTab.BUG_REPORT
                                            "ask" -> tab = AppTab.ASK
                                            "notifications" -> tab = AppTab.NOTIFICATIONS
                                            "authent" -> if (Build.VERSION.SDK_INT >= 35) tab = AppTab.AUTHENT else tab = AppTab.PROFILE
                                            else -> tab = AppTab.PROFILE
                                        }
                                    },
                                )
                                else -> Unit
                            }
                        }
                    } else {
                        when (tab) {
                            AppTab.ASK -> AskNewsTallyScreen(repository)
                            AppTab.COLLECTIONS -> NativeCollectionsScreen(repository, collectionMode) { item ->
                                selectedArticle = item
                                articleOrigin = AppTab.COLLECTIONS
                                tab = AppTab.ARTICLE
                            }
                            AppTab.DAYBOOK -> NativeDaybookScreen(repository) { item ->
                                selectedArticle = item
                                articleOrigin = AppTab.DAYBOOK
                                tab = AppTab.ARTICLE
                            }
                            AppTab.LIBRARY -> NativeLibraryScreen(activity.applicationContext, repository) { item ->
                                selectedArticle = item
                                articleOrigin = AppTab.LIBRARY
                                tab = AppTab.ARTICLE
                            }
                            AppTab.TOPICS -> NativeTopicPreferencesScreen(activity.applicationContext, repository) {
                                tab = AppTab.HOME
                            }
                            AppTab.WIDGETS -> NativeWidgetSettingsScreen(activity.applicationContext)
                            AppTab.VIDEOS -> NativeVideosScreen(activity.applicationContext, repository)
                            AppTab.WEATHER -> NativeWeatherScreen(activity.applicationContext)
                            AppTab.EDUCATION -> NativeEducationScreen(repository) { item ->
                                selectedArticle = item
                                articleOrigin = AppTab.EDUCATION
                                tab = AppTab.ARTICLE
                            }
                            AppTab.INDIA -> NativeIndiaMapScreen(repository) { item ->
                                selectedArticle = item
                                articleOrigin = AppTab.INDIA
                                tab = AppTab.ARTICLE
                            }
                            AppTab.ALERTS -> NativeAlertsScreen(activity.applicationContext)
                            AppTab.INFO -> NativeHelpScreen(activity.applicationContext, onReportBug = { tab = AppTab.BUG_REPORT }, onOpenProfile = { tab = AppTab.PROFILE })
                            AppTab.HELP -> NativeHelpScreen(activity.applicationContext, onReportBug = { tab = AppTab.BUG_REPORT }, onOpenProfile = { tab = AppTab.PROFILE })
                            AppTab.ABOUT -> NativeAboutScreen(activity.applicationContext) { url -> selectedWebPage = url; tab = AppTab.WEB_PAGE }
                            AppTab.WEB_PAGE -> NativeWebsitePageScreen(activity.applicationContext, selectedWebPage)
                            AppTab.BUG_REPORT -> NativeBugReportScreen(activity.applicationContext) { tab = AppTab.PROFILE }
                            AppTab.NOTIFICATIONS -> NotificationsScreen()
                            AppTab.AUTHENT -> NativeAutheNTVaultScreen(activity) { tab = AppTab.PROFILE }
                            AppTab.ARTICLE -> ArticleScreen(
                                context = activity.applicationContext,
                                repository = repository,
                                recommendationSurface = if (articleOrigin == AppTab.SHORTS) "NTQUICK" else "FOR_YOU",
                                selected = selectedArticle,
                                onBack = {
                                    tab = articleOrigin
                                    selectedArticle = null
                                },
                                onRelatedArticle = { item ->
                                    selectedArticle = item
                                    tab = AppTab.ARTICLE
                                },
                            )
                            else -> Unit
                        }
                    }
                    if (tab != AppTab.ARTICLE) {
                        CompactBottomNavigation(
                            modifier = Modifier.align(Alignment.BottomCenter),
                            tab = tab,
                            userPhotoUrl = userPhotoUrl,
                            onHome = { switchPrimary(AppTab.HOME) { homeScrollTick++ } },
                            onLive = { switchPrimary(AppTab.LIVE) { liveScrollTick++ } },
                            onSearch = { switchPrimary(AppTab.SEARCH) { searchScrollTick++ } },
                            onShorts = { switchPrimary(AppTab.SHORTS) { shortsScrollTick++ } },
                            onProfile = { switchPrimary(AppTab.PROFILE) { profileScrollTick++ } },
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun BrandHeader(
    onSearch: () -> Unit,
    onNotifications: () -> Unit = {},
    title: String? = null,
    showSearch: Boolean = true,
    showNotifications: Boolean = true,
    titleBadge: (@Composable () -> Unit)? = null,
    trailingAction: (@Composable () -> Unit)? = null,
) {
    val openDrawer = LocalOpenNavigationDrawer.current
    Column(
        Modifier.fillMaxWidth().background(MaterialTheme.colorScheme.background),
    ) {
        Row(
            Modifier.fillMaxWidth().height(58.dp).padding(horizontal = 8.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            NtmIconAction(description = "Open menu", onClick = openDrawer) {
                Icon(Icons.Default.MoreVert, contentDescription = null, modifier = Modifier.size(23.dp), tint = MaterialTheme.colorScheme.onSurface)
            }
            if (title.isNullOrBlank()) {
                NewsTallyWordmark(fontSize = 24.sp, modifier = Modifier.padding(start = 5.dp))
            } else {
                Row(
                    modifier = Modifier.padding(start = 5.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    NTText(
                        title,
                        style = MaterialTheme.typography.titleLarge,
                        fontWeight = FontWeight.ExtraBold,
                        color = MaterialTheme.colorScheme.onSurface,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                    )
                    titleBadge?.invoke()
                }
            }
            Spacer(Modifier.weight(1f))
            trailingAction?.invoke()
            if (showNotifications) {
                NtmIconAction(description = "NewsTally notifications", onClick = onNotifications) {
                    Icon(Icons.Default.Notifications, contentDescription = null, modifier = Modifier.size(21.dp), tint = MaterialTheme.colorScheme.onSurface)
                }
            }
            if (showSearch) {
                NtmIconAction(description = "Search NewsTally", onClick = onSearch) {
                    Icon(Icons.Default.Search, contentDescription = null, modifier = Modifier.size(22.dp), tint = MaterialTheme.colorScheme.onSurface)
                }
            }
        }
        NtmDivider()
    }
}

'''
    replace_between(app, "@Composable\nprivate fun NewsTallyShell(", "@Composable\nfun NativeCategoryTab(", new_shell, "NewsTallyShell + BrandHeader")

    # 3. Replace CompactBottomNavigation to show real user photo in Profile tab
    new_bnav = r'''@Composable
private fun CompactBottomNavigation(
    modifier: Modifier,
    tab: AppTab,
    userPhotoUrl: String? = null,
    onHome: () -> Unit,
    onLive: () -> Unit,
    onSearch: () -> Unit,
    onShorts: () -> Unit,
    onProfile: () -> Unit,
) {
    val moreSelected = tab == AppTab.PROFILE || tab == AppTab.AUTHENT || tab == AppTab.COLLECTIONS || tab == AppTab.LIBRARY ||
        tab == AppTab.ASK || tab == AppTab.NOTIFICATIONS || tab == AppTab.TOPICS || tab == AppTab.WIDGETS ||
        tab == AppTab.DAYBOOK || tab == AppTab.VIDEOS || tab == AppTab.WEATHER || tab == AppTab.EDUCATION ||
        tab == AppTab.INDIA || tab == AppTab.ALERTS || tab == AppTab.INFO || tab == AppTab.HELP || tab == AppTab.ABOUT || tab == AppTab.BUG_REPORT || tab == AppTab.WEB_PAGE

    Column(
        modifier = modifier.fillMaxWidth().background(MaterialTheme.colorScheme.surface),
    ) {
        NtmDivider()
        Row(
            Modifier.fillMaxWidth().height(68.dp).padding(horizontal = 6.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            CompactNavigationItem(Icons.Filled.Home, Icons.Outlined.Home, "Home", tab == AppTab.HOME, onHome)
            CompactNavigationDrawableItem(R.drawable.ic_live_broadcast_filled, R.drawable.ic_live_broadcast, "Live", tab == AppTab.LIVE, isLive = true, onClick = onLive)
            CompactNavigationItem(Icons.Filled.Search, Icons.Outlined.Search, "Search", tab == AppTab.SEARCH, onSearch)
            CompactNavigationDrawableItem(R.drawable.ic_ntquick_filled, R.drawable.ic_ntquick_logo, "NTquick", tab == AppTab.SHORTS, onClick = onShorts)
            CompactProfileNavigationItem(
                photoUrl = userPhotoUrl,
                label = "Profile",
                selected = moreSelected,
                onClick = onProfile,
            )
        }
    }
}

@Composable
private fun RowScope.CompactProfileNavigationItem(
    photoUrl: String?,
    label: String,
    selected: Boolean,
    onClick: () -> Unit,
) {
    val activeTint = MaterialTheme.colorScheme.primary
    val inactiveTint = MaterialTheme.colorScheme.onSurfaceVariant
    Column(
        Modifier.weight(1f).fillMaxHeight()
            .clickable(onClick = onClick)
            .padding(vertical = 6.dp).heightIn(min = 48.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.Center,
    ) {
        Box(
            modifier = Modifier
                .width(52.dp)
                .height(30.dp)
                .clip(CircleShape)
                .background(if (selected) activeTint.copy(alpha = 0.14f) else Color.Transparent),
            contentAlignment = Alignment.Center,
        ) {
            if (!photoUrl.isNullOrBlank()) {
                SubcomposeAsyncImage(
                    model = photoUrl,
                    contentDescription = label,
                    contentScale = ContentScale.Crop,
                    modifier = Modifier
                        .size(24.dp)
                        .clip(CircleShape)
                        .border(
                            width = if (selected) 2.dp else 1.dp,
                            color = if (selected) activeTint else MaterialTheme.colorScheme.outline,
                            shape = CircleShape,
                        ),
                    error = {
                        Icon(
                            if (selected) Icons.Filled.Person else Icons.Outlined.Person,
                            contentDescription = label,
                            modifier = Modifier.size(21.dp),
                            tint = if (selected) activeTint else inactiveTint,
                        )
                    },
                    loading = {
                        Icon(
                            if (selected) Icons.Filled.Person else Icons.Outlined.Person,
                            contentDescription = label,
                            modifier = Modifier.size(21.dp),
                            tint = if (selected) activeTint else inactiveTint,
                        )
                    },
                )
            } else {
                Icon(
                    if (selected) Icons.Filled.Person else Icons.Outlined.Person,
                    contentDescription = label,
                    modifier = Modifier.size(21.dp),
                    tint = if (selected) activeTint else inactiveTint,
                )
            }
        }
        Spacer(Modifier.height(3.dp))
        NTText(
            label,
            fontSize = 11.sp,
            lineHeight = 13.sp,
            fontWeight = if (selected) FontWeight.ExtraBold else FontWeight.Medium,
            color = if (selected) activeTint else inactiveTint,
            maxLines = 1,
        )
    }
}

'''
    replace_between(app, "@Composable\nprivate fun CompactBottomNavigation(", "@Composable\nprivate fun RowScope.CompactNavigationItem(", new_bnav, "CompactBottomNavigation + profile avatar")

    # 4. Upgrade SearchScreen to Google Search-inspired experience (STRICTLY headerless!)
    new_search = r'''private fun rankSearchResults(articles: List<NewsArticle>, query: String): List<NewsArticle> {
    val clean = query.trim().lowercase()
    if (clean.isBlank()) return articles
    val tokens = clean.split(Regex("\\s+")).filter { it.length >= 2 }
    if (tokens.isEmpty()) return articles
    val indexed = articles.mapIndexed { idx, article ->
        val title = article.title.lowercase()
        val summary = article.summary.lowercase()
        val body = article.description.lowercase()
        val meta = (article.category + " " + article.stateName + " " + article.district + " " + article.tags.joinToString(" ")).lowercase()
        var score = (articles.size - idx).toDouble() * 0.4
        if (title.contains(clean)) score += 120.0
        val titleHits = tokens.count { title.contains(it) }
        score += titleHits * 28.0
        if (titleHits == tokens.size && tokens.size > 1) score += 55.0
        if (tokens.any { title.startsWith(it) }) score += 20.0
        score += tokens.count { summary.contains(it) } * 12.0
        score += tokens.count { body.contains(it) } * 6.0
        score += tokens.count { meta.contains(it) } * 10.0
        score += (article.views.coerceAtMost(5000) / 250.0)
        score += (article.reads.coerceAtMost(2000) / 200.0)
        if (article.isBreaking || article.isLiveNews) score += 6.0
        article to score
    }
    return indexed.sortedByDescending { it.second }.map { it.first }
}

private fun buildHighlightedSnippet(raw: String, query: String, highlightColor: Color): AnnotatedString {
    val text = raw.trim().replace(Regex("\\s+"), " ")
    if (text.isBlank()) return AnnotatedString("")
    val tokens = query.trim().split(Regex("\\s+")).map { it.lowercase() }.filter { it.length >= 3 }.distinct().take(6)
    if (tokens.isEmpty()) return AnnotatedString(text)
    val lower = text.lowercase()
    return buildAnnotatedString {
        append(text)
        tokens.forEach { token ->
            var from = 0
            while (from < lower.length) {
                val idx = lower.indexOf(token, startIndex = from)
                if (idx < 0) break
                addStyle(SpanStyle(fontWeight = FontWeight.Bold, color = highlightColor), idx, (idx + token.length).coerceAtMost(text.length))
                from = idx + token.length
            }
        }
    }
}

@Composable
private fun GoogleResultCard(
    article: NewsArticle,
    query: String,
    featured: Boolean = false,
    onClick: () -> Unit,
) {
    val isDark = MaterialTheme.colorScheme.background.luminance() < 0.5f
    val catColor = newsCategoryColor(article.category, isDark)
    val linkColor = if (isDark) Color(0xFF8AB4F8) else Color(0xFF1A0DAB)
    val snippetColor = MaterialTheme.colorScheme.onSurfaceVariant
    val highlightColor = MaterialTheme.colorScheme.onSurface
    val locationLabel = listOf(article.district, article.stateName.ifBlank { article.state }).filter { it.isNotBlank() }.distinct().joinToString(", ")
    val snippetText = article.summary.ifBlank { article.description }.trim()

    val body: @Composable () -> Unit = {
        Column(Modifier.fillMaxWidth()) {
            // Google-style site breadcrumb line
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                Box(
                    Modifier.size(18.dp).clip(CircleShape).background(catColor.copy(alpha = 0.16f)),
                    contentAlignment = Alignment.Center,
                ) {
                    NTText("N", translate = false, fontSize = 10.sp, fontWeight = FontWeight.ExtraBold, color = catColor)
                }
                val path = buildString {
                    append("newstally.in › ")
                    append(article.category.ifBlank { "News" })
                    if (locationLabel.isNotBlank()) append(" › $locationLabel")
                }
                NTText(
                    path,
                    translate = false,
                    style = MaterialTheme.typography.labelSmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.weight(1f),
                )
                if (article.isLiveNews || article.isBreaking) {
                    Surface(shape = CircleShape, color = Color(0x22EF4444)) {
                        NTText("LIVE", color = Color(0xFFEF4444), fontSize = 9.sp, fontWeight = FontWeight.ExtraBold, modifier = Modifier.padding(horizontal = 6.dp, vertical = 2.dp))
                    }
                }
            }
            Spacer(Modifier.height(5.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp), verticalAlignment = Alignment.Top) {
                Column(Modifier.weight(1f)) {
                    Text(
                        text = article.title,
                        color = linkColor,
                        style = if (featured) MaterialTheme.typography.titleLarge else MaterialTheme.typography.titleMedium,
                        fontWeight = if (featured) FontWeight.Bold else FontWeight.SemiBold,
                        lineHeight = if (featured) 26.sp else 23.sp,
                        maxLines = 3,
                        overflow = TextOverflow.Ellipsis,
                    )
                    if (snippetText.isNotBlank()) {
                        Spacer(Modifier.height(5.dp))
                        Text(
                            text = buildHighlightedSnippet(snippetText, query, highlightColor),
                            color = snippetColor,
                            style = MaterialTheme.typography.bodySmall,
                            lineHeight = 19.sp,
                            maxLines = if (featured) 4 else 3,
                            overflow = TextOverflow.Ellipsis,
                        )
                    }
                    Spacer(Modifier.height(6.dp))
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        NTText(
                            timeLabel(article.publishedAt),
                            translate = false,
                            style = MaterialTheme.typography.labelSmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                        )
                        if (article.readingTimeMinutes > 0) {
                            NTText(
                                "· ${article.readingTimeMinutes} min read",
                                translate = false,
                                style = MaterialTheme.typography.labelSmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                            )
                        }
                        if (featured) {
                            Surface(shape = CircleShape, color = MaterialTheme.colorScheme.primaryContainer) {
                                NTText(
                                    "Top result",
                                    fontSize = 10.sp,
                                    fontWeight = FontWeight.Bold,
                                    color = MaterialTheme.colorScheme.onPrimaryContainer,
                                    modifier = Modifier.padding(horizontal = 8.dp, vertical = 2.dp),
                                )
                            }
                        }
                    }
                }
                if (!featured && !article.image.isNullOrBlank()) {
                    NewsTallyImage(
                        model = article.image,
                        contentDescription = article.title,
                        modifier = Modifier.size(80.dp).clip(RoundedCornerShape(12.dp)),
                    )
                }
            }
            if (featured && !article.image.isNullOrBlank()) {
                Spacer(Modifier.height(10.dp))
                NewsTallyImage(
                    model = article.image,
                    contentDescription = article.title,
                    modifier = Modifier.fillMaxWidth().aspectRatio(16f / 9f).clip(RoundedCornerShape(14.dp)),
                )
            }
        }
    }

    if (featured) {
        Card(
            onClick = onClick,
            modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 6.dp),
            shape = RoundedCornerShape(18.dp),
            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
            border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
            elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
        ) {
            Box(Modifier.padding(14.dp)) { body() }
        }
    } else {
        Column(
            Modifier.fillMaxWidth().clickable(onClick = onClick).padding(horizontal = 16.dp, vertical = 12.dp),
        ) { body() }
    }
}

@Composable
private fun SearchScreen(
    repository: NewsTallyRepository,
    scrollToTopTick: Int = 0,
    isActive: Boolean = true,
    onArticle: (NewsArticle) -> Unit,
) {
    val appContext = LocalContext.current.applicationContext
    val keyboard = LocalSoftwareKeyboardController.current
    val uriHandler = LocalUriHandler.current
    val searchFocusRequester = remember { FocusRequester() }
    var query by remember { mutableStateOf("") }
    var submittedQuery by remember { mutableStateOf("") }
    var articles by remember { mutableStateOf(emptyList<NewsArticle>()) }
    var nextOffset by remember { mutableStateOf<Int?>(null) }
    var hasMore by remember { mutableStateOf(false) }
    var answer by remember { mutableStateOf<AiAnswer?>(null) }
    var history by remember { mutableStateOf(emptyList<String>()) }
    var trendingQueries by remember { mutableStateOf(emptyList<TrendingSearch>()) }
    var trendingArticles by remember { mutableStateOf(emptyList<NewsArticle>()) }
    var loading by remember { mutableStateOf(false) }
    var loadingMore by remember { mutableStateOf(false) }
    var loadingDiscovery by remember { mutableStateOf(true) }
    var error by remember { mutableStateOf("") }
    var selectedView by remember { mutableStateOf("All") }
    var selectedCategory by remember { mutableStateOf("All") }
    var sortMode by remember { mutableStateOf("Relevance") }
    var showAllSources by remember { mutableStateOf(false) }
    var showSuggestions by remember { mutableStateOf(false) }
    val scope = rememberCoroutineScope()
    val discoveryListState = rememberLazyListState()
    val resultsListState = rememberLazyListState()
    LaunchedEffect(scrollToTopTick) {
        if (scrollToTopTick > 0) {
            runCatching { if (submittedQuery.isBlank()) discoveryListState.animateScrollToItem(0) else resultsListState.animateScrollToItem(0) }
        }
    }
    val categories = listOf(
        "All", "National", "World", "Business", "Technology",
        "Sports", "Cricket", "Health", "Education", "Entertainment",
    )

    LaunchedEffect(isActive) {
        if (isActive && submittedQuery.isBlank()) {
            searchFocusRequester.requestFocus()
            keyboard?.show()
        }
    }

    LaunchedEffect(Unit) {
        try {
            coroutineScope {
                val historyTask = async { runCatching { NativeSettingsStore.searchHistory(appContext) }.getOrDefault(emptyList()) }
                val queriesTask = async { runCatching { repository.trendingSearches("7d", 10) }.getOrDefault(emptyList()) }
                val articlesTask = async { runCatching { repository.trending("24h") }.getOrDefault(emptyList()) }
                val articles7dTask = async { runCatching { repository.trending("7d") }.getOrDefault(emptyList()) }
                history = historyTask.await()
                trendingQueries = queriesTask.await()
                trendingArticles = (articlesTask.await() + articles7dTask.await()).distinctBy { it.id }.take(10)
            }
        } finally {
            loadingDiscovery = false
        }
    }

    fun executeSearch(rawQuery: String = query) {
        val clean = rawQuery.trim().replace(Regex("\\s+"), " ").take(500)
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
                }
                answer = results.first.getOrNull()?.takeIf { it.answer.isNotBlank() }
                answer?.let { NativeSettingsStore.rememberAiSearch(appContext, clean, it.answer) }
                val page = results.second.getOrNull()
                articles = page?.articles.orEmpty()
                nextOffset = page?.nextOffset
                hasMore = page?.hasMore == true && nextOffset != null
                if (answer == null && articles.isEmpty()) {
                    error = results.first.exceptionOrNull()?.message
                        ?: results.second.exceptionOrNull()?.message
                        ?: "No NewsTally results were found. Try another keyword."
                } else if (answer == null) {
                    error = "AI overview is temporarily unavailable. Matching stories are shown below."
                }
                history = NativeSettingsStore.searchHistory(appContext)
                repository.trackSearch(clean)
            } catch (exception: Exception) {
                error = exception.message ?: "Search is temporarily unavailable."
            } finally {
                loading = false
            }
        }
    }

    fun loadMore() {
        val offset = nextOffset ?: return
        if (loadingMore || !hasMore || submittedQuery.isBlank()) return
        scope.launch {
            loadingMore = true
            try {
                val page = repository.search(submittedQuery, offset = offset, limit = 50)
                articles = (articles + page.articles).distinctBy { it.id }
                nextOffset = page.nextOffset
                hasMore = page.hasMore && page.nextOffset != null
            } catch (exception: Exception) {
                error = exception.message ?: "More results could not be loaded."
            } finally {
                loadingMore = false
            }
        }
    }

    val voiceLauncher = rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) { result ->
        val spoken = result.data?.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS)?.firstOrNull()?.trim()
        if (!spoken.isNullOrBlank()) {
            query = spoken
            showSuggestions = false
            executeSearch(spoken)
        }
    }

    fun startVoiceSearch() {
        val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
            putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            putExtra(RecognizerIntent.EXTRA_LANGUAGE, java.util.Locale.getDefault())
            putExtra(RecognizerIntent.EXTRA_PROMPT, "Speak your NewsTally search")
        }
        runCatching { voiceLauncher.launch(intent) }.onFailure {
            Toast.makeText(appContext, "Voice search is not available on this device.", Toast.LENGTH_SHORT).show()
        }
    }

    val suggestions = remember(query, history, trendingQueries, categories) {
        val prefix = query.trim().lowercase()
        if (prefix.length < 2) emptyList() else (
            history.filter { it.lowercase().contains(prefix) } +
                trendingQueries.map { it.query }.filter { it.lowercase().contains(prefix) } +
                categories.filter { it.lowercase().contains(prefix) }
            ).distinctBy { it.lowercase() }.take(8)
    }
    val visibleArticles = remember(articles, selectedCategory, sortMode, submittedQuery) {
        val filtered = if (selectedCategory == "All") articles
            else articles.filter { it.category.equals(selectedCategory, true) || it.category.contains(selectedCategory, true) }
        if (sortMode == "Latest") filtered.sortedByDescending { it.publishedAt }
        else rankSearchResults(filtered, submittedQuery)
    }
    val relatedSearches = remember(articles, submittedQuery) {
        articles.flatMap { listOf(it.category, it.stateName) + it.tags }
            .map { it.trim() }
            .filter { it.isNotBlank() && !it.equals("news", true) && !it.equals(submittedQuery, true) }
            .distinctBy { it.lowercase() }.take(8)
    }

    Column(Modifier.widthIn(max = 860.dp).fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        // Headerless Google-style search bar (brand header intentionally omitted).
        Row(
            Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 10.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Row(
                Modifier.fillMaxWidth().height(50.dp)
                    .clip(RoundedCornerShape(26.dp))
                    .background(MaterialTheme.colorScheme.surface)
                    .border(1.dp, MaterialTheme.colorScheme.outline, RoundedCornerShape(26.dp))
                    .padding(start = 12.dp, end = 8.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(9.dp),
            ) {
                Icon(Icons.Default.Search, contentDescription = null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(21.dp))
                Box(Modifier.weight(1f), contentAlignment = Alignment.CenterStart) {
                    BasicTextField(
                        value = query,
                        onValueChange = {
                            query = it
                            showSuggestions = it.isNotBlank() && submittedQuery.isBlank()
                        },
                        modifier = Modifier.fillMaxWidth().focusRequester(searchFocusRequester),
                        singleLine = true,
                        textStyle = MaterialTheme.typography.bodyLarge.copy(color = MaterialTheme.colorScheme.onSurface, fontSize = 16.sp),
                        cursorBrush = SolidColor(MaterialTheme.colorScheme.primary),
                        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Text, imeAction = ImeAction.Search),
                        keyboardActions = KeyboardActions(onSearch = { executeSearch() }),
                        decorationBox = { innerTextField ->
                            if (query.isBlank()) NTText("Search news, states, people or topics", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 15.sp, maxLines = 1)
                            innerTextField()
                        },
                    )
                }
                if (query.isNotBlank()) {
                    Icon(
                        Icons.Default.Close,
                        contentDescription = "Clear search",
                        tint = MaterialTheme.colorScheme.onSurfaceVariant,
                        modifier = Modifier.size(20.dp).clickable {
                            query = ""
                            submittedQuery = ""
                            articles = emptyList()
                            answer = null
                            error = ""
                            showSuggestions = false
                            searchFocusRequester.requestFocus()
                            keyboard?.show()
                        },
                    )
                }
                Box(
                    Modifier.size(34.dp).clip(CircleShape).background(MaterialTheme.colorScheme.primary)
                        .clickable { startVoiceSearch() },
                    contentAlignment = Alignment.Center,
                ) {
                    Icon(Icons.Default.Mic, contentDescription = "Search by voice", tint = MaterialTheme.colorScheme.onPrimary, modifier = Modifier.size(18.dp))
                }
            }
        }

        if (submittedQuery.isBlank()) {
            if (showSuggestions && suggestions.isNotEmpty()) {
                LazyColumn(
                    modifier = Modifier.fillMaxSize(),
                    contentPadding = androidx.compose.foundation.layout.PaddingValues(bottom = 92.dp),
                ) {
                    item { SectionHeading("Suggestions") }
                    items(suggestions, key = { "suggestion-" + it.lowercase() }) { value ->
                        Row(
                            Modifier.fillMaxWidth().heightIn(min = 52.dp).clickable { executeSearch(value) }
                                .padding(horizontal = 18.dp, vertical = 10.dp),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            Icon(Icons.Default.Search, contentDescription = null, tint = MaterialTheme.colorScheme.onSurfaceVariant)
                            Spacer(Modifier.width(13.dp))
                            NTText(value, translate = false, modifier = Modifier.weight(1f), style = MaterialTheme.typography.bodyLarge)
                            Icon(Icons.Default.NorthWest, contentDescription = "Use suggestion", tint = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant, modifier = Modifier.padding(horizontal = 16.dp))
                    }
                }
            } else {
                LazyColumn(
                    state = discoveryListState,
                    modifier = Modifier.fillMaxSize(),
                    contentPadding = androidx.compose.foundation.layout.PaddingValues(bottom = 92.dp),
                ) {
                    if (history.isNotEmpty()) {
                        item {
                            Column(Modifier.fillMaxWidth().padding(top = 8.dp, bottom = 4.dp)) {
                                Row(
                                    Modifier.fillMaxWidth().padding(start = 16.dp, end = 8.dp, bottom = 6.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                ) {
                                    NTText("Recent searches", modifier = Modifier.weight(1f), style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold)
                                    TextButton(onClick = {
                                        scope.launch {
                                            NativeSettingsStore.clearSearchHistory(appContext)
                                            history = emptyList()
                                        }
                                    }) { NTText("Clear all") }
                                }
                                Row(
                                    Modifier.fillMaxWidth().horizontalScroll(rememberScrollState())
                                        .padding(horizontal = 16.dp),
                                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                ) {
                                    history.take(12).forEach { value ->
                                        Surface(
                                            shape = CircleShape,
                                            color = MaterialTheme.colorScheme.surface,
                                            border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
                                        ) {
                                            Row(
                                                Modifier.heightIn(min = 34.dp).clickable { executeSearch(value) }
                                                    .padding(start = 11.dp, end = 4.dp),
                                                verticalAlignment = Alignment.CenterVertically,
                                                horizontalArrangement = Arrangement.spacedBy(4.dp),
                                            ) {
                                                Icon(Icons.Default.History, contentDescription = null, modifier = Modifier.size(14.dp), tint = MaterialTheme.colorScheme.onSurfaceVariant)
                                                NTText(value, translate = false, style = MaterialTheme.typography.labelLarge, maxLines = 1)
                                                IconButton(
                                                    onClick = {
                                                        scope.launch {
                                                            NativeSettingsStore.removeSearchHistory(appContext, value)
                                                            history = NativeSettingsStore.searchHistory(appContext)
                                                        }
                                                    },
                                                    modifier = Modifier.size(26.dp),
                                                ) {
                                                    Icon(Icons.Default.Close, contentDescription = "Remove recent search", modifier = Modifier.size(14.dp))
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                    item {
                        Row(
                            Modifier.fillMaxWidth().padding(start = 16.dp, end = 16.dp, top = 16.dp, bottom = 9.dp),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            Icon(Icons.Default.TrendingUp, tint = MaterialTheme.colorScheme.primary, contentDescription = null)
                            Spacer(Modifier.width(8.dp))
                            NTText("Trending searches", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.ExtraBold)
                        }
                    }
                    if (loadingDiscovery) {
                        item { Box(Modifier.fillMaxWidth().padding(24.dp), contentAlignment = Alignment.Center) { CircularProgressIndicator() } }
                    } else if (trendingQueries.isEmpty()) {
                        item {
                            NTText(
                                "Trending queries will appear as readers search NewsTally.",
                                modifier = Modifier.padding(horizontal = 16.dp, vertical = 8.dp),
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                style = MaterialTheme.typography.bodySmall,
                            )
                        }
                    } else {
                        item {
                            Card(
                                modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 3.dp)
                                    .border(1.dp, MaterialTheme.colorScheme.outlineVariant, RoundedCornerShape(20.dp)),
                                shape = RoundedCornerShape(20.dp),
                                colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                                elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                            ) {
                                Column {
                                    trendingQueries.forEachIndexed { index, item ->
                                        Row(
                                            Modifier.fillMaxWidth().heightIn(min = 54.dp).clickable { executeSearch(item.query) }
                                                .padding(horizontal = 15.dp, vertical = 9.dp),
                                            verticalAlignment = Alignment.CenterVertically,
                                        ) {
                                            NTText(
                                                (index + 1).toString().padStart(2, '0'),
                                                color = MaterialTheme.colorScheme.primary,
                                                fontWeight = FontWeight.ExtraBold,
                                                style = MaterialTheme.typography.labelLarge,
                                            )
                                            Spacer(Modifier.width(13.dp))
                                            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                                                NTText(item.query, translate = false, style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.SemiBold)
                                                NTText(
                                                    "${item.count} searches · 7 days",
                                                    style = MaterialTheme.typography.labelSmall,
                                                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                                                    letterSpacing = 0.1.sp,
                                                )
                                            }
                                            Icon(Icons.Default.NorthWest, contentDescription = "Search this query", tint = MaterialTheme.colorScheme.onSurfaceVariant, modifier = Modifier.size(18.dp))
                                        }
                                        if (index < trendingQueries.lastIndex) {
                                            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant, modifier = Modifier.padding(start = 49.dp))
                                        }
                                    }
                                }
                            }
                        }
                    }
                    item {
                        SectionHeading("Explore topics")
                        NativeCategoryTabs(
                            items = categories.drop(1),
                            selected = "",
                            modifier = Modifier.padding(horizontal = 12.dp),
                        ) { executeSearch(it) }
                    }
                    item { SectionHeading("Top stories right now") }
                    if (trendingArticles.isEmpty() && !loadingDiscovery) {
                        item { NativeEmptyState("Search a topic to discover more NewsTally reporting.") }
                    } else {
                        items(trendingArticles, key = { "search-discovery-" + it.id }) { article ->
                            NewsArticleRow(article, onArticle)
                            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant, modifier = Modifier.padding(horizontal = 16.dp))
                        }
                    }
                }
            }
        } else {
            NativeCategoryTabs(
                items = listOf("All", "AI Overview", "Stories"),
                selected = when (selectedView) { "AI" -> "AI Overview"; "Stories" -> "Stories"; else -> "All" },
                modifier = Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 2.dp),
            ) { tab ->
                selectedView = when (tab) { "AI Overview" -> "AI"; "Stories" -> "Stories"; else -> "All" }
            }
            NtmDivider()
            if (loading) LinearRefresh()
            if (error.isNotBlank()) {
                NTText(error, modifier = Modifier.padding(horizontal = 16.dp, vertical = 6.dp), color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall)
            }
            LazyColumn(
                state = resultsListState,
                modifier = Modifier.fillMaxSize(),
                contentPadding = androidx.compose.foundation.layout.PaddingValues(bottom = 92.dp),
            ) {
                if (selectedView != "Stories") {
                    item {
                        Card(
                            modifier = Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 10.dp),
                            shape = RoundedCornerShape(22.dp),
                            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.42f)),
                            border = BorderStroke(1.dp, MaterialTheme.colorScheme.primary.copy(alpha = 0.28f)),
                            elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                        ) {
                            Column(Modifier.fillMaxWidth().padding(15.dp)) {
                                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                    Box(
                                        Modifier.size(28.dp).clip(CircleShape).background(MaterialTheme.colorScheme.primary.copy(alpha = 0.16f)),
                                        contentAlignment = Alignment.Center,
                                    ) {
                                        Icon(Icons.Default.AutoAwesome, contentDescription = null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(16.dp))
                                    }
                                    NTText("NewsTally AI Overview", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.ExtraBold, modifier = Modifier.weight(1f))
                                }
                                Spacer(Modifier.height(9.dp))
                                when {
                                    loading && answer == null -> Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.padding(vertical = 6.dp)) {
                                        CircularProgressIndicator(modifier = Modifier.size(18.dp), strokeWidth = 2.dp, color = MaterialTheme.colorScheme.primary)
                                        Spacer(Modifier.width(10.dp))
                                        NTText("Synthesizing sourced NewsTally answer…", color = MaterialTheme.colorScheme.onSurfaceVariant, style = MaterialTheme.typography.bodySmall)
                                    }
                                    answer != null -> {
                                        AiOverviewContent(answer!!.answer)
                                        Spacer(Modifier.height(10.dp))
                                        Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.fillMaxWidth()) {
                                            NTText(
                                                if (answer!!.grounded) "Grounded in NewsTally reporting" else "NewsTally AI overview",
                                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                                style = MaterialTheme.typography.labelSmall,
                                                fontWeight = FontWeight.Medium,
                                                modifier = Modifier.weight(1f),
                                            )
                                            if (answer!!.sources.isNotEmpty()) {
                                                Surface(
                                                    onClick = { showAllSources = !showAllSources },
                                                    shape = CircleShape,
                                                    color = MaterialTheme.colorScheme.surface.copy(alpha = 0.85f),
                                                    border = BorderStroke(1.dp, MaterialTheme.colorScheme.primary.copy(alpha = 0.35f)),
                                                ) {
                                                    NTText(
                                                        if (showAllSources) "Hide sources" else "${answer!!.sources.size} sources ▾",
                                                        translate = false,
                                                        style = MaterialTheme.typography.labelSmall,
                                                        fontWeight = FontWeight.Bold,
                                                        color = MaterialTheme.colorScheme.primary,
                                                        modifier = Modifier.padding(horizontal = 10.dp, vertical = 5.dp),
                                                    )
                                                }
                                            }
                                        }
                                        if (showAllSources && answer!!.sources.isNotEmpty()) {
                                            Spacer(Modifier.height(10.dp))
                                            Row(
                                                Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
                                                horizontalArrangement = Arrangement.spacedBy(8.dp),
                                            ) {
                                                answer!!.sources.forEachIndexed { index, source ->
                                                    Card(
                                                        onClick = { source.url?.let { url -> runCatching { uriHandler.openUri(url) } } },
                                                        modifier = Modifier.width(210.dp),
                                                        shape = RoundedCornerShape(14.dp),
                                                        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                                                        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
                                                        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                                                    ) {
                                                        Column(Modifier.padding(10.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                                                            NTText(
                                                                "${index + 1}. ${source.publisher.ifBlank { "NewsTally" }}",
                                                                translate = false,
                                                                style = MaterialTheme.typography.labelSmall,
                                                                color = MaterialTheme.colorScheme.primary,
                                                                fontWeight = FontWeight.Bold,
                                                                maxLines = 1,
                                                                overflow = TextOverflow.Ellipsis,
                                                            )
                                                            NTText(
                                                                source.title,
                                                                translate = false,
                                                                style = MaterialTheme.typography.bodySmall,
                                                                fontWeight = FontWeight.SemiBold,
                                                                maxLines = 2,
                                                                overflow = TextOverflow.Ellipsis,
                                                            )
                                                        }
                                                    }
                                                }
                                            }
                                        }
                                    }
                                    !loading -> NTText(
                                        "No AI overview was returned. Your NewsTally stories remain available in Stories.",
                                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                                        style = MaterialTheme.typography.bodySmall,
                                    )
                                }
                            }
                        }
                    }
                }

                if (selectedView != "AI") {
                    item {
                        Column(Modifier.fillMaxWidth().padding(top = 6.dp, bottom = 4.dp)) {
                            Row(
                                Modifier.fillMaxWidth().padding(horizontal = 16.dp),
                                verticalAlignment = Alignment.CenterVertically,
                            ) {
                                NTText("Stories", modifier = Modifier.weight(1f), style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.ExtraBold)
                                NTText(
                                    "${visibleArticles.size} results · " + (if (sortMode == "Latest") "Latest" else "Ranked"),
                                    translate = false,
                                    style = MaterialTheme.typography.labelSmall,
                                    color = MaterialTheme.colorScheme.primary,
                                    fontWeight = FontWeight.SemiBold,
                                )
                            }
                            NativeCategoryTabs(
                                items = categories + "Latest",
                                selected = if (sortMode == "Latest") "Latest" else selectedCategory,
                                modifier = Modifier.padding(horizontal = 12.dp, vertical = 4.dp),
                            ) { value ->
                                if (value == "Latest") sortMode = if (sortMode == "Latest") "Relevance" else "Latest"
                                else { selectedCategory = value; sortMode = "Relevance" }
                            }
                        }
                    }
                    if (visibleArticles.isEmpty() && !loading) {
                        item {
                            NTText(
                                if (articles.isEmpty()) "No matching NewsTally stories were found."
                                else "No stories match this topic. Choose another category.",
                                modifier = Modifier.padding(horizontal = 16.dp, vertical = 18.dp),
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                            )
                        }
                    } else if (visibleArticles.isNotEmpty()) {
                        val topResult = visibleArticles.first()
                        item(key = "search-top-" + topResult.id) {
                            GoogleResultCard(
                                article = topResult,
                                query = submittedQuery,
                                featured = selectedView == "All",
                                onClick = { onArticle(topResult) },
                            )
                            if (selectedView != "All") HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant, modifier = Modifier.padding(horizontal = 16.dp))
                        }
                        val searchPanels = NativeForYouIntelligence.buildStorylinePanels(visibleArticles, limit = 1)
                        if (searchPanels.isNotEmpty()) {
                            items(searchPanels, key = { "search-panel-" + it.id }) { panel ->
                                StorylinePanelCard(
                                    panel = panel,
                                    followed = false,
                                    relativeTime = ::timeLabel,
                                    onToggleFollow = {},
                                    onArticle = onArticle,
                                )
                            }
                        }
                        items(visibleArticles.drop(1), key = { "search-result-" + it.id }) { article ->
                            GoogleResultCard(
                                article = article,
                                query = submittedQuery,
                                featured = false,
                                onClick = { onArticle(article) },
                            )
                            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant, modifier = Modifier.padding(horizontal = 16.dp))
                        }
                    }
                    if (relatedSearches.isNotEmpty()) {
                        item {
                            Column(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                NTText("People also search for", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.ExtraBold)
                                Row(
                                    Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
                                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                                ) {
                                    relatedSearches.forEach { term ->
                                        Surface(
                                            onClick = { executeSearch(term) },
                                            shape = CircleShape,
                                            color = MaterialTheme.colorScheme.surface,
                                            border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
                                        ) {
                                            Row(
                                                Modifier.padding(horizontal = 12.dp, vertical = 8.dp),
                                                verticalAlignment = Alignment.CenterVertically,
                                                horizontalArrangement = Arrangement.spacedBy(6.dp),
                                            ) {
                                                Icon(Icons.Default.Search, contentDescription = null, modifier = Modifier.size(14.dp), tint = MaterialTheme.colorScheme.primary)
                                                NTText(term, translate = false, style = MaterialTheme.typography.labelLarge, fontWeight = FontWeight.Medium)
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                    if (hasMore || loadingMore) {
                        item {
                            Button(
                                onClick = { loadMore() },
                                enabled = !loadingMore,
                                shape = CircleShape,
                                modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 12.dp),
                            ) {
                                if (loadingMore) CircularProgressIndicator(modifier = Modifier.size(18.dp), strokeWidth = 2.dp, color = MaterialTheme.colorScheme.onPrimary)
                                else NTText("Load more results")
                            }
                        }
                    }
                }
            }
        }
    }
}

'''
    replace_between(app, "@Composable\nprivate fun SearchScreen(", "internal data class IndiaRegionOption(", new_search, "Google-inspired SearchScreen")

    # 5. Redesign LiveScreen (single header with LIVE badge, lead breaking card, timeline cards with thumbnails & location)
    new_live = r'''@Composable
private fun LiveScreen(repository: NewsTallyRepository, scrollToTopTick: Int = 0, onArticle: (NewsArticle) -> Unit) {
    val categories = listOf("All", "National", "World", "Business", "Sports", "Cricket", "Technology")
    var selectedCategory by remember { mutableStateOf("All") }
    var selectedState by remember { mutableStateOf("ALL") }
    var showStatePicker by remember { mutableStateOf(false) }
    val activeRegion = remember(selectedState) { INDIA_LIVE_REGIONS.firstOrNull { it.code == selectedState } ?: INDIA_LIVE_REGIONS.first() }
    var articles by remember { mutableStateOf(emptyList<NewsArticle>()) }
    var nextCursor by remember { mutableStateOf<String?>(null) }
    var generatedAt by remember { mutableStateOf("") }
    var loading by remember { mutableStateOf(true) }
    var loadingMore by remember { mutableStateOf(false) }
    var refreshing by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf("") }
    val listState = rememberLazyListState()
    LaunchedEffect(scrollToTopTick) {
        if (scrollToTopTick > 0) runCatching { listState.animateScrollToItem(0) }
    }
    val scope = rememberCoroutineScope()
    val isDark = MaterialTheme.colorScheme.background.luminance() < 0.5f

    fun refresh(showSpinner: Boolean = false) {
        scope.launch {
            if (articles.isEmpty() || showSpinner) loading = true else refreshing = true
            error = ""
            try {
                val page = repository.liveNews(category = selectedCategory, state = selectedState)
                articles = page.articles.distinctBy { it.id }
                nextCursor = page.nextCursor
                generatedAt = page.generatedAt
            } catch (exception: Exception) {
                error = exception.message ?: "Live news is temporarily unavailable."
            } finally {
                loading = false
                refreshing = false
            }
        }
    }

    fun loadMore() {
        val cursor = nextCursor ?: return
        if (loadingMore || loading || refreshing) return
        scope.launch {
            loadingMore = true
            try {
                val page = repository.liveNews(category = selectedCategory, cursor = cursor, state = selectedState)
                articles = (articles + page.articles).distinctBy { it.id }
                nextCursor = page.nextCursor
                if (page.generatedAt.isNotBlank()) generatedAt = page.generatedAt
            } catch (exception: Exception) {
                error = exception.message ?: "More live updates could not be loaded."
            } finally {
                loadingMore = false
            }
        }
    }

    LaunchedEffect(selectedCategory, selectedState) {
        articles = emptyList()
        nextCursor = null
        refresh(showSpinner = true)
    }

    // Refresh only while this screen is active.
    LaunchedEffect(selectedCategory, selectedState) {
        while (true) {
            kotlinx.coroutines.delay(120_000L)
            refresh(showSpinner = false)
        }
    }

    LaunchedEffect(listState, articles.size, nextCursor, loadingMore, loading) {
        snapshotFlow {
            val info = listState.layoutInfo
            (info.visibleItemsInfo.lastOrNull()?.index ?: 0) to info.totalItemsCount
        }.collect { (lastVisible, total) ->
            if (!loading && !loadingMore && nextCursor != null && total > 0 && lastVisible >= total - 4) {
                loadMore()
            }
        }
    }

    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        BrandHeader(
            onSearch = {},
            title = "Live News",
            showSearch = false,
            showNotifications = false,
            titleBadge = {
                Surface(
                    shape = CircleShape,
                    color = Color(0x22EF4444),
                    border = BorderStroke(1.dp, Color(0x66EF4444)),
                ) {
                    Row(
                        Modifier.padding(horizontal = 8.dp, vertical = 3.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(5.dp),
                    ) {
                        Box(Modifier.size(6.dp).clip(CircleShape).background(Color(0xFFEF4444)))
                        NTText("LIVE", color = Color(0xFFEF4444), fontSize = 10.sp, fontWeight = FontWeight.ExtraBold)
                    }
                }
            },
            trailingAction = {
                NtmIconAction(description = "Refresh live updates", onClick = { refresh(showSpinner = true) }) {
                    Icon(Icons.Default.Refresh, contentDescription = null, modifier = Modifier.size(21.dp), tint = MaterialTheme.colorScheme.onSurface)
                }
            },
        )
        // Compact live pulse & state selector strip
        Row(
            Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 8.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Icon(Icons.Default.Schedule, contentDescription = null, modifier = Modifier.size(14.dp), tint = MaterialTheme.colorScheme.onSurfaceVariant)
            NTText(
                if (generatedAt.isBlank()) "Updated just now · Auto 2m"
                else "Updated " + timeLabel(generatedAt) + " · Auto 2m",
                translate = false,
                style = MaterialTheme.typography.labelSmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
                modifier = Modifier.weight(1f),
            )
            Surface(
                onClick = { showStatePicker = true },
                shape = CircleShape,
                color = MaterialTheme.colorScheme.primaryContainer,
                border = BorderStroke(1.dp, MaterialTheme.colorScheme.primary.copy(alpha = 0.35f)),
            ) {
                Row(
                    Modifier.padding(horizontal = 10.dp, vertical = 5.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(4.dp),
                ) {
                    Icon(Icons.Default.LocationOn, contentDescription = null, modifier = Modifier.size(13.dp), tint = MaterialTheme.colorScheme.primary)
                    NTText(
                        if (selectedState == "ALL") "All States & UTs ▾" else activeRegion.short + " ▾",
                        translate = false,
                        style = MaterialTheme.typography.labelSmall,
                        fontWeight = FontWeight.Bold,
                        color = MaterialTheme.colorScheme.primary,
                    )
                }
            }
        }
        NativeCategoryTabs(
            items = categories,
            selected = selectedCategory,
            modifier = Modifier.fillMaxWidth().padding(horizontal = 10.dp),
        ) { selectedCategory = it }
        Row(
            Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()).padding(horizontal = 14.dp, vertical = 6.dp),
            horizontalArrangement = Arrangement.spacedBy(6.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            listOf("ALL", "DL", "MH", "UP", "KA", "TN", "WB", "GJ").forEach { code ->
                val region = INDIA_LIVE_REGIONS.firstOrNull { it.code == code } ?: return@forEach
                val active = selectedState == code
                Surface(
                    onClick = { selectedState = code },
                    shape = CircleShape,
                    color = if (active) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.surface,
                    border = if (active) null else BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
                ) {
                    NTText(
                        region.short,
                        translate = false,
                        modifier = Modifier.padding(horizontal = 11.dp, vertical = 5.dp),
                        style = MaterialTheme.typography.labelSmall,
                        fontWeight = FontWeight.Bold,
                        color = if (active) MaterialTheme.colorScheme.onPrimary else MaterialTheme.colorScheme.onSurface,
                    )
                }
            }
        }
        if (showStatePicker) {
            CompactRegionPickerDialog(
                regions = INDIA_LIVE_REGIONS,
                selectedCode = selectedState,
                onSelect = { selectedState = it },
                onDismiss = { showStatePicker = false },
            )
        }
        NtmDivider()
        if (refreshing) LinearRefresh()
        if (error.isNotBlank()) {
            NTText(error, modifier = Modifier.padding(horizontal = 16.dp, vertical = 7.dp), color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall)
        }
        when {
            loading -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator(color = MaterialTheme.colorScheme.primary) }
            articles.isEmpty() -> EmptyState(
                "No live updates right now",
                "NewsTally Desk will publish live verified updates here.",
            ) { refresh(showSpinner = true) }
            else -> LazyColumn(
                state = listState,
                modifier = Modifier.widthIn(max = 900.dp).fillMaxWidth().align(Alignment.CenterHorizontally),
                contentPadding = androidx.compose.foundation.layout.PaddingValues(top = 10.dp, bottom = 92.dp),
            ) {
                val lead = articles.first()
                item(key = "live-lead-" + lead.id) {
                    val catColor = newsCategoryColor(lead.category, isDark)
                    val locationTag = listOf(lead.district, lead.stateName.ifBlank { lead.state }).filter { it.isNotBlank() }.distinct().joinToString(", ")
                    Card(
                        onClick = { onArticle(lead) },
                        modifier = Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 4.dp),
                        shape = RoundedCornerShape(22.dp),
                        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                        border = BorderStroke(1.dp, Color(0x44EF4444)),
                        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                    ) {
                        Column(Modifier.fillMaxWidth()) {
                            if (!lead.image.isNullOrBlank()) {
                                NewsTallyImage(
                                    model = lead.image,
                                    contentDescription = lead.title,
                                    modifier = Modifier.fillMaxWidth().aspectRatio(16f / 9f),
                                )
                            }
                            Column(Modifier.fillMaxWidth().padding(15.dp)) {
                                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                    Surface(shape = CircleShape, color = Color(0x22EF4444)) {
                                        Row(
                                            Modifier.padding(horizontal = 8.dp, vertical = 3.dp),
                                            verticalAlignment = Alignment.CenterVertically,
                                            horizontalArrangement = Arrangement.spacedBy(4.dp),
                                        ) {
                                            Box(Modifier.size(6.dp).clip(CircleShape).background(Color(0xFFEF4444)))
                                            NTText(
                                                if (lead.isBreaking) "BREAKING" else "LATEST",
                                                color = Color(0xFFEF4444),
                                                fontSize = 10.sp,
                                                fontWeight = FontWeight.ExtraBold,
                                            )
                                        }
                                    }
                                    NTText(
                                        lead.category.uppercase(),
                                        translate = false,
                                        color = catColor,
                                        style = MaterialTheme.typography.labelSmall,
                                        fontWeight = FontWeight.ExtraBold,
                                    )
                                    Spacer(Modifier.weight(1f))
                                    NTText(
                                        timeLabel(lead.publishedAt),
                                        translate = false,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                                        style = MaterialTheme.typography.labelSmall,
                                    )
                                }
                                Spacer(Modifier.height(9.dp))
                                NTText(
                                    lead.title,
                                    translate = false,
                                    style = MaterialTheme.typography.titleLarge,
                                    fontWeight = FontWeight.ExtraBold,
                                    lineHeight = 27.sp,
                                )
                                if (lead.summary.isNotBlank()) {
                                    Spacer(Modifier.height(6.dp))
                                    NTText(
                                        lead.summary,
                                        translate = false,
                                        style = MaterialTheme.typography.bodyMedium,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                                        maxLines = 3,
                                        overflow = TextOverflow.Ellipsis,
                                    )
                                }
                                Spacer(Modifier.height(10.dp))
                                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                    if (locationTag.isNotBlank()) {
                                        Surface(shape = CircleShape, color = MaterialTheme.colorScheme.surfaceVariant) {
                                            Row(
                                                Modifier.padding(horizontal = 8.dp, vertical = 3.dp),
                                                verticalAlignment = Alignment.CenterVertically,
                                                horizontalArrangement = Arrangement.spacedBy(3.dp),
                                            ) {
                                                Icon(Icons.Default.LocationOn, contentDescription = null, modifier = Modifier.size(12.dp), tint = MaterialTheme.colorScheme.primary)
                                                NTText(locationTag, translate = false, fontSize = 10.sp, fontWeight = FontWeight.SemiBold, maxLines = 1)
                                            }
                                        }
                                    }
                                    NTText(
                                        lead.sourceLabel.ifBlank { "NewsTally Desk" },
                                        translate = false,
                                        style = MaterialTheme.typography.labelSmall,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                                        modifier = Modifier.weight(1f),
                                        maxLines = 1,
                                        overflow = TextOverflow.Ellipsis,
                                    )
                                    if (lead.readingTimeMinutes > 0) {
                                        NTText("${lead.readingTimeMinutes} min read", translate = false, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.primary, fontWeight = FontWeight.Bold)
                                    }
                                }
                            }
                        }
                    }
                }
                val livePanels = NativeForYouIntelligence.buildStorylinePanels(articles, limit = 2)
                if (livePanels.isNotEmpty()) {
                    item(key = "live-panels-hdr") {
                        NTText(
                            "DEVELOPING STORYLINES",
                            modifier = Modifier.padding(start = 16.dp, top = 14.dp, bottom = 4.dp),
                            style = MaterialTheme.typography.labelSmall,
                            color = MaterialTheme.colorScheme.primary,
                            fontWeight = FontWeight.ExtraBold,
                            letterSpacing = 0.7.sp,
                        )
                    }
                    items(livePanels, key = { "live-panel-" + it.id }) { panel ->
                        StorylinePanelCard(
                            panel = panel,
                            followed = false,
                            relativeTime = ::timeLabel,
                            onToggleFollow = {},
                            onArticle = onArticle,
                        )
                    }
                }
                if (articles.size > 1) {
                    item(key = "live-timeline-hdr") {
                        NTText(
                            "LIVE TIMELINE",
                            modifier = Modifier.padding(start = 16.dp, top = 14.dp, bottom = 6.dp),
                            style = MaterialTheme.typography.labelSmall,
                            color = MaterialTheme.colorScheme.primary,
                            fontWeight = FontWeight.ExtraBold,
                            letterSpacing = 0.7.sp,
                        )
                    }
                }
                items(articles.drop(1).size, key = { "live-item-" + articles[it + 1].id }) { relIdx ->
                    val article = articles[relIdx + 1]
                    val catColor = newsCategoryColor(article.category, isDark)
                    val nodeColor = if (article.isBreaking || relIdx < 2) Color(0xFFEF4444) else MaterialTheme.colorScheme.primary
                    val locationTag = listOf(article.district, article.stateName.ifBlank { article.state }).filter { it.isNotBlank() }.distinct().joinToString(", ")
                    Row(
                        Modifier.fillMaxWidth().height(androidx.compose.foundation.layout.IntrinsicSize.Min)
                            .padding(horizontal = 12.dp, vertical = 5.dp),
                        verticalAlignment = Alignment.Top,
                    ) {
                        Box(
                            Modifier.width(20.dp).fillMaxHeight(),
                            contentAlignment = Alignment.TopCenter,
                        ) {
                            Box(
                                Modifier.width(2.dp).fillMaxHeight()
                                    .background(MaterialTheme.colorScheme.outlineVariant),
                            )
                            Box(
                                Modifier.padding(top = 16.dp).size(11.dp)
                                    .background(nodeColor.copy(alpha = 0.22f), CircleShape)
                                    .padding(2.dp)
                                    .background(nodeColor, CircleShape),
                            )
                        }
                        Card(
                            onClick = { onArticle(article) },
                            modifier = Modifier.weight(1f).padding(start = 4.dp, bottom = 2.dp),
                            shape = RoundedCornerShape(18.dp),
                            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                            border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
                            elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                        ) {
                            Column(Modifier.fillMaxWidth().padding(13.dp)) {
                                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                    Surface(shape = CircleShape, color = catColor.copy(alpha = 0.14f)) {
                                        NTText(
                                            article.category.uppercase(),
                                            translate = false,
                                            modifier = Modifier.padding(horizontal = 8.dp, vertical = 3.dp),
                                            color = catColor,
                                            fontSize = 10.sp,
                                            fontWeight = FontWeight.ExtraBold,
                                        )
                                    }
                                    if (locationTag.isNotBlank()) {
                                        NTText(
                                            locationTag,
                                            translate = false,
                                            style = MaterialTheme.typography.labelSmall,
                                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                                            maxLines = 1,
                                            overflow = TextOverflow.Ellipsis,
                                            modifier = Modifier.weight(1f, fill = false),
                                        )
                                    }
                                    Spacer(Modifier.weight(1f))
                                    NTText(
                                        timeLabel(article.publishedAt),
                                        translate = false,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                                        style = MaterialTheme.typography.labelSmall,
                                    )
                                }
                                Spacer(Modifier.height(8.dp))
                                Row(horizontalArrangement = Arrangement.spacedBy(10.dp), verticalAlignment = Alignment.Top) {
                                    Column(Modifier.weight(1f)) {
                                        NTText(
                                            article.title,
                                            translate = false,
                                            style = MaterialTheme.typography.titleMedium,
                                            fontWeight = FontWeight.Bold,
                                            lineHeight = 23.sp,
                                        )
                                        if (article.summary.isNotBlank()) {
                                            Spacer(Modifier.height(5.dp))
                                            NTText(
                                                article.summary,
                                                translate = false,
                                                style = MaterialTheme.typography.bodySmall,
                                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                                maxLines = 2,
                                                overflow = TextOverflow.Ellipsis,
                                            )
                                        }
                                    }
                                    if (!article.image.isNullOrBlank()) {
                                        NewsTallyImage(
                                            model = article.image,
                                            contentDescription = article.title,
                                            modifier = Modifier.size(82.dp).clip(RoundedCornerShape(12.dp)),
                                        )
                                    }
                                }
                                Spacer(Modifier.height(8.dp))
                                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                                    NTText(
                                        article.sourceLabel.ifBlank { "NewsTally Desk" },
                                        translate = false,
                                        modifier = Modifier.weight(1f),
                                        style = MaterialTheme.typography.labelSmall,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                                    )
                                    if (article.sourceCount > 1) {
                                        NTText("${article.sourceCount} updates", translate = false, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.primary, fontWeight = FontWeight.Bold)
                                    } else if (article.readingTimeMinutes > 0) {
                                        NTText("${article.readingTimeMinutes} min", translate = false, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                                    }
                                }
                            }
                        }
                    }
                }
                if (loadingMore) {
                    item {
                        Box(Modifier.fillMaxWidth().padding(18.dp), contentAlignment = Alignment.Center) {
                            CircularProgressIndicator(modifier = Modifier.size(20.dp), strokeWidth = 2.dp)
                        }
                    }
                }
                if (nextCursor != null) {
                    item {
                        TextButton(onClick = { loadMore() }, enabled = !loadingMore, modifier = Modifier.fillMaxWidth()) {
                            NTText("Load earlier updates")
                        }
                    }
                }
            }
        }
    }
}

'''
    replace_between(app, "@Composable\nprivate fun LiveScreen(", "@Composable\nprivate fun AskNewsTallyScreen(", new_live, "Redesigned LiveScreen")

    # 6. Contextual BrandHeader titles on Ask, Notifications, and Profile screens
    replace_exact(
        app,
        """    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        BrandHeader(onSearch = {})
        Column(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 12.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    NTText("NewsTally AI",""",
        """    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        BrandHeader(onSearch = {}, title = "Ask NewsTally AI", showSearch = false, showNotifications = false)
        Column(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 10.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    NTText("NewsTally AI",""",
        "AskNewsTallyScreen contextual header",
    )
    replace_exact(
        app,
        """    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        BrandHeader(onSearch = {})
        Column(Modifier.padding(horizontal = 16.dp, vertical = 12.dp)) {
            NTText("Notifications",""",
        """    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        BrandHeader(onSearch = {}, title = "Notifications", showSearch = false, showNotifications = false)
        Column(Modifier.padding(horizontal = 16.dp, vertical = 10.dp)) {
            NTText("Notifications",""",
        "NotificationsScreen contextual header",
    )
    replace_exact(
        app,
        """    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        BrandHeader(onSearch = {})
        LazyColumn(state = profileListState,""",
        """    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        BrandHeader(onSearch = {}, title = "Profile", showSearch = false, showNotifications = false)
        LazyColumn(state = profileListState,""",
        "ProfileScreen contextual header",
    )
    print("Patched NewsTallyApp.kt -> pager swipe, 3-dots drawer, profile photo nav, Live & Search redesigns, contextual headers")


def patch_subscreen_headers(repo: Path) -> None:
    ui = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app" / "ui"

    # NativeDiscoveryScreens.kt
    disc = ui / "NativeDiscoveryScreens.kt"
    replace_exact(
        disc,
        "import androidx.compose.material.icons.filled.Menu\n",
        "import androidx.compose.material.icons.filled.MoreVert\n",
        "NativeDiscoveryScreens MoreVert import",
    )
    replace_exact(
        disc,
        """            IconButton(onClick = openDrawer) {
                Icon(
                    Icons.Default.Menu,
                    contentDescription = "Open navigation menu",
                    tint = MaterialTheme.colorScheme.onSurface,
                )
            }""",
        """            IconButton(onClick = openDrawer) {
                Icon(
                    Icons.Default.MoreVert,
                    contentDescription = "Open menu",
                    tint = MaterialTheme.colorScheme.onSurface,
                )
            }""",
        "NTquick MoreVert trigger",
    )
    replace_exact(
        disc,
        """@Composable
fun NativeBrandHeader() {
    val openDrawer = LocalOpenNavigationDrawer.current
    Surface(color = MaterialTheme.colorScheme.surface, shadowElevation = 0.dp) {
        Row(Modifier.fillMaxWidth().height(56.dp).padding(horizontal = 8.dp), verticalAlignment = Alignment.CenterVertically) {
            IconButton(onClick = openDrawer, modifier = Modifier.size(40.dp)) {
                Icon(Icons.Default.Menu, contentDescription = "Open navigation menu", modifier = Modifier.size(22.dp), tint = MaterialTheme.colorScheme.onSurface)
            }
            NewsTallyWordmark(fontSize = 26.sp, modifier = Modifier.padding(start = 4.dp))
            Spacer(Modifier.weight(1f))
        }
    }
}""",
        """@Composable
fun NativeBrandHeader(title: String? = null) {
    val openDrawer = LocalOpenNavigationDrawer.current
    Surface(color = MaterialTheme.colorScheme.background, shadowElevation = 0.dp) {
        Column(Modifier.fillMaxWidth()) {
            Row(Modifier.fillMaxWidth().height(58.dp).padding(horizontal = 8.dp), verticalAlignment = Alignment.CenterVertically) {
                IconButton(onClick = openDrawer, modifier = Modifier.size(40.dp)) {
                    Icon(Icons.Default.MoreVert, contentDescription = "Open menu", modifier = Modifier.size(22.dp), tint = MaterialTheme.colorScheme.onSurface)
                }
                if (title.isNullOrBlank()) {
                    NewsTallyWordmark(fontSize = 24.sp, modifier = Modifier.padding(start = 4.dp))
                } else {
                    NTText(
                        title,
                        style = MaterialTheme.typography.titleLarge,
                        fontWeight = FontWeight.ExtraBold,
                        color = MaterialTheme.colorScheme.onSurface,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                        modifier = Modifier.padding(start = 4.dp),
                    )
                }
                Spacer(Modifier.weight(1f))
            }
            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
        }
    }
}""",
        "NativeBrandHeader contextual title + MoreVert",
    )
    replace_exact(
        disc,
        """        NativeBrandHeader()
        Column(Modifier.padding(horizontal = 16.dp, vertical = 12.dp)) {
            NTText("NewsTally Videos",""",
        """        NativeBrandHeader("Videos")
        Column(Modifier.padding(horizontal = 16.dp, vertical = 12.dp)) {
            NTText("NewsTally Videos",""",
        "Videos header",
    )
    replace_exact(
        disc,
        """        NativeBrandHeader()
        Column(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 14.dp)) {
            NTText("Daybook Archive",""",
        """        NativeBrandHeader("Daybook")
        Column(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 14.dp)) {
            NTText("Daybook Archive",""",
        "Daybook header",
    )
    replace_exact(
        disc,
        """        NativeBrandHeader()
        Column(Modifier.padding(horizontal = 16.dp, vertical = 12.dp)) {
            NTText(
                when (mode) {
                    "trending" -> "Trending 10"
                    "headlines" -> "Top 50 Headlines\"""",
        """        NativeBrandHeader(
            when (mode) {
                "trending" -> "Trending 10"
                "headlines" -> "Top 50"
                else -> "Year in Review"
            },
        )
        Column(Modifier.padding(horizontal = 16.dp, vertical = 12.dp)) {
            NTText(
                when (mode) {
                    "trending" -> "Trending 10"
                    "headlines" -> "Top 50 Headlines\"""",
        "Collections header",
    )
    replace_exact(
        disc,
        """        NativeBrandHeader()
        Column(Modifier.fillMaxWidth().padding(horizontal = 18.dp, vertical = 14.dp)) {
            NTText("Your news, your choice",""",
        """        NativeBrandHeader("Followed Topics")
        Column(Modifier.fillMaxWidth().padding(horizontal = 18.dp, vertical = 14.dp)) {
            NTText("Your news, your choice",""",
        "Topics header",
    )
    replace_exact(
        disc,
        """        NativeBrandHeader()
        Column(Modifier.padding(horizontal = 16.dp, vertical = 12.dp)) {
            NTText("Your Library",""",
        """        NativeBrandHeader("Your Library")
        Column(Modifier.padding(horizontal = 16.dp, vertical = 12.dp)) {
            NTText("Your Library",""",
        "Library header",
    )
    replace_exact(
        disc,
        """fun NativeMoreScreen(onOpen: (String) -> Unit) {
    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        NativeBrandHeader()""",
        """fun NativeMoreScreen(onOpen: (String) -> Unit) {
    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        NativeBrandHeader("More")""",
        "More header",
    )

    # NativeMoreFeatureScreens.kt
    feat = ui / "NativeMoreFeatureScreens.kt"
    replace_exact(
        feat,
        """        NativeBrandHeader()
        Column(Modifier.padding(horizontal = 16.dp, vertical = 12.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    NTText("Weather",""",
        """        NativeBrandHeader("Weather")
        Column(Modifier.padding(horizontal = 16.dp, vertical = 12.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    NTText("Weather",""",
        "Weather header",
    )
    replace_exact(
        feat,
        """        NativeBrandHeader()
        Column(Modifier.padding(horizontal = 16.dp, vertical = 12.dp)) {
            NTText("NewsTally Education",""",
        """        NativeBrandHeader("Education")
        Column(Modifier.padding(horizontal = 16.dp, vertical = 12.dp)) {
            NTText("NewsTally Education",""",
        "Education header",
    )
    replace_exact(
        feat,
        """        NativeBrandHeader()
        Column(Modifier.padding(horizontal = 16.dp, vertical = 12.dp)) {
            NTText("India News Map",""",
        """        NativeBrandHeader("India Map")
        Column(Modifier.padding(horizontal = 16.dp, vertical = 12.dp)) {
            NTText("India News Map",""",
        "India Map header",
    )
    replace_exact(
        feat,
        """        NativeBrandHeader()
        Column(Modifier.padding(18.dp)) {
            NTText("News Alerts",""",
        """        NativeBrandHeader("News Alerts")
        Column(Modifier.padding(18.dp)) {
            NTText("News Alerts",""",
        "Alerts header",
    )
    replace_exact(
        feat,
        """fun NativeInfoScreen(title: String, message: String) {
    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        NativeBrandHeader()""",
        """fun NativeInfoScreen(title: String, message: String) {
    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        NativeBrandHeader(title)""",
        "Info header",
    )

    # NativeSupportScreens.kt
    sup = ui / "NativeSupportScreens.kt"
    replace_exact(
        sup,
        """    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        NativeBrandHeader()
        LazyColumn(contentPadding = androidx.compose.foundation.layout.PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            item {
                NTText("NewsTally Help Centre\"""",
        """    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        NativeBrandHeader("Help Centre")
        LazyColumn(contentPadding = androidx.compose.foundation.layout.PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            item {
                NTText("NewsTally Help Centre\"""",
        "Help header",
    )
    replace_exact(
        sup,
        """    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        NativeBrandHeader()
        LazyColumn(contentPadding = androidx.compose.foundation.layout.PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {""",
        """    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        NativeBrandHeader("About NewsTally")
        LazyColumn(contentPadding = androidx.compose.foundation.layout.PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {""",
        "About header",
    )
    replace_exact(
        sup,
        """    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        NativeBrandHeader()
        LazyColumn(contentPadding = androidx.compose.foundation.layout.PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            item {
                NTText("Report a problem\"""",
        """    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        NativeBrandHeader("Report a Bug")
        LazyColumn(contentPadding = androidx.compose.foundation.layout.PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            item {
                NTText("Report a problem\"""",
        "Bug report header",
    )

    # NativeAutheNTVaultScreen.kt
    vault = ui / "NativeAutheNTVaultScreen.kt"
    replace_exact(
        vault,
        "        NativeBrandHeader()\n",
        '        NativeBrandHeader("autheNT Vault")\n',
        "autheNT Vault header",
    )

    # NativeWidgetSettingsScreen.kt
    wset = ui / "NativeWidgetSettingsScreen.kt"
    replace_exact(
        wset,
        "        NativeBrandHeader()\n",
        '        NativeBrandHeader("Widgets")\n',
        "Widgets header",
    )

    print("Patched all sub-screen headers -> contextual titles + MoreVert three-dots trigger")


def patch_widgets_blue_logo(repo: Path) -> None:
    widgets_kt = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app" / "widgets" / "NewsTallyWidgets.kt"
    cfg_kt = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app" / "widgets" / "NewsTallyWidgetConfigActivity.kt"
    if widgets_kt.is_file():
        replace_exact(
            widgets_kt,
            """private fun widgetLogoDrawable(prefs: NewsTallyWidgetPrefs): Int = when {
    prefs.accent == "monochrome" && prefs.themeMode == "dark" -> R.drawable.ic_nt_logo_white
    prefs.accent == "monochrome" -> R.drawable.ic_nt_logo_dark
    prefs.accent == "navy" && prefs.themeMode == "dark" -> R.drawable.ic_nt_logo_white
    prefs.themeMode == "dark" -> R.drawable.ic_nt_logo_white
    else -> R.drawable.ic_nt_logo_blue
}""",
            """private fun widgetLogoDrawable(prefs: NewsTallyWidgetPrefs): Int = when {
    prefs.accent == "monochrome" && prefs.themeMode == "dark" -> R.drawable.ic_nt_logo_white
    prefs.accent == "monochrome" -> R.drawable.ic_nt_logo_dark
    else -> R.drawable.ic_nt_logo_blue
}""",
            "NewsTallyWidgets dark blue logo",
        )
        print("Patched NewsTallyWidgets.kt -> keep NT brand blue logo in dark mode unless monochrome")
    if cfg_kt.is_file():
        replace_exact(
            cfg_kt,
            'if (prefs.themeMode == "dark" && prefs.accent != "red") R.drawable.ic_nt_logo_white else R.drawable.ic_nt_logo_blue',
            'if (prefs.themeMode == "dark" && prefs.accent == "monochrome") R.drawable.ic_nt_logo_white else R.drawable.ic_nt_logo_blue',
            "WidgetConfig preview 1 blue logo",
        )
        replace_exact(
            cfg_kt,
            'painter = painterResource(if (prefs.themeMode == "dark") R.drawable.ic_nt_logo_white else R.drawable.ic_nt_logo_blue),',
            'painter = painterResource(if (prefs.themeMode == "dark" && prefs.accent == "monochrome") R.drawable.ic_nt_logo_white else R.drawable.ic_nt_logo_blue),',
            "WidgetConfig preview 2 blue logo",
        )
        print("Patched NewsTallyWidgetConfigActivity.kt -> keep NT brand blue logo in dark mode previews")


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_ux_polish_v2.py <private-repo-root>")
    repo = Path(sys.argv[1]).resolve()
    patch_theme(repo)
    patch_app_kt(repo)
    patch_subscreen_headers(repo)
    patch_widgets_blue_logo(repo)
    print("ALL ux-polish-v2 patches applied successfully.")


if __name__ == "__main__":
    main()
