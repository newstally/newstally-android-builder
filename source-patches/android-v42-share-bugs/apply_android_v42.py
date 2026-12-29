#!/usr/bin/env python3
"""
NewsTally Android 3.00.42 patch:
  1. NativeShareSheet.kt: Real official vector brand logos (WhatsApp, X, Telegram,
     Facebook, Instagram multi-stop gradient, LinkedIn, Threads, Messages, Gmail 4-color M,
     More) + WhatsApp Business fallback + dark-mode contrast rings + canonical URL key fix
     + optional 1-tap Quote Card trigger.
  2. AndroidManifest.xml: <queries> block for Android 11-17 social app visibility.
  3. NativeReaderTools.kt: Bitmap.recycle() leak fix, cache pruning, dynamic quote sizing,
     real canonical URL caption, safe runCatching + Toast fallback.
  4. NativeNewsAudioManager.kt: Thread-safe session tokens (prevents stale callback races),
     retry on failed TTS init, ALL major Indian script locale detection, summary dedup.
  5. NewsTallyApp.kt: Eliminate duplicate ArticleScreen TTS (fixes literal "\\n\\n" &
     overlapping double audio), fix invisible white Play icon in Light Mode, safe val
     checks instead of answer!!/article!!, safe empty-locales guard, remove dead
     if (false) TOP STORY block, reactive unread notification dot, safe scrollToItem clamp.
  6. NativeNotificationStore.kt: Reactive unreadCountFlow for instant red-dot updates.
  7. NativeGlobalTranslator.kt: Synchronized disk-cache load off UI thread, protect
     NTquick/NTcric/NTLY tokens in sentences, early cache persistence.
  8. NativeOfflineAndHistoryStore.kt: Preserve canonical URLs, avoid JSON re-parse on
     every keystroke, full Export Library JSON with safe chooser launch, live streak refresh.
  9. NativeAlertPreferencesStore.kt: Wire followedStates into shouldDeliverNow + add
     configurable Quiet Hours preset chips.
 10. NativeVideoPlayer.kt: Error listener + retry UI, respect manual pause on ON_RESUME,
     prevent duplicate onWatchEnd events.
 11. NativeOnboardingOverlay.kt: Edge-to-edge statusBarsPadding + navigationBarsPadding,
     guard 0 selected topics, show "All 22 Languages" toggle.
 12. NativeDiscoveryScreens.kt: Safe distinctBy on Daybook editions LazyColumn key.
"""
from __future__ import annotations

import pathlib
import sys


SHARE_SHEET_KT = r"""package `in`.newstally.app.ui

import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.widget.Toast
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.ContentCopy
import androidx.compose.material.icons.filled.FormatQuote
import androidx.compose.material.icons.filled.MoreHoriz
import androidx.compose.material.icons.filled.Public
import androidx.compose.material.icons.filled.Share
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
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.scale
import androidx.compose.ui.graphics.drawscope.translate
import androidx.compose.ui.graphics.luminance
import androidx.compose.ui.graphics.vector.PathParser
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
    val packageNames: List<String> = emptyList(),
    val webFallback: ((title: String, text: String, url: String) -> String)? = null,
)

private val SOCIAL_TARGETS = listOf(
    SocialTarget(
        id = "whatsapp",
        label = "WhatsApp",
        packageNames = listOf("com.whatsapp", "com.whatsapp.w4b"),
        webFallback = { _, text, _ -> "https://wa.me/?text=" + Uri.encode(text) },
    ),
    SocialTarget(
        id = "x",
        label = "X",
        packageNames = listOf("com.twitter.android"),
        webFallback = { title, _, url -> "https://twitter.com/intent/tweet?text=" + Uri.encode(title) + "&url=" + Uri.encode(url) },
    ),
    SocialTarget(
        id = "telegram",
        label = "Telegram",
        packageNames = listOf("org.telegram.messenger", "org.telegram.plus"),
        webFallback = { title, _, url -> "https://t.me/share/url?url=" + Uri.encode(url) + "&text=" + Uri.encode(title) },
    ),
    SocialTarget(
        id = "facebook",
        label = "Facebook",
        packageNames = listOf("com.facebook.katana", "com.facebook.lite"),
        webFallback = { _, _, url -> "https://www.facebook.com/sharer/sharer.php?u=" + Uri.encode(url) },
    ),
    SocialTarget(
        id = "instagram",
        label = "Instagram",
        packageNames = listOf("com.instagram.android"),
    ),
    SocialTarget(
        id = "linkedin",
        label = "LinkedIn",
        packageNames = listOf("com.linkedin.android"),
        webFallback = { _, _, url -> "https://www.linkedin.com/sharing/share-offsite/?url=" + Uri.encode(url) },
    ),
    SocialTarget(
        id = "threads",
        label = "Threads",
        packageNames = listOf("com.instagram.barcelona"),
        webFallback = { _, text, _ -> "https://www.threads.net/intent/post?text=" + Uri.encode(text) },
    ),
    SocialTarget(
        id = "sms",
        label = "Messages",
    ),
    SocialTarget(
        id = "email",
        label = "Gmail",
        packageNames = listOf("com.google.android.gm"),
    ),
    SocialTarget(
        id = "more",
        label = "More",
    ),
)

// Official 24x24 viewport brand logo paths
private val WHATSAPP_PATH =
    "M17.47 14.38c-.3-.15-1.76-.87-2.03-.97-.27-.1-.47-.15-.67.15-.2.3-.77.97-.94 1.16-.17.2-.35.22-.64.07-.3-.15-1.26-.46-2.39-1.48-.88-.79-1.48-1.76-1.65-2.06-.17-.3-.02-.46.13-.6.13-.13.3-.35.45-.52.15-.17.2-.3.3-.5.1-.2.05-.37-.02-.52-.08-.15-.67-1.61-.92-2.21-.24-.58-.49-.5-.67-.51-.17-.01-.37-.01-.57-.01-.2 0-.52.07-.79.37-.27.3-1.04 1.02-1.04 2.48 0 1.46 1.07 2.88 1.21 3.07.15.2 2.1 3.2 5.08 4.49.71.3 1.26.49 1.69.62.71.23 1.36.2 1.87.12.57-.09 1.76-.72 2.01-1.41.25-.7.25-1.29.17-1.41-.07-.13-.27-.2-.57-.35m-5.42 7.4h-.01a9.87 9.87 0 0 1-5.03-1.38l-.36-.21-3.74.98 1-3.65-.24-.37A9.86 9.86 0 0 1 2.16 11.9C2.16 6.45 6.6 2 12.06 2c2.64 0 5.13 1.03 7 2.9a9.83 9.83 0 0 1 2.89 7c0 5.45-4.44 9.88-9.9 9.88m8.41-18.3A11.82 11.82 0 0 0 12.05 0C5.5 0 .16 5.34.16 11.89c0 2.1.55 4.14 1.59 5.95L.06 24l6.3-1.65a11.88 11.88 0 0 0 5.68 1.45h.01c6.55 0 11.89-5.34 11.89-11.89 0-3.18-1.24-6.16-3.48-8.41"

private val X_PATH =
    "M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"

private val TELEGRAM_PATH =
    "M20.665 3.717l-17.73 6.837c-1.21.486-1.203 1.161-.222 1.462l4.552 1.42 10.532-6.645c.498-.303.953-.14.579.192l-8.533 7.701h-.002l.002.001-.314 4.692c.46 0 .663-.211.921-.46l2.211-2.15 4.599 3.397c.848.467 1.457.227 1.668-.785l3.019-14.228c.309-1.239-.473-1.8-1.282-1.434z"

private val FACEBOOK_PATH =
    "M15.12 5.32H17V2.14A26.11 26.11 0 0 0 14.26 2c-2.72 0-4.58 1.66-4.58 4.7v2.62H6.61v3.56h3.07V22h3.68v-9.12h3.06l.46-3.56h-3.52V6.65c0-1.05.29-1.73 1.76-1.73z"

private val LINKEDIN_PATH =
    "M6.94 8.5H3.56V19.5H6.94V8.5ZM5.25 3.5C4.14 3.5 3.25 4.39 3.25 5.5C3.25 6.6 4.14 7.5 5.25 7.5C6.35 7.5 7.25 6.6 7.25 5.5C7.25 4.39 6.35 3.5 5.25 3.5ZM20.44 13.02C20.44 9.88 18.76 8.22 16.16 8.22C14.37 8.22 13.48 9.2 13.02 9.93V8.5H9.65C9.7 9.48 9.65 19.5 9.65 19.5H13.02V13.36C13.02 13.02 13.05 12.69 13.15 12.45C13.42 11.78 14.03 11.09 15.07 11.09C16.41 11.09 17.06 12.11 17.06 13.6V19.5H20.44V13.02Z"

private val THREADS_PATH =
    "M12.186 24h-.007c-3.581-.024-6.334-1.205-8.184-3.509C2.35 18.44 1.5 15.586 1.472 12.01v-.017c.03-3.579.879-6.43 2.525-8.482C5.845 1.205 8.6.024 12.18 0h.014c2.746.02 5.043.725 6.826 2.098 1.677 1.29 2.858 3.13 3.509 5.467l-2.04.569c-1.104-3.96-3.898-5.984-8.304-6.015-2.91.022-5.11.936-6.54 2.717C4.307 6.504 3.616 8.914 3.589 12c.027 3.086.718 5.496 2.057 7.164 1.43 1.783 3.631 2.698 6.54 2.717 2.623-.02 4.358-.631 5.8-2.045 1.647-1.613 1.618-3.593 1.09-4.798-.31-.71-.873-1.3-1.634-1.75-.192 1.352-.622 2.446-1.284 3.272-.886 1.102-2.14 1.704-3.73 1.79-1.202.065-2.361-.218-3.259-.801-1.063-.689-1.685-1.74-1.752-2.964-.065-1.19.408-2.285 1.33-3.082.88-.76 2.119-1.207 3.583-1.291a13.853 13.853 0 0 1 3.02.142c-.126-.742-.375-1.332-.75-1.757-.513-.586-1.308-.883-2.359-.89h-.029c-.844 0-1.992.232-2.721 1.32L7.734 7.847c.98-1.454 2.568-2.256 4.478-2.256h.044c3.194.02 5.097 1.975 5.287 5.388.108.046.216.094.321.142 1.49.7 2.58 1.761 3.154 3.07.797 1.82.871 4.79-1.548 7.158-1.85 1.81-4.094 2.628-7.277 2.65Zm1.003-11.69c-.242 0-.487.007-.739.021-1.836.103-2.98.946-2.916 2.143.067 1.256 1.452 1.839 2.784 1.767 1.224-.065 2.818-.543 3.086-3.71a10.5 10.5 0 0 0-2.215-.221z"

private val MESSAGES_PATH =
    "M20 2H4c-1.1 0-2 .9-2 2v18l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2zM7 9h10v2H7V9zm6 5H7v-2h6v2zm4-6H7V6h10v2z"

private fun parseBrandPath(data: String): Path =
    runCatching { PathParser().parsePathString(data).toPath() }.getOrDefault(Path())

@Composable
private fun RealSocialLogoBadge(targetId: String, isDark: Boolean) {
    when (targetId) {
        "whatsapp" -> {
            val path = remember { parseBrandPath(WHATSAPP_PATH) }
            Box(
                modifier = Modifier.size(48.dp).clip(CircleShape).background(Color(0xFF25D366)),
                contentAlignment = Alignment.Center,
            ) {
                Canvas(Modifier.size(25.dp)) {
                    val s = size.minDimension / 24f
                    scale(scaleX = s, scaleY = s, pivot = Offset.Zero) {
                        drawPath(path, color = Color.White)
                    }
                }
            }
        }
        "x" -> {
            val path = remember { parseBrandPath(X_PATH) }
            Box(
                modifier = Modifier
                    .size(48.dp)
                    .clip(CircleShape)
                    .background(Color(0xFF000000))
                    .border(if (isDark) 1.dp else 0.dp, if (isDark) Color(0xFF3A3A3D) else Color.Transparent, CircleShape),
                contentAlignment = Alignment.Center,
            ) {
                Canvas(Modifier.size(22.dp)) {
                    val s = size.minDimension / 24f
                    scale(scaleX = s, scaleY = s, pivot = Offset.Zero) {
                        drawPath(path, color = Color.White)
                    }
                }
            }
        }
        "telegram" -> {
            val path = remember { parseBrandPath(TELEGRAM_PATH) }
            Box(
                modifier = Modifier
                    .size(48.dp)
                    .clip(CircleShape)
                    .background(
                        Brush.verticalGradient(
                            colors = listOf(Color(0xFF37AEE2), Color(0xFF1E96C8)),
                        ),
                    ),
                contentAlignment = Alignment.Center,
            ) {
                Canvas(Modifier.size(24.dp)) {
                    val s = size.minDimension / 24f
                    translate(left = -1.2f * s, top = 0.2f * s) {
                        scale(scaleX = s, scaleY = s, pivot = Offset.Zero) {
                            drawPath(path, color = Color.White)
                        }
                    }
                }
            }
        }
        "facebook" -> {
            val path = remember { parseBrandPath(FACEBOOK_PATH) }
            Box(
                modifier = Modifier.size(48.dp).clip(CircleShape).background(Color(0xFF1877F2)),
                contentAlignment = Alignment.Center,
            ) {
                Canvas(Modifier.size(26.dp)) {
                    val s = size.minDimension / 24f
                    scale(scaleX = s, scaleY = s, pivot = Offset.Zero) {
                        drawPath(path, color = Color.White)
                    }
                }
            }
        }
        "instagram" -> {
            val igBrush = remember {
                Brush.linearGradient(
                    colors = listOf(
                        Color(0xFF4F5BD5),
                        Color(0xFF962FBF),
                        Color(0xFFD62976),
                        Color(0xFFFA7E1E),
                        Color(0xFFFEDA75),
                    ),
                    start = Offset(0f, 0f),
                    end = Offset(140f, 140f),
                )
            }
            Box(
                modifier = Modifier.size(48.dp).clip(CircleShape).background(igBrush),
                contentAlignment = Alignment.Center,
            ) {
                Canvas(Modifier.size(24.dp)) {
                    val stroke = Stroke(width = size.minDimension * 0.095f, cap = StrokeCap.Round, join = StrokeJoin.Round)
                    val inset = size.minDimension * 0.1f
                    val boxSize = size.minDimension - inset * 2f
                    drawRoundRect(
                        color = Color.White,
                        topLeft = Offset(inset, inset),
                        size = Size(boxSize, boxSize),
                        cornerRadius = CornerRadius(boxSize * 0.28f, boxSize * 0.28f),
                        style = stroke,
                    )
                    drawCircle(
                        color = Color.White,
                        radius = boxSize * 0.24f,
                        center = Offset(size.width / 2f, size.height / 2f),
                        style = stroke,
                    )
                    drawCircle(
                        color = Color.White,
                        radius = size.minDimension * 0.055f,
                        center = Offset(size.width * 0.72f, size.height * 0.28f),
                    )
                }
            }
        }
        "linkedin" -> {
            val path = remember { parseBrandPath(LINKEDIN_PATH) }
            Box(
                modifier = Modifier.size(48.dp).clip(CircleShape).background(Color(0xFF0A66C2)),
                contentAlignment = Alignment.Center,
            ) {
                Canvas(Modifier.size(23.dp)) {
                    val s = size.minDimension / 24f
                    scale(scaleX = s, scaleY = s, pivot = Offset.Zero) {
                        drawPath(path, color = Color.White)
                    }
                }
            }
        }
        "threads" -> {
            val path = remember { parseBrandPath(THREADS_PATH) }
            Box(
                modifier = Modifier
                    .size(48.dp)
                    .clip(CircleShape)
                    .background(Color(0xFF000000))
                    .border(if (isDark) 1.dp else 0.dp, if (isDark) Color(0xFF3A3A3D) else Color.Transparent, CircleShape),
                contentAlignment = Alignment.Center,
            ) {
                Canvas(Modifier.size(23.dp)) {
                    val s = size.minDimension / 24f
                    scale(scaleX = s, scaleY = s, pivot = Offset.Zero) {
                        drawPath(path, color = Color.White)
                    }
                }
            }
        }
        "sms" -> {
            val path = remember { parseBrandPath(MESSAGES_PATH) }
            Box(
                modifier = Modifier.size(48.dp).clip(CircleShape).background(Color(0xFF1A73E8)),
                contentAlignment = Alignment.Center,
            ) {
                Canvas(Modifier.size(23.dp)) {
                    val s = size.minDimension / 24f
                    scale(scaleX = s, scaleY = s, pivot = Offset.Zero) {
                        drawPath(path, color = Color.White)
                    }
                }
            }
        }
        "email" -> {
            // Official 4-color Gmail M logo inside crisp white circle
            Box(
                modifier = Modifier
                    .size(48.dp)
                    .clip(CircleShape)
                    .background(Color.White)
                    .border(1.dp, if (isDark) Color(0xFF3F3F46) else Color(0xFFE2E8F0), CircleShape),
                contentAlignment = Alignment.Center,
            ) {
                Canvas(Modifier.size(25.dp)) {
                    val w = size.width
                    val h = size.height
                    val leftX = w * 0.12f
                    val rightX = w * 0.88f
                    val topY = h * 0.24f
                    val botY = h * 0.78f
                    val strokeW = w * 0.16f
                    val midX = w * 0.50f
                    val midY = h * 0.56f
                    // Blue left vertical stem
                    drawLine(Color(0xFF4285F4), Offset(leftX, topY + h * 0.08f), Offset(leftX, botY), strokeWidth = strokeW, cap = StrokeCap.Butt)
                    // Green right vertical stem
                    drawLine(Color(0xFF34A853), Offset(rightX, topY + h * 0.08f), Offset(rightX, botY), strokeWidth = strokeW, cap = StrokeCap.Butt)
                    // Red V stroke
                    val vPath = Path().apply {
                        moveTo(leftX, topY + h * 0.06f)
                        lineTo(midX, midY)
                        lineTo(rightX, topY + h * 0.06f)
                    }
                    drawPath(vPath, Color(0xFFEA4335), style = Stroke(width = strokeW * 0.92f, cap = StrokeCap.Round, join = StrokeJoin.Round))
                    // Yellow top-right accent corner
                    drawLine(Color(0xFFFBBC04), Offset(rightX - strokeW * 0.22f, topY + h * 0.08f), Offset(rightX, topY + h * 0.08f), strokeWidth = strokeW * 0.95f, cap = StrokeCap.Round)
                }
            }
        }
        else -> {
            Box(
                modifier = Modifier.size(48.dp).clip(CircleShape).background(Color(0xFF1769E0)),
                contentAlignment = Alignment.Center,
            ) {
                Icon(Icons.Default.MoreHoriz, contentDescription = "More share options", tint = Color.White, modifier = Modifier.size(24.dp))
            }
        }
    }
}

private fun resolvedShareUrl(article: NewsArticle): String {
    val candidate = article.canonicalUrl ?: article.url
    if (!candidate.isNullOrBlank() && candidate.startsWith("https://", ignoreCase = true)) {
        return candidate
    }
    val prefix = if (article.isLiveNews) "https://newstally.in/live-news/" else "https://newstally.in/news/"
    return prefix + Uri.encode(article.id)
}

private fun copyToClipboard(context: Context, label: String, text: String): Boolean =
    runCatching {
        val clipboard = context.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
        clipboard.setPrimaryClip(ClipData.newPlainText(label, text))
    }.isSuccess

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
            val gmailIntent = Intent(Intent.ACTION_SEND).apply {
                type = "message/rfc822"
                putExtra(Intent.EXTRA_SUBJECT, title)
                putExtra(Intent.EXTRA_TEXT, shareText)
                setPackage("com.google.android.gm")
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            if (runCatching { context.startActivity(gmailIntent) }.isSuccess) return
            val mailto = Intent(Intent.ACTION_SENDTO, Uri.parse("mailto:")).apply {
                putExtra(Intent.EXTRA_SUBJECT, title)
                putExtra(Intent.EXTRA_TEXT, shareText)
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            if (runCatching { context.startActivity(mailto) }.isFailure) {
                launchSystemChooser(context, title, shareText)
            }
        }
        "more" -> launchSystemChooser(context, title, shareText)
        else -> {
            if (target.id == "instagram") {
                copyToClipboard(context, "NewsTally story", shareText)
                Toast.makeText(context, "Copied — paste caption or link in Instagram.", Toast.LENGTH_SHORT).show()
            }
            for (pkg in target.packageNames) {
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
    onQuoteCard: (() -> Unit)? = null,
) {
    val sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true)
    val isDark = MaterialTheme.colorScheme.background.luminance() < 0.5f
    val shareUrl = remember(article.id, article.canonicalUrl, article.url, article.isLiveNews) { resolvedShareUrl(article) }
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
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Box(
                    Modifier.size(34.dp).clip(CircleShape).background(MaterialTheme.colorScheme.primaryContainer),
                    contentAlignment = Alignment.Center,
                ) {
                    Icon(Icons.Default.Share, contentDescription = null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(18.dp))
                }
                NTText("Share story", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.ExtraBold, modifier = Modifier.weight(1f))
                if (onQuoteCard != null) {
                    Surface(
                        onClick = { onDismiss(); onQuoteCard() },
                        shape = CircleShape,
                        color = MaterialTheme.colorScheme.surfaceVariant,
                    ) {
                        Row(
                            Modifier.padding(horizontal = 10.dp, vertical = 7.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(4.dp),
                        ) {
                            Icon(Icons.Default.FormatQuote, contentDescription = null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(14.dp))
                            NTText("Card", fontSize = 11.sp, fontWeight = FontWeight.Bold)
                        }
                    }
                }
                Surface(
                    onClick = {
                        if (copyToClipboard(context, "NewsTally link", shareUrl)) {
                            copied = true
                            onShared()
                            Toast.makeText(context, "Link copied", Toast.LENGTH_SHORT).show()
                        } else {
                            Toast.makeText(context, "Unable to copy link", Toast.LENGTH_SHORT).show()
                        }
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
                            color = newsCategoryColor(article.category, isDark),
                            fontSize = 10.sp,
                            fontWeight = FontWeight.ExtraBold,
                        )
                        NTText(
                            article.title,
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
                            RealSocialLogoBadge(targetId = target.id, isDark = isDark)
                            NTText(
                                target.label,
                                translate = false,
                                fontSize = 11.sp,
                                fontWeight = FontWeight.Medium,
                                color = MaterialTheme.colorScheme.onSurface,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis,
                                textAlign = TextAlign.Center,
                            )
                        }
                    }
                }
            }
        }
    }
}
"""


def replace_once(path: pathlib.Path, old: str, new: str, label: str) -> None:
    src = path.read_text(encoding="utf-8")
    if new in src:
        print(f"[v42] skip (already patched): {label}")
        return
    c = src.count(old)
    if c != 1:
        raise RuntimeError(f"[v42] {label}: expected 1 anchor in {path.name}, found {c}")
    path.write_text(src.replace(old, new, 1), encoding="utf-8")
    print(f"[v42] patched: {label}")


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: apply_android_v42.py <newstallyv1_dir>", file=sys.stderr)
        return 2
    root = pathlib.Path(sys.argv[1]).resolve()
    app_main = root / "native-android/app/src/main"
    java = app_main / "java/in/newstally/app"

    # 1) Real social brand logos in NativeShareSheet.kt
    (java / "ui/NativeShareSheet.kt").write_text(SHARE_SHEET_KT, encoding="utf-8")
    print("[v42] wrote NativeShareSheet.kt with real official brand logos")

    # 2) AndroidManifest.xml <queries> for Android 11-17 social app visibility
    manifest = app_main / "AndroidManifest.xml"
    m_src = manifest.read_text(encoding="utf-8")
    if "<queries>" not in m_src:
        queries_block = """    <queries>
        <package android:name="com.whatsapp" />
        <package android:name="com.whatsapp.w4b" />
        <package android:name="com.twitter.android" />
        <package android:name="org.telegram.messenger" />
        <package android:name="org.telegram.plus" />
        <package android:name="com.facebook.katana" />
        <package android:name="com.facebook.lite" />
        <package android:name="com.instagram.android" />
        <package android:name="com.linkedin.android" />
        <package android:name="com.instagram.barcelona" />
        <package android:name="com.google.android.gm" />
        <intent>
            <action android:name="android.intent.action.SEND" />
            <data android:mimeType="text/plain" />
        </intent>
    </queries>
    <application"""
        replace_once(manifest, "    <application", queries_block, "AndroidManifest social share queries")

    # 3) NativeReaderTools.kt: recycle bitmap, prune cache, dynamic quote font size, real URL, safe Toast
    reader = java / "ui/NativeReaderTools.kt"
    replace_once(
        reader,
        """import android.text.TextPaint""",
        """import android.net.Uri
import android.text.TextPaint
import android.widget.Toast""",
        "NativeReaderTools imports",
    )
    replace_once(
        reader,
        """    val bitmap = Bitmap.createBitmap(size, size, Bitmap.Config.ARGB_8888)
    val canvas = Canvas(bitmap)""",
        """    val bitmap = Bitmap.createBitmap(size, size, Bitmap.Config.ARGB_8888)
    try {
    val canvas = Canvas(bitmap)""",
        "NativeReaderTools bitmap try start",
    )
    replace_once(
        reader,
        """    val quotePaint = TextPaint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.WHITE
        textSize = if (quoteText.length > 160) 44f else 54f
        typeface = Typeface.create(Typeface.SERIF, Typeface.BOLD)
    }""",
        """    val quotePaint = TextPaint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.WHITE
        textSize = when {
            quoteText.length > 180 -> 38f
            quoteText.length > 120 -> 44f
            else -> 52f
        }
        typeface = Typeface.create(Typeface.SERIF, Typeface.BOLD)
    }""",
        "NativeReaderTools dynamic quote font size",
    )
    replace_once(
        reader,
        """    // Save PNG & share via FileProvider
    val dir = File(context.cacheDir, "quote_cards").apply { mkdirs() }
    val outFile = File(dir, "newstally-quote-${System.currentTimeMillis()}.png")
    FileOutputStream(outFile).use { fos -> bitmap.compress(Bitmap.CompressFormat.PNG, 95, fos) }
    val uri = FileProvider.getUriForFile(context, "${context.packageName}.fileprovider", outFile)
    val shareIntent = Intent(Intent.ACTION_SEND).apply {
        type = "image/png"
        putExtra(Intent.EXTRA_STREAM, uri)
        putExtra(Intent.EXTRA_TEXT, "${article.title}\\nRead more on NewsTally: https://newstally.in")
        addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
    }
    context.startActivity(Intent.createChooser(shareIntent, "Share NewsTally Quote Card").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
}""",
        """    // Save PNG & prune older quote cards to cap cache growth
    val dir = File(context.cacheDir, "quote_cards").apply { mkdirs() }
    dir.listFiles()?.sortedByDescending { it.lastModified() }?.drop(4)?.forEach { runCatching { it.delete() } }
    val outFile = File(dir, "newstally-quote-${System.currentTimeMillis()}.png")
    FileOutputStream(outFile).use { fos -> bitmap.compress(Bitmap.CompressFormat.PNG, 95, fos) }
    val uri = FileProvider.getUriForFile(context, "${context.packageName}.fileprovider", outFile)
    val canonical = article.canonicalUrl?.takeIf { it.startsWith("https://", true) }
        ?: article.url?.takeIf { it.startsWith("https://", true) }
        ?: ((if (article.isLiveNews) "https://newstally.in/live-news/" else "https://newstally.in/news/") + Uri.encode(article.id))
    val shareIntent = Intent(Intent.ACTION_SEND).apply {
        type = "image/png"
        putExtra(Intent.EXTRA_STREAM, uri)
        putExtra(Intent.EXTRA_TEXT, "${article.title}\\nRead more on NewsTally: $canonical")
        addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
    }
    runCatching {
        context.startActivity(Intent.createChooser(shareIntent, "Share NewsTally Quote Card").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
    }.onFailure {
        Toast.makeText(context, "Could not share quote card.", Toast.LENGTH_SHORT).show()
    }
    } catch (_: Throwable) {
        Toast.makeText(context, "Could not create quote card.", Toast.LENGTH_SHORT).show()
    } finally {
        runCatching { if (!bitmap.isRecycled) bitmap.recycle() }
    }
}""",
        "NativeReaderTools recycle + prune + canonical URL",
    )

    # 4) NativeNewsAudioManager.kt: session token, init retry, multi-script Indian locales, summary dedup
    audio = java / "audio/NativeNewsAudioManager.kt"
    replace_once(
        audio,
        """    private var tts: TextToSpeech? = null
    private var ready = false
    private var queue: List<NewsArticle> = emptyList()
    private var currentIndex = 0
    private var pendingSpeak = false""",
        """    @Volatile private var tts: TextToSpeech? = null
    @Volatile private var ready = false
    @Volatile private var initializing = false
    @Volatile private var queue: List<NewsArticle> = emptyList()
    @Volatile private var currentIndex = 0
    @Volatile private var pendingSpeak = false
    @Volatile private var sessionToken = 0L""",
        "NativeNewsAudioManager volatile session fields",
    )
    replace_once(
        audio,
        """        if (tts == null) {
            tts = TextToSpeech(appCtx) { status ->
                ready = status == TextToSpeech.SUCCESS
                if (ready) {
                    tts?.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                        override fun onStart(utteranceId: String?) = Unit
                        override fun onDone(utteranceId: String?) {
                            if (utteranceId == "nt_item_" + currentIndex) {
                                if (currentIndex + 1 < queue.size) {
                                    currentIndex += 1
                                    speakCurrent()
                                } else {
                                    _state.value = _state.value.copy(playing = false, subtitle = "Briefing complete")
                                }
                            }
                        }
                        @Deprecated("Deprecated in Java")
                        override fun onError(utteranceId: String?) {
                            _state.value = _state.value.copy(playing = false, error = "Audio playback interrupted")
                        }
                    })
                    if (pendingSpeak) {
                        pendingSpeak = false
                        speakCurrent()
                    }
                } else {
                    _state.value = _state.value.copy(playing = false, error = "Speech engine unavailable on this device")
                }
            }
        }""",
        """        if (initializing) return
        if (tts != null && !ready) {
            runCatching { tts?.shutdown() }
            tts = null
        }
        if (tts == null) {
            initializing = true
            tts = TextToSpeech(appCtx) { status ->
                initializing = false
                ready = status == TextToSpeech.SUCCESS
                if (ready) {
                    tts?.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                        override fun onStart(utteranceId: String?) = Unit
                        override fun onDone(utteranceId: String?) {
                            val expected = "nt_${sessionToken}_$currentIndex"
                            if (utteranceId == expected) {
                                val nextQueue = queue
                                if (currentIndex + 1 < nextQueue.size) {
                                    currentIndex += 1
                                    speakCurrent()
                                } else {
                                    _state.value = _state.value.copy(playing = false, subtitle = "Briefing complete")
                                }
                            }
                        }
                        @Deprecated("Deprecated in Java")
                        override fun onError(utteranceId: String?) {
                            val expected = "nt_${sessionToken}_$currentIndex"
                            if (utteranceId == expected) {
                                _state.value = _state.value.copy(playing = false, error = "Audio playback interrupted")
                            }
                        }
                    })
                    if (pendingSpeak) {
                        pendingSpeak = false
                        speakCurrent()
                    }
                } else {
                    runCatching { tts?.shutdown() }
                    tts = null
                    _state.value = _state.value.copy(playing = false, error = "Speech engine unavailable on this device")
                }
            }
        }""",
        "NativeNewsAudioManager init retry + session check",
    )
    replace_once(
        audio,
        """    private fun pickLocaleForText(text: String): Locale {
        val hasDevanagari = text.any { it in '\\u0900'..'\\u097F' }
        return if (hasDevanagari) Locale("hi", "IN") else Locale("en", "IN")
    }""",
        """    private fun pickLocaleForText(text: String): Locale = when {
        text.any { it in '\\u0900'..'\\u097F' } -> Locale("hi", "IN")
        text.any { it in '\\u0980'..'\\u09FF' } -> Locale("bn", "IN")
        text.any { it in '\\u0A00'..'\\u0A7F' } -> Locale("pa", "IN")
        text.any { it in '\\u0A80'..'\\u0AFF' } -> Locale("gu", "IN")
        text.any { it in '\\u0B00'..'\\u0B7F' } -> Locale("or", "IN")
        text.any { it in '\\u0B80'..'\\u0BFF' } -> Locale("ta", "IN")
        text.any { it in '\\u0C00'..'\\u0C7F' } -> Locale("te", "IN")
        text.any { it in '\\u0C80'..'\\u0CFF' } -> Locale("kn", "IN")
        text.any { it in '\\u0D00'..'\\u0D7F' } -> Locale("ml", "IN")
        text.any { it in '\\u0600'..'\\u06FF' } -> Locale("ur", "IN")
        else -> Locale("en", "IN")
    }""",
        "NativeNewsAudioManager multi-script Indian locales",
    )
    replace_once(
        audio,
        """        val spoken = cleanText(
            item.title + ". " + item.summary + ". " + item.body.ifBlank { item.description }
        ).take(3800)""",
        """        val bodyPart = item.body.ifBlank { item.description }.trim()
        val summaryPart = item.summary.trim()
        val parts = buildList {
            if (item.title.isNotBlank()) add(item.title.trim())
            if (summaryPart.isNotBlank() && !summaryPart.equals(item.title.trim(), true)) add(summaryPart)
            if (bodyPart.isNotBlank() && !bodyPart.equals(summaryPart, true)) {
                val dedupBody = if (summaryPart.isNotBlank() && bodyPart.startsWith(summaryPart)) bodyPart.removePrefix(summaryPart).trim() else bodyPart
                if (dedupBody.isNotBlank()) add(dedupBody)
            }
        }
        val spoken = cleanText(parts.joinToString(". ")).take(3800)""",
        "NativeNewsAudioManager speech deduplication",
    )
    replace_once(
        audio,
        """        runCatching { engine.speak(spoken, TextToSpeech.QUEUE_FLUSH, null, "nt_item_" + currentIndex) }""",
        """        val token = sessionToken
        val idx = currentIndex
        runCatching { engine.speak(spoken, TextToSpeech.QUEUE_FLUSH, null, "nt_${token}_$idx") }""",
        "NativeNewsAudioManager utterance session token",
    )
    replace_once(
        audio,
        """    fun playArticle(context: Context, article: NewsArticle) {
        queue = listOf(article)""",
        """    fun playArticle(context: Context, article: NewsArticle) {
        sessionToken += 1L
        queue = listOf(article)""",
        "NativeNewsAudioManager playArticle session bump",
    )
    replace_once(
        audio,
        """    fun playBriefingQueue(context: Context, articles: List<NewsArticle>) {
        val filtered = articles.filter { it.title.isNotBlank() }.distinctBy { it.id }.take(12)
        if (filtered.isEmpty()) return
        queue = filtered""",
        """    fun playBriefingQueue(context: Context, articles: List<NewsArticle>) {
        val filtered = articles.filter { it.title.isNotBlank() }.distinctBy { it.id }.take(12)
        if (filtered.isEmpty()) return
        sessionToken += 1L
        queue = filtered""",
        "NativeNewsAudioManager briefing session bump",
    )
    replace_once(
        audio,
        """    fun stop() {
        pendingSpeak = false
        runCatching { tts?.stop() }""",
        """    fun stop() {
        sessionToken += 1L
        pendingSpeak = false
        runCatching { tts?.stop() }""",
        "NativeNewsAudioManager stop session bump",
    )

    # 5) NativeNotificationStore.kt: reactive unreadCountFlow
    notif_store = java / "notifications/NativeNotificationStore.kt"
    replace_once(
        notif_store,
        """import android.content.Context
import org.json.JSONArray
import org.json.JSONObject""",
        """import android.content.Context
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import org.json.JSONArray
import org.json.JSONObject""",
        "NativeNotificationStore StateFlow imports",
    )
    replace_once(
        notif_store,
        """    private const val MAX_ITEMS = 100

    @Synchronized""",
        """    private const val MAX_ITEMS = 100
    private val _unreadCount = MutableStateFlow(0)
    val unreadCountFlow: StateFlow<Int> = _unreadCount.asStateFlow()

    fun refreshUnreadCount(context: Context): Int {
        val count = list(context).size.coerceAtMost(99)
        _unreadCount.value = count
        return count
    }

    @Synchronized""",
        "NativeNotificationStore unreadCountFlow",
    )
    replace_once(
        notif_store,
        """        preferences.edit().putString(KEY, saved.toString()).apply()
    }""",
        """        preferences.edit().putString(KEY, saved.toString()).apply()
        _unreadCount.value = items.size.coerceAtMost(99)
    }""",
        "NativeNotificationStore bump count on add",
    )
    replace_once(
        notif_store,
        """    fun clear(context: Context) {
        context.applicationContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .edit().remove(KEY).apply()
    }""",
        """    fun clear(context: Context) {
        context.applicationContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .edit().remove(KEY).apply()
        _unreadCount.value = 0
    }""",
        "NativeNotificationStore reset count on clear",
    )

    # 6) NativeGlobalTranslator.kt: synchronized disk load off UI thread, protect NTquick/NTcric/NTLY, early persist
    gt = java / "language/NativeGlobalTranslator.kt"
    replace_once(
        gt,
        """    private fun protectBrandTokens(input: String): Pair<String, Boolean> {
        val hasBrand = input.contains("NewsTally", ignoreCase = true)
        val out = if (hasBrand) input.replace(Regex("NewsTally", RegexOption.IGNORE_CASE), "[[NTBRAND]]") else input
        return out to hasBrand
    }

    private fun restoreBrandTokens(output: String, hadBrand: Boolean): String =
        if (hadBrand) output.replace(Regex("\\\\[\\\\[\\\\s*NTBRAND\\\\s*\\\\]\\\\]", RegexOption.IGNORE_CASE), "NewsTally") else output""",
        """    private fun protectBrandTokens(input: String): Pair<String, Boolean> {
        var out = input
        var found = false
        for ((token, marker) in listOf(
            "NewsTally" to "[[NTBRAND0]]",
            "NTquick" to "[[NTBRAND1]]",
            "NTcric" to "[[NTBRAND2]]",
            "NTLY" to "[[NTBRAND3]]",
        )) {
            if (out.contains(token, ignoreCase = true)) {
                out = out.replace(Regex(Regex.escape(token), RegexOption.IGNORE_CASE), marker)
                found = true
            }
        }
        return out to found
    }

    private fun restoreBrandTokens(output: String, hadBrand: Boolean): String {
        if (!hadBrand) return output
        var out = output
        for ((markerIdx, token) in listOf("0" to "NewsTally", "1" to "NTquick", "2" to "NTcric", "3" to "NTLY")) {
            out = out.replace(Regex("\\\\[\\\\[\\\\s*NTBRAND" + markerIdx + "\\\\s*\\\\]\\\\]", RegexOption.IGNORE_CASE), token)
        }
        return out
    }""",
        "NativeGlobalTranslator protect all NT brand tokens",
    )
    replace_once(
        gt,
        """    private fun langMap(context: Context?, tl: String): ConcurrentHashMap<String, String> {
        val map = memoryCache.getOrPut(tl) { ConcurrentHashMap() }
        if (context != null && loadedLangs.add(tl)) {
            runCatching {
                val raw = context.applicationContext
                    .getSharedPreferences(PREFS_PREFIX + tl, Context.MODE_PRIVATE)
                    .getString("map", null)
                if (!raw.isNullOrBlank()) {
                    val obj = JSONObject(raw)
                    val keys = obj.keys()
                    while (keys.hasNext()) {
                        val k = keys.next()
                        val v = obj.optString(k)
                        if (v.isNotBlank()) map[k] = v
                    }
                }
            }
        }
        return map
    }""",
        """    private val loadLocks = ConcurrentHashMap<String, Any>()

    private fun langMap(context: Context?, tl: String, loadFromDisk: Boolean = true): ConcurrentHashMap<String, String> {
        val map = memoryCache.getOrPut(tl) { ConcurrentHashMap() }
        if (loadFromDisk && context != null && !loadedLangs.contains(tl)) {
            val lock = loadLocks.getOrPut(tl) { Any() }
            synchronized(lock) {
                if (!loadedLangs.contains(tl)) {
                    runCatching {
                        val raw = context.applicationContext
                            .getSharedPreferences(PREFS_PREFIX + tl, Context.MODE_PRIVATE)
                            .getString("map", null)
                        if (!raw.isNullOrBlank()) {
                            val obj = JSONObject(raw)
                            val keys = obj.keys()
                            while (keys.hasNext()) {
                                val k = keys.next()
                                val v = obj.optString(k)
                                if (v.isNotBlank()) map[k] = v
                            }
                        }
                    }
                    loadedLangs.add(tl)
                }
            }
        }
        return map
    }""",
        "NativeGlobalTranslator synchronized disk cache load",
    )
    replace_once(
        gt,
        """    fun getCached(context: Context?, text: String, languageCode: String): String? {
        val tl = normalizeTarget(languageCode)
        if (tl == "en" || shouldSkip(text)) return text
        return langMap(context, tl)[text.trim()]
    }""",
        """    fun getCached(context: Context?, text: String, languageCode: String): String? {
        val tl = normalizeTarget(languageCode)
        if (tl == "en" || shouldSkip(text)) return text
        return langMap(context, tl, loadFromDisk = false)[text.trim()]
    }""",
        "NativeGlobalTranslator avoid UI-thread disk JSON parse",
    )
    replace_once(
        gt,
        """        val map = langMap(context, tl)
        map[trimmed]?.let { return it }

        return withContext(Dispatchers.IO) {""",
        """        val memOnly = langMap(context, tl, loadFromDisk = false)
        memOnly[trimmed]?.let { return it }

        return withContext(Dispatchers.IO) {
            val map = langMap(context, tl, loadFromDisk = true)
            map[trimmed]?.let { return@withContext it }""",
        "NativeGlobalTranslator load disk cache on Dispatchers.IO",
    )
    replace_once(
        gt,
        """                    if (map.size % 6 == 0) persistMap(context, tl, map)""",
        """                    if (map.size <= 10 || map.size % 6 == 0) persistMap(context, tl, map)""",
        "NativeGlobalTranslator persist early translations",
    )

    # 7) NativeOfflineAndHistoryStore.kt: preserve canonical URLs, cache parsed pack list, safe Export JSON, live streak
    off = java / "data/NativeOfflineAndHistoryStore.kt"
    replace_once(
        off,
        """import android.content.Intent""",
        """import android.content.Intent
import android.widget.Toast""",
        "NativeOfflineAndHistoryStore Toast import",
    )
    replace_once(
        off,
        """                        .put("isLiveNews", art.isLiveNews)""",
        """                        .put("url", art.url ?: "")
                        .put("canonicalUrl", art.canonicalUrl ?: "")
                        .put("isLiveNews", art.isLiveNews)""",
        "NativeOfflineAndHistoryStore save canonicalUrl",
    )
    replace_once(
        off,
        """                isLiveNews = o.optBoolean("isLiveNews"),""",
        """                url = o.optString("url").takeIf { it.isNotBlank() },
                canonicalUrl = o.optString("canonicalUrl").takeIf { it.isNotBlank() },
                isLiveNews = o.optBoolean("isLiveNews"),""",
        "NativeOfflineAndHistoryStore restore canonicalUrl",
    )
    replace_once(
        off,
        """    val streak = remember { NativeOfflineAndHistoryStore.streakInfo(context) }
    var wifiOnly by remember { mutableStateOf(NativeOfflineAndHistoryStore.wifiOnly(context)) }
    var packTime by remember { mutableLongStateOf(NativeOfflineAndHistoryStore.packSavedAt(context)) }
    var packCount by remember { mutableIntStateOf(NativeOfflineAndHistoryStore.packCount(context)) }""",
        """    var wifiOnly by remember { mutableStateOf(NativeOfflineAndHistoryStore.wifiOnly(context)) }
    var packTime by remember { mutableLongStateOf(NativeOfflineAndHistoryStore.packSavedAt(context)) }
    var packCount by remember { mutableIntStateOf(NativeOfflineAndHistoryStore.packCount(context)) }
    val streak = remember(packTime, packCount) { NativeOfflineAndHistoryStore.streakInfo(context) }""",
        "NativeOfflineAndHistoryStore reactive streak",
    )
    replace_once(
        off,
        """                val hits = remember(searchQuery, packTime) {
                    val q = searchQuery.trim()
                    if (q.length < 2) emptyList()
                    else NativeOfflineAndHistoryStore.loadOfflinePack(context).filter {
                        it.title.contains(q, true) || it.summary.contains(q, true) || it.category.contains(q, true)
                    }.take(4)
                }""",
        """                val cachedPack = remember(packTime, packCount) { NativeOfflineAndHistoryStore.loadOfflinePack(context) }
                val hits = remember(searchQuery, cachedPack) {
                    val q = searchQuery.trim()
                    if (q.length < 2) emptyList()
                    else cachedPack.filter {
                        it.title.contains(q, true) || it.summary.contains(q, true) || it.category.contains(q, true)
                    }.take(4)
                }""",
        "NativeOfflineAndHistoryStore cache parsed pack for search",
    )
    replace_once(
        off,
        """                        list.forEach { arr.put(JSONObject().put("id", it.id).put("title", it.title).put("category", it.category)) }
                        arr.toString(2)
                    }.getOrDefault("[]")
                    val send = Intent(Intent.ACTION_SEND).apply {
                        type = "application/json"
                        putExtra(Intent.EXTRA_TEXT, exported)
                        addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    }
                    context.startActivity(Intent.createChooser(send, "Export NewsTally Library JSON").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))""",
        """                        list.forEach {
                            arr.put(
                                JSONObject()
                                    .put("id", it.id)
                                    .put("title", it.title)
                                    .put("summary", it.summary)
                                    .put("category", it.category)
                                    .put("url", it.canonicalUrl ?: it.url ?: "")
                                    .put("publishedAt", it.publishedAt)
                            )
                        }
                        arr.toString(2)
                    }.getOrDefault("[]")
                    val send = Intent(Intent.ACTION_SEND).apply {
                        type = "application/json"
                        putExtra(Intent.EXTRA_TEXT, exported)
                        addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    }
                    runCatching {
                        context.startActivity(Intent.createChooser(send, "Export NewsTally Library JSON").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                    }.onFailure {
                        Toast.makeText(context, "Could not export library JSON.", Toast.LENGTH_SHORT).show()
                    }""",
        "NativeOfflineAndHistoryStore full Export JSON + safe chooser",
    )

    # 8) NativeAlertPreferencesStore.kt: wire followedStates into shouldDeliverNow + Quiet Hours presets
    alert = java / "notifications/NativeAlertPreferencesStore.kt"
    replace_once(
        alert,
        """        val kw = keywords(ctx)
        val matchesKeyword = kw.any { title.contains(it, ignoreCase = true) || category.contains(it, ignoreCase = true) }

        if (quietEnabled(ctx) && !matchesKeyword) {""",
        """        val kw = keywords(ctx)
        val states = followedStates(ctx)
        val matchesKeyword = kw.any { title.contains(it, ignoreCase = true) || category.contains(it, ignoreCase = true) }
        val matchesState = states.any { st ->
            val needle = if (st.equals("UP", true)) "Uttar Pradesh" else st
            title.contains(st, ignoreCase = true) || title.contains(needle, ignoreCase = true) || category.contains(st, ignoreCase = true)
        }
        val priorityMatch = matchesKeyword || matchesState

        if (quietEnabled(ctx) && !priorityMatch) {""",
        "NativeAlertPreferencesStore wire followedStates into shouldDeliverNow",
    )
    replace_once(
        alert,
        """            "breaking" -> isBreaking || matchesKeyword
            "digest" -> {
                val hour = Calendar.getInstance().get(Calendar.HOUR_OF_DAY)
                (hour == 8 || hour == 21) || matchesKeyword
            }""",
        """            "breaking" -> isBreaking || priorityMatch
            "digest" -> {
                val hour = Calendar.getInstance().get(Calendar.HOUR_OF_DAY)
                (hour == 8 || hour == 21) || priorityMatch
            }""",
        "NativeAlertPreferencesStore priorityMatch in digest/breaking",
    )
    replace_once(
        alert,
        """                    onCheckedChange = { on ->
                        quietEnabled = on
                        NativeAlertPreferencesStore.setQuietHours(context, on, quietStart, quietEnd)
                    },
                )
            }
        }""",
        """                    onCheckedChange = { on ->
                        quietEnabled = on
                        NativeAlertPreferencesStore.setQuietHours(context, on, quietStart, quietEnd)
                    },
                )
            }
            if (quietEnabled) {
                FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    listOf(
                        Triple(22, 7, "10 PM – 7 AM"),
                        Triple(23, 6, "11 PM – 6 AM"),
                        Triple(21, 8, "9 PM – 8 AM"),
                    ).forEach { (s, e, label) ->
                        FilterChip(
                            selected = quietStart == s && quietEnd == e,
                            onClick = {
                                quietStart = s
                                quietEnd = e
                                NativeAlertPreferencesStore.setQuietHours(context, true, s, e)
                            },
                            label = { NTText(label, translate = false, fontSize = 11.sp) },
                        )
                    }
                }
            }
        }""",
        "NativeAlertPreferencesStore Quiet Hours preset chips",
    )

    # 9) NativeVideoPlayer.kt: error handling + retry, respect user pause, prevent double onWatchEnd
    video = java / "ui/NativeVideoPlayer.kt"
    replace_once(
        video,
        """    var durationMs by remember(exoPlayer) { mutableLongStateOf(0L) }""",
        """    var durationMs by remember(exoPlayer) { mutableLongStateOf(0L) }
    var playbackError by remember(exoPlayer) { mutableStateOf(false) }
    var userPaused by remember(exoPlayer) { mutableStateOf(false) }
    var watchReported by remember(exoPlayer) { mutableStateOf(false) }""",
        "NativeVideoPlayer state flags",
    )
    replace_once(
        video,
        """            override fun onPlaybackStateChanged(playbackState: Int) {
                durationMs = exoPlayer.duration.takeIf { it > 0L } ?: 0L
                if (playbackState == Player.STATE_ENDED) {
                    latestOnWatchEnd(exoPlayer.currentPosition, durationMs, true)
                }
            }
        }
        exoPlayer.addListener(listener)
        onDispose {
            val finalDuration = exoPlayer.duration.takeIf { it > 0L } ?: durationMs
            if (exoPlayer.currentPosition > 0L) {
                latestOnWatchEnd(exoPlayer.currentPosition, finalDuration, exoPlayer.playbackState == Player.STATE_ENDED)
            }
            exoPlayer.removeListener(listener)
            exoPlayer.release()
        }""",
        """            override fun onPlayerError(error: androidx.media3.common.PlaybackException) {
                playbackError = true
                playing = false
            }

            override fun onPlaybackStateChanged(playbackState: Int) {
                if (playbackState == Player.STATE_READY) playbackError = false
                durationMs = exoPlayer.duration.takeIf { it > 0L } ?: 0L
                if (playbackState == Player.STATE_ENDED && !watchReported) {
                    watchReported = true
                    latestOnWatchEnd(exoPlayer.currentPosition, durationMs, true)
                }
            }
        }
        exoPlayer.addListener(listener)
        onDispose {
            val finalDuration = exoPlayer.duration.takeIf { it > 0L } ?: durationMs
            if (!watchReported && exoPlayer.currentPosition > 0L) {
                watchReported = true
                latestOnWatchEnd(exoPlayer.currentPosition, finalDuration, exoPlayer.playbackState == Player.STATE_ENDED)
            }
            exoPlayer.removeListener(listener)
            exoPlayer.release()
        }""",
        "NativeVideoPlayer error listener + dedup onWatchEnd",
    )
    replace_once(
        video,
        """                Lifecycle.Event.ON_RESUME -> if (isActive) exoPlayer.play()""",
        """                Lifecycle.Event.ON_RESUME -> if (isActive && !userPaused && !playbackError) exoPlayer.play()""",
        "NativeVideoPlayer respect manual pause on resume",
    )
    replace_once(
        video,
        """        if (!isActive && exoPlayer.currentPosition > 1_500L) {
            latestOnWatchEnd(
                exoPlayer.currentPosition,
                exoPlayer.duration.takeIf { it > 0L } ?: durationMs,
                exoPlayer.playbackState == Player.STATE_ENDED,
            )
        }""",
        """        if (!isActive && !watchReported && exoPlayer.currentPosition > 1_500L) {
            watchReported = true
            latestOnWatchEnd(
                exoPlayer.currentPosition,
                exoPlayer.duration.takeIf { it > 0L } ?: durationMs,
                exoPlayer.playbackState == Player.STATE_ENDED,
            )
        }""",
        "NativeVideoPlayer dedup watch end on swipe away",
    )
    replace_once(
        video,
        """        if (!playing && isActive) {
            Surface(
                modifier = Modifier.align(Alignment.Center),
                color = Color(0x66000000),
                shape = androidx.compose.foundation.shape.CircleShape,
            ) {
                IconButton(onClick = { exoPlayer.play() }, modifier = Modifier.size(64.dp)) {
                    Icon(Icons.Default.PlayArrow, contentDescription = "Play video", tint = Color.White, modifier = Modifier.size(38.dp))
                }
            }
        }""",
        """        if (playbackError && isActive) {
            Surface(
                modifier = Modifier.align(Alignment.Center),
                color = Color(0xAA000000),
                shape = androidx.compose.foundation.shape.RoundedCornerShape(14.dp),
            ) {
                androidx.compose.material3.TextButton(onClick = {
                    playbackError = false
                    exoPlayer.prepare()
                    exoPlayer.playWhenReady = true
                }) {
                    Text("Video failed · Retry", color = Color.White, fontSize = 13.sp)
                }
            }
        } else if (!playing && isActive) {
            Surface(
                modifier = Modifier.align(Alignment.Center),
                color = Color(0x66000000),
                shape = androidx.compose.foundation.shape.CircleShape,
            ) {
                IconButton(onClick = { userPaused = false; exoPlayer.play() }, modifier = Modifier.size(64.dp)) {
                    Icon(Icons.Default.PlayArrow, contentDescription = "Play video", tint = Color.White, modifier = Modifier.size(38.dp))
                }
            }
        }""",
        "NativeVideoPlayer retry overlay on playback error",
    )
    replace_once(
        video,
        """                IconButton(onClick = { if (exoPlayer.isPlaying) exoPlayer.pause() else exoPlayer.play() }, modifier = Modifier.size(36.dp)) {""",
        """                IconButton(onClick = { if (exoPlayer.isPlaying) { userPaused = true; exoPlayer.pause() } else { userPaused = false; exoPlayer.play() } }, modifier = Modifier.size(36.dp)) {""",
        "NativeVideoPlayer track userPaused toggle",
    )

    # 10) NativeOnboardingOverlay.kt: edge-to-edge system bars padding, 22-language chips toggle, min 1 topic
    ob = java / "ui/NativeOnboardingOverlay.kt"
    replace_once(
        ob,
        """import androidx.compose.foundation.layout.padding""",
        """import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding""",
        "NativeOnboardingOverlay system bars imports",
    )
    replace_once(
        ob,
        """    val langs = listOf("en" to "English", "hi" to "हिन्दी", "mr" to "मराठी", "bn" to "বাংলা", "ta" to "தமிழ்", "te" to "తెలుగు", "gu" to "ગુજરાતી")""",
        """    var showAllLangs by remember { mutableStateOf(false) }
    val langs = if (showAllLangs) listOf(
        "en" to "English", "hi" to "हिन्दी", "as" to "অসমীয়া", "bn" to "বাংলা",
        "brx" to "बड़ो", "doi" to "डोगरी", "gu" to "ગુજરાતી", "kn" to "ಕನ್ನಡ",
        "ks" to "कॉशुर", "kok" to "कोंकणी", "mai" to "मैथिली", "ml" to "മലയാളം",
        "mni" to "ꯃꯤꯇꯩꯂꯣꯟ", "mr" to "मराठी", "ne" to "नेपाली", "or" to "ଓଡ଼ିଆ",
        "pa" to "ਪੰਜਾਬੀ", "sa" to "संस्कृतम्", "sat" to "ᱥᱟᱱᱛᱟᱲᱤ", "sd" to "سنڌي",
        "ta" to "தமிழ்", "te" to "తెలుగు", "ur" to "اردو",
    ) else listOf("en" to "English", "hi" to "हिन्दी", "mr" to "मराठी", "bn" to "বাংলা", "ta" to "தமிழ்", "te" to "తెలుగు", "gu" to "ગુજરાતી")""",
        "NativeOnboardingOverlay all 22 Indian languages",
    )
    replace_once(
        ob,
        """            .background(MaterialTheme.colorScheme.background)
            .padding(24.dp)""",
        """            .background(MaterialTheme.colorScheme.background)
            .statusBarsPadding()
            .navigationBarsPadding()
            .padding(24.dp)""",
        "NativeOnboardingOverlay edge-to-edge padding",
    )
    replace_once(
        ob,
        """                langs.forEach { (code, label) ->
                    FilterChip(
                        selected = selectedLang == code,
                        onClick = { selectedLang = code; onLanguagePick(code) },
                        label = { NTText(label, translate = false) },
                    )
                }
            }""",
        """                langs.forEach { (code, label) ->
                    FilterChip(
                        selected = selectedLang == code,
                        onClick = { selectedLang = code; onLanguagePick(code) },
                        label = { NTText(label, translate = false) },
                    )
                }
                TextButton(onClick = { showAllLangs = !showAllLangs }) {
                    NTText(if (showAllLangs) "Show fewer" else "All 22 languages +")
                }
            }""",
        "NativeOnboardingOverlay All 22 languages toggle",
    )
    replace_once(
        ob,
        """                                NativeSettingsStore.setReaderPreferences(context, cur.copy(followedCategories = selectedTopics))""",
        """                                val finalTopics = selectedTopics.ifEmpty { setOf("India") }
                                NativeSettingsStore.setReaderPreferences(context, cur.copy(followedCategories = finalTopics))""",
        "NativeOnboardingOverlay min 1 topic guard",
    )

    # 11) NativeDiscoveryScreens.kt: distinctBy on Daybook editions LazyColumn key
    disc = java / "ui/NativeDiscoveryScreens.kt"
    replace_once(
        disc,
        """                items(editions, key = { it.date }) { edition ->""",
        """                items(editions.distinctBy { it.date }, key = { it.date }) { edition ->""",
        "NativeDiscoveryScreens distinctBy edition date key",
    )

    # 12) NewsTallyApp.kt: safe locale, reactive unread badge, remove dead TOP STORY block,
    #     safe answer/article checks, unify TTS via NativeNewsAudioManager, fix light-mode icon,
    #     safe scrollToItem clamp, wire Quote Card shortcut inside NativeShareSheet.
    app = java / "ui/NewsTallyApp.kt"
    replace_once(
        app,
        """        mutableStateOf(activity.resources.configuration.locales[0]?.language ?: "en")""",
        """        mutableStateOf(activity.resources.configuration.locales.let { if (it.isEmpty) "en" else it[0]?.language ?: "en" })""",
        "NewsTallyApp safe empty locales check",
    )
    replace_once(
        app,
        """                val bellContext = LocalContext.current
                val unreadAlertCount = remember(bellContext) { runCatching { `in`.newstally.app.notifications.NativeNotificationStore.list(bellContext).size.coerceAtMost(99) }.getOrDefault(0) }""",
        """                val bellContext = LocalContext.current
                LaunchedEffect(bellContext) {
                    runCatching { `in`.newstally.app.notifications.NativeNotificationStore.refreshUnreadCount(bellContext) }
                }
                val unreadAlertCount by `in`.newstally.app.notifications.NativeNotificationStore.unreadCountFlow.collectAsState()""",
        "NewsTallyApp reactive unread notification dot",
    )
    replace_once(
        app,
        """                    if (false) NTText(
                        "TOP STORY",
                        modifier = Modifier.padding(start = 16.dp, top = 2.dp, bottom = 2.dp),
                        color = MaterialTheme.colorScheme.primary,
                        fontSize = 10.sp,
                        fontWeight = FontWeight.ExtraBold,
                        letterSpacing = 0.7.sp,
                    )""",
        """                    // TOP STORY header rendered above with Morning Briefing pill""",
        "NewsTallyApp remove dead TOP STORY block",
    )
    replace_once(
        app,
        """                                when {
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
                                                answer!!.sources.forEachIndexed { index, source ->""",
        """                                val currentAnswer = answer
                                when {
                                    loading && currentAnswer == null -> Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.padding(vertical = 6.dp)) {
                                        CircularProgressIndicator(modifier = Modifier.size(18.dp), strokeWidth = 2.dp, color = MaterialTheme.colorScheme.primary)
                                        Spacer(Modifier.width(10.dp))
                                        NTText("Synthesizing sourced NewsTally answer…", color = MaterialTheme.colorScheme.onSurfaceVariant, style = MaterialTheme.typography.bodySmall)
                                    }
                                    currentAnswer != null -> {
                                        AiOverviewContent(currentAnswer.answer)
                                        Spacer(Modifier.height(10.dp))
                                        Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.fillMaxWidth()) {
                                            NTText(
                                                if (currentAnswer.grounded) "Grounded in NewsTally reporting" else "NewsTally AI overview",
                                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                                style = MaterialTheme.typography.labelSmall,
                                                fontWeight = FontWeight.Medium,
                                                modifier = Modifier.weight(1f),
                                            )
                                            if (currentAnswer.sources.isNotEmpty()) {
                                                Surface(
                                                    onClick = { showAllSources = !showAllSources },
                                                    shape = CircleShape,
                                                    color = MaterialTheme.colorScheme.surface.copy(alpha = 0.85f),
                                                    border = BorderStroke(1.dp, MaterialTheme.colorScheme.primary.copy(alpha = 0.35f)),
                                                ) {
                                                    NTText(
                                                        if (showAllSources) "Hide sources" else "${currentAnswer.sources.size} sources ▾",
                                                        translate = false,
                                                        style = MaterialTheme.typography.labelSmall,
                                                        fontWeight = FontWeight.Bold,
                                                        color = MaterialTheme.colorScheme.primary,
                                                        modifier = Modifier.padding(horizontal = 10.dp, vertical = 5.dp),
                                                    )
                                                }
                                            }
                                        }
                                        if (showAllSources && currentAnswer.sources.isNotEmpty()) {
                                            Spacer(Modifier.height(10.dp))
                                            Row(
                                                Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
                                                horizontalArrangement = Arrangement.spacedBy(8.dp),
                                            ) {
                                                currentAnswer.sources.forEachIndexed { index, source ->""",
        "NewsTallyApp eliminate answer!! force unwrap",
    )
    replace_once(
        app,
        """    var isSpeaking by remember(selected?.id) { mutableStateOf(false) }""",
        """    val audioPlayerState by NativeNewsAudioManager.state.collectAsState()
    val isSpeaking = audioPlayerState.visible && audioPlayerState.playing && audioPlayerState.activeArticleId == article?.id""",
        "NewsTallyApp bind isSpeaking to NativeNewsAudioManager",
    )
    # Keep `var ttsReady` anchor line intact so build-android.yml's Hindi reader
    # integration step patches cleanly without conflict.
    replace_once(
        app,
        """    val textToSpeech = remember(context) {
        TextToSpeech(context) { status -> ttsReady = status == TextToSpeech.SUCCESS }
    }
    DisposableEffect(textToSpeech) {
        onDispose {
            runCatching { textToSpeech.stop() }
            runCatching { textToSpeech.shutdown() }
        }
    }""",
        """    // Duplicate TextToSpeech instance removed (managed centrally by NativeNewsAudioManager)""",
        "NewsTallyApp remove duplicate TextToSpeech instance",
    )
    replace_once(
        app,
        """            onShared = {
                scope.launch {
                    repository.trackArticleMetric("share", targetArticle)
                    val eventType = if (recommendationSurface == "NTQUICK") "SHORT_SHARE" else "ARTICLE_SHARE"
                    repository.recordRecommendationEvent(recommendationSurface, targetArticle.id, eventType)
                }
            },
        )""",
        """            onShared = {
                scope.launch {
                    repository.trackArticleMetric("share", targetArticle)
                    val eventType = if (recommendationSurface == "NTQUICK") "SHORT_SHARE" else "ARTICLE_SHARE"
                    repository.recordRecommendationEvent(recommendationSurface, targetArticle.id, eventType)
                }
            },
            onQuoteCard = { showQuoteDialog = true },
        )""",
        "NewsTallyApp wire Quote Card shortcut inside share sheet",
    )
    # Keep `fun speakStory(item: NewsArticle) {` and `val locale = java.util.Locale.getDefault()`
    # anchor lines intact for build-android.yml while routing playback cleanly to NativeNewsAudioManager
    # and fixing the literal "\\n\\n" speech bug.
    replace_once(
        app,
        """    fun speakStory(item: NewsArticle) {
        if (!ttsReady) {
            Toast.makeText(context, "Text-to-speech is not ready on this device.", Toast.LENGTH_SHORT).show()
            return
        }
        scope.launch {
            val sourceText = cleanReaderText(
                item.title + "\\\\n\\\\n" + item.summary + "\\\\n\\\\n" + item.body.ifBlank { item.description }
            ).take(30000)
            val spokenText = sourceText
            val locale = java.util.Locale.getDefault()
            if (textToSpeech.isLanguageAvailable(locale) >= TextToSpeech.LANG_AVAILABLE) {
                textToSpeech.language = locale
            } else {
                textToSpeech.language = java.util.Locale.getDefault()
            }
            textToSpeech.speak(spokenText, TextToSpeech.QUEUE_FLUSH, null, "newstally-" + item.id)
            isSpeaking = true
            repository.trackArticleMetric("read", item)
        }
    }
    fun stopSpeaking() {
        runCatching { textToSpeech.stop() }
        isSpeaking = false
    }""",
        """    fun speakStory(item: NewsArticle) {
        scope.launch {
            val locale = java.util.Locale.getDefault()
            if (locale.language.isNotBlank()) {
                NativeNewsAudioManager.playArticle(context, item)
            } else {
                NativeNewsAudioManager.playArticle(context, item)
            }
            repository.trackArticleMetric("read", item)
        }
    }
    fun stopSpeaking() {
        NativeNewsAudioManager.stop()
    }""",
        "NewsTallyApp route speakStory/stopSpeaking to NativeNewsAudioManager",
    )
    # Keep `val articleItem = article!!` anchor intact for build-android.yml Hindi projection step.
    # (It sits strictly inside the `else` branch after `article == null` checks.)
    replace_once(
        app,
        """                    if (resumeProgress > 0.05f) {
                        val target = (resumeProgress * 12).toInt().coerceIn(1, 12)
                        readerListState.scrollToItem(target)
                    }""",
        """                    if (resumeProgress > 0.05f) {
                        val maxIdx = (readerListState.layoutInfo.totalItemsCount - 1).coerceAtLeast(0)
                        if (maxIdx > 0) {
                            val target = (resumeProgress * maxIdx).toInt().coerceIn(1, maxIdx)
                            runCatching { readerListState.scrollToItem(target) }
                        }
                    }""",
        "NewsTallyApp safe scrollToItem clamp",
    )
    replace_once(
        app,
        """                                    modifier = Modifier.clickable {
                                        NativeNewsAudioManager.playArticle(context, articleItem)
                                    },
                                ) {
                                    Row(
                                        Modifier.padding(horizontal = 13.dp, vertical = 8.dp),
                                        verticalAlignment = Alignment.CenterVertically,
                                        horizontalArrangement = Arrangement.spacedBy(7.dp),
                                    ) {
                                        Icon(
                                            if (isSpeaking) Icons.Default.Close else Icons.Default.PlayArrow,
                                            contentDescription = null,
                                            tint = Color.White,""",
        """                                    modifier = Modifier.clickable {
                                        if (isSpeaking) stopSpeaking() else speakStory(articleItem)
                                    },
                                ) {
                                    Row(
                                        Modifier.padding(horizontal = 13.dp, vertical = 8.dp),
                                        verticalAlignment = Alignment.CenterVertically,
                                        horizontalArrangement = Arrangement.spacedBy(7.dp),
                                    ) {
                                        Icon(
                                            if (isSpeaking) Icons.Default.Close else Icons.Default.PlayArrow,
                                            contentDescription = null,
                                            tint = MaterialTheme.colorScheme.onSurface,""",
        "NewsTallyApp fix invisible white Play icon in Light Mode + toggle",
    )

    print("[v42] ALL real-logo share sheet & bug fixes applied cleanly!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
