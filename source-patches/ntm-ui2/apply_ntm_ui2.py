#!/usr/bin/env python3
"""Apply the additive NTM UI 2 polish to a private NewsTally source checkout."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1]).resolve()

def read(rel):
    path = root / rel
    if not path.is_file():
        raise SystemExit(f"Required source file is missing: {rel}")
    return path, path.read_text(encoding="utf-8")

def write(path, content):
    path.write_text(content, encoding="utf-8")

def replace_once(text, old, new, label):
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return text.replace(old, new, 1)

def replace_block(text, pattern, replacement, label):
    updated, count = re.subn(pattern, lambda _: replacement, text, count=1, flags=re.S)
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one block, found {count}")
    return updated

# 1) Versioned Android design tokens.
p, s = read("native-android/ntm-design/src/main/java/in/newstally/ntmdesign/NtmDesignTheme.kt")
s = replace_once(s, 'const val NtmDesignVersion = "1.0.0"', 'const val NtmDesignVersion = "2.0.0"', "NTM design version")
colors = """object NtmColors {
    // NewsTally brand: confident blue, deep navy and neutral editorial paper.
    val Brand = Color(0xFF1769E0)
    val BrandStrong = Color(0xFF104FAF)
    val BrandSoft = Color(0xFFE7F0FF)
    val LightCanvas = Color(0xFFF6F8FC)
    val LightSurface = Color(0xFFFFFFFF)
    val LightSurfaceMuted = Color(0xFFEEF3F9)
    val LightInk = Color(0xFF102035)
    val LightMuted = Color(0xFF53657B)
    val LightRule = Color(0xFFDFE7F0)
    val LightBreaking = Color(0xFFC62828)
    val DarkCanvas = Color(0xFF091421)
    val DarkSurface = Color(0xFF111C2B)
    val DarkSurfaceMuted = Color(0xFF1B2A3D)
    val DarkInk = Color(0xFFF1F5FB)
    val DarkMuted = Color(0xFFAAB8CA)
    val DarkRule = Color(0xFF2A3A50)
    val DarkBrand = Color(0xFF84B8FF)
    val DarkBrandSoft = Color(0xFF203E63)
    val DarkBreaking = Color(0xFFFF8585)
}"""
s = replace_block(s, r"object NtmColors \{[\s\S]*?\n\}", colors, "NTM color tokens")
spacing = """object NtmSpacing {
    val Xs = 4.dp
    val Sm = 8.dp
    val Md = 12.dp
    val Lg = 16.dp
    val Xl = 24.dp
    val Xxl = 28.dp
    val Xxxl = 36.dp
}"""
s = replace_block(s, r"object NtmSpacing \{[\s\S]*?\n\}", spacing, "NTM spacing tokens")
radii = """object NtmRadii {
    val Xs = 6.dp
    val Sm = 10.dp
    val Md = 14.dp
    val Lg = 18.dp
    val Xl = 24.dp
}"""
s = replace_block(s, r"object NtmRadii \{[\s\S]*?\n\}", radii, "NTM shape tokens")
typography = """private val NtmTypography = Typography(
    displayLarge = TextStyle(fontSize = 36.sp, lineHeight = 42.sp, fontWeight = FontWeight.Bold, letterSpacing = (-0.9).sp),
    displayMedium = TextStyle(fontSize = 32.sp, lineHeight = 38.sp, fontWeight = FontWeight.Bold, letterSpacing = (-0.7).sp),
    headlineLarge = TextStyle(fontSize = 29.sp, lineHeight = 36.sp, fontWeight = FontWeight.Bold, letterSpacing = (-0.65).sp),
    headlineMedium = TextStyle(fontSize = 25.sp, lineHeight = 32.sp, fontWeight = FontWeight.Bold, letterSpacing = (-0.5).sp),
    headlineSmall = TextStyle(fontSize = 22.sp, lineHeight = 29.sp, fontWeight = FontWeight.Bold, letterSpacing = (-0.3).sp),
    titleLarge = TextStyle(fontSize = 21.sp, lineHeight = 28.sp, fontWeight = FontWeight.Bold, letterSpacing = (-0.2).sp),
    titleMedium = TextStyle(fontSize = 18.sp, lineHeight = 25.sp, fontWeight = FontWeight.SemiBold),
    titleSmall = TextStyle(fontSize = 16.sp, lineHeight = 23.sp, fontWeight = FontWeight.SemiBold),
    bodyLarge = TextStyle(fontSize = 17.sp, lineHeight = 28.sp, fontWeight = FontWeight.Normal),
    bodyMedium = TextStyle(fontSize = 15.sp, lineHeight = 24.sp, fontWeight = FontWeight.Normal),
    bodySmall = TextStyle(fontSize = 13.sp, lineHeight = 20.sp, fontWeight = FontWeight.Normal),
    labelLarge = TextStyle(fontSize = 13.sp, lineHeight = 18.sp, fontWeight = FontWeight.SemiBold, letterSpacing = 0.2.sp),
    labelMedium = TextStyle(fontSize = 12.sp, lineHeight = 16.sp, fontWeight = FontWeight.SemiBold, letterSpacing = 0.2.sp),
    labelSmall = TextStyle(fontSize = 11.sp, lineHeight = 15.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.35.sp),
)"""
s = replace_block(s, r"private val NtmTypography = Typography\([\s\S]*?\n\)", typography, "NTM typography")
write(p, s)

# 2) Reusable components: accessible touch targets, quieter category tabs.
p, s = read("native-android/ntm-design/src/main/java/in/newstally/ntmdesign/NtmComponents.kt")
s = replace_once(s, "import androidx.compose.foundation.layout.height\n", "import androidx.compose.foundation.layout.height\nimport androidx.compose.foundation.layout.heightIn\n", "heightIn import")
s = replace_once(s, ".size(44.dp)", ".size(48.dp)", "NTM icon-action touch target")
s = replace_once(
    s,
    ".clickable(role = Role.Tab, onClick = onClick)\n            .padding(horizontal = 9.dp, vertical = 9.dp),",
    ".clickable(role = Role.Tab, onClick = onClick)\n            .heightIn(min = 48.dp)\n            .padding(horizontal = 10.dp, vertical = 11.dp),",
    "NTM category tab touch target",
)
write(p, s)

# 3) Refine For You story surfaces. All ranking, actions and feed behaviour remain untouched.
p, s = read("native-android/app/src/main/java/in/newstally/app/ui/NativeForYouScreen.kt")
s = replace_once(s, "import androidx.compose.foundation.clickable\n", "import androidx.compose.foundation.BorderStroke\nimport androidx.compose.foundation.clickable\n", "story card border import")
start = s.index("private fun NativeForYouStoryCard(")
tail = s[start:]
old_card = """    Card(
        modifier = Modifier.fillMaxWidth(),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
        elevation = CardDefaults.cardElevation(defaultElevation = 1.dp),
    ) {"""
new_card = """    Card(
        modifier = Modifier.fillMaxWidth(),
        shape = MaterialTheme.shapes.large,
        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
    ) {"""
tail = replace_once(tail, old_card, new_card, "For You story-card surface")
s = s[:start] + tail
write(p, s)

# 4) Align native navigation sizing and header with the NTM UI 2 touch/readability scale.
p, s = read("native-android/app/src/main/java/in/newstally/app/ui/NewsTallyApp.kt")
start = s.index("@Composable\nprivate fun CompactBottomNavigation(")
end = s.index("@Composable\nprivate fun RowScope.CompactNavigationItem(", start)
nav = s[start:end]
nav = replace_once(nav, ".height(60.dp)", ".height(64.dp)", "bottom navigation height")
s = s[:start] + nav + s[end:]

start = s.index("@Composable\nprivate fun RowScope.CompactNavigationItem(")
end = s.index("private val homeCategories", start)
item = s[start:end]
item = replace_once(item, ".padding(vertical = 5.dp)", ".padding(vertical = 8.dp).heightIn(min = 48.dp)", "bottom navigation tap target")
item = replace_once(item, "fontSize = 10.sp", "fontSize = 11.sp", "bottom navigation label size")
item = replace_once(item, "lineHeight = 12.sp", "lineHeight = 14.sp", "bottom navigation label line-height")
item = replace_once(item, "Modifier.size(21.dp)", "Modifier.size(22.dp)", "bottom navigation icon size")
s = s[:start] + item + s[end:]

start = s.index("@Composable\nprivate fun BrandHeader(")
end = s.index("@Composable\nfun NativeCategoryTab(", start)
header = s[start:end]
header = replace_once(header, ".height(56.dp)", ".height(60.dp)", "native brand header height")
s = s[:start] + header + s[end:]
write(p, s)

# 5) Keep a written component contract beside the native implementation.
docs = root / "native-android/docs"
docs.mkdir(parents=True, exist_ok=True)
doc_path = docs / "NTM_UI_2.md"
if doc_path.exists():
    raise SystemExit("NTM UI 2 design doc already exists; refusing to overwrite.")
doc_path.write_text("""# NTM UI 2 — Native Android design contract

## Product and brand
NTM UI 2 is an additive visual evolution of NewsTally's native Kotlin/Compose app.
Keep the existing NewsTally blue and deep-navy identity, current wordmark artwork,
content APIs and user data. Do not replace the logo or invent a different brand mark.

## Visual system
- Light canvas: #F6F8FC; white reading surfaces; dark ink #102035.
- Brand blue: #1769E0; deep blue #104FAF; breaking-news red #C62828.
- Dark canvas: #091421; surface #111C2B; primary text #F1F5FB.
- Rounded surfaces: 14–24dp; story cards use a quiet 1dp outline and no heavy shadow.
- Spacing is based on 4dp units; article body uses 17sp / 28sp and UI labels remain compact.
- Touch targets for icon actions and category tabs are at least 48dp.

## Screen behaviour
- Home keeps category filters, featured/Top Stories, For You ranking, local edition,
  developing-story clusters, trending topics, daybook and paginated article feed.
- Primary navigation remains Home, Live, Search, NTquick and More; Search stays
  in the centre position. Existing drawer destinations remain reachable.
- Search, article detail, saved library, reading history, notifications, profile,
  alerts, AI, translation, video, weather, education and widgets keep their current
  routes and data contracts.
- Article reading remains cache-first where supported, preserves font scaling,
  speech, save/share, related stories and back-to-origin navigation.
- Existing system theme preference and user-selected light/dark/system modes remain.

## Accessibility and performance
- Preserve TalkBack descriptions, scalable sp typography and keyboard/system-back flows.
- Honour system reduced-animation preferences.
- Prefer flat surfaces, restrained shadows and no new blur on scrolling story cards.
- Do not add network dependencies, image downloads, permissions or background polling
  as part of this visual-only change.

## Acceptance checks
- Android app and design module compile.
- Light/dark/system themes render correctly.
- Search remains the middle bottom-nav destination.
- Existing screens and actions remain present; no route, data model or API is removed.
- Verify compact phone, tablet/foldable and large-display layouts before release.
""", encoding="utf-8")

# Sanity assertions prevent a "successful" run if any requested contract is missing.
theme_path = root / "native-android/ntm-design/src/main/java/in/newstally/ntmdesign/NtmDesignTheme.kt"
theme_text = theme_path.read_text(encoding="utf-8")
assert 'NtmDesignVersion = "2.0.0"' in theme_text
assert "Color(0xFF1769E0)" in theme_text
assert "Color(0xFF091421)" in theme_text
assert "fontSize = 17.sp, lineHeight = 28.sp" in theme_text
app_text = (root / "native-android/app/src/main/java/in/newstally/app/ui/NewsTallyApp.kt").read_text(encoding="utf-8")
nav_text = app_text[app_text.index("@Composable\nprivate fun CompactBottomNavigation("):app_text.index("@Composable\nprivate fun RowScope.CompactNavigationItem(")]
assert nav_text.index('"Search"') > nav_text.index('"Live"') and nav_text.index('"Search"') < nav_text.index('"NTquick"')
assert "NTM UI 2" in doc_path.read_text(encoding="utf-8")
print("NTM UI 2 Android source patch applied and static acceptance checks passed.")
