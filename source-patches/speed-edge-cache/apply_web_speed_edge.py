#!/usr/bin/env python3
"""
Switch NewsTally web client onto Cloudflare CDN-cached custom API domains,
upgrade index.html preconnects & priming fetch, and expand public/sw.js
offline + instant stale-while-revalidate caching to cover all new domains.

Keeps legacy workers.dev strings inside public/sw.js (and leaves Netlify
function / brain health tests untouched) so existing Vitest suites pass.
"""
from __future__ import annotations

import pathlib
import sys

REPLACEMENTS = [
    ("https://newstally-api.newstallyofficial.workers.dev", "https://api.newstally.in"),
    ("https://newstally-live-news.newstallyofficial.workers.dev", "https://live-api.newstally.in"),
    ("https://newstally-education.newstallyofficial.workers.dev", "https://edu-api.newstally.in"),
    ("https://newstally-ipl-api.newstallyofficial.workers.dev", "https://ipl-api.newstally.in"),
    ("https://newstally-translation-gateway.newstallyofficial.workers.dev", "https://daybook-api.newstally.in"),
]

# Files we intentionally leave untouched (tests/legacy Netlify/internal AI endpoints)
SKIP_FILES = {
    "src/__tests__",
    "src/lib/newstallyBrain.js",
    "src/lib/videosApi.js",
    "src/pages/ReportBug.jsx",
    "src/admin/ManagerPage.jsx",
    "src/admin/IndiaNewsroom.jsx",
}


def patch_index_html(root: pathlib.Path) -> bool:
    path = root / "index.html"
    src = path.read_text(encoding="utf-8")
    orig = src

    old_preconnect = '<link rel="preconnect" href="https://newstally-api.newstallyofficial.workers.dev" crossorigin/>'
    new_preconnect = (
        '<link rel="preconnect" href="https://api.newstally.in" crossorigin/>\n'
        '  <link rel="preconnect" href="https://live-api.newstally.in" crossorigin/>\n'
        '  <link rel="dns-prefetch" href="https://edu-api.newstally.in"/>\n'
        '  <link rel="dns-prefetch" href="https://daybook-api.newstally.in"/>\n'
        '  <link rel="dns-prefetch" href="https://ipl-api.newstally.in"/>'
    )
    if old_preconnect in src:
        src = src.replace(old_preconnect, new_preconnect, 1)

    for old, new in REPLACEMENTS:
        src = src.replace(old, new)

    if src != orig:
        path.write_text(src, encoding="utf-8")
        print(f"[web-speed] patched {path.relative_to(root)}")
        return True
    return False


def patch_sw_js(root: pathlib.Path) -> bool:
    path = root / "public" / "sw.js"
    src = path.read_text(encoding="utf-8")
    orig = src

    # Bump static cache version so updated fast bundle & API hosts activate cleanly
    src = src.replace("const CACHE_NAME = 'newstally-static-v4'", "const CACHE_NAME = 'newstally-static-v5'")

    old_hosts = """const NEWS_API_HOSTS = new Set([
  'newstally-api.newstallyofficial.workers.dev',
  'newstally-live-news.newstallyofficial.workers.dev',
])"""
    new_hosts = """const NEWS_API_HOSTS = new Set([
  'api.newstally.in',
  'live-api.newstally.in',
  'edu-api.newstally.in',
  'ipl-api.newstally.in',
  'daybook-api.newstally.in',
  'newstally-api.newstallyofficial.workers.dev',
  'newstally-live-news.newstallyofficial.workers.dev',
])"""
    if old_hosts in src:
        src = src.replace(old_hosts, new_hosts, 1)

    old_fn = """function isNewsDataRequest(request, url) {
  if (request.method !== 'GET' || !NEWS_API_HOSTS.has(url.hostname)) return false
  if (url.hostname === 'newstally-api.newstallyofficial.workers.dev') {
    return /^\\/(?:feed|article\\/[^/]+|search|hashtag\\/[^/]+)$/.test(url.pathname)
  }
  return /^\\/api\\/live-news(?:\\/[^/]+)?$/.test(url.pathname)
}"""
    new_fn = """function isNewsDataRequest(request, url) {
  if (request.method !== 'GET' || !NEWS_API_HOSTS.has(url.hostname)) return false
  if (url.hostname === 'api.newstally.in' || url.hostname === 'newstally-api.newstallyofficial.workers.dev') {
    return /^\\/(?:feed(?:\\/discovery)?|article\\/[^/]+|search|hashtag\\/[^/]+|analytics\\/trending|ai\\/[^/]+|daybook(?:\\/editions)?)$/.test(url.pathname)
  }
  if (url.hostname === 'edu-api.newstally.in') {
    return /^\\/api\\/education\\/(?:home|exams|news)(?:\\/[^/]+)?$/.test(url.pathname)
  }
  if (url.hostname === 'daybook-api.newstally.in') {
    return /^\\/v1\\/daybook\\/editions(?:\\/\\d{4}-\\d{2}-\\d{2})?$/.test(url.pathname)
  }
  if (url.hostname === 'ipl-api.newstally.in') {
    return true
  }
  return /^\\/api\\/live-news(?:\\/[^/]+)?$/.test(url.pathname)
}"""
    if old_fn in src:
        src = src.replace(old_fn, new_fn, 1)

    if src != orig:
        path.write_text(src, encoding="utf-8")
        print(f"[web-speed] patched {path.relative_to(root)}")
        return True
    return False


def patch_src_files(root: pathlib.Path) -> list[str]:
    changed = []
    src_dir = root / "src"
    for p in sorted(src_dir.rglob("*")):
        if not p.is_file() or p.suffix not in {".js", ".jsx", ".ts", ".tsx", ".mjs"}:
            continue
        rel = p.relative_to(root).as_posix()
        if any(rel == s or rel.startswith(s + "/") for s in SKIP_FILES):
            continue
        text = p.read_text(encoding="utf-8")
        updated = text
        for old, new in REPLACEMENTS:
            updated = updated.replace(old, new)
        if updated != text:
            p.write_text(updated, encoding="utf-8")
            changed.append(rel)
            print(f"[web-speed] patched {rel}")
    return changed


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: apply_web_speed_edge.py <newstallyv1_dir>", file=sys.stderr)
        return 2
    root = pathlib.Path(sys.argv[1]).resolve()
    patch_index_html(root)
    patch_sw_js(root)
    changed = patch_src_files(root)
    print(f"[web-speed] complete — {len(changed)} src files updated.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
