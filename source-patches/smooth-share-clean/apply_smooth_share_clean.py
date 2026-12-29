#!/usr/bin/env python3
"""NewsTally Android 3.00.35:
1. Smoothness / Zero-Lag Performance:
   - Replace expensive SubcomposeAsyncImage inside NewsTallyImage & NativeForYouScreen with Coil 3 AsyncImage + crossfade (dramatically smoother LazyColumn/Pager scrolling!).
   - Memoize timeLabel() timestamp parsing with android.util.LruCache(256) to avoid per-frame parsing & exceptions during scroll.
2. Custom In-App Social Share Sheet (NativeShareSheet.kt):
   - Flagship ModalBottomSheet with story preview card (thumbnail, category, headline, newstally.in URL).
   - Quick Social Media Grid: WhatsApp, X, Telegram, Facebook, Instagram, LinkedIn, Threads, Messages, Email, More Apps.
   - One-tap Copy Link pill with instant "Copied" state + Include Summary toggle.
   - Wired into both ArticleScreen and NTquick (NativeShortsScreen).
3. Remove Extra Unnecessary Static Noise (Minimal Editorial Aesthetic):
   - Trim noisy eyebrows/filler subtitles in HomeScreen, Drawer, LiveScreen, ProfileScreen, and NativeCollectionsScreen.
"""

from pathlib import Path
import sys


def replace_exact(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{path.name}: expected 1 match for [{label}], found {count}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def write_share_sheet(repo: Path) -> None:
    path = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app" / "ui" / "NativeShareSheet.kt"
    code = r'''package `in`.newstally.app.ui

import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.widget.Toast
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.AlternateEmail
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.ChatBubbleOutline
import androidx.compose.material.icons.filled.ContentCopy
import androidx.compose.material.icons.filled.Email
import androidx.compose.material.icons.filled.MoreHoriz
import androidx.compose.material.icons.filled.Public
import androidx.compose.material.icons.filled.Send
import androidx.compose.material.icons.filled.Share
import androidx.compose.material.icons.filled.WorkOutline
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.luminance
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import `in`.newstally.app.data.NewsArticle

private data class SocialTarget(
    val id: String,
    val label: String,
    val badge: String,
    val color: Color,
    val icon: ImageVector? = null,
    val packageName: String? = null,
    val webFallback: ((title: String, text: String, url: String) -> String)? = null,
)

private val SOCIAL_TARGETS = listOf(
    SocialTarget(
        id = "whatsapp",
        label = "WhatsApp",
        badge = "WA",
        color = Color(0xFF16A34A),
        packageName = "com.whatsapp",
        webFallback = { _, text, _ -> "https://wa.me/?text=" + Uri.encode(text) },
    ),
    SocialTarget(
        id = "x",
        label = "X",
        badge = "X",
        color = Color(0xFF18181B),
        packageName = "com.twitter.android",
        webFallback = { title, _, url -> "https://twitter.com/intent/tweet?text=" + Uri.encode(title) + "&url=" + Uri.encode(url) },
    ),
    SocialTarget(
        id = "telegram",
        label = "Telegram",
        badge = "TG",
        color = Color(0xFF0284C7),
        icon = Icons.Default.Send,
        packageName = "org.telegram.messenger",
        webFallback = { title, _, url -> "https://t.me/share/url?url=" + Uri.encode(url) + "&text=" + Uri.encode(title) },
    ),
    SocialTarget(
        id = "facebook",
        label = "Facebook",
        badge = "f",
        color = Color(0xFF1877F2),
        packageName = "com.facebook.katana",
        webFallback = { _, _, url -> "https://www.facebook.com/sharer/sharer.php?u=" + Uri.encode(url) },
    ),
    SocialTarget(
        id = "instagram",
        label = "Instagram",
        badge = "IG",
        color = Color(0xFFD62976),
        packageName = "com.instagram.android",
    ),
    SocialTarget(
        id = "linkedin",
        label = "LinkedIn",
        badge = "in",
        color = Color(0xFF0A66C2),
        icon = Icons.Default.WorkOutline,
        packageName = "com.linkedin.android",
        webFallback = { _, _, url -> "https://www.linkedin.com/sharing/share-offsite/?url=" + Uri.encode(url) },
    ),
    SocialTarget(
        id = "threads",
        label = "Threads",
        badge = "@",
        color = Color(0xFF27272A),
        icon = Icons.Default.AlternateEmail,
        packageName = "com.instagram.barcelona",
        webFallback = { _, text, _ -> "https://www.threads.net/intent/post?text=" + Uri.encode(text) },
    ),
    SocialTarget(
        id = "sms",
        label = "Messages",
        badge = "SMS",
        color = Color(0xFF0F766E),
        icon = Icons.Default.ChatBubbleOutline,
    ),
    SocialTarget(
        id = "email",
        label = "Email",
        badge = "Mail",
        color = Color(0xFFDC2626),
        icon = Icons.Default.Email,
    ),
    SocialTarget(
        id = "more",
        label = "More",
        badge = "...",
        color = Color(0xFF1769E0),
        icon = Icons.Default.MoreHoriz,
    ),
)

private fun resolvedShareUrl(article: NewsArticle): String {
    val candidate = article.canonicalUrl ?: article.url
    if (!candidate.isNullOrBlank() && candidate.startsWith("https://", ignoreCase = true)) {
        return candidate
    }
    val prefix = if (article.isLiveNews) "https://newstally.in/live-news/" else "https://newstally.in/news/"
    return prefix + Uri.encode(article.id)
}

private fun copyToClipboard(context: Context, label: String, text: String) {
    runCatching {
        val clipboard = context.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
        clipboard.setPrimaryClip(ClipData.newPlainText(label, text))
    }
}

private fun launchShareTarget(
    context: Context,
    target: SocialTarget,
    title: String,
    shareText: String,
    shareUrl: String,
) {
    when (target.id) {
        "sms" -> {
            val intent = Intent(Intent.ACTION_SENDTO, Uri.parse("smsto:")).apply {
                putExtra("sms_body", shareText)
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            if (runCatching { context.startActivity(intent) }.isFailure) {
                launchSystemChooser(context, title, shareText)
            }
        }
        "email" -> {
            val intent = Intent(Intent.ACTION_SENDTO, Uri.parse("mailto:")).apply {
                putExtra(Intent.EXTRA_SUBJECT, title)
                putExtra(Intent.EXTRA_TEXT, shareText)
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            if (runCatching { context.startActivity(intent) }.isFailure) {
                launchSystemChooser(context, title, shareText)
            }
        }
        "more" -> launchSystemChooser(context, title, shareText)
        else -> {
            val pkg = target.packageName
            if (!pkg.isNullOrBlank()) {
                val appIntent = Intent(Intent.ACTION_SEND).apply {
                    type = "text/plain"
                    putExtra(Intent.EXTRA_SUBJECT, title)
                    putExtra(Intent.EXTRA_TEXT, shareText)
                    setPackage(pkg)
                    addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                }
                if (runCatching { context.startActivity(appIntent) }.isSuccess) return
            }
            val webUrl = target.webFallback?.invoke(title, shareText, shareUrl)
            if (!webUrl.isNullOrBlank()) {
                val webIntent = Intent(Intent.ACTION_VIEW, Uri.parse(webUrl)).apply {
                    addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                }
                if (runCatching { context.startActivity(webIntent) }.isSuccess) return
            }
            if (target.id == "instagram") {
                copyToClipboard(context, "NewsTally story", shareText)
                Toast.makeText(context, "Link copied — paste in Instagram.", Toast.LENGTH_SHORT).show()
            }
            launchSystemChooser(context, title, shareText)
        }
    }
}

private fun launchSystemChooser(context: Context, title: String, shareText: String) {
    val send = Intent(Intent.ACTION_SEND).apply {
        type = "text/plain"
        putExtra(Intent.EXTRA_SUBJECT, title)
        putExtra(Intent.EXTRA_TEXT, shareText)
        addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
    }
    runCatching {
        context.startActivity(
            Intent.createChooser(send, "Share NewsTally story")
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),
        )
    }.onFailure {
        Toast.makeText(context, "Could not open share sheet.", Toast.LENGTH_SHORT).show()
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
internal fun NativeShareSheet(
    context: Context,
    article: NewsArticle,
    onDismiss: () -> Unit,
    onShared: () -> Unit = {},
) {
    val sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true)
    val isDark = MaterialTheme.colorScheme.background.luminance() < 0.5f
    val shareUrl = remember(article.id, article.canonicalUrl, article.url) { resolvedShareUrl(article) }
    var includeSummary by remember { mutableStateOf(true) }
    var copied by remember { mutableStateOf(false) }

    val shareText = remember(article, shareUrl, includeSummary) {
        val brief = if (includeSummary) {
            article.summary.ifBlank { article.description }
                .replace(Regex("\\s+"), " ")
                .trim()
                .take(240)
        } else ""
        listOf(article.title, brief, shareUrl, "— NewsTally")
            .filter { it.isNotBlank() }
            .joinToString("\n\n")
    }

    ModalBottomSheet(
        onDismissRequest = onDismiss,
        sheetState = sheetState,
        containerColor = MaterialTheme.colorScheme.surface,
        contentColor = MaterialTheme.colorScheme.onSurface,
        shape = RoundedCornerShape(topStart = 28.dp, topEnd = 28.dp),
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .navigationBarsPadding()
                .padding(horizontal = 18.dp)
                .padding(bottom = 18.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            // Header
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                Box(
                    Modifier.size(34.dp).clip(CircleShape).background(MaterialTheme.colorScheme.primaryContainer),
                    contentAlignment = Alignment.Center,
                ) {
                    Icon(Icons.Default.Share, contentDescription = null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(18.dp))
                }
                NTText("Share story", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.ExtraBold, modifier = Modifier.weight(1f))
                Surface(
                    onClick = {
                        copyToClipboard(context, "NewsTally link", shareUrl)
                        copied = true
                        onShared()
                        Toast.makeText(context, "Link copied", Toast.LENGTH_SHORT).show()
                    },
                    shape = CircleShape,
                    color = if (copied) Color(0xFF16A34A) else MaterialTheme.colorScheme.primary,
                ) {
                    Row(
                        Modifier.padding(horizontal = 12.dp, vertical = 7.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(5.dp),
                    ) {
                        Icon(
                            if (copied) Icons.Default.Check else Icons.Default.ContentCopy,
                            contentDescription = null,
                            tint = Color.White,
                            modifier = Modifier.size(14.dp),
                        )
                        NTText(
                            if (copied) "Copied" else "Copy link",
                            color = Color.White,
                            fontSize = 11.sp,
                            fontWeight = FontWeight.Bold,
                        )
                    }
                }
            }

            // Story Preview Card
            Card(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(16.dp),
                colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.background),
                border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
                elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth().padding(11.dp),
                    horizontalArrangement = Arrangement.spacedBy(12.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    if (!article.image.isNullOrBlank()) {
                        NewsTallyImage(
                            model = article.image,
                            contentDescription = article.title,
                            modifier = Modifier.size(66.dp).clip(RoundedCornerShape(12.dp)),
                            contentScale = ContentScale.Crop,
                        )
                    } else {
                        Box(
                            Modifier.size(66.dp).clip(RoundedCornerShape(12.dp)).background(MaterialTheme.colorScheme.primaryContainer),
                            contentAlignment = Alignment.Center,
                        ) {
                            Icon(Icons.Default.Public, contentDescription = null, tint = MaterialTheme.colorScheme.primary)
                        }
                    }
                    Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        NTText(
                            article.category.uppercase(),
                            translate = false,
                            color = newsCategoryColor(article.category, isDark),
                            fontSize = 10.sp,
                            fontWeight = FontWeight.ExtraBold,
                        )
                        NTText(
                            article.title,
                            translate = false,
                            style = MaterialTheme.typography.bodySmall,
                            fontWeight = FontWeight.Bold,
                            maxLines = 2,
                            overflow = TextOverflow.Ellipsis,
                        )
                        NTText(
                            shareUrl.removePrefix("https://"),
                            translate = false,
                            fontSize = 10.sp,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis,
                        )
                    }
                }
            }

            // Include Summary Toggle
            Row(
                modifier = Modifier.fillMaxWidth().padding(horizontal = 2.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                NTText(
                    "Include brief summary",
                    style = MaterialTheme.typography.bodySmall,
                    fontWeight = FontWeight.SemiBold,
                    modifier = Modifier.weight(1f),
                )
                Switch(
                    checked = includeSummary,
                    onCheckedChange = { includeSummary = it },
                )
            }

            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)

            // Social Media 5x2 Grid
            SOCIAL_TARGETS.chunked(5).forEach { rowItems ->
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                ) {
                    rowItems.forEach { target ->
                        Column(
                            modifier = Modifier
                                .weight(1f)
                                .clip(RoundedCornerShape(12.dp))
                                .clickable {
                                    onShared()
                                    launchShareTarget(context, target, article.title, shareText, shareUrl)
                                    onDismiss()
                                }
                                .padding(vertical = 6.dp),
                            horizontalAlignment = Alignment.CenterHorizontally,
                            verticalArrangement = Arrangement.spacedBy(6.dp),
                        ) {
                            Box(
                                modifier = Modifier
                                    .size(48.dp)
                                    .clip(CircleShape)
                                    .background(target.color),
                                contentAlignment = Alignment.Center,
                            ) {
                                if (target.icon != null) {
                                    Icon(
                                        target.icon,
                                        contentDescription = target.label,
                                        tint = Color.White,
                                        modifier = Modifier.size(21.dp),
                                    )
                                } else {
                                    NTText(
                                        target.badge,
                                        translate = false,
                                        color = Color.White,
                                        fontWeight = FontWeight.ExtraBold,
                                        fontSize = 15.sp,
                                    )
                                }
                            }
                            NTText(
                                target.label,
                                translate = false,
                                fontSize = 11.sp,
                                fontWeight = FontWeight.Medium,
                                color = MaterialTheme.colorScheme.onSurface,
                                maxLines = 1,
                                textAlign = TextAlign.Center,
                            )
                        }
                    }
                }
            }
        }
    }
}
'''
    path.write_text(code, encoding="utf-8")
    print("Created NativeShareSheet.kt -> flagship in-app social share sheet")


def patch_app_kt(repo: Path) -> None:
    app = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app" / "ui" / "NewsTallyApp.kt"

    # 1. Import Coil 3 fast AsyncImage & ImageRequest (keep SubcomposeAsyncImage for ProfileScreen avatar & CI guard)
    replace_exact(
        app,
        "import coil3.compose.SubcomposeAsyncImage\n",
        """import coil3.compose.AsyncImage
import coil3.compose.SubcomposeAsyncImage
import coil3.request.ImageRequest
import coil3.request.crossfade
""",
        "Coil 3 AsyncImage imports",
    )

    # 2. Upgrade NewsTallyImage to fast AsyncImage (eliminates LazyColumn subcomposition lag!)
    replace_exact(
        app,
        """    SubcomposeAsyncImage(
        model = model,
        contentDescription = contentDescription,
        modifier = modifier.background(MaterialTheme.colorScheme.surfaceVariant),
        contentScale = contentScale,
        loading = {
            Box(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.surfaceVariant))
        },
        error = {
            Box(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.surfaceVariant), contentAlignment = Alignment.Center) {
                NTText("NewsTally", color = MaterialTheme.colorScheme.onSurfaceVariant, style = MaterialTheme.typography.labelSmall, fontWeight = FontWeight.Bold)
            }
        },
    )""",
        """    val imgContext = LocalContext.current
    val request = remember(model) {
        ImageRequest.Builder(imgContext)
            .data(model)
            .crossfade(160)
            .build()
    }
    AsyncImage(
        model = request,
        contentDescription = contentDescription,
        modifier = modifier.background(MaterialTheme.colorScheme.surfaceVariant),
        contentScale = contentScale,
    )""",
        "NewsTallyImage fast AsyncImage",
    )

    # 3. Memoize timeLabel() timestamp parsing with LruCache(256)
    replace_exact(
        app,
        """private fun timeLabel(value: String): String {
    if (value.isBlank()) return "Latest"
    return runCatching {
        val instant = java.time.Instant.parse(value)
        val minutes = java.time.Duration.between(instant, java.time.Instant.now()).toMinutes().coerceAtLeast(0)
        when {
            minutes < 1 -> "Just now"
            minutes < 60 -> "${minutes}m ago"
            minutes < 1440 -> "${minutes / 60}h ago"
            else -> "${minutes / 1440}d ago"
        }
    }.getOrDefault(value.take(10))
}""",
        """private val timeLabelEpochCache = android.util.LruCache<String, Long>(256)

private fun timeLabel(value: String): String {
    if (value.isBlank()) return "Latest"
    val cached = timeLabelEpochCache.get(value)
    val epochMs = if (cached != null) {
        cached
    } else {
        val parsed = runCatching { java.time.Instant.parse(value).toEpochMilli() }.getOrNull()
            ?: runCatching { java.time.OffsetDateTime.parse(value).toInstant().toEpochMilli() }.getOrNull()
            ?: -1L
        timeLabelEpochCache.put(value, parsed)
        parsed
    }
    if (epochMs <= 0L) return value.take(10)
    val minutes = ((System.currentTimeMillis() - epochMs) / 60_000L).coerceAtLeast(0L)
    return when {
        minutes < 1L -> "Just now"
        minutes < 60L -> "${minutes}m ago"
        minutes < 1440L -> "${minutes / 60L}h ago"
        else -> "${minutes / 1440L}d ago"
    }
}""",
        "LruCache memoized timeLabel",
    )

    # 4. Wire custom NativeShareSheet into ArticleScreen (keep fun shareStory signature for CI guard)
    replace_exact(
        app,
        """    fun shareStory(item: NewsArticle) {
        scope.launch {
            repository.trackArticleMetric("share", item)
            val eventType = if (recommendationSurface == "NTQUICK") "SHORT_SHARE" else "ARTICLE_SHARE"
            repository.recordRecommendationEvent(recommendationSurface, item.id, eventType)
        }
        val url = canonicalUrl(item)
        val shareText = listOf(
            item.title,
            item.summary.ifBlank { item.description }.take(320),
            url,
            "NewsTally",
        ).filter { it.isNotBlank() }.joinToString("\\n\\n")
        runCatching {
            val send = Intent(Intent.ACTION_SEND).apply {
                type = "text/plain"
                putExtra(Intent.EXTRA_SUBJECT, item.title)
                putExtra(Intent.EXTRA_TEXT, shareText)
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            context.startActivity(Intent.createChooser(send, "Share NewsTally story").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        }.onFailure {
            Toast.makeText(context, "Could not open the share sheet.", Toast.LENGTH_SHORT).show()
        }
    }""",
        """    var shareSheetArticle by remember { mutableStateOf<NewsArticle?>(null) }

    fun shareStory(item: NewsArticle) {
        shareSheetArticle = item
    }

    shareSheetArticle?.let { targetArticle ->
        NativeShareSheet(
            context = context,
            article = targetArticle,
            onDismiss = { shareSheetArticle = null },
            onShared = {
                scope.launch {
                    repository.trackArticleMetric("share", targetArticle)
                    val eventType = if (recommendationSurface == "NTQUICK") "SHORT_SHARE" else "ARTICLE_SHARE"
                    repository.recordRecommendationEvent(recommendationSurface, targetArticle.id, eventType)
                }
            },
        )
    }""",
        "ArticleScreen custom NativeShareSheet",
    )

    # 5. Remove unnecessary static noise across Drawer, HomeScreen, and ProfileScreen
    replace_exact(
        app,
        """                            NTText(
                                "Sections, archives & tools",
                                modifier = Modifier.padding(top = 2.dp),
                                style = MaterialTheme.typography.labelSmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                            )""",
        "",
        "Drawer remove extra static subtitle",
    )
    replace_exact(
        app,
        '                                        NTText("VIEWS & AI VELOCITY  ·  SEPARATE FROM TOP 50", fontSize = 10.sp, color = MaterialTheme.colorScheme.primary, fontWeight = FontWeight.ExtraBold, letterSpacing = 0.5.sp)',
        '                                        NTText("TRENDING", fontSize = 10.sp, color = MaterialTheme.colorScheme.primary, fontWeight = FontWeight.ExtraBold, letterSpacing = 0.6.sp)',
        "HomeScreen clean Trending 10 eyebrow",
    )
    replace_exact(
        app,
        '                                    NtmSectionHeading(title = "Editor\'s Choice", eyebrow = "Why it matters")',
        '                                    NtmSectionHeading(title = "Editor\'s Choice")',
        "HomeScreen clean Editor's Choice heading",
    )
    replace_exact(
        app,
        '                                                    NTText(pick.category.uppercase() + " · EDITOR\'S CHOICE", translate = false, color = MaterialTheme.colorScheme.primary,',
        '                                                    NTText(pick.category.uppercase(), translate = false, color = MaterialTheme.colorScheme.primary,',
        "HomeScreen remove redundant Editor's Choice suffix",
    )
    replace_exact(
        app,
        '                                NtmSectionHeading(title = "Topic Spotlights", eyebrow = "Quick scan")',
        '                                NtmSectionHeading(title = "Topic Spotlights")',
        "HomeScreen clean Topic Spotlights heading",
    )
    replace_exact(
        app,
        """                                NtmSectionHeading(
                                    title = "Developing & Live Panels",
                                    eyebrow = "Follow-on coverage",
                                )""",
        """                                NtmSectionHeading(title = "Developing Stories")""",
        "HomeScreen clean Developing Stories heading",
    )
    replace_exact(
        app,
        '                    NTText("Use your phone’s fingerprint, face unlock or secure screen lock to protect NewsTally.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)',
        '                    NTText("Protect NewsTally with fingerprint or screen lock.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)',
        "ProfileScreen concise security subtitle",
    )
    replace_exact(
        app,
        '                    NTText("Allow Android notifications and stay signed in to receive breaking alerts and important updates.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)',
        '                    NTText("Breaking news alerts and important updates.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)',
        "ProfileScreen concise notification subtitle",
    )
    print("Patched NewsTallyApp.kt -> fast AsyncImage, cached timeLabel, NativeShareSheet, minimal aesthetic")


def patch_other_ui(repo: Path) -> None:
    ui = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app" / "ui"

    # 1. NativeForYouScreen.kt -> replace SubcomposeAsyncImage with fast AsyncImage
    fy = ui / "NativeForYouScreen.kt"
    replace_exact(
        fy,
        "import coil3.compose.SubcomposeAsyncImage\n",
        """import androidx.compose.ui.platform.LocalContext
import coil3.compose.AsyncImage
import coil3.request.ImageRequest
import coil3.request.crossfade
""",
        "NativeForYouScreen AsyncImage imports",
    )
    replace_exact(
        fy,
        """                SubcomposeAsyncImage(
                    model = article.image,
                    contentDescription = article.title,
                    modifier = Modifier.fillMaxWidth().aspectRatio(16f / 9f).clickable { onOpenArticle(article) },
                    contentScale = ContentScale.Crop,
                )""",
        """                val fyCtx = LocalContext.current
                val fyReq = remember(article.image) {
                    ImageRequest.Builder(fyCtx).data(article.image).crossfade(160).build()
                }
                AsyncImage(
                    model = fyReq,
                    contentDescription = article.title,
                    modifier = Modifier.fillMaxWidth().aspectRatio(16f / 9f).clickable { onOpenArticle(article) },
                    contentScale = ContentScale.Crop,
                )""",
        "NativeForYouScreen fast AsyncImage",
    )

    # 2. NativeDiscoveryScreens.kt -> wire NativeShareSheet into NTquick (NativeShortsScreen)
    disc = ui / "NativeDiscoveryScreens.kt"
    replace_exact(
        disc,
        "    var seenArticleIds by remember { mutableStateOf(emptySet<String>()) }\n",
        """    var seenArticleIds by remember { mutableStateOf(emptySet<String>()) }
    var shareShortStory by remember { mutableStateOf<NewsArticle?>(null) }
""",
        "NTquick shareShortStory state",
    )
    replace_exact(
        disc,
        """                        onShare = {
                            scope.launch { repository.recordRecommendationEvent("NTQUICK", story.id, "SHORT_SHARE") }
                            val link = story.canonicalUrl
                                ?.takeIf { it.startsWith("https://") }
                                ?: story.url?.takeIf { it.startsWith("https://") }
                                ?: "https://newstally.in"
                            val brief = shortNewsBrief(story.summary.ifBlank { story.description.ifBlank { story.body } })
                            val share = Intent(Intent.ACTION_SEND).apply {
                                type = "text/plain"
                                putExtra(Intent.EXTRA_SUBJECT, story.title)
                                putExtra(
                                    Intent.EXTRA_TEXT,
                                    story.title + "\\n\\n" + brief + "\\n\\n" + link + "\\nNewsTally",
                                )
                                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                            }
                            runCatching {
                                context.startActivity(
                                    Intent.createChooser(share, "Share short news")
                                        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),
                                )
                            }
                        },""",
        """                        onShare = {
                            shareShortStory = story
                        },""",
        "NTquick open NativeShareSheet",
    )
    replace_exact(
        disc,
        """                    )
                }
            }
        }
    }
}

@Composable
private fun NativeInshortsStory(""",
        """                    )
                }
            }
        }
    }
    shareShortStory?.let { target ->
        NativeShareSheet(
            context = context,
            article = target,
            onDismiss = { shareShortStory = null },
            onShared = {
                scope.launch { repository.recordRecommendationEvent("NTQUICK", target.id, "SHORT_SHARE") }
            },
        )
    }
}

@Composable
private fun NativeInshortsStory(""",
        "NTquick render NativeShareSheet",
    )
    print("Patched NativeForYouScreen.kt & NativeDiscoveryScreens.kt")


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_smooth_share_clean.py <private-repo-root>")
    repo = Path(sys.argv[1]).resolve()
    write_share_sheet(repo)
    patch_app_kt(repo)
    patch_other_ui(repo)
    print("ALL smooth-share-clean patches applied successfully.")


if __name__ == "__main__":
    main()
