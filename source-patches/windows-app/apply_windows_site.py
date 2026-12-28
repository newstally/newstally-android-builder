#!/usr/bin/env python3
"""Add the standalone /app Windows download page, redirects, and tests to newstallyv1."""
from pathlib import Path
import shutil
import sys


WIN_NETLIFY_REDIRECTS = """# Stable Windows MSIX download URLs; large packages stay on GitHub Releases (never overriding /releases/latest).
[[redirects]]
  from = "/downloads/NewsTally-Windows-x64.msix"
  to = "https://github.com/newstally/newstally-android-builder/releases/download/newstally-windows-v1.0.0.0/NewsTally-Windows-x64.msix"
  status = 302
  force = true

[[redirects]]
  from = "/downloads/NewsTally-Windows-arm64.msix"
  to = "https://github.com/newstally/newstally-android-builder/releases/download/newstally-windows-v1.0.0.0/NewsTally-Windows-arm64.msix"
  status = 302
  force = true

[[redirects]]
  from = "/downloads/NewsTally-Windows.msixbundle"
  to = "https://github.com/newstally/newstally-android-builder/releases/download/newstally-windows-v1.0.0.0/NewsTally-Windows.msixbundle"
  status = 302
  force = true

"""

WIN_PUBLIC_REDIRECTS = """/downloads/NewsTally-Windows-x64.msix https://github.com/newstally/newstally-android-builder/releases/download/newstally-windows-v1.0.0.0/NewsTally-Windows-x64.msix 302
/downloads/NewsTally-Windows-arm64.msix https://github.com/newstally/newstally-android-builder/releases/download/newstally-windows-v1.0.0.0/NewsTally-Windows-arm64.msix 302
/downloads/NewsTally-Windows.msixbundle https://github.com/newstally/newstally-android-builder/releases/download/newstally-windows-v1.0.0.0/NewsTally-Windows.msixbundle 302

"""


def replace_once(text: str, old: str, new: str, label: str) -> str:
    if new in text:
        return text
    count = text.count(old)
    if count != 1:
        raise ValueError(f"Expected exactly 1 occurrence for {label}, found {count}")
    return text.replace(old, new, 1)


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: apply_windows_site.py <private-repo-dir>", file=sys.stderr)
        return 2

    patch_dir = Path(__file__).resolve().parent
    repo_dir = Path(sys.argv[1]).resolve()

    # Copy new page, stylesheet, and test
    shutil.copy2(patch_dir / "WindowsAppPage.jsx", repo_dir / "src" / "pages" / "WindowsAppPage.jsx")
    shutil.copy2(patch_dir / "WindowsAppPage.css", repo_dir / "src" / "pages" / "WindowsAppPage.css")
    shutil.copy2(patch_dir / "windowsAppPage.test.js", repo_dir / "src" / "__tests__" / "windowsAppPage.test.js")

    # Patch src/App.jsx
    app_path = repo_dir / "src" / "App.jsx"
    app_src = app_path.read_text(encoding="utf-8")
    app_src = replace_once(
        app_src,
        "import AppDownloadPage from './pages/AppDownloadPage'",
        "import AppDownloadPage from './pages/AppDownloadPage'\nimport WindowsAppPage from './pages/WindowsAppPage'",
        "WindowsAppPage import",
    )
    app_src = replace_once(
        app_src,
        "  const isAppDownloadPage = currentPath === '/apk'",
        "  const isAppDownloadPage = currentPath === '/apk' || currentPath === '/app'",
        "isAppDownloadPage standalone check",
    )
    app_src = replace_once(
        app_src,
        '          <Route path="/apk"                     element={<AppDownloadPage />} />',
        '          <Route path="/apk"                     element={<AppDownloadPage />} />\n          {/* Official NewsTally Windows app download page — outside locale prefixes. */}\n          <Route path="/app"                     element={<WindowsAppPage />} />',
        "/app route registration",
    )
    app_path.write_text(app_src, encoding="utf-8")

    # Patch netlify.toml
    netlify_path = repo_dir / "netlify.toml"
    netlify_src = netlify_path.read_text(encoding="utf-8")
    if 'from = "/downloads/NewsTally-Windows-x64.msix"' not in netlify_src:
        catch_all = '[[redirects]]\n  from = "/*"'
        if netlify_src.count(catch_all) != 1:
            raise ValueError("Expected single /* catch-all in netlify.toml")
        netlify_src = netlify_src.replace(catch_all, WIN_NETLIFY_REDIRECTS + catch_all, 1)
        netlify_path.write_text(netlify_src, encoding="utf-8")

    # Patch public/_redirects
    redirects_path = repo_dir / "public" / "_redirects"
    redirects_src = redirects_path.read_text(encoding="utf-8")
    if "/downloads/NewsTally-Windows-x64.msix" not in redirects_src:
        spa_rule = "/*  /index.html  200"
        if redirects_src.count(spa_rule) != 1:
            raise ValueError("Expected single SPA catch-all in public/_redirects")
        redirects_src = redirects_src.replace(spa_rule, WIN_PUBLIC_REDIRECTS + spa_rule, 1)
        redirects_path.write_text(redirects_src, encoding="utf-8")

    print("Applied /app Windows download page, redirects, and tests successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
