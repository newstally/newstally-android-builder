#!/usr/bin/env python3
"""Roll out NTM UI 3.1 platform-wide on NewsTally web with Typography #5 (Sharp Grotesk) default and real App Appearance Settings."""
from pathlib import Path
import sys


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_web_platform_ui3.py <private-repo-root>")
    root = Path(sys.argv[1]).resolve()
    src = root / "src"
    lib_dir = src / "lib"
    pages_dir = src / "pages"
    lib_dir.mkdir(parents=True, exist_ok=True)
    pages_dir.mkdir(parents=True, exist_ok=True)

    # 1) src/lib/appearance.js — single source of truth for platform appearance
    appearance_js = r"""export const APPEARANCE_STORAGE_KEY = 'ntm_appearance_v1'
export const THEME_STORAGE_KEY = 'nt_theme'

export const TYPOGRAPHY_OPTIONS = [
  { id: 'editorial-serif', num: '01', name: 'Editorial Serif', badge: 'Print', fonts: 'Newsreader + Inter', sample: 'Digital rail corridors reshape overnight freight hubs' },
  { id: 'modern-sans', num: '02', name: 'Modern Sans', badge: 'Clean', fonts: 'Inter Display', sample: 'Live scores, crisp headlines, calm dark contrast' },
  { id: 'humanist-sans', num: '03', name: 'Humanist Sans', badge: 'Warm', fonts: 'Plus Jakarta Sans', sample: 'Regional briefs crafted for effortless daily reading' },
  { id: 'literary-classic', num: '04', name: 'Literary Classical', badge: 'Magazine', fonts: 'Lora Serif', sample: 'Inside coastal stations charting monsoon currents earlier' },
  { id: 'sharp-grotesk', num: '05', name: 'Sharp Grotesk', badge: 'Default', fonts: 'Space Grotesk + Inter', sample: 'Decider under lights: seam discipline & late-over strategy' },
  { id: 'mono-newsroom', num: '06', name: 'Mono Newsroom', badge: 'Wire Desk', fonts: 'Inter + JetBrains Mono', sample: 'Domestic chip packaging orders climb for a fourth month' },
]

export const ICON_STYLE_OPTIONS = [
  { id: 'color', label: 'Color' },
  { id: 'duotone', label: 'Duotone' },
  { id: 'outline', label: 'Outline' },
  { id: 'solid', label: 'Solid' },
]

export const DEFAULT_APPEARANCE = {
  theme: 'system',          // 'system' | 'dark' (OLED Black) | 'light' (Paper Light)
  typography: 'sharp-grotesk', // #5 Sharp Grotesk is platform default
  iconStyle: 'color',       // 'color' | 'duotone' | 'outline' | 'solid'
  textScale: 100,           // 90..118
  borderless: true,         // NTM UI 3.1 zero-boxy hairline mode
  density: 'comfortable',   // 'comfortable' | 'compact'
  reducedMotion: false,
}

const VALID_TYPOS = new Set(TYPOGRAPHY_OPTIONS.map((t) => t.id))
const VALID_ICONS = new Set(ICON_STYLE_OPTIONS.map((i) => i.id))
const VALID_THEMES = new Set(['system', 'dark', 'light'])

export function normalizeAppearance(raw) {
  const src = raw && typeof raw === 'object' ? raw : {}
  const theme = VALID_THEMES.has(src.theme) ? src.theme : DEFAULT_APPEARANCE.theme
  const typography = VALID_TYPOS.has(src.typography) ? src.typography : DEFAULT_APPEARANCE.typography
  const iconStyle = VALID_ICONS.has(src.iconStyle) ? src.iconStyle : DEFAULT_APPEARANCE.iconStyle
  const textScale = Math.min(118, Math.max(90, Number(src.textScale) || DEFAULT_APPEARANCE.textScale))
  const borderless = typeof src.borderless === 'boolean' ? src.borderless : DEFAULT_APPEARANCE.borderless
  const density = src.density === 'compact' ? 'compact' : 'comfortable'
  const reducedMotion = Boolean(src.reducedMotion)
  return { theme, typography, iconStyle, textScale, borderless, density, reducedMotion }
}

export function readAppearance() {
  if (typeof window === 'undefined') return { ...DEFAULT_APPEARANCE }
  try {
    const parsed = JSON.parse(window.localStorage.getItem(APPEARANCE_STORAGE_KEY) || '{}')
    const savedTheme = window.localStorage.getItem(THEME_STORAGE_KEY)
    return normalizeAppearance({
      ...DEFAULT_APPEARANCE,
      ...parsed,
      theme: VALID_THEMES.has(parsed?.theme) ? parsed.theme : (VALID_THEMES.has(savedTheme) ? savedTheme : DEFAULT_APPEARANCE.theme),
    })
  } catch {
    return { ...DEFAULT_APPEARANCE }
  }
}

export function applyAppearance(input) {
  if (typeof document === 'undefined') return
  const prefs = normalizeAppearance(input)
  const root = document.documentElement
  root.setAttribute('data-ntm-typo', prefs.typography)
  root.setAttribute('data-ntm-icons', prefs.iconStyle)
  root.setAttribute('data-ntm-borderless', prefs.borderless ? 'true' : 'false')
  root.setAttribute('data-ntm-density', prefs.density)
  root.setAttribute('data-ntm-motion', prefs.reducedMotion ? 'reduced' : 'full')
  root.style.setProperty('--ntm3-text-scale', String(prefs.textScale / 100))
  const prefersDark = typeof window !== 'undefined' && window.matchMedia?.('(prefers-color-scheme: dark)').matches
  const dark = prefs.theme === 'system' ? prefersDark : prefs.theme === 'dark'
  root.setAttribute('data-theme', dark ? 'dark' : 'light')
  root.style.colorScheme = dark ? 'dark' : 'light'
}

export function saveAppearance(next) {
  const prefs = normalizeAppearance(next)
  try {
    window.localStorage.setItem(APPEARANCE_STORAGE_KEY, JSON.stringify(prefs))
    window.localStorage.setItem(THEME_STORAGE_KEY, prefs.theme)
    window.dispatchEvent(new CustomEvent('ntm-appearance-change', { detail: prefs }))
  } catch {}
  applyAppearance(prefs)
  return prefs
}
"""
    (lib_dir / "appearance.js").write_text(appearance_js, encoding="utf-8")

    # 2) src/ntm-ui3-global.css — Whole-platform NTM UI 3.1 + Sharp Grotesk (#5) default
    global_css = """/* NTM UI 3.1 — Whole-Platform Fluid Editorial System (NewsTally Media)
 * Default Typography: #5 Sharp Grotesk (Space Grotesk display + Inter body).
 * Loaded after ntm-ui2.css so all pages inherit OLED Black, Sharp Grotesk & zero-boxy hairlines.
 */
:root {
  --ntm3-font-head: 'Space Grotesk', 'Helvetica Neue', Arial, sans-serif;
  --ntm3-font-body: 'Inter', system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif;
  --ntm3-font-meta: 'Space Grotesk', system-ui, -apple-system, sans-serif;
  --ntm3-track-head: -0.036em;
  --ntm3-lh-head: 1.09;
  --ntm3-text-scale: 1;
  --ntm3-hairline: rgba(15, 23, 42, 0.09);
  --ntm3-hairline-strong: rgba(15, 23, 42, 0.16);
  --ntm3-spring: cubic-bezier(0.22, 1, 0.36, 1);

  --font-sans: var(--ntm3-font-body);
  --bg: #fbfbfd;
  --bg2: #f4f6fa;
  --surface: #ffffff;
  --surface2: #f2f4f8;
  --card: #ffffff;
  --ink: #0b1220;
  --ink2: #334155;
  --muted: #5d6a7e;
  --border: rgba(15, 23, 42, 0.09);
  --border2: rgba(15, 23, 42, 0.07);
  --m3-bg: #fbfbfd;
  --m3-surface: #ffffff;
  --m3-surface-1: #f6f8fb;
  --m3-surface-2: #f0f3f7;
  --m3-surface-glass: rgba(255, 255, 255, 0.84);
  --header-bg: rgba(251, 251, 253, 0.88);
  --m3-primary: #1769e0;
  --blue: #1769e0;
}

[data-theme="dark"] {
  --ntm3-hairline: rgba(255, 255, 255, 0.095);
  --ntm3-hairline-strong: rgba(255, 255, 255, 0.17);
  --bg: #000000;
  --bg2: #0a0a0d;
  --surface: #0b0b0e;
  --surface2: #111116;
  --card: #0c0c10;
  --ink: #f7f8fa;
  --ink2: #c9d0dc;
  --muted: #8b94a5;
  --border: rgba(255, 255, 255, 0.095);
  --border2: rgba(255, 255, 255, 0.07);
  --m3-bg: #000000;
  --m3-surface: #0b0b0e;
  --m3-surface-1: #0e0e13;
  --m3-surface-2: #14141a;
  --m3-surface-3: #1b1b22;
  --m3-surface-glass: rgba(12, 12, 16, 0.82);
  --header-bg: rgba(0, 0, 0, 0.84);
  --m3-primary: #84b8ff;
  --m3-on-primary: #04142b;
  --blue: #84b8ff;
  color-scheme: dark;
}

/* 6 Selectable Typography Pairings */
html[data-ntm-typo="editorial-serif"] {
  --ntm3-font-head: 'Newsreader', 'Iowan Old Style', Georgia, serif;
  --ntm3-font-body: 'Inter', system-ui, -apple-system, sans-serif;
  --ntm3-font-meta: 'Inter', system-ui, sans-serif;
  --ntm3-track-head: -0.026em;
  --ntm3-lh-head: 1.13;
}
html[data-ntm-typo="modern-sans"] {
  --ntm3-font-head: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  --ntm3-font-body: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  --ntm3-font-meta: 'Inter', system-ui, sans-serif;
  --ntm3-track-head: -0.034em;
  --ntm3-lh-head: 1.10;
}
html[data-ntm-typo="humanist-sans"] {
  --ntm3-font-head: 'Plus Jakarta Sans', 'Manrope', 'Segoe UI', system-ui, sans-serif;
  --ntm3-font-body: 'Plus Jakarta Sans', 'Manrope', system-ui, sans-serif;
  --ntm3-font-meta: 'Plus Jakarta Sans', system-ui, sans-serif;
  --ntm3-track-head: -0.024em;
  --ntm3-lh-head: 1.15;
}
html[data-ntm-typo="literary-classic"] {
  --ntm3-font-head: 'Lora', 'Palatino Linotype', Georgia, serif;
  --ntm3-font-body: 'Lora', 'Palatino Linotype', Georgia, serif;
  --ntm3-font-meta: 'Inter', system-ui, sans-serif;
  --ntm3-track-head: -0.015em;
  --ntm3-lh-head: 1.18;
}
html[data-ntm-typo="sharp-grotesk"] {
  --ntm3-font-head: 'Space Grotesk', 'Helvetica Neue', Arial, sans-serif;
  --ntm3-font-body: 'Inter', 'Helvetica Neue', Arial, sans-serif;
  --ntm3-font-meta: 'Space Grotesk', system-ui, sans-serif;
  --ntm3-track-head: -0.038em;
  --ntm3-lh-head: 1.07;
}
html[data-ntm-typo="mono-newsroom"] {
  --ntm3-font-head: 'Inter', system-ui, -apple-system, sans-serif;
  --ntm3-font-body: 'Inter', system-ui, -apple-system, sans-serif;
  --ntm3-font-meta: 'JetBrains Mono', ui-monospace, Menlo, Consolas, monospace;
  --ntm3-track-head: -0.028em;
  --ntm3-lh-head: 1.12;
}

/* Global typography & scale application */
body {
  font-family: var(--ntm3-font-body);
  font-size: calc(15px * var(--ntm3-text-scale, 1));
  background: var(--bg);
  color: var(--ink);
  transition: background-color 220ms var(--ntm3-spring), color 180ms ease;
}

h1, h2, h3,
.nt-desktop-hero-title,
.nt-home-rail-copy h3,
.nt-section-label,
.nt-article-shell h1,
.nt-article-shell h2 {
  font-family: var(--ntm3-font-head);
  letter-spacing: var(--ntm3-track-head);
  line-height: var(--ntm3-lh-head);
  text-wrap: balance;
}

time, .nt-meta, .nt-home-rail-category, .cat-btn {
  font-family: var(--ntm3-font-meta);
  font-variant-numeric: tabular-nums;
}

/* Zero-Boxy Hairline Mode (default ON, user can toggle in Appearance Settings) */
html[data-ntm-borderless="true"] .news-card,
html[data-ntm-borderless="true"] .news-card-filled,
html[data-ntm-borderless="true"] .news-card-outlined,
html[data-ntm-borderless="true"] .nt-desktop-card,
html[data-ntm-borderless="true"] .nt-home-story-card,
html[data-ntm-borderless="true"] .nt-home-grid-card,
html[data-ntm-borderless="true"] .nt-home-rail-card {
  background-color: transparent !important;
  border-color: transparent !important;
  border-bottom: 1px solid var(--ntm3-hairline) !important;
  border-radius: 0 !important;
  box-shadow: none !important;
}

html[data-ntm-borderless="true"] .nt-home-rail-card {
  border-bottom: 0 !important;
}

html[data-ntm-borderless="true"] .nt-home-rail-media,
html[data-ntm-borderless="true"] .nt-editorial-hero,
html[data-ntm-borderless="true"] .nt-desktop-hero {
  border-radius: 18px !important;
  border: 0 !important;
  box-shadow: none !important;
}

/* Frosted floating bottom nav refinement */
.header, .desktop-header, .nt-bottom-nav {
  background: var(--header-bg) !important;
  backdrop-filter: blur(20px) saturate(165%);
  -webkit-backdrop-filter: blur(20px) saturate(165%);
  border-color: var(--ntm3-hairline) !important;
}

/* Compact density option */
html[data-ntm-density="compact"] .news-card,
html[data-ntm-density="compact"] .nt-home-story-card,
html[data-ntm-density="compact"] .nt-desktop-card {
  padding-block: 10px !important;
}

/* Reduced motion override */
html[data-ntm-motion="reduced"] *,
html[data-ntm-motion="reduced"] *::before,
html[data-ntm-motion="reduced"] *::after {
  animation-duration: 0.01ms !important;
  transition-duration: 0.01ms !important;
  scroll-behavior: auto !important;
}
"""
    (src / "ntm-ui3-global.css").write_text(global_css, encoding="utf-8")

    # 3) src/pages/AppearanceSettings.jsx — Real App Appearance Settings Page
    settings_jsx = r"""import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useTheme } from '../context/ThemeContext'
import CategoryIcon, { NT_ICON_DEFS } from '../components/CategoryIcons'
import {
  DEFAULT_APPEARANCE,
  ICON_STYLE_OPTIONS,
  TYPOGRAPHY_OPTIONS,
  readAppearance,
  saveAppearance,
} from '../lib/appearance'

export default function AppearanceSettings() {
  const navigate = useNavigate()
  const { setMode } = useTheme()
  const [prefs, setPrefs] = useState(readAppearance)
  const [savedToast, setSavedToast] = useState('')

  useEffect(() => {
    document.title = 'App Appearance & Typography | NewsTally'
  }, [])

  function update(patch, label) {
    const next = saveAppearance({ ...prefs, ...patch })
    setPrefs(next)
    if (patch.theme) setMode(patch.theme)
    if (label) {
      setSavedToast(label)
      window.setTimeout(() => setSavedToast(''), 1600)
    }
  }

  function resetAll() {
    const next = saveAppearance(DEFAULT_APPEARANCE)
    setPrefs(next)
    setMode(DEFAULT_APPEARANCE.theme)
    setSavedToast('Reset to NTM UI 3.1 defaults (Sharp Grotesk)')
    window.setTimeout(() => setSavedToast(''), 2000)
  }

  const rowStyle = {
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: '16px',
    padding: '16px 0',
    borderBottom: '1px solid var(--ntm3-hairline, var(--border))',
  }

  const pillBtn = (active) => ({
    border: 0,
    cursor: 'pointer',
    padding: '8px 14px',
    borderRadius: '999px',
    fontSize: '12.5px',
    fontWeight: 700,
    background: active ? 'var(--ink)' : 'var(--surface2)',
    color: active ? 'var(--bg)' : 'var(--muted)',
    transition: 'background-color 180ms ease, color 180ms ease',
  })

  return (
    <main style={{ maxWidth: '820px', margin: '0 auto', padding: '20px 18px 96px', color: 'var(--ink)' }}>
      {/* Header */}
      <header style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '12px', paddingBottom: '18px', borderBottom: '1px solid var(--ntm3-hairline, var(--border))' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <button
            onClick={() => navigate(-1)}
            aria-label="Back"
            style={{ border: 0, width: '38px', height: '38px', borderRadius: '999px', background: 'var(--surface2)', color: 'var(--ink)', cursor: 'pointer', fontSize: '16px', fontWeight: 700 }}
          >
            ←
          </button>
          <div>
            <div style={{ fontSize: '11.5px', fontWeight: 750, letterSpacing: '0.06em', textTransform: 'uppercase', color: 'var(--blue)' }}>
              Settings · NTM UI 3.1
            </div>
            <h1 style={{ margin: 0, fontSize: 'clamp(1.45rem, 3vw, 1.9rem)', fontWeight: 800 }}>App Appearance</h1>
          </div>
        </div>
        <button onClick={resetAll} style={{ border: 0, background: 'transparent', color: 'var(--blue)', fontSize: '12.5px', fontWeight: 700, cursor: 'pointer' }}>
          Reset
        </button>
      </header>

      {/* Live Preview */}
      <section style={{ padding: '22px 0', borderBottom: '1px solid var(--ntm3-hairline, var(--border))' }}>
        <div style={{ fontSize: '11.5px', fontWeight: 750, letterSpacing: '0.06em', textTransform: 'uppercase', color: 'var(--muted)', marginBottom: '10px' }}>
          Live Preview
        </div>
        <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: '16px', padding: '16px', borderRadius: prefs.borderless ? '14px' : '18px', background: 'var(--surface2)', border: prefs.borderless ? 'none' : '1px solid var(--border)' }}>
          <div style={{ flex: 1, minWidth: 0 }}>
            <div style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', fontSize: '12px', fontWeight: 700, color: 'var(--blue)', marginBottom: '6px' }}>
              <CategoryIcon name="national" variant={prefs.iconStyle} size={15} />
              <span>National · 8m ago · 4 min read</span>
            </div>
            <h2 style={{ margin: '0 0 6px', fontSize: `${Math.round(19 * prefs.textScale / 100)}px`, fontWeight: 800, lineHeight: 1.16 }}>
              Digital rail corridor testing accelerates across western freight hubs
            </h2>
            <p style={{ margin: 0, fontSize: `${Math.round(13.5 * prefs.textScale / 100)}px`, color: 'var(--ink2)', lineHeight: 1.55 }}>
              Changes apply instantly across your entire NewsTally feed, live news, and article reader.
            </p>
          </div>
        </div>
      </section>

      {/* Theme */}
      <section style={{ padding: '22px 0', borderBottom: '1px solid var(--ntm3-hairline, var(--border))' }}>
        <h2 style={{ margin: '0 0 4px', fontSize: '15.5px', fontWeight: 800 }}>Theme</h2>
        <p style={{ margin: '0 0 14px', fontSize: '13px', color: 'var(--muted)' }}>Choose pure OLED Black, crisp Paper Light, or follow your device.</p>
        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
          {[['system', 'System'], ['dark', 'OLED Black'], ['light', 'Paper Light']].map(([k, label]) => (
            <button key={k} onClick={() => update({ theme: k }, `Theme: ${label}`)} style={pillBtn(prefs.theme === k)}>{label}</button>
          ))}
        </div>
      </section>

      {/* 6 Typography Pairings */}
      <section style={{ padding: '22px 0', borderBottom: '1px solid var(--ntm3-hairline, var(--border))' }}>
        <h2 style={{ margin: '0 0 4px', fontSize: '15.5px', fontWeight: 800 }}>Typography (6 styles)</h2>
        <p style={{ margin: '0 0 12px', fontSize: '13px', color: 'var(--muted)' }}>Sharp Grotesk (#5) is the NewsTally default. Pick any pairing to customize your reading voice.</p>
        <div>
          {TYPOGRAPHY_OPTIONS.map((t) => {
            const active = prefs.typography === t.id
            return (
              <button
                key={t.id}
                onClick={() => update({ typography: t.id }, `Typography: ${t.name}`)}
                className={`ntm3-typo-${t.id}`}
                style={{
                  width: '100%', textAlign: 'left', border: 0, cursor: 'pointer', padding: '16px 10px', marginInline: '-10px', borderRadius: '14px',
                  background: active ? 'var(--surface2)' : 'transparent', color: 'var(--ink)',
                  borderBottom: '1px solid var(--ntm3-hairline, var(--border))',
                  display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '14px',
                }}
              >
                <div style={{ minWidth: 0, flex: 1 }}>
                  <div style={{ fontSize: '12px', color: 'var(--muted)', marginBottom: '4px' }}>
                    <strong style={{ color: active ? 'var(--blue)' : 'var(--muted)' }}>{t.num}</strong> · <strong style={{ color: 'var(--ink)' }}>{t.name}</strong> · {t.fonts}
                    {t.id === 'sharp-grotesk' && <span style={{ marginLeft: '8px', color: 'var(--blue)', fontWeight: 800 }}>Default</span>}
                  </div>
                  <div style={{ fontFamily: 'var(--ntm3-font-head)', fontSize: '17px', fontWeight: 700, lineHeight: 1.2 }}>{t.sample}</div>
                </div>
                <span style={{ fontSize: '12px', fontWeight: 800, color: active ? 'var(--blue)' : 'var(--muted)', flexShrink: 0 }}>
                  {active ? 'Active ✓' : 'Select'}
                </span>
              </button>
            )
          })}
        </div>
      </section>

      {/* Category Icon Style */}
      <section style={{ padding: '22px 0', borderBottom: '1px solid var(--ntm3-hairline, var(--border))' }}>
        <h2 style={{ margin: '0 0 4px', fontSize: '15.5px', fontWeight: 800 }}>Category Icon Style</h2>
        <p style={{ margin: '0 0 12px', fontSize: '13px', color: 'var(--muted)' }}>Customize the 20 editorial category vectors across feeds and navigation.</p>
        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', marginBottom: '14px' }}>
          {ICON_STYLE_OPTIONS.map((opt) => (
            <button key={opt.id} onClick={() => update({ iconStyle: opt.id }, `Icons: ${opt.label}`)} style={pillBtn(prefs.iconStyle === opt.id)}>{opt.label}</button>
          ))}
        </div>
        <div style={{ display: 'flex', gap: '16px', overflowX: 'auto', paddingBottom: '6px' }}>
          {NT_ICON_DEFS.slice(0, 10).map((d) => (
            <div key={d.id} style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '5px', minWidth: '56px' }}>
              <CategoryIcon name={d.id} variant={prefs.iconStyle} size={24} style={{ color: prefs.iconStyle === 'color' ? d.accent : 'var(--blue)' }} />
              <span style={{ fontSize: '11px', color: 'var(--muted)', whiteSpace: 'nowrap' }}>{d.label}</span>
            </div>
          ))}
        </div>
      </section>

      {/* Text Scale */}
      <section style={rowStyle}>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ fontSize: '14.5px', fontWeight: 750 }}>Text Size</div>
          <div style={{ fontSize: '12.5px', color: 'var(--muted)' }}>Scale headlines and body copy ({prefs.textScale}%).</div>
          <input
            type="range"
            min="90"
            max="118"
            step="2"
            value={prefs.textScale}
            onChange={(e) => update({ textScale: Number(e.target.value) })}
            style={{ width: '100%', maxWidth: '300px', marginTop: '10px', accentColor: 'var(--blue)' }}
          />
        </div>
        <span style={{ fontSize: '14px', fontWeight: 800, fontVariantNumeric: 'tabular-nums' }}>{prefs.textScale}%</span>
      </section>

      {/* Toggles */}
      <section style={rowStyle}>
        <div>
          <div style={{ fontSize: '14.5px', fontWeight: 750 }}>Zero-Boxy Hairline Feed</div>
          <div style={{ fontSize: '12.5px', color: 'var(--muted)' }}>Clean borderless layout with crisp horizontal dividers.</div>
        </div>
        <button onClick={() => update({ borderless: !prefs.borderless }, prefs.borderless ? 'Card borders enabled' : 'Borderless mode enabled')} style={pillBtn(prefs.borderless)}>
          {prefs.borderless ? 'On' : 'Off'}
        </button>
      </section>

      <section style={rowStyle}>
        <div>
          <div style={{ fontSize: '14.5px', fontWeight: 750 }}>Feed Density</div>
          <div style={{ fontSize: '12.5px', color: 'var(--muted)' }}>Switch between airy editorial spacing and compact scanning.</div>
        </div>
        <div style={{ display: 'flex', gap: '6px' }}>
          <button onClick={() => update({ density: 'comfortable' }, 'Comfortable density')} style={pillBtn(prefs.density === 'comfortable')}>Airy</button>
          <button onClick={() => update({ density: 'compact' }, 'Compact density')} style={pillBtn(prefs.density === 'compact')}>Compact</button>
        </div>
      </section>

      <section style={rowStyle}>
        <div>
          <div style={{ fontSize: '14.5px', fontWeight: 750 }}>Reduce Motion</div>
          <div style={{ fontSize: '12.5px', color: 'var(--muted)' }}>Minimize transitions and animations for calmer browsing.</div>
        </div>
        <button onClick={() => update({ reducedMotion: !prefs.reducedMotion }, prefs.reducedMotion ? 'Full motion enabled' : 'Reduced motion enabled')} style={pillBtn(prefs.reducedMotion)}>
          {prefs.reducedMotion ? 'On' : 'Off'}
        </button>
      </section>

      {savedToast && (
        <div style={{ position: 'fixed', right: '20px', bottom: '86px', padding: '9px 16px', borderRadius: '999px', background: 'var(--ink)', color: 'var(--bg)', fontSize: '12px', fontWeight: 700, zIndex: 60 }}>
          {savedToast}
        </div>
      )}
    </main>
  )
}
"""
    (pages_dir / "AppearanceSettings.jsx").write_text(settings_jsx, encoding="utf-8")

    # 4) index.html — Load all 6 Google Fonts + zero-FOUC boot script with #5 sharp-grotesk default
    index_html = root / "index.html"
    html_text = index_html.read_text(encoding="utf-8")
    font_marker = "ntm3-platform-fonts"
    if font_marker not in html_text:
        head_inject = """  <!-- ntm3-platform-fonts: NTM UI 3.1 (default #5 Sharp Grotesk) -->
  <link rel="preconnect" href="https://fonts.googleapis.com"/>
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin/>
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&family=Lora:wght@600;700&family=Newsreader:opsz,wght@6..72,600;6..72,700;6..72,800&family=Plus+Jakarta+Sans:wght@600;700;800&family=Space+Grotesk:wght@500;600;700&display=swap"/>
  <script>
    (function(){
      try {
        var p = JSON.parse(localStorage.getItem('ntm_appearance_v1') || '{}');
        var r = document.documentElement;
        r.setAttribute('data-ntm-typo', p.typography || 'sharp-grotesk');
        r.setAttribute('data-ntm-icons', p.iconStyle || 'color');
        r.setAttribute('data-ntm-borderless', p.borderless === false ? 'false' : 'true');
        r.setAttribute('data-ntm-density', p.density === 'compact' ? 'compact' : 'comfortable');
        r.setAttribute('data-ntm-motion', p.reducedMotion ? 'reduced' : 'full');
        if (p.textScale) r.style.setProperty('--ntm3-text-scale', String(Math.min(118, Math.max(90, Number(p.textScale))) / 100));
      } catch (e) {
        document.documentElement.setAttribute('data-ntm-typo', 'sharp-grotesk');
        document.documentElement.setAttribute('data-ntm-borderless', 'true');
      }
    })();
  </script>
</head>"""
        if "</head>" not in html_text:
            raise SystemExit("Anchor missing: </head> in index.html")
        html_text = html_text.replace("</head>", head_inject, 1)
        index_html.write_text(html_text, encoding="utf-8")

    # 5) src/main.jsx — Import ./ntm-ui3-global.css right after ./ntm-ui2.css & applyAppearance()
    main_jsx = src / "main.jsx"
    main_text = main_jsx.read_text(encoding="utf-8")
    if "import './ntm-ui3-global.css'" not in main_text:
        anchor = "import './ntm-ui2.css'"
        if anchor not in main_text:
            raise SystemExit("Anchor missing: import './ntm-ui2.css' in src/main.jsx")
        main_text = main_text.replace(
            anchor,
            """import './ntm-ui2.css'
import './ntm-ui3-global.css'
import { applyAppearance, readAppearance } from './lib/appearance.js'""",
            1,
        )
    if "applyAppearance(readAppearance())" not in main_text:
        anchor2 = "applyNTDesignProfile()"
        if anchor2 not in main_text:
            raise SystemExit("Anchor missing: applyNTDesignProfile() in src/main.jsx")
        main_text = main_text.replace(anchor2, f"{anchor2}\napplyAppearance(readAppearance())", 1)
    main_jsx.write_text(main_text, encoding="utf-8")

    # 6) src/pages/Profile.jsx — Add real App Appearance & Typography link
    profile_jsx = pages_dir / "Profile.jsx"
    if profile_jsx.exists():
        p_text = profile_jsx.read_text(encoding="utf-8")
        if "/settings/appearance" not in p_text:
            anchor = """              <SettingRow icon="fas fa-bell" title={t("Alert Preferences")} action={() => navigate('/alerts/settings')} />"""
            if anchor in p_text:
                p_text = p_text.replace(
                    anchor,
                    """              <SettingRow icon="fas fa-palette" title={t("App Appearance & Typography")} action={() => navigate('/settings/appearance')} trailing="fas fa-chevron-right" />
""" + anchor,
                    1,
                )
                profile_jsx.write_text(p_text, encoding="utf-8")

    # 7) src/App.jsx — Wire /settings/appearance, /settings, /appearance (idempotent)
    app_jsx = src / "App.jsx"
    app_text = app_jsx.read_text(encoding="utf-8")
    imp_line = "const AppearanceSettings    = lazy(() => import('./pages/AppearanceSettings'))"
    while f"{imp_line}\n{imp_line}" in app_text:
        app_text = app_text.replace(f"{imp_line}\n{imp_line}", imp_line)
    if imp_line not in app_text:
        anchor = "const NewsCollections       = lazy(() => import('./pages/NewsCollections'))"
        if anchor not in app_text:
            raise SystemExit("Anchor missing: NewsCollections lazy import in src/App.jsx")
        app_text = app_text.replace(anchor, f"{anchor}\n{imp_line}", 1)

    route_block = """          <Route path="/settings/appearance"     element={<AppearanceSettings />} />
          <Route path="/settings"                element={<Navigate to="/settings/appearance" replace />} />
          <Route path="/appearance"              element={<Navigate to="/settings/appearance" replace />} />"""
    while f"{route_block}\n{route_block}" in app_text:
        app_text = app_text.replace(f"{route_block}\n{route_block}", route_block)
    if 'path="/settings/appearance"' not in app_text:
        route_anchor = """          <Route path="/alerts/settings"         element={<AlertsSettings />} />"""
        if route_anchor not in app_text:
            raise SystemExit("Anchor missing: /alerts/settings route in src/App.jsx")
        app_text = app_text.replace(route_anchor, f"{route_block}\n{route_anchor}", 1)

    app_jsx.write_text(app_text, encoding="utf-8")
    print("Patched NewsTally web platform with NTM UI 3.1, Sharp Grotesk (#5) default, and /settings/appearance!")


if __name__ == "__main__":
    main()
