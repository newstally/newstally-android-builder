#!/usr/bin/env python3
"""
Apply NewsTally Android 3.00.56:
1. Fix Settings -> "App Updates" doing nothing (add missing "app-updates" -> pushTab(AppTab.APP_UPDATES)).
2. Fix NTquick / Shorts scrolling & Refresh + YouTube-Shorts-inspired feed:
   - Remove PullToRefreshBox & nested verticalScroll that fought VerticalPager gestures.
   - Pure 120Hz smooth VerticalPager snap scrolling.
   - Adaptive summary typography so full summary fits on one screen without clipping or scroll conflict.
   - Real Refresh (forceRefresh = true bypasses cache, fetches fresh Feed + Live News,
     shows LinearProgressIndicator, keeps existing stories visible while refreshing, jumps to #1).
   - YouTube-inspired ranking: unseen priority + breaking/live boost + freshness + round-robin category diversity.
3. Remove TOP STORY label & Morning Briefing pill on Home (goes straight from compact greeting to Hero image).
4. Universal soft-blue capsule "See all  >" pill button (NtmActionPill) matching the user's screenshot,
   applied across NtmSectionHeading and every arrow button/link across the whole app (zero raw "→" arrows).
"""
from __future__ import annotations

import pathlib
import sys


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"Expected exactly 1 match for {label}, found {count}")
    return text.replace(old, new, 1)


NTM_PILL_CODE = r'''
/** Soft blue rounded capsule pill button with crisp chevron matching NewsTally's visual spec. */
@Composable
fun NtmActionPill(
    label: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    compact: Boolean = false,
) {
    val cleanLabel = label.replace("→", "").replace("›", "").trim()
    val isDark = MaterialTheme.colorScheme.background.luminance() < 0.5f
    val bgColor = if (isDark) Color(0xFF1769E0).copy(alpha = 0.18f) else Color(0xFFEEF4FF)
    val borderColor = if (isDark) Color(0xFF84B8FF).copy(alpha = 0.28f) else Color(0xFFD8E5FC)
    val fgColor = if (isDark) Color(0xFF84B8FF) else Color(0xFF1769E0)
    val hPad = if (compact) 11.dp else 14.dp
    val vPad = if (compact) 5.dp else 7.dp
    val chevronSize = if (compact) 10.dp else 11.dp

    Row(
        modifier = modifier
            .clip(CircleShape)
            .background(bgColor)
            .border(0.8.dp, borderColor, CircleShape)
            .clickable(role = Role.Button, onClick = onClick)
            .padding(horizontal = hPad, vertical = vPad),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(if (compact) 5.dp else 6.dp),
    ) {
        if (cleanLabel.isNotBlank()) {
            Text(
                text = cleanLabel,
                style = if (compact) MaterialTheme.typography.labelSmall else MaterialTheme.typography.labelLarge,
                fontWeight = FontWeight.Bold,
                color = fgColor,
                maxLines = 1,
            )
        }
        androidx.compose.foundation.Canvas(modifier = Modifier.size(chevronSize)) {
            val path = androidx.compose.ui.graphics.Path().apply {
                moveTo(size.width * 0.28f, size.height * 0.12f)
                lineTo(size.width * 0.76f, size.height * 0.50f)
                lineTo(size.width * 0.28f, size.height * 0.88f)
            }
            drawPath(
                path = path,
                color = fgColor,
                style = androidx.compose.ui.graphics.drawscope.Stroke(
                    width = size.width * 0.19f,
                    cap = androidx.compose.ui.graphics.StrokeCap.Round,
                    join = androidx.compose.ui.graphics.StrokeJoin.Round,
                ),
            )
        }
    }
}
'''


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_android_v56.py <source_repo_dir>")
    root = pathlib.Path(sys.argv[1])
    java = root / "native-android/app/src/main/java/in/newstally/app"
    ui = java / "ui"
    data = java / "data"
    ntm = root / "native-android/ntm-design/src/main/java/in/newstally/ntmdesign/NtmComponents.kt"

    # 1. Upgrade ntm-design/NtmComponents.kt — add NtmActionPill & use it inside NtmSectionHeading
    nc = ntm.read_text(encoding="utf-8")
    if "import androidx.compose.foundation.border" not in nc:
        nc = replace_once(
            nc,
            "import androidx.compose.foundation.background\n",
            "import androidx.compose.foundation.background\nimport androidx.compose.foundation.border\n",
            "NtmComponents border import",
        )
    if "import androidx.compose.ui.graphics.luminance" not in nc:
        nc = replace_once(
            nc,
            "import androidx.compose.ui.graphics.Color\n",
            "import androidx.compose.ui.graphics.Color\nimport androidx.compose.ui.graphics.luminance\n",
            "NtmComponents luminance import",
        )
    nc = replace_once(
        nc,
        '''        if (!actionLabel.isNullOrBlank() && onAction != null) {
            Text(
                text = actionLabel,
                modifier = Modifier.clickable(role = Role.Button, onClick = onAction).padding(8.dp),
                style = MaterialTheme.typography.labelLarge,
                color = MaterialTheme.colorScheme.primary,
                fontWeight = FontWeight.SemiBold,
            )
        }''',
        '''        if (!actionLabel.isNullOrBlank() && onAction != null) {
            NtmActionPill(label = actionLabel, onClick = onAction)
        }''',
        "NtmSectionHeading uses NtmActionPill",
    )
    nc = nc.rstrip() + "\n" + NTM_PILL_CODE
    ntm.write_text(nc, encoding="utf-8")

    # 2. Upgrade NewsTallyRepository.kt — YouTube-inspired shortFeed with forceRefresh bypass + Live News merge + category diversity!
    repo_path = data / "NewsTallyRepository.kt"
    repo = repo_path.read_text(encoding="utf-8")
    old_short = '''    suspend fun shortFeed(category: String = "All", cursor: String? = null): NewsFeedPage {
        if (category.equals("All", true) || category.equals("For You", true)) {
            runCatching {
                personalizedFeed("NTQUICK", cursor, 25)
            }.getOrNull()?.takeIf { it.articles.isNotEmpty() }?.let { page ->
                if (cursor.isNullOrBlank()) runCatching { saveShortFeedCache(page) }
                return page
            }
            val fallback = homeFeed(category = "All", cursor = cursor, limit = 25)
            if (cursor.isNullOrBlank() && fallback.articles.isNotEmpty()) {
                runCatching { saveShortFeedCache(fallback) }
            }
            return fallback
        }
        val page = runCatching { homeFeed(category = category, cursor = cursor, limit = 25) }.getOrNull()
        if (page != null && page.articles.isNotEmpty()) return page
        return homeFeed(category = "All", cursor = cursor, limit = 25)
    }'''
    new_short = '''    private fun diversifyYoutubeStyle(items: List<NewsArticle>): List<NewsArticle> {
        if (items.size <= 3) return items
        // Prioritize breaking/live/high-engagement + fresh stories, then round-robin interleave categories
        val now = System.currentTimeMillis()
        val scored = items.distinctBy { it.id }.sortedByDescending { art ->
            val recencyBoost = runCatching {
                val ts = java.time.Instant.parse(art.publishedAt.ifBlank { art.updatedAt }).toEpochMilli()
                val ageHrs = ((now - ts).coerceAtLeast(0L)) / 3_600_000.0
                (48.0 - ageHrs).coerceAtLeast(0.0) * 1.4
            }.getOrDefault(0.0)
            val breakBoost = if (art.isBreaking) 38.0 else 0.0
            val liveBoost = if (art.isLiveNews) 28.0 else 0.0
            val imgBoost = if (!art.image.isNullOrBlank()) 12.0 else 0.0
            val engBoost = (art.views * 0.4 + art.reads * 0.8 + art.engagementScore * 0.5).coerceAtMost(60.0)
            recencyBoost + breakBoost + liveBoost + imgBoost + engBoost
        }
        val buckets = linkedMapOf<String, ArrayDeque<NewsArticle>>()
        scored.forEach { art ->
            val key = art.category.trim().lowercase().ifBlank { "general" }
            buckets.getOrPut(key) { ArrayDeque() }.addLast(art)
        }
        val result = mutableListOf<NewsArticle>()
        while (buckets.values.any { it.isNotEmpty() }) {
            val iter = buckets.entries.iterator()
            while (iter.hasNext()) {
                val q = iter.next().value
                if (q.isNotEmpty()) {
                    result.add(q.removeFirst())
                }
            }
        }
        return result
    }

    suspend fun shortFeed(category: String = "All", cursor: String? = null, forceRefresh: Boolean = false): NewsFeedPage {
        val isAll = category.equals("All", true) || category.equals("For You", true)
        if (forceRefresh && cursor.isNullOrBlank()) {
            // Bypass all HTTP caches for a true real-time refresh (Feed + Live News merged & YouTube-diversified!)
            val ts = System.currentTimeMillis().toString()
            val feedParams = linkedMapOf("limit" to "40", "_t" to ts)
            if (isAll) feedParams["diversify"] = "1" else feedParams["category"] = category
            val freshMain = runCatching {
                getJson(mainApi, "/feed", feedParams).articleArray()
            }.getOrDefault(emptyList())
            val freshLive = if (isAll) {
                runCatching { liveNews(category = "All").articles.take(12).map { it.copy(isLiveNews = true) } }.getOrDefault(emptyList())
            } else {
                emptyList()
            }
            val combined = diversifyYoutubeStyle(freshLive + freshMain)
            if (combined.isNotEmpty()) {
                val page = NewsFeedPage(articles = combined, nextCursor = null, hasMore = false, generatedAt = ts)
                if (isAll) runCatching { saveShortFeedCache(page) }
                return page
            }
        }
        if (isAll) {
            runCatching {
                personalizedFeed("NTQUICK", cursor, 25)
            }.getOrNull()?.takeIf { it.articles.isNotEmpty() }?.let { page ->
                val diverse = if (cursor.isNullOrBlank()) diversifyYoutubeStyle(page.articles) else page.articles
                val out = page.copy(articles = diverse)
                if (cursor.isNullOrBlank()) runCatching { saveShortFeedCache(out) }
                return out
            }
            val fallback = homeFeed(category = "All", cursor = cursor, limit = 30)
            val diverse = if (cursor.isNullOrBlank()) diversifyYoutubeStyle(fallback.articles) else fallback.articles
            val out = fallback.copy(articles = diverse)
            if (cursor.isNullOrBlank() && out.articles.isNotEmpty()) {
                runCatching { saveShortFeedCache(out) }
            }
            return out
        }
        val page = runCatching { homeFeed(category = category, cursor = cursor, limit = 30) }.getOrNull()
        if (page != null && page.articles.isNotEmpty()) return page
        return homeFeed(category = "All", cursor = cursor, limit = 30)
    }'''
    repo = replace_once(repo, old_short, new_short, "YouTube-inspired NTquick shortFeed with forceRefresh")
    repo_path.write_text(repo, encoding="utf-8")

    # 3. Fix NTquick scrolling & Refresh & full-summary adaptive layout in NativeDiscoveryScreens.kt
    disc_path = ui / "NativeDiscoveryScreens.kt"
    disc = disc_path.read_text(encoding="utf-8")

    disc = replace_once(
        disc,
        "import androidx.compose.foundation.verticalScroll\nimport androidx.compose.material3.ExperimentalMaterial3Api\nimport androidx.compose.material3.pulltorefresh.PullToRefreshBox\n",
        "",
        "Remove PullToRefreshBox & verticalScroll imports from NativeDiscoveryScreens",
    )
    disc = replace_once(
        disc,
        "import androidx.compose.runtime.LaunchedEffect\n",
        "import androidx.compose.runtime.LaunchedEffect\nimport `in`.newstally.ntmdesign.NtmActionPill\n",
        "Import NtmActionPill in NativeDiscoveryScreens",
    )
    disc = replace_once(
        disc,
        "@OptIn(ExperimentalMaterial3Api::class)\n@Composable\nfun NativeShortsScreen(",
        "@Composable\nfun NativeShortsScreen(",
        "Remove ExperimentalMaterial3Api opt-in on NativeShortsScreen",
    )

    old_loader = '''    LaunchedEffect(apiCategory, refreshKey) {
        error = ""
        moreError = ""
        val currentSeen = runCatching { NativeSettingsStore.seenArticleIds(context) }.getOrDefault(emptySet())
        seenArticleIds = currentSeen
        savedArticleIds = runCatching { NativeSettingsStore.savedArticleIds(context) }.getOrDefault(emptySet())

        // Instant paint from local cache (both signed-in and guest readers)
        val cached = if (apiCategory.equals("All", true)) runCatching { repository.cachedShortFeed() }.getOrNull() else null
        val cachedUnseen = cached?.articles.orEmpty().filterNot { it.id in currentSeen }
        val cachedSeed = if (cachedUnseen.size >= 3) cachedUnseen else cached?.articles.orEmpty()
        if (cachedSeed.isNotEmpty()) {
            stories = cachedSeed.distinctBy { it.id }
            nextCursor = cached?.nextCursor
            hasMore = cached?.hasMore == true
            loading = false
        } else if (stories.isNotEmpty() && refreshKey > 0) {
            refreshing = true
        } else {
            loading = true
            stories = emptyList()
            nextCursor = null
            hasMore = false
        }

        try {
            val page = runCatching { repository.shortFeed(apiCategory) }
                .getOrNull()
                ?.takeIf { it.articles.isNotEmpty() }
                ?: repository.homeFeed(category = apiCategory, limit = 25)
            val freshUnseen = page.articles.filterNot { it.id in currentSeen }
            // Never show an empty screen just because a reader already saw recent items!
            val usable = if (freshUnseen.size >= 3) freshUnseen else page.articles
            val merged = if (refreshKey > 0) {
                usable.distinctBy { it.id }
            } else {
                (usable + stories).distinctBy { it.id }
            }
            if (merged.isNotEmpty()) {
                stories = merged.take(120)
                nextCursor = page.nextCursor
                hasMore = page.hasMore
            }
        } catch (exception: Exception) {
            if (stories.isEmpty()) {
                val backup = runCatching { repository.homeFeed(category = "All", limit = 25) }.getOrNull()
                if (backup != null && backup.articles.isNotEmpty()) {
                    stories = backup.articles.distinctBy { it.id }
                    nextCursor = backup.nextCursor
                    hasMore = backup.hasMore
                } else {
                    error = exception.message ?: "NTquick could not load short news."
                }
            }
        } finally {
            loading = false
            refreshing = false
        }
    }'''
    new_loader = '''    LaunchedEffect(apiCategory, refreshKey) {
        val isManualRefresh = refreshKey > 0
        error = ""
        moreError = ""
        val currentSeen = runCatching { NativeSettingsStore.seenArticleIds(context) }.getOrDefault(emptySet())
        seenArticleIds = currentSeen
        savedArticleIds = runCatching { NativeSettingsStore.savedArticleIds(context) }.getOrDefault(emptySet())

        if (isManualRefresh && stories.isNotEmpty()) {
            // Keep visible stories while pulling fresh network data (never overwrite with stale cache!)
            refreshing = true
        } else {
            val cached = if (apiCategory.equals("All", true) && !isManualRefresh) {
                runCatching { repository.cachedShortFeed() }.getOrNull()
            } else null
            val cachedUnseen = cached?.articles.orEmpty().filterNot { it.id in currentSeen }
            val cachedSeed = if (cachedUnseen.size >= 3) cachedUnseen else cached?.articles.orEmpty()
            if (cachedSeed.isNotEmpty()) {
                stories = cachedSeed.distinctBy { it.id }
                nextCursor = cached?.nextCursor
                hasMore = cached?.hasMore == true
                loading = false
            } else {
                loading = true
                stories = emptyList()
                nextCursor = null
                hasMore = false
            }
        }

        try {
            val page = if (isManualRefresh) {
                repository.shortFeed(apiCategory, cursor = null, forceRefresh = true)
            } else {
                runCatching { repository.shortFeed(apiCategory) }
                    .getOrNull()
                    ?.takeIf { it.articles.isNotEmpty() }
                    ?: repository.homeFeed(category = apiCategory, limit = 30)
            }
            val unseen = page.articles.filterNot { it.id in currentSeen }
            val seen = page.articles.filter { it.id in currentSeen }
            // YouTube-Shorts logic: unseen fresh stories first, then seen stories so feed never dries up!
            val ordered = (unseen + seen).distinctBy { it.id }
            if (ordered.isNotEmpty()) {
                stories = ordered.take(120)
                nextCursor = page.nextCursor
                hasMore = page.hasMore
                if (isManualRefresh) {
                    runCatching { pagerState.scrollToPage(0) }
                }
            }
        } catch (exception: Exception) {
            if (stories.isEmpty()) {
                val backup = runCatching { repository.homeFeed(category = "All", limit = 30) }.getOrNull()
                if (backup != null && backup.articles.isNotEmpty()) {
                    stories = backup.articles.distinctBy { it.id }
                    nextCursor = backup.nextCursor
                    hasMore = backup.hasMore
                } else {
                    error = exception.message ?: "NTquick could not load short news."
                }
            }
        } finally {
            loading = false
            refreshing = false
        }
    }'''
    disc = replace_once(disc, old_loader, new_loader, "NTquick real forceRefresh + YouTube unseen/seen ordering")

    # Show sleek LinearProgressIndicator right under divider while refreshing
    disc = replace_once(
        disc,
        "        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)\n\n        when {",
        '''        if (refreshing) {
            LinearProgressIndicator(
                modifier = Modifier.fillMaxWidth().height(2.5.dp),
                color = MaterialTheme.colorScheme.primary,
            )
        } else {
            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
        }

        when {''',
        "NTquick refresh progress indicator",
    )

    # Remove PullToRefreshBox wrapper so VerticalPager owns 100% of vertical gestures
    disc = replace_once(
        disc,
        '''                PullToRefreshBox(
                    isRefreshing = refreshing,
                    onRefresh = { refreshKey += 1 },
                    modifier = Modifier.fillMaxSize(),
                ) {
                VerticalPager(''',
        '''                VerticalPager(''',
        "Remove PullToRefreshBox start wrapper",
    )
    disc = replace_once(
        disc,
        '''                        onShare = {
                            shareShortStory = story
                        },
                    )
                }
                }
            }
        }
    }
    shareShortStory?.let''',
        '''                        onShare = {
                            shareShortStory = story
                        },
                    )
                }
            }
        }
    }
    shareShortStory?.let''',
        "Remove PullToRefreshBox end wrapper",
    )

    # Remove nested verticalScroll inside NativeInshortsStory + adaptive font sizing + NtmActionPill("Read more")
    old_body_col = '''                Column(
                    modifier = Modifier
                        .weight(1f)
                        .verticalScroll(rememberScrollState()),
                    verticalArrangement = Arrangement.spacedBy(10.dp),
                ) {
                    NTText(
                        article.title,
                        translate = false,
                        color = MaterialTheme.colorScheme.onSurface,
                        style = MaterialTheme.typography.titleLarge,
                        fontSize = 19.5.sp,
                        fontWeight = FontWeight.ExtraBold,
                        lineHeight = 25.sp,
                        modifier = Modifier.clickable(onClick = onOpen),
                    )
                    NTText(
                        summary.ifBlank { "Tap Read more for complete verified details." },
                        translate = false,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        style = MaterialTheme.typography.bodyMedium,
                        fontSize = 15.sp,
                        lineHeight = 23.sp,
                    )
                }'''
    new_body_col = '''                val summaryText = summary.ifBlank { "Tap Read more for complete verified details." }
                val summaryLen = summaryText.length
                val summarySize = when {
                    summaryLen > 680 -> 12.sp
                    summaryLen > 460 -> 13.sp
                    summaryLen > 300 -> 14.sp
                    else -> 15.sp
                }
                val summaryLineHeight = when {
                    summaryLen > 680 -> 16.5.sp
                    summaryLen > 460 -> 18.sp
                    summaryLen > 300 -> 20.sp
                    else -> 22.5.sp
                }
                Column(
                    modifier = Modifier.weight(1f),
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    NTText(
                        article.title,
                        translate = false,
                        color = MaterialTheme.colorScheme.onSurface,
                        style = MaterialTheme.typography.titleLarge,
                        fontSize = if (summaryLen > 520) 17.5.sp else 19.sp,
                        fontWeight = FontWeight.ExtraBold,
                        lineHeight = if (summaryLen > 520) 22.sp else 24.5.sp,
                        maxLines = 4,
                        overflow = TextOverflow.Ellipsis,
                        modifier = Modifier.clickable(onClick = onOpen),
                    )
                    NTText(
                        summaryText,
                        translate = false,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        style = MaterialTheme.typography.bodyMedium,
                        fontSize = summarySize,
                        lineHeight = summaryLineHeight,
                    )
                }'''
    disc = replace_once(disc, old_body_col, new_body_col, "NTquick adaptive summary without nested scroll")

    old_read_more = '''                    Surface(
                        onClick = onOpen,
                        shape = CircleShape,
                        color = MaterialTheme.colorScheme.primary.copy(alpha = 0.12f),
                    ) {
                        Row(
                            modifier = Modifier.padding(horizontal = 11.dp, vertical = 5.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(2.dp),
                        ) {
                            NTText(
                                "Read more",
                                color = MaterialTheme.colorScheme.primary,
                                fontSize = 11.5.sp,
                                fontWeight = FontWeight.Bold,
                            )
                            Icon(
                                Icons.Default.ChevronRight,
                                contentDescription = null,
                                tint = MaterialTheme.colorScheme.primary,
                                modifier = Modifier.size(14.dp),
                            )
                        }
                    }'''
    disc = replace_once(
        disc,
        old_read_more,
        '                    NtmActionPill(label = "Read more", onClick = onOpen, compact = true)',
        "NTquick Read more uses NtmActionPill",
    )

    # Daybook "Read edition →" uses NtmActionPill
    disc = replace_once(
        disc,
        'NTText("Read edition →", style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.primary, fontWeight = FontWeight.Bold)',
        '''NtmActionPill(
                                label = "Read edition",
                                onClick = {
                                    scope.launch {
                                        runCatching { repository.articleDetails(edition.articleId).article }
                                            .onSuccess(onOpenArticle)
                                            .onFailure { error = it.message ?: "This Daybook edition could not be opened." }
                                    }
                                },
                                compact = true,
                            )''',
        "Daybook Read edition pill",
    )
    disc_path.write_text(disc, encoding="utf-8")

    # 4. NewsTallyApp.kt:
    #    a) FIX Settings -> "app-updates" -> pushTab(AppTab.APP_UPDATES)!!
    #    b) Remove TOP STORY label & Morning Briefing pill above Hero image
    #    c) Apply NtmActionPill to Trending 10, Daybook, Top 50, Profile Edit
    app_path = ui / "NewsTallyApp.kt"
    app = app_path.read_text(encoding="utf-8")

    app = replace_once(
        app,
        "import `in`.newstally.ntmdesign.NtmSectionHeading\n",
        "import `in`.newstally.ntmdesign.NtmActionPill\nimport `in`.newstally.ntmdesign.NtmSectionHeading\n",
        "Import NtmActionPill in NewsTallyApp",
    )

    app = replace_once(
        app,
        '''                                        "notifications" -> pushTab(AppTab.NOTIFICATIONS)
                                        "help" -> pushTab(AppTab.HELP)''',
        '''                                        "notifications" -> pushTab(AppTab.NOTIFICATIONS)
                                        "app-updates" -> pushTab(AppTab.APP_UPDATES)
                                        "help" -> pushTab(AppTab.HELP)''',
        "FIX missing app-updates route in Settings",
    )

    old_top_story = '''                item(key = "home-hero") {
                    val homeAudioLang = LocalNewsTallyLanguageCode.current
                    Row(
                        Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 2.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        NTText(
                            "TOP STORY",
                            color = MaterialTheme.colorScheme.primary,
                            fontSize = 10.sp,
                            fontWeight = FontWeight.ExtraBold,
                            letterSpacing = 0.7.sp,
                            modifier = Modifier.weight(1f),
                        )
                        if (visibleArticles.isNotEmpty()) {
                            Surface(
                                shape = CircleShape,
                                color = MaterialTheme.colorScheme.primary.copy(alpha = 0.12f),
                                modifier = Modifier.clickable {
                                    NativeNewsAudioManager.playBriefingQueue(appContext, visibleArticles.take(12), targetLanguage = homeAudioLang)
                                },
                            ) {
                                Row(
                                    Modifier.padding(horizontal = 10.dp, vertical = 5.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(4.dp),
                                ) {
                                    Icon(Icons.Default.VolumeUp, contentDescription = null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(13.dp))
                                    NTText("Morning Briefing", color = MaterialTheme.colorScheme.primary, fontSize = 10.sp, fontWeight = FontWeight.Bold)
                                }
                            }
                        }
                    }
                    // TOP STORY header rendered above with Morning Briefing pill
                    val leadHome = visibleArticles.firstOrNull()'''
    new_top_story = '''                item(key = "home-hero") {
                    val leadHome = visibleArticles.firstOrNull()'''
    app = replace_once(app, old_top_story, new_top_story, "Remove TOP STORY text & Morning Briefing pill on Home")

    # Replace remaining raw arrows with NtmActionPill
    app = replace_once(
        app,
        'TextButton(onClick = { onOpenCollection("trending") }) { NTText("See all  →", fontWeight = FontWeight.Bold) }',
        'NtmActionPill(label = "See all", onClick = { onOpenCollection("trending") })',
        "Trending 10 See all pill",
    )
    app = replace_once(
        app,
        '''        TextButton(onClick = onOpen, modifier = Modifier.align(Alignment.End)) {
            NTText("Read edition  →", fontWeight = FontWeight.SemiBold)
        }''',
        '        NtmActionPill(label = "Read edition", onClick = onOpen, compact = true, modifier = Modifier.align(Alignment.End).padding(vertical = 4.dp))',
        "Daybook card Read edition pill",
    )
    app = replace_once(
        app,
        '''            TextButton(onClick = onSeeAll, modifier = Modifier.fillMaxWidth()) {
                NTText("Explore all 50 headlines  →")
            }''',
        '''            Box(modifier = Modifier.fillMaxWidth().padding(vertical = 8.dp), contentAlignment = Alignment.Center) {
                NtmActionPill(label = "Explore all 50", onClick = onSeeAll)
            }''',
        "Top 50 Explore pill",
    )
    app = replace_once(
        app,
        '''                                if (user != null) {
                                    Surface(shape = CircleShape, color = MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.6f)) {
                                        NTText(
                                            "Edit ›",
                                            translate = false,
                                            fontSize = 11.sp,
                                            fontWeight = FontWeight.Bold,
                                            color = MaterialTheme.colorScheme.primary,
                                            modifier = Modifier.padding(horizontal = 10.dp, vertical = 5.dp),
                                        )
                                    }
                                }''',
        '''                                if (user != null) {
                                    NtmActionPill(label = "Edit", onClick = { onOpenDestination("account-edit") }, compact = true)
                                }''',
        "Profile Edit pill",
    )
    # Clean stray "  →" inside NtmSectionHeading actionLabel calls
    app = app.replace('actionLabel = "See all  →",', 'actionLabel = "See all",')
    app_path.write_text(app, encoding="utf-8")

    # 5. NativeEditorialComponents.kt — Topic Spotlight "More →" uses NtmActionPill
    ec_path = ui / "NativeEditorialComponents.kt"
    ec = ec_path.read_text(encoding="utf-8")
    ec = replace_once(
        ec,
        "import `in`.newstally.app.data.NativeTrendingEntry\n",
        "import `in`.newstally.app.data.NativeTrendingEntry\nimport `in`.newstally.ntmdesign.NtmActionPill\n",
        "Import NtmActionPill in NativeEditorialComponents",
    )
    ec = replace_once(
        ec,
        '''                NTText(
                    "More →",
                    fontSize = 11.sp,
                    fontWeight = FontWeight.Bold,
                    color = MaterialTheme.colorScheme.primary,
                    modifier = Modifier.clickable(onClick = onSeeCategory).padding(horizontal = 4.dp, vertical = 2.dp),
                )''',
        '                NtmActionPill(label = "See all", onClick = onSeeCategory, compact = true)',
        "Topic Spotlight See all pill",
    )
    ec_path.write_text(ec, encoding="utf-8")

    # 6. NativeForYouScreen.kt — Continue reading "Open →" uses NtmActionPill
    fy_path = ui / "NativeForYouScreen.kt"
    fy = fy_path.read_text(encoding="utf-8")
    fy = replace_once(
        fy,
        "import `in`.newstally.app.data.NewsArticle\n",
        "import `in`.newstally.app.data.NewsArticle\nimport `in`.newstally.ntmdesign.NtmActionPill\n",
        "Import NtmActionPill in NativeForYouScreen",
    )
    fy = replace_once(
        fy,
        'NTText("Open →", color = MaterialTheme.colorScheme.primary, style = MaterialTheme.typography.labelSmall, fontWeight = FontWeight.Bold)',
        'NtmActionPill(label = "Open", onClick = { onOpenArticle(continueItem) }, compact = true)',
        "ForYou Continue reading Open pill",
    )
    fy_path.write_text(fy, encoding="utf-8")

    # 7. NativeAccountAndSettingsScreens.kt — Claim @username → clean text
    acc_path = ui / "NativeAccountAndSettingsScreens.kt"
    acc = acc_path.read_text(encoding="utf-8")
    acc = replace_once(
        acc,
        'NTText("Claim your unique @username →", fontWeight = FontWeight.Bold, fontSize = 12.sp)',
        'NTText("Claim your unique @username", fontWeight = FontWeight.Bold, fontSize = 12.sp)',
        "Account Details clean claim link",
    )
    acc_path.write_text(acc, encoding="utf-8")

    # 8. NativeYearEndEditionScreen.kt — replace raw "→" with crisp ChevronRight icon
    ye_path = ui / "NativeYearEndEditionScreen.kt"
    ye = ye_path.read_text(encoding="utf-8")
    ye = replace_once(
        ye,
        "import androidx.compose.material.icons.filled.Menu\n",
        "import androidx.compose.material.icons.filled.ChevronRight\nimport androidx.compose.material.icons.filled.Menu\n",
        "YearEnd ChevronRight import",
    )
    ye = replace_once(
        ye,
        '''                Surface(shape = CircleShape, color = Color.White.copy(alpha = 0.16f)) {
                    Text("→", color = Color.White, fontSize = 15.sp, fontWeight = FontWeight.Bold, modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp))
                }''',
        '''                Surface(shape = CircleShape, color = Color.White.copy(alpha = 0.16f), modifier = Modifier.size(30.dp)) {
                    Box(contentAlignment = Alignment.Center) {
                        Icon(Icons.Default.ChevronRight, contentDescription = null, tint = Color.White, modifier = Modifier.size(18.dp))
                    }
                }''',
        "YearEnd promo chevron icon",
    )
    ye_path.write_text(ye, encoding="utf-8")

    # 9. Update built-in Changelog in NativeSupportScreens.kt
    sup_path = ui / "NativeSupportScreens.kt"
    sup = sup_path.read_text(encoding="utf-8")
    sup = replace_once(
        sup,
        '''                StaticSection(
                    "v3.00.55 — Developing Stories Carousel, Image Fix, Updater & Security",''',
        '''                StaticSection(
                    "v3.00.56 — App Updates Fix, Smooth NTquick & See All Pills",
                    "Fixed Settings → App Updates click routing, removed nested scroll traps in NTquick for silky 120Hz YouTube-Shorts-style scrolling, fixed real force-refresh + category-diverse feed ranking, removed TOP STORY & Morning Briefing clutter on Home, and rolled out unified soft-blue See all > pill buttons across the app.",
                ),
                StaticSection(
                    "v3.00.55 — Developing Stories Carousel, Image Fix, Updater & Security",''',
        "Built-in changelog v3.00.56 entry",
    )
    sup_path.write_text(sup, encoding="utf-8")

    print("Applied NewsTally Android 3.00.56 successfully.")


if __name__ == "__main__":
    main()
