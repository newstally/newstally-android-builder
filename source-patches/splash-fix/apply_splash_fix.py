#!/usr/bin/env python3
"""Fix NewsTally Android splash screen logo scaling and Android 12+ circular safe-zone framing."""

from pathlib import Path
import shutil
import sys


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_splash_fix.py <private-repo-root>")

    repo = Path(sys.argv[1]).resolve()
    res = repo / "native-android" / "app" / "src" / "main" / "res"
    if not res.is_dir():
        raise SystemExit(f"Android res directory not found: {res}")

    patch_dir = Path(__file__).resolve().parent
    src_png = patch_dir / "newstally_wordmark.png"
    if not src_png.is_file():
        raise SystemExit(f"Missing splash PNG asset: {src_png}")

    # 1. Replace the 1200x294 (4.08:1) splash wordmark with a crisp 1080x1080 transparent RGBA square
    #    where the official black/navy NewsTally wordmark is centered inside the Android 12+ circular safe zone.
    dst_png = res / "drawable-nodpi" / "newstally_wordmark.png"
    dst_png.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src_png, dst_png)
    print(f"Updated {dst_png.relative_to(repo)} ({dst_png.stat().st_size} bytes)")

    # 2. Remove the 24dp inset so the 1:1 square splash asset fills the SplashScreen icon slot cleanly
    #    without shrinking or aspect distortion on any Android API level.
    splash_xml = res / "drawable" / "newstally_splash_logo.xml"
    splash_content = """<?xml version="1.0" encoding="utf-8"?>
<inset xmlns:android="http://schemas.android.com/apk/res/android"
    android:drawable="@drawable/newstally_wordmark"
    android:insetLeft="0dp"
    android:insetTop="0dp"
    android:insetRight="0dp"
    android:insetBottom="0dp" />
"""
    splash_xml.write_text(splash_content, encoding="utf-8")
    print(f"Updated {splash_xml.relative_to(repo)}")

    # 3. Remove redundant windowSplashScreenIconBackgroundColor (#FFFFFF on #FFFFFF) in light and night themes
    #    so Android 12+ uses the larger 288dp icon slot (192dp circle) instead of the smaller 240dp slot (160dp circle).
    redundant_line = '        <item name="windowSplashScreenIconBackgroundColor">#FFFFFF</item>\n'
    for rel in ("values/themes.xml", "values-night/themes.xml"):
        theme_path = res / rel
        if not theme_path.is_file():
            raise SystemExit(f"Missing theme file: {theme_path}")
        original = theme_path.read_text(encoding="utf-8")
        if redundant_line in original:
            updated = original.replace(redundant_line, "", 1)
            theme_path.write_text(updated, encoding="utf-8")
            print(f"Removed redundant icon background in {theme_path.relative_to(repo)}")
        else:
            print(f"No redundant icon background in {theme_path.relative_to(repo)}")

        # Guard invariants expected by build-android.yml
        final_text = theme_path.read_text(encoding="utf-8")
        for needle in (
            'parent="Theme.SplashScreen"',
            '<item name="windowSplashScreenBackground">#FFFFFF</item>',
            '<item name="windowSplashScreenAnimatedIcon">@drawable/newstally_splash_logo</item>',
            '<item name="postSplashScreenTheme">@style/Theme.NewsTally</item>',
        ):
            if needle not in final_text:
                raise SystemExit(f"{theme_path}: missing required splash attribute: {needle}")

    print("Splash screen logo fix applied cleanly.")


if __name__ == "__main__":
    main()
