#!/usr/bin/env python3
"""Patch NewsTally private main to fetch Daybook editions directly from Backblaze B2 via newstally-api."""

from pathlib import Path
import sys


def replace_exact(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if new in text:
        print(f"[skip] {label}: already applied")
        return
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected 1 match in {path}, found {count}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"[ok]   {label}")


def patch_daybook_snapshot(root: Path) -> None:
    path = root / "src" / "components" / "DaybookHomeSnapshot.jsx"
    old_block = """      // The static edition list is the canonical homepage source and avoids
      // an unnecessary 404/D1 request to the public article API.
      try {
        const response = await fetch('/daybook/editions.json', {
          signal:controller.signal,
          headers:{ accept:'application/json' },
        })
        if (response.ok) payload = await response.json()
      } catch {
        // Try the dynamic endpoint only when the static file is unavailable.
      }
      if (!Array.isArray(payload?.editions) || !payload.editions.length) {
        try {
          const apiBase = String(import.meta.env.VITE_NEWS_API_URL || 'https://newstally-api.newstallyofficial.workers.dev').replace(/\\/+$/, '')
          const response = await fetch(apiBase + '/daybook/editions', {
            signal:controller.signal,
            headers:{ accept:'application/json' },
          })
          if (response.ok) payload = await response.json()
        } catch {
          // Keep the homepage usable if the optional API is unavailable.
        }
      }"""
    new_block = """      // Fetch the live Daybook index directly from Backblaze B2 via newstally-api
      // so newly published editions appear immediately without rebuilding the site.
      const apiBase = String(import.meta.env.VITE_NEWS_API_URL || 'https://newstally-api.newstallyofficial.workers.dev').replace(/\\/+$/, '')
      try {
        const response = await fetch(apiBase + '/daybook/editions', {
          signal:controller.signal,
          headers:{ accept:'application/json' },
        })
        if (response.ok) payload = await response.json()
      } catch {
        // Fall back to the proxied site endpoint when the API origin is unreachable.
      }
      if (!Array.isArray(payload?.editions) || !payload.editions.length) {
        try {
          const response = await fetch('/daybook/editions.json', {
            signal:controller.signal,
            headers:{ accept:'application/json' },
          })
          if (response.ok) payload = await response.json()
        } catch {
          // Keep the homepage usable if Daybook is temporarily unavailable.
        }
      }"""
    replace_exact(path, old_block, new_block, "DaybookHomeSnapshot.jsx B2-first fetch")


def patch_netlify_toml(root: Path) -> None:
    path = root / "netlify.toml"
    old_block = """[[redirects]]
  from = "/*"
  to = "/index.html"
  status = 200"""
    new_block = """# Serve Daybook editions directly from Backblaze B2 via newstally-api.
# force = true ensures existing Android APKs and fallback fetches always see live B2 editions.
[[redirects]]
  from = "/daybook/editions.json"
  to = "https://newstally-api.newstallyofficial.workers.dev/daybook/editions"
  status = 200
  force = true

[[redirects]]
  from = "/daybook/:date/article-payload.en.json"
  to = "https://newstally-api.newstallyofficial.workers.dev/daybook/:date"
  status = 200
  force = true

[[redirects]]
  from = "/*"
  to = "/index.html"
  status = 200"""
    replace_exact(path, old_block, new_block, "netlify.toml Daybook B2 proxy redirects")


def patch_daybook_test(root: Path) -> None:
    path = root / "src" / "__tests__" / "daybookSyncFixes.test.js"
    old_line = "    expect(daybook).toContain(\"fetch('/daybook/editions.json'\")"
    new_line = "    expect(daybook).toContain(\"fetch(apiBase + '/daybook/editions'\")\n    expect(daybook).toContain(\"fetch('/daybook/editions.json'\")"
    replace_exact(path, old_line, new_line, "daybookSyncFixes.test.js B2 primary assertion")


def patch_news_open_comment(root: Path) -> None:
    path = root / "src" / "pages" / "NewsOpen.jsx"
    old_block = """        // Daybook is an editorial archive, not a D1/Firestore feed article.
        // Fall back to the versioned static English payload when the dedicated API
        // route has not yet been deployed or is temporarily unavailable."""
    new_block = """        // Daybook is stored directly in Backblaze B2 and served via /article/daybook-YYYYMMDD.
        // Fall back to the proxied B2 edition route if the primary article call fails."""
    replace_exact(path, old_block, new_block, "NewsOpen.jsx Daybook B2 comment")


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_daybook_b2.py <repo-root>")
    root = Path(sys.argv[1]).resolve()
    patch_daybook_snapshot(root)
    patch_netlify_toml(root)
    patch_daybook_test(root)
    patch_news_open_comment(root)
    print("Daybook B2 patch applied successfully.")


if __name__ == "__main__":
    main()
