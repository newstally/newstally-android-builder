#!/usr/bin/env python3
"""
Upgrade NewsTally Android:
1. Google-style Search pill widget (fixed: ONLY NT notification logo + search + AI, zero news articles)
   and full scrollable NewsTally Feed widget with exact NT notification logo.
2. Per-widget native Android long-press settings Activity (NewsTallyWidgetConfigActivity).
3. Improved Bottom Navigation with active pill indicator, crisp Live broadcast icon, and custom NTquick logo.
4. Real flagship news-app Profile & Settings page (clean reader card, stats strip, grouped preferences, collapsible sign-in).
"""

from pathlib import Path
import shutil
import sys


def replace_exact(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{path.name}: expected 1 match for [{label}], found {count}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_widgets_nav_profile.py <private-repo-root>")

    repo = Path(sys.argv[1]).resolve()
    main_dir = repo / "native-android" / "app" / "src" / "main"
    res = main_dir / "res"
    java_app = main_dir / "java" / "in" / "newstally" / "app"
    files_dir = Path(__file__).resolve().parent / "files"

    # 1. Copy vector drawables and widget XML metadata
    for sub in ("drawable", "xml"):
        src_dir = files_dir / "res" / sub
        dst_dir = res / sub
        dst_dir.mkdir(parents=True, exist_ok=True)
        for item in sorted(src_dir.iterdir()):
            if item.is_file():
                shutil.copyfile(item, dst_dir / item.name)
                print(f"Copied res/{sub}/{item.name}")

    # 2. Copy upgraded/new Kotlin files
    shutil.copyfile(files_dir / "kotlin" / "NewsTallyWidgetConfig.kt", java_app / "widgets" / "NewsTallyWidgetConfig.kt")
    shutil.copyfile(files_dir / "kotlin" / "NewsTallyWidgets.kt", java_app / "widgets" / "NewsTallyWidgets.kt")
    shutil.copyfile(files_dir / "kotlin" / "NewsTallyWidgetConfigActivity.kt", java_app / "widgets" / "NewsTallyWidgetConfigActivity.kt")
    shutil.copyfile(files_dir / "kotlin" / "NativeWidgetRefreshWorker.kt", java_app / "widgets" / "NativeWidgetRefreshWorker.kt")
    shutil.copyfile(files_dir / "kotlin" / "NativeWidgetSettingsScreen.kt", java_app / "ui" / "NativeWidgetSettingsScreen.kt")
    shutil.copyfile(files_dir / "kotlin" / "NativeProfileHub.kt", java_app / "ui" / "NativeProfileHub.kt")
    print("Installed upgraded widget & Profile hub Kotlin files.")

    # 3. AndroidManifest.xml: register NewsTallyWidgetConfigActivity for long-press Edit
    manifest = main_dir / "AndroidManifest.xml"
    replace_exact(
        manifest,
        '        <receiver android:name=".widgets.NewsTallySearchWidgetReceiver"',
        '        <activity\n'
        '            android:name=".widgets.NewsTallyWidgetConfigActivity"\n'
        '            android:exported="true"\n'
        '            android:label="Widget Settings"\n'
        '            android:theme="@style/Theme.NewsTally">\n'
        '            <intent-filter>\n'
        '                <action android:name="android.appwidget.action.APPWIDGET_CONFIGURE" />\n'
        '            </intent-filter>\n'
        '        </activity>\n'
        '        <receiver android:name=".widgets.NewsTallySearchWidgetReceiver"',
        "Manifest widget configure activity",
    )
    print("Patched AndroidManifest.xml")

    # 4. NewsTallyRepository.kt: add cachedLiveWidgetFeed() & refreshLiveWidgetFeed()
    repo_kt = java_app / "data" / "NewsTallyRepository.kt"
    replace_exact(
        repo_kt,
        '    suspend fun cachedHomeFeed(category: String = "All"): NewsFeedPage? {',
        '    private val liveWidgetCacheKey = stringPreferencesKey("widget_live_feed_cache")\n\n'
        '    suspend fun cachedLiveWidgetFeed(): List<NewsArticle>? {\n'
        '        val saved = context.newsTallyStore.data.first()[liveWidgetCacheKey] ?: return null\n'
        '        return runCatching {\n'
        '            JSONObject(saved).articleArray().map { it.copy(isLiveNews = true) }\n'
        '        }.getOrNull()\n'
        '    }\n\n'
        '    suspend fun refreshLiveWidgetFeed(): List<NewsArticle> {\n'
        '        val page = liveNews(category = "All")\n'
        '        val saved = JSONObject().put("items", JSONArray().apply {\n'
        '            page.articles.take(20).forEach { put(it.toJson()) }\n'
        '        })\n'
        '        context.newsTallyStore.edit { it[liveWidgetCacheKey] = saved.toString() }\n'
        '        return page.articles\n'
        '    }\n\n'
        '    suspend fun cachedHomeFeed(category: String = "All"): NewsFeedPage? {',
        "Repository live widget cache helpers",
    )
    print("Patched NewsTallyRepository.kt")

    # 5. NativeDiscoveryScreens.kt: show crisp NTquick logo in NTquick Shorts header
    discovery = java_app / "ui" / "NativeDiscoveryScreens.kt"
    replace_exact(
        discovery,
        '''            NTText(
                "NTquick",
                color = MaterialTheme.colorScheme.onSurface,
                fontWeight = FontWeight.ExtraBold,
                style = MaterialTheme.typography.titleLarge,
            )''',
        '''            Row(
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Icon(
                    painter = androidx.compose.ui.res.painterResource(id = `in`.newstally.app.R.drawable.ic_ntquick_filled),
                    contentDescription = null,
                    tint = MaterialTheme.colorScheme.primary,
                    modifier = Modifier.size(23.dp),
                )
                NTText(
                    "NTquick",
                    color = MaterialTheme.colorScheme.onSurface,
                    fontWeight = FontWeight.ExtraBold,
                    style = MaterialTheme.typography.titleLarge,
                )
            }''',
        "NTquick logo in Shorts header",
    )
    print("Patched NativeDiscoveryScreens.kt")

    # 6. NewsTallyApp.kt: handle ask/home deep links, upgrade Bottom Nav + Live & NTquick icons, redesign ProfileScreen
    app_kt = java_app / "ui" / "NewsTallyApp.kt"
    replace_exact(
        app_kt,
        'import `in`.newstally.app.data.AiAnswer\n',
        'import androidx.compose.ui.res.painterResource\n'
        'import `in`.newstally.app.R\n'
        'import `in`.newstally.app.data.AiAnswer\n',
        "NewsTallyApp painterResource and R imports",
    )
    replace_exact(
        app_kt,
        '            destination == "search" -> tab = AppTab.SEARCH\n',
        '            destination == "home" -> tab = AppTab.HOME\n'
        '            destination == "ask" -> tab = AppTab.ASK\n'
        '            destination == "search" -> tab = AppTab.SEARCH\n',
        "Deep links for home and ask from widgets",
    )
    replace_exact(
        app_kt,
        '                        label = { NTText("Live News", style = MaterialTheme.typography.bodyMedium) }, selected = tab == AppTab.LIVE,\n'
        '                        onClick = { navigateTo(AppTab.LIVE) },\n'
        '                        icon = { Icon(if (tab == AppTab.LIVE) Icons.Filled.Bolt else Icons.Outlined.Bolt, contentDescription = null) },',
        '                        label = { NTText("Live News", style = MaterialTheme.typography.bodyMedium) }, selected = tab == AppTab.LIVE,\n'
        '                        onClick = { navigateTo(AppTab.LIVE) },\n'
        '                        icon = { Icon(painter = painterResource(if (tab == AppTab.LIVE) R.drawable.ic_live_broadcast_filled else R.drawable.ic_live_broadcast), contentDescription = null, modifier = Modifier.size(22.dp)) },',
        "Drawer Live broadcast icon",
    )
    replace_exact(
        app_kt,
        '                        label = { NTText("NTquick", style = MaterialTheme.typography.bodyMedium) }, selected = tab == AppTab.SHORTS,\n'
        '                        onClick = { navigateTo(AppTab.SHORTS) },\n'
        '                        icon = { Icon(if (tab == AppTab.SHORTS) Icons.Filled.PlayArrow else Icons.Outlined.PlayArrow, contentDescription = null) },',
        '                        label = { NTText("NTquick", style = MaterialTheme.typography.bodyMedium) }, selected = tab == AppTab.SHORTS,\n'
        '                        onClick = { navigateTo(AppTab.SHORTS) },\n'
        '                        icon = { Icon(painter = painterResource(if (tab == AppTab.SHORTS) R.drawable.ic_ntquick_filled else R.drawable.ic_ntquick_logo), contentDescription = null, modifier = Modifier.size(22.dp)) },',
        "Drawer NTquick logo",
    )
    replace_exact(
        app_kt,
        '''    Column(
        modifier = modifier.fillMaxWidth().background(MaterialTheme.colorScheme.surface),
    ) {
        NtmDivider()
        Row(
            Modifier.fillMaxWidth().height(64.dp).padding(horizontal = 7.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            CompactNavigationItem(Icons.Filled.Home, Icons.Outlined.Home, "Home", tab == AppTab.HOME, onHome)
            CompactNavigationItem(Icons.Filled.Bolt, Icons.Outlined.Bolt, "Live", tab == AppTab.LIVE, onLive)
            CompactNavigationItem(Icons.Filled.Search, Icons.Outlined.Search, "Search", tab == AppTab.SEARCH, onSearch)
            CompactNavigationItem(Icons.Filled.PlayArrow, Icons.Outlined.PlayArrow, "NTquick", tab == AppTab.SHORTS, onShorts)
            CompactNavigationItem(Icons.Filled.Person, Icons.Outlined.Person, "More", moreSelected, onProfile)
        }
    }
}

@Composable
private fun RowScope.CompactNavigationItem(
    icon: ImageVector,
    unselectedIcon: ImageVector,
    label: String,
    selected: Boolean,
    onClick: () -> Unit,
) {
    Column(
        Modifier.weight(1f).fillMaxHeight()
            .clickable(onClick = onClick)
            .padding(vertical = 8.dp).heightIn(min = 48.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.Center,
    ) {
        Icon(
            if (selected) icon else unselectedIcon,
            contentDescription = label,
            modifier = Modifier.size(22.dp),
            tint = if (selected) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurfaceVariant,
        )
        Spacer(Modifier.height(3.dp))
        NTText(
            label,
            fontSize = 11.sp,
            lineHeight = 14.sp,
            fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
            color = if (selected) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurfaceVariant,
            maxLines = 1,
        )
    }
}''',
        '''    Column(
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
            CompactNavigationItem(Icons.Filled.Person, Icons.Outlined.Person, "Profile", moreSelected, onProfile)
        }
    }
}

@Composable
private fun RowScope.CompactNavigationItem(
    icon: ImageVector,
    unselectedIcon: ImageVector,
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
            Icon(
                if (selected) icon else unselectedIcon,
                contentDescription = label,
                modifier = Modifier.size(21.dp),
                tint = if (selected) activeTint else inactiveTint,
            )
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

@Composable
private fun RowScope.CompactNavigationDrawableItem(
    selectedRes: Int,
    unselectedRes: Int,
    label: String,
    selected: Boolean,
    isLive: Boolean = false,
    onClick: () -> Unit,
) {
    val activeTint = if (isLive) Color(0xFFDC2626) else MaterialTheme.colorScheme.primary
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
            Icon(
                painter = painterResource(if (selected) selectedRes else unselectedRes),
                contentDescription = label,
                modifier = Modifier.size(22.dp),
                tint = if (selected) activeTint else inactiveTint,
            )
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
}''',
        "Improved Bottom Navigation with pill, Live broadcast icon, and NTquick logo",
    )

    # Redesign ProfileScreen header/settings layout cleanly while keeping auth & CI checks intact
    replace_exact(
        app_kt,
        '    var languagePickerOpen by remember { mutableStateOf(false) }\n',
        '    var languagePickerOpen by remember { mutableStateOf(false) }\n'
        '    var showAuthForm by remember { mutableStateOf(false) }\n'
        '    var followedTopicsCount by remember { mutableStateOf(0) }\n',
        "ProfileScreen UI states",
    )
    replace_exact(
        app_kt,
        '            savedCount = NativeSettingsStore.savedArticleIds(context).size\n',
        '            savedCount = NativeSettingsStore.savedArticleIds(context).size\n'
        '            followedTopicsCount = runCatching { NativeSettingsStore.followedTopics(context).size }.getOrDefault(0)\n',
        "ProfileScreen load followedTopicsCount",
    )
    replace_exact(
        app_kt,
        '''                Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(14.dp),
                    ) {
                        val profilePhoto = user?.photoUrl?.toString().orEmpty()
                        Box(
                            modifier = Modifier
                                .size(76.dp)
                                .clip(CircleShape)
                                .background(MaterialTheme.colorScheme.surfaceVariant),
                            contentAlignment = Alignment.Center,
                        ) {
                            if (profilePhoto.isNotBlank()) {
                                SubcomposeAsyncImage(
                                    model = profilePhoto,
                                    contentDescription = "Profile photo",
                                    modifier = Modifier.fillMaxSize().clip(CircleShape),
                                    contentScale = ContentScale.Crop,
                                )
                            } else {
                                Icon(Icons.Default.Person, contentDescription = null, modifier = Modifier.size(38.dp), tint = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                        }
                        Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                            NTText(
                                user?.displayName?.takeIf { it.isNotBlank() } ?: if (user != null) "NewsTally Reader" else "Your NewsTally",
                                style = MaterialTheme.typography.headlineSmall,
                                fontWeight = FontWeight.ExtraBold,
                                maxLines = 2,
                            )
                            NTText(
                                user?.email ?: "Sign in to sync your NewsTally library",
                                style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                maxLines = 2,
                            )
                            NTText(
                                if (user != null) "NewsTally account" else "Your personal news space",
                                style = MaterialTheme.typography.labelSmall,
                                color = MaterialTheme.colorScheme.primary,
                                fontWeight = FontWeight.Bold,
                            )
                        }
                    }
                    Column(
                        Modifier.fillMaxWidth().padding(vertical = 14.dp),
                        verticalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        NTText("Appearance", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                        NTText("Choose how NewsTally looks on this device.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        NativeCategoryTabs(
                            items = listOf("System", "Light", "Dark"),
                            selected = when (themeMode) { "light" -> "Light"; "dark" -> "Dark"; else -> "System" },
                            modifier = Modifier.fillMaxWidth(),
                        ) { value -> onThemeModeChange(value.lowercase()) }
                    }
                    NtmDivider()
                    Column(
                        Modifier.fillMaxWidth().padding(vertical = 14.dp),
                        verticalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        NTText("App language", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                        NTText(
                            "Current language",
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                        )
                        NTText(
                            NewsTallyLanguages.label(languageCode),
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                        )
                        OutlinedButton(
                            onClick = { languagePickerOpen = true },
                            modifier = Modifier.fillMaxWidth(),
                        ) {
                            NTText(
                                if (languagePreference == "auto") "Automatic · Device language"
                                else NewsTallyLanguages.label(languagePreference)
                            )
                        }
                        NTText(
                            "Static app interface labels are included in this installation. News headlines and article content remain exactly as published by NewsTally.",
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                        )
                    }
                    if (languagePickerOpen) {
                        NativeLanguagePickerDialog(
                            selectedLanguageTag = languagePreference,
                            onLanguageSelected = { preference ->
                                onLanguageChange(preference)
                                languagePickerOpen = false
                            },
                            onDismiss = { languagePickerOpen = false },
                        )
                    }
                    NTText(
                        appCheckStatus,
                        color = when {
                            appCheckStatus.contains("ready", true) -> MaterialTheme.colorScheme.primary
                            appCheckStatus.contains("checking", true) -> MaterialTheme.colorScheme.onSurfaceVariant
                            else -> MaterialTheme.colorScheme.onSurfaceVariant
                        },
                        style = MaterialTheme.typography.bodySmall,
                    )
                    if (auth == null) {
                        TextButton(
                            onClick = { accountRetry += 1 },
                            modifier = Modifier.align(Alignment.Start),
                        ) { NTText("Retry account connection") }
                    }
                    if (auth != null && !appCheckReady && !appCheckStatus.contains("checking", true)) {
                        TextButton(
                            onClick = {
                                scope.launch {
                                    appCheckStatus = "Checking device security…"
                                    try {
                                        nativeAuth.verifyAppCheckToken()
                                        appCheckReady = true
                                        appCheckStatus = "Device security verification ready."
                                    } catch (exception: Exception) {
                                        appCheckReady = false
                                        appCheckStatus = "Device verification is unavailable. You can still sign in."
                                    }
                                }
                            },
                            modifier = Modifier.align(Alignment.Start),
                        ) { NTText("Retry device verification") }
                    }
                    if (user != null) {
                        NTText(user?.displayName ?: user?.email ?: "NewsTally Reader", translate = false, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                        NTText(user?.email.orEmpty(), translate = false, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        Button(onClick = {
                            user?.uid?.let { NativePushManager.unregister(context, it) }
                            nativeAuth.signOut()
                            NativeLibrarySync.stop()
                            user = null
                            message = "Signed out."
                        }) { NTText("Sign out") }
                    } else {
                        NTText(
                            if (createAccount) "Create your free NewsTally account" else "Welcome back to NewsTally",
                            style = MaterialTheme.typography.titleLarge,
                            fontWeight = FontWeight.Bold,
                        )
                        NTText(
                            "Save stories and keep your reading synced across devices.",
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            style = MaterialTheme.typography.bodySmall,
                        )
                        NativeCategoryTabs(
                            items = listOf("Sign in", "Create account"),
                            selected = if (createAccount) "Create account" else "Sign in",
                            modifier = Modifier.fillMaxWidth(),
                        ) { createAccount = it == "Create account" }''',
        '''                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
                    // Clean flagship news-app reader profile header card
                    Card(
                        modifier = Modifier.fillMaxWidth(),
                        shape = RoundedCornerShape(20.dp),
                        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.75f)),
                        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                    ) {
                        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(13.dp),
                            ) {
                                val profilePhoto = user?.photoUrl?.toString().orEmpty()
                                val initial = (user?.displayName ?: user?.email ?: "N").trim().firstOrNull()?.uppercaseChar()?.toString() ?: "N"
                                Box(
                                    modifier = Modifier
                                        .size(62.dp)
                                        .clip(CircleShape)
                                        .background(MaterialTheme.colorScheme.primaryContainer),
                                    contentAlignment = Alignment.Center,
                                ) {
                                    if (profilePhoto.isNotBlank()) {
                                        SubcomposeAsyncImage(
                                            model = profilePhoto,
                                            contentDescription = "Profile photo",
                                            modifier = Modifier.fillMaxSize().clip(CircleShape),
                                            contentScale = ContentScale.Crop,
                                        )
                                    } else {
                                        NTText(
                                            if (user != null) initial else "NT",
                                            translate = false,
                                            style = MaterialTheme.typography.titleLarge,
                                            fontWeight = FontWeight.ExtraBold,
                                            color = MaterialTheme.colorScheme.primary,
                                        )
                                    }
                                }
                                Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                                    NTText(
                                        user?.displayName?.takeIf { it.isNotBlank() } ?: if (user != null) "NewsTally Reader" else "Guest Reader",
                                        translate = false,
                                        style = MaterialTheme.typography.titleMedium,
                                        fontWeight = FontWeight.ExtraBold,
                                        maxLines = 1,
                                    )
                                    NTText(
                                        user?.email ?: "Sign in to sync saved stories & topics",
                                        style = MaterialTheme.typography.labelSmall,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                                        maxLines = 1,
                                    )
                                    Surface(
                                        shape = CircleShape,
                                        color = MaterialTheme.colorScheme.primary.copy(alpha = 0.12f),
                                    ) {
                                        NTText(
                                            if (user != null) "Cloud Synced" else "NewsTally Account",
                                            modifier = Modifier.padding(horizontal = 8.dp, vertical = 2.dp),
                                            fontSize = 10.sp,
                                            fontWeight = FontWeight.Bold,
                                            color = MaterialTheme.colorScheme.primary,
                                        )
                                    }
                                }
                            }
                            if (user != null) {
                                OutlinedButton(
                                    onClick = {
                                        user?.uid?.let { NativePushManager.unregister(context, it) }
                                        nativeAuth.signOut()
                                        NativeLibrarySync.stop()
                                        user = null
                                        message = "Signed out."
                                    },
                                    modifier = Modifier.fillMaxWidth().height(40.dp),
                                    shape = CircleShape,
                                ) { NTText("Sign out", fontWeight = FontWeight.SemiBold) }
                            } else {
                                Button(
                                    onClick = { showAuthForm = !showAuthForm },
                                    modifier = Modifier.fillMaxWidth().height(42.dp),
                                    shape = CircleShape,
                                ) {
                                    NTText(if (showAuthForm) "Hide sign-in" else "Sign in / Create account", fontWeight = FontWeight.Bold)
                                }
                            }
                        }
                    }
                    // Compact 3-column reading activity strip
                    Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                        Card(
                            onClick = { onOpenDestination("library") },
                            modifier = Modifier.weight(1f),
                            shape = RoundedCornerShape(14.dp),
                            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                            border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.7f)),
                            elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                        ) {
                            Column(Modifier.padding(12.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                                NTText(savedCount.toString(), translate = false, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.ExtraBold, color = MaterialTheme.colorScheme.primary)
                                NTText("Saved", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                        }
                        Card(
                            onClick = { onOpenDestination("library") },
                            modifier = Modifier.weight(1f),
                            shape = RoundedCornerShape(14.dp),
                            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                            border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.7f)),
                            elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                        ) {
                            Column(Modifier.padding(12.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                                NTText(readCount.toString(), translate = false, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.ExtraBold, color = MaterialTheme.colorScheme.primary)
                                NTText("Read", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                        }
                        Card(
                            onClick = { onOpenDestination("topics") },
                            modifier = Modifier.weight(1f),
                            shape = RoundedCornerShape(14.dp),
                            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                            border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.7f)),
                            elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                        ) {
                            Column(Modifier.padding(12.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                                NTText(followedTopicsCount.toString(), translate = false, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.ExtraBold, color = MaterialTheme.colorScheme.primary)
                                NTText("Topics", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                        }
                    }
                    // Grouped quick settings card
                    Card(
                        modifier = Modifier.fillMaxWidth(),
                        shape = RoundedCornerShape(18.dp),
                        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.75f)),
                        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                    ) {
                        Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                            NTText("APP SETTINGS", fontSize = 11.sp, letterSpacing = 0.6.sp, fontWeight = FontWeight.ExtraBold, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            NTText("Appearance", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.SemiBold)
                            NativeCategoryTabs(
                                items = listOf("System", "Light", "Dark"),
                                selected = when (themeMode) { "light" -> "Light"; "dark" -> "Dark"; else -> "System" },
                                modifier = Modifier.fillMaxWidth(),
                            ) { value -> onThemeModeChange(value.lowercase()) }
                            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.5f))
                            Row(
                                modifier = Modifier.fillMaxWidth().clickable { languagePickerOpen = true }.padding(vertical = 4.dp),
                                verticalAlignment = Alignment.CenterVertically,
                            ) {
                                Column(modifier = Modifier.weight(1f)) {
                                    NTText("App language", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.SemiBold)
                                    NTText(
                                        if (languagePreference == "auto") "Automatic · ${NewsTallyLanguages.label(languageCode)}"
                                        else NewsTallyLanguages.label(languagePreference),
                                        style = MaterialTheme.typography.labelSmall,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                                    )
                                }
                                NTText("Change", style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.primary, fontWeight = FontWeight.Bold)
                            }
                        }
                    }
                    if (languagePickerOpen) {
                        NativeLanguagePickerDialog(
                            selectedLanguageTag = languagePreference,
                            onLanguageSelected = { preference ->
                                onLanguageChange(preference)
                                languagePickerOpen = false
                            },
                            onDismiss = { languagePickerOpen = false },
                        )
                    }
                    if (user == null && showAuthForm) {
                        NTText(
                            appCheckStatus,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            style = MaterialTheme.typography.labelSmall,
                        )
                        if (auth == null) {
                            TextButton(
                                onClick = { accountRetry += 1 },
                                modifier = Modifier.align(Alignment.Start),
                            ) { NTText("Retry account connection") }
                        }
                        if (auth != null && !appCheckReady && !appCheckStatus.contains("checking", true)) {
                            TextButton(
                                onClick = {
                                    scope.launch {
                                        appCheckStatus = "Checking device security…"
                                        try {
                                            nativeAuth.verifyAppCheckToken()
                                            appCheckReady = true
                                            appCheckStatus = "Device security verification ready."
                                        } catch (exception: Exception) {
                                            appCheckReady = false
                                            appCheckStatus = "Device verification is unavailable. You can still sign in."
                                        }
                                    }
                                },
                                modifier = Modifier.align(Alignment.Start),
                            ) { NTText("Retry device verification") }
                        }
                        NTText(
                            if (createAccount) "Create your free NewsTally account" else "Welcome back to NewsTally",
                            style = MaterialTheme.typography.titleMedium,
                            fontWeight = FontWeight.Bold,
                        )
                        NativeCategoryTabs(
                            items = listOf("Sign in", "Create account"),
                            selected = if (createAccount) "Create account" else "Sign in",
                            modifier = Modifier.fillMaxWidth(),
                        ) { createAccount = it == "Create account" }''',
        "Real flagship news-app ProfileScreen redesign",
    )

    # Close the `if (user == null && showAuthForm)` cleanly around the auth form and drop duplicate library cards
    replace_exact(
        app_kt,
        '''                    if (message.isNotBlank()) NTText(message, color = if (message.contains("failed", true) || message.contains("verification", true) || message.contains("incorrect", true)) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.primary, style = MaterialTheme.typography.bodySmall)
                    HorizontalDivider()
                    NTText("Your library", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                    Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                        Card(onClick = { onOpenDestination("library") }, modifier = Modifier.weight(1f)) {
                            Column(Modifier.padding(14.dp)) {
                                NTText(savedCount.toString(), style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
                                NTText("Saved stories", style = MaterialTheme.typography.bodySmall)
                            }
                        }
                        Card(onClick = { onOpenDestination("library") }, modifier = Modifier.weight(1f)) {
                            Column(Modifier.padding(14.dp)) {
                                NTText(readCount.toString(), style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
                                NTText("Recently read", style = MaterialTheme.typography.bodySmall)
                            }
                        }
                    }
                    NativeProfileHub(onOpen = onOpenDestination)''',
        '''                    if (message.isNotBlank()) NTText(message, color = if (message.contains("failed", true) || message.contains("verification", true) || message.contains("incorrect", true)) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.primary, style = MaterialTheme.typography.bodySmall)
                    NativeProfileHub(onOpen = onOpenDestination)''',
        "Remove duplicate library cards in ProfileScreen",
    )
    print("Patched NewsTallyApp.kt successfully.")
    print("ALL widgets, long-press config, bottom nav, Live icon, NTquick logo, and Profile redesign applied!")


if __name__ == "__main__":
    main()
