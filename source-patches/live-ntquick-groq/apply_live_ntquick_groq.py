#!/usr/bin/env python3
"""NewsTally Android 3.00.34:
1. Crash fix: eliminate ALL unsafe .first() / [0] / index accesses in LiveScreen, HomeScreen, SearchScreen, NativeShortsScreen, NativeForYouScreen, NativeCollectionsScreen.
2. Live News redesign: ultra-compact 2-bar header (~94dp vs ~182dp — cuts top chrome in half!) with LIVE badge + compact State/UT picker chip + refresh right inside BrandHeader.
3. NTquick redesign: full-bleed Inshorts-style vertical swipe short-news reader (42% edge-to-edge hero image + dark scrim + floating overlay controls + 58% crisp rounded editorial sheet + 60-word sharp brief + Read Full Story pill + Bookmark/Share/Not Interested + thin progress bar + counter).
4. Groq AI Intelligence integration: add models & repository calls for /ai/developing, /ai/editors-choice, /ai/trending-topics, /ai/trending-10 (gracefully falls back to Smart Desk heuristic until GROQ_API_KEY is added to newstally-api).
5. Dedicated Groq-powered pages inside NativeCollectionsScreen (Developing Stories, Editor's Choice, Trending Topics, Trending 10, Top 50, Year-wise) linked from Drawer & Profile Hub!
"""

from pathlib import Path
import sys


def replace_exact(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{path.name}: expected 1 match for [{label}], found {count}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def patch_models_and_repo(repo: Path) -> None:
    models = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app" / "data" / "NewsTallyModels.kt"
    m_text = models.read_text(encoding="utf-8")
    if "data class GroqDevelopingGroup(" not in m_text:
        m_text += """

data class GroqDevelopingGroup(
    val id: String,
    val title: String,
    val category: String,
    val summary: String,
    val whyItMatters: String,
    val heatScore: Int,
    val storyCount: Int,
    val updatedAt: String,
    val image: String?,
    val stories: List<NewsArticle>,
)

data class GroqTrendingTopic(
    val topic: String,
    val query: String,
    val category: String,
    val storyCount: Int,
    val heatScore: Int,
    val headline: String,
    val whyTrending: String,
)

data class GroqFeedResult<T>(
    val engine: String,
    val model: String,
    val generatedAt: String,
    val items: List<T>,
)
"""
        models.write_text(m_text, encoding="utf-8")
    print("Patched NewsTallyModels.kt -> Groq intelligence models")

    repo_kt = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app" / "data" / "NewsTallyRepository.kt"
    replace_exact(
        repo_kt,
        """    companion object {
        private val JSON_MEDIA_TYPE = "application/json; charset=utf-8".toMediaType()
    }""",
        """    suspend fun groqDevelopingStories(): GroqFeedResult<GroqDevelopingGroup> = withContext(Dispatchers.IO) {
        val obj = getJson(mainApi, "/ai/developing")
        val arr = obj.optJSONArray("items") ?: JSONArray()
        val groups = (0 until arr.length()).mapNotNull { idx ->
            val g = arr.optJSONObject(idx) ?: return@mapNotNull null
            val storiesArr = g.optJSONArray("stories") ?: JSONArray()
            val stories = (0 until storiesArr.length()).mapNotNull { sIdx ->
                storiesArr.optJSONObject(sIdx)?.let { NewsArticle.fromJson(it) }
            }.filter { it.id.isNotBlank() && it.title.isNotBlank() }
            if (stories.isEmpty()) return@mapNotNull null
            GroqDevelopingGroup(
                id = g.optString("id").ifBlank { "dev-$idx" },
                title = g.optString("title").ifBlank { stories.firstOrNull()?.title.orEmpty() },
                category = g.optString("category").ifBlank { "News" },
                summary = g.optString("summary"),
                whyItMatters = g.optString("whyItMatters"),
                heatScore = g.optInt("heatScore", 80),
                storyCount = g.optInt("storyCount", stories.size),
                updatedAt = g.optString("updatedAt"),
                image = g.optString("image").takeIf { it.startsWith("https://") } ?: stories.firstOrNull()?.image,
                stories = stories,
            )
        }
        GroqFeedResult(
            engine = obj.optString("engine", "heuristic"),
            model = obj.optString("model", ""),
            generatedAt = obj.optString("generatedAt", ""),
            items = groups,
        )
    }

    suspend fun groqEditorsChoice(): GroqFeedResult<NewsArticle> = withContext(Dispatchers.IO) {
        val obj = getJson(mainApi, "/ai/editors-choice")
        val arr = obj.optJSONArray("items") ?: JSONArray()
        val items = (0 until arr.length()).mapNotNull { idx ->
            val item = arr.optJSONObject(idx) ?: return@mapNotNull null
            val base = NewsArticle.fromJson(item)
            val note = item.optString("editorNote").ifBlank { base.whyItMatters }
            val impact = item.optInt("impactScore", 0)
            base.copy(
                discoveryReason = note,
                discoveryRank = if (impact > 0) impact else base.discoveryRank,
            )
        }.filter { it.id.isNotBlank() && it.title.isNotBlank() }
        GroqFeedResult(
            engine = obj.optString("engine", "heuristic"),
            model = obj.optString("model", ""),
            generatedAt = obj.optString("generatedAt", ""),
            items = items,
        )
    }

    suspend fun groqTrendingTopics(): GroqFeedResult<GroqTrendingTopic> = withContext(Dispatchers.IO) {
        val obj = getJson(mainApi, "/ai/trending-topics")
        val arr = obj.optJSONArray("items") ?: JSONArray()
        val items = (0 until arr.length()).mapNotNull { idx ->
            val t = arr.optJSONObject(idx) ?: return@mapNotNull null
            val topic = t.optString("topic").trim()
            if (topic.isBlank()) return@mapNotNull null
            GroqTrendingTopic(
                topic = topic,
                query = t.optString("query").ifBlank { topic },
                category = t.optString("category").ifBlank { "Trending" },
                storyCount = t.optInt("storyCount", 1),
                heatScore = t.optInt("heatScore", 70),
                headline = t.optString("headline"),
                whyTrending = t.optString("whyTrending"),
            )
        }
        GroqFeedResult(
            engine = obj.optString("engine", "heuristic"),
            model = obj.optString("model", ""),
            generatedAt = obj.optString("generatedAt", ""),
            items = items,
        )
    }

    suspend fun groqTrending10(): GroqFeedResult<NewsArticle> = withContext(Dispatchers.IO) {
        val obj = getJson(mainApi, "/ai/trending-10")
        val arr = obj.optJSONArray("items") ?: JSONArray()
        val items = (0 until arr.length()).mapNotNull { idx ->
            val item = arr.optJSONObject(idx) ?: return@mapNotNull null
            val base = NewsArticle.fromJson(item)
            val reason = item.optString("trendReason").ifBlank { base.discoveryReason }
            val rank = item.optInt("rank", idx + 1)
            base.copy(discoveryReason = reason, discoveryRank = rank)
        }.filter { it.id.isNotBlank() && it.title.isNotBlank() }
        GroqFeedResult(
            engine = obj.optString("engine", "heuristic"),
            model = obj.optString("model", ""),
            generatedAt = obj.optString("generatedAt", ""),
            items = items,
        )
    }

    companion object {
        private val JSON_MEDIA_TYPE = "application/json; charset=utf-8".toMediaType()
    }""",
        "NewsTallyRepository Groq AI methods",
    )
    print("Patched NewsTallyRepository.kt -> /ai/developing, /ai/editors-choice, /ai/trending-topics, /ai/trending-10")


def patch_app_kt(repo: Path) -> None:
    app = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app" / "ui" / "NewsTallyApp.kt"

    # 1. Import itemsIndexed for crash-free LazyColumn rendering
    replace_exact(
        app,
        "import androidx.compose.foundation.lazy.items\n",
        """import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.itemsIndexed
""",
        "NewsTallyApp itemsIndexed import",
    )
    replace_exact(
        app,
        "import androidx.compose.material.icons.outlined.MenuBook\n",
        """import androidx.compose.material.icons.outlined.AutoAwesome
import androidx.compose.material.icons.outlined.LocalFireDepartment
import androidx.compose.material.icons.outlined.MenuBook
import androidx.compose.material.icons.outlined.StarOutline
import androidx.compose.material.icons.outlined.Timeline
""",
        "NewsTallyApp Groq drawer icons",
    )

    # 2. Add Developing Stories, Editor's Choice, and Trending Topics into Drawer
    replace_exact(
        app,
        """                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 46.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("Trending 10", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.COLLECTIONS && collectionMode == "trending",
                        onClick = { collectionMode = "trending"; navigateTo(AppTab.COLLECTIONS) },
                        icon = { Icon(Icons.Default.TrendingUp, contentDescription = null, modifier = Modifier.size(21.dp)) },
                    )""",
        """                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 46.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("Developing Stories", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.COLLECTIONS && collectionMode == "developing",
                        onClick = { collectionMode = "developing"; navigateTo(AppTab.COLLECTIONS) },
                        icon = { Icon(Icons.Outlined.Timeline, contentDescription = null, modifier = Modifier.size(21.dp)) },
                    )
                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 46.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("Editor's Choice", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.COLLECTIONS && collectionMode == "editors-choice",
                        onClick = { collectionMode = "editors-choice"; navigateTo(AppTab.COLLECTIONS) },
                        icon = { Icon(Icons.Outlined.StarOutline, contentDescription = null, modifier = Modifier.size(21.dp)) },
                    )
                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 46.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("Trending Topics", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.COLLECTIONS && collectionMode == "topics-trending",
                        onClick = { collectionMode = "topics-trending"; navigateTo(AppTab.COLLECTIONS) },
                        icon = { Icon(Icons.Outlined.LocalFireDepartment, contentDescription = null, modifier = Modifier.size(21.dp)) },
                    )
                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 46.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("Trending 10", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.COLLECTIONS && collectionMode == "trending",
                        onClick = { collectionMode = "trending"; navigateTo(AppTab.COLLECTIONS) },
                        icon = { Icon(Icons.Default.TrendingUp, contentDescription = null, modifier = Modifier.size(21.dp)) },
                    )""",
        "Drawer add Developing / Editors Choice / Trending Topics",
    )

    # 3. Route new destination keys from ProfileHub into COLLECTIONS
    replace_exact(
        app,
        '"trending", "headlines", "year" -> {',
        '"developing", "editors-choice", "topics-trending", "trending", "headlines", "year" -> {',
        "onOpenDestination Groq collections",
    )

    # 4. Pass onSearchTopic callback to NativeCollectionsScreen so tapping a trending topic opens Search!
    replace_exact(
        app,
        """                            AppTab.COLLECTIONS -> NativeCollectionsScreen(repository, collectionMode) { item ->
                                selectedArticle = item
                                articleOrigin = AppTab.COLLECTIONS
                                tab = AppTab.ARTICLE
                            }""",
        """                            AppTab.COLLECTIONS -> NativeCollectionsScreen(
                                repository = repository,
                                initialMode = collectionMode,
                                onSearchTopic = { switchPrimary(AppTab.SEARCH) {} },
                            ) { item ->
                                selectedArticle = item
                                articleOrigin = AppTab.COLLECTIONS
                                tab = AppTab.ARTICLE
                            }""",
        "NativeCollectionsScreen onSearchTopic wiring",
    )

    # 5. CRASH FIXES in HomeScreen & SearchScreen (zero unsafe .first())
    replace_exact(
        app,
        """                    EditorialHeroCard(
                        article = visibleArticles.first(),
                        relativeTime = timeLabel(visibleArticles.first().publishedAt),
                        onArticle = ::openHomeArticle,
                    )""",
        """                    val leadHome = visibleArticles.firstOrNull()
                    if (leadHome != null) {
                        EditorialHeroCard(
                            article = leadHome,
                            relativeTime = timeLabel(leadHome.publishedAt),
                            onArticle = ::openHomeArticle,
                        )
                    }""",
        "HomeScreen safe lead firstOrNull",
    )
    replace_exact(
        app,
        "val edition = daybookEditions.find { it.date == selectedDaybookDate } ?: daybookEditions.first()",
        "val edition = daybookEditions.find { it.date == selectedDaybookDate } ?: daybookEditions.firstOrNull() ?: return@item",
        "HomeScreen safe daybook firstOrNull",
    )
    replace_exact(
        app,
        """                    } else if (visibleArticles.isNotEmpty()) {
                        val topResult = visibleArticles.first()""",
        """                    } else if (visibleArticles.isNotEmpty()) {
                        val topResult = visibleArticles.firstOrNull()
                        if (topResult != null) {""",
        "SearchScreen safe topResult firstOrNull start",
    )
    replace_exact(
        app,
        """                        items(visibleArticles.drop(1), key = { "search-result-" + it.id }) { article ->
                            GoogleResultCard(
                                article = article,
                                query = submittedQuery,
                                featured = false,
                                onClick = { onArticle(article) },
                            )
                            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant, modifier = Modifier.padding(horizontal = 16.dp))
                        }""",
        """                        items(visibleArticles.drop(1), key = { "search-result-" + it.id }) { article ->
                            GoogleResultCard(
                                article = article,
                                query = submittedQuery,
                                featured = false,
                                onClick = { onArticle(article) },
                            )
                            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant, modifier = Modifier.padding(horizontal = 16.dp))
                        }
                        }""",
        "SearchScreen safe topResult firstOrNull end",
    )

    # 6. LIVE SCREEN: CRASH FIX (snapshot + firstOrNull + itemsIndexed) + ULTRA-COMPACT 2-BAR HEADER!
    replace_exact(
        app,
        """            trailingAction = {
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
        }""",
        """            trailingAction = {
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(2.dp)) {
                    Surface(
                        onClick = { showStatePicker = true },
                        shape = CircleShape,
                        color = MaterialTheme.colorScheme.primaryContainer,
                        border = BorderStroke(1.dp, MaterialTheme.colorScheme.primary.copy(alpha = 0.35f)),
                    ) {
                        Row(
                            Modifier.padding(horizontal = 9.dp, vertical = 5.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(3.dp),
                        ) {
                            Icon(Icons.Default.LocationOn, contentDescription = null, modifier = Modifier.size(12.dp), tint = MaterialTheme.colorScheme.primary)
                            NTText(
                                if (selectedState == "ALL") "India ▾" else activeRegion.short + " ▾",
                                translate = false,
                                fontSize = 11.sp,
                                fontWeight = FontWeight.Bold,
                                color = MaterialTheme.colorScheme.primary,
                                maxLines = 1,
                            )
                        }
                    }
                    NtmIconAction(description = "Refresh live updates", onClick = { refresh(showSpinner = true) }) {
                        Icon(Icons.Default.Refresh, contentDescription = null, modifier = Modifier.size(20.dp), tint = MaterialTheme.colorScheme.onSurface)
                    }
                }
            },
        )
        NativeCategoryTabs(
            items = categories,
            selected = selectedCategory,
            modifier = Modifier.fillMaxWidth().height(40.dp).padding(horizontal = 8.dp),
        ) { selectedCategory = it }""",
        "LiveScreen ultra-compact 2-bar header",
    )

    replace_exact(
        app,
        """            else -> LazyColumn(
                state = listState,
                modifier = Modifier.widthIn(max = 900.dp).fillMaxWidth().align(Alignment.CenterHorizontally),
                contentPadding = androidx.compose.foundation.layout.PaddingValues(top = 10.dp, bottom = 92.dp),
            ) {
                val lead = articles.first()
                item(key = "live-lead-" + lead.id) {""",
        """            else -> {
                val liveSnapshot = articles.toList()
                val lead = liveSnapshot.firstOrNull()
                LazyColumn(
                    state = listState,
                    modifier = Modifier.widthIn(max = 900.dp).fillMaxWidth().align(Alignment.CenterHorizontally),
                    contentPadding = androidx.compose.foundation.layout.PaddingValues(top = 6.dp, bottom = 92.dp),
                ) {
                    item(key = "live-meta-bar") {
                        Row(
                            Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 4.dp),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            NTText(
                                if (selectedState == "ALL") "ALL INDIA LIVE FEED" else "${activeRegion.name.uppercase()} LIVE FEED",
                                translate = false,
                                style = MaterialTheme.typography.labelSmall,
                                fontWeight = FontWeight.ExtraBold,
                                color = MaterialTheme.colorScheme.primary,
                                letterSpacing = 0.6.sp,
                                modifier = Modifier.weight(1f),
                            )
                            Icon(Icons.Default.Schedule, contentDescription = null, modifier = Modifier.size(12.dp), tint = MaterialTheme.colorScheme.onSurfaceVariant)
                            Spacer(Modifier.width(4.dp))
                            NTText(
                                if (generatedAt.isBlank()) "Just now" else timeLabel(generatedAt),
                                translate = false,
                                style = MaterialTheme.typography.labelSmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                            )
                        }
                    }
                    if (lead != null) item(key = "live-lead-" + lead.id) {""",
        "LiveScreen crash-safe snapshot + inline updated bar",
    )

    replace_exact(
        app,
        """                items(articles.drop(1).size, key = { "live-item-" + articles[it + 1].id }) { relIdx ->
                    val article = articles[relIdx + 1]""",
        """                itemsIndexed(liveSnapshot.drop(1), key = { _, item -> "live-item-" + item.id }) { relIdx, article ->""",
        "LiveScreen crash-safe itemsIndexed",
    )
    replace_exact(
        app,
        """                if (nextCursor != null) {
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

@Composable
private fun AskNewsTallyScreen""",
        """                if (nextCursor != null) {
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
}

@Composable
private fun AskNewsTallyScreen""",
        "LiveScreen close snapshot block",
    )
    print("Patched NewsTallyApp.kt -> fixed Live/Home/Search crashes, compact 2-bar Live header, Groq drawer links")


def patch_for_you_and_profile_hub(repo: Path) -> None:
    fy = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app" / "ui" / "NativeForYouScreen.kt"
    replace_exact(
        fy,
        """                        Column(Modifier.weight(1.2f), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                            NativeForYouStoryCard(
                                entry = ranked[0],""",
        """                        Column(Modifier.weight(1.2f), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                            val topRanked = ranked.firstOrNull()
                            if (topRanked != null) NativeForYouStoryCard(
                                entry = topRanked,""",
        "NativeForYouScreen safe ranked.firstOrNull",
    )

    hub = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app" / "ui" / "NativeProfileHub.kt"
    replace_exact(
        hub,
        """import androidx.compose.material.icons.filled.TrendingUp""",
        """import androidx.compose.material.icons.filled.Star
import androidx.compose.material.icons.filled.Timeline
import androidx.compose.material.icons.filled.TrendingUp""",
        "NativeProfileHub extra icons",
    )
    replace_exact(
        hub,
        """            links = listOf(
                ProfileHubLink("Trending 10", "Views, reads & AI velocity ranking", icon = Icons.Default.TrendingUp, accent = Color(0xFFEA580C), destination = "trending"),""",
        """            links = listOf(
                ProfileHubLink("Developing Stories", "Groq AI storyline clusters & live timelines", icon = Icons.Default.Timeline, accent = Color(0xFFDC2626), destination = "developing"),
                ProfileHubLink("Editor's Choice", "Curated high-impact picks with context", icon = Icons.Default.Star, accent = Color(0xFFCA8A04), destination = "editors-choice"),
                ProfileHubLink("Trending Topics", "Active topics across India right now", icon = Icons.Default.Whatshot, accent = Color(0xFFEA580C), destination = "topics-trending"),
                ProfileHubLink("Trending 10", "Views, reads & AI velocity ranking", icon = Icons.Default.TrendingUp, accent = Color(0xFF2563EB), destination = "trending"),""",
        "NativeProfileHub Groq Discover links",
    )
    print("Patched NativeForYouScreen.kt & NativeProfileHub.kt")


def patch_discovery_ntquick_and_collections(repo: Path) -> None:
    disc = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app" / "ui" / "NativeDiscoveryScreens.kt"
    replace_exact(
        disc,
        "import androidx.compose.foundation.lazy.items\n",
        """import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.ui.graphics.Brush
import androidx.compose.foundation.BorderStroke
import androidx.compose.material.icons.filled.AutoAwesome
import androidx.compose.material.icons.filled.LocationOn
import androidx.compose.material.icons.filled.Star
import androidx.compose.material.icons.filled.Timeline
import androidx.compose.material.icons.filled.Whatshot
import androidx.compose.material3.LinearProgressIndicator
""",
        "NativeDiscoveryScreens extra imports",
    )

    # 1. Crash-safe VerticalPager key & page lookup in NTquick
    replace_exact(
        disc,
        """                VerticalPager(
                    state = pagerState,
                    modifier = Modifier.fillMaxSize(),
                    key = { index -> stories[index].id },
                    beyondViewportPageCount = 1,
                ) { page ->
                    val story = stories[page]""",
        """                val shortSnapshot = stories.toList()
                VerticalPager(
                    state = pagerState,
                    modifier = Modifier.fillMaxSize(),
                    key = { index -> shortSnapshot.getOrNull(index)?.id ?: "short-$index" },
                    beyondViewportPageCount = 1,
                ) { page ->
                    val story = shortSnapshot.getOrNull(page) ?: return@VerticalPager""",
        "NTquick crash-safe VerticalPager",
    )

    # 2. Redesign NativeInshortsStory -> sleek full-bleed Inshorts-style reader!
    disc_text = disc.read_text(encoding="utf-8")
    s_idx = disc_text.find("@Composable\nprivate fun NativeInshortsStory(")
    e_idx = disc_text.find("private fun shortNewsBrief(", s_idx + 1)
    if s_idx < 0 or e_idx < 0:
        raise SystemExit("NativeInshortsStory boundaries not found")

    new_inshorts_card = r'''@Composable
private fun NativeInshortsStory(
    article: NewsArticle,
    pageNumber: Int,
    totalStories: Int,
    isSaved: Boolean,
    isLoadingMore: Boolean,
    moreError: String,
    onRetryMore: () -> Unit,
    onOpen: () -> Unit,
    onSave: () -> Unit,
    onShare: () -> Unit,
    onNotInterested: () -> Unit = {},
) {
    val darkMode = MaterialTheme.colorScheme.background.luminance() < 0.5f
    val categoryColor = newsCategoryColor(article.category, darkMode)
    val summary = shortNewsBrief(
        article.summary.ifBlank { article.description.ifBlank { article.body } },
    )
    val sourceLabel = article.sourceLabel.ifBlank { article.source }.ifBlank { "NewsTally Desk" }
    val timeText = quickNewsTime(article.publishedAt.ifBlank { article.updatedAt })
    val locationText = listOf(article.district, article.stateName.ifBlank { article.state }).filter { it.isNotBlank() }.distinct().joinToString(", ")
    val progress = if (totalStories > 0) pageNumber.toFloat() / totalStories.toFloat() else 0f

    Box(
        modifier = Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background),
    ) {
        Column(modifier = Modifier.fillMaxSize()) {
            // Top 42%: Edge-to-edge hero visual with subtle editorial scrim
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .weight(0.42f)
                    .clickable(onClick = onOpen),
            ) {
                if (!article.image.isNullOrBlank()) {
                    NewsTallyImage(
                        model = article.image,
                        contentDescription = article.title,
                        modifier = Modifier.fillMaxSize(),
                        contentScale = ContentScale.Crop,
                    )
                } else {
                    Box(
                        modifier = Modifier
                            .fillMaxSize()
                            .background(
                                Brush.linearGradient(
                                    colors = listOf(
                                        categoryColor.copy(alpha = if (darkMode) 0.35f else 0.22f),
                                        MaterialTheme.colorScheme.surfaceVariant,
                                    ),
                                ),
                            ),
                        contentAlignment = Alignment.Center,
                    ) {
                        NewsTallyWordmark(fontSize = 30.sp)
                    }
                }
                Box(
                    modifier = Modifier
                        .fillMaxSize()
                        .background(
                            Brush.verticalGradient(
                                colors = listOf(
                                    Color.Black.copy(alpha = 0.08f),
                                    Color.Transparent,
                                    Color.Black.copy(alpha = 0.68f),
                                ),
                            ),
                        ),
                )
                Row(
                    modifier = Modifier
                        .align(Alignment.BottomStart)
                        .fillMaxWidth()
                        .padding(start = 16.dp, end = 16.dp, bottom = 28.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    Surface(
                        shape = CircleShape,
                        color = categoryColor.copy(alpha = 0.92f),
                    ) {
                        NTText(
                            article.category.uppercase(),
                            translate = false,
                            color = Color.White,
                            fontSize = 10.sp,
                            fontWeight = FontWeight.ExtraBold,
                            modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp),
                        )
                    }
                    if (article.isBreaking || article.isLiveNews) {
                        Surface(shape = CircleShape, color = Color(0xFFDC2626)) {
                            NTText(
                                "LIVE",
                                color = Color.White,
                                fontSize = 10.sp,
                                fontWeight = FontWeight.ExtraBold,
                                modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp),
                            )
                        }
                    }
                    Spacer(Modifier.weight(1f))
                    if (timeText.isNotBlank()) {
                        Surface(shape = CircleShape, color = Color.Black.copy(alpha = 0.55f)) {
                            NTText(
                                timeText,
                                translate = false,
                                color = Color.White,
                                fontSize = 10.sp,
                                fontWeight = FontWeight.SemiBold,
                                modifier = Modifier.padding(horizontal = 9.dp, vertical = 4.dp),
                            )
                        }
                    }
                }
            }

            // Bottom 58%: Crisp Inshorts-style rounded editorial reading sheet
            Surface(
                modifier = Modifier.fillMaxWidth().weight(0.58f),
                shape = RoundedCornerShape(topStart = 24.dp, topEnd = 24.dp),
                color = MaterialTheme.colorScheme.background,
                tonalElevation = 0.dp,
            ) {
                Column(
                    modifier = Modifier
                        .fillMaxSize()
                        .padding(start = 18.dp, end = 18.dp, top = 18.dp, bottom = 76.dp),
                ) {
                    NTText(
                        article.title,
                        translate = false,
                        color = MaterialTheme.colorScheme.onSurface,
                        style = MaterialTheme.typography.titleLarge,
                        fontWeight = FontWeight.ExtraBold,
                        lineHeight = 27.sp,
                        maxLines = 4,
                        overflow = TextOverflow.Ellipsis,
                        modifier = Modifier.clickable(onClick = onOpen),
                    )

                    Spacer(Modifier.height(10.dp))

                    NTText(
                        summary.ifBlank { "Tap Read full story for complete verified details and context." },
                        translate = false,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        style = MaterialTheme.typography.bodyMedium,
                        fontSize = 15.5.sp,
                        lineHeight = 24.sp,
                        maxLines = 8,
                        overflow = TextOverflow.Ellipsis,
                    )

                    Spacer(Modifier.height(12.dp))

                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        if (locationText.isNotBlank()) {
                            Surface(
                                shape = CircleShape,
                                color = MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.55f),
                            ) {
                                Row(
                                    Modifier.padding(horizontal = 8.dp, vertical = 4.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(3.dp),
                                ) {
                                    Icon(Icons.Default.LocationOn, contentDescription = null, modifier = Modifier.size(12.dp), tint = MaterialTheme.colorScheme.primary)
                                    NTText(locationText, translate = false, fontSize = 10.sp, fontWeight = FontWeight.Bold, color = MaterialTheme.colorScheme.onPrimaryContainer, maxLines = 1)
                                }
                            }
                        }
                        NTText(
                            sourceLabel,
                            translate = false,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            style = MaterialTheme.typography.labelSmall,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis,
                            modifier = Modifier.weight(1f),
                        )
                    }

                    Spacer(Modifier.weight(1f))

                    // Bottom action bar: Read Full Story pill + Bookmark / Share / Not Interested
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        Button(
                            onClick = onOpen,
                            shape = CircleShape,
                            contentPadding = PaddingValues(horizontal = 16.dp, vertical = 0.dp),
                            modifier = Modifier.height(38.dp),
                        ) {
                            NTText("Read full story", fontSize = 12.sp, fontWeight = FontWeight.Bold)
                            Icon(Icons.Default.ChevronRight, contentDescription = null, modifier = Modifier.size(16.dp))
                        }
                        Spacer(Modifier.weight(1f))
                        IconButton(onClick = onSave, modifier = Modifier.size(38.dp)) {
                            Icon(
                                Icons.Default.Bookmark,
                                contentDescription = if (isSaved) "Remove bookmark" else "Save news",
                                tint = if (isSaved) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurfaceVariant,
                                modifier = Modifier.size(21.dp),
                            )
                        }
                        IconButton(onClick = onShare, modifier = Modifier.size(38.dp)) {
                            Icon(
                                Icons.Default.Share,
                                contentDescription = "Share news",
                                tint = MaterialTheme.colorScheme.onSurfaceVariant,
                                modifier = Modifier.size(20.dp),
                            )
                        }
                        IconButton(onClick = onNotInterested, modifier = Modifier.size(36.dp)) {
                            Icon(
                                Icons.Default.Close,
                                contentDescription = "Not interested",
                                tint = MaterialTheme.colorScheme.onSurfaceVariant,
                                modifier = Modifier.size(18.dp),
                            )
                        }
                    }

                    Spacer(Modifier.height(8.dp))

                    LinearProgressIndicator(
                        progress = { progress.coerceIn(0f, 1f) },
                        modifier = Modifier.fillMaxWidth().height(2.5.dp).clip(CircleShape),
                        color = MaterialTheme.colorScheme.primary,
                        trackColor = MaterialTheme.colorScheme.outlineVariant,
                    )
                    Spacer(Modifier.height(5.dp))
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        NTText(
                            pageNumber.toString().padStart(2, '0') + " / " + totalStories.toString().padStart(2, '0'),
                            translate = false,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            fontSize = 10.sp,
                            fontWeight = FontWeight.Bold,
                        )
                        Spacer(Modifier.weight(1f))
                        NTText(
                            if (isLoadingMore) "Loading next…" else "Swipe up for next story",
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            fontSize = 10.sp,
                        )
                    }
                    if (moreError.isNotBlank()) {
                        TextButton(
                            onClick = onRetryMore,
                            contentPadding = PaddingValues(horizontal = 0.dp, vertical = 2.dp),
                        ) {
                            NTText("Could not load more · Tap to retry")
                        }
                    }
                }
            }
        }
    }
}

'''
    disc.write_text(disc_text[:s_idx] + new_inshorts_card + disc_text[e_idx:], encoding="utf-8")

    # 3. Upgrade NativeCollectionsScreen with Groq AI Developing Stories, Editor's Choice, Trending Topics, Trending 10!
    disc_text = disc.read_text(encoding="utf-8")
    cs_idx = disc_text.find("@Composable\nfun NativeCollectionsScreen(")
    ce_idx = disc_text.find("@Composable\nfun NativeTopicPreferencesScreen(", cs_idx + 1)
    if cs_idx < 0 or ce_idx < 0:
        raise SystemExit("NativeCollectionsScreen boundaries not found")

    new_collections = r'''@Composable
fun NativeCollectionsScreen(
    repository: NewsTallyRepository,
    initialMode: String,
    onSearchTopic: (String) -> Unit = {},
    onOpenArticle: (NewsArticle) -> Unit,
) {
    var mode by remember(initialMode) { mutableStateOf(initialMode) }
    var period by remember { mutableStateOf("24h") }
    var year by remember { mutableStateOf(2026) }
    var stories by remember { mutableStateOf(emptyList<NewsArticle>()) }
    var developingGroups by remember { mutableStateOf(emptyList<`in`.newstally.app.data.GroqDevelopingGroup>()) }
    var trendingTopics by remember { mutableStateOf(emptyList<`in`.newstally.app.data.GroqTrendingTopic>()) }
    var engineBadge by remember { mutableStateOf("SMART DESK") }
    var loading by remember { mutableStateOf(true) }
    var error by remember { mutableStateOf("") }
    val isDark = MaterialTheme.colorScheme.background.luminance() < 0.5f

    LaunchedEffect(mode, period, year) {
        loading = true
        error = ""
        try {
            when (mode) {
                "developing" -> {
                    val res = repository.groqDevelopingStories()
                    developingGroups = res.items
                    engineBadge = if (res.engine == "groq") "GROQ AI" else "SMART DESK"
                }
                "editors-choice" -> {
                    val res = repository.groqEditorsChoice()
                    stories = res.items.distinctBy { it.id }
                    engineBadge = if (res.engine == "groq") "GROQ AI" else "SMART DESK"
                }
                "topics-trending" -> {
                    val res = repository.groqTrendingTopics()
                    trendingTopics = res.items
                    engineBadge = if (res.engine == "groq") "GROQ AI" else "SMART DESK"
                }
                "trending" -> {
                    val groqRes = runCatching { repository.groqTrending10() }.getOrNull()
                    if (groqRes != null && groqRes.items.isNotEmpty()) {
                        stories = groqRes.items.distinctBy { it.id }
                        engineBadge = if (groqRes.engine == "groq") "GROQ AI" else "SMART DESK"
                    } else {
                        val top50Ids = runCatching { repository.discoveryFeed("top50", 50).articles.map { it.id }.toSet() }.getOrDefault(emptySet())
                        val a24 = runCatching { repository.trending("24h") }.getOrDefault(emptyList())
                        val a7 = runCatching { repository.trending(if (period == "24h") "7d" else period) }.getOrDefault(emptyList())
                        val pool = runCatching { repository.homeFeed("All").articles }.getOrDefault(emptyList())
                        stories = `in`.newstally.app.data.NativeForYouIntelligence.buildDistinctTrending10(
                            analytics24h = a24,
                            analytics7d = a7,
                            feedPool = pool,
                            top50Ids = top50Ids,
                            limit = 10,
                        ).map { it.article }.distinctBy { it.id }
                        engineBadge = "SMART DESK"
                    }
                }
                "year" -> {
                    stories = repository.archive(year).distinctBy { it.id }
                    engineBadge = "ARCHIVE"
                }
                else -> {
                    stories = repository.discoveryFeed("top50", 50).articles.distinctBy { it.id }
                    engineBadge = "DIGEST"
                }
            }
        } catch (exception: Exception) {
            stories = emptyList()
            developingGroups = emptyList()
            trendingTopics = emptyList()
            error = exception.message ?: "News collection could not be loaded."
        } finally {
            loading = false
        }
    }

    val headerTitle = when (mode) {
        "developing" -> "Developing Stories"
        "editors-choice" -> "Editor's Choice"
        "topics-trending" -> "Trending Topics"
        "trending" -> "Trending 10"
        "headlines" -> "Top 50"
        else -> "$year Archive"
    }

    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        NativeBrandHeader(headerTitle)
        Row(
            Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 6.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            NTText(
                when (mode) {
                    "developing" -> "Connected live & newsroom storylines tracked continuously."
                    "editors-choice" -> "Curated high-impact verified stories with editorial notes."
                    "topics-trending" -> "What India is reading and searching right now."
                    "trending" -> "Views, reads & AI velocity — separate from Top 50."
                    "headlines" -> "The latest essential NewsTally headlines."
                    else -> "Verified NewsTally stories organised by year."
                },
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                modifier = Modifier.weight(1f),
            )
            Surface(shape = CircleShape, color = MaterialTheme.colorScheme.primaryContainer) {
                NTText(
                    engineBadge,
                    translate = false,
                    fontSize = 9.sp,
                    fontWeight = FontWeight.ExtraBold,
                    color = MaterialTheme.colorScheme.onPrimaryContainer,
                    modifier = Modifier.padding(horizontal = 8.dp, vertical = 3.dp),
                )
            }
        }
        NativeCategoryTabs(
            items = listOf("Developing", "Editor's Choice", "Topics", "Trending 10", "Top 50", "Year-wise"),
            selected = when (mode) {
                "developing" -> "Developing"
                "editors-choice" -> "Editor's Choice"
                "topics-trending" -> "Topics"
                "headlines" -> "Top 50"
                "year" -> "Year-wise"
                else -> "Trending 10"
            },
            modifier = Modifier.fillMaxWidth().padding(horizontal = 10.dp),
        ) { label ->
            mode = when (label) {
                "Developing" -> "developing"
                "Editor's Choice" -> "editors-choice"
                "Topics" -> "topics-trending"
                "Top 50" -> "headlines"
                "Year-wise" -> "year"
                else -> "trending"
            }
        }
        if (mode == "trending") {
            NativeCategoryTabs(items = listOf("Today", "7 Days", "30 Days"), selected = when (period) { "7d" -> "7 Days"; "30d" -> "30 Days"; else -> "Today" }) { label -> period = when (label) { "7 Days" -> "7d"; "30 Days" -> "30d"; else -> "24h" } }
        }
        if (mode == "year") {
            NativeCategoryTabs(items = listOf(2026, 2025, 2024, 2023, 2022, 2021, 2020).map(Int::toString), selected = year.toString()) { year = it.toIntOrNull() ?: year }
        }
        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
        when {
            loading -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator(color = MaterialTheme.colorScheme.primary) }
            error.isNotBlank() -> NativeEmptyState(error)
            mode == "developing" -> {
                if (developingGroups.isEmpty()) NativeEmptyState("Fresh developing storylines are being tracked.")
                else LazyColumn(contentPadding = PaddingValues(14.dp, 12.dp, 14.dp, 92.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    items(developingGroups, key = { it.id }) { group ->
                        val catColor = newsCategoryColor(group.category, isDark)
                        Card(
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(18.dp),
                            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                            border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
                            elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                        ) {
                            Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                    Surface(shape = CircleShape, color = catColor.copy(alpha = 0.14f)) {
                                        NTText(group.category.uppercase(), translate = false, color = catColor, fontSize = 10.sp, fontWeight = FontWeight.ExtraBold, modifier = Modifier.padding(horizontal = 8.dp, vertical = 3.dp))
                                    }
                                    NTText("${group.storyCount} updates", translate = false, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant, modifier = Modifier.weight(1f))
                                    Surface(shape = CircleShape, color = Color(0x22EF4444)) {
                                        NTText("Heat ${group.heatScore}", translate = false, color = Color(0xFFEF4444), fontSize = 10.sp, fontWeight = FontWeight.Bold, modifier = Modifier.padding(horizontal = 8.dp, vertical = 3.dp))
                                    }
                                }
                                NTText(group.title, translate = false, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.ExtraBold, lineHeight = 23.sp)
                                if (group.summary.isNotBlank()) {
                                    NTText(group.summary, translate = false, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 3, overflow = TextOverflow.Ellipsis)
                                }
                                HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
                                group.stories.forEach { st ->
                                    Row(
                                        Modifier.fillMaxWidth().clickable { onOpenArticle(st) }.padding(vertical = 5.dp),
                                        verticalAlignment = Alignment.CenterVertically,
                                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                                    ) {
                                        Box(Modifier.size(7.dp).clip(CircleShape).background(if (st.isLiveNews) Color(0xFFEF4444) else MaterialTheme.colorScheme.primary))
                                        NTText(st.title, translate = false, style = MaterialTheme.typography.bodySmall, fontWeight = FontWeight.SemiBold, maxLines = 2, overflow = TextOverflow.Ellipsis, modifier = Modifier.weight(1f))
                                        Icon(Icons.Default.ChevronRight, contentDescription = null, modifier = Modifier.size(16.dp), tint = MaterialTheme.colorScheme.onSurfaceVariant)
                                    }
                                }
                            }
                        }
                    }
                }
            }
            mode == "topics-trending" -> {
                if (trendingTopics.isEmpty()) NativeEmptyState("Trending topics are refreshing.")
                else LazyColumn(contentPadding = PaddingValues(14.dp, 12.dp, 14.dp, 92.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    itemsIndexed(trendingTopics, key = { idx, t -> "topic-$idx-${t.topic}" }) { idx, item ->
                        Card(
                            onClick = { onSearchTopic(item.query) },
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(16.dp),
                            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                            border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
                            elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                        ) {
                            Row(Modifier.fillMaxWidth().padding(14.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                                NTText((idx + 1).toString().padStart(2, '0'), translate = false, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.ExtraBold, color = MaterialTheme.colorScheme.primary)
                                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                                    NTText(item.topic, translate = false, style = MaterialTheme.typography.bodyLarge, fontWeight = FontWeight.Bold)
                                    NTText(item.whyTrending.ifBlank { item.category }, translate = false, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 2)
                                }
                                Surface(shape = CircleShape, color = MaterialTheme.colorScheme.primaryContainer) {
                                    NTText("Heat ${item.heatScore}", translate = false, fontSize = 10.sp, fontWeight = FontWeight.Bold, color = MaterialTheme.colorScheme.onPrimaryContainer, modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp))
                                }
                            }
                        }
                    }
                }
            }
            stories.isEmpty() -> NativeEmptyState(if (mode == "year") "This archive is being curated." else "Not enough reader signals yet.")
            else -> LazyColumn(contentPadding = PaddingValues(bottom = 92.dp)) {
                itemsIndexed(stories, key = { _, it -> it.id }) { idx, article ->
                    Row(
                        modifier = Modifier.fillMaxWidth().clickable { onOpenArticle(article) }.padding(horizontal = 14.dp, vertical = 11.dp),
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
                                color = newsCategoryColor(article.category, isDark),
                                fontSize = 10.sp,
                                fontWeight = FontWeight.ExtraBold,
                            )
                            NTText(article.title, translate = false, style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.SemiBold, maxLines = 2, overflow = TextOverflow.Ellipsis)
                            val reason = article.discoveryReason.ifBlank { article.whyItMatters }
                            if ((mode == "editors-choice" || mode == "trending") && reason.isNotBlank()) {
                                NTText(reason, translate = false, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.primary, maxLines = 2, overflow = TextOverflow.Ellipsis)
                            }
                            val meta = buildString {
                                append(article.publishedAt.take(10).ifBlank { "Latest" })
                                if (article.views > 0) append(" · ${article.views} views")
                                if (article.reads > 0) append(" · ${article.reads} reads")
                            }
                            NTText(meta, translate = false, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                        if (!article.image.isNullOrBlank()) {
                            NewsTallyImage(
                                model = article.image,
                                contentDescription = article.title,
                                modifier = Modifier.size(width = 76.dp, height = 56.dp).clip(RoundedCornerShape(10.dp)),
                                contentScale = ContentScale.Crop,
                            )
                        }
                    }
                    HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant, modifier = Modifier.padding(horizontal = 16.dp))
                }
            }
        }
    }
}

'''
    disc.write_text(disc_text[:cs_idx] + new_collections + disc_text[ce_idx:], encoding="utf-8")
    print("Patched NativeDiscoveryScreens.kt -> Inshorts-style NTquick + Groq-powered NativeCollectionsScreen")


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_live_ntquick_groq.py <private-repo-root>")
    repo = Path(sys.argv[1]).resolve()
    patch_models_and_repo(repo)
    patch_app_kt(repo)
    patch_for_you_and_profile_hub(repo)
    patch_discovery_ntquick_and_collections(repo)
    print("ALL live-ntquick-groq patches applied successfully.")


if __name__ == "__main__":
    main()
