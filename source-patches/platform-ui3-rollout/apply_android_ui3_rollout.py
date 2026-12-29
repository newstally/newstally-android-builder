#!/usr/bin/env python3
"""Full NTM UI 3.1 Android rollout: restore NewsTally logo colors, add real category icons to all tabs & zero-boxy Home/Developing cards."""
from pathlib import Path
import sys


def replace_exact(path: Path, old: str, new: str, label: str):
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"Anchor missing for {label} in {path}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_android_ui3_rollout.py <private-repo-root>")
    root = Path(sys.argv[1]).resolve()
    ui = root / "native-android/app/src/main/java/in/newstally/app/ui"

    # 1) RESTORE exact NewsTally wordmark brand color palette (News ink + Tally blue, immune to secondary changes!)
    wordmark_kt = r"""package `in`.newstally.app.ui

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.luminance
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.sp

/**
 * Official NewsTally brand wordmark.
 * Light: News deep ink (#102035) + Tally brand blue (#1769E0).
 * Dark: News crisp white (#F7F8FA) + Tally sky blue (#84B8FF).
 */
@Composable
fun NewsTallyWordmark(
    modifier: Modifier = Modifier,
    fontSize: TextUnit = 28.sp,
) {
    val isDark = MaterialTheme.colorScheme.background.luminance() < 0.5f || (MaterialTheme.colorScheme.background == Color.Unspecified && isSystemInDarkTheme())
    val ink = if (isDark) Color(0xFFF7F8FA) else Color(0xFF102035)
    val brandBlue = if (isDark) Color(0xFF84B8FF) else Color(0xFF1769E0)
    val wordmark = buildAnnotatedString {
        withStyle(SpanStyle(color = ink, fontWeight = FontWeight.ExtraBold)) {
            append("News")
        }
        withStyle(SpanStyle(color = brandBlue, fontWeight = FontWeight.ExtraBold)) {
            append("Tally")
        }
    }
    Text(
        text = wordmark,
        modifier = modifier,
        fontSize = fontSize,
        lineHeight = fontSize,
        letterSpacing = (-1.15).sp,
        maxLines = 1,
    )
}
"""
    (ui / "NewsTallyWordmark.kt").write_text(wordmark_kt, encoding="utf-8")

    # 2) Restore brand-blue `secondary` in NewsTallyTheme.kt (was slate gray in 3.00.37!)
    theme_kt = ui / "NewsTallyTheme.kt"
    replace_exact(
        theme_kt,
        "secondary = Color(0xFF9FB4CC),",
        "secondary = Color(0xFF84B8FF),",
        "Restore Dark secondary brand blue",
    )
    replace_exact(
        theme_kt,
        "secondary = Color(0xFF364152),",
        "secondary = Color(0xFF104FAF),",
        "Restore Light secondary brand blue",
    )

    # 3) Upgrade NativeCategoryIcons.kt with full coverage for EVERY NewsTally tab (For You, Entertainment, Developing, etc.)
    icons_kt = r"""package `in`.newstally.app.ui

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.size
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp

val NTM3_PREVIEW_CATEGORIES: List<Pair<String, String>> = listOf(
    "all" to "All",
    "for you" to "For You",
    "live" to "Live",
    "national" to "National",
    "world" to "World",
    "politics" to "Politics",
    "business" to "Business",
    "technology" to "Tech",
    "cricket" to "Cricket",
    "sports" to "Sports",
    "health" to "Health",
    "education" to "Education",
    "entertainment" to "Cinema",
    "science" to "Science",
    "weather" to "Weather",
    "trending" to "Trending",
)

private val KNOWN_CATEGORY_NAMES = setOf(
    "all", "top", "top stories", "for you", "live", "national", "india", "world", "international",
    "politics", "business", "finance", "markets", "technology", "tech", "cricket", "sports",
    "health", "education", "entertainment", "science", "weather", "general", "trending",
    "developing", "editors choice", "editor's choice", "daybook", "ntquick",
)

fun isNewsCategoryLabel(label: String): Boolean =
    label.trim().lowercase() in KNOWN_CATEGORY_NAMES

@Composable
fun NativeCategoryGlyph(
    category: String,
    style: String = LocalAppearancePreferences.current.iconStyle,
    size: Dp = 18.dp,
    modifier: Modifier = Modifier,
) {
    val key = category.trim().lowercase()
    val brandAccent = MaterialTheme.colorScheme.primary
    val baseInk = when (style) {
        "color" -> when (key) {
            "live" -> Color(0xFFFF5B57)
            "national", "india" -> Color(0xFFFF9933)
            "world", "international" -> Color(0xFF0EA5E9)
            "politics" -> Color(0xFF64748B)
            "business", "finance", "markets" -> Color(0xFF10B981)
            "technology", "tech" -> Color(0xFF2563EB)
            "cricket" -> Color(0xFFDC2626)
            "sports" -> Color(0xFFF59E0B)
            "health" -> Color(0xFFE11D48)
            "education" -> Color(0xFF0284C7)
            "entertainment" -> Color(0xFFDB2777)
            "science" -> Color(0xFF0891B2)
            "weather" -> Color(0xFFD97706)
            "trending" -> Color(0xFFEA580C)
            "for you" -> Color(0xFF1769E0)
            "developing" -> Color(0xFFDC2626)
            "editors choice", "editor's choice" -> Color(0xFFCA8A04)
            else -> brandAccent
        }
        else -> brandAccent
    }
    val fillAlpha = when (style) {
        "outline" -> 0f
        "solid" -> 1f
        "duotone" -> 0.22f
        else -> 0.24f
    }

    Canvas(modifier = modifier.size(size)) {
        val w = this.size.width
        val s = w / 24f
        val stroke = Stroke(width = 1.75f * s, cap = StrokeCap.Round, join = StrokeJoin.Round)
        val thinStroke = Stroke(width = 1.35f * s, cap = StrokeCap.Round, join = StrokeJoin.Round)

        when (key) {
            "for you" -> {
                val star = Path().apply {
                    moveTo(12f * s, 3.2f * s)
                    lineTo(14.3f * s, 9.2f * s)
                    lineTo(20.2f * s, 11.5f * s)
                    lineTo(14.3f * s, 13.8f * s)
                    lineTo(12f * s, 19.8f * s)
                    lineTo(9.7f * s, 13.8f * s)
                    lineTo(3.8f * s, 11.5f * s)
                    lineTo(9.7f * s, 9.2f * s)
                    close()
                }
                if (fillAlpha > 0f) drawPath(star, baseInk.copy(alpha = fillAlpha))
                drawPath(star, baseInk, style = stroke)
                if (style == "color") drawCircle(Color(0xFFF59E0B), radius = 1.5f * s, center = Offset(18.2f * s, 5.4f * s))
            }
            "live" -> {
                if (fillAlpha > 0f) drawCircle(baseInk.copy(alpha = fillAlpha * 0.65f), radius = 9.2f * s)
                drawArc(baseInk, 138f, 84f, false, Offset(5.6f * s, 5.6f * s), Size(12.8f * s, 12.8f * s), style = stroke)
                drawArc(baseInk, -42f, 84f, false, Offset(5.6f * s, 5.6f * s), Size(12.8f * s, 12.8f * s), style = stroke)
                drawArc(baseInk.copy(alpha = 0.65f), 142f, 76f, false, Offset(2.4f * s, 2.4f * s), Size(19.2f * s, 19.2f * s), style = thinStroke)
                drawArc(baseInk.copy(alpha = 0.65f), -38f, 76f, false, Offset(2.4f * s, 2.4f * s), Size(19.2f * s, 19.2f * s), style = thinStroke)
                drawLine(baseInk, Offset(12f * s, 14f * s), Offset(12f * s, 19.5f * s), strokeWidth = 1.8f * s, cap = StrokeCap.Round)
                drawCircle(baseInk, radius = 2.8f * s, center = Offset(12f * s, 11.4f * s))
            }
            "national", "india" -> {
                if (style == "color") {
                    drawRoundRect(Color(0xFFFF9933), Offset(3.2f * s, 4.8f * s), Size(17.6f * s, 4.8f * s), CornerRadius(1.5f * s))
                    drawRect(Color(0xFFF1F5F9), Offset(3.2f * s, 9.6f * s), Size(17.6f * s, 4.8f * s))
                    drawRoundRect(Color(0xFF138808), Offset(3.2f * s, 14.4f * s), Size(17.6f * s, 4.8f * s), CornerRadius(1.5f * s))
                    drawCircle(Color(0xFF1D4ED8), radius = 2.1f * s, style = thinStroke)
                    drawCircle(Color(0xFF1D4ED8), radius = 0.7f * s)
                } else {
                    if (fillAlpha > 0f) drawCircle(baseInk.copy(alpha = fillAlpha), radius = 8.8f * s)
                    drawCircle(baseInk, radius = 8.6f * s, style = stroke)
                    drawCircle(baseInk, radius = 2.0f * s)
                    drawLine(baseInk, Offset(12f * s, 3.4f * s), Offset(12f * s, 20.6f * s), strokeWidth = 1.2f * s)
                    drawLine(baseInk, Offset(3.4f * s, 12f * s), Offset(20.6f * s, 12f * s), strokeWidth = 1.2f * s)
                }
            }
            "world", "international" -> {
                if (fillAlpha > 0f) drawCircle(baseInk.copy(alpha = fillAlpha), radius = 8.7f * s)
                drawCircle(baseInk, radius = 8.6f * s, style = stroke)
                if (style == "color") {
                    drawCircle(Color(0xFF16A34A).copy(alpha = 0.72f), radius = 2.7f * s, center = Offset(9.2f * s, 10.6f * s))
                    drawCircle(Color(0xFF16A34A).copy(alpha = 0.65f), radius = 2.4f * s, center = Offset(15.2f * s, 13.8f * s))
                }
                drawOval(baseInk.copy(alpha = 0.65f), Offset(8.1f * s, 3.4f * s), Size(7.8f * s, 17.2f * s), style = thinStroke)
                drawLine(baseInk.copy(alpha = 0.55f), Offset(3.6f * s, 12f * s), Offset(20.4f * s, 12f * s), strokeWidth = 1.2f * s)
            }
            "politics" -> {
                val dome = Path().apply {
                    moveTo(7.5f * s, 10f * s)
                    cubicTo(7.5f * s, 4.5f * s, 16.5f * s, 4.5f * s, 16.5f * s, 10f * s)
                    close()
                }
                if (fillAlpha > 0f) drawPath(dome, baseInk.copy(alpha = fillAlpha))
                drawPath(dome, baseInk, style = stroke)
                drawLine(baseInk, Offset(12f * s, 3.4f * s), Offset(12f * s, 5.4f * s), strokeWidth = 1.7f * s, cap = StrokeCap.Round)
                drawLine(baseInk, Offset(3.6f * s, 10f * s), Offset(20.4f * s, 10f * s), strokeWidth = 1.8f * s, cap = StrokeCap.Round)
                listOf(6f, 10f, 14f, 18f).forEach { x ->
                    drawLine(baseInk, Offset(x * s, 10.8f * s), Offset(x * s, 17.6f * s), strokeWidth = 1.8f * s, cap = StrokeCap.Round)
                }
                drawLine(baseInk, Offset(3.5f * s, 19.2f * s), Offset(20.5f * s, 19.2f * s), strokeWidth = 1.9f * s, cap = StrokeCap.Round)
            }
            "business", "finance", "markets" -> {
                drawRoundRect(baseInk.copy(alpha = if (style == "outline") 0f else 0.45f), Offset(4.5f * s, 13.5f * s), Size(3.2f * s, 6f * s), CornerRadius(1f * s))
                drawRoundRect(baseInk.copy(alpha = if (style == "outline") 0f else 0.72f), Offset(10.4f * s, 10.2f * s), Size(3.2f * s, 9.3f * s), CornerRadius(1f * s))
                drawRoundRect(baseInk, Offset(16.3f * s, 6.8f * s), Size(3.2f * s, 12.7f * s), CornerRadius(1f * s))
                val arrow = Path().apply {
                    moveTo(4.8f * s, 10.2f * s)
                    lineTo(10.1f * s, 6.7f * s)
                    lineTo(14.3f * s, 8.9f * s)
                    lineTo(19.5f * s, 4.3f * s)
                }
                drawPath(arrow, if (style == "color") Color(0xFF059669) else baseInk, style = stroke)
            }
            "technology", "tech" -> {
                listOf(9f, 15f).forEach { pos ->
                    drawLine(baseInk, Offset(pos * s, 3.4f * s), Offset(pos * s, 6.4f * s), strokeWidth = 1.7f * s, cap = StrokeCap.Round)
                    drawLine(baseInk, Offset(pos * s, 17.6f * s), Offset(pos * s, 20.6f * s), strokeWidth = 1.7f * s, cap = StrokeCap.Round)
                    drawLine(baseInk, Offset(3.4f * s, pos * s), Offset(6.4f * s, pos * s), strokeWidth = 1.7f * s, cap = StrokeCap.Round)
                    drawLine(baseInk, Offset(17.6f * s, pos * s), Offset(20.6f * s, pos * s), strokeWidth = 1.7f * s, cap = StrokeCap.Round)
                }
                if (fillAlpha > 0f) drawRoundRect(baseInk.copy(alpha = fillAlpha), Offset(6.5f * s, 6.5f * s), Size(11f * s, 11f * s), CornerRadius(2.8f * s))
                drawRoundRect(baseInk, Offset(6.5f * s, 6.5f * s), Size(11f * s, 11f * s), CornerRadius(2.8f * s), style = stroke)
                drawRoundRect(baseInk, Offset(9.8f * s, 9.8f * s), Size(4.4f * s, 4.4f * s), CornerRadius(1.2f * s))
            }
            "cricket" -> {
                val bat = Path().apply {
                    moveTo(16.2f * s, 3.8f * s)
                    lineTo(20f * s, 7.6f * s)
                    lineTo(11.6f * s, 16f * s)
                    lineTo(7.8f * s, 12.2f * s)
                    close()
                }
                drawPath(bat, if (style == "color") Color(0xFFFDE68A).copy(alpha = 0.85f) else baseInk.copy(alpha = 0.25f))
                drawPath(bat, if (style == "color") Color(0xFFD97706) else baseInk, style = thinStroke)
                drawLine(baseInk, Offset(9.7f * s, 14.3f * s), Offset(6f * s, 18f * s), strokeWidth = 2.0f * s, cap = StrokeCap.Round)
                drawCircle(if (style == "color") Color(0xFFDC2626) else baseInk, radius = 3.0f * s, center = Offset(7f * s, 7f * s))
            }
            "sports" -> {
                if (fillAlpha > 0f) drawRoundRect(baseInk.copy(alpha = fillAlpha * 1.4f), Offset(6.8f * s, 4.8f * s), Size(10.4f * s, 9.8f * s), CornerRadius(4.8f * s))
                drawRoundRect(baseInk, Offset(6.8f * s, 4.8f * s), Size(10.4f * s, 9.8f * s), CornerRadius(4.8f * s), style = stroke)
                drawLine(baseInk, Offset(12f * s, 14.6f * s), Offset(12f * s, 18.8f * s), strokeWidth = 1.9f * s, cap = StrokeCap.Round)
                drawLine(baseInk, Offset(8.2f * s, 19.2f * s), Offset(15.8f * s, 19.2f * s), strokeWidth = 1.9f * s, cap = StrokeCap.Round)
            }
            "health" -> {
                val heart = Path().apply {
                    moveTo(12f * s, 19.6f * s)
                    cubicTo(4f * s, 14.8f * s, 3.6f * s, 7.6f * s, 8.2f * s, 6.2f * s)
                    cubicTo(10.2f * s, 5.6f * s, 11.4f * s, 6.8f * s, 12f * s, 7.8f * s)
                    cubicTo(12.6f * s, 6.8f * s, 13.8f * s, 5.6f * s, 15.8f * s, 6.2f * s)
                    cubicTo(20.4f * s, 7.6f * s, 20f * s, 14.8f * s, 12f * s, 19.6f * s)
                    close()
                }
                if (fillAlpha > 0f) drawPath(heart, baseInk.copy(alpha = fillAlpha))
                drawPath(heart, baseInk, style = stroke)
                val ecg = Path().apply {
                    moveTo(7.4f * s, 12f * s); lineTo(9.8f * s, 12f * s); lineTo(11.1f * s, 9.5f * s)
                    lineTo(12.8f * s, 14.2f * s); lineTo(14.1f * s, 12f * s); lineTo(16.6f * s, 12f * s)
                }
                drawPath(ecg, if (style == "color") Color(0xFFFFF1F2) else baseInk, style = thinStroke)
            }
            "education" -> {
                val cap = Path().apply {
                    moveTo(2.8f * s, 9.2f * s); lineTo(12f * s, 4.8f * s)
                    lineTo(21.2f * s, 9.2f * s); lineTo(12f * s, 13.6f * s); close()
                }
                if (fillAlpha > 0f) drawPath(cap, baseInk.copy(alpha = fillAlpha + 0.1f))
                drawPath(cap, baseInk, style = stroke)
                drawLine(baseInk, Offset(20.4f * s, 9.6f * s), Offset(20.4f * s, 15.2f * s), strokeWidth = 1.7f * s, cap = StrokeCap.Round)
                drawArc(baseInk, 0f, 180f, false, Offset(6.8f * s, 11.4f * s), Size(10.4f * s, 7.2f * s), style = stroke)
            }
            "entertainment" -> {
                if (fillAlpha > 0f) drawRoundRect(baseInk.copy(alpha = fillAlpha), Offset(3.5f * s, 6f * s), Size(17f * s, 12.6f * s), CornerRadius(3f * s))
                drawRoundRect(baseInk, Offset(3.5f * s, 6f * s), Size(17f * s, 12.6f * s), CornerRadius(3f * s), style = stroke)
                val play = Path().apply {
                    moveTo(10.2f * s, 9.6f * s); lineTo(15f * s, 12.3f * s); lineTo(10.2f * s, 15f * s); close()
                }
                drawPath(play, baseInk)
            }
            "science" -> {
                drawOval(baseInk, Offset(3f * s, 8.2f * s), Size(18f * s, 7.6f * s), style = thinStroke)
                drawOval(baseInk.copy(alpha = 0.72f), Offset(8.2f * s, 3f * s), Size(7.6f * s, 18f * s), style = thinStroke)
                drawCircle(baseInk, radius = 2.4f * s)
            }
            "weather" -> {
                drawCircle(if (style == "color") Color(0xFFF59E0B) else baseInk.copy(alpha = 0.55f), radius = 3.4f * s, center = Offset(15.4f * s, 8.2f * s))
                drawRoundRect(if (style == "color") Color(0xFF38BDF8) else baseInk.copy(alpha = 0.85f), Offset(4.4f * s, 12.2f * s), Size(14.8f * s, 6.4f * s), CornerRadius(3.2f * s))
            }
            "trending" -> {
                val p = Path().apply {
                    moveTo(3.8f * s, 17f * s); lineTo(9.2f * s, 11.4f * s)
                    lineTo(12.7f * s, 14.8f * s); lineTo(19.6f * s, 7.4f * s)
                }
                drawPath(p, baseInk, style = stroke)
                drawLine(baseInk, Offset(15.4f * s, 7.4f * s), Offset(19.6f * s, 7.4f * s), strokeWidth = 1.85f * s, cap = StrokeCap.Round)
                drawLine(baseInk, Offset(19.6f * s, 7.4f * s), Offset(19.6f * s, 11.6f * s), strokeWidth = 1.85f * s, cap = StrokeCap.Round)
            }
            "developing" -> {
                drawLine(baseInk.copy(alpha = 0.5f), Offset(6f * s, 6.4f * s), Offset(6f * s, 17.6f * s), strokeWidth = 1.6f * s, cap = StrokeCap.Round)
                drawCircle(if (style == "color") Color(0xFFDC2626) else baseInk, radius = 2.3f * s, center = Offset(6f * s, 6.4f * s))
                drawCircle(baseInk, radius = 1.9f * s, center = Offset(6f * s, 12f * s))
                drawCircle(baseInk, radius = 1.8f * s, center = Offset(6f * s, 17.6f * s), style = thinStroke)
                drawLine(baseInk, Offset(11f * s, 6.4f * s), Offset(19.6f * s, 6.4f * s), strokeWidth = 1.8f * s, cap = StrokeCap.Round)
                drawLine(baseInk, Offset(11f * s, 12f * s), Offset(17.8f * s, 12f * s), strokeWidth = 1.8f * s, cap = StrokeCap.Round)
                drawLine(baseInk, Offset(11f * s, 17.6f * s), Offset(15.8f * s, 17.6f * s), strokeWidth = 1.8f * s, cap = StrokeCap.Round)
            }
            else -> {
                if (fillAlpha > 0f) drawRoundRect(baseInk.copy(alpha = fillAlpha), Offset(3.4f * s, 4.2f * s), Size(17.2f * s, 15.6f * s), CornerRadius(3.6f * s))
                drawRoundRect(baseInk, Offset(3.4f * s, 4.2f * s), Size(17.2f * s, 15.6f * s), CornerRadius(3.6f * s), style = stroke)
                drawLine(baseInk, Offset(7f * s, 9f * s), Offset(17f * s, 9f * s), strokeWidth = 1.7f * s, cap = StrokeCap.Round)
                drawLine(baseInk, Offset(7f * s, 13f * s), Offset(17f * s, 13f * s), strokeWidth = 1.7f * s, cap = StrokeCap.Round)
                drawLine(baseInk, Offset(7f * s, 16.5f * s), Offset(12.5f * s, 16.5f * s), strokeWidth = 1.7f * s, cap = StrokeCap.Round)
            }
        }
    }
}
"""
    (ui / "NativeCategoryIcons.kt").write_text(icons_kt, encoding="utf-8")

    # 4) Upgrade NativeCategoryTabs in NewsTallyApp.kt to render REAL icons beside every category tab!
    app_kt = ui / "NewsTallyApp.kt"
    replace_exact(
        app_kt,
        """        items.forEach { label ->
            NtmCategoryTab(
                label = label,
                selected = selected == label,
                onClick = { onSelect(label) },
                selectedColor = selectedColor,
                unselectedColor = unselectedColor,
            )
        }""",
        """        items.forEach { label ->
            val isSelected = selected == label
            if (isNewsCategoryLabel(label)) {
                Column(
                    modifier = Modifier
                        .clickable(onClick = { onSelect(label) })
                        .heightIn(min = 48.dp)
                        .padding(horizontal = 10.dp, vertical = 10.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.spacedBy(5.dp),
                ) {
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(5.dp),
                    ) {
                        NativeCategoryGlyph(category = label, size = 16.dp)
                        NTText(
                            label,
                            style = MaterialTheme.typography.labelLarge,
                            fontWeight = if (isSelected) FontWeight.Bold else FontWeight.Medium,
                            color = if (isSelected) selectedColor else unselectedColor,
                            maxLines = 1,
                        )
                    }
                    Box(
                        Modifier
                            .fillMaxWidth()
                            .height(2.dp)
                            .clip(CircleShape)
                            .background(if (isSelected) selectedColor else Color.Transparent),
                    )
                }
            } else {
                NtmCategoryTab(
                    label = label,
                    selected = isSelected,
                    onClick = { onSelect(label) },
                    selectedColor = selectedColor,
                    unselectedColor = unselectedColor,
                )
            }
        }""",
        "Add real NativeCategoryGlyph icons to NativeCategoryTabs",
    )

    # 5) Zero-boxy featured story card in NewsTallyApp.kt
    replace_exact(
        app_kt,
        """    if (featured) {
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
    }""",
        """    val borderless = LocalAppearancePreferences.current.borderlessFeed
    if (featured && !borderless) {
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
    }""",
        "Zero-boxy featured story row in NewsTallyApp.kt",
    )

    # 6) Zero-boxy EditorialHeroCard, StorylinePanelCard (open timeline spine!), TrendingSignalCard & CategorySpotlightCard
    ed_kt = ui / "NativeEditorialComponents.kt"
    replace_exact(
        ed_kt,
        """    Card(
        onClick = { onArticle(article) },
        modifier = Modifier
            .fillMaxWidth()
            .padding(horizontal = 16.dp, vertical = 6.dp),
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.7f)),
        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
    ) {""",
        """    val borderlessHero = LocalAppearancePreferences.current.borderlessFeed
    Card(
        onClick = { onArticle(article) },
        modifier = Modifier
            .fillMaxWidth()
            .padding(horizontal = 16.dp, vertical = 6.dp),
        shape = RoundedCornerShape(if (borderlessHero) 18.dp else 16.dp),
        colors = CardDefaults.cardColors(containerColor = if (borderlessHero) Color.Transparent else MaterialTheme.colorScheme.surface),
        border = if (borderlessHero) null else BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.7f)),
        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
    ) {""",
        "Zero-boxy EditorialHeroCard",
    )

    replace_exact(
        ed_kt,
        """    Card(
        modifier = modifier
            .fillMaxWidth()
            .padding(horizontal = 16.dp, vertical = 6.dp),
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
        border = BorderStroke(1.dp, accent.copy(alpha = if (isDark) 0.42f else 0.28f)),
        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
    ) {""",
        """    val borderlessPanel = LocalAppearancePreferences.current.borderlessFeed
    Card(
        modifier = modifier
            .fillMaxWidth()
            .padding(horizontal = 16.dp, vertical = 6.dp),
        shape = RoundedCornerShape(if (borderlessPanel) 14.dp else 16.dp),
        colors = CardDefaults.cardColors(containerColor = if (borderlessPanel) Color.Transparent else MaterialTheme.colorScheme.surface),
        border = if (borderlessPanel) null else BorderStroke(1.dp, accent.copy(alpha = if (isDark) 0.42f else 0.28f)),
        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
    ) {""",
        "Zero-boxy StorylinePanelCard",
    )

    replace_exact(
        ed_kt,
        """    Card(
        onClick = { onArticle(entry.article) },
        modifier = Modifier.width(204.dp),
        shape = RoundedCornerShape(14.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.65f)),
        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
    ) {""",
        """    val borderlessTrend = LocalAppearancePreferences.current.borderlessFeed
    Card(
        onClick = { onArticle(entry.article) },
        modifier = Modifier.width(204.dp),
        shape = RoundedCornerShape(14.dp),
        colors = CardDefaults.cardColors(containerColor = if (borderlessTrend) Color.Transparent else MaterialTheme.colorScheme.surface),
        border = if (borderlessTrend) null else BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.65f)),
        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
    ) {""",
        "Zero-boxy TrendingSignalCard",
    )

    replace_exact(
        ed_kt,
        """    Card(
        modifier = Modifier.width(282.dp),
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.75f)),
        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
    ) {""",
        """    val borderlessSpot = LocalAppearancePreferences.current.borderlessFeed
    Card(
        modifier = Modifier.width(282.dp),
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = if (borderlessSpot) Color.Transparent else MaterialTheme.colorScheme.surface),
        border = if (borderlessSpot) null else BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.75f)),
        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
    ) {""",
        "Zero-boxy CategorySpotlightCard",
    )

    print("Patched Android with restored NewsTally logo colors, real category icons on all tabs, and zero-boxy NTM UI 3.1 cards!")


if __name__ == "__main__":
    main()
