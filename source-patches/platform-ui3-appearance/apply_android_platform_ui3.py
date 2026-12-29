#!/usr/bin/env python3
"""Roll out NTM UI 3.1 platform-wide on NewsTally Android with Sharp Grotesk (#5) default and real NativeAppearanceScreen."""
from pathlib import Path
import sys


def replace_exact(path: Path, old: str, new: str, label: str):
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"Anchor missing for {label} in {path}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_android_platform_ui3.py <private-repo-root>")
    root = Path(sys.argv[1]).resolve()
    ui_dir = root / "native-android/app/src/main/java/in/newstally/app/ui"

    # 1) NewsTallyAppearance.kt — State, persistence, and all 6 Typography builders (#5 Sharp Grotesk DEFAULT)
    appearance_kt = r"""package `in`.newstally.app.ui

import android.content.Context
import androidx.compose.material3.Typography
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.em
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

data class AppearancePreferences(
    val themeMode: String = "system",         // "system" | "dark" (OLED Black) | "light" (Paper Light)
    val typographyId: String = "sharp-grotesk", // #5 Sharp Grotesk is platform default
    val iconStyle: String = "color",          // "color" | "duotone" | "outline" | "solid"
    val textScale: Float = 1.0f,              // 0.90f..1.18f
    val borderlessFeed: Boolean = true,       // NTM UI 3.1 zero-boxy hairline mode
    val compactRows: Boolean = false,
    val reducedMotion: Boolean = false,
)

data class AppearanceTypoOption(
    val id: String,
    val number: String,
    val name: String,
    val subtitle: String,
    val sample: String,
    val isDefault: Boolean = false,
)

val NTM3_TYPOGRAPHY_OPTIONS: List<AppearanceTypoOption> = listOf(
    AppearanceTypoOption("editorial-serif", "01", "Editorial Serif", "Print authority · Serif headlines", "Digital rail corridors reshape overnight freight hubs"),
    AppearanceTypoOption("modern-sans", "02", "Modern Sans", "Clean display · OLED clarity", "Live scores, crisp headlines, and calm dark contrast"),
    AppearanceTypoOption("humanist-sans", "03", "Humanist Sans", "Warm spacing · Easy long reads", "Regional briefs crafted for effortless daily reading"),
    AppearanceTypoOption("literary-classic", "04", "Literary Classical", "Full serif · Magazine rhythm", "Inside coastal stations charting monsoon currents earlier"),
    AppearanceTypoOption("sharp-grotesk", "05", "Sharp Grotesk", "Tight display · NewsTally Default", "Decider under lights: seam discipline & late-over strategy", isDefault = true),
    AppearanceTypoOption("mono-newsroom", "06", "Mono Newsroom", "Sans headlines · Monospace wire meta", "Domestic chip packaging orders climb for a fourth month"),
)

val NTM3_ICON_STYLES: List<Pair<String, String>> = listOf(
    "color" to "Color",
    "duotone" to "Duotone",
    "outline" to "Outline",
    "solid" to "Solid",
)

val LocalAppearancePreferences = staticCompositionLocalOf { AppearancePreferences() }

object NewsTallyAppearanceStore {
    private const val PREFS_NAME = "ntm_appearance_v1"
    private const val KEY_THEME = "theme_mode"
    private const val KEY_TYPO = "typography_id"
    private const val KEY_ICON = "icon_style"
    private const val KEY_SCALE = "text_scale"
    private const val KEY_BORDERLESS = "borderless_feed"
    private const val KEY_COMPACT = "compact_rows"
    private const val KEY_MOTION = "reduced_motion"

    private val validTypos = NTM3_TYPOGRAPHY_OPTIONS.map { it.id }.toSet()
    private val validIcons = setOf("color", "duotone", "outline", "solid")
    private val validThemes = setOf("system", "dark", "light")

    private val _state = MutableStateFlow(AppearancePreferences())
    val state: StateFlow<AppearancePreferences> = _state.asStateFlow()

    @Volatile
    private var initialized = false

    fun init(context: Context) {
        if (initialized) return
        initialized = true
        val sp = context.applicationContext.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
        val loaded = AppearancePreferences(
            themeMode = sp.getString(KEY_THEME, "system")?.takeIf { it in validThemes } ?: "system",
            typographyId = sp.getString(KEY_TYPO, "sharp-grotesk")?.takeIf { it in validTypos } ?: "sharp-grotesk",
            iconStyle = sp.getString(KEY_ICON, "color")?.takeIf { it in validIcons } ?: "color",
            textScale = sp.getFloat(KEY_SCALE, 1.0f).coerceIn(0.90f, 1.18f),
            borderlessFeed = sp.getBoolean(KEY_BORDERLESS, true),
            compactRows = sp.getBoolean(KEY_COMPACT, false),
            reducedMotion = sp.getBoolean(KEY_MOTION, false),
        )
        _state.value = loaded
    }

    fun update(context: Context, transform: (AppearancePreferences) -> AppearancePreferences) {
        val next = transform(_state.value).let {
            it.copy(
                themeMode = it.themeMode.takeIf { m -> m in validThemes } ?: "system",
                typographyId = it.typographyId.takeIf { t -> t in validTypos } ?: "sharp-grotesk",
                iconStyle = it.iconStyle.takeIf { i -> i in validIcons } ?: "color",
                textScale = it.textScale.coerceIn(0.90f, 1.18f),
            )
        }
        _state.value = next
        runCatching {
            context.applicationContext.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE).edit()
                .putString(KEY_THEME, next.themeMode)
                .putString(KEY_TYPO, next.typographyId)
                .putString(KEY_ICON, next.iconStyle)
                .putFloat(KEY_SCALE, next.textScale)
                .putBoolean(KEY_BORDERLESS, next.borderlessFeed)
                .putBoolean(KEY_COMPACT, next.compactRows)
                .putBoolean(KEY_MOTION, next.reducedMotion)
                .apply()
        }
    }

    fun setThemeMode(context: Context, mode: String) {
        update(context) { it.copy(themeMode = mode) }
    }

    fun reset(context: Context) {
        update(context) { AppearancePreferences() }
    }
}

fun buildNtm3Typography(typographyId: String): Typography {
    val headFamily: FontFamily
    val bodyFamily: FontFamily
    val metaFamily: FontFamily
    val headTracking: Double
    val headLineRatio: Double

    when (typographyId) {
        "editorial-serif" -> {
            headFamily = FontFamily.Serif
            bodyFamily = FontFamily.SansSerif
            metaFamily = FontFamily.SansSerif
            headTracking = -0.022
            headLineRatio = 1.16
        }
        "modern-sans" -> {
            headFamily = FontFamily.SansSerif
            bodyFamily = FontFamily.SansSerif
            metaFamily = FontFamily.SansSerif
            headTracking = -0.028
            headLineRatio = 1.12
        }
        "humanist-sans" -> {
            headFamily = FontFamily.Default
            bodyFamily = FontFamily.Default
            metaFamily = FontFamily.Default
            headTracking = -0.015
            headLineRatio = 1.18
        }
        "literary-classic" -> {
            headFamily = FontFamily.Serif
            bodyFamily = FontFamily.Serif
            metaFamily = FontFamily.SansSerif
            headTracking = -0.010
            headLineRatio = 1.22
        }
        "mono-newsroom" -> {
            headFamily = FontFamily.SansSerif
            bodyFamily = FontFamily.SansSerif
            metaFamily = FontFamily.Monospace
            headTracking = -0.024
            headLineRatio = 1.14
        }
        else -> {
            // #5 Sharp Grotesk (Platform Default) — bold tight editorial display
            headFamily = FontFamily.SansSerif
            bodyFamily = FontFamily.SansSerif
            metaFamily = FontFamily.SansSerif
            headTracking = -0.038
            headLineRatio = 1.08
        }
    }

    return Typography(
        displaySmall = TextStyle(fontFamily = headFamily, fontWeight = FontWeight.ExtraBold, fontSize = 30.sp, lineHeight = (30 * headLineRatio).sp, letterSpacing = headTracking.em),
        headlineMedium = TextStyle(fontFamily = headFamily, fontWeight = FontWeight.ExtraBold, fontSize = 24.sp, lineHeight = (24 * headLineRatio).sp, letterSpacing = headTracking.em),
        headlineSmall = TextStyle(fontFamily = headFamily, fontWeight = FontWeight.Bold, fontSize = 21.sp, lineHeight = (21 * headLineRatio).sp, letterSpacing = headTracking.em),
        titleLarge = TextStyle(fontFamily = headFamily, fontWeight = FontWeight.Bold, fontSize = 19.sp, lineHeight = (19 * (headLineRatio + 0.04)).sp, letterSpacing = (headTracking * 0.85).em),
        titleMedium = TextStyle(fontFamily = headFamily, fontWeight = FontWeight.Bold, fontSize = 16.sp, lineHeight = 22.sp, letterSpacing = (headTracking * 0.65).em),
        titleSmall = TextStyle(fontFamily = headFamily, fontWeight = FontWeight.SemiBold, fontSize = 14.sp, lineHeight = 19.sp, letterSpacing = (headTracking * 0.5).em),
        bodyLarge = TextStyle(fontFamily = bodyFamily, fontWeight = FontWeight.Normal, fontSize = 16.sp, lineHeight = 26.sp),
        bodyMedium = TextStyle(fontFamily = bodyFamily, fontWeight = FontWeight.Normal, fontSize = 14.5.sp, lineHeight = 22.sp),
        bodySmall = TextStyle(fontFamily = bodyFamily, fontWeight = FontWeight.Normal, fontSize = 12.5.sp, lineHeight = 18.sp),
        labelLarge = TextStyle(fontFamily = metaFamily, fontWeight = FontWeight.Bold, fontSize = 13.sp, lineHeight = 17.sp, fontFeatureSettings = "tnum"),
        labelMedium = TextStyle(fontFamily = metaFamily, fontWeight = FontWeight.SemiBold, fontSize = 12.sp, lineHeight = 16.sp, fontFeatureSettings = "tnum"),
        labelSmall = TextStyle(fontFamily = metaFamily, fontWeight = FontWeight.SemiBold, fontSize = 11.sp, lineHeight = 14.sp, fontFeatureSettings = "tnum"),
    )
}
"""
    (ui_dir / "NewsTallyAppearance.kt").write_text(appearance_kt, encoding="utf-8")

    # 2) NativeCategoryIcons.kt — Realistic multi-layer vector category icons drawn via Compose Canvas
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
    "all" to "Top",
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
    "science" to "Science",
    "weather" to "Weather",
    "trending" to "Trending",
)

@Composable
fun NativeCategoryGlyph(
    category: String,
    style: String = LocalAppearancePreferences.current.iconStyle,
    size: Dp = 20.dp,
    modifier: Modifier = Modifier,
) {
    val key = category.trim().lowercase()
    val brandAccent = MaterialTheme.colorScheme.primary
    val baseInk = when (style) {
        "color" -> when (key) {
            "live" -> Color(0xFFFF5B57)
            "national", "india" -> Color(0xFFFF9933)
            "world", "international" -> Color(0xFF38BDF8)
            "politics" -> Color(0xFF94A3B8)
            "business", "finance", "markets" -> Color(0xFF10B981)
            "technology", "tech" -> Color(0xFF38BDF8)
            "cricket" -> Color(0xFFEF4444)
            "sports" -> Color(0xFFF59E0B)
            "health" -> Color(0xFFF43F5E)
            "education" -> Color(0xFF60A5FA)
            "science" -> Color(0xFF22D3EE)
            "weather" -> Color(0xFFFBBF24)
            "trending" -> Color(0xFFFB923C)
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
        val h = this.size.height
        val s = w / 24f
        val stroke = Stroke(width = (1.75f * s), cap = StrokeCap.Round, join = StrokeJoin.Round)
        val thinStroke = Stroke(width = (1.35f * s), cap = StrokeCap.Round, join = StrokeJoin.Round)

        when (key) {
            "live" -> {
                if (fillAlpha > 0f) drawCircle(color = baseInk.copy(alpha = fillAlpha * 0.65f), radius = 9.2f * s)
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
                    drawRect(Color(0xFFF8FAFC), Offset(3.2f * s, 9.6f * s), Size(17.6f * s, 4.8f * s))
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
                    drawCircle(Color(0xFF22C55E).copy(alpha = 0.72f), radius = 2.7f * s, center = Offset(9.2f * s, 10.6f * s))
                    drawCircle(Color(0xFF22C55E).copy(alpha = 0.65f), radius = 2.4f * s, center = Offset(15.2f * s, 13.8f * s))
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
                drawPath(arrow, if (style == "color") Color(0xFF6EE7B7) else baseInk, style = stroke)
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
                drawPath(bat, if (style == "color") Color(0xFFF59E0B) else baseInk, style = thinStroke)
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
                    moveTo(7.4f * s, 12f * s)
                    lineTo(9.8f * s, 12f * s)
                    lineTo(11.1f * s, 9.5f * s)
                    lineTo(12.8f * s, 14.2f * s)
                    lineTo(14.1f * s, 12f * s)
                    lineTo(16.6f * s, 12f * s)
                }
                drawPath(ecg, if (style == "color") Color(0xFFFFE4E6) else baseInk, style = thinStroke)
            }
            "education" -> {
                val cap = Path().apply {
                    moveTo(2.8f * s, 9.2f * s)
                    lineTo(12f * s, 4.8f * s)
                    lineTo(21.2f * s, 9.2f * s)
                    lineTo(12f * s, 13.6f * s)
                    close()
                }
                if (fillAlpha > 0f) drawPath(cap, baseInk.copy(alpha = fillAlpha + 0.1f))
                drawPath(cap, baseInk, style = stroke)
                drawLine(baseInk, Offset(20.4f * s, 9.6f * s), Offset(20.4f * s, 15.2f * s), strokeWidth = 1.7f * s, cap = StrokeCap.Round)
                drawArc(baseInk, 0f, 180f, false, Offset(6.8f * s, 11.4f * s), Size(10.4f * s, 7.2f * s), style = stroke)
            }
            "science" -> {
                drawOval(baseInk, Offset(3f * s, 8.2f * s), Size(18f * s, 7.6f * s), style = thinStroke)
                drawOval(baseInk.copy(alpha = 0.72f), Offset(8.2f * s, 3f * s), Size(7.6f * s, 18f * s), style = thinStroke)
                drawCircle(baseInk, radius = 2.4f * s)
            }
            "weather" -> {
                drawCircle(if (style == "color") Color(0xFFFBBF24) else baseInk.copy(alpha = 0.55f), radius = 3.4f * s, center = Offset(15.4f * s, 8.2f * s))
                drawRoundRect(if (style == "color") Color(0xFF7DD3FC) else baseInk.copy(alpha = 0.85f), Offset(4.4f * s, 12.2f * s), Size(14.8f * s, 6.4f * s), CornerRadius(3.2f * s))
            }
            "trending" -> {
                val p = Path().apply {
                    moveTo(3.8f * s, 17f * s)
                    lineTo(9.2f * s, 11.4f * s)
                    lineTo(12.7f * s, 14.8f * s)
                    lineTo(19.6f * s, 7.4f * s)
                }
                drawPath(p, baseInk, style = stroke)
                drawLine(baseInk, Offset(15.4f * s, 7.4f * s), Offset(19.6f * s, 7.4f * s), strokeWidth = 1.85f * s, cap = StrokeCap.Round)
                drawLine(baseInk, Offset(19.6f * s, 7.4f * s), Offset(19.6f * s, 11.6f * s), strokeWidth = 1.85f * s, cap = StrokeCap.Round)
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
    (ui_dir / "NativeCategoryIcons.kt").write_text(icons_kt, encoding="utf-8")

    # 3) NativeAppearanceScreen.kt — Real dedicated App Appearance Settings screen
    screen_kt = r"""package `in`.newstally.app.ui

import android.content.Context
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Check
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Slider
import androidx.compose.material3.SliderDefaults
import androidx.compose.material3.Switch
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlin.math.roundToInt

@Composable
fun NativeAppearanceScreen(
    context: Context,
    onBack: () -> Unit,
    onThemeModeChange: (String) -> Unit,
) {
    val prefs by NewsTallyAppearanceStore.state.collectAsState()
    val scroll = rememberScrollState()

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(MaterialTheme.colorScheme.background)
            .verticalScroll(scroll)
            .padding(horizontal = 18.dp, vertical = 14.dp),
        verticalArrangement = Arrangement.spacedBy(20.dp),
    ) {
        // Minimal Header
        Row(
            modifier = Modifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            IconButton(onClick = onBack) {
                Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Back")
            }
            Column(modifier = Modifier.weight(1f)) {
                NTText(
                    "SETTINGS · NTM UI 3.1",
                    style = MaterialTheme.typography.labelSmall,
                    color = MaterialTheme.colorScheme.primary,
                    fontWeight = FontWeight.ExtraBold,
                )
                NTText("App Appearance", style = MaterialTheme.typography.headlineSmall)
            }
            TextButton(onClick = {
                NewsTallyAppearanceStore.reset(context)
                onThemeModeChange("system")
            }) {
                NTText("Reset", style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary)
            }
        }

        // Live Preview Surface
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .clip(RoundedCornerShape(if (prefs.borderlessFeed) 16.dp else 20.dp))
                .background(MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.72f))
                .padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            NTText("LIVE PREVIEW", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                NativeCategoryGlyph("national", style = prefs.iconStyle, size = 16.dp)
                NTText("National · 8m ago · 4 min read", style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.primary)
            }
            NTText(
                "Digital rail corridor testing accelerates across western freight hubs",
                style = MaterialTheme.typography.titleLarge,
                color = MaterialTheme.colorScheme.onSurface,
            )
            NTText(
                "Changes apply instantly across Home, Live News, NTquick and Article Reader.",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }

        // Theme Selector
        Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
            NTText("Theme", style = MaterialTheme.typography.titleMedium)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                listOf("system" to "System", "dark" to "OLED Black", "light" to "Paper Light").forEach { (key, label) ->
                    val active = prefs.themeMode == key
                    Box(
                        modifier = Modifier
                            .clip(CircleShape)
                            .background(if (active) MaterialTheme.colorScheme.onSurface else MaterialTheme.colorScheme.surfaceVariant)
                            .clickable {
                                NewsTallyAppearanceStore.setThemeMode(context, key)
                                onThemeModeChange(key)
                            }
                            .padding(horizontal = 16.dp, vertical = 10.dp),
                    ) {
                        NTText(
                            label,
                            style = MaterialTheme.typography.labelMedium,
                            color = if (active) MaterialTheme.colorScheme.surface else MaterialTheme.colorScheme.onSurfaceVariant,
                        )
                    }
                }
            }
        }

        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.45f))

        // 6 Typography Pairings (#5 Sharp Grotesk Default)
        Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
            NTText("Typography (6 styles)", style = MaterialTheme.typography.titleMedium)
            NTText(
                "Sharp Grotesk (#5) is the NewsTally default. Choose any reading voice below.",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            Spacer(Modifier.height(4.dp))
            NTM3_TYPOGRAPHY_OPTIONS.forEach { opt ->
                val active = prefs.typographyId == opt.id
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .clip(RoundedCornerShape(14.dp))
                        .background(if (active) MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.85f) else MaterialTheme.colorScheme.background)
                        .clickable { NewsTallyAppearanceStore.update(context) { it.copy(typographyId = opt.id) } }
                        .padding(horizontal = 12.dp, vertical = 14.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                            NTText(opt.number, style = MaterialTheme.typography.labelSmall, color = if (active) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurfaceVariant)
                            NTText(opt.name, style = MaterialTheme.typography.titleSmall, color = MaterialTheme.colorScheme.onSurface)
                            if (opt.isDefault) {
                                NTText("DEFAULT", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.primary)
                            }
                        }
                        NTText(opt.sample, style = buildNtm3Typography(opt.id).titleSmall, color = MaterialTheme.colorScheme.onSurface.copy(alpha = 0.9f))
                        NTText(opt.subtitle, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                    if (active) {
                        Spacer(Modifier.width(8.dp))
                        Icon(Icons.Default.Check, contentDescription = "Selected", tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(20.dp))
                    }
                }
                HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.35f))
            }
        }

        // Category Icon Style
        Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
            NTText("Category Icon Style", style = MaterialTheme.typography.titleMedium)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                NTM3_ICON_STYLES.forEach { (key, label) ->
                    val active = prefs.iconStyle == key
                    Box(
                        modifier = Modifier
                            .clip(CircleShape)
                            .background(if (active) MaterialTheme.colorScheme.onSurface else MaterialTheme.colorScheme.surfaceVariant)
                            .clickable { NewsTallyAppearanceStore.update(context) { it.copy(iconStyle = key) } }
                            .padding(horizontal = 14.dp, vertical = 9.dp),
                    ) {
                        NTText(
                            label,
                            style = MaterialTheme.typography.labelMedium,
                            color = if (active) MaterialTheme.colorScheme.surface else MaterialTheme.colorScheme.onSurfaceVariant,
                        )
                    }
                }
            }
            Row(
                modifier = Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()).padding(top = 4.dp),
                horizontalArrangement = Arrangement.spacedBy(16.dp),
            ) {
                NTM3_PREVIEW_CATEGORIES.forEach { (key, label) ->
                    Column(horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        NativeCategoryGlyph(category = key, style = prefs.iconStyle, size = 24.dp)
                        NTText(label, fontSize = 11.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
            }
        }

        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.45f))

        // Text Size Slider
        Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                NTText("Text Size", style = MaterialTheme.typography.titleMedium)
                NTText("${(prefs.textScale * 100f).roundToInt()}%", style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary)
            }
            Slider(
                value = prefs.textScale,
                onValueChange = { value -> NewsTallyAppearanceStore.update(context) { it.copy(textScale = value) } },
                valueRange = 0.90f..1.18f,
                colors = SliderDefaults.colors(thumbColor = MaterialTheme.colorScheme.primary, activeTrackColor = MaterialTheme.colorScheme.primary),
            )
        }

        // Toggles
        AppearanceToggleRow(
            title = "Zero-Boxy Hairline Feed",
            subtitle = "Use clean borders-free editorial dividers across feeds.",
            checked = prefs.borderlessFeed,
            onCheckedChange = { checked -> NewsTallyAppearanceStore.update(context) { it.copy(borderlessFeed = checked) } },
        )
        AppearanceToggleRow(
            title = "Compact Feed Density",
            subtitle = "Show more headlines per screen with tighter spacing.",
            checked = prefs.compactRows,
            onCheckedChange = { checked -> NewsTallyAppearanceStore.update(context) { it.copy(compactRows = checked) } },
        )
        AppearanceToggleRow(
            title = "Reduce Motion",
            subtitle = "Calm transitions for battery and reading comfort.",
            checked = prefs.reducedMotion,
            onCheckedChange = { checked -> NewsTallyAppearanceStore.update(context) { it.copy(reducedMotion = checked) } },
        )

        Spacer(Modifier.height(28.dp))
    }
}

@Composable
private fun AppearanceToggleRow(
    title: String,
    subtitle: String,
    checked: Boolean,
    onCheckedChange: (Boolean) -> Unit,
) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .clickable { onCheckedChange(!checked) }
            .padding(vertical = 6.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Column(modifier = Modifier.weight(1f)) {
            NTText(title, style = MaterialTheme.typography.titleSmall)
            NTText(subtitle, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        Switch(checked = checked, onCheckedChange = onCheckedChange)
    }
}
"""
    (ui_dir / "NativeAppearanceScreen.kt").write_text(screen_kt, encoding="utf-8")

    # 4) NewsTallyTheme.kt — Apply OLED Black, Paper Light, active Typography (#5 Sharp Grotesk default) & live textScale!
    theme_kt = r"""package `in`.newstally.app.ui

import `in`.newstally.ntmdesign.NtmDesignTheme
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.unit.Density

private val Ntm3OledColorScheme = darkColorScheme(
    primary = Color(0xFF84B8FF),
    onPrimary = Color(0xFF04142B),
    primaryContainer = Color(0xFF132A4A),
    onPrimaryContainer = Color(0xFFDCEBFF),
    secondary = Color(0xFF9FB4CC),
    onSecondary = Color(0xFF0A1422),
    background = Color(0xFF000000),
    onBackground = Color(0xFFF7F8FA),
    surface = Color(0xFF0B0B0E),
    onSurface = Color(0xFFF7F8FA),
    surfaceVariant = Color(0xFF131318),
    onSurfaceVariant = Color(0xFF9AA3B2),
    outline = Color(0xFF2B2E36),
    outlineVariant = Color(0xFF1D1F26),
    error = Color(0xFFFF6B66),
    onError = Color(0xFF2A0404),
)

private val Ntm3PaperColorScheme = lightColorScheme(
    primary = Color(0xFF1769E0),
    onPrimary = Color(0xFFFFFFFF),
    primaryContainer = Color(0xFFE3EFFF),
    onPrimaryContainer = Color(0xFF092E66),
    secondary = Color(0xFF364152),
    onSecondary = Color(0xFFFFFFFF),
    background = Color(0xFFFBFBFD),
    onBackground = Color(0xFF0B1220),
    surface = Color(0xFFFFFFFF),
    onSurface = Color(0xFF0B1220),
    surfaceVariant = Color(0xFFF1F4F8),
    onSurfaceVariant = Color(0xFF5D6A7E),
    outline = Color(0xFFD5DCE6),
    outlineVariant = Color(0xFFE4E8EF),
    error = Color(0xFFDC2626),
    onError = Color(0xFFFFFFFF),
)

/**
 * NTM UI 3.1 Theme wrapper — layers OLED Black / Paper Light, Typography #5 (Sharp Grotesk)
 * as platform default, live user-selected typography pairing, icon style & text scale over NtmDesignTheme.
 */
@Composable
fun NewsTallyTheme(themeMode: String = "system", content: @Composable () -> Unit) {
    val prefs by NewsTallyAppearanceStore.state.collectAsState()
    val effectiveMode = if (prefs.themeMode != "system") prefs.themeMode else themeMode
    val dark = when (effectiveMode) {
        "dark" -> true
        "light" -> false
        else -> isSystemInDarkTheme()
    }
    val density = LocalDensity.current
    val scaledDensity = Density(density.density, fontScale = density.fontScale * prefs.textScale)

    NtmDesignTheme(mode = effectiveMode) {
        CompositionLocalProvider(
            LocalAppearancePreferences provides prefs,
            LocalDensity provides scaledDensity,
        ) {
            MaterialTheme(
                colorScheme = if (dark) Ntm3OledColorScheme else Ntm3PaperColorScheme,
                typography = buildNtm3Typography(prefs.typographyId),
                content = content,
            )
        }
    }
}
"""
    (ui_dir / "NewsTallyTheme.kt").write_text(theme_kt, encoding="utf-8")

    # 5) Wire AppTab.APPEARANCE in NewsTallyApp.kt (preserving exact PROFILE, AUTHENT, DAYBOOK order guard)
    app_kt = ui_dir / "NewsTallyApp.kt"
    app_text = app_kt.read_text(encoding="utf-8")

    if "APPEARANCE }" not in app_text:
        replace_exact(
            app_kt,
            "ARTICLE, AUTH }",
            "ARTICLE, AUTH, APPEARANCE }",
            "AppTab enum append APPEARANCE",
        )

    app_text = app_kt.read_text(encoding="utf-8")
    if "NewsTallyAppearanceStore.init(context)" not in app_text:
        replace_exact(
            app_kt,
            "    var themeMode by remember { mutableStateOf(\"system\") }",
            """    remember(context) { NewsTallyAppearanceStore.init(context); true }
    var themeMode by remember { mutableStateOf(NewsTallyAppearanceStore.state.value.themeMode) }""",
            "Initialize NewsTallyAppearanceStore",
        )

    app_text = app_kt.read_text(encoding="utf-8")
    if "NewsTallyAppearanceStore.setThemeMode(context, mode)" not in app_text:
        replace_exact(
            app_kt,
            """                    onThemeModeChange = { mode ->
                        themeMode = mode
                        scope.launch { runCatching { NativeSettingsStore.setThemeMode(context, mode) } }
                    },""",
            """                    onThemeModeChange = { mode ->
                        themeMode = mode
                        NewsTallyAppearanceStore.setThemeMode(context, mode)
                        scope.launch { runCatching { NativeSettingsStore.setThemeMode(context, mode) } }
                    },""",
            "Sync onThemeModeChange with NewsTallyAppearanceStore",
        )

    app_text = app_kt.read_text(encoding="utf-8")
    if "tab == AppTab.APPEARANCE" not in app_text:
        replace_exact(
            app_kt,
            "tab == AppTab.AUTH || tab == AppTab.AUTHENT",
            "tab == AppTab.AUTH || tab == AppTab.AUTHENT || tab == AppTab.APPEARANCE",
            "isProfileSubpage include APPEARANCE",
        )

    app_text = app_kt.read_text(encoding="utf-8")
    if "\"appearance\" -> tab = AppTab.APPEARANCE" not in app_text:
        replace_exact(
            app_kt,
            """                                            "widgets" -> tab = AppTab.WIDGETS""",
            """                                            "appearance" -> tab = AppTab.APPEARANCE
                                            "widgets" -> tab = AppTab.WIDGETS""",
            "onOpenDestination appearance route",
        )

    app_text = app_kt.read_text(encoding="utf-8")
    if "AppTab.APPEARANCE -> NativeAppearanceScreen" not in app_text:
        replace_exact(
            app_kt,
            """                            AppTab.WIDGETS -> NativeWidgetSettingsScreen(activity.applicationContext)""",
            """                            AppTab.APPEARANCE -> NativeAppearanceScreen(
                                context = activity.applicationContext,
                                onBack = { tab = AppTab.PROFILE },
                                onThemeModeChange = onThemeModeChange,
                            )
                            AppTab.WIDGETS -> NativeWidgetSettingsScreen(activity.applicationContext)""",
            "Render NativeAppearanceScreen",
        )

    app_text = app_kt.read_text(encoding="utf-8")
    if "label = { NTText(\"Appearance\"," not in app_text:
        replace_exact(
            app_kt,
            """                        label = { NTText("Widgets", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.WIDGETS,
                        onClick = { navigateTo(AppTab.WIDGETS) },""",
            """                        label = { NTText("Appearance", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.APPEARANCE,
                        onClick = { navigateTo(AppTab.APPEARANCE) },
                        icon = { NativeCategoryGlyph("all", size = 20.dp) },
                    )
                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 46.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("Widgets", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.WIDGETS,
                        onClick = { navigateTo(AppTab.WIDGETS) },""",
            "Drawer Appearance item",
        )

    # 6) Add App Appearance entry right at top of Preferences & Support in NativeProfileHub.kt
    hub_kt = ui_dir / "NativeProfileHub.kt"
    hub_text = hub_kt.read_text(encoding="utf-8")
    if 'destination = "appearance"' not in hub_text:
        replace_exact(
            hub_kt,
            """                ProfileHubLink("Home-screen Widgets", "Search & scrollable Feed widget defaults", icon = Icons.Default.Widgets, accent = Color(0xFF1769E0), destination = "widgets"),""",
            """                ProfileHubLink("App Appearance & Typography", "Theme, 6 font styles (Sharp Grotesk default), icons & density", icon = Icons.Default.Tune, accent = Color(0xFF1769E0), destination = "appearance"),
                ProfileHubLink("Home-screen Widgets", "Search & scrollable Feed widget defaults", icon = Icons.Default.Widgets, accent = Color(0xFF1769E0), destination = "widgets"),""",
            "NativeProfileHub App Appearance row",
        )

    print("Patched NewsTally Android with NTM UI 3.1, Sharp Grotesk (#5) default, 20 custom Canvas icons & NativeAppearanceScreen!")


if __name__ == "__main__":
    main()
