#!/usr/bin/env python3
"""Remove third-party source names/links from Live News across website and social-meta SSR.
Public source label is consistently 'Internet · NewsTally Desk' (copyright-free original reporting)."""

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


def patch_live_news_list(root: Path) -> None:
    path = root / "src" / "pages" / "LiveNews.jsx"
    old_fn = """function sourceLine(item) {
  const count = Math.max(1, Number(item.sourceCount || 1))
  return (item.sourceLabel || 'Internet') + ' · ' + (item.source_name || 'Publisher') + (count > 1 ? ' +' + (count - 1) : '')
}"""
    new_fn = """function sourceLine() {
  return 'Internet · NewsTally Desk'
}"""
    replace_exact(path, old_fn, new_fn, "LiveNews.jsx sourceLine -> Internet · NewsTally Desk")

    replace_exact(
        path,
        "{item.update_type === 'follow-up' ? t('Follow-up') : item.verificationStatus === 'multi-source' ? t('Cross-referenced') : item.verificationStatus === 'official-source' ? t('Official source') : t('Source linked')}",
        "{item.update_type === 'follow-up' ? t('Follow-up') : t('Original desk report')}",
        "LiveNews.jsx research status label",
    )

    replace_exact(
        path,
        "<span>Every story links to its original source.</span>",
        "<span>Source: Internet · Written originally by NewsTally Desk.</span>",
        "LiveNews.jsx footer note",
    )

    replace_exact(
        path,
        "<p>Internet sources, linked publishers and connected follow-ups. Updates are labelled when they add new reporting.</p>",
        "<p>Source: Internet. Every live article is read, fact-checked and originally rewritten by the NewsTally Desk.</p>",
        "LiveNews.jsx banner copy",
    )


def patch_live_news_article(root: Path) -> None:
    path = root / "src" / "pages" / "LiveNewsArticle.jsx"
    text = path.read_text(encoding="utf-8")
    cit_line = "      citation: (item.sourceUrls || []).map(source => source.url).filter(Boolean),\n"
    if cit_line in text:
        path.write_text(text.replace(cit_line, "", 1), encoding="utf-8")
        print("[ok]   LiveNewsArticle.jsx remove external JSON-LD citations")
    else:
        print("[skip] LiveNewsArticle.jsx remove external JSON-LD citations: already removed")
    replace_exact(
        path,
        "            <span className=\"nt-live-research-label\">{isFollowUp ? t('Follow-up update') : item.verificationStatus === 'multi-source' ? t('Cross-referenced') : item.verificationStatus === 'official-source' ? t('Official source') : t('Source linked')}</span>",
        "            <span className=\"nt-live-research-label\">{isFollowUp ? t('Follow-up update') : t('Original desk report')}</span>",
        "LiveNewsArticle.jsx label",
    )
    replace_exact(
        path,
        "            <strong>{item.author || 'NewsTally desk'}</strong>\n            <span>Published {fullDate(item.created_at)}</span>\n            {item.source_name && <span>{item.sourceLabel || 'Internet'} · {item.source_name}{Number(item.sourceCount || 1) > 1 ? ' +' + (Number(item.sourceCount) - 1) + ' sources' : ''}</span>}",
        "            <strong>NewsTally Desk</strong>\n            <span>Published {fullDate(item.created_at)}</span>\n            <span>Source: Internet</span>",
        "LiveNewsArticle.jsx byline",
    )

    old_panel = """        <section className="nt-live-source-panel">
          <div>
            <span className="nt-live-section-kicker">RESEARCH DESK</span>
            <h2>{t('Sources from the internet')}</h2>
          </div>
          <p className="nt-live-source-note">{item.researchNote || 'This is an original NewsTally summary. Check the linked publisher report for full coverage.'}</p>
          <ol>
            {sources.map((source, index) => (
              <li key={source.url || index}>
                <a href={source.url} target="_blank" rel="noopener noreferrer">
                  {source.source || 'Original publisher'} <span aria-hidden="true">↗</span>
                </a>
                {source.published_at && <time>{fullDate(source.published_at)}</time>}
              </li>
            ))}
          </ol>
        </section>

        <footer className="nt-live-article-source">
          <p>Reporting by <strong>{item.author || 'NewsTally desk'}</strong>. This is an original NewsTally summary based on the linked publisher report; details may be updated as more verified information becomes available.</p>
          <p>Source label: <strong>{item.sourceLabel || 'Internet'}</strong>. Publisher names and links are listed in the research panel above.</p>
          {item.source_url && <p>Primary report: <a href={item.source_url} target="_blank" rel="noopener noreferrer">{item.source_name || 'Read the source report'}</a>. Published by source: {fullDate(publisherDate)}.</p>}
          <Link to="/live">Explore more Live News →</Link>
        </footer>"""

    new_panel = """        <section className="nt-live-source-panel">
          <div>
            <span className="nt-live-section-kicker">NEWSTALLY DESK</span>
            <h2>{t('Source: Internet')}</h2>
          </div>
          <p className="nt-live-source-note">Source: Internet. This report is written originally by the NewsTally Desk from open internet facts without copying third-party article text.</p>
        </section>

        <footer className="nt-live-article-source">
          <p>Reporting by <strong>NewsTally Desk</strong> · Source: <strong>Internet</strong>. Details may be updated as more verified facts become available.</p>
          <Link to="/live">Explore more Live News →</Link>
        </footer>"""

    replace_exact(path, old_panel, new_panel, "LiveNewsArticle.jsx replace external source links panel")


def patch_social_meta(root: Path) -> None:
    path = root / "netlify" / "edge-functions" / "social-meta.js"
    replace_exact(
        path,
        """      <section aria-label="Research sources"><h2>Sources from the internet</h2><ul>${sourceHtml}</ul></section>""",
        """      <section aria-label="Source information"><h2>Source: Internet</h2><p>Written originally by the NewsTally Desk.</p></section>""",
        "social-meta.js remove external source list",
    )
    replace_exact(
        path,
        """        source: live.source_name || 'Original publisher',
        source_name: live.source_name || 'Original publisher',
        source_url: live.source_url || '',""",
        """        source: 'NewsTally Desk',
        source_name: 'NewsTally Desk',
        source_url: '',""",
        "social-meta.js mask live publisher metadata",
    )
    replace_exact(
        path,
        """        ${item.source_name ? `<p>Source: ${escapeHtml(item.sourceLabel || 'Internet')} · ${escapeHtml(item.source_name)}</p>` : ''}""",
        """        <p>Source: Internet · NewsTally Desk</p>""",
        "social-meta.js feed card source line",
    )


def patch_seo_test(root: Path) -> None:
    path = root / "src" / "__tests__" / "seoRoutes.test.js"
    replace_exact(
        path,
        "    expect(source).toContain('Sources from the internet')",
        "    expect(source).toContain('Source: Internet')",
        "seoRoutes.test.js expect Source: Internet",
    )


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_live_source_free.py <repo-root>")
    root = Path(sys.argv[1]).resolve()
    patch_live_news_list(root)
    patch_live_news_article(root)
    patch_social_meta(root)
    patch_seo_test(root)
    print("Live News source-free NewsTally Desk patch applied successfully.")


if __name__ == "__main__":
    main()
