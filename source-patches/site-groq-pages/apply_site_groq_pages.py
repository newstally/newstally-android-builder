#!/usr/bin/env python3
"""Add Groq-powered /developing, /editors-choice, and /trending-topics pages to NewsTally website."""

from pathlib import Path
import sys


def replace_exact(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if text.count(old) != 1:
        raise SystemExit(f"{path.name}: expected 1 match for [{label}], found {text.count(old)}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_site_groq_pages.py <private-repo-root>")
    repo = Path(sys.argv[1]).resolve()
    pages_dir = repo / "src" / "pages"
    app_jsx = repo / "src" / "App.jsx"

    page_code = """import React, { useEffect, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'

const API_BASE = 'https://newstally-api.newstallyofficial.workers.dev'

const TABS = [
  { key: 'developing', path: '/developing', label: 'Developing Stories', subtitle: 'Connected live & newsroom storylines tracked continuously.' },
  { key: 'editors-choice', path: '/editors-choice', label: "Editor's Choice", subtitle: 'High-impact verified stories curated with editorial context.' },
  { key: 'trending-topics', path: '/trending-topics', label: 'Trending Topics', subtitle: 'What India is reading and searching right now.' },
  { key: 'trending-10', path: '/trending', label: 'Trending 10', subtitle: 'Top 10 momentum stories powered by reader views & AI velocity.' },
]

function detectSection(pathname) {
  if (pathname.startsWith('/editors-choice')) return 'editors-choice'
  if (pathname.startsWith('/trending-topics')) return 'trending-topics'
  return 'developing'
}

function storyHref(item) {
  if (item.isLiveNews) return `/live-news/${encodeURIComponent(item.id)}`
  return `/news/${encodeURIComponent(item.id)}`
}

export default function IntelligenceHub() {
  const { pathname } = useLocation()
  const section = detectSection(pathname)
  const activeTab = TABS.find((t) => t.key === section) || TABS[0]
  const [items, setItems] = useState([])
  const [meta, setMeta] = useState({ engine: 'heuristic', generatedAt: '' })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let alive = true
    setLoading(true)
    setError('')
    fetch(`${API_BASE}/ai/${section}`)
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`)
        return res.json()
      })
      .then((data) => {
        if (!alive) return
        setItems(Array.isArray(data.items) ? data.items : [])
        setMeta({ engine: data.engine || 'heuristic', generatedAt: data.generatedAt || '' })
      })
      .catch((err) => {
        if (!alive) return
        setError(err?.message || 'Could not load NewsTally intelligence feed.')
      })
      .finally(() => { if (alive) setLoading(false) })
    return () => { alive = false }
  }, [section])

  const cardStyle = {
    background: 'var(--m3-surface, var(--surface, #111))',
    border: '1px solid var(--m3-outline-variant, var(--border, #262626))',
    borderRadius: '18px',
    padding: '16px',
    color: 'inherit',
    textDecoration: 'none',
  }

  return (
    <section style={{ maxWidth: '1040px', margin: '0 auto', padding: '20px 16px 64px' }}>
      <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '10px', marginBottom: '6px' }}>
        <h1 style={{ fontSize: 'clamp(1.6rem, 3vw, 2.1rem)', fontWeight: 800, margin: 0 }}>{activeTab.label}</h1>
      </div>
      <p style={{ margin: '0 0 16px', opacity: 0.78, fontSize: '0.95rem' }}>{activeTab.subtitle}</p>

      <nav style={{ display: 'flex', gap: '8px', overflowX: 'auto', paddingBottom: '12px', marginBottom: '16px' }}>
        {TABS.map((tab) => {
          const isActive = tab.path === activeTab.path
          return (
            <Link
              key={tab.key}
              to={tab.path}
              style={{
                whiteSpace: 'nowrap',
                padding: '8px 14px',
                borderRadius: '999px',
                fontSize: '0.86rem',
                fontWeight: 700,
                textDecoration: 'none',
                border: isActive ? 'none' : '1px solid var(--m3-outline-variant, #262626)',
                background: isActive ? 'var(--m3-primary, #1769E0)' : 'transparent',
                color: isActive ? '#04142B' : 'inherit',
              }}
            >
              {tab.label}
            </Link>
          )
        })}
      </nav>

      {loading && <p style={{ opacity: 0.7 }}>Loading {activeTab.label.toLowerCase()}…</p>}
      {error && <p style={{ color: '#ef4444' }}>{error}</p>}
      {!loading && !error && items.length === 0 && <p style={{ opacity: 0.7 }}>Fresh stories are being curated. Check back shortly.</p>}

      {!loading && !error && section === 'developing' && (
        <div style={{ display: 'grid', gap: '14px' }}>
          {items.map((group) => (
            <article key={group.id} style={cardStyle}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '8px', marginBottom: '8px' }}>
                <span style={{ fontSize: '0.72rem', fontWeight: 800, color: 'var(--m3-primary, #7DB4FF)', textTransform: 'uppercase' }}>
                  {group.category} · {group.storyCount || (group.stories || []).length} updates
                </span>
                <span style={{ fontSize: '0.72rem', fontWeight: 700, color: '#ef4444' }}>Heat {group.heatScore}</span>
              </div>
              <h2 style={{ fontSize: '1.2rem', fontWeight: 800, margin: '0 0 6px' }}>{group.title}</h2>
              {group.summary && <p style={{ margin: '0 0 10px', opacity: 0.82, fontSize: '0.92rem' }}>{group.summary}</p>}
              <div style={{ display: 'grid', gap: '8px', borderTop: '1px solid var(--m3-outline-variant, #262626)', paddingTop: '10px' }}>
                {(group.stories || []).map((story) => (
                  <Link key={story.id} to={storyHref(story)} style={{ color: 'inherit', textDecoration: 'none', display: 'flex', justifyContent: 'space-between', gap: '10px', fontSize: '0.9rem' }}>
                    <span style={{ fontWeight: 600 }}>{story.title}</span>
                    <span style={{ opacity: 0.6, whiteSpace: 'nowrap', fontSize: '0.78rem' }}>{story.isLiveNews ? 'LIVE' : 'Story'} →</span>
                  </Link>
                ))}
              </div>
            </article>
          ))}
        </div>
      )}

      {!loading && !error && section === 'editors-choice' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(290px, 1fr))', gap: '14px' }}>
          {items.map((item) => (
            <Link key={item.id} to={storyHref(item)} style={cardStyle}>
              {item.image && (
                <img src={item.image} alt={item.title} style={{ width: '100%', aspectRatio: '16/9', objectFit: 'cover', borderRadius: '12px', marginBottom: '10px' }} loading="lazy" />
              )}
              <div style={{ fontSize: '0.72rem', fontWeight: 800, color: 'var(--m3-primary, #7DB4FF)', textTransform: 'uppercase', marginBottom: '5px' }}>
                {item.category} · Impact {item.impactScore || 90}
              </div>
              <h2 style={{ fontSize: '1.05rem', fontWeight: 800, margin: '0 0 6px', lineHeight: 1.35 }}>{item.title}</h2>
              {item.editorNote && <p style={{ margin: 0, fontSize: '0.84rem', opacity: 0.78 }}>{item.editorNote}</p>}
            </Link>
          ))}
        </div>
      )}

      {!loading && !error && section === 'trending-topics' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(230px, 1fr))', gap: '12px' }}>
          {items.map((t, idx) => (
            <Link key={`${t.topic}-${idx}`} to={`/search?q=${encodeURIComponent(t.query || t.topic)}`} style={cardStyle}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                <span style={{ fontSize: '0.72rem', fontWeight: 800, color: 'var(--m3-primary, #7DB4FF)' }}>#{idx + 1} · {t.category}</span>
                <span style={{ fontSize: '0.72rem', opacity: 0.7 }}>Heat {t.heatScore}</span>
              </div>
              <div style={{ fontSize: '1.05rem', fontWeight: 800, marginBottom: '4px' }}>{t.topic}</div>
              {t.whyTrending && <div style={{ fontSize: '0.82rem', opacity: 0.75 }}>{t.whyTrending}</div>}
            </Link>
          ))}
        </div>
      )}
    </section>
  )
}
"""
    (pages_dir / "IntelligenceHub.jsx").write_text(page_code, encoding="utf-8")

    # Deduplicate / idempotently ensure single IntelligenceHub import
    app_text = app_jsx.read_text(encoding="utf-8")
    imp_line = "const IntelligenceHub       = lazy(() => import('./pages/IntelligenceHub'))"
    while f"{imp_line}\n{imp_line}" in app_text:
        app_text = app_text.replace(f"{imp_line}\n{imp_line}", imp_line)
    if imp_line not in app_text:
        anchor = "const NewsCollections       = lazy(() => import('./pages/NewsCollections'))"
        if anchor not in app_text:
            raise SystemExit("Anchor missing for App.jsx IntelligenceHub lazy import")
        app_text = app_text.replace(anchor, f"{anchor}\n{imp_line}", 1)

    route_block = """          <Route path="/developing"              element={<IntelligenceHub />} />
          <Route path="/developing-stories"      element={<Navigate to="/developing" replace />} />
          <Route path="/editors-choice"          element={<IntelligenceHub />} />
          <Route path="/trending-topics"         element={<IntelligenceHub />} />"""
    while f"{route_block}\n{route_block}" in app_text:
        app_text = app_text.replace(f"{route_block}\n{route_block}", route_block)
    if 'path="/developing"' not in app_text:
        route_anchor = """          <Route path="/trending"                element={<NewsCollections />} />"""
        if route_anchor not in app_text:
            raise SystemExit("Anchor missing for App.jsx IntelligenceHub routes")
        app_text = app_text.replace(route_anchor, f"{route_block}\n{route_anchor}", 1)

    app_jsx.write_text(app_text, encoding="utf-8")
    print("Patched website with /developing, /editors-choice, and /trending-topics (idempotent)!")


if __name__ == "__main__":
    main()
