#!/usr/bin/env python3
"""
Patch NewsTally website:
1. Replace Cloudflare/B2 article translation gateway calls with free unlimited client-side Google Translate.
2. Convert dark mode from blue-slate to true OLED black (#000000) with neutral charcoal surfaces.
"""

from pathlib import Path
import shutil
import sys


def replace_exact(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{path.name}: expected 1 match for [{label}], found {count}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_site_black_gtrans.py <private-repo-root>")

    repo = Path(sys.argv[1]).resolve()
    patch_dir = Path(__file__).resolve().parent

    # 1. Install src/lib/freeGoogleTranslate.js
    lib_dir = repo / "src" / "lib"
    lib_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(patch_dir / "freeGoogleTranslate.js", lib_dir / "freeGoogleTranslate.js")
    print("Installed src/lib/freeGoogleTranslate.js")

    # 2. Switch NewsOpen.jsx from B2 gateway to free Google Translate
    news_open = repo / "src" / "pages" / "NewsOpen.jsx"
    if not news_open.is_file():
        raise SystemExit(f"Missing {news_open}")
    text = news_open.read_text(encoding="utf-8")
    if "freeGoogleTranslate" not in text:
        # Add import after first React import
        first_import_end = text.index("\n") + 1
        text = text[:first_import_end] + "import { translateArticleFree } from '../lib/freeGoogleTranslate'\n" + text[first_import_end:]
        news_open.write_text(text, encoding="utf-8")

    replace_exact(
        news_open,
        """  useEffect(() => {
    let active = true
    if (!item || readerLanguage === 'original') {
      setTranslationData(null)
      setTranslationStatus('idle')
      return () => { active = false }
    }
    setTranslationData(null)
    setTranslationStatus('loading')
    const articleId = String(item.id || id || '')
    fetch('https://newstally-translation-gateway.newstallyofficial.workers.dev/v1/articles/' + encodeURIComponent(articleId) + '?lang=' + encodeURIComponent(readerLanguage))
      .then(async response => {
        const data = await response.json().catch(() => ({}))
        if (!response.ok) throw new Error(data.error || 'translation_unavailable')
        return data
      })
      .then(data => {
        if (!active) return
        setTranslationData(data)
        setTranslationStatus('ready')
      })
      .catch(() => {
        if (!active) return
        setTranslationStatus('unavailable')
      })
    return () => { active = false }
  }, [item?.id, id, readerLanguage])""",
        """  useEffect(() => {
    let active = true
    const controller = new AbortController()
    if (!item || readerLanguage === 'original') {
      setTranslationData(null)
      setTranslationStatus('idle')
      return () => { active = false; controller.abort() }
    }
    setTranslationData(null)
    setTranslationStatus('loading')
    const articleId = String(item.id || id || '')
    const rawBody = [item.fullArticle, item.full_article, item.articleText, item.article, item.content, item.description]
      .find(value => typeof value === 'string' && value.trim()) || ''
    const rawSummary = String(item.summary || item.excerpt || item.brief || '').trim()
    translateArticleFree({
      articleId,
      title: String(item.title || ''),
      summary: rawSummary,
      body: rawBody,
      targetLanguage: readerLanguage,
      signal: controller.signal,
    })
      .then(data => {
        if (!active || !data) return
        setTranslationData(data)
        setTranslationStatus('ready')
      })
      .catch(() => {
        if (!active) return
        setTranslationStatus('unavailable')
      })
    return () => { active = false; controller.abort() }
  }, [item?.id, id, readerLanguage])""",
        "NewsOpen free Google Translate effect",
    )
    print("Patched src/pages/NewsOpen.jsx")

    # 3. Convert src/index.css dark mode to TRUE OLED BLACK (#000000) with neutral charcoal surfaces
    css = repo / "src" / "index.css"
    css_replacements = [
        ("--m3-bg:                    #101214;", "--m3-bg:                    #000000;"),
        ("--m3-surface:               #15171A;", "--m3-surface:               #0A0A0A;"),
        ("--m3-surface-1:             #1C1F22;", "--m3-surface-1:             #111111;"),
        ("--m3-surface-2:             #22262A;", "--m3-surface-2:             #171717;"),
        ("--m3-surface-3:             #282C30;", "--m3-surface-3:             #1E1E1E;"),
        ("--m3-surface-5:             #32373C;", "--m3-surface-5:             #262626;"),
        ("--m3-surface-variant:       #23262A;", "--m3-surface-variant:       #1A1A1A;"),
        ("--m3-outline-variant:       #2B2E31;", "--m3-outline-variant:       #262626;"),
        ("--border2:    #2B2E31;", "--border2:    #262626;"),
        ("--header-bg:  rgba(21,23,26,0.92);", "--header-bg:  rgba(0,0,0,0.94);"),
        ("--m3-surface-glass: rgba(21,23,26,0.86);", "--m3-surface-glass: rgba(0,0,0,0.88);"),
        ("--m3-primary-container:     #003B8A;", "--m3-primary-container:     #1F1F1F;"),
        ("--m3-success-container:     #12314A;", "--m3-success-container:     #1A1A1A;"),
        (".dh-theme-toggle.is-dark .dh-theme-toggle-track { background: #1a1c2e; border-color: #3a3d5c; }",
         ".dh-theme-toggle.is-dark .dh-theme-toggle-track { background: #171717; border-color: #333333; }"),
    ]
    css_text = css.read_text(encoding="utf-8")
    changed = 0
    for old, new in css_replacements:
        if old in css_text:
            css_text = css_text.replace(old, new)
            changed += 1
    if changed == 0:
        raise SystemExit("No dark mode CSS tokens matched in src/index.css")
    css.write_text(css_text, encoding="utf-8")
    print(f"Patched src/index.css ({changed} dark-mode tokens -> true OLED black)")


if __name__ == "__main__":
    main()
