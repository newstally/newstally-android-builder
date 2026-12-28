#!/usr/bin/env python3
"""
Apply NewsTally Android Home redesign, distinct views+AI Trending 10,
developing storyline/match panels (e.g. IND vs SL), bottom-nav scroll-to-top,
compact dropdowns/pickers, and whole-app UI/UX polish.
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
        raise SystemExit("Usage: apply_home_intel_redesign.py <private-repo-root>")

    repo = Path(sys.argv[1]).resolve()
    app = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app"
    files_dir = Path(__file__).resolve().parent / "files"

    if not app.is_dir():
        raise SystemExit(f"Android Java directory not found: {app}")

    # 1. Replace upgraded modules and add NativeEditorialComponents.kt
    shutil.copyfile(files_dir / "NativeForYouIntelligence.kt", app / "data" / "NativeForYouIntelligence.kt")
    shutil.copyfile(files_dir / "NativeEditorialComponents.kt", app / "ui" / "NativeEditorialComponents.kt")
    shutil.copyfile(files_dir / "NativeLanguagePickerDialog.kt", app / "ui" / "NativeLanguagePickerDialog.kt")
    print("Installed NativeForYouIntelligence.kt, NativeEditorialComponents.kt, NativeLanguagePickerDialog.kt")

    # 2. NewsTallyModels.kt: parse views, reads, shares, engagementScore
    models = app / "data" / "NewsTallyModels.kt"
    replace_exact(
        models,
        '    val discoveryReason: String = "",\n) {',
        '    val discoveryReason: String = "",\n'
        '    val views: Int = 0,\n'
        '    val reads: Int = 0,\n'
        '    val shares: Int = 0,\n'
        '    val engagementScore: Double = 0.0,\n) {',
        "NewsArticle engagement fields",
    )
    replace_exact(
        models,
        '                discoveryReason = text("discoveryReason", "discovery_reason"),\n            )',
        '                discoveryReason = text("discoveryReason", "discovery_reason"),\n'
        '                views = value.optInt("views", value.optInt("viewCount", value.optInt("view_count", 0))).coerceAtLeast(0),\n'
        '                reads = value.optInt("reads", value.optInt("readCount", value.optInt("read_count", 0))).coerceAtLeast(0),\n'
        '                shares = value.optInt("shares", value.optInt("shareCount", value.optInt("share_count", 0))).coerceAtLeast(0),\n'
        '                engagementScore = value.opt("trendingScore").let { if (it is Number) it.toDouble() else value.opt("score").let { s -> if (s is Number) s.toDouble() else 0.0 } },\n            )',
        "NewsArticle.fromJson engagement parsing",
    )
    replace_exact(
        models,
        '    .put("storyGroupId", storyGroupId)\n    .put("tags", JSONArray(tags))',
        '    .put("storyGroupId", storyGroupId)\n'
        '    .put("views", views)\n'
        '    .put("reads", reads)\n'
        '    .put("shares", shares)\n'
        '    .put("tags", JSONArray(tags))',
        "NewsArticle.toJson engagement serialization",
    )
    print("Patched NewsTallyModels.kt")

    # 3. NewsTallyRepository.kt: request up to 25 analytics trending items so Top-50 exclusion stays full
    repo_kt = app / "data" / "NewsTallyRepository.kt"
    replace_exact(
        repo_kt,
        '    suspend fun trending(window: String = "24h"): List<NewsArticle> {\n'
        '        val payload = getJson(mainApi, "/analytics/trending", mapOf("window" to window, "limit" to "20"))\n'
        '        val trending = payload.optJSONObject("articles")?.optJSONArray("trending") ?: JSONArray()\n'
        '        return (0 until trending.length()).mapNotNull { index ->\n'
        '            trending.optJSONObject(index)?.let(NewsArticle::fromJson)\n'
        '        }.filter { it.id.isNotBlank() && it.title.isNotBlank() }.take(10)\n'
        '    }',
        '    suspend fun trending(window: String = "24h"): List<NewsArticle> {\n'
        '        val payload = getJson(mainApi, "/analytics/trending", mapOf("window" to window, "limit" to "25"))\n'
        '        val trending = payload.optJSONObject("articles")?.optJSONArray("trending") ?: JSONArray()\n'
        '        return (0 until trending.length()).mapNotNull { index ->\n'
        '            trending.optJSONObject(index)?.let(NewsArticle::fromJson)\n'
        '        }.filter { it.id.isNotBlank() && it.title.isNotBlank() }.take(25)\n'
        '    }',
        "Repository trending limit 25",
    )
    print("Patched NewsTallyRepository.kt")

    # 4. NativeSettingsStore.kt: Home feed customization + followed storylines
    settings = app / "settings" / "NativeSettingsStore.kt"
    replace_exact(
        settings,
        'data class NativeForYouSignals(',
        'data class NativeHomeFeedConfig(\n'
        '    val sectionOrder: List<String> = listOf(\n'
        '        "storylines", "trending10", "daybook", "editors_choice",\n'
        '        "top50", "local", "category_spotlights", "latest",\n'
        '    ),\n'
        '    val hiddenSections: Set<String> = emptySet(),\n'
        ')\n\n'
        'data class NativeForYouSignals(',
        "NativeHomeFeedConfig data class",
    )
    replace_exact(
        settings,
        '    private val localStateCheckedAtKey = longPreferencesKey("for_you_local_state_checked_at")\n',
        '    private val localStateCheckedAtKey = longPreferencesKey("for_you_local_state_checked_at")\n'
        '    private val homeFeedConfigKey = stringPreferencesKey("home_feed_config_v1")\n'
        '    private val followedStorylinesKey = stringSetPreferencesKey("followed_storylines_v1")\n',
        "Home config & storyline keys",
    )
    replace_exact(
        settings,
        '    suspend fun clearSearchHistory(context: Context) {\n        context.nativeSettings.edit { it[searchKey] = "" }\n    }\n',
        '    suspend fun clearSearchHistory(context: Context) {\n        context.nativeSettings.edit { it[searchKey] = "" }\n    }\n\n'
        '    fun homeFeedConfigChanges(context: Context) = context.nativeSettings.data.map { prefs ->\n'
        '        val raw = prefs[homeFeedConfigKey].orEmpty()\n'
        '        if (raw.isBlank()) NativeHomeFeedConfig() else runCatching {\n'
        '            val obj = JSONObject(raw)\n'
        '            val orderArr = obj.optJSONArray("order")\n'
        '            val order = if (orderArr != null) (0 until orderArr.length()).mapNotNull {\n'
        '                orderArr.optString(it).takeIf { s -> s.isNotBlank() }\n'
        '            } else NativeHomeFeedConfig().sectionOrder\n'
        '            val hiddenArr = obj.optJSONArray("hidden")\n'
        '            val hidden = if (hiddenArr != null) (0 until hiddenArr.length()).mapNotNull {\n'
        '                hiddenArr.optString(it).takeIf { s -> s.isNotBlank() }\n'
        '            }.toSet() else emptySet()\n'
        '            NativeHomeFeedConfig(\n'
        '                sectionOrder = order.ifEmpty { NativeHomeFeedConfig().sectionOrder },\n'
        '                hiddenSections = hidden,\n'
        '            )\n'
        '        }.getOrDefault(NativeHomeFeedConfig())\n'
        '    }\n\n'
        '    suspend fun setHomeFeedConfig(context: Context, config: NativeHomeFeedConfig) {\n'
        '        val payload = JSONObject()\n'
        '            .put("order", JSONArray(config.sectionOrder))\n'
        '            .put("hidden", JSONArray(config.hiddenSections.toList()))\n'
        '        context.nativeSettings.edit { it[homeFeedConfigKey] = payload.toString() }\n'
        '    }\n\n'
        '    fun followedStorylinesChanges(context: Context) = context.nativeSettings.data.map { prefs ->\n'
        '        prefs[followedStorylinesKey] ?: emptySet()\n'
        '    }\n\n'
        '    suspend fun toggleFollowStoryline(context: Context, storylineId: String): Boolean {\n'
        '        val clean = storylineId.trim()\n'
        '        if (clean.isBlank()) return false\n'
        '        var followed = false\n'
        '        context.nativeSettings.edit { prefs ->\n'
        '            val current = prefs[followedStorylinesKey] ?: emptySet()\n'
        '            if (clean in current) {\n'
        '                prefs[followedStorylinesKey] = current - clean\n'
        '                followed = false\n'
        '            } else {\n'
        '                prefs[followedStorylinesKey] = (current + clean).toList().takeLast(60).toSet()\n'
        '                followed = true\n'
        '            }\n'
        '        }\n'
        '        return followed\n'
        '    }\n',
        "Home config & storyline persistence methods",
    )
    print("Patched NativeSettingsStore.kt")

    # 5. NativeForYouScreen.kt: upgrade clusters to StorylinePanelCard + compact DropdownMenu with icons
    for_you = app / "ui" / "NativeForYouScreen.kt"
    replace_exact(
        for_you,
        'import androidx.compose.material.icons.filled.Tune\n',
        'import androidx.compose.material.icons.filled.ThumbDown\n'
        'import androidx.compose.material.icons.filled.ThumbUp\n'
        'import androidx.compose.material.icons.filled.Tune\n'
        'import androidx.compose.material.icons.filled.VisibilityOff\n',
        "ForYou icons imports",
    )
    replace_exact(
        for_you,
        'import `in`.newstally.app.data.NativeRankedStory\n',
        'import `in`.newstally.app.data.NativeRankedStory\n'
        'import `in`.newstally.app.data.NativeStorylinePanel\n',
        "ForYou storyline import",
    )
    replace_exact(
        for_you,
        '    onArticleImpression: (NewsArticle) -> Unit = {},\n    onFollowTopic: (String) -> Unit = {},\n) {',
        '    onArticleImpression: (NewsArticle) -> Unit = {},\n'
        '    onFollowTopic: (String) -> Unit = {},\n'
        '    followedStorylines: Set<String> = emptySet(),\n'
        '    onToggleFollowStoryline: (String) -> Unit = {},\n) {',
        "ForYou followedStorylines params",
    )
    replace_exact(
        for_you,
        '    var clusters by remember { mutableStateOf(emptyList<List<NewsArticle>>()) }',
        '    var clusters by remember { mutableStateOf(emptyList<NativeStorylinePanel>()) }',
        "ForYou clusters state type",
    )
    replace_exact(
        for_you,
        '                val storyClusters = NativeForYouIntelligence.buildStoryClusters(recentItems, limit = 3)',
        '                val storyClusters = NativeForYouIntelligence.buildStorylinePanels(recentItems, limit = 4)',
        "ForYou buildStorylinePanels call",
    )
    replace_exact(
        for_you,
        '            clusters = result[1] as List<List<NewsArticle>>',
        '            clusters = result[1] as List<NativeStorylinePanel>',
        "ForYou cast clusters",
    )
    replace_exact(
        for_you,
        '''                items(clusters, key = { "cluster-" + it.first().id }) { group ->
                    Card(
                        onClick = { onOpenArticle(group.first()) },
                        modifier = Modifier.fillMaxWidth(),
                        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                    ) {
                        Column(Modifier.padding(13.dp)) {
                            NTText(group.first().title, translate = false, style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold, maxLines = 2, overflow = TextOverflow.Ellipsis)
                            NTText(
                                "${group.size} related reports · ${group.first().category}",
                                translate = false,
                                modifier = Modifier.padding(top = 4.dp),
                                style = MaterialTheme.typography.labelSmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                            )
                        }
                    }
                }''',
        '''                items(clusters, key = { "cluster-" + it.id }) { panel ->
                    StorylinePanelCard(
                        panel = panel,
                        followed = panel.id in followedStorylines,
                        relativeTime = { raw -> raw.take(10).ifBlank { "Latest" } },
                        onToggleFollow = onToggleFollowStoryline,
                        onArticle = onOpenArticle,
                        modifier = Modifier.padding(horizontal = 0.dp),
                    )
                }''',
        "ForYou render StorylinePanelCard",
    )
    replace_exact(
        for_you,
        '''                    DropdownMenu(expanded = menuOpen, onDismissRequest = { menuOpen = false }) {
                        DropdownMenuItem(
                            text = { NTText("More like this") },
                            onClick = { menuOpen = false; onMoreLikeThis(article.category) },
                        )
                        DropdownMenuItem(
                            text = { NTText("Less like this") },
                            onClick = { menuOpen = false; onLessLikeThis(article.category) },
                        )
                        DropdownMenuItem(
                            text = { NTText("Hide story") },
                            onClick = { menuOpen = false; onHideStory(article.id) },
                        )
                    }''',
        '''                    DropdownMenu(
                        expanded = menuOpen,
                        onDismissRequest = { menuOpen = false },
                        modifier = Modifier.widthIn(min = 164.dp, max = 192.dp),
                    ) {
                        DropdownMenuItem(
                            modifier = Modifier.height(38.dp),
                            contentPadding = PaddingValues(horizontal = 12.dp, vertical = 0.dp),
                            leadingIcon = { Icon(Icons.Default.ThumbUp, contentDescription = null, modifier = Modifier.size(16.dp), tint = MaterialTheme.colorScheme.primary) },
                            text = { NTText("More like this", style = MaterialTheme.typography.bodySmall, fontWeight = FontWeight.Medium) },
                            onClick = { menuOpen = false; onMoreLikeThis(article.category) },
                        )
                        DropdownMenuItem(
                            modifier = Modifier.height(38.dp),
                            contentPadding = PaddingValues(horizontal = 12.dp, vertical = 0.dp),
                            leadingIcon = { Icon(Icons.Default.ThumbDown, contentDescription = null, modifier = Modifier.size(16.dp), tint = MaterialTheme.colorScheme.onSurfaceVariant) },
                            text = { NTText("Less like this", style = MaterialTheme.typography.bodySmall, fontWeight = FontWeight.Medium) },
                            onClick = { menuOpen = false; onLessLikeThis(article.category) },
                        )
                        DropdownMenuItem(
                            modifier = Modifier.height(38.dp),
                            contentPadding = PaddingValues(horizontal = 12.dp, vertical = 0.dp),
                            leadingIcon = { Icon(Icons.Default.VisibilityOff, contentDescription = null, modifier = Modifier.size(16.dp), tint = MaterialTheme.colorScheme.error) },
                            text = { NTText("Hide story", style = MaterialTheme.typography.bodySmall, fontWeight = FontWeight.Medium, color = MaterialTheme.colorScheme.error) },
                            onClick = { menuOpen = false; onHideStory(article.id) },
                        )
                    }''',
        "ForYou compact icon DropdownMenu",
    )
    print("Patched NativeForYouScreen.kt")

    # 6. NativeDiscoveryScreens.kt: Shorts scroll-to-top + distinct Trending 10 with real views/reads
    discovery = app / "ui" / "NativeDiscoveryScreens.kt"
    replace_exact(
        discovery,
        'fun NativeShortsScreen(\n    repository: NewsTallyRepository,\n    onOpenArticle: (NewsArticle) -> Unit,\n) {',
        'fun NativeShortsScreen(\n    repository: NewsTallyRepository,\n    scrollToTopTick: Int = 0,\n    onOpenArticle: (NewsArticle) -> Unit,\n) {',
        "Shorts scrollToTopTick parameter",
    )
    replace_exact(
        discovery,
        '    val pagerState = rememberPagerState(pageCount = { stories.size })\n',
        '    val pagerState = rememberPagerState(pageCount = { stories.size })\n'
        '    LaunchedEffect(scrollToTopTick) {\n'
        '        if (scrollToTopTick > 0 && stories.isNotEmpty()) {\n'
        '            runCatching { pagerState.animateScrollToPage(0) }\n'
        '        }\n'
        '    }\n',
        "Shorts scrollToTopTick effect",
    )
    replace_exact(
        discovery,
        '''            stories = when (mode) {
                "trending" -> repository.trending(period).ifEmpty {
                    repository.discoveryFeed("trending", 10).articles
                }
                "year" -> repository.archive(year)
                else -> repository.discoveryFeed("top50", 50).articles
            }.distinctBy { it.id }.filterNot { it.id in seenArticleIds }''',
        '''            stories = when (mode) {
                "trending" -> {
                    val top50Ids = runCatching { repository.discoveryFeed("top50", 50).articles.map { it.id }.toSet() }.getOrDefault(emptySet())
                    val a24 = runCatching { repository.trending("24h") }.getOrDefault(emptyList())
                    val a7 = runCatching { repository.trending(if (period == "24h") "7d" else period) }.getOrDefault(emptyList())
                    val pool = runCatching { repository.homeFeed("All").articles }.getOrDefault(emptyList())
                    `in`.newstally.app.data.NativeForYouIntelligence.buildDistinctTrending10(
                        analytics24h = a24,
                        analytics7d = a7,
                        feedPool = pool,
                        top50Ids = top50Ids,
                        limit = 10,
                    ).map { it.article }
                }
                "year" -> repository.archive(year)
                else -> repository.discoveryFeed("top50", 50).articles
            }.distinctBy { it.id }''',
        "Collections distinct real-views Trending 10",
    )
    replace_exact(
        discovery,
        '''            else -> LazyColumn(contentPadding = PaddingValues(bottom = 92.dp)) {
                items(stories, key = { it.id }) { article ->
                    NativeStoryRow(article, onClick = { onOpenArticle(article) })
                    HorizontalDivider(color = MaterialTheme.colorScheme.surfaceVariant, modifier = Modifier.padding(horizontal = 16.dp))
                }
            }''',
        '''            else -> LazyColumn(contentPadding = PaddingValues(bottom = 92.dp)) {
                items(stories.indices.toList(), key = { stories[it].id }) { idx ->
                    val article = stories[idx]
                    Row(
                        modifier = Modifier.fillMaxWidth().clickable { onOpenArticle(article) }.padding(horizontal = 14.dp, vertical = 10.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(10.dp),
                    ) {
                        if (mode != "year") {
                            NTText(
                                (idx + 1).toString().padStart(2, '0'),
                                translate = false,
                                color = MaterialTheme.colorScheme.primary,
                                style = MaterialTheme.typography.titleMedium,
                                fontWeight = FontWeight.ExtraBold,
                            )
                        }
                        Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                            NTText(
                                article.category.uppercase(),
                                translate = false,
                                color = newsCategoryColor(article.category, MaterialTheme.colorScheme.background.luminance() < 0.5f),
                                fontSize = 10.sp,
                                fontWeight = FontWeight.ExtraBold,
                            )
                            NTText(article.title, translate = false, style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.SemiBold, maxLines = 2, overflow = TextOverflow.Ellipsis)
                            val meta = buildString {
                                append(article.publishedAt.take(10).ifBlank { "Latest" })
                                if (mode == "trending" && article.views > 0) append(" · ${article.views} views")
                                if (mode == "trending" && article.reads > 0) append(" · ${article.reads} reads")
                            }
                            NTText(meta, translate = false, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                        if (!article.image.isNullOrBlank()) {
                            NewsTallyImage(
                                model = article.image,
                                contentDescription = article.title,
                                modifier = Modifier.size(width = 76.dp, height = 56.dp).clip(RoundedCornerShape(8.dp)),
                                contentScale = ContentScale.Crop,
                            )
                        }
                    }
                    HorizontalDivider(color = MaterialTheme.colorScheme.surfaceVariant, modifier = Modifier.padding(horizontal = 16.dp))
                }
            }''',
        "Collections ranked row with views/reads",
    )
    print("Patched NativeDiscoveryScreens.kt")

    # 7. NewsTallyApp.kt: imports, scroll-to-top ticks, Home redesign, Daybook compact pill, Live panels + compact picker, Search panels, Profile scroll-to-top
    app_kt = app / "ui" / "NewsTallyApp.kt"
    replace_exact(
        app_kt,
        'import `in`.newstally.app.data.NativeLocalState\n',
        'import `in`.newstally.app.data.NativeLocalState\n'
        'import `in`.newstally.app.data.NativeStorylinePanel\n'
        'import `in`.newstally.app.data.NativeTrendingEntry\n'
        'import `in`.newstally.app.settings.NativeHomeFeedConfig\n',
        "NewsTallyApp new imports",
    )
    replace_exact(
        app_kt,
        '    val drawerState = androidx.compose.material3.rememberDrawerState(DrawerValue.Closed)\n',
        '    val drawerState = androidx.compose.material3.rememberDrawerState(DrawerValue.Closed)\n'
        '    var homeScrollTick by remember { mutableStateOf(0) }\n'
        '    var liveScrollTick by remember { mutableStateOf(0) }\n'
        '    var searchScrollTick by remember { mutableStateOf(0) }\n'
        '    var shortsScrollTick by remember { mutableStateOf(0) }\n'
        '    var profileScrollTick by remember { mutableStateOf(0) }\n',
        "Shell scrollToTop tick states",
    )
    replace_exact(
        app_kt,
        '''                        AppTab.HOME -> HomeScreen(
                            repository = repository,
                            initialFeed = initialFeed,
                            onSearch = { tab = AppTab.SEARCH },
                            onNotifications = { tab = AppTab.NOTIFICATIONS },
                            onTopics = { tab = AppTab.TOPICS },
                            onOpenCollection = { mode -> collectionMode = mode; tab = AppTab.COLLECTIONS },
                            onArticle = { item ->
                                selectedArticle = item
                                articleOrigin = AppTab.HOME
                                tab = AppTab.ARTICLE
                            },
                        )
                        AppTab.SEARCH -> Box(
                            Modifier.fillMaxSize(),
                            contentAlignment = Alignment.TopCenter,
                        ) {
                            SearchScreen(repository) { item ->
                                selectedArticle = item
                                articleOrigin = AppTab.SEARCH
                                tab = AppTab.ARTICLE
                            }
                        }
                        AppTab.LIVE -> LiveScreen(repository) { item ->
                            selectedArticle = item
                            articleOrigin = AppTab.LIVE
                            tab = AppTab.ARTICLE
                        }
                        AppTab.ASK -> AskNewsTallyScreen(repository)
                        AppTab.SHORTS -> NativeShortsScreen(repository) { item ->
                            selectedArticle = item
                            articleOrigin = AppTab.SHORTS
                            tab = AppTab.ARTICLE
                        }''',
        '''                        AppTab.HOME -> HomeScreen(
                            repository = repository,
                            initialFeed = initialFeed,
                            scrollToTopTick = homeScrollTick,
                            onSearch = { tab = AppTab.SEARCH },
                            onNotifications = { tab = AppTab.NOTIFICATIONS },
                            onTopics = { tab = AppTab.TOPICS },
                            onOpenCollection = { mode -> collectionMode = mode; tab = AppTab.COLLECTIONS },
                            onArticle = { item ->
                                selectedArticle = item
                                articleOrigin = AppTab.HOME
                                tab = AppTab.ARTICLE
                            },
                        )
                        AppTab.SEARCH -> Box(
                            Modifier.fillMaxSize(),
                            contentAlignment = Alignment.TopCenter,
                        ) {
                            SearchScreen(repository, scrollToTopTick = searchScrollTick) { item ->
                                selectedArticle = item
                                articleOrigin = AppTab.SEARCH
                                tab = AppTab.ARTICLE
                            }
                        }
                        AppTab.LIVE -> LiveScreen(repository, scrollToTopTick = liveScrollTick) { item ->
                            selectedArticle = item
                            articleOrigin = AppTab.LIVE
                            tab = AppTab.ARTICLE
                        }
                        AppTab.ASK -> AskNewsTallyScreen(repository)
                        AppTab.SHORTS -> NativeShortsScreen(repository, scrollToTopTick = shortsScrollTick) { item ->
                            selectedArticle = item
                            articleOrigin = AppTab.SHORTS
                            tab = AppTab.ARTICLE
                        }''',
        "Wire scrollToTop ticks to tabs",
    )
    replace_exact(
        app_kt,
        '''                        AppTab.PROFILE -> ProfileScreen(
                            activity = activity,
                            onAppLockChange = onAppLockChange,''',
        '''                        AppTab.PROFILE -> ProfileScreen(
                            activity = activity,
                            scrollToTopTick = profileScrollTick,
                            onAppLockChange = onAppLockChange,''',
        "Wire scrollToTop tick to Profile",
    )
    replace_exact(
        app_kt,
        '''                        CompactBottomNavigation(
                            modifier = Modifier.align(Alignment.BottomCenter),
                            tab = tab,
                            onHome = { tab = AppTab.HOME },
                            onLive = { tab = AppTab.LIVE },
                            onSearch = { tab = AppTab.SEARCH },
                            onShorts = { tab = AppTab.SHORTS },
                            onProfile = { tab = AppTab.PROFILE },
                        )''',
        '''                        CompactBottomNavigation(
                            modifier = Modifier.align(Alignment.BottomCenter),
                            tab = tab,
                            onHome = { if (tab == AppTab.HOME) homeScrollTick++ else tab = AppTab.HOME },
                            onLive = { if (tab == AppTab.LIVE) liveScrollTick++ else tab = AppTab.LIVE },
                            onSearch = { if (tab == AppTab.SEARCH) searchScrollTick++ else tab = AppTab.SEARCH },
                            onShorts = { if (tab == AppTab.SHORTS) shortsScrollTick++ else tab = AppTab.SHORTS },
                            onProfile = { if (tab == AppTab.PROFILE) profileScrollTick++ else tab = AppTab.PROFILE },
                        )''',
        "Bottom nav re-tap scrolls feed to top",
    )

    # HomeScreen signature + states + analytics7d + storyline panels + customizer
    replace_exact(
        app_kt,
        '''private fun HomeScreen(
    repository: NewsTallyRepository,
    initialFeed: NewsFeedPage?,
    onSearch: () -> Unit,''',
        '''private fun HomeScreen(
    repository: NewsTallyRepository,
    initialFeed: NewsFeedPage?,
    scrollToTopTick: Int = 0,
    onSearch: () -> Unit,''',
        "HomeScreen signature",
    )
    replace_exact(
        app_kt,
        '    var trendingArticles by remember { mutableStateOf(emptyList<NewsArticle>()) }\n    var discoveryTop50 by remember { mutableStateOf(emptyList<NewsArticle>()) }\n',
        '    var trendingArticles by remember { mutableStateOf(emptyList<NewsArticle>()) }\n'
        '    var trending7dArticles by remember { mutableStateOf(emptyList<NewsArticle>()) }\n'
        '    var homeFeedConfig by remember { mutableStateOf(NativeHomeFeedConfig()) }\n'
        '    var showCustomizer by remember { mutableStateOf(false) }\n'
        '    var showHomeStatePicker by remember { mutableStateOf(false) }\n'
        '    var followedStorylines by remember { mutableStateOf(emptySet<String>()) }\n'
        '    var discoveryTop50 by remember { mutableStateOf(emptyList<NewsArticle>()) }\n',
        "HomeScreen new states",
    )
    replace_exact(
        app_kt,
        '    LaunchedEffect(Unit) {\n        NativeSettingsStore.seenArticleIdsChanges(appContext).collect { seenArticleIds = it }\n    }',
        '    LaunchedEffect(Unit) {\n        NativeSettingsStore.seenArticleIdsChanges(appContext).collect { seenArticleIds = it }\n    }\n'
        '    LaunchedEffect(Unit) {\n        NativeSettingsStore.homeFeedConfigChanges(appContext).collect { homeFeedConfig = it }\n    }\n'
        '    LaunchedEffect(Unit) {\n        NativeSettingsStore.followedStorylinesChanges(appContext).collect { followedStorylines = it }\n    }\n'
        '    LaunchedEffect(scrollToTopTick) {\n        if (scrollToTopTick > 0) runCatching { listState.animateScrollToItem(0) }\n    }',
        "HomeScreen collectors and scrollToTop effect",
    )
    replace_exact(
        app_kt,
        '''        val trending = runCatching { repository.trending("24h") }.getOrDefault(emptyList())
        trendingArticles = if (trending.isNotEmpty()) trending.distinctBy { it.id }.take(10)
            else runCatching { repository.discoveryFeed("trending", 10).articles }.getOrDefault(emptyList())
        val top50 = runCatching { repository.discoveryFeed("top50", 50).articles }.getOrDefault(emptyList())''',
        '''        val trending = runCatching { repository.trending("24h") }.getOrDefault(emptyList())
        val trending7d = runCatching { repository.trending("7d") }.getOrDefault(emptyList())
        trendingArticles = trending.distinctBy { it.id }.take(25)
        trending7dArticles = trending7d.distinctBy { it.id }.take(25)
        val top50 = runCatching { repository.discoveryFeed("top50", 50).articles }.getOrDefault(emptyList())''',
        "HomeScreen load both 24h and 7d real analytics trending",
    )
    replace_exact(
        app_kt,
        '''    val uniqueTrending = remember(trendingArticles) {
        trendingArticles.distinctBy { it.id }.take(10)
    }
    val homeTop50 = remember(discoveryTop50, articles, seenArticleIds) {
        val alreadyInHome = articles.take(51).map { it.id }.toSet()
        discoveryTop50.filterNot { it.id in alreadyInHome || it.id in seenArticleIds }.take(10)
    }
    val visibleTrending = remember(uniqueTrending, articles) {
        val homeIds = articles.map { it.id }.toSet()
        uniqueTrending.filterNot { it.id in homeIds }.take(10)
    }''',
        '''    val top50IdSet = remember(discoveryTop50) { discoveryTop50.map { it.id }.toSet() }
    val trendingEntries = remember(trendingArticles, trending7dArticles, articles, discoveryTop50, forYouSignals) {
        NativeForYouIntelligence.buildDistinctTrending10(
            analytics24h = trendingArticles,
            analytics7d = trending7dArticles,
            feedPool = articles,
            top50Ids = top50IdSet,
            signalsHistory = forYouSignals.history,
            signalsSaved = forYouSignals.saved,
            limit = 10,
        )
    }
    val trendingEntryById = remember(trendingEntries) { trendingEntries.associateBy { it.article.id } }
    val visibleTrending = remember(trendingEntries) { trendingEntries.map { it.article } }
    val homeTop50 = remember(discoveryTop50, visibleTrending, seenArticleIds) {
        val trendingIds = visibleTrending.map { it.id }.toSet()
        discoveryTop50.filterNot { it.id in trendingIds || it.id in seenArticleIds }.take(12)
    }
    val storylinePanels = remember(visibleArticles, trending7dArticles, category, followedStorylines) {
        val pool = (visibleArticles + (if (category == "All") trending7dArticles else emptyList())).distinctBy { it.id }
        val built = NativeForYouIntelligence.buildStorylinePanels(pool, limit = if (category == "All") 3 else 2)
        built.sortedByDescending { it.id in followedStorylines }
    }
    val categorySpotlights = remember(articles, category) {
        if (category != "All") emptyList()
        else listOf("Cricket", "Technology", "Business", "World", "Sports").mapNotNull { cat ->
            val group = articles.filter { it.category.equals(cat, true) }.take(3)
            if (group.size >= 2) cat to group else null
        }
    }''',
        "HomeScreen distinct Trending 10, storyline panels, and category spotlights",
    )
    replace_exact(
        app_kt,
        '''                onFollowTopic = { topic ->
                    scope.launch {
                        runCatching {
                            repository.updateRecommendationPreference(
                                surface = "FOR_YOU",
                                action = "follow",
                                interestKey = topic,
                                interestType = "topic",
                            )
                        }
                    }
                },
                hasMore = hasMore,''',
        '''                onFollowTopic = { topic ->
                    scope.launch {
                        runCatching {
                            repository.updateRecommendationPreference(
                                surface = "FOR_YOU",
                                action = "follow",
                                interestKey = topic,
                                interestType = "topic",
                            )
                        }
                    }
                },
                followedStorylines = followedStorylines,
                onToggleFollowStoryline = { id ->
                    scope.launch { NativeSettingsStore.toggleFollowStoryline(appContext, id) }
                },
                hasMore = hasMore,''',
        "HomeScreen pass followedStorylines to ForYouScreen",
    )
    replace_exact(
        app_kt,
        '''            else -> LazyColumn(
                state = listState,
                modifier = Modifier.widthIn(max = 920.dp).fillMaxWidth().align(Alignment.CenterHorizontally),
                contentPadding = androidx.compose.foundation.layout.PaddingValues(bottom = 92.dp),
            ) {
                item {
                    NTText(
                        "TOP STORY",
                        modifier = Modifier.padding(start = 16.dp, top = 8.dp, bottom = 8.dp),
                        color = MaterialTheme.colorScheme.onSurface,
                        style = MaterialTheme.typography.labelLarge,
                        fontWeight = FontWeight.Bold,
                    )
                    HeroArticleCard(visibleArticles.first(), ::openHomeArticle)
                }
                if (category == "All" && daybookEditions.isNotEmpty()) {
                    item {
                        val edition = daybookEditions.find { it.date == selectedDaybookDate } ?: daybookEditions.first()
                        DaybookSnapshotCard(
                            edition = edition,
                            editions = daybookEditions,
                            onSelect = { selectedDaybookDate = it },
                            onOpen = {
                                onArticle(
                                    NewsArticle(
                                        id = edition.articleId,
                                        title = edition.title,
                                        summary = edition.summary,
                                        category = "Daybook",
                                    )
                                )
                            },
                        )
                    }
                }
                if (category == "All" && editorChoices.isNotEmpty()) {
                    item {
                        Column(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 10.dp)) {
                            SectionHeading("Editor's Choice")
                            editorChoices.forEach { pick ->
                                Row(
                                    Modifier.fillMaxWidth().clickable { openHomeArticle(pick) }.padding(vertical = 9.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(10.dp),
                                ) {
                                    Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                                        NTText(pick.category.uppercase() + " · EDITOR'S CHOICE", color = MaterialTheme.colorScheme.primary,
                                            style = MaterialTheme.typography.labelSmall, fontWeight = FontWeight.Bold)
                                        NTText(pick.title, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold, maxLines = 2,
                                            overflow = TextOverflow.Ellipsis)
                                        NTText(pick.whyItMatters, style = MaterialTheme.typography.bodySmall,
                                            color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 2, overflow = TextOverflow.Ellipsis)
                                    }
                                    if (!pick.image.isNullOrBlank()) NewsTallyImage(pick.image, pick.title,
                                        Modifier.size(width = 84.dp, height = 66.dp).clip(RoundedCornerShape(7.dp)))
                                }
                                NtmDivider()
                            }
                        }
                    }
                }
                if (category == "All" && visibleTrending.isNotEmpty()) {
                    item {
                        Row(
                            Modifier.fillMaxWidth().padding(start = 16.dp, end = 12.dp, top = 18.dp, bottom = 11.dp),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            Column(Modifier.weight(1f)) {
                                NTText("TRENDING NOW", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.primary, fontWeight = FontWeight.ExtraBold)
                                NTText("Trending 10", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.ExtraBold)
                            }
                            TextButton(onClick = { onOpenCollection("trending") }) { NTText("See all  →") }
                        }
                        Row(
                            Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()).padding(start = 16.dp, end = 16.dp, bottom = 10.dp),
                            horizontalArrangement = Arrangement.spacedBy(14.dp),
                        ) {
                            visibleTrending.forEachIndexed { index, article -> TrendingRailCard(article, index + 1, ::openHomeArticle) }
                        }
                    }
                }
                if (category == "All" && homeTop50.isNotEmpty()) {
                    item {
                        HomeTop50Module(
                            articles = homeTop50,
                            onArticle = ::openHomeArticle,
                            onSeeAll = { onOpenCollection("headlines") },
                        )
                    }
                }
                if (visibleArticles.size > 1) {
                    item { SectionHeading("Latest Updates") }
                    items(visibleArticles.drop(1).take(20), key = { it.id }) { article ->
                        NewsArticleRow(article, ::openHomeArticle)
                        HorizontalDivider(color = MaterialTheme.colorScheme.surfaceVariant, modifier = Modifier.padding(horizontal = 16.dp))
                    }
                    if (visibleArticles.size > 21) {
                        item { SectionHeading("More News") }
                        items(visibleArticles.drop(21), key = { "more-" + it.id }) { article ->
                            NewsArticleRow(article, ::openHomeArticle)
                        }
                    }
                }''',
        '''            else -> LazyColumn(
                state = listState,
                modifier = Modifier.widthIn(max = 920.dp).fillMaxWidth().align(Alignment.CenterHorizontally),
                contentPadding = androidx.compose.foundation.layout.PaddingValues(bottom = 92.dp),
            ) {
                item(key = "home-pulse-header") {
                    HomePulseHeader(
                        localStateName = effectiveLocalState?.name.orEmpty(),
                        onCustomize = { showCustomizer = true },
                        onLocalClick = { showHomeStatePicker = true },
                    )
                }
                item(key = "home-hero") {
                    NTText(
                        "TOP STORY",
                        modifier = Modifier.padding(start = 16.dp, top = 2.dp, bottom = 2.dp),
                        color = MaterialTheme.colorScheme.primary,
                        fontSize = 10.sp,
                        fontWeight = FontWeight.ExtraBold,
                        letterSpacing = 0.7.sp,
                    )
                    EditorialHeroCard(
                        article = visibleArticles.first(),
                        relativeTime = timeLabel(visibleArticles.first().publishedAt),
                        onArticle = ::openHomeArticle,
                    )
                }
                if (category != "All" && storylinePanels.isNotEmpty()) {
                    items(storylinePanels, key = { "cat-panel-" + it.id }) { panel ->
                        StorylinePanelCard(
                            panel = panel,
                            followed = panel.id in followedStorylines,
                            relativeTime = ::timeLabel,
                            onToggleFollow = { id -> scope.launch { NativeSettingsStore.toggleFollowStoryline(appContext, id) } },
                            onArticle = ::openHomeArticle,
                        )
                    }
                }
                val orderedSections = if (category == "All") {
                    homeFeedConfig.sectionOrder.filterNot { it in homeFeedConfig.hiddenSections }
                } else listOf("latest")
                orderedSections.forEach { sectionId ->
                    when (sectionId) {
                        "storylines" -> if (storylinePanels.isNotEmpty()) {
                            item(key = "sec-storylines-hdr") {
                                NtmSectionHeading(
                                    title = "Developing & Live Panels",
                                    eyebrow = "Follow-on coverage",
                                )
                            }
                            items(storylinePanels, key = { "panel-" + it.id }) { panel ->
                                StorylinePanelCard(
                                    panel = panel,
                                    followed = panel.id in followedStorylines,
                                    relativeTime = ::timeLabel,
                                    onToggleFollow = { id -> scope.launch { NativeSettingsStore.toggleFollowStoryline(appContext, id) } },
                                    onArticle = ::openHomeArticle,
                                )
                            }
                        }
                        "trending10" -> if (visibleTrending.isNotEmpty()) {
                            item(key = "sec-trending10") {
                                Row(
                                    Modifier.fillMaxWidth().padding(start = 16.dp, end = 12.dp, top = 16.dp, bottom = 8.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                ) {
                                    Column(Modifier.weight(1f)) {
                                        NTText("VIEWS & AI VELOCITY  ·  SEPARATE FROM TOP 50", fontSize = 10.sp, color = MaterialTheme.colorScheme.primary, fontWeight = FontWeight.ExtraBold, letterSpacing = 0.5.sp)
                                        NTText("Trending 10", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.ExtraBold)
                                    }
                                    TextButton(onClick = { onOpenCollection("trending") }) { NTText("See all  →", fontWeight = FontWeight.Bold) }
                                }
                                Row(
                                    Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()).padding(start = 16.dp, end = 16.dp, bottom = 10.dp),
                                    horizontalArrangement = Arrangement.spacedBy(12.dp),
                                ) {
                                    visibleTrending.forEachIndexed { index, article -> TrendingRailCard(article, index + 1, ::openHomeArticle) }
                                }
                            }
                        }
                        "daybook" -> if (daybookEditions.isNotEmpty()) {
                            item(key = "sec-daybook") {
                                val edition = daybookEditions.find { it.date == selectedDaybookDate } ?: daybookEditions.first()
                                DaybookSnapshotCard(
                                    edition = edition,
                                    editions = daybookEditions,
                                    onSelect = { selectedDaybookDate = it },
                                    onOpen = {
                                        onArticle(
                                            NewsArticle(
                                                id = edition.articleId,
                                                title = edition.title,
                                                summary = edition.summary,
                                                category = "Daybook",
                                            )
                                        )
                                    },
                                )
                            }
                        }
                        "editors_choice" -> if (editorChoices.isNotEmpty()) {
                            item(key = "sec-editors-choice") {
                                Column(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 10.dp)) {
                                    NtmSectionHeading(title = "Editor's Choice", eyebrow = "Why it matters")
                                    editorChoices.forEach { pick ->
                                        Card(
                                            onClick = { openHomeArticle(pick) },
                                            modifier = Modifier.fillMaxWidth().padding(vertical = 4.dp),
                                            shape = RoundedCornerShape(14.dp),
                                            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                                            border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.7f)),
                                            elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                                        ) {
                                            Row(
                                                Modifier.fillMaxWidth().padding(12.dp),
                                                verticalAlignment = Alignment.CenterVertically,
                                                horizontalArrangement = Arrangement.spacedBy(10.dp),
                                            ) {
                                                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                                                    NTText(pick.category.uppercase() + " · EDITOR'S CHOICE", translate = false, color = MaterialTheme.colorScheme.primary,
                                                        fontSize = 10.sp, fontWeight = FontWeight.ExtraBold)
                                                    NTText(pick.title, translate = false, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold, maxLines = 2,
                                                        overflow = TextOverflow.Ellipsis)
                                                    Row(verticalAlignment = Alignment.Top, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                                        Box(Modifier.padding(top = 3.dp).width(2.5.dp).height(26.dp).background(MaterialTheme.colorScheme.primary, CircleShape))
                                                        NTText(pick.whyItMatters, translate = false, style = MaterialTheme.typography.bodySmall,
                                                            color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 2, overflow = TextOverflow.Ellipsis)
                                                    }
                                                }
                                                if (!pick.image.isNullOrBlank()) NewsTallyImage(pick.image, pick.title,
                                                    Modifier.size(width = 84.dp, height = 68.dp).clip(RoundedCornerShape(10.dp)))
                                            }
                                        }
                                    }
                                }
                            }
                        }
                        "top50" -> if (homeTop50.isNotEmpty()) {
                            item(key = "sec-top50") {
                                HomeTop50Module(
                                    articles = homeTop50,
                                    onArticle = ::openHomeArticle,
                                    onSeeAll = { onOpenCollection("headlines") },
                                )
                            }
                        }
                        "local" -> {
                            val regional = NativeForYouIntelligence.getStateStories(articles, effectiveLocalState)
                            if (regional.isNotEmpty()) {
                                item(key = "sec-local") {
                                    NtmSectionHeading(
                                        title = effectiveLocalState?.name ?: "Local Pulse",
                                        eyebrow = "Your region",
                                        actionLabel = "Change",
                                        onAction = { showHomeStatePicker = true },
                                    )
                                    Row(
                                        Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()).padding(horizontal = 16.dp, vertical = 4.dp),
                                        horizontalArrangement = Arrangement.spacedBy(12.dp),
                                    ) {
                                        regional.forEach { st -> StoryRailCard(st, ::openHomeArticle) }
                                    }
                                }
                            }
                        }
                        "category_spotlights" -> if (categorySpotlights.isNotEmpty()) {
                            item(key = "sec-spotlights") {
                                NtmSectionHeading(title = "Topic Spotlights", eyebrow = "Quick scan")
                                Row(
                                    Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()).padding(horizontal = 16.dp, vertical = 4.dp),
                                    horizontalArrangement = Arrangement.spacedBy(12.dp),
                                ) {
                                    categorySpotlights.forEach { (cat, group) ->
                                        CategorySpotlightCard(
                                            category = cat,
                                            stories = group,
                                            relativeTime = ::timeLabel,
                                            onSeeCategory = { category = cat },
                                            onArticle = ::openHomeArticle,
                                        )
                                    }
                                }
                            }
                        }
                        "latest" -> if (visibleArticles.size > 1) {
                            item(key = "sec-latest-hdr") { SectionHeading("Latest Updates") }
                            items(visibleArticles.drop(1).take(20), key = { it.id }) { article ->
                                NewsArticleRow(article, ::openHomeArticle)
                                HorizontalDivider(color = MaterialTheme.colorScheme.surfaceVariant, modifier = Modifier.padding(horizontal = 16.dp))
                            }
                            if (visibleArticles.size > 21) {
                                item(key = "sec-more-hdr") { SectionHeading("More News") }
                                items(visibleArticles.drop(21), key = { "more-" + it.id }) { article ->
                                    NewsArticleRow(article, ::openHomeArticle)
                                }
                            }
                        }
                    }
                }''',
        "HomeScreen full customizable editorial layout",
    )
    replace_exact(
        app_kt,
        '''                if (hasMore && nextCursor != null) {
                    item {
                        TextButton(
                            onClick = { loadMore() },
                            enabled = !loadingMore,
                            modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 12.dp),
                        ) {
                            if (loadingMore) CircularProgressIndicator(modifier = Modifier.size(18.dp), strokeWidth = 2.dp)
                            else NTText("Load more stories")
                        }
                    }
                }
            }
        }
    }
}''',
        '''                if (hasMore && nextCursor != null) {
                    item {
                        TextButton(
                            onClick = { loadMore() },
                            enabled = !loadingMore,
                            modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 12.dp),
                        ) {
                            if (loadingMore) CircularProgressIndicator(modifier = Modifier.size(18.dp), strokeWidth = 2.dp)
                            else NTText("Load more stories")
                        }
                    }
                }
            }
        }
        if (showCustomizer) {
            HomeCustomizerDialog(
                config = homeFeedConfig,
                onSave = { cfg -> scope.launch { NativeSettingsStore.setHomeFeedConfig(appContext, cfg) } },
                onEditTopics = onTopics,
                onDismiss = { showCustomizer = false },
            )
        }
        if (showHomeStatePicker) {
            CompactRegionPickerDialog(
                regions = INDIA_LIVE_REGIONS,
                selectedCode = INDIA_LIVE_REGIONS.firstOrNull { it.name.equals(effectiveLocalState?.name, true) }?.code ?: "ALL",
                onSelect = { code ->
                    val picked = INDIA_LIVE_REGIONS.firstOrNull { it.code == code }
                    if (picked != null && code != "ALL") {
                        val slug = picked.name.lowercase().replace("&", "and").replace(Regex("[^a-z0-9]+"), "-").trim('-')
                        updateReaderPreferences(readerPreferences.copy(state = slug))
                        scope.launch { NativeSettingsStore.setCachedLocalState(appContext, NativeLocalState(slug, picked.name)) }
                    }
                },
                onDismiss = { showHomeStatePicker = false },
            )
        }
    }
}''',
        "HomeScreen customizer and state picker dialogs",
    )

    # DaybookSnapshotCard -> CompactPillDropdown
    replace_exact(
        app_kt,
        '''            var menuOpen by remember { mutableStateOf(false) }
            Box {
                TextButton(onClick = { menuOpen = true }) {
                    NTText(edition.date, style = MaterialTheme.typography.labelLarge)
                }
                androidx.compose.material3.DropdownMenu(
                    expanded = menuOpen,
                    onDismissRequest = { menuOpen = false },
                ) {
                    editions.forEach { option ->
                        androidx.compose.material3.DropdownMenuItem(
                            text = { NTText(option.date) },
                            onClick = {
                                onSelect(option.date)
                                menuOpen = false
                            },
                        )
                    }
                }
            }''',
        '''            CompactPillDropdown(
                selectedLabel = edition.date,
                options = editions.map { it.date to it.date },
                onSelect = onSelect,
            )''',
        "DaybookSnapshotCard compact date pill dropdown",
    )

    # TrendingRailCard -> polished card with rank badge & real views/reads/AI badge!
    replace_exact(
        app_kt,
        '''@Composable
private fun TrendingRailCard(article: NewsArticle, rank: Int, onArticle: (NewsArticle) -> Unit) {
    Column(
        Modifier.width(184.dp).clickable { onArticle(article) },
        verticalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        NewsTallyImage(
            model = article.image,
            contentDescription = article.title,
            modifier = Modifier.fillMaxWidth().aspectRatio(16f / 9f).clip(RoundedCornerShape(7.dp)),
            contentScale = ContentScale.Crop,
        )
        Row(verticalAlignment = Alignment.CenterVertically) {
            NTText("#${rank.toString().padStart(2, '0')}", color = MaterialTheme.colorScheme.primary, style = MaterialTheme.typography.labelLarge, fontWeight = FontWeight.Bold)
            NTText("  ·  ${article.category.uppercase()}", translate = false, color = MaterialTheme.colorScheme.onSurfaceVariant, style = MaterialTheme.typography.labelSmall, fontWeight = FontWeight.SemiBold, maxLines = 1)
        }
        NTText(
            article.title,
                                    translate = false,
            color = MaterialTheme.colorScheme.onSurface,
            fontWeight = FontWeight.SemiBold,
            style = MaterialTheme.typography.titleSmall,
            maxLines = 3,
            overflow = TextOverflow.Ellipsis,
        )
    }
}''',
        '''@Composable
private fun TrendingRailCard(article: NewsArticle, rank: Int, onArticle: (NewsArticle) -> Unit) {
    val badge = when {
        article.views > 0 && article.reads > 0 -> "${article.views} views · ${article.reads} reads"
        article.views > 0 -> "${article.views} views"
        article.reads > 0 -> "${article.reads} reads"
        article.isBreaking -> "Breaking · AI Pick"
        else -> "AI Velocity"
    }
    TrendingSignalCard(
        entry = NativeTrendingEntry(
            article = article,
            rank = rank,
            score = article.engagementScore,
            views = article.views,
            reads = article.reads,
            shares = article.shares,
            badgeLabel = badge,
        ),
        onArticle = onArticle,
    )
}''',
        "TrendingRailCard upgraded to TrendingSignalCard",
    )

    # SearchScreen: scrollToTopTick + 24h+7d trending + storyline panel in results
    replace_exact(
        app_kt,
        'private fun SearchScreen(repository: NewsTallyRepository, onArticle: (NewsArticle) -> Unit) {',
        'private fun SearchScreen(repository: NewsTallyRepository, scrollToTopTick: Int = 0, onArticle: (NewsArticle) -> Unit) {',
        "SearchScreen scrollToTopTick param",
    )
    replace_exact(
        app_kt,
        '    val scope = rememberCoroutineScope()\n    val categories = listOf(',
        '    val scope = rememberCoroutineScope()\n    val discoveryListState = rememberLazyListState()\n    val resultsListState = rememberLazyListState()\n    LaunchedEffect(scrollToTopTick) {\n        if (scrollToTopTick > 0) {\n            runCatching { if (submittedQuery.isBlank()) discoveryListState.animateScrollToItem(0) else resultsListState.animateScrollToItem(0) }\n        }\n    }\n    val categories = listOf(',
        "SearchScreen scroll states",
    )
    replace_exact(
        app_kt,
        '''                val articlesTask = async { runCatching { repository.trending("24h") }.getOrDefault(emptyList()) }
                history = historyTask.await()
                trendingQueries = queriesTask.await()
                trendingArticles = articlesTask.await()''',
        '''                val articlesTask = async { runCatching { repository.trending("24h") }.getOrDefault(emptyList()) }
                val articles7dTask = async { runCatching { repository.trending("7d") }.getOrDefault(emptyList()) }
                history = historyTask.await()
                trendingQueries = queriesTask.await()
                trendingArticles = (articlesTask.await() + articles7dTask.await()).distinctBy { it.id }.take(10)''',
        "SearchScreen real trending fallback to 7d",
    )
    replace_exact(
        app_kt,
        '''            } else {
                LazyColumn(
                    modifier = Modifier.fillMaxSize(),
                    contentPadding = androidx.compose.foundation.layout.PaddingValues(bottom = 92.dp),
                ) {''',
        '''            } else {
                LazyColumn(
                    state = discoveryListState,
                    modifier = Modifier.fillMaxSize(),
                    contentPadding = androidx.compose.foundation.layout.PaddingValues(bottom = 92.dp),
                ) {''',
        "SearchScreen discoveryListState",
    )
    replace_exact(
        app_kt,
        '''            LazyColumn(
                modifier = Modifier.fillMaxSize(),
                contentPadding = androidx.compose.foundation.layout.PaddingValues(bottom = 92.dp),
            ) {''',
        '''            LazyColumn(
                state = resultsListState,
                modifier = Modifier.fillMaxSize(),
                contentPadding = androidx.compose.foundation.layout.PaddingValues(bottom = 92.dp),
            ) {''',
        "SearchScreen resultsListState",
    )
    replace_exact(
        app_kt,
        '''                    items(visibleArticles, key = { "search-result-" + it.id }) { article ->
                        NewsArticleRow(article, onArticle)
                        HorizontalDivider(color = MaterialTheme.colorScheme.surfaceVariant, modifier = Modifier.padding(horizontal = 16.dp))
                    }''',
        '''                    val searchPanels = NativeForYouIntelligence.buildStorylinePanels(visibleArticles, limit = 2)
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
                    items(visibleArticles, key = { "search-result-" + it.id }) { article ->
                        NewsArticleRow(article, onArticle)
                        HorizontalDivider(color = MaterialTheme.colorScheme.surfaceVariant, modifier = Modifier.padding(horizontal = 16.dp))
                    }''',
        "SearchScreen smart storyline panels",
    )

    # Make IndiaRegionOption internal so CompactRegionPickerDialog shares it
    replace_exact(
        app_kt,
        'private data class IndiaRegionOption(val code: String, val name: String, val short: String, val type: String)',
        'internal data class IndiaRegionOption(val code: String, val name: String, val short: String, val type: String)',
        "IndiaRegionOption internal visibility",
    )

    # LiveScreen: scrollToTopTick + compact searchable region picker + developing storyline panels
    replace_exact(
        app_kt,
        'private fun LiveScreen(repository: NewsTallyRepository, onArticle: (NewsArticle) -> Unit) {',
        'private fun LiveScreen(repository: NewsTallyRepository, scrollToTopTick: Int = 0, onArticle: (NewsArticle) -> Unit) {',
        "LiveScreen scrollToTopTick param",
    )
    replace_exact(
        app_kt,
        '    var refreshing by remember { mutableStateOf(false) }\n    var error by remember { mutableStateOf("") }\n    val listState = rememberLazyListState()\n',
        '    var refreshing by remember { mutableStateOf(false) }\n    var error by remember { mutableStateOf("") }\n    val listState = rememberLazyListState()\n'
        '    LaunchedEffect(scrollToTopTick) {\n        if (scrollToTopTick > 0) runCatching { listState.animateScrollToItem(0) }\n    }\n',
        "LiveScreen scrollToTopTick effect",
    )
    replace_exact(
        app_kt,
        '''        if (showStatePicker) {
            androidx.compose.material3.AlertDialog(
                onDismissRequest = { showStatePicker = false },
                title = { NTText("Select State / Union Territory", fontWeight = FontWeight.ExtraBold) },
                text = {
                    LazyColumn(Modifier.heightIn(max = 420.dp)) {
                        items(INDIA_LIVE_REGIONS, key = { it.code }) { region ->
                            val isSelected = selectedState == region.code
                            Row(
                                Modifier.fillMaxWidth().clickable {
                                    selectedState = region.code
                                    showStatePicker = false
                                }.padding(horizontal = 8.dp, vertical = 12.dp),
                                verticalAlignment = Alignment.CenterVertically,
                            ) {
                                Column(Modifier.weight(1f)) {
                                    NTText(
                                        region.name,
                                        translate = false,
                                        style = MaterialTheme.typography.bodyMedium,
                                        fontWeight = if (isSelected) FontWeight.ExtraBold else FontWeight.Medium,
                                        color = if (isSelected) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurface,
                                    )
                                    NTText(
                                        when (region.type) {
                                            "ut" -> "Union Territory"
                                            "state" -> "State"
                                            else -> "National + All Regions"
                                        },
                                        translate = false,
                                        style = MaterialTheme.typography.labelSmall,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                                    )
                                }
                                NTText(region.code, translate = false, style = MaterialTheme.typography.labelSmall, fontWeight = FontWeight.Bold)
                            }
                        }
                    }
                },
                confirmButton = {
                    androidx.compose.material3.TextButton(onClick = { showStatePicker = false }) {
                        NTText("Close")
                    }
                },
            )
        }''',
        '''        if (showStatePicker) {
            CompactRegionPickerDialog(
                regions = INDIA_LIVE_REGIONS,
                selectedCode = selectedState,
                onSelect = { selectedState = it },
                onDismiss = { showStatePicker = false },
            )
        }''',
        "LiveScreen compact searchable state picker",
    )
    replace_exact(
        app_kt,
        '''                item {
                    NTText(
                        "DEVELOPING STORIES",
                        modifier = Modifier.padding(start = 16.dp, top = 8.dp, bottom = 7.dp),
                        style = MaterialTheme.typography.labelLarge,
                        color = MaterialTheme.colorScheme.primary,
                        fontWeight = FontWeight.ExtraBold,
                    )
                }
                items(articles, key = { it.id }) { article ->''',
        '''                val livePanels = NativeForYouIntelligence.buildStorylinePanels(articles, limit = 2)
                if (livePanels.isNotEmpty()) {
                    item(key = "live-panels-hdr") {
                        NTText(
                            "DEVELOPING STORYLINES",
                            modifier = Modifier.padding(start = 16.dp, top = 8.dp, bottom = 4.dp),
                            style = MaterialTheme.typography.labelSmall,
                            color = MaterialTheme.colorScheme.primary,
                            fontWeight = FontWeight.ExtraBold,
                            letterSpacing = 0.6.sp,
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
                item {
                    NTText(
                        "DEVELOPING STORIES",
                        modifier = Modifier.padding(start = 16.dp, top = 10.dp, bottom = 6.dp),
                        style = MaterialTheme.typography.labelSmall,
                        color = MaterialTheme.colorScheme.primary,
                        fontWeight = FontWeight.ExtraBold,
                        letterSpacing = 0.6.sp,
                    )
                }
                items(articles, key = { it.id }) { article ->''',
        "LiveScreen storyline panels",
    )

    # ProfileScreen: scrollToTopTick
    replace_exact(
        app_kt,
        'private fun ProfileScreen(\n    activity: FragmentActivity,\n    onAppLockChange: (Boolean) -> Unit,',
        'private fun ProfileScreen(\n    activity: FragmentActivity,\n    scrollToTopTick: Int = 0,\n    onAppLockChange: (Boolean) -> Unit,',
        "ProfileScreen scrollToTopTick param",
    )
    replace_exact(
        app_kt,
        '    val scope = rememberCoroutineScope()\n    var languagePickerOpen by remember { mutableStateOf(false) }',
        '    val scope = rememberCoroutineScope()\n    val profileListState = rememberLazyListState()\n    LaunchedEffect(scrollToTopTick) {\n        if (scrollToTopTick > 0) runCatching { profileListState.animateScrollToItem(0) }\n    }\n    var languagePickerOpen by remember { mutableStateOf(false) }',
        "ProfileScreen scrollToTopTick state",
    )
    replace_exact(
        app_kt,
        '        LazyColumn(contentPadding = androidx.compose.foundation.layout.PaddingValues(bottom = 92.dp)) {\n            item {\n                Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {',
        '        LazyColumn(state = profileListState, contentPadding = androidx.compose.foundation.layout.PaddingValues(bottom = 92.dp)) {\n            item {\n                Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {',
        "ProfileScreen attach profileListState",
    )

    print("Patched NewsTallyApp.kt successfully.")
    print("ALL Home redesign + Trending 10 + Storyline panels + scroll-to-top + compact pickers applied cleanly!")


if __name__ == "__main__":
    main()
