#!/usr/bin/env python3
"""Switch NewsTally Android dark mode from blue-slate to true OLED black (#000000)."""

from pathlib import Path
import sys


def replace_exact(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{path.name}: expected 1 match for [{label}], found {count}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_android_true_black.py <private-repo-root>")

    repo = Path(sys.argv[1]).resolve()
    ntm_theme = repo / "native-android" / "ntm-design" / "src" / "main" / "java" / "in" / "newstally" / "ntmdesign" / "NtmDesignTheme.kt"
    night_xml = repo / "native-android" / "app" / "src" / "main" / "res" / "values-night" / "themes.xml"
    app_kt = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app" / "ui" / "NewsTallyApp.kt"
    widgets_kt = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app" / "widgets" / "NewsTallyWidgets.kt"
    widget_cfg_kt = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app" / "widgets" / "NewsTallyWidgetConfigActivity.kt"

    # 1. NtmDesignTheme.kt -> pure black OLED palette (zero blue tint on dark surfaces)
    replace_exact(
        ntm_theme,
        """    val DarkCanvas = Color(0xFF091421)
    val DarkSurface = Color(0xFF111C2B)
    val DarkSurfaceMuted = Color(0xFF1B2A3D)
    val DarkInk = Color(0xFFF1F5FB)
    val DarkMuted = Color(0xFFAAB8CA)
    val DarkRule = Color(0xFF2A3A50)
    val DarkBrand = Color(0xFF84B8FF)
    val DarkBrandSoft = Color(0xFF203E63)""",
        """    val DarkCanvas = Color(0xFF000000)
    val DarkSurface = Color(0xFF0A0A0A)
    val DarkSurfaceMuted = Color(0xFF141414)
    val DarkInk = Color(0xFFF5F5F5)
    val DarkMuted = Color(0xFFA3A3A3)
    val DarkRule = Color(0xFF262626)
    val DarkBrand = Color(0xFFE5E5E5)
    val DarkBrandSoft = Color(0xFF1F1F1F)""",
        "NtmColors dark OLED palette",
    )
    replace_exact(
        ntm_theme,
        """    primary = NtmColors.DarkBrand,
    onPrimary = Color(0xFF071A2E),
    secondary = Color(0xFFAACDFA),
    onSecondary = Color(0xFF0D1B2C),""",
        """    primary = NtmColors.DarkBrand,
    onPrimary = Color(0xFF000000),
    secondary = Color(0xFFD4D4D4),
    onSecondary = Color(0xFF000000),""",
        "NtmDarkScheme primary/secondary",
    )
    replace_exact(
        ntm_theme,
        """    primaryContainer = NtmColors.DarkBrandSoft,
    onPrimaryContainer = Color(0xFFDCEBFF),
    secondaryContainer = Color(0xFF202B39),""",
        """    primaryContainer = NtmColors.DarkBrandSoft,
    onPrimaryContainer = Color(0xFFF5F5F5),
    secondaryContainer = Color(0xFF1A1A1A),""",
        "NtmDarkScheme containers",
    )
    print("Patched NtmDesignTheme.kt -> true OLED black")

    # 2. values-night/themes.xml -> pure black window background
    night_text = night_xml.read_text(encoding="utf-8")
    night_text = night_text.replace("#101827", "#000000").replace("#83B2F4", "#FFFFFF")
    night_xml.write_text(night_text, encoding="utf-8")
    print("Patched values-night/themes.xml -> #000000")

    # 3. NewsTallyApp.kt -> pure black system bars backing
    app_text = app_kt.read_text(encoding="utf-8")
    app_text = app_text.replace('if (darkSystemBars) "#121212" else "#F8F9FA"', 'if (darkSystemBars) "#000000" else "#F8F9FA"')
    app_text = app_text.replace('if (darkSystemBars) "#0B0F14" else "#F8F9FA"', 'if (darkSystemBars) "#000000" else "#F8F9FA"')
    app_kt.write_text(app_text, encoding="utf-8")
    print("Patched NewsTallyApp.kt system surfaces -> #000000")

    # 4. Dark widgets -> pure black surface & neutral dividers
    for wf in (widgets_kt, widget_cfg_kt):
        if wf.is_file():
            wt = wf.read_text(encoding="utf-8")
            wt = wt.replace("0xFF121821", "0xFF000000").replace("0xFF263244", "0xFF262626").replace("0xFF0F172A", "0xFF0A0A0A")
            wf.write_text(wt, encoding="utf-8")
            print(f"Patched {wf.name} -> true black dark surface")


if __name__ == "__main__":
    main()
