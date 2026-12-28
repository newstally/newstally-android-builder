#!/usr/bin/env python3
"""Patch NewsTally website Live News with Google News-style 28 States + 8 UTs selector,
location chips, verified stats grid, tags/hashtags/related topics, and URL/localStorage state persistence."""

from pathlib import Path
import sys


INDIA_REGIONS_JS = """const INDIA_REGIONS = [
  { code: 'ALL', name: 'All India', short: 'All India', type: 'all' },
  { code: 'AP', name: 'Andhra Pradesh', short: 'Andhra Pradesh', type: 'state' },
  { code: 'AR', name: 'Arunachal Pradesh', short: 'Arunachal', type: 'state' },
  { code: 'AS', name: 'Assam', short: 'Assam', type: 'state' },
  { code: 'BR', name: 'Bihar', short: 'Bihar', type: 'state' },
  { code: 'CG', name: 'Chhattisgarh', short: 'Chhattisgarh', type: 'state' },
  { code: 'GA', name: 'Goa', short: 'Goa', type: 'state' },
  { code: 'GJ', name: 'Gujarat', short: 'Gujarat', type: 'state' },
  { code: 'HR', name: 'Haryana', short: 'Haryana', type: 'state' },
  { code: 'HP', name: 'Himachal Pradesh', short: 'Himachal', type: 'state' },
  { code: 'JH', name: 'Jharkhand', short: 'Jharkhand', type: 'state' },
  { code: 'KA', name: 'Karnataka', short: 'Karnataka', type: 'state' },
  { code: 'KL', name: 'Kerala', short: 'Kerala', type: 'state' },
  { code: 'MP', name: 'Madhya Pradesh', short: 'MP', type: 'state' },
  { code: 'MH', name: 'Maharashtra', short: 'Maharashtra', type: 'state' },
  { code: 'MN', name: 'Manipur', short: 'Manipur', type: 'state' },
  { code: 'ML', name: 'Meghalaya', short: 'Meghalaya', type: 'state' },
  { code: 'MZ', name: 'Mizoram', short: 'Mizoram', type: 'state' },
  { code: 'NL', name: 'Nagaland', short: 'Nagaland', type: 'state' },
  { code: 'OD', name: 'Odisha', short: 'Odisha', type: 'state' },
  { code: 'PB', name: 'Punjab', short: 'Punjab', type: 'state' },
  { code: 'RJ', name: 'Rajasthan', short: 'Rajasthan', type: 'state' },
  { code: 'SK', name: 'Sikkim', short: 'Sikkim', type: 'state' },
  { code: 'TN', name: 'Tamil Nadu', short: 'Tamil Nadu', type: 'state' },
  { code: 'TS', name: 'Telangana', short: 'Telangana', type: 'state' },
  { code: 'TR', name: 'Tripura', short: 'Tripura', type: 'state' },
  { code: 'UP', name: 'Uttar Pradesh', short: 'UP', type: 'state' },
  { code: 'UK', name: 'Uttarakhand', short: 'Uttarakhand', type: 'state' },
  { code: 'WB', name: 'West Bengal', short: 'West Bengal', type: 'state' },
  { code: 'AN', name: 'Andaman and Nicobar Islands', short: 'Andaman & Nicobar', type: 'ut' },
  { code: 'CH', name: 'Chandigarh', short: 'Chandigarh', type: 'ut' },
  { code: 'DN', name: 'Dadra and Nagar Haveli and Daman and Diu', short: 'Daman & Diu', type: 'ut' },
  { code: 'DL', name: 'Delhi', short: 'Delhi', type: 'ut' },
  { code: 'JK', name: 'Jammu and Kashmir', short: 'J&K', type: 'ut' },
  { code: 'LA', name: 'Ladakh', short: 'Ladakh', type: 'ut' },
  { code: 'LD', name: 'Lakshadweep', short: 'Lakshadweep', type: 'ut' },
  { code: 'PY', name: 'Puducherry', short: 'Puducherry', type: 'ut' },
]
const QUICK_STATE_CODES = ['ALL', 'MH', 'DL', 'UP', 'MP', 'KA', 'TN', 'GJ', 'RJ', 'WB', 'BR', 'JK']
const LIVE_STATE_STORAGE_KEY = 'nt_live_state_pref'
"""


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


def patch_live_news_page(root: Path) -> None:
    path = root / "src" / "pages" / "LiveNews.jsx"
    text = path.read_text(encoding="utf-8")
    if "INDIA_REGIONS" in text:
        print("[skip] LiveNews.jsx already patched")
        return

    # 1. Import useSearchParams alongside Link
    replace_exact(
        path,
        "import { Link } from 'react-router-dom'",
        "import { Link, useSearchParams } from 'react-router-dom'",
        "LiveNews.jsx import useSearchParams",
    )

    # 2. Add INDIA_REGIONS constants
    replace_exact(
        path,
        "const LIVE_CACHE_MAX_AGE = 10 * 60 * 1000",
        "const LIVE_CACHE_MAX_AGE = 10 * 60 * 1000\n" + INDIA_REGIONS_JS,
        "LiveNews.jsx add INDIA_REGIONS",
    )

    # 3. Update cache helpers to include stateCode
    replace_exact(
        path,
        "function liveFeedCacheKey(category, query) {\n  return LIVE_CACHE_PREFIX + encodeURIComponent(category || 'All') + ':' + encodeURIComponent(query || '')\n}",
        "function liveFeedCacheKey(category, query, stateCode = 'ALL') {\n  return LIVE_CACHE_PREFIX + encodeURIComponent(stateCode || 'ALL') + ':' + encodeURIComponent(category || 'All') + ':' + encodeURIComponent(query || '')\n}",
        "LiveNews.jsx cacheKey state",
    )
    replace_exact(
        path,
        "function readLiveFeedCache(category, query) {\n  const snapshot = readOfflineCache('live:' + (category || 'All') + ':' + (query || ''), {",
        "function readLiveFeedCache(category, query, stateCode = 'ALL') {\n  const snapshot = readOfflineCache('live:' + (stateCode || 'ALL') + ':' + (category || 'All') + ':' + (query || ''), {",
        "LiveNews.jsx readCache state",
    )
    replace_exact(
        path,
        "if (value && Array.isArray(value.items) && Date.now() - value.savedAt <= 30 * 24 * 60 * 60 * 1000) {",
        "if (value && Array.isArray(value.items) && Date.now() - value.savedAt <= 30 * 24 * 60 * 60 * 1000) {",
        "LiveNews.jsx noop",
    )
    replace_exact(
        path,
        "sessionStorage.getItem(liveFeedCacheKey(category, query))",
        "sessionStorage.getItem(liveFeedCacheKey(category, query, stateCode))",
        "LiveNews.jsx readSession state",
    )
    replace_exact(
        path,
        "function writeLiveFeedCache(category, query, value) {\n  writeOfflineCache('live:' + (category || 'All') + ':' + (query || ''), value)\n  try {\n    sessionStorage.setItem(liveFeedCacheKey(category, query),",
        "function writeLiveFeedCache(category, query, value, stateCode = 'ALL') {\n  writeOfflineCache('live:' + (stateCode || 'ALL') + ':' + (category || 'All') + ':' + (query || ''), value)\n  try {\n    sessionStorage.setItem(liveFeedCacheKey(category, query, stateCode),",
        "LiveNews.jsx writeCache state",
    )

    # 4. Show State/UT + City chip on LiveCard
    replace_exact(
        path,
        "          <span className=\"nt-live-category\">{category}</span>\n          <ResearchStatus item={item} />",
        "          <span className=\"nt-live-category\">{category}</span>\n          {(item.city || (item.stateName && item.stateName !== 'India')) && (\n            <span className=\"nt-live-geo-chip\">\n              <i className=\"fas fa-location-dot\" aria-hidden=\"true\" /> {item.city || item.stateName}\n            </span>\n          )}\n          <ResearchStatus item={item} />",
        "LiveNews.jsx LiveCard geo chip",
    )

    # 5. Add selectedState, state picker UI state, URL sync, localStorage persistence
    replace_exact(
        path,
        "export default function LiveNews() {\n  const initialCache = readLiveFeedCache('All', '')\n  const categories = LIVE_CATEGORIES\n  const { t } = useTranslation()\n  const [items, setItems] = useState(() => initialCache?.items || [])\n  const [category, setCategory] = useState('All')\n  const [search, setSearch] = useState('')\n  const [query, setQuery] = useState('')",
        """export default function LiveNews() {
  const [searchParams, setSearchParams] = useSearchParams()
  const readInitialState = () => {
    const param = String(searchParams.get('state') || '').trim().toUpperCase()
    if (param && INDIA_REGIONS.some(r => r.code === param)) return param
    try {
      const saved = String(localStorage.getItem(LIVE_STATE_STORAGE_KEY) || '').trim().toUpperCase()
      if (saved && INDIA_REGIONS.some(r => r.code === saved)) return saved
    } catch {}
    return 'ALL'
  }
  const [selectedState, setSelectedState] = useState(readInitialState)
  const [statePickerOpen, setStatePickerOpen] = useState(false)
  const [stateSearch, setStateSearch] = useState('')
  const initialQuery = String(searchParams.get('q') || '').trim()
  const initialCache = readLiveFeedCache('All', initialQuery, selectedState)
  const categories = LIVE_CATEGORIES
  const { t } = useTranslation()
  const [items, setItems] = useState(() => initialCache?.items || [])
  const [category, setCategory] = useState('All')
  const [search, setSearch] = useState(initialQuery)
  const [query, setQuery] = useState(initialQuery)
  const activeRegion = useMemo(() => INDIA_REGIONS.find(r => r.code === selectedState) || INDIA_REGIONS[0], [selectedState])
  const chooseState = useCallback((code) => {
    const next = INDIA_REGIONS.some(r => r.code === code) ? code : 'ALL'
    setSelectedState(next)
    setStatePickerOpen(false)
    setStateSearch('')
    try { localStorage.setItem(LIVE_STATE_STORAGE_KEY, next) } catch {}
    const nextParams = new URLSearchParams(searchParams)
    if (next === 'ALL') nextParams.delete('state')
    else nextParams.set('state', next)
    setSearchParams(nextParams, { replace: true })
  }, [searchParams, setSearchParams])""",
        "LiveNews.jsx state selector state",
    )

    # 6. Wire selectedState into loadFeed URL & cache
    replace_exact(
        path,
        "    const prefix = category + '|' + query + '|'",
        "    const prefix = selectedState + '|' + category + '|' + query + '|'",
        "LiveNews.jsx prefix with state",
    )
    replace_exact(
        path,
        "const savedFirstPage = pageNumber === 1 ? readLiveFeedCache(category, query) : null",
        "const savedFirstPage = pageNumber === 1 ? readLiveFeedCache(category, query, selectedState) : null",
        "LiveNews.jsx savedFirstPage with state",
    )
    replace_exact(
        path,
        "      if (category !== 'All') url.searchParams.set('category', category)\n      if (query.length >= 2) url.searchParams.set('q', query)",
        "      if (category !== 'All') url.searchParams.set('category', category)\n      if (selectedState && selectedState !== 'ALL') url.searchParams.set('state', selectedState)\n      if (query.length >= 2) url.searchParams.set('q', query)",
        "LiveNews.jsx API state param",
    )
    replace_exact(
        path,
        "if (pageNumber === 1 && !responseIsStale) writeLiveFeedCache(category, query, pageData)",
        "if (pageNumber === 1 && !responseIsStale) writeLiveFeedCache(category, query, pageData, selectedState)",
        "LiveNews.jsx write cache with state",
    )
    replace_exact(
        path,
        "  }, [category, query])",
        "  }, [category, query, selectedState])",
        "LiveNews.jsx loadFeed deps",
    )

    # 7. Render Google News-style State & UT Selector Bar + Searchable Picker Modal
    state_bar_jsx = """          </nav>
          <div className="nt-live-state-bar" aria-label="Choose your state or union territory">
            <div className="nt-live-state-chips">
              {QUICK_STATE_CODES.map(code => {
                const region = INDIA_REGIONS.find(r => r.code === code)
                if (!region) return null
                const isActive = selectedState === code
                return (
                  <button
                    key={code}
                    type="button"
                    className={'nt-live-state-chip' + (isActive ? ' active' : '')}
                    aria-pressed={isActive}
                    onClick={() => chooseState(code)}
                  >
                    {code === 'ALL' ? '🇮🇳 ' : ''}{region.short}
                    {region.type === 'ut' ? <span className="nt-live-ut-tag">UT</span> : null}
                  </button>
                )
              })}
              {!QUICK_STATE_CODES.includes(selectedState) && (
                <button
                  type="button"
                  className="nt-live-state-chip active"
                  onClick={() => setStatePickerOpen(true)}
                >
                  <i className="fas fa-location-dot" aria-hidden="true" /> {activeRegion.short}
                  {activeRegion.type === 'ut' ? <span className="nt-live-ut-tag">UT</span> : null}
                </button>
              )}
            </div>
            <button
              type="button"
              className="nt-live-state-picker-btn"
              onClick={() => setStatePickerOpen(true)}
              aria-expanded={statePickerOpen}
            >
              <i className="fas fa-map-location-dot" aria-hidden="true" /> All States & UTs
            </button>
          </div>
          {statePickerOpen && (
            <div className="nt-live-state-modal-backdrop" role="dialog" aria-modal="true" aria-label="Select State or Union Territory" onClick={() => setStatePickerOpen(false)}>
              <div className="nt-live-state-modal" onClick={e => e.stopPropagation()}>
                <div className="nt-live-state-modal-head">
                  <div>
                    <strong>Choose State or Union Territory</strong>
                    <small>Google News-style regional live coverage (28 States + 8 UTs)</small>
                  </div>
                  <button type="button" onClick={() => setStatePickerOpen(false)} aria-label="Close selector">×</button>
                </div>
                <input
                  type="search"
                  className="nt-live-state-search"
                  placeholder="Search state or union territory..."
                  value={stateSearch}
                  onChange={e => setStateSearch(e.target.value)}
                  autoFocus
                />
                <div className="nt-live-state-groups">
                  <button
                    type="button"
                    className={'nt-live-state-option' + (selectedState === 'ALL' ? ' active' : '')}
                    onClick={() => chooseState('ALL')}
                  >
                    <span>All India</span><small>National + All Regions</small>
                  </button>
                  {['state', 'ut'].map(groupType => {
                    const q = stateSearch.trim().toLowerCase()
                    const group = INDIA_REGIONS.filter(r => r.type === groupType && (!q || r.name.toLowerCase().includes(q) || r.code.toLowerCase().includes(q)))
                    if (!group.length) return null
                    return (
                      <div key={groupType} className="nt-live-state-group">
                        <h3>{groupType === 'state' ? 'States (28)' : 'Union Territories (8)'}</h3>
                        <div className="nt-live-state-grid">
                          {group.map(region => (
                            <button
                              key={region.code}
                              type="button"
                              className={'nt-live-state-option' + (selectedState === region.code ? ' active' : '')}
                              onClick={() => chooseState(region.code)}
                            >
                              <span>{region.name}</span><small>{region.code}</small>
                            </button>
                          ))}
                        </div>
                      </div>
                    )
                  })}
                </div>
              </div>
            </div>
          )}"""
    replace_exact(
        path,
        "          </nav>\n          <aside className=\"nt-live-research-banner\">",
        state_bar_jsx + "\n          <aside className=\"nt-live-research-banner\">",
        "LiveNews.jsx render state bar and modal",
    )

    # 8. Update feed heading & empty state reset button to respect selectedState
    replace_exact(
        path,
        "<h2>{category === 'All' ? 'Latest updates' : category + ' updates'}</h2>",
        "<h2>{selectedState !== 'ALL' ? activeRegion.name + (category === 'All' ? ' live updates' : ' · ' + category) : (category === 'All' ? 'Latest updates' : category + ' updates')}</h2>",
        "LiveNews.jsx feed heading with state",
    )
    replace_exact(
        path,
        ": <button type=\"button\" onClick={() => { setSearch(''); setCategory('All') }}>Clear filters</button>}",
        ": <button type=\"button\" onClick={() => { setSearch(''); setCategory('All'); chooseState('ALL') }}>Show All India</button>}",
        "LiveNews.jsx clear filters resets state",
    )
    replace_exact(
        path,
        "                    <span className=\"nt-live-category\">{featured.category || 'News'}</span>\n                    <ResearchStatus item={featured} />",
        "                    <span className=\"nt-live-category\">{featured.category || 'News'}</span>\n                    {(featured.city || (featured.stateName && featured.stateName !== 'India')) && (\n                      <span className=\"nt-live-geo-chip nt-live-geo-chip--hero\">\n                        <i className=\"fas fa-location-dot\" aria-hidden=\"true\" /> {featured.city || featured.stateName}\n                      </span>\n                    )}\n                    <ResearchStatus item={featured} />",
        "LiveNews.jsx hero geo chip",
    )


def patch_live_news_article(root: Path) -> None:
    path = root / "src" / "pages" / "LiveNewsArticle.jsx"
    text = path.read_text(encoding="utf-8")
    if "nt-live-stats-card" in text:
        print("[skip] LiveNewsArticle.jsx already patched")
        return

    replace_exact(
        path,
        "  const keyPoints = Array.isArray(item.keyPoints) ? item.keyPoints : []",
        """  const keyPoints = Array.isArray(item.keyPoints) ? item.keyPoints : []
  const stats = Array.isArray(item.stats) ? item.stats.filter(s => s && s.label && s.value) : []
  const tags = Array.isArray(item.tags) ? item.tags.filter(Boolean) : []
  const hashtags = Array.isArray(item.hashtags) ? item.hashtags.filter(Boolean) : []
  const relatedTopics = Array.isArray(item.related) ? item.related.map(r => typeof r === 'string' ? { title: r } : r).filter(r => r && r.title) : []
  const bodyWithoutDupStats = stats.length > 0 ? String(displayBody || '').replace(/\\n*##\\s*Key Numbers\\s*&\\s*Stats[\\s\\S]*$/i, '').trim() : displayBody""",
        "LiveNewsArticle.jsx extract rich metadata",
    )

    replace_exact(
        path,
        "          <div className=\"nt-live-article-labels\">\n            <span className=\"nt-live-category\">{displayCategory}</span>",
        """          <div className="nt-live-article-labels">
            <span className="nt-live-category">{displayCategory}</span>
            {item.stateName && (
              <Link className="nt-live-geo-chip nt-live-geo-link" to={item.stateCode && item.stateCode !== 'IN' ? '/live?state=' + encodeURIComponent(item.stateCode) : '/live'}>
                <i className="fas fa-location-dot" aria-hidden="true" /> {item.location || item.city || item.stateName}{item.regionType === 'ut' ? ' (UT)' : ''}
              </Link>
            )}
            {item.pincode && (
              <span className="nt-live-geo-chip">PIN {item.pincode}</span>
            )}""",
        "LiveNewsArticle.jsx location & pincode chips",
    )

    replace_exact(
        path,
        "        <MarkdownBody value={displayBody} />",
        """        {stats.length > 0 && (
          <section className="nt-live-stats-card" aria-label="Key numbers and stats">
            <span className="nt-live-section-kicker">KEY NUMBERS & STATS</span>
            <div className="nt-live-stats-grid">
              {stats.map((stat, idx) => (
                <div className="nt-live-stat-tile" key={idx}>
                  <small>{stat.label}</small>
                  <strong>{stat.value}</strong>
                </div>
              ))}
            </div>
          </section>
        )}

        <MarkdownBody value={bodyWithoutDupStats} />

        {(relatedTopics.length > 0 || tags.length > 0 || hashtags.length > 0) && (
          <section className="nt-live-meta-panel" aria-label="Related topics, tags and hashtags">
            {relatedTopics.length > 0 && (
              <div className="nt-live-meta-group">
                <span className="nt-live-section-kicker">RELATED TOPICS</span>
                <div className="nt-live-chip-row">
                  {relatedTopics.map((topic, idx) => (
                    <Link key={idx} className="nt-live-topic-chip" to={'/live?q=' + encodeURIComponent(topic.title)}>
                      {topic.title}
                    </Link>
                  ))}
                </div>
              </div>
            )}
            {(tags.length > 0 || hashtags.length > 0) && (
              <div className="nt-live-meta-group">
                <span className="nt-live-section-kicker">TAGS & HASHTAGS</span>
                <div className="nt-live-chip-row">
                  {tags.map((tag, idx) => (
                    <Link key={'t-' + idx} className="nt-live-tag-chip" to={'/live?q=' + encodeURIComponent(tag)}>
                      {tag}
                    </Link>
                  ))}
                  {hashtags.map((ht, idx) => (
                    <Link key={'h-' + idx} className="nt-live-hashtag-chip" to={'/live?q=' + encodeURIComponent(String(ht).replace(/^#/, ''))}>
                      {String(ht).startsWith('#') ? ht : '#' + ht}
                    </Link>
                  ))}
                </div>
              </div>
            )}
          </section>
        )}""",
        "LiveNewsArticle.jsx stats card and tags panel",
    )


def patch_live_news_css(root: Path) -> None:
    path = root / "src" / "styles" / "live-news.css"
    css = path.read_text(encoding="utf-8")
    if ".nt-live-state-bar" in css:
        print("[skip] live-news.css already patched")
        return

    extra = """
/* ── Google News-style State & UT Selector, Geo Chips, Stats Grid & Tags ── */
.nt-live-state-bar {
  display:flex;align-items:center;gap:10px;margin:12px 0 14px;flex-wrap:nowrap;
}
.nt-live-state-chips {
  display:flex;align-items:center;gap:8px;overflow-x:auto;scrollbar-width:none;padding:2px 0;flex:1 1 auto;min-width:0;
}
.nt-live-state-chips::-webkit-scrollbar { display:none; }
.nt-live-state-chip {
  flex:0 0 auto;display:inline-flex;align-items:center;gap:5px;padding:7px 13px;border-radius:999px;
  border:1px solid var(--border,rgba(15,23,42,.12));background:var(--surface,#fff);color:var(--ink,#0f172a);
  font-size:12px;font-weight:700;cursor:pointer;white-space:nowrap;transition:background .15s,border-color .15s,color .15s;
}
.nt-live-state-chip:hover { border-color:var(--m3-primary,#1A73E8); }
.nt-live-state-chip.active {
  background:var(--m3-primary,#1A73E8);border-color:var(--m3-primary,#1A73E8);color:#fff;
}
.nt-live-ut-tag {
  font-size:9px;font-weight:800;letter-spacing:.04em;padding:1px 5px;border-radius:999px;
  background:rgba(15,23,42,.09);color:inherit;
}
.nt-live-state-chip.active .nt-live-ut-tag { background:rgba(255,255,255,.22); }
.nt-live-state-picker-btn {
  flex:0 0 auto;display:inline-flex;align-items:center;gap:6px;padding:7px 13px;border-radius:999px;
  border:1px solid var(--m3-primary,#1A73E8);background:rgba(26,115,232,.08);color:var(--m3-primary,#1A73E8);
  font-size:12px;font-weight:800;cursor:pointer;white-space:nowrap;
}
.nt-live-geo-chip {
  display:inline-flex;align-items:center;gap:4px;padding:3px 8px;border-radius:999px;
  background:rgba(15,118,110,.10);color:#0f766e;font-size:10.5px;font-weight:800;text-decoration:none;
}
.nt-live-geo-chip--hero {
  background:rgba(255,255,255,.18);color:#fff;border:1px solid rgba(255,255,255,.26);
  -webkit-backdrop-filter:blur(8px);backdrop-filter:blur(8px);
}
.nt-live-geo-link:hover { background:rgba(15,118,110,.18); }

.nt-live-state-modal-backdrop {
  position:fixed;inset:0;z-index:1200;display:flex;align-items:center;justify-content:center;
  padding:16px;background:rgba(10,15,24,.58);-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);
}
.nt-live-state-modal {
  width:min(680px,100%);max-height:min(82vh,680px);display:flex;flex-direction:column;gap:12px;
  padding:20px;border-radius:20px;background:var(--surface,#fff);color:var(--ink,#0f172a);
  border:1px solid var(--border,rgba(15,23,42,.12));box-shadow:0 24px 64px rgba(0,0,0,.28);overflow:hidden;
}
.nt-live-state-modal-head { display:flex;align-items:flex-start;justify-content:space-between;gap:12px; }
.nt-live-state-modal-head strong { display:block;font-size:18px;font-weight:800; }
.nt-live-state-modal-head small { display:block;color:var(--muted,#64748b);font-size:12px;margin-top:2px; }
.nt-live-state-modal-head button {
  width:34px;height:34px;border-radius:999px;border:1px solid var(--border,rgba(15,23,42,.12));
  background:var(--surface2,#f1f5f9);color:inherit;font-size:20px;line-height:1;cursor:pointer;
}
.nt-live-state-search {
  width:100%;padding:10px 14px;border-radius:12px;border:1px solid var(--border,rgba(15,23,42,.16));
  background:var(--surface2,#f8fafc);color:inherit;font-size:14px;outline:none;
}
.nt-live-state-groups { overflow-y:auto;display:flex;flex-direction:column;gap:14px;padding-right:4px; }
.nt-live-state-group h3 { margin:0 0 8px;font-size:11px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:var(--muted,#64748b); }
.nt-live-state-grid { display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:8px; }
.nt-live-state-option {
  display:flex;align-items:center;justify-content:space-between;gap:8px;padding:10px 12px;border-radius:12px;
  border:1px solid var(--border,rgba(15,23,42,.12));background:var(--surface,#fff);color:inherit;
  font-size:13px;font-weight:700;text-align:left;cursor:pointer;
}
.nt-live-state-option small { font-size:10px;font-weight:800;opacity:.65; }
.nt-live-state-option.active { border-color:var(--m3-primary,#1A73E8);background:rgba(26,115,232,.10);color:var(--m3-primary,#1A73E8); }

.nt-live-stats-card {
  margin:22px 0;padding:18px;border-radius:16px;background:var(--surface2,rgba(26,115,232,.05));
  border:1px solid var(--border,rgba(15,23,42,.10));
}
.nt-live-stats-grid {
  display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:12px;margin-top:10px;
}
.nt-live-stat-tile {
  padding:12px 14px;border-radius:12px;background:var(--surface,#fff);border:1px solid var(--border,rgba(15,23,42,.08));
}
.nt-live-stat-tile small { display:block;font-size:11px;font-weight:700;color:var(--muted,#64748b);text-transform:uppercase;letter-spacing:.04em; }
.nt-live-stat-tile strong { display:block;margin-top:4px;font-size:19px;font-weight:800;color:var(--ink,#0f172a);font-variant-numeric:tabular-nums; }

.nt-live-meta-panel {
  margin:24px 0;padding:18px;border-radius:16px;background:var(--surface,#fff);border:1px solid var(--border,rgba(15,23,42,.10));
  display:flex;flex-direction:column;gap:14px;
}
.nt-live-meta-group { display:flex;flex-direction:column;gap:8px; }
.nt-live-chip-row { display:flex;flex-wrap:wrap;gap:8px; }
.nt-live-topic-chip,.nt-live-tag-chip,.nt-live-hashtag-chip {
  display:inline-flex;align-items:center;padding:6px 11px;border-radius:999px;font-size:12px;font-weight:700;text-decoration:none;
}
.nt-live-topic-chip { background:rgba(26,115,232,.10);color:var(--m3-primary,#1A73E8); }
.nt-live-tag-chip { background:var(--surface2,#f1f5f9);color:var(--ink,#0f172a);border:1px solid var(--border,rgba(15,23,42,.08)); }
.nt-live-hashtag-chip { background:rgba(15,118,110,.10);color:#0f766e; }

@media(max-width:640px) {
  .nt-live-state-bar { flex-wrap:wrap; }
  .nt-live-state-picker-btn { width:100%;justify-content:center; }
  .nt-live-state-grid { grid-template-columns:1fr 1fr; }
}
"""
    path.write_text(css + extra, encoding="utf-8")
    print("[ok]   live-news.css state selector, stats grid, and chips styles")


def patch_offline_fallback_test(root: Path) -> None:
    path = root / "src" / "__tests__" / "offlineFallback.test.js"
    replace_exact(
        path,
        "expect(live).toContain(\"writeOfflineCache('live:' + (category || 'All') + ':'\")",
        "expect(live).toContain(\"writeOfflineCache('live:' + (stateCode || 'ALL') + ':' + (category || 'All') + ':'\")",
        "offlineFallback.test.js state-aware cache key",
    )


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_live_states_site.py <repo-root>")
    root = Path(sys.argv[1]).resolve()
    patch_live_news_page(root)
    patch_live_news_article(root)
    patch_live_news_css(root)
    patch_offline_fallback_test(root)
    print("Live News States & UTs UI/UX patch applied successfully.")


if __name__ == "__main__":
    main()
