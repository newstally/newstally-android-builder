#!/usr/bin/env python3
"""
Apply NewsTally Android 3.00.54:
1. Home Trending 10: remove duplicate "TRENDING" eyebrow, redesign cards into
   Netflix-style Top 10 poster cards with oversized overlapping rank numbers (1..10),
   and remove all "AI Velocity" / "AI Pick" labels.
2. Developing Stories -> Topic Highlights: AI-curated headline, category, summary,
   whyItMatters & hero image passed from api.newstally.in/ai/developing into a sleek
   editorial Topic Highlights card with connected follow-on updates.
3. 2026 Year-End Edition: complete magazine-grade visual overhaul with custom Canvas
   geometric hero graphics, stats pills, live category filter chips, #1 Featured Lead
   Story card, and numbered hairline story rows.
4. NTquick: instant guest+signed-in cache-first load, automatic homeFeed fallback,
   never shows empty screen when stories are already seen, edge-to-edge full-width
   media, and balanced full-page layout fitting headline + summary + actions in one screen.
5. Full-bleed edge-to-edge lead image on Home EditorialHeroCard.
6. Profile cleanup: move Email, Email Verification, and Sign Out out of ProfileScreen
   and cleanly into Settings -> Account.
"""
from __future__ import annotations

import pathlib
import sys


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"Expected exactly 1 match for {label}, found {count}")
    return text.replace(old, new, 1)


YEAR_END_SCREEN_KT = r'''package `in`.newstally.app.ui

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Menu
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.luminance
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import coil3.compose.SubcomposeAsyncImage
import `in`.newstally.app.data.NewsArticle
import `in`.newstally.app.data.NewsTallyRepository
import kotlinx.coroutines.CancellationException

@Composable
private fun YearEndLabel(
    value: String,
    modifier: Modifier = Modifier,
    color: Color = MaterialTheme.colorScheme.onSurface,
    fontSize: androidx.compose.ui.unit.TextUnit = 14.sp,
    fontWeight: FontWeight = FontWeight.Normal,
    maxLines: Int = Int.MAX_VALUE,
) {
    Text(
        text = NativeStaticTranslations.translate(value, LocalNewsTallyLanguageCode.current),
        modifier = modifier,
        color = color,
        fontSize = fontSize,
        fontWeight = fontWeight,
        maxLines = maxLines,
        overflow = TextOverflow.Ellipsis,
    )
}

@Composable
fun YearEndEditionPromoCard(
    modifier: Modifier = Modifier,
    onClick: () -> Unit,
) {
    Surface(
        modifier = modifier.fillMaxWidth().clickable(onClick = onClick),
        shape = RoundedCornerShape(16.dp),
        color = Color.Transparent,
        shadowElevation = 0.dp,
    ) {
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .background(
                    Brush.linearGradient(
                        listOf(Color(0xFF071124), Color(0xFF10356B), Color(0xFF1769E0)),
                    ),
                ),
        ) {
            Canvas(modifier = Modifier.matchParentSize()) {
                drawCircle(
                    color = Color(0xFF84B8FF).copy(alpha = 0.16f),
                    radius = size.height * 0.9f,
                    center = Offset(size.width * 0.92f, size.height * 0.5f),
                )
                drawCircle(
                    color = Color.White.copy(alpha = 0.08f),
                    radius = size.height * 1.4f,
                    center = Offset(size.width * 0.92f, size.height * 0.5f),
                    style = Stroke(width = 1.5f),
                )
            }
            Row(
                modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 14.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                Surface(
                    shape = RoundedCornerShape(10.dp),
                    color = Color.White.copy(alpha = 0.12f),
                    border = BorderStroke(0.75.dp, Color(0xFF84B8FF).copy(alpha = 0.4f)),
                ) {
                    Text(
                        "2026",
                        color = Color.White,
                        fontSize = 15.sp,
                        fontWeight = FontWeight.Black,
                        letterSpacing = 0.5.sp,
                        modifier = Modifier.padding(horizontal = 10.dp, vertical = 6.dp),
                    )
                }
                Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(1.dp)) {
                    YearEndLabel("2026 Year-End Edition", color = Color.White, fontSize = 14.sp, fontWeight = FontWeight.ExtraBold, maxLines = 1)
                    YearEndLabel("Explore the 2026 archive", color = Color(0xFFB9D5FF), fontSize = 11.sp, fontWeight = FontWeight.Medium, maxLines = 1)
                }
                Surface(shape = CircleShape, color = Color.White.copy(alpha = 0.16f)) {
                    Text("→", color = Color.White, fontSize = 15.sp, fontWeight = FontWeight.Bold, modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp))
                }
            }
        }
    }
}

@Composable
fun NativeYearEndEditionScreen(
    repository: NewsTallyRepository,
    onOpenArticle: (NewsArticle) -> Unit,
) {
    val openDrawer = LocalOpenNavigationDrawer.current
    val subpageBack = LocalSubpageBack.current
    val isDark = MaterialTheme.colorScheme.background.luminance() < 0.5f

    var articles by remember { mutableStateOf(emptyList<NewsArticle>()) }
    var selectedCategory by remember { mutableStateOf("All") }
    var loading by remember { mutableStateOf(true) }
    var error by remember { mutableStateOf(false) }
    var retryToken by remember { mutableStateOf(0) }

    LaunchedEffect(retryToken) {
        loading = true
        error = false
        try {
            articles = repository.yearEndEdition2026().distinctBy { it.id }
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (_: Exception) {
            error = true
            articles = emptyList()
        } finally {
            loading = false
        }
    }

    val categories = remember(articles) {
        val counts = articles
            .map { it.category.trim().ifBlank { "General" } }
            .groupingBy { it }
            .eachCount()
            .entries
            .sortedByDescending { it.value }
            .map { it.key to it.value }
        listOf("All" to articles.size) + counts
    }

    val visibleArticles = remember(articles, selectedCategory) {
        if (selectedCategory == "All") articles
        else articles.filter { it.category.trim().equals(selectedCategory, ignoreCase = true) }
    }

    val featuredStory = visibleArticles.firstOrNull()
    val restStories = if (visibleArticles.size > 1) visibleArticles.drop(1) else emptyList()

    Column(modifier = Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        Row(
            modifier = Modifier.fillMaxWidth().height(56.dp).padding(horizontal = 6.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            IconButton(onClick = { if (subpageBack != null) subpageBack() else openDrawer() }) {
                Icon(
                    if (subpageBack != null) Icons.AutoMirrored.Filled.ArrowBack else Icons.Default.Menu,
                    contentDescription = if (subpageBack != null) "Back" else "Open menu",
                    tint = MaterialTheme.colorScheme.onSurface,
                )
            }
            YearEndLabel(
                "2026 Year-End Edition",
                fontSize = 17.sp,
                fontWeight = FontWeight.ExtraBold,
                maxLines = 1,
                modifier = Modifier.weight(1f),
            )
            if (articles.isNotEmpty()) {
                Surface(
                    shape = CircleShape,
                    color = MaterialTheme.colorScheme.primary.copy(alpha = 0.14f),
                    modifier = Modifier.padding(end = 8.dp),
                ) {
                    Text(
                        "${articles.size}",
                        color = MaterialTheme.colorScheme.primary,
                        fontSize = 11.sp,
                        fontWeight = FontWeight.ExtraBold,
                        modifier = Modifier.padding(horizontal = 9.dp, vertical = 3.dp),
                    )
                }
            }
        }
        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.5f))

        LazyColumn(
            modifier = Modifier.fillMaxSize(),
            contentPadding = PaddingValues(bottom = 96.dp),
        ) {
            // Editorial Magazine Cover Hero with custom Canvas graphics
            item(key = "year-end-hero") {
                Box(
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(216.dp)
                        .background(
                            Brush.linearGradient(
                                listOf(Color(0xFF040A17), Color(0xFF0D2B5B), Color(0xFF1769E0)),
                                start = Offset(0f, 0f),
                                end = Offset(1000f, 700f),
                            ),
                        ),
                ) {
                    Canvas(modifier = Modifier.fillMaxSize()) {
                        // Editorial geometric orbital arcs & fine dot grid
                        drawCircle(
                            brush = Brush.radialGradient(
                                colors = listOf(Color(0xFF84B8FF).copy(alpha = 0.28f), Color.Transparent),
                                center = Offset(size.width * 0.86f, size.height * 0.28f),
                                radius = size.width * 0.48f,
                            ),
                            center = Offset(size.width * 0.86f, size.height * 0.28f),
                            radius = size.width * 0.48f,
                        )
                        drawCircle(
                            color = Color.White.copy(alpha = 0.08f),
                            radius = size.height * 0.78f,
                            center = Offset(size.width * 0.92f, size.height * 0.45f),
                            style = Stroke(width = 1.6f),
                        )
                        drawCircle(
                            color = Color(0xFF84B8FF).copy(alpha = 0.14f),
                            radius = size.height * 0.52f,
                            center = Offset(size.width * 0.92f, size.height * 0.45f),
                            style = Stroke(width = 1.2f),
                        )
                        // Subtle editorial horizontal hairlines
                        for (i in 1..3) {
                            val y = size.height * (i / 4f)
                            drawLine(
                                color = Color.White.copy(alpha = 0.045f),
                                start = Offset(0f, y),
                                end = Offset(size.width, y),
                                strokeWidth = 1f,
                            )
                        }
                    }
                    // Giant watermark year
                    Text(
                        "2026",
                        color = Color.White.copy(alpha = 0.06f),
                        fontSize = 148.sp,
                        fontWeight = FontWeight.Black,
                        letterSpacing = (-6).sp,
                        modifier = Modifier.align(Alignment.BottomEnd).padding(end = 6.dp),
                    )
                    Column(
                        modifier = Modifier.align(Alignment.BottomStart).padding(horizontal = 20.dp, vertical = 20.dp),
                        verticalArrangement = Arrangement.spacedBy(6.dp),
                    ) {
                        Surface(
                            shape = CircleShape,
                            color = Color(0xFF84B8FF).copy(alpha = 0.20f),
                            border = BorderStroke(0.7.dp, Color(0xFF84B8FF).copy(alpha = 0.45f)),
                        ) {
                            Text(
                                "ARCHIVE EDITION",
                                color = Color(0xFFDCEBFF),
                                fontSize = 9.5.sp,
                                fontWeight = FontWeight.ExtraBold,
                                letterSpacing = 1.1.sp,
                                modifier = Modifier.padding(horizontal = 9.dp, vertical = 3.dp),
                            )
                        }
                        Text(
                            "2026",
                            color = Color.White,
                            fontSize = 52.sp,
                            lineHeight = 52.sp,
                            fontWeight = FontWeight.Black,
                            letterSpacing = (-2).sp,
                        )
                        YearEndLabel(
                            "The year in stories",
                            color = Color(0xFFE0ECFF),
                            fontSize = 16.sp,
                            fontWeight = FontWeight.Bold,
                        )
                        if (articles.isNotEmpty()) {
                            Row(
                                horizontalArrangement = Arrangement.spacedBy(10.dp),
                                verticalAlignment = Alignment.CenterVertically,
                                modifier = Modifier.padding(top = 4.dp),
                            ) {
                                Text(
                                    "${articles.size} stories",
                                    color = Color(0xFFB9D5FF),
                                    fontSize = 11.5.sp,
                                    fontWeight = FontWeight.SemiBold,
                                )
                                Text("·", color = Color(0xFF84B8FF))
                                Text(
                                    "${(categories.size - 1).coerceAtLeast(1)} topics",
                                    color = Color(0xFFB9D5FF),
                                    fontSize = 11.5.sp,
                                    fontWeight = FontWeight.SemiBold,
                                )
                            }
                        }
                    }
                }
            }

            // Category Filter Chips
            if (categories.size > 2) {
                item(key = "year-end-chips") {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .horizontalScroll(rememberScrollState())
                            .padding(horizontal = 16.dp, vertical = 12.dp),
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        categories.forEach { (cat, count) ->
                            val selected = selectedCategory.equals(cat, ignoreCase = true)
                            Surface(
                                onClick = { selectedCategory = cat },
                                shape = CircleShape,
                                color = if (selected) Color(0xFF1769E0) else MaterialTheme.colorScheme.surfaceVariant.copy(alpha = if (isDark) 0.55f else 0.72f),
                                border = if (selected) null else BorderStroke(0.7.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.5f)),
                            ) {
                                Row(
                                    modifier = Modifier.padding(horizontal = 13.dp, vertical = 7.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(5.dp),
                                ) {
                                    Text(
                                        cat,
                                        color = if (selected) Color.White else MaterialTheme.colorScheme.onSurface,
                                        fontSize = 12.sp,
                                        fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
                                    )
                                    Text(
                                        "$count",
                                        color = if (selected) Color.White.copy(alpha = 0.8f) else MaterialTheme.colorScheme.onSurfaceVariant,
                                        fontSize = 10.sp,
                                        fontWeight = FontWeight.Bold,
                                    )
                                }
                            }
                        }
                    }
                }
            }

            if (loading) {
                item(key = "year-end-loading") {
                    Box(Modifier.fillMaxWidth().height(200.dp), contentAlignment = Alignment.Center) {
                        Column(horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(12.dp)) {
                            CircularProgressIndicator(color = Color(0xFF1769E0), modifier = Modifier.size(28.dp), strokeWidth = 2.6.dp)
                            YearEndLabel("Loading the 2026 edition…", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 12.sp)
                        }
                    }
                }
            } else if (error) {
                item(key = "year-end-error") {
                    Column(
                        modifier = Modifier.fillMaxWidth().padding(vertical = 32.dp, horizontal = 24.dp),
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.spacedBy(10.dp),
                    ) {
                        YearEndLabel("Could not load the 2026 edition.", color = MaterialTheme.colorScheme.error, fontWeight = FontWeight.SemiBold)
                        Button(onClick = { retryToken++ }, shape = CircleShape) {
                            YearEndLabel("Try again", color = Color.White, fontWeight = FontWeight.Bold)
                        }
                    }
                }
            } else if (visibleArticles.isEmpty()) {
                item(key = "year-end-empty") {
                    Column(modifier = Modifier.fillMaxWidth().padding(vertical = 32.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                        YearEndLabel("No 2026 archive stories are available yet.", color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
            } else {
                // #1 Featured Lead Story full-bleed wide magazine card
                if (featuredStory != null) {
                    item(key = "year-end-lead-${featuredStory.id}") {
                        Box(
                            modifier = Modifier
                                .fillMaxWidth()
                                .aspectRatio(16f / 10f)
                                .clickable { onOpenArticle(featuredStory) }
                                .background(MaterialTheme.colorScheme.surfaceVariant),
                        ) {
                            if (!featuredStory.image.isNullOrBlank()) {
                                SubcomposeAsyncImage(
                                    model = featuredStory.image,
                                    contentDescription = featuredStory.title,
                                    modifier = Modifier.fillMaxSize(),
                                    contentScale = ContentScale.Crop,
                                )
                            }
                            Box(
                                modifier = Modifier
                                    .fillMaxSize()
                                    .background(
                                        Brush.verticalGradient(
                                            0.0f to Color.Black.copy(alpha = 0.08f),
                                            0.45f to Color.Black.copy(alpha = 0.35f),
                                            1.0f to Color.Black.copy(alpha = 0.88f),
                                        ),
                                    ),
                            )
                            Column(
                                modifier = Modifier.align(Alignment.BottomStart).padding(16.dp),
                                verticalArrangement = Arrangement.spacedBy(5.dp),
                            ) {
                                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                                    Surface(shape = RoundedCornerShape(5.dp), color = Color(0xFF1769E0)) {
                                        Text(
                                            "#01 · ${featuredStory.category.uppercase()}",
                                            color = Color.White,
                                            fontSize = 9.5.sp,
                                            fontWeight = FontWeight.ExtraBold,
                                            modifier = Modifier.padding(horizontal = 7.dp, vertical = 2.dp),
                                        )
                                    }
                                    Text(
                                        featuredStory.publishedAt.take(10).ifBlank { "2026" },
                                        color = Color.White.copy(alpha = 0.8f),
                                        fontSize = 10.sp,
                                        fontWeight = FontWeight.SemiBold,
                                    )
                                }
                                Text(
                                    featuredStory.title,
                                    color = Color.White,
                                    fontSize = 20.sp,
                                    lineHeight = 25.sp,
                                    fontWeight = FontWeight.ExtraBold,
                                    maxLines = 3,
                                    overflow = TextOverflow.Ellipsis,
                                )
                            }
                        }
                        Spacer(Modifier.height(6.dp))
                    }
                }

                itemsIndexed(restStories, key = { _, art -> "year-end-" + art.id }) { idx, article ->
                    YearEndStoryRow(
                        rank = idx + 2,
                        article = article,
                        onClick = { onOpenArticle(article) },
                    )
                }
            }
        }
    }
}

@Composable
private fun YearEndStoryRow(rank: Int, article: NewsArticle, onClick: () -> Unit) {
    Column(
        modifier = Modifier
            .fillMaxWidth()
            .clickable(onClick = onClick)
            .padding(horizontal = 16.dp, vertical = 10.dp),
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
            verticalAlignment = Alignment.Top,
        ) {
            Text(
                rank.toString().padStart(2, '0'),
                color = MaterialTheme.colorScheme.primary.copy(alpha = 0.85f),
                fontSize = 15.sp,
                fontWeight = FontWeight.Black,
                modifier = Modifier.padding(top = 2.dp).width(26.dp),
            )
            Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text(
                    article.category.uppercase(),
                    color = MaterialTheme.colorScheme.primary,
                    fontSize = 9.5.sp,
                    fontWeight = FontWeight.ExtraBold,
                    maxLines = 1,
                )
                Text(
                    article.title,
                    color = MaterialTheme.colorScheme.onSurface,
                    fontSize = 15.sp,
                    lineHeight = 20.sp,
                    fontWeight = FontWeight.Bold,
                    maxLines = 3,
                    overflow = TextOverflow.Ellipsis,
                )
                Text(
                    article.publishedAt.take(10).ifBlank { "2026" },
                    color = MaterialTheme.colorScheme.onSurfaceVariant.copy(alpha = 0.78f),
                    fontSize = 10.sp,
                )
            }
            if (!article.image.isNullOrBlank()) {
                SubcomposeAsyncImage(
                    model = article.image,
                    contentDescription = article.imageCaption.ifBlank { article.title },
                    modifier = Modifier.size(width = 100.dp, height = 74.dp).clip(RoundedCornerShape(10.dp)),
                    contentScale = ContentScale.Crop,
                )
            }
        }
        Spacer(Modifier.height(10.dp))
        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.45f))
    }
}
'''


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_android_v54.py <source_repo_dir>")
    root = pathlib.Path(sys.argv[1])
    java = root / "native-android/app/src/main/java/in/newstally/app"
    ui = java / "ui"
    data = java / "data"

    # 1. Enrich NativeStorylinePanel with AI summary, whyItMatters, imageUrl
    intel_path = data / "NativeForYouIntelligence.kt"
    intel = intel_path.read_text(encoding="utf-8")
    intel = replace_once(
        intel,
        '''    val totalViews: Int,
    val latestTimestamp: Long,
)''',
        '''    val totalViews: Int,
    val latestTimestamp: Long,
    val summary: String = "",
    val whyItMatters: String = "",
    val imageUrl: String = "",
)''',
        "NativeStorylinePanel AI metadata fields",
    )
    intel_path.write_text(intel, encoding="utf-8")

    # 2. Make NTquick cache work for guest + logged-in users & robust fallback in NewsTallyRepository.kt
    repo_path = data / "NewsTallyRepository.kt"
    repo = repo_path.read_text(encoding="utf-8")
    old_cache = '''    suspend fun cachedShortFeed(): NewsFeedPage? {
        val uid = runCatching { FirebaseAuth.getInstance().currentUser?.uid }
            .getOrNull()?.takeIf { it.isNotBlank() } ?: return null
        val raw = context.newsTallyStore.data.first()[ntquickFirstPageKey(uid)] ?: return null
        return runCatching {
            val value = JSONObject(raw)
            NewsFeedPage(
                articles = value.articleArray(),
                nextCursor = value.optString("nextCursor").takeIf { it.isNotBlank() && it != "null" },
                hasMore = value.optBoolean("hasMore"),
                generatedAt = value.optString("generatedAt"),
            )
        }.getOrNull()
    }

    private suspend fun saveShortFeedCache(page: NewsFeedPage) {
        val uid = runCatching { FirebaseAuth.getInstance().currentUser?.uid }
            .getOrNull()?.takeIf { it.isNotBlank() } ?: return
        val key = ntquickFirstPageKey(uid)
        val value = JSONObject().put("items", JSONArray().apply {
            page.articles.forEach { put(it.toJson()) }
        }).put("nextCursor", page.nextCursor ?: "").put("hasMore", page.hasMore)
            .put("generatedAt", page.generatedAt)
        context.newsTallyStore.edit { it[key] = value.toString() }
    }'''
    new_cache = '''    suspend fun cachedShortFeed(): NewsFeedPage? {
        val uid = runCatching { FirebaseAuth.getInstance().currentUser?.uid }
            .getOrNull()?.takeIf { it.isNotBlank() } ?: "guest"
        val raw = context.newsTallyStore.data.first()[ntquickFirstPageKey(uid)] ?: return null
        return runCatching {
            val value = JSONObject(raw)
            NewsFeedPage(
                articles = value.articleArray(),
                nextCursor = value.optString("nextCursor").takeIf { it.isNotBlank() && it != "null" },
                hasMore = value.optBoolean("hasMore"),
                generatedAt = value.optString("generatedAt"),
            )
        }.getOrNull()
    }

    private suspend fun saveShortFeedCache(page: NewsFeedPage) {
        if (page.articles.isEmpty()) return
        val uid = runCatching { FirebaseAuth.getInstance().currentUser?.uid }
            .getOrNull()?.takeIf { it.isNotBlank() } ?: "guest"
        val key = ntquickFirstPageKey(uid)
        val value = JSONObject().put("items", JSONArray().apply {
            page.articles.forEach { put(it.toJson()) }
        }).put("nextCursor", page.nextCursor ?: "").put("hasMore", page.hasMore)
            .put("generatedAt", page.generatedAt)
        context.newsTallyStore.edit { it[key] = value.toString() }
    }'''
    repo = replace_once(repo, old_cache, new_cache, "NTquick guest+user cache")

    old_short = '''    suspend fun shortFeed(category: String = "All", cursor: String? = null): NewsFeedPage {
        if (category.equals("All", true) || category.equals("For You", true)) {
            runCatching {
                flushRecommendationEvents(force = true)
                personalizedFeed("NTQUICK", cursor, 20)
            }.getOrNull()?.let { page ->
                if (cursor.isNullOrBlank()) runCatching { saveShortFeedCache(page) }
                return page
            }
            return homeFeed(category = "All", cursor = cursor, limit = 20)
        }
        return homeFeed(category = category, cursor = cursor, limit = 20)
    }'''
    new_short = '''    suspend fun shortFeed(category: String = "All", cursor: String? = null): NewsFeedPage {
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
    repo = replace_once(repo, old_short, new_short, "NTquick fast non-blocking shortFeed with fallback")
    repo_path.write_text(repo, encoding="utf-8")

    # 3. Replace NativeYearEndEditionScreen.kt with magazine-grade UI/UX & Canvas graphics
    (ui / "NativeYearEndEditionScreen.kt").write_text(YEAR_END_SCREEN_KT, encoding="utf-8")

    # 4. NativeEditorialComponents.kt:
    #    - Clean HomeSectionMeta labels (Topic Highlights, no "AI velocity")
    #    - Full-bleed edge-to-edge EditorialHeroCard image
    #    - Topic Highlights StorylinePanelCard (AI headline, category, summary, hero image)
    #    - Netflix-style TrendingSignalCard with giant overlapping rank number (NO AI Velocity!)
    ec_path = ui / "NativeEditorialComponents.kt"
    ec = ec_path.read_text(encoding="utf-8")

    ec = replace_once(
        ec,
        '    HomeSectionMeta("storylines", "Developing Stories & Matches", "Grouped follow-on event panels like IND vs SL"),\n    HomeSectionMeta("trending10", "Trending 10", "Views, reads & AI velocity (separate from Top 50)"),',
        '    HomeSectionMeta("storylines", "Topic Highlights", "Curated story clusters & follow-on updates"),\n    HomeSectionMeta("trending10", "Trending 10", "Most opened stories right now"),',
        "HomeSectionMeta clean labels",
    )

    # Full-bleed edge-to-edge EditorialHeroCard
    ec = replace_once(
        ec,
        '''    Card(
        onClick = { onArticle(article) },
        modifier = Modifier
            .fillMaxWidth()
            .padding(horizontal = 16.dp, vertical = 6.dp),
        shape = RoundedCornerShape(if (borderlessHero) 18.dp else 16.dp),
        colors = CardDefaults.cardColors(containerColor = if (borderlessHero) Color.Transparent else MaterialTheme.colorScheme.surface),
        border = if (borderlessHero) null else BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.7f)),
        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
    ) {''',
        '''    Card(
        onClick = { onArticle(article) },
        modifier = Modifier
            .fillMaxWidth()
            .padding(vertical = 4.dp),
        shape = RoundedCornerShape(0.dp),
        colors = CardDefaults.cardColors(containerColor = if (borderlessHero) Color.Transparent else MaterialTheme.colorScheme.surface),
        border = null,
        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
    ) {''',
        "EditorialHeroCard full-bleed edge-to-edge width",
    )

    # Upgrade StorylinePanelCard -> sleek Topic Highlights editorial panel
    old_panel_start = ec.find("@Composable\ninternal fun StorylinePanelCard(")
    old_panel_end = ec.find("/**\n * Distinct Trending 10 card")
    if old_panel_start == -1 or old_panel_end == -1 or old_panel_end <= old_panel_start:
        raise RuntimeError(f"Could not locate StorylinePanelCard boundaries: {old_panel_start}, {old_panel_end}")

    new_panel_block = r'''@Composable
internal fun StorylinePanelCard(
    panel: NativeStorylinePanel,
    followed: Boolean,
    relativeTime: (String) -> String,
    onToggleFollow: (String) -> Unit,
    onArticle: (NewsArticle) -> Unit,
    modifier: Modifier = Modifier,
) {
    val isDark = MaterialTheme.colorScheme.background.luminance() < 0.5f
    val accent = newsCategoryColor(panel.category, isDark)
    var expanded by remember(panel.id) { mutableStateOf(false) }
    val visibleFollowOns = if (expanded) panel.followOnStories else panel.followOnStories.take(2)
    val heroImage = panel.imageUrl.ifBlank { panel.leadStory.image.orEmpty() }
    val highlightBrief = panel.summary.ifBlank { panel.whyItMatters }

    Column(
        modifier = modifier
            .fillMaxWidth()
            .padding(vertical = 8.dp),
    ) {
        // Wide edge-to-edge topic highlight visual + headline overlay
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .aspectRatio(16f / 9f)
                .background(MaterialTheme.colorScheme.surfaceVariant)
                .clickable { onArticle(panel.leadStory) },
        ) {
            if (heroImage.isNotBlank()) {
                NewsTallyImage(
                    model = heroImage,
                    contentDescription = panel.label,
                    modifier = Modifier.fillMaxWidth().aspectRatio(16f / 9f),
                    contentScale = ContentScale.Crop,
                )
            }
            Box(
                modifier = Modifier
                    .matchParentSize()
                    .background(
                        Brush.verticalGradient(
                            0.0f to Color.Black.copy(alpha = 0.14f),
                            0.48f to Color.Black.copy(alpha = 0.34f),
                            1.0f to Color.Black.copy(alpha = 0.88f),
                        ),
                    ),
            )
            // Top bar: category badge + Follow pill
            Row(
                modifier = Modifier
                    .align(Alignment.TopCenter)
                    .fillMaxWidth()
                    .padding(horizontal = 14.dp, vertical = 10.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Surface(shape = CircleShape, color = accent) {
                    Row(
                        modifier = Modifier.padding(horizontal = 9.dp, vertical = 3.5.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(4.dp),
                    ) {
                        if (panel.isMatchOrLiveEvent) {
                            Icon(Icons.Default.Bolt, contentDescription = null, tint = Color.White, modifier = Modifier.size(11.dp))
                        }
                        NTText(
                            "${panel.category.uppercase()} · ${panel.totalUpdates} STORIES",
                            translate = false,
                            color = Color.White,
                            fontSize = 9.5.sp,
                            fontWeight = FontWeight.ExtraBold,
                            letterSpacing = 0.5.sp,
                        )
                    }
                }
                Spacer(Modifier.weight(1f))
                Surface(
                    onClick = { onToggleFollow(panel.id) },
                    shape = CircleShape,
                    color = if (followed) accent else Color.Black.copy(alpha = 0.52f),
                    border = if (followed) null else BorderStroke(0.8.dp, Color.White.copy(alpha = 0.5f)),
                ) {
                    Row(
                        modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(3.dp),
                    ) {
                        if (followed) {
                            Icon(Icons.Default.Check, contentDescription = null, modifier = Modifier.size(12.dp), tint = Color.White)
                        }
                        NTText(
                            if (followed) "Following" else "Follow",
                            fontSize = 10.5.sp,
                            fontWeight = FontWeight.Bold,
                            color = Color.White,
                        )
                    }
                }
            }
            // Bottom: topic highlight headline + concise summary
            Column(
                modifier = Modifier
                    .align(Alignment.BottomStart)
                    .fillMaxWidth()
                    .padding(horizontal = 16.dp, vertical = 14.dp),
                verticalArrangement = Arrangement.spacedBy(4.dp),
            ) {
                NTText(
                    panel.label,
                    translate = false,
                    color = Color.White,
                    style = MaterialTheme.typography.titleLarge,
                    fontWeight = FontWeight.ExtraBold,
                    lineHeight = 25.sp,
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis,
                )
                if (highlightBrief.isNotBlank()) {
                    NTText(
                        highlightBrief,
                        translate = false,
                        color = Color.White.copy(alpha = 0.86f),
                        style = MaterialTheme.typography.bodySmall,
                        lineHeight = 16.sp,
                        maxLines = 2,
                        overflow = TextOverflow.Ellipsis,
                    )
                }
            }
        }

        // Connected lead & follow-on story rows
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 16.dp, vertical = 6.dp),
        ) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .clickable { onArticle(panel.leadStory) }
                    .padding(vertical = 8.dp),
                verticalAlignment = Alignment.Top,
                horizontalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                Box(
                    modifier = Modifier
                        .padding(top = 6.dp)
                        .size(8.dp)
                        .clip(CircleShape)
                        .background(accent),
                )
                Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                    NTText(
                        panel.leadStory.title,
                        translate = false,
                        style = MaterialTheme.typography.bodyMedium,
                        fontWeight = FontWeight.Bold,
                        color = MaterialTheme.colorScheme.onSurface,
                        maxLines = 2,
                        overflow = TextOverflow.Ellipsis,
                    )
                    NTText(
                        relativeTime(panel.leadStory.publishedAt),
                        translate = false,
                        fontSize = 10.sp,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                }
            }

            visibleFollowOns.forEach { followOn ->
                HorizontalDivider(
                    modifier = Modifier.padding(start = 18.dp),
                    color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.4f),
                )
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .clickable { onArticle(followOn) }
                        .padding(vertical = 8.dp),
                    verticalAlignment = Alignment.Top,
                    horizontalArrangement = Arrangement.spacedBy(10.dp),
                ) {
                    Box(
                        modifier = Modifier
                            .padding(top = 7.dp, start = 1.dp)
                            .size(6.dp)
                            .clip(CircleShape)
                            .background(accent.copy(alpha = 0.5f)),
                    )
                    Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                        NTText(
                            followOn.title,
                            translate = false,
                            style = MaterialTheme.typography.bodySmall,
                            fontWeight = FontWeight.SemiBold,
                            color = MaterialTheme.colorScheme.onSurface,
                            maxLines = 2,
                            overflow = TextOverflow.Ellipsis,
                        )
                        NTText(
                            relativeTime(followOn.publishedAt),
                            translate = false,
                            fontSize = 10.sp,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                        )
                    }
                    if (!followOn.image.isNullOrBlank()) {
                        NewsTallyImage(
                            model = followOn.image,
                            contentDescription = followOn.title,
                            modifier = Modifier
                                .size(width = 64.dp, height = 48.dp)
                                .clip(RoundedCornerShape(8.dp)),
                            contentScale = ContentScale.Crop,
                        )
                    }
                }
            }

            if (panel.followOnStories.size > 2) {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .clickable { expanded = !expanded }
                        .padding(vertical = 6.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.Center,
                ) {
                    NTText(
                        if (expanded) "Show fewer" else "All ${panel.totalUpdates} updates",
                        style = MaterialTheme.typography.labelSmall,
                        fontWeight = FontWeight.Bold,
                        color = accent,
                    )
                    Icon(
                        if (expanded) Icons.Default.KeyboardArrowUp else Icons.Default.KeyboardArrowDown,
                        contentDescription = null,
                        tint = accent,
                        modifier = Modifier.size(16.dp),
                    )
                }
            }
        }
        HorizontalDivider(
            thickness = 0.8.dp,
            color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.5f),
        )
    }
}

'''
    ec = ec[:old_panel_start] + new_panel_block + ec[old_panel_end:]

    # Upgrade TrendingSignalCard -> Netflix-style Top 10 poster card with giant overlapping rank number
    old_trend_start = ec.find("/**\n * Distinct Trending 10 card")
    old_trend_end = ec.find("/**\n * Compact topic spotlight card")
    if old_trend_start == -1 or old_trend_end == -1 or old_trend_end <= old_trend_start:
        raise RuntimeError(f"Could not locate TrendingSignalCard boundaries: {old_trend_start}, {old_trend_end}")

    new_trend_block = r'''/**
 * Netflix-inspired Trending 10 poster card with oversized overlapping rank numeral.
 */
@Composable
internal fun TrendingSignalCard(
    entry: NativeTrendingEntry,
    onArticle: (NewsArticle) -> Unit,
) {
    val isDark = MaterialTheme.colorScheme.background.luminance() < 0.5f
    val catColor = newsCategoryColor(entry.article.category, isDark)
    val rankText = entry.rank.toString()
    val strokeColor = if (isDark) Color.White.copy(alpha = 0.92f) else Color(0xFF0A0F1A)
    val fillColor = if (isDark) Color(0xFF0A0A0D) else Color.White

    Box(
        modifier = Modifier
            .width(if (entry.rank >= 10) 196.dp else 180.dp)
            .height(216.dp)
            .clickable { onArticle(entry.article) },
    ) {
        // Poster card shifted right so the giant rank numeral overlaps the left edge
        Box(
            modifier = Modifier
                .align(Alignment.CenterEnd)
                .width(148.dp)
                .height(206.dp)
                .clip(RoundedCornerShape(14.dp))
                .background(MaterialTheme.colorScheme.surfaceVariant),
        ) {
            NewsTallyImage(
                model = entry.article.image,
                contentDescription = entry.article.title,
                modifier = Modifier.fillMaxWidth().height(206.dp),
                contentScale = ContentScale.Crop,
            )
            Box(
                modifier = Modifier
                    .matchParentSize()
                    .background(
                        Brush.verticalGradient(
                            0.0f to Color.Black.copy(alpha = 0.14f),
                            0.42f to Color.Transparent,
                            1.0f to Color.Black.copy(alpha = 0.90f),
                        ),
                    ),
            )
            // Category pill top-left
            Surface(
                modifier = Modifier.align(Alignment.TopStart).padding(8.dp),
                shape = RoundedCornerShape(6.dp),
                color = catColor.copy(alpha = 0.92f),
            ) {
                NTText(
                    entry.article.category.uppercase(),
                    translate = false,
                    color = Color.White,
                    fontSize = 8.5.sp,
                    fontWeight = FontWeight.ExtraBold,
                    maxLines = 1,
                    modifier = Modifier.padding(horizontal = 6.dp, vertical = 2.dp),
                )
            }
            // Crisp headline + optional real reader count at bottom
            Column(
                modifier = Modifier
                    .align(Alignment.BottomStart)
                    .padding(start = 10.dp, end = 10.dp, bottom = 10.dp),
                verticalArrangement = Arrangement.spacedBy(3.dp),
            ) {
                NTText(
                    entry.article.title,
                    translate = false,
                    color = Color.White,
                    style = MaterialTheme.typography.titleSmall,
                    fontSize = 12.5.sp,
                    lineHeight = 16.sp,
                    fontWeight = FontWeight.ExtraBold,
                    maxLines = 3,
                    overflow = TextOverflow.Ellipsis,
                )
                if (entry.badgeLabel.isNotBlank()) {
                    NTText(
                        entry.badgeLabel,
                        translate = false,
                        color = Color(0xFFB9D5FF),
                        fontSize = 9.5.sp,
                        fontWeight = FontWeight.Bold,
                        maxLines = 1,
                    )
                }
            }
        }

        // Giant Netflix-style outlined + filled rank number anchored bottom-left
        Box(
            modifier = Modifier
                .align(Alignment.BottomStart)
                .padding(bottom = 0.dp),
        ) {
            // Outer bold stroke layer
            androidx.compose.material3.Text(
                text = rankText,
                style = TextStyle(
                    fontSize = 88.sp,
                    fontWeight = FontWeight.Black,
                    letterSpacing = (-6).sp,
                    drawStyle = androidx.compose.ui.graphics.drawscope.Stroke(
                        width = 6f,
                    ),
                ),
                color = strokeColor,
                maxLines = 1,
            )
            // Inner contrasting fill layer
            androidx.compose.material3.Text(
                text = rankText,
                style = TextStyle(
                    fontSize = 88.sp,
                    fontWeight = FontWeight.Black,
                    letterSpacing = (-6).sp,
                ),
                color = fillColor,
                maxLines = 1,
            )
        }
    }
}

'''
    ec = ec[:old_trend_start] + new_trend_block + ec[old_trend_end:]
    ec_path.write_text(ec, encoding="utf-8")

    # 5. NativeDiscoveryScreens.kt — NTquick instant reliable load + full-page single-screen fit + wide edge-to-edge image
    disc_path = ui / "NativeDiscoveryScreens.kt"
    disc = disc_path.read_text(encoding="utf-8")

    old_ntquick_load = '''    LaunchedEffect(apiCategory, refreshKey) {
        loading = true
        error = ""
        moreError = ""
        stories = emptyList()
        nextCursor = null
        hasMore = false
        // Do not scroll the pager while loading: the loading branch below
        // removes VerticalPager from composition until the request completes.
        // Calling scrollToPage here can suspend before the feed request starts.
        try {
            val currentSeen = NativeSettingsStore.seenArticleIds(context)
            seenArticleIds = currentSeen
            val cached = if (apiCategory.equals("All", true)) repository.cachedShortFeed() else null
            val cachedItems = cached?.articles.orEmpty().filterNot { it.id in currentSeen }
            if (cachedItems.isNotEmpty()) {
                stories = cachedItems.distinctBy { it.id }
                nextCursor = cached?.nextCursor
                hasMore = cached?.hasMore == true
                loading = false
            }
            val page = repository.shortFeed(apiCategory)
            val fresh = page.articles.filterNot { it.id in seenArticleIds }
            stories = (stories + fresh.filterNot { it.id in seenArticleIds }).distinctBy { it.id }.take(120)
            nextCursor = page.nextCursor
            hasMore = page.hasMore
            savedArticleIds = NativeSettingsStore.savedArticleIds(context)
        } catch (exception: Exception) {
            error = exception.message ?: "NTquick could not load short news."
        } finally {
            loading = false
        }
    }'''
    new_ntquick_load = '''    LaunchedEffect(apiCategory, refreshKey) {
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
        }
    }'''
    disc = replace_once(disc, old_ntquick_load, new_ntquick_load, "NTquick fast reliable cache+fallback loader")

    # Tune NativeInshortsStory to fit cleanly on ONE full screen with wide edge-to-edge image
    disc = replace_once(
        disc,
        '''            // Top 42%: Edge-to-edge hero visual with subtle editorial scrim
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .weight(0.42f)
                    .clickable(onClick = onOpen),
            ) {''',
        '''            // Top 39%: True full-width edge-to-edge hero visual
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .weight(0.39f)
                    .clickable(onClick = onOpen),
            ) {''',
        "NTquick full-width image weight",
    )
    disc = replace_once(
        disc,
        '''            // Bottom 58%: Crisp Inshorts-style rounded editorial reading sheet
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

                    Spacer(Modifier.height(12.dp))''',
        '''            // Bottom 61%: Balanced single-viewport reading sheet (all content fits cleanly!)
            Surface(
                modifier = Modifier.fillMaxWidth().weight(0.61f),
                shape = RoundedCornerShape(topStart = 20.dp, topEnd = 20.dp),
                color = MaterialTheme.colorScheme.background,
                tonalElevation = 0.dp,
            ) {
                Column(
                    modifier = Modifier
                        .fillMaxSize()
                        .padding(start = 16.dp, end = 16.dp, top = 14.dp, bottom = 72.dp),
                ) {
                    NTText(
                        article.title,
                        translate = false,
                        color = MaterialTheme.colorScheme.onSurface,
                        style = MaterialTheme.typography.titleLarge,
                        fontSize = 19.sp,
                        fontWeight = FontWeight.ExtraBold,
                        lineHeight = 24.sp,
                        maxLines = 3,
                        overflow = TextOverflow.Ellipsis,
                        modifier = Modifier.clickable(onClick = onOpen),
                    )

                    Spacer(Modifier.height(8.dp))

                    NTText(
                        summary.ifBlank { "Tap Read full story for complete verified details and context." },
                        translate = false,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        style = MaterialTheme.typography.bodyMedium,
                        fontSize = 14.5.sp,
                        lineHeight = 21.5.sp,
                        maxLines = 7,
                        overflow = TextOverflow.Ellipsis,
                    )

                    Spacer(Modifier.height(8.dp))''',
        "NTquick compact single-screen full-content layout",
    )
    disc_path.write_text(disc, encoding="utf-8")

    # 6. NativeAccountAndSettingsScreens.kt — Show Email & Email Verification neatly inside Settings -> Account
    acc_path = ui / "NativeAccountAndSettingsScreens.kt"
    acc = acc_path.read_text(encoding="utf-8")
    old_acc_start = '''            item {
                SettingsGroupCard("Account") {
                    if (user != null) {
                        if (ntAccount == null || ntAccount?.emailVerified == false) {
                            SettingsActionRow(Icons.Default.Verified, "Verify NewsTally ID", "") {
                                showConnectSheet = true
                            }
                            SettingsDivider()
                        }'''
    new_acc_start = '''            item {
                SettingsGroupCard("Account") {
                    if (user != null) {
                        val fbEmail = user?.email.orEmpty()
                        val verified = user?.isEmailVerified == true
                        if (fbEmail.isNotBlank()) {
                            Row(
                                Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 11.dp),
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(12.dp),
                            ) {
                                Icon(
                                    Icons.Default.Email,
                                    contentDescription = null,
                                    tint = if (verified) Color(0xFF16A34A) else MaterialTheme.colorScheme.primary,
                                    modifier = Modifier.size(21.dp),
                                )
                                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(1.dp)) {
                                    NTText(fbEmail, translate = false, fontWeight = FontWeight.SemiBold, fontSize = 13.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
                                    NTText(
                                        if (verified) "Verified email" else "Email not verified",
                                        fontSize = 11.sp,
                                        color = if (verified) Color(0xFF16A34A) else MaterialTheme.colorScheme.onSurfaceVariant,
                                    )
                                }
                                if (!verified) {
                                    TextButton(
                                        enabled = !busy,
                                        onClick = {
                                            scope.launch {
                                                busy = true
                                                try {
                                                    nativeAuth.sendEmailVerification()
                                                    isError = false
                                                    message = "Verification link sent to $fbEmail."
                                                } catch (ex: Exception) {
                                                    isError = true
                                                    message = ex.message ?: "Could not send verification email."
                                                } finally {
                                                    busy = false
                                                }
                                            }
                                        },
                                    ) { NTText("Verify", fontWeight = FontWeight.Bold, fontSize = 12.sp) }
                                }
                            }
                            SettingsDivider()
                        }
                        if (ntAccount == null || ntAccount?.emailVerified == false) {
                            SettingsActionRow(Icons.Default.Verified, "Verify NewsTally ID", "") {
                                showConnectSheet = true
                            }
                            SettingsDivider()
                        }'''
    acc = replace_once(acc, old_acc_start, new_acc_start, "Settings Account email & verification row")
    acc_path.write_text(acc, encoding="utf-8")

    # 7. NewsTallyApp.kt:
    #    a) Pass AI summary/whyItMatters/imageUrl into NativeStorylinePanel
    #    b) Rename "Developing Stories" heading -> "Topic Highlights"
    #    c) Remove duplicate "TRENDING" eyebrow above "Trending 10"
    #    d) Remove "AI Velocity" / "AI Pick" from TrendingRailCard
    #    e) Remove Email, Email Verification strip, and Sign Out button from ProfileScreen
    app_path = ui / "NewsTallyApp.kt"
    app = app_path.read_text(encoding="utf-8")

    app = replace_once(
        app,
        '''                    totalViews = g.stories.sumOf { it.views },
                    latestTimestamp = System.currentTimeMillis(),
                )''',
        '''                    totalViews = g.stories.sumOf { it.views },
                    latestTimestamp = System.currentTimeMillis(),
                    summary = g.summary,
                    whyItMatters = g.whyItMatters,
                    imageUrl = g.image,
                )''',
        "Pass AI summary, whyItMatters, image into Topic Highlights panel",
    )

    app = replace_once(
        app,
        '''                                NtmSectionHeading(
                                    title = "Developing Stories",
                                    actionLabel = "See all  →",
                                    onAction = { onOpenCollection("developing") },
                                )''',
        '''                                NtmSectionHeading(
                                    title = "Topic Highlights",
                                    actionLabel = "See all  →",
                                    onAction = { onOpenCollection("developing") },
                                )''',
        "Rename Developing Stories to Topic Highlights",
    )

    app = replace_once(
        app,
        '''                                    Column(Modifier.weight(1f)) {
                                        NTText("TRENDING", fontSize = 10.sp, color = MaterialTheme.colorScheme.primary, fontWeight = FontWeight.ExtraBold, letterSpacing = 0.6.sp)
                                        NTText("Trending 10", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.ExtraBold)
                                    }''',
        '''                                    NTText(
                                        "Trending 10",
                                        style = MaterialTheme.typography.titleLarge,
                                        fontWeight = FontWeight.ExtraBold,
                                        modifier = Modifier.weight(1f),
                                    )''',
        "Remove duplicate TRENDING eyebrow above Trending 10",
    )

    app = replace_once(
        app,
        '''    val badge = when {
        article.views > 0 && article.reads > 0 -> "${article.views} views · ${article.reads} reads"
        article.views > 0 -> "${article.views} views"
        article.reads > 0 -> "${article.reads} reads"
        article.isBreaking -> "Breaking · AI Pick"
        else -> "AI Velocity"
    }''',
        '''    val badge = when {
        article.views > 0 && article.reads > 0 -> "${article.views} views"
        article.views > 0 -> "${article.views} views"
        article.reads > 0 -> "${article.reads} reads"
        article.isBreaking -> "Breaking"
        else -> ""
    }''',
        "Remove AI Velocity label from TrendingRailCard",
    )

    # ProfileScreen: remove inline email line
    app = replace_once(
        app,
        '''                                    NTText(
                                        user?.email ?: "Sign in to sync saved stories & topics",
                                        translate = user == null,
                                        style = MaterialTheme.typography.labelSmall,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                                        maxLines = 1,
                                    )
''',
        '''                                    if (user == null) {
                                        NTText(
                                            "Sign in to sync saved stories & topics",
                                            style = MaterialTheme.typography.labelSmall,
                                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                                            maxLines = 1,
                                        )
                                    }
''',
        "Move email out of ProfileScreen card",
    )

    # ProfileScreen: remove inline email verification banner & Sign Out button (both now in Settings!)
    old_profile_verify_signout = '''                            if (user != null) {
                                if (user?.isEmailVerified == false) {
                                    Surface(
                                        shape = RoundedCornerShape(12.dp),
                                        color = MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.45f),
                                        border = BorderStroke(1.dp, MaterialTheme.colorScheme.primary.copy(alpha = 0.3f)),
                                    ) {
                                        Row(
                                            Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 8.dp),
                                            verticalAlignment = Alignment.CenterVertically,
                                        ) {
                                            NTText(
                                                "Verify your email address",
                                                style = MaterialTheme.typography.labelSmall,
                                                fontWeight = FontWeight.SemiBold,
                                                modifier = Modifier.weight(1f),
                                            )
                                            TextButton(
                                                enabled = !busy,
                                                onClick = {
                                                    scope.launch {
                                                        busy = true
                                                        try {
                                                            nativeAuth.sendEmailVerification()
                                                            messageIsError = false
                                                            message = "Verification email sent. Check your inbox."
                                                        } catch (exception: Exception) {
                                                            messageIsError = true
                                                            message = friendlyAuthError(exception)
                                                        } finally {
                                                            busy = false
                                                        }
                                                    }
                                                },
                                            ) { NTText("Send link", fontWeight = FontWeight.Bold) }
                                            TextButton(
                                                enabled = !busy,
                                                onClick = {
                                                    scope.launch {
                                                        busy = true
                                                        try {
                                                            user = nativeAuth.reloadCurrentUser()
                                                            messageIsError = false
                                                            message = if (user?.isEmailVerified == true) "Email verified!" else "Still waiting for verification."
                                                        } catch (exception: Exception) {
                                                            messageIsError = true
                                                            message = friendlyAuthError(exception)
                                                        } finally {
                                                            busy = false
                                                        }
                                                    }
                                                },
                                            ) { NTText("Refresh") }
                                        }
                                    }
                                }
                                OutlinedButton(
                                    onClick = {
                                        user?.uid?.let { NativePushManager.unregister(context, it) }
                                        NewsTallyIdentityClient.clearLocal(context)
                                        ntAccount = null
                                        ntStatus = null
                                        nativeAuth.signOut()
                                        NativeLibrarySync.stop()
                                        user = null
                                        messageIsError = false
                                        message = "Signed out."
                                    },
                                    modifier = Modifier.fillMaxWidth().height(42.dp),
                                    shape = CircleShape,
                                ) { NTText("Sign out", fontWeight = FontWeight.SemiBold) }
                            } else {'''
    app = replace_once(app, old_profile_verify_signout, '                            if (user == null) {', "Move Sign Out & email verification out of ProfileScreen into Settings")

    app_path.write_text(app, encoding="utf-8")

    # 8. Clean "developing velocity" copy in NativeSupportScreens.kt FAQ + add v3.00.54 changelog entry
    sup_path = ui / "NativeSupportScreens.kt"
    sup = sup_path.read_text(encoding="utf-8")
    sup = replace_once(
        sup,
        '"Trending 10 reflects rapid 24-hour reader momentum and developing velocity. Top 50 is the broader daily digest of major stories.",',
        '"Trending 10 highlights the 10 stories readers are opening most right now. Top 50 is the broader daily digest of major stories.",',
        "FAQ Trending 10 clean copy",
    )
    sup = replace_once(
        sup,
        '''                StaticSection(
                    "v3.00.53 — Home Above-the-Fold & Updates Polish",''',
        '''                StaticSection(
                    "v3.00.54 — Netflix Trending 10, Topic Highlights & NTquick Pro",
                    "Removed duplicate TRENDING heading, redesigned Trending 10 with oversized Netflix-style rankings (no AI Velocity labels), upgraded Developing Stories into Topic Highlights with AI-curated headlines and visuals, overhauled 2026 Year-End Edition graphics with category filters, fixed NTquick fast loading & full-screen single-page layout with edge-to-edge wide images, and moved Email & Sign Out into Settings.",
                ),
                StaticSection(
                    "v3.00.53 — Home Above-the-Fold & Updates Polish",''',
        "Built-in changelog v3.00.54 entry",
    )
    sup_path.write_text(sup, encoding="utf-8")

    print("Applied NewsTally Android 3.00.54 successfully.")


if __name__ == "__main__":
    main()
