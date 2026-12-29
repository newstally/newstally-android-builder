#!/usr/bin/env python3
"""Upgrade NewsTally web /ntm-lab to NTM UI 3.1 (6 typography pairings, 20 realistic icons, refined UX)."""
from pathlib import Path
import sys


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_ntm_lab_ui3.py <private-repo-root>")
    root = Path(sys.argv[1]).resolve()
    src_dir = root / "src"
    comp_dir = src_dir / "components"
    pages_dir = src_dir / "pages"
    app_jsx = src_dir / "App.jsx"
    comp_dir.mkdir(parents=True, exist_ok=True)
    pages_dir.mkdir(parents=True, exist_ok=True)

    # 1) NTM UI 3.1 CSS — fluid borderless canvas + 6 real typography presets
    ntm3_css = """/* NTM UI 3.1 — Fluid Editorial System (NewsTally Media).
 * Additive & scoped so existing pages stay unaffected until opted in.
 */
:root {
  --ntm3-bg: #fbfbfd;
  --ntm3-elevated: #ffffff;
  --ntm3-sheet: #f2f4f8;
  --ntm3-wash: #e8ecf2;
  --ntm3-hairline: rgba(15, 23, 42, 0.085);
  --ntm3-hairline-strong: rgba(15, 23, 42, 0.16);
  --ntm3-ink: #0b1220;
  --ntm3-ink-2: #334155;
  --ntm3-muted: #647084;
  --ntm3-accent: #1769e0;
  --ntm3-accent-ink: #ffffff;
  --ntm3-accent-soft: rgba(23, 105, 224, 0.10);
  --ntm3-live: #dc2626;
  --ntm3-dock: rgba(255, 255, 255, 0.84);
  --ntm3-chip-on-bg: #0b1220;
  --ntm3-chip-on-ink: #ffffff;
  --ntm3-radius-media: 16px;
  --ntm3-radius-hero: 22px;
  --ntm3-reading-max: 62ch;
  --ntm3-spring: cubic-bezier(0.22, 1, 0.36, 1);
  --ntm3-font-head: 'Newsreader', 'Iowan Old Style', Georgia, serif;
  --ntm3-font-body: 'Inter', system-ui, -apple-system, sans-serif;
  --ntm3-font-meta: 'Inter', system-ui, -apple-system, sans-serif;
  --ntm3-track-head: -0.026em;
  --ntm3-lh-head: 1.12;
}

[data-theme="dark"],
.ntm3-oled {
  --ntm3-bg: #000000;
  --ntm3-elevated: #0b0b0e;
  --ntm3-sheet: #111116;
  --ntm3-wash: #1a1a21;
  --ntm3-hairline: rgba(255, 255, 255, 0.085);
  --ntm3-hairline-strong: rgba(255, 255, 255, 0.16);
  --ntm3-ink: #f7f8fa;
  --ntm3-ink-2: #c9d0dc;
  --ntm3-muted: #8b94a5;
  --ntm3-accent: #84b8ff;
  --ntm3-accent-ink: #041328;
  --ntm3-accent-soft: rgba(132, 184, 255, 0.14);
  --ntm3-live: #ff5b57;
  --ntm3-dock: rgba(16, 16, 20, 0.80);
  --ntm3-chip-on-bg: #f7f8fa;
  --ntm3-chip-on-ink: #000000;
  color-scheme: dark;
}

.ntm3-paper {
  --ntm3-bg: #fbfbfd;
  --ntm3-elevated: #ffffff;
  --ntm3-sheet: #f2f4f8;
  --ntm3-wash: #e8ecf2;
  --ntm3-hairline: rgba(15, 23, 42, 0.085);
  --ntm3-hairline-strong: rgba(15, 23, 42, 0.16);
  --ntm3-ink: #0b1220;
  --ntm3-ink-2: #334155;
  --ntm3-muted: #647084;
  --ntm3-accent: #1769e0;
  --ntm3-accent-ink: #ffffff;
  --ntm3-accent-soft: rgba(23, 105, 224, 0.10);
  --ntm3-live: #dc2626;
  --ntm3-dock: rgba(255, 255, 255, 0.84);
  --ntm3-chip-on-bg: #0b1220;
  --ntm3-chip-on-ink: #ffffff;
  color-scheme: light;
}

/* 6 Real Typography Pairings */
.ntm3-typo-editorial-serif {
  --ntm3-font-head: 'Newsreader', 'Iowan Old Style', Georgia, serif;
  --ntm3-font-body: 'Inter', system-ui, -apple-system, sans-serif;
  --ntm3-font-meta: 'Inter', system-ui, -apple-system, sans-serif;
  --ntm3-track-head: -0.028em;
  --ntm3-lh-head: 1.12;
}
.ntm3-typo-modern-sans {
  --ntm3-font-head: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  --ntm3-font-body: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  --ntm3-font-meta: 'Inter', system-ui, sans-serif;
  --ntm3-track-head: -0.036em;
  --ntm3-lh-head: 1.09;
}
.ntm3-typo-humanist-sans {
  --ntm3-font-head: 'Plus Jakarta Sans', 'Manrope', 'Segoe UI', system-ui, sans-serif;
  --ntm3-font-body: 'Plus Jakarta Sans', 'Manrope', system-ui, sans-serif;
  --ntm3-font-meta: 'Plus Jakarta Sans', system-ui, sans-serif;
  --ntm3-track-head: -0.024em;
  --ntm3-lh-head: 1.15;
}
.ntm3-typo-literary-classic {
  --ntm3-font-head: 'Lora', 'Palatino Linotype', Georgia, serif;
  --ntm3-font-body: 'Lora', 'Palatino Linotype', Georgia, serif;
  --ntm3-font-meta: 'Inter', system-ui, sans-serif;
  --ntm3-track-head: -0.016em;
  --ntm3-lh-head: 1.17;
}
.ntm3-typo-sharp-grotesk {
  --ntm3-font-head: 'Space Grotesk', 'Helvetica Neue', Arial, sans-serif;
  --ntm3-font-body: 'Inter', 'Helvetica Neue', Arial, sans-serif;
  --ntm3-font-meta: 'Space Grotesk', system-ui, sans-serif;
  --ntm3-track-head: -0.042em;
  --ntm3-lh-head: 1.06;
}
.ntm3-typo-mono-newsroom {
  --ntm3-font-head: 'Inter', system-ui, -apple-system, sans-serif;
  --ntm3-font-body: 'Inter', system-ui, -apple-system, sans-serif;
  --ntm3-font-meta: 'JetBrains Mono', ui-monospace, Menlo, Consolas, monospace;
  --ntm3-track-head: -0.030em;
  --ntm3-lh-head: 1.12;
}

.ntm3-canvas {
  background: var(--ntm3-bg);
  color: var(--ntm3-ink);
  font-family: var(--ntm3-font-body);
  transition: background-color 260ms var(--ntm3-spring), color 200ms ease;
}

.ntm3-head {
  font-family: var(--ntm3-font-head);
  letter-spacing: var(--ntm3-track-head);
  line-height: var(--ntm3-lh-head);
  text-wrap: balance;
}

.ntm3-meta {
  font-family: var(--ntm3-font-meta);
  font-variant-numeric: tabular-nums;
}

.ntm3-shell {
  max-width: 1200px;
  margin-inline: auto;
  padding: 20px clamp(16px, 3vw, 32px) 112px;
}

.ntm3-hairline-b { border-bottom: 1px solid var(--ntm3-hairline); }
.ntm3-hairline-t { border-top: 1px solid var(--ntm3-hairline); }

.ntm3-cat-rail {
  display: flex;
  align-items: center;
  gap: 20px;
  overflow-x: auto;
  scrollbar-width: none;
  -ms-overflow-style: none;
  border-bottom: 1px solid var(--ntm3-hairline);
}
.ntm3-cat-rail::-webkit-scrollbar { display: none; }

.ntm3-cat-btn {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 12px 2px;
  min-height: 46px;
  border: 0;
  background: transparent;
  color: var(--ntm3-muted);
  font-size: 13px;
  font-weight: 650;
  white-space: nowrap;
  cursor: pointer;
  transition: color 180ms ease;
}
.ntm3-cat-btn:hover,
.ntm3-cat-btn.is-active { color: var(--ntm3-ink); }
.ntm3-cat-btn.is-active::after {
  content: '';
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  height: 2px;
  border-radius: 999px;
  background: var(--ntm3-accent);
}

.ntm3-story-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  padding: 18px 10px;
  margin-inline: -10px;
  border-radius: 16px;
  border-bottom: 1px solid var(--ntm3-hairline);
  color: inherit;
  text-decoration: none;
  transition: background-color 180ms ease;
}
.ntm3-story-row:hover { background: var(--ntm3-elevated); }

.ntm3-hero-media img {
  transition: transform 520ms var(--ntm3-spring);
}
.ntm3-hero-media:hover img { transform: scale(1.03); }

.ntm3-dock-wrap {
  position: fixed;
  left: 0;
  right: 0;
  bottom: max(14px, env(safe-area-inset-bottom));
  display: flex;
  justify-content: center;
  padding-inline: 16px;
  pointer-events: none;
  z-index: 40;
}
.ntm3-dock {
  pointer-events: auto;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 6px;
  border-radius: 999px;
  background: var(--ntm3-dock);
  backdrop-filter: blur(26px) saturate(180%);
  -webkit-backdrop-filter: blur(26px) saturate(180%);
  box-shadow: 0 20px 52px rgba(0, 0, 0, 0.38), inset 0 0.5px 0 var(--ntm3-hairline-strong);
}
.ntm3-dock-item {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 40px;
  padding: 0 14px;
  border: 0;
  border-radius: 999px;
  background: transparent;
  color: var(--ntm3-muted);
  font-size: 12.5px;
  font-weight: 700;
  text-decoration: none;
  cursor: pointer;
  transition: background-color 200ms var(--ntm3-spring), color 180ms ease, transform 180ms var(--ntm3-spring);
}
.ntm3-dock-item:active { transform: scale(0.96); }
.ntm3-dock-item.is-active {
  background: var(--ntm3-chip-on-bg);
  color: var(--ntm3-chip-on-ink);
}

.ntm3-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 36px;
  align-items: start;
}
@media (min-width: 960px) {
  .ntm3-grid {
    grid-template-columns: minmax(0, 1.85fr) minmax(290px, 1fr);
    gap: 44px;
  }
  .ntm3-aside {
    border-left: 1px solid var(--ntm3-hairline);
    padding-left: 32px;
  }
}

@keyframes ntm3Pulse {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.4; transform: scale(0.76); }
}
.ntm3-live-dot {
  width: 7px;
  height: 7px;
  border-radius: 999px;
  background: var(--ntm3-live);
  flex-shrink: 0;
  animation: ntm3Pulse 1.7s ease-in-out infinite;
}

@media (prefers-reduced-motion: reduce) {
  .ntm3-canvas, .ntm3-cat-btn, .ntm3-story-row, .ntm3-dock-item, .ntm3-hero-media img { transition: none !important; }
  .ntm3-live-dot { animation: none !important; }
}
"""
    (src_dir / "ntm-ui3.css").write_text(ntm3_css, encoding="utf-8")

    # 2) 20 Sculpted Realistic Multi-Layer SVG Category Icons (color / duotone / outline / solid)
    icons_jsx = r"""import React from 'react'

export const NT_ICON_DEFS = [
  {
    id: 'all', label: 'Top Stories', group: 'Editorial', accent: '#60a5fa',
    color: '<rect x="3.2" y="4.2" width="17.6" height="15.6" rx="3.6" fill="#3b82f6" fill-opacity="0.18" stroke="#60a5fa" stroke-width="1.55"/><rect x="6.2" y="7" width="11.6" height="3.2" rx="1" fill="#60a5fa"/><path d="M6.2 13h5.2M6.2 16.2h5.2" stroke="#93c5fd" stroke-width="1.65" stroke-linecap="round"/><rect x="13.4" y="12.2" width="4.4" height="4.8" rx="1.1" fill="#60a5fa" fill-opacity="0.65"/>',
    duotone: '<rect x="3.2" y="4.2" width="17.6" height="15.6" rx="3.6" fill="currentColor" fill-opacity="0.16" stroke="currentColor" stroke-width="1.55"/><rect x="6.2" y="7" width="11.6" height="3.2" rx="1" fill="currentColor"/><path d="M6.2 13h5.2M6.2 16.2h5.2" stroke="currentColor" stroke-width="1.65" stroke-linecap="round"/><rect x="13.4" y="12.2" width="4.4" height="4.8" rx="1.1" fill="currentColor" fill-opacity="0.55"/>',
    outline: '<rect x="3.2" y="4.2" width="17.6" height="15.6" rx="3.6" stroke="currentColor" stroke-width="1.65"/><path d="M6.5 8.2h11M6.5 12.6h5M6.5 16h5" stroke="currentColor" stroke-width="1.65" stroke-linecap="round"/><rect x="13.5" y="12" width="4" height="4.6" rx="0.9" stroke="currentColor" stroke-width="1.5"/>',
    solid: '<path d="M6.8 3.5h10.4A3.8 3.8 0 0 1 21 7.3v9.4a3.8 3.8 0 0 1-3.8 3.8H6.8A3.8 3.8 0 0 1 3 16.7V7.3a3.8 3.8 0 0 1 3.8-3.8ZM6.2 6.8v3h11.6v-3H6.2Zm0 5.4a.85.85 0 0 0 0 1.7h5a.85.85 0 0 0 0-1.7h-5Zm0 3.4a.85.85 0 0 0 0 1.7h5a.85.85 0 0 0 0-1.7h-5Zm7.2-3.4V17h4.4v-4.8h-4.4Z" fill="currentColor"/>',
  },
  {
    id: 'live', label: 'Live', group: 'Editorial', accent: '#ff5b57',
    color: '<circle cx="12" cy="12" r="9" fill="#ef4444" fill-opacity="0.14"/><path d="M7.6 16.2a6.1 6.1 0 0 1 0-8.4M16.4 7.8a6.1 6.1 0 0 1 0 8.4" stroke="#ff5b57" stroke-width="1.8" stroke-linecap="round"/><path d="M4.8 18.8a9.8 9.8 0 0 1 0-13.6M19.2 5.2a9.8 9.8 0 0 1 0 13.6" stroke="#fca5a5" stroke-width="1.5" stroke-linecap="round" opacity="0.85"/><path d="M12 14.5v5" stroke="#ff5b57" stroke-width="1.8" stroke-linecap="round"/><circle cx="12" cy="11.6" r="2.9" fill="#ff5b57"/>',
    duotone: '<circle cx="12" cy="12" r="9" fill="currentColor" fill-opacity="0.14"/><path d="M7.6 16.2a6.1 6.1 0 0 1 0-8.4M16.4 7.8a6.1 6.1 0 0 1 0 8.4M4.8 18.8a9.8 9.8 0 0 1 0-13.6M19.2 5.2a9.8 9.8 0 0 1 0 13.6M12 14.5v5" stroke="currentColor" stroke-width="1.65" stroke-linecap="round"/><circle cx="12" cy="11.6" r="2.8" fill="currentColor"/>',
    outline: '<circle cx="12" cy="11.6" r="2.4" stroke="currentColor" stroke-width="1.75"/><path d="M12 14v5.2M7.8 15.8a6 6 0 0 1 0-8.2M16.2 7.6a6 6 0 0 1 0 8.2M4.8 18.8a9.8 9.8 0 0 1 0-13.6M19.2 5.2a9.8 9.8 0 0 1 0 13.6" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>',
    solid: '<circle cx="12" cy="11.5" r="3.2" fill="currentColor"/><path d="M12 14.5v5.3M7.5 16a6.4 6.4 0 0 1 0-8.8M16.5 7.2a6.4 6.4 0 0 1 0 8.8M4.6 18.8a10 10 0 0 1 0-14M19.4 4.8a10 10 0 0 1 0 14" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>',
  },
  {
    id: 'national', label: 'National', group: 'Core Beats', accent: '#f59e0b',
    color: '<rect x="3.2" y="4.8" width="17.6" height="4.8" rx="1.6" fill="#ff9933" fill-opacity="0.9"/><rect x="3.2" y="9.6" width="17.6" height="4.8" fill="#f8fafc" fill-opacity="0.94"/><rect x="3.2" y="14.4" width="17.6" height="4.8" rx="1.6" fill="#138808" fill-opacity="0.88"/><circle cx="12" cy="12" r="2.2" fill="none" stroke="#1d4ed8" stroke-width="1.2"/><circle cx="12" cy="12" r="0.7" fill="#1d4ed8"/><rect x="3.2" y="4.8" width="17.6" height="14.4" rx="2.6" stroke="#94a3b8" stroke-opacity="0.35" stroke-width="1"/>',
    duotone: '<circle cx="12" cy="12" r="8.8" fill="currentColor" fill-opacity="0.14" stroke="currentColor" stroke-width="1.65"/><circle cx="12" cy="12" r="1.9" fill="currentColor"/><path d="M12 3.2v6.9M12 13.9v6.9M3.2 12h6.9M13.9 12h6.9M5.8 5.8l4.8 4.8M13.4 13.4l4.8 4.8M18.2 5.8l-4.8 4.8M10.6 13.4l-4.8 4.8" stroke="currentColor" stroke-width="1.15" stroke-linecap="round"/>',
    outline: '<circle cx="12" cy="12" r="8.5" stroke="currentColor" stroke-width="1.7"/><circle cx="12" cy="12" r="1.8" stroke="currentColor" stroke-width="1.5"/><path d="M12 3.5v6.6M12 13.9v6.6M3.5 12h6.6M13.9 12h6.6M6 6l4.6 4.6M13.4 13.4L18 18M18 6l-4.6 4.6M10.6 13.4L6 18" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/>',
    solid: '<path d="M12 2.8a9.2 9.2 0 1 0 0 18.4 9.2 9.2 0 0 0 0-18.4Zm0 2.5a6.7 6.7 0 1 1 0 13.4 6.7 6.7 0 0 1 0-13.4Zm0 1.4a.8.8 0 0 0-.8.8v2.7a2.1 2.1 0 0 0-1.1 1.1H7.4a.8.8 0 1 0 0 1.6h2.7c.2.45.6.85 1.1 1.1v2.7a.8.8 0 1 0 1.6 0v-2.7c.45-.2.85-.6 1.1-1.1h2.7a.8.8 0 1 0 0-1.6h-2.7a2.1 2.1 0 0 0-1.1-1.1V7.5a.8.8 0 0 0-.8-.8Z" fill="currentColor"/>',
  },
  {
    id: 'world', label: 'World', group: 'Core Beats', accent: '#38bdf8',
    color: '<circle cx="12" cy="12" r="8.8" fill="#0ea5e9" fill-opacity="0.22" stroke="#38bdf8" stroke-width="1.6"/><path d="M6.4 8.5c1.6-.4 2.5.4 2.8 1.5s-1.2 1.8-.9 3 .9 2.2 0 3.2c-1-.8-2.3-2.4-2.7-4.2-.2-1.2.1-2.5.8-3.5Zm8.6-2.4c1.8.8 3.2 2.4 3.6 4.4-1.2.2-2.1-.6-2.9.2-.7.7-.2 2.3-1.2 2.9-.8.5-2.1-.4-2.4-1.4-.3-1.2.8-2.2.8-3.5 0-1.1.8-2.2 2.1-2.6Z" fill="#22c55e" fill-opacity="0.72"/><ellipse cx="12" cy="12" rx="4" ry="8.7" stroke="#bae6fd" stroke-opacity="0.45" stroke-width="1.1"/><path d="M3.5 12h17" stroke="#bae6fd" stroke-opacity="0.4" stroke-width="1"/>',
    duotone: '<circle cx="12" cy="12" r="8.6" fill="currentColor" fill-opacity="0.16" stroke="currentColor" stroke-width="1.65"/><path d="M7.1 8.8c1.5-.3 2.2.5 2.4 1.5s-1 1.8-.6 2.8c.4 1 .9 2 .1 2.9-1.1-1-1.9-2.4-2.1-4-.2-1.1 0-2.3.2-3.2Zm8.3-2.2c1.5.7 2.8 2.2 3.1 4-1.1.1-1.8-.5-2.5.2-.6.6-.1 2-.9 2.6-.7.4-1.8-.4-2.1-1.3-.3-1.1.7-2 .7-3.2 0-.9.6-1.9 1.7-2.3Z" fill="currentColor" fill-opacity="0.45"/><ellipse cx="12" cy="12" rx="3.9" ry="8.6" stroke="currentColor" stroke-width="1.2" opacity="0.55"/>',
    outline: '<circle cx="12" cy="12" r="8.5" stroke="currentColor" stroke-width="1.7"/><ellipse cx="12" cy="12" rx="3.7" ry="8.5" stroke="currentColor" stroke-width="1.45"/><path d="M3.8 9.2h16.4M3.8 14.8h16.4" stroke="currentColor" stroke-width="1.4"/>',
    solid: '<circle cx="12" cy="12" r="9" fill="currentColor"/><path d="M12 3.3c-1.8 0-3.4 3.9-3.4 8.7s1.6 8.7 3.4 8.7 3.4-3.9 3.4-8.7-1.6-8.7-3.4-8.7Z" fill="none" stroke="var(--ntm3-bg,#000)" stroke-width="1.4"/><path d="M3.7 9.5h16.6M3.7 14.5h16.6" stroke="var(--ntm3-bg,#000)" stroke-width="1.35"/>',
  },
  {
    id: 'politics', label: 'Politics', group: 'Core Beats', accent: '#94a3b8',
    color: '<path d="M7.5 10a4.5 4.5 0 0 1 9 0" fill="#cbd5e1" fill-opacity="0.3" stroke="#cbd5e1" stroke-width="1.55"/><path d="M12 3.4v2.1" stroke="#f59e0b" stroke-width="1.7" stroke-linecap="round"/><path d="M3.8 10h16.4M6 10.6v7M10 10.6v7M14 10.6v7M18 10.6v7M3.5 19.2h17" stroke="#94a3b8" stroke-width="1.85" stroke-linecap="round"/>',
    duotone: '<path d="M7.5 10a4.5 4.5 0 0 1 9 0Z" fill="currentColor" fill-opacity="0.22" stroke="currentColor" stroke-width="1.6"/><path d="M12 3.4v2.1M3.8 10h16.4M6 10.8v6.8M10 10.8v6.8M14 10.8v6.8M18 10.8v6.8M3.5 19.2h17" stroke="currentColor" stroke-width="1.65" stroke-linecap="round"/>',
    outline: '<path d="M7.5 10a4.5 4.5 0 0 1 9 0M12 3.4v2M3.8 10h16.4M6 10.8v6.8M10 10.8v6.8M14 10.8v6.8M18 10.8v6.8M3.5 19.2h17" stroke="currentColor" stroke-width="1.65" stroke-linecap="round"/>',
    solid: '<path d="M12 3a1 1 0 0 1 1 1v1.1A5.2 5.2 0 0 1 17.2 10h2.8a1 1 0 1 1 0 2H4a1 1 0 1 1 0-2h2.8A5.2 5.2 0 0 1 11 5.1V4a1 1 0 0 1 1-1Zm-6.8 9.6h2.2V18H5.2v-5.4Zm4.1 0h2.1V18H9.3v-5.4Zm3.8 0h2.1V18h-2.1v-5.4Zm4.1 0h2.1V18h-2.1v-5.4ZM3.6 18.8h16.8a1 1 0 1 1 0 2H3.6a1 1 0 1 1 0-2Z" fill="currentColor"/>',
  },
  {
    id: 'business', label: 'Business', group: 'Core Beats', accent: '#10b981',
    color: '<rect x="4.5" y="13.5" width="3.2" height="6" rx="1" fill="#10b981" fill-opacity="0.45"/><rect x="10.4" y="10.2" width="3.2" height="9.3" rx="1" fill="#10b981" fill-opacity="0.72"/><rect x="16.3" y="6.8" width="3.2" height="12.7" rx="1" fill="#10b981"/><path d="m4.8 10.2 5.3-3.5 4.2 2.2 5.2-4.6M16.2 4.3h3.3v3.3" stroke="#6ee7b7" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>',
    duotone: '<rect x="4.5" y="13.5" width="3.2" height="6" rx="1" fill="currentColor" fill-opacity="0.35"/><rect x="10.4" y="10.2" width="3.2" height="9.3" rx="1" fill="currentColor" fill-opacity="0.58"/><rect x="16.3" y="6.8" width="3.2" height="12.7" rx="1" fill="currentColor"/><path d="m4.8 10.2 5.3-3.5 4.2 2.2 5.2-4.6M16.2 4.3h3.3v3.3" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"/>',
    outline: '<path d="M4 19.2h16M5.2 14.2l4.4-4.2 3.8 2.8L19 6.6M15.6 6.6H19V10" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"/>',
    solid: '<rect x="4" y="13" width="4" height="7" rx="1.2" fill="currentColor" opacity="0.55"/><rect x="10" y="9.5" width="4" height="10.5" rx="1.2" fill="currentColor" opacity="0.8"/><rect x="16" y="5.5" width="4" height="14.5" rx="1.2" fill="currentColor"/>',
  },
  {
    id: 'technology', label: 'Technology', group: 'Core Beats', accent: '#38bdf8',
    color: '<path d="M9 3.4v3M15 3.4v3M9 17.6v3M15 17.6v3M3.4 9h3M3.4 15h3M17.6 9h3M17.6 15h3" stroke="#84b8ff" stroke-width="1.7" stroke-linecap="round"/><rect x="6.5" y="6.5" width="11" height="11" rx="2.8" fill="#0ea5e9" fill-opacity="0.20" stroke="#38bdf8" stroke-width="1.65"/><rect x="9.6" y="9.6" width="4.8" height="4.8" rx="1.2" fill="#38bdf8"/><circle cx="12" cy="12" r="1.2" fill="#082f49"/>',
    duotone: '<path d="M9 3.4v3M15 3.4v3M9 17.6v3M15 17.6v3M3.4 9h3M3.4 15h3M17.6 9h3M17.6 15h3" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/><rect x="6.5" y="6.5" width="11" height="11" rx="2.8" fill="currentColor" fill-opacity="0.18" stroke="currentColor" stroke-width="1.65"/><rect x="9.6" y="9.6" width="4.8" height="4.8" rx="1.2" fill="currentColor"/>',
    outline: '<rect x="6.5" y="6.5" width="11" height="11" rx="2.8" stroke="currentColor" stroke-width="1.65"/><rect x="9.8" y="9.8" width="4.4" height="4.4" rx="1" stroke="currentColor" stroke-width="1.5"/><path d="M9 3.4v3M15 3.4v3M9 17.6v3M15 17.6v3M3.4 9h3M3.4 15h3M17.6 9h3M17.6 15h3" stroke="currentColor" stroke-width="1.65" stroke-linecap="round"/>',
    solid: '<path d="M9.5 3a1 1 0 0 1 1 1v1.8h3V4a1 1 0 1 1 2 0v1.8h.2A2.8 2.8 0 0 1 18.5 8.6v.2H20a1 1 0 1 1 0 2h-1.5v2.4H20a1 1 0 1 1 0 2h-1.5v.2a2.8 2.8 0 0 1-2.8 2.8h-.2V20a1 1 0 1 1-2 0v-1.8h-3V20a1 1 0 1 1-2 0v-1.8h-.2a2.8 2.8 0 0 1-2.8-2.8v-.2H4a1 1 0 1 1 0-2h1.5v-2.4H4a1 1 0 1 1 0-2h1.5v-.2A2.8 2.8 0 0 1 8.3 5.8h.2V4a1 1 0 0 1 1-1Zm.3 6.8v4.4h4.4V9.8H9.8Z" fill="currentColor"/>',
  },
  {
    id: 'cricket', label: 'Cricket', group: 'Core Beats', accent: '#ef4444',
    color: '<path d="M16.2 3.8 20 7.6 11.6 16l-3.8-3.8 8.4-8.4Z" fill="#fde68a" fill-opacity="0.82" stroke="#f59e0b" stroke-width="1.4" stroke-linejoin="round"/><path d="M9.7 14.3 5.8 18.2a1.45 1.45 0 0 0 2.05 2.05l3.9-3.9" stroke="#cbd5e1" stroke-width="1.9" stroke-linecap="round"/><circle cx="7" cy="7" r="3" fill="#dc2626"/><path d="M5.1 5.1c1.1 1.4 2.4 2.7 3.8 3.8" stroke="#fecaca" stroke-width="1.1" stroke-dasharray="1.3 1.1" stroke-linecap="round"/>',
    duotone: '<path d="M16.2 3.8 20 7.6 11.6 16l-3.8-3.8 8.4-8.4Z" fill="currentColor" fill-opacity="0.22" stroke="currentColor" stroke-width="1.65" stroke-linejoin="round"/><path d="M9.7 14.3 5.8 18.2a1.45 1.45 0 0 0 2.05 2.05l3.9-3.9" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/><circle cx="7" cy="7" r="2.9" fill="currentColor"/>',
    outline: '<path d="M16.2 3.8 20 7.6 11.6 16l-3.8-3.8 8.4-8.4ZM9.7 14.3 5.8 18.2a1.45 1.45 0 0 0 2.05 2.05l3.9-3.9" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"/><circle cx="7" cy="7" r="2.7" stroke="currentColor" stroke-width="1.6"/>',
    solid: '<path d="M7 4a3 3 0 1 1 0 6 3 3 0 0 1 0-6Zm9-.4a1.2 1.2 0 0 1 1.7 0l2.7 2.7a1.2 1.2 0 0 1 0 1.7L12 16.4l-4.2 4.2a1.8 1.8 0 1 1-2.55-2.55l4.2-4.2-.8-.8a1.2 1.2 0 0 1 0-1.7L16 3.6Z" fill="currentColor"/>',
  },
  {
    id: 'sports', label: 'Sports', group: 'Core Beats', accent: '#f59e0b',
    color: '<path d="M6.8 4.8h10.4v5a5.2 5.2 0 0 1-10.4 0v-5Z" fill="#f59e0b" fill-opacity="0.82" stroke="#fbbf24" stroke-width="1.4" stroke-linejoin="round"/><path d="M6.8 6.5H4.4a2.3 2.3 0 0 0 2.3 3.9M17.2 6.5h2.4a2.3 2.3 0 0 1-2.3 3.9" stroke="#fbbf24" stroke-width="1.65" stroke-linecap="round"/><path d="M12 15v3.6M8.2 19.2h7.6" stroke="#fde68a" stroke-width="1.9" stroke-linecap="round"/>',
    duotone: '<path d="M6.8 4.8h10.4v5a5.2 5.2 0 0 1-10.4 0v-5Z" fill="currentColor" fill-opacity="0.22" stroke="currentColor" stroke-width="1.65" stroke-linejoin="round"/><path d="M6.8 6.5H4.4a2.3 2.3 0 0 0 2.3 3.9M17.2 6.5h2.4a2.3 2.3 0 0 1-2.3 3.9M12 15v3.6M8.2 19.2h7.6" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/>',
    outline: '<path d="M6.8 4.8h10.4v5a5.2 5.2 0 0 1-10.4 0v-5ZM6.8 6.5H4.4a2.3 2.3 0 0 0 2.3 3.9M17.2 6.5h2.4a2.3 2.3 0 0 1-2.3 3.9M12 15v3.6M8.2 19.2h7.6" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"/>',
    solid: '<path d="M6.2 4h11.6a1 1 0 0 1 1 1v.8h1a2.8 2.8 0 0 1-2 5.4A6 6 0 0 1 13 15.6V18h2.8a1 1 0 1 1 0 2H8.2a1 1 0 1 1 0-2H11v-2.4a6 6 0 0 1-4.8-4.4 2.8 2.8 0 0 1-2-5.4h1V5a1 1 0 0 1 1-1Z" fill="currentColor"/>',
  },
  {
    id: 'health', label: 'Health', group: 'Core Beats', accent: '#f43f5e',
    color: '<path d="M12 20S4.2 15.1 4.2 9.4A4.3 4.3 0 0 1 12 6.7a4.3 4.3 0 0 1 7.8 2.7c0 5.7-7.8 10.6-7.8 10.6Z" fill="#f43f5e" fill-opacity="0.24" stroke="#fb7185" stroke-width="1.65" stroke-linejoin="round"/><path d="M7.6 12h2.2l1.3-2.6 1.7 4.8 1.2-2.2h2.4" stroke="#ffe4e6" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"/>',
    duotone: '<path d="M12 20S4.2 15.1 4.2 9.4A4.3 4.3 0 0 1 12 6.7a4.3 4.3 0 0 1 7.8 2.7c0 5.7-7.8 10.6-7.8 10.6Z" fill="currentColor" fill-opacity="0.18" stroke="currentColor" stroke-width="1.65" stroke-linejoin="round"/><path d="M7.6 12h2.2l1.3-2.6 1.7 4.8 1.2-2.2h2.4" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>',
    outline: '<path d="M12 20S4.2 15.1 4.2 9.4A4.3 4.3 0 0 1 12 6.7a4.3 4.3 0 0 1 7.8 2.7c0 5.7-7.8 10.6-7.8 10.6Z" stroke="currentColor" stroke-width="1.65" stroke-linejoin="round"/><path d="M7.6 12h2.2l1.3-2.6 1.7 4.8 1.2-2.2h2.4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>',
    solid: '<path d="M12 20.4C9.5 18.8 3.8 14.5 3.8 9.2A4.7 4.7 0 0 1 12 6a4.7 4.7 0 0 1 8.2 3.2c0 5.3-5.7 9.6-8.2 11.2Z" fill="currentColor"/>',
  },
  {
    id: 'education', label: 'Education', group: 'Core Beats', accent: '#60a5fa',
    color: '<path d="M6.6 11.6V16c0 1.6 2.4 3.1 5.4 3.1s5.4-1.5 5.4-3.1v-4.4" fill="#38bdf8" fill-opacity="0.20" stroke="#60a5fa" stroke-width="1.6"/><path d="M2.8 9.2 12 4.8l9.2 4.4L12 13.6 2.8 9.2Z" fill="#60a5fa" stroke="#93c5fd" stroke-width="1.35" stroke-linejoin="round"/><path d="M20.6 9.6v5.2" stroke="#fbbf24" stroke-width="1.75" stroke-linecap="round"/><circle cx="20.6" cy="15.8" r="1.2" fill="#fbbf24"/>',
    duotone: '<path d="M6.6 11.6V16c0 1.6 2.4 3.1 5.4 3.1s5.4-1.5 5.4-3.1v-4.4" fill="currentColor" fill-opacity="0.16" stroke="currentColor" stroke-width="1.65"/><path d="M2.8 9.2 12 4.8l9.2 4.4L12 13.6 2.8 9.2Z" fill="currentColor" fill-opacity="0.26" stroke="currentColor" stroke-width="1.65" stroke-linejoin="round"/><path d="M20.6 9.6v5.6" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/>',
    outline: '<path d="M2.8 9.2 12 4.8l9.2 4.4L12 13.6 2.8 9.2ZM6.6 11.6V16c0 1.6 2.4 3.1 5.4 3.1s5.4-1.5 5.4-3.1v-4.4M20.6 9.6v5.6" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"/>',
    solid: '<path d="m12 4.2 9.4 4.7a.7.7 0 0 1 0 1.26l-.8.4v4.2a1 1 0 1 1-2 0v-3.2L12 14.9 2.6 10.16a.7.7 0 0 1 0-1.26L12 4.2ZM6.3 12.6l5.7 2.85 5.7-2.85V16c0 1.9-2.6 3.5-5.7 3.5S6.3 17.9 6.3 16v-3.4Z" fill="currentColor"/>',
  },
  {
    id: 'entertainment', label: 'Entertainment', group: 'Core Beats', accent: '#fb7185',
    color: '<rect x="3.5" y="9" width="17" height="10.8" rx="2.6" fill="#fb7185" fill-opacity="0.20" stroke="#fb7185" stroke-width="1.6"/><path d="M3.8 9 19.6 5.4l.8 3.6H3.8Z" fill="#fdba74" fill-opacity="0.35" stroke="#fdba74" stroke-width="1.4" stroke-linejoin="round"/><path d="m10.4 11.8 4.4 2.6-4.4 2.6v-5.2Z" fill="#ffe4e6"/>',
    duotone: '<rect x="3.5" y="9" width="17" height="10.8" rx="2.6" fill="currentColor" fill-opacity="0.16" stroke="currentColor" stroke-width="1.65"/><path d="M3.8 9 19.6 5.4l.8 3.6H3.8Z" fill="currentColor" fill-opacity="0.24" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/><path d="m10.4 11.8 4.4 2.6-4.4 2.6v-5.2Z" fill="currentColor"/>',
    outline: '<rect x="3.5" y="6" width="17" height="13" rx="3" stroke="currentColor" stroke-width="1.65"/><path d="m10.2 9.8 4.6 2.7-4.6 2.7V9.8Z" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/>',
    solid: '<path d="M6.8 5.2h10.4a3.6 3.6 0 0 1 3.6 3.6v6.4a3.6 3.6 0 0 1-3.6 3.6H6.8a3.6 3.6 0 0 1-3.6-3.6V8.8a3.6 3.6 0 0 1 3.6-3.6Zm3.4 4.1a.7.7 0 0 0-1 .62v4.16a.7.7 0 0 0 1.05.6l3.6-2.08a.7.7 0 0 0 0-1.2l-3.65-2.1Z" fill="currentColor"/>',
  },
  {
    id: 'science', label: 'Science', group: 'Core Beats', accent: '#22d3ee',
    color: '<ellipse cx="12" cy="12" rx="9" ry="3.8" transform="rotate(32 12 12)" fill="#06b6d4" fill-opacity="0.10" stroke="#22d3ee" stroke-width="1.6"/><ellipse cx="12" cy="12" rx="9" ry="3.8" transform="rotate(-32 12 12)" stroke="#67e8f9" stroke-width="1.6"/><circle cx="12" cy="12" r="2.4" fill="#a5f3fc"/><circle cx="18.6" cy="15.8" r="1.4" fill="#22d3ee"/>',
    duotone: '<ellipse cx="12" cy="12" rx="9" ry="3.8" transform="rotate(32 12 12)" fill="currentColor" fill-opacity="0.12" stroke="currentColor" stroke-width="1.6"/><ellipse cx="12" cy="12" rx="9" ry="3.8" transform="rotate(-32 12 12)" stroke="currentColor" stroke-width="1.6"/><circle cx="12" cy="12" r="2.2" fill="currentColor"/>',
    outline: '<circle cx="12" cy="12" r="1.9" stroke="currentColor" stroke-width="1.6"/><ellipse cx="12" cy="12" rx="9" ry="3.8" transform="rotate(32 12 12)" stroke="currentColor" stroke-width="1.55"/><ellipse cx="12" cy="12" rx="9" ry="3.8" transform="rotate(-32 12 12)" stroke="currentColor" stroke-width="1.55"/>',
    solid: '<circle cx="12" cy="12" r="2.6" fill="currentColor"/><ellipse cx="12" cy="12" rx="9" ry="3.6" transform="rotate(32 12 12)" stroke="currentColor" stroke-width="1.95" fill="none"/><ellipse cx="12" cy="12" rx="9" ry="3.6" transform="rotate(-32 12 12)" stroke="currentColor" stroke-width="1.95" fill="none"/>',
  },
  {
    id: 'weather', label: 'Weather', group: 'Core Beats', accent: '#fbbf24',
    color: '<circle cx="15.4" cy="8.2" r="3.4" fill="#fbbf24"/><path d="M15.4 2.8v1.4M20.8 8.2h-1.4M19.2 4.4l-1 1" stroke="#fde68a" stroke-width="1.5" stroke-linecap="round"/><path d="M7.2 18.6h9.2a3.3 3.3 0 0 0 .5-6.56 4.8 4.8 0 0 0-9.1.14 3.2 3.2 0 0 0-.6 6.42Z" fill="#7dd3fc" fill-opacity="0.82" stroke="#bae6fd" stroke-width="1.2"/>',
    duotone: '<circle cx="15.4" cy="8.2" r="3.1" fill="currentColor" fill-opacity="0.35"/><path d="M7.2 18.6h9.2a3.3 3.3 0 0 0 .5-6.56 4.8 4.8 0 0 0-9.1.14 3.2 3.2 0 0 0-.6 6.42Z" fill="currentColor" fill-opacity="0.18" stroke="currentColor" stroke-width="1.65" stroke-linejoin="round"/>',
    outline: '<path d="M12.6 6.8a3.2 3.2 0 1 1 4.6 3.5M7.2 18.6h9.2a3.3 3.3 0 0 0 .5-6.56 4.8 4.8 0 0 0-9.1.14 3.2 3.2 0 0 0-.6 6.42Z" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"/>',
    solid: '<circle cx="15.5" cy="8.2" r="3.4" fill="currentColor" opacity="0.65"/><path d="M7.2 19.2h9.2a3.6 3.6 0 0 0 .5-7.15A5 5 0 0 0 7.4 11.7a3.6 3.6 0 0 0-.2 7.5Z" fill="currentColor"/>',
  },
  {
    id: 'general', label: 'General', group: 'Core Beats', accent: '#94a3b8',
    color: '<rect x="3.8" y="3.8" width="7.2" height="7.2" rx="2.2" fill="#84b8ff" fill-opacity="0.82"/><rect x="13" y="3.8" width="7.2" height="7.2" rx="2.2" fill="#94a3b8" fill-opacity="0.35" stroke="#cbd5e1" stroke-width="1.2"/><rect x="3.8" y="13" width="7.2" height="7.2" rx="2.2" fill="#94a3b8" fill-opacity="0.35" stroke="#cbd5e1" stroke-width="1.2"/><rect x="13" y="13" width="7.2" height="7.2" rx="2.2" fill="#84b8ff" fill-opacity="0.48"/>',
    duotone: '<rect x="3.8" y="3.8" width="7.2" height="7.2" rx="2.2" fill="currentColor" fill-opacity="0.28" stroke="currentColor" stroke-width="1.6"/><rect x="13" y="3.8" width="7.2" height="7.2" rx="2.2" stroke="currentColor" stroke-width="1.6"/><rect x="3.8" y="13" width="7.2" height="7.2" rx="2.2" stroke="currentColor" stroke-width="1.6"/><rect x="13" y="13" width="7.2" height="7.2" rx="2.2" fill="currentColor" fill-opacity="0.28" stroke="currentColor" stroke-width="1.6"/>',
    outline: '<rect x="3.8" y="3.8" width="7.2" height="7.2" rx="2.2" stroke="currentColor" stroke-width="1.65"/><rect x="13" y="3.8" width="7.2" height="7.2" rx="2.2" stroke="currentColor" stroke-width="1.65"/><rect x="3.8" y="13" width="7.2" height="7.2" rx="2.2" stroke="currentColor" stroke-width="1.65"/><rect x="13" y="13" width="7.2" height="7.2" rx="2.2" stroke="currentColor" stroke-width="1.65"/>',
    solid: '<rect x="3.8" y="3.8" width="7.4" height="7.4" rx="2.2" fill="currentColor"/><rect x="12.8" y="3.8" width="7.4" height="7.4" rx="2.2" fill="currentColor" opacity="0.65"/><rect x="3.8" y="12.8" width="7.4" height="7.4" rx="2.2" fill="currentColor" opacity="0.65"/><rect x="12.8" y="12.8" width="7.4" height="7.4" rx="2.2" fill="currentColor"/>',
  },
  {
    id: 'ntquick', label: 'NTquick', group: 'Editorial', accent: '#38bdf8',
    color: '<rect x="5" y="3.4" width="14" height="17.2" rx="3.4" fill="#0ea5e9" fill-opacity="0.20" stroke="#38bdf8" stroke-width="1.65"/><path d="M13 6.8 8.4 12.6h3.6l-1.1 4.6 4.7-5.8H12l1-4.6Z" fill="#fbbf24" stroke="#fef3c7" stroke-width="0.6" stroke-linejoin="round"/>',
    duotone: '<rect x="5" y="3.4" width="14" height="17.2" rx="3.4" fill="currentColor" fill-opacity="0.16" stroke="currentColor" stroke-width="1.65"/><path d="M13 6.8 8.4 12.6h3.6l-1.1 4.6 4.7-5.8H12l1-4.6Z" fill="currentColor"/>',
    outline: '<rect x="5" y="3.4" width="14" height="17.2" rx="3.4" stroke="currentColor" stroke-width="1.65"/><path d="M13 6.8 8.4 12.6h3.6l-1.1 4.6 4.7-5.8H12l1-4.6Z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/>',
    solid: '<path d="M8.4 3h7.2A3.8 3.8 0 0 1 19.4 6.8v10.4a3.8 3.8 0 0 1-3.8 3.8H8.4a3.8 3.8 0 0 1-3.8-3.8V6.8A3.8 3.8 0 0 1 8.4 3Zm4.8 3.8L8.4 12.6H12l-1.1 4.6 4.7-5.8H12l1.2-4.6Z" fill="currentColor"/>',
  },
  {
    id: 'developing', label: 'Developing', group: 'Editorial', accent: '#60a5fa',
    color: '<path d="M6 6.8v10.4" stroke="#60a5fa" stroke-opacity="0.55" stroke-width="1.8" stroke-linecap="round"/><circle cx="6" cy="6.4" r="2.4" fill="#ff5b57"/><circle cx="6" cy="12" r="2" fill="#60a5fa"/><circle cx="6" cy="17.6" r="1.9" fill="#0c0c0f" stroke="#60a5fa" stroke-width="1.5"/><path d="M11 6.4h8.6M11 12h6.8M11 17.6h4.8" stroke="#93c5fd" stroke-width="1.9" stroke-linecap="round"/>',
    duotone: '<path d="M6 6.8v10.4" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" opacity="0.5"/><circle cx="6" cy="6.4" r="2.3" fill="currentColor"/><circle cx="6" cy="12" r="2" fill="currentColor" fill-opacity="0.55"/><circle cx="6" cy="17.6" r="1.9" stroke="currentColor" stroke-width="1.5"/><path d="M11 6.4h8.6M11 12h6.8M11 17.6h4.8" stroke="currentColor" stroke-width="1.85" stroke-linecap="round"/>',
    outline: '<circle cx="6" cy="6.4" r="2" stroke="currentColor" stroke-width="1.6"/><circle cx="6" cy="12" r="2" stroke="currentColor" stroke-width="1.6"/><circle cx="6" cy="17.6" r="2" stroke="currentColor" stroke-width="1.6"/><path d="M11 6.4h8.6M11 12h6.8M11 17.6h4.8" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/>',
    solid: '<circle cx="6" cy="6.4" r="2.5" fill="currentColor"/><circle cx="6" cy="12" r="2.2" fill="currentColor"/><circle cx="6" cy="17.6" r="2" fill="currentColor"/><path d="M11 5.5h8.6a.9.9 0 0 1 0 1.8H11a.9.9 0 0 1 0-1.8Zm0 5.6h6.8a.9.9 0 0 1 0 1.8H11a.9.9 0 0 1 0-1.8Zm0 5.6h4.8a.9.9 0 0 1 0 1.8H11a.9.9 0 0 1 0-1.8Z" fill="currentColor"/>',
  },
  {
    id: 'editors-choice', label: "Editor's Choice", group: 'Editorial', accent: '#fbbf24',
    color: '<path d="M6.2 4.2h11.6a1.6 1.6 0 0 1 1.6 1.6v14.2L12 15.8 4.6 20V5.8a1.6 1.6 0 0 1 1.6-1.6Z" fill="#3b82f6" fill-opacity="0.24" stroke="#84b8ff" stroke-width="1.6" stroke-linejoin="round"/><path d="m12 7.2 1 2.1 2.3.33-1.66 1.62.4 2.28L12 12.45l-2.04 1.08.4-2.28-1.66-1.62 2.3-.33L12 7.2Z" fill="#fbbf24"/>',
    duotone: '<path d="M6.2 4.2h11.6a1.6 1.6 0 0 1 1.6 1.6v14.2L12 15.8 4.6 20V5.8a1.6 1.6 0 0 1 1.6-1.6Z" fill="currentColor" fill-opacity="0.18" stroke="currentColor" stroke-width="1.65" stroke-linejoin="round"/><path d="m12 7.2 1 2.1 2.3.33-1.66 1.62.4 2.28L12 12.45l-2.04 1.08.4-2.28-1.66-1.62 2.3-.33L12 7.2Z" fill="currentColor"/>',
    outline: '<path d="M6.2 4.2h11.6a1.6 1.6 0 0 1 1.6 1.6v14.2L12 15.8 4.6 20V5.8a1.6 1.6 0 0 1 1.6-1.6Z" stroke="currentColor" stroke-width="1.65" stroke-linejoin="round"/><path d="m12 7.5.9 1.9 2.1.3-1.5 1.45.35 2.05L12 12.2l-1.85 1 .35-2.05L9 9.7l2.1-.3L12 7.5Z" stroke="currentColor" stroke-width="1.3" stroke-linejoin="round"/>',
    solid: '<path d="M6.2 3.6h11.6A2.2 2.2 0 0 1 20 5.8v14.4a.6.6 0 0 1-.9.52L12 16.5l-7.1 4.22a.6.6 0 0 1-.9-.52V5.8a2.2 2.2 0 0 1 2.2-2.2Zm5.8 3.6-1 2.1-2.3.33 1.66 1.62-.4 2.28L12 12.45l2.04 1.08-.4-2.28 1.66-1.62-2.3-.33L12 7.2Z" fill="currentColor"/>',
  },
  {
    id: 'trending', label: 'Trending', group: 'Editorial', accent: '#fb923c',
    color: '<path d="M3.8 17 9.2 11.4l3.5 3.4 7-7.4V18H3.8v-1Z" fill="#fb923c" fill-opacity="0.22"/><path d="M3.8 17 9.2 11.4l3.5 3.4 7-7.4M15.4 7.4h4.3v4.3" stroke="#fb923c" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><circle cx="19.7" cy="7.4" r="1.5" fill="#ef4444"/>',
    duotone: '<path d="M3.8 17 9.2 11.4l3.5 3.4 7-7.4V18H3.8v-1Z" fill="currentColor" fill-opacity="0.16"/><path d="M3.8 17 9.2 11.4l3.5 3.4 7-7.4M15.4 7.4h4.3v4.3" stroke="currentColor" stroke-width="1.95" stroke-linecap="round" stroke-linejoin="round"/>',
    outline: '<path d="M3.8 17 9.2 11.4l3.5 3.4 7-7.4M15.4 7.4h4.3v4.3" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round"/>',
    solid: '<path d="M15.4 6.5h4.8a1 1 0 0 1 1 1v4.8a1 1 0 1 1-2 0V9.9l-5.6 5.6a1.1 1.1 0 0 1-1.55 0L9.2 12.65l-4.7 4.7a1 1 0 1 1-1.42-1.42l5.42-5.4a1.1 1.1 0 0 1 1.55 0l2.85 2.84 4.88-4.87h-2.38a1 1 0 1 1 0-2Z" fill="currentColor"/>',
  },
  {
    id: 'daybook', label: 'Daybook', group: 'Editorial', accent: '#60a5fa',
    color: '<rect x="4.2" y="3.6" width="15.6" height="16.8" rx="3" fill="#3b82f6" fill-opacity="0.20" stroke="#60a5fa" stroke-width="1.65"/><path d="M8.4 3.6v16.8" stroke="#60a5fa" stroke-width="1.6"/><path d="M11.6 8.8h4.8M11.6 12.4h3.6" stroke="#bae6fd" stroke-width="1.6" stroke-linecap="round"/><path d="M14.2 15.8v4.6l1.3-1 1.3 1v-4.6" fill="#fbbf24"/>',
    duotone: '<rect x="4.2" y="3.6" width="15.6" height="16.8" rx="3" fill="currentColor" fill-opacity="0.16" stroke="currentColor" stroke-width="1.65"/><path d="M8.4 3.6v16.8M11.6 8.8h4.8M11.6 12.4h3.6" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>',
    outline: '<rect x="4.2" y="3.6" width="15.6" height="16.8" rx="3" stroke="currentColor" stroke-width="1.65"/><path d="M8.4 3.6v16.8M11.6 8.8h4.8M11.6 12.4h3.6" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>',
    solid: '<path d="M7.4 3.2h9.2A3.4 3.4 0 0 1 20 6.6v10.8a3.4 3.4 0 0 1-3.4 3.4H7.4A3.4 3.4 0 0 1 4 17.4V6.6a3.4 3.4 0 0 1 3.4-3.4Zm1.5 2.2v13.2h1.5V5.4H8.9Zm3.3 3a.85.85 0 0 0 0 1.7h4.2a.85.85 0 0 0 0-1.7h-4.2Zm0 3.8a.85.85 0 0 0 0 1.7h3a.85.85 0 0 0 0-1.7h-3Z" fill="currentColor"/>',
  },
]

export function CategoryIcon({ name = 'all', variant = 'color', size = 20, className = '', style }) {
  const key = String(name || 'all').toLowerCase().trim().replace(/\s+/g, '-')
  const def = NT_ICON_DEFS.find((d) => d.id === key) || NT_ICON_DEFS[0]
  const markup = def[variant] || def.color || def.duotone
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      className={className}
      style={style}
      aria-hidden="true"
      dangerouslySetInnerHTML={{ __html: markup }}
    />
  )
}

export default CategoryIcon
"""
    (comp_dir / "CategoryIcons.jsx").write_text(icons_jsx, encoding="utf-8")

    # 3) Live NTM Lab v3.1 React Page (/ntm-lab) with 6 Google Fonts, real icons, instant search, saved shelf
    page_jsx = r"""import React, { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import '../ntm-ui3.css'
import CategoryIcon, { NT_ICON_DEFS } from '../components/CategoryIcons'

const API_BASE = (import.meta.env.VITE_NEWS_API_URL || 'https://newstally-api.newstallyofficial.workers.dev').replace(/\/+$/, '')

const FEED_CATS = ['all', 'live', 'national', 'world', 'politics', 'business', 'technology', 'cricket', 'sports', 'health', 'education', 'entertainment', 'science', 'weather']
const EDITIONS = ['All India', 'Delhi', 'Maharashtra', 'Uttar Pradesh', 'Karnataka', 'Tamil Nadu', 'Telangana']

const TYPO_PRESETS = [
  { id: 'editorial-serif', num: '01', name: 'Editorial Serif', badge: 'Print Authority', fonts: 'Newsreader + Inter', sample: 'Digital rail corridors reshape overnight freight across western hubs' },
  { id: 'modern-sans', num: '02', name: 'Modern Sans', badge: 'Ultra Clean', fonts: 'Inter Display', sample: 'Live scores, crisp headlines, and calm OLED dark contrast' },
  { id: 'humanist-sans', num: '03', name: 'Humanist Sans', badge: 'Warm Clarity', fonts: 'Plus Jakarta Sans', sample: 'Regional language briefs built for effortless daily reading' },
  { id: 'literary-classic', num: '04', name: 'Literary Classical', badge: 'Magazine', fonts: 'Lora Serif', sample: 'Inside the quiet coastal stations charting monsoon shifts earlier' },
  { id: 'sharp-grotesk', num: '05', name: 'Sharp Grotesk', badge: 'High Energy', fonts: 'Space Grotesk + Inter', sample: 'Decider under lights: seam discipline, dew, and final-over tactics' },
  { id: 'mono-newsroom', num: '06', name: 'Mono Newsroom', badge: 'Wire Desk', fonts: 'Inter + JetBrains Mono', sample: 'Domestic chip packaging orders climb for a fourth straight month' },
]

function storyHref(item) {
  if (!item?.id) return '/'
  if (item.isLiveNews) return `/live?id=${encodeURIComponent(item.id)}`
  return `/news/${encodeURIComponent(item.id)}`
}

function relativeTime(iso) {
  const ts = Date.parse(iso || '')
  if (!Number.isFinite(ts)) return ''
  const diffMin = Math.max(1, Math.round((Date.now() - ts) / 60000))
  if (diffMin < 60) return `${diffMin}m ago`
  const diffHr = Math.round(diffMin / 60)
  if (diffHr < 24) return `${diffHr}h ago`
  return `${Math.round(diffHr / 24)}d ago`
}

export default function NtmLabPage() {
  const [labTab, setLabTab] = useState('feed')
  const [surface, setSurface] = useState('oled')
  const [typo, setTypo] = useState(() => localStorage.getItem('ntm3_typo') || 'editorial-serif')
  const [cat, setCat] = useState('all')
  const [edition, setEdition] = useState('All India')
  const [editionOpen, setEditionOpen] = useState(false)
  const [iconVariant, setIconVariant] = useState('color')
  const [iconSize, setIconSize] = useState(26)
  const [typoWeight, setTypoWeight] = useState(700)
  const [typoScale, setTypoScale] = useState(100)
  const [searchOpen, setSearchOpen] = useState(false)
  const [query, setQuery] = useState('')
  const [savedOpen, setSavedOpen] = useState(false)
  const [savedItems, setSavedItems] = useState(() => {
    try { return JSON.parse(localStorage.getItem('ntm3_saved') || '[]') } catch { return [] }
  })
  const [copiedMsg, setCopiedMsg] = useState('')
  const [feed, setFeed] = useState([])
  const [developing, setDeveloping] = useState([])
  const [trending, setTrending] = useState([])
  const [picks, setPicks] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    document.title = 'NTM Lab v3.1 — NTM UI 3.0 | NewsTally Media'
    if (!document.getElementById('ntm3-gfonts')) {
      const link = document.createElement('link')
      link.id = 'ntm3-gfonts'
      link.rel = 'stylesheet'
      link.href = 'https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&family=JetBrains+Mono:wght@500;700&family=Lora:wght@600;700&family=Newsreader:opsz,wght@6..72,600;6..72,700;6..72,800&family=Plus+Jakarta+Sans:wght@600;700;800&family=Space+Grotesk:wght@600;700&display=swap'
      document.head.appendChild(link)
    }
    let alive = true
    Promise.all([
      fetch(`${API_BASE}/feed?limit=24`).then((r) => r.json()).catch(() => ({ items: [] })),
      fetch(`${API_BASE}/ai/developing`).then((r) => r.json()).catch(() => ({ items: [] })),
      fetch(`${API_BASE}/ai/trending-10`).then((r) => r.json()).catch(() => ({ items: [] })),
      fetch(`${API_BASE}/ai/editors-choice`).then((r) => r.json()).catch(() => ({ items: [] })),
    ]).then(([f, d, t, e]) => {
      if (!alive) return
      setFeed(Array.isArray(f?.items) ? f.items : [])
      setDeveloping(Array.isArray(d?.items) ? d.items : [])
      setTrending(Array.isArray(t?.items) ? t.items : [])
      setPicks(Array.isArray(e?.items) ? e.items : [])
    }).finally(() => { if (alive) setLoading(false) })
    return () => { alive = false }
  }, [])

  useEffect(() => {
    function onKey(e) {
      if (e.key === 'Escape') { setSearchOpen(false); setSavedOpen(false); return }
      if (['INPUT', 'TEXTAREA', 'SELECT'].includes(document.activeElement?.tagName)) return
      if (e.key === '/') { e.preventDefault(); setSearchOpen(true) }
      else if (e.key.toLowerCase() === 't') { setSurface((s) => (s === 'oled' ? 'paper' : 'oled')) }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  function notify(msg) {
    setCopiedMsg(msg)
    window.setTimeout(() => setCopiedMsg(''), 1900)
  }

  function applyTypo(id) {
    setTypo(id)
    try { localStorage.setItem('ntm3_typo', id) } catch {}
    const found = TYPO_PRESETS.find((p) => p.id === id)
    if (found) notify(`Typography: ${found.name}`)
  }

  function toggleSave(item) {
    setSavedItems((prev) => {
      const exists = prev.some((x) => x.id === item.id)
      const next = exists ? prev.filter((x) => x.id !== item.id) : [item, ...prev].slice(0, 40)
      try { localStorage.setItem('ntm3_saved', JSON.stringify(next)) } catch {}
      notify(exists ? 'Removed from Saved' : 'Saved for later')
      return next
    })
  }

  const visibleStories = useMemo(() => {
    let base = feed
    if (cat !== 'all' && cat !== 'live') {
      const filtered = feed.filter((item) => String(item.category || '').toLowerCase().includes(cat))
      if (filtered.length) base = filtered
    }
    if (edition !== 'All India') {
      const byEd = base.filter((item) => `${item.title || ''} ${item.summary || ''} ${item.category || ''}`.toLowerCase().includes(edition.toLowerCase()))
      if (byEd.length) base = byEd
    }
    return base
  }, [feed, cat, edition])

  const searchHits = useMemo(() => {
    const q = query.trim().toLowerCase()
    if (!q) return feed.slice(0, 6)
    return feed.filter((item) => `${item.title || ''} ${item.category || ''} ${item.summary || ''}`.toLowerCase().includes(q)).slice(0, 12)
  }, [feed, query])

  const hero = visibleStories[0] || feed[0]
  const rest = (visibleStories.length ? visibleStories : feed).slice(1, 11)
  const savedSet = useMemo(() => new Set(savedItems.map((x) => x.id)), [savedItems])

  function copySvg(def) {
    const svg = `<svg width="${iconSize}" height="${iconSize}" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">${def[iconVariant] || def.color}</svg>`
    navigator.clipboard?.writeText(svg).catch(() => {})
    notify(`Copied ${def.label} (${iconVariant}) SVG`)
  }

  return (
    <div className={`ntm3-canvas ntm3-typo-${typo} ${surface === 'oled' ? 'ntm3-oled' : 'ntm3-paper'}`} style={{ minHeight: '100vh' }}>
      <div className="ntm3-shell">
        {/* Refined Header */}
        <header className="ntm3-hairline-b" style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'flex-end', justifyContent: 'space-between', gap: '16px', paddingBottom: '18px' }}>
          <div>
            <div className="ntm3-meta" style={{ fontSize: '12px', fontWeight: 700, letterSpacing: '0.06em', textTransform: 'uppercase', color: 'var(--ntm3-accent)', marginBottom: '6px' }}>
              NTM Lab · NTM UI 3.1 · NewsTally Media
            </div>
            <h1 className="ntm3-head" style={{ margin: 0, fontSize: 'clamp(1.75rem, 3.2vw, 2.45rem)', fontWeight: 800 }}>
              Fluid Editorial System
            </h1>
            <button
              onClick={() => setEditionOpen((v) => !v)}
              className="ntm3-meta"
              style={{ marginTop: '6px', border: 0, background: 'transparent', padding: 0, cursor: 'pointer', color: 'var(--ntm3-muted)', fontSize: '13px', fontWeight: 600 }}
            >
              {edition} Edition {editionOpen ? '▲' : '▾'}
            </button>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
            <select
              aria-label="Typography Pairing"
              value={typo}
              onChange={(e) => applyTypo(e.target.value)}
              style={{ border: 0, borderRadius: '999px', padding: '8px 13px', fontSize: '12px', fontWeight: 700, background: 'var(--ntm3-sheet)', color: 'var(--ntm3-ink)', cursor: 'pointer' }}
            >
              {TYPO_PRESETS.map((p) => <option key={p.id} value={p.id}>{p.num} · {p.name}</option>)}
            </select>
            <div style={{ display: 'inline-flex', padding: '3px', borderRadius: '999px', background: 'var(--ntm3-sheet)' }}>
              {[['oled', 'OLED'], ['paper', 'Light']].map(([k, label]) => (
                <button key={k} onClick={() => setSurface(k)} style={{ border: 0, cursor: 'pointer', padding: '6px 12px', borderRadius: '999px', fontSize: '12px', fontWeight: 700, background: surface === k ? 'var(--ntm3-chip-on-bg)' : 'transparent', color: surface === k ? 'var(--ntm3-chip-on-ink)' : 'var(--ntm3-muted)' }}>{label}</button>
              ))}
            </div>
            <button onClick={() => setSearchOpen(true)} style={{ border: 0, cursor: 'pointer', padding: '8px 13px', borderRadius: '999px', fontSize: '12px', fontWeight: 700, background: 'var(--ntm3-sheet)', color: 'var(--ntm3-ink)' }}>Search</button>
            <button onClick={() => setSavedOpen(true)} className="ntm3-meta" style={{ border: 0, cursor: 'pointer', padding: '8px 13px', borderRadius: '999px', fontSize: '12px', fontWeight: 700, background: 'var(--ntm3-sheet)', color: 'var(--ntm3-ink)' }}>Saved ({savedItems.length})</button>
          </div>
        </header>

        {/* Inline Edition Bar */}
        {editionOpen && (
          <div className="ntm3-cat-rail" style={{ gap: '8px', padding: '10px 0' }}>
            {EDITIONS.map((ed) => (
              <button
                key={ed}
                onClick={() => { setEdition(ed); setEditionOpen(false); notify(`Edition: ${ed}`) }}
                style={{
                  border: 0, cursor: 'pointer', padding: '6px 14px', borderRadius: '999px', fontSize: '12px', fontWeight: 700, whiteSpace: 'nowrap',
                  background: edition === ed ? 'var(--ntm3-accent)' : 'var(--ntm3-sheet)',
                  color: edition === ed ? 'var(--ntm3-accent-ink)' : 'var(--ntm3-muted)',
                }}
              >
                {ed}
              </button>
            ))}
          </div>
        )}

        {/* Primary Lab Tabs */}
        <div className="ntm3-cat-rail" style={{ marginBottom: '22px' }}>
          {[
            ['feed', 'Today Feed (Live)'],
            ['typo', 'Typography (6)'],
            ['icons', `Real Icons (${NT_ICON_DEFS.length})`],
            ['specs', 'UX Principles'],
          ].map(([key, label]) => (
            <button key={key} onClick={() => setLabTab(key)} className={`ntm3-cat-btn ${labTab === key ? 'is-active' : ''}`}>
              {label}
            </button>
          ))}
        </div>

        {/* Tab 1: Live Fluid Feed */}
        {labTab === 'feed' && (
          <div>
            <div className="ntm3-cat-rail" style={{ marginBottom: '26px' }}>
              {FEED_CATS.map((id) => {
                const def = NT_ICON_DEFS.find((x) => x.id === id)
                const active = cat === id
                return (
                  <button key={id} onClick={() => setCat(id)} className={`ntm3-cat-btn ${active ? 'is-active' : ''}`}>
                    <CategoryIcon name={id} variant={active ? 'color' : (iconVariant === 'solid' ? 'solid' : 'color')} size={18} />
                    <span>{def?.label || id}</span>
                  </button>
                )
              })}
            </div>

            {loading ? (
              <div style={{ padding: '48px 0', color: 'var(--ntm3-muted)', fontSize: '14px' }}>Loading live NewsTally stories…</div>
            ) : (
              <div className="ntm3-grid">
                <div style={{ minWidth: 0 }}>
                  {hero && (
                    <Link to={storyHref(hero)} className="ntm3-hero-media" style={{ display: 'block', color: 'inherit', textDecoration: 'none', marginBottom: '26px' }}>
                      <div style={{ position: 'relative', aspectRatio: '16 / 9', borderRadius: 'var(--ntm3-radius-hero)', overflow: 'hidden', background: 'var(--ntm3-sheet)', marginBottom: '14px' }}>
                        {hero.image && <img src={hero.image} alt={hero.title} style={{ width: '100%', height: '100%', objectFit: 'cover', display: 'block' }} />}
                        <div style={{ position: 'absolute', inset: 0, background: 'linear-gradient(to top, rgba(0,0,0,0.82), rgba(0,0,0,0.14) 55%, transparent)' }} />
                        <div style={{ position: 'absolute', top: '14px', left: '14px', display: 'inline-flex', alignItems: 'center', gap: '7px', padding: '5px 11px', borderRadius: '999px', background: 'rgba(0,0,0,0.56)', color: '#fff', fontSize: '12px', fontWeight: 700, backdropFilter: 'blur(12px)' }}>
                          <span className="ntm3-live-dot" />
                          <span>{hero.category || 'Lead Story'}</span>
                        </div>
                        <div style={{ position: 'absolute', left: '20px', right: '20px', bottom: '20px', color: '#fff' }}>
                          <div className="ntm3-meta" style={{ fontSize: '12px', fontWeight: 600, opacity: 0.85, marginBottom: '6px' }}>
                            {relativeTime(hero.publishedAt || hero.updatedAt)}
                          </div>
                          <h2 className="ntm3-head" style={{ margin: 0, fontSize: 'clamp(1.3rem, 2.5vw, 1.95rem)', fontWeight: 800 }}>{hero.title}</h2>
                        </div>
                      </div>
                      {(hero.summary || hero.description) && (
                        <p style={{ margin: 0, fontSize: '15.5px', lineHeight: 1.66, color: 'var(--ntm3-ink-2)' }}>
                          {String(hero.summary || hero.description).split('\n')[0]}
                        </p>
                      )}
                    </Link>
                  )}

                  <div className="ntm3-hairline-t">
                    {rest.map((item) => {
                      const cKey = String(item.category || 'general').toLowerCase().trim()
                      const isSaved = savedSet.has(item.id)
                      return (
                        <div key={item.id} className="ntm3-story-row">
                          <Link to={storyHref(item)} style={{ minWidth: 0, flex: 1, color: 'inherit', textDecoration: 'none' }}>
                            <div className="ntm3-meta" style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', fontSize: '12px', fontWeight: 700, color: 'var(--ntm3-accent)', marginBottom: '5px' }}>
                              <CategoryIcon name={cKey} variant="color" size={15} />
                              <span>{item.category || 'News'}</span>
                              <span style={{ color: 'var(--ntm3-muted)', fontWeight: 500 }}>· {relativeTime(item.publishedAt || item.updatedAt)}</span>
                            </div>
                            <h3 className="ntm3-head" style={{ margin: 0, fontSize: '16.5px', fontWeight: 750 }}>{item.title}</h3>
                            <div className="ntm3-meta" style={{ marginTop: '8px', display: 'flex', gap: '16px', fontSize: '12px' }}>
                              <button
                                type="button"
                                onClick={(e) => { e.preventDefault(); toggleSave(item) }}
                                style={{ border: 0, background: 'transparent', padding: 0, cursor: 'pointer', fontWeight: 700, color: isSaved ? 'var(--ntm3-accent)' : 'var(--ntm3-muted)' }}
                              >
                                {isSaved ? 'Saved' : 'Save'}
                              </button>
                            </div>
                          </Link>
                          {item.image && (
                            <Link to={storyHref(item)} style={{ flexShrink: 0 }}>
                              <img src={item.image} alt="" loading="lazy" style={{ width: '108px', height: '80px', borderRadius: '14px', objectFit: 'cover', display: 'block', background: 'var(--ntm3-sheet)' }} />
                            </Link>
                          )}
                        </div>
                      )
                    })}
                  </div>
                </div>

                <aside className="ntm3-aside" style={{ display: 'grid', gap: '32px', minWidth: 0 }}>
                  {developing.length > 0 && (
                    <section>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
                        <span className="ntm3-head" style={{ display: 'inline-flex', alignItems: 'center', gap: '8px', fontSize: '16px', fontWeight: 800 }}>
                          <CategoryIcon name="developing" variant="color" size={19} />
                          Developing Stories
                        </span>
                        <Link to="/developing" style={{ fontSize: '12px', fontWeight: 700, color: 'var(--ntm3-accent)', textDecoration: 'none' }}>See all →</Link>
                      </div>
                      <div style={{ borderLeft: '1.5px solid var(--ntm3-hairline-strong)', paddingLeft: '15px', display: 'grid', gap: '18px' }}>
                        {developing.slice(0, 4).map((g) => (
                          <Link key={g.id} to="/developing" style={{ color: 'inherit', textDecoration: 'none', display: 'grid', gap: '4px' }}>
                            <span className="ntm3-meta" style={{ fontSize: '12px', fontWeight: 700, color: 'var(--ntm3-accent)' }}>{g.category}</span>
                            <span className="ntm3-head" style={{ fontSize: '14.5px', fontWeight: 750 }}>{g.title}</span>
                            {g.summary && <span style={{ fontSize: '12.5px', color: 'var(--ntm3-muted)', lineHeight: 1.5 }}>{g.summary}</span>}
                          </Link>
                        ))}
                      </div>
                    </section>
                  )}

                  {trending.length > 0 && (
                    <section className="ntm3-hairline-t" style={{ paddingTop: '24px' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                        <span className="ntm3-head" style={{ display: 'inline-flex', alignItems: 'center', gap: '8px', fontSize: '16px', fontWeight: 800 }}>
                          <CategoryIcon name="trending" variant="color" size={19} />
                          Trending 10
                        </span>
                      </div>
                      <ol style={{ listStyle: 'none', padding: 0, margin: 0 }}>
                        {trending.slice(0, 10).map((item, idx) => (
                          <li key={item.id || idx} className="ntm3-hairline-b">
                            <Link to={storyHref(item)} style={{ display: 'flex', alignItems: 'baseline', gap: '14px', padding: '12px 0', color: 'inherit', textDecoration: 'none' }}>
                              <span className="ntm3-meta" style={{ fontSize: '17px', fontWeight: 800, width: '24px', color: idx < 3 ? 'var(--ntm3-accent)' : 'var(--ntm3-muted)', flexShrink: 0 }}>
                                {String(idx + 1).padStart(2, '0')}
                              </span>
                              <span className="ntm3-head" style={{ fontSize: '14px', fontWeight: 650 }}>{item.title}</span>
                            </Link>
                          </li>
                        ))}
                      </ol>
                    </section>
                  )}

                  {picks.length > 0 && (
                    <section className="ntm3-hairline-t" style={{ paddingTop: '24px' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                        <span className="ntm3-head" style={{ display: 'inline-flex', alignItems: 'center', gap: '8px', fontSize: '16px', fontWeight: 800 }}>
                          <CategoryIcon name="editors-choice" variant="color" size={19} />
                          Editor's Choice
                        </span>
                        <Link to="/editors-choice" style={{ fontSize: '12px', fontWeight: 700, color: 'var(--ntm3-accent)', textDecoration: 'none' }}>See all →</Link>
                      </div>
                      <div style={{ display: 'grid', gap: '12px' }}>
                        {picks.slice(0, 4).map((p) => (
                          <Link key={p.id} to={storyHref(p)} className="ntm3-hairline-b" style={{ paddingBottom: '12px', color: 'inherit', textDecoration: 'none', display: 'grid', gap: '3px' }}>
                            <span className="ntm3-meta" style={{ fontSize: '12px', fontWeight: 700, color: 'var(--ntm3-accent)' }}>{p.category || 'Editorial'}</span>
                            <span className="ntm3-head" style={{ fontSize: '14.5px', fontWeight: 700 }}>{p.title}</span>
                          </Link>
                        ))}
                      </div>
                    </section>
                  )}
                </aside>
              </div>
            )}
          </div>
        )}

        {/* Tab 2: 6 Typography Pairings Studio */}
        {labTab === 'typo' && (
          <div>
            <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: '12px', marginBottom: '20px' }}>
              <span style={{ fontSize: '13px', color: 'var(--ntm3-muted)' }}>Select any font pairing to apply it live across the entire NTM Lab feed.</span>
              <div style={{ display: 'flex', alignItems: 'center', gap: '14px', fontSize: '12px', color: 'var(--ntm3-muted)' }}>
                <label style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
                  Weight
                  <select value={typoWeight} onChange={(e) => setTypoWeight(Number(e.target.value))} style={{ border: 0, borderRadius: '999px', padding: '5px 10px', background: 'var(--ntm3-sheet)', color: 'var(--ntm3-ink)', fontWeight: 700 }}>
                    {[600, 700, 800].map((w) => <option key={w} value={w}>{w}</option>)}
                  </select>
                </label>
                <label style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
                  Scale {typoScale}%
                  <input type="range" min="90" max="118" value={typoScale} onChange={(e) => setTypoScale(Number(e.target.value))} />
                </label>
              </div>
            </div>
            <div>
              {TYPO_PRESETS.map((p) => {
                const active = typo === p.id
                return (
                  <button
                    key={p.id}
                    onClick={() => applyTypo(p.id)}
                    className={`ntm3-typo-${p.id} ntm3-hairline-b`}
                    style={{
                      width: '100%', textAlign: 'left', border: 0, cursor: 'pointer', padding: '24px 12px',
                      background: active ? 'var(--ntm3-elevated)' : 'transparent', color: 'var(--ntm3-ink)',
                      display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: '16px',
                    }}
                  >
                    <div style={{ maxWidth: '680px', minWidth: 0 }}>
                      <div className="ntm3-meta" style={{ fontSize: '12px', marginBottom: '6px', color: 'var(--ntm3-muted)' }}>
                        <strong style={{ color: active ? 'var(--ntm3-accent)' : 'var(--ntm3-muted)' }}>{p.num}</strong> · <strong style={{ color: 'var(--ntm3-ink)' }}>{p.name}</strong> · {p.badge} · {p.fonts}
                      </div>
                      <div className="ntm3-head" style={{ fontSize: `${Math.round(24 * typoScale / 100)}px`, fontWeight: typoWeight }}>
                        {p.sample}
                      </div>
                    </div>
                    <span style={{ padding: '7px 14px', borderRadius: '999px', fontSize: '12px', fontWeight: 700, background: active ? 'var(--ntm3-accent)' : 'var(--ntm3-sheet)', color: active ? 'var(--ntm3-accent-ink)' : 'var(--ntm3-muted)' }}>
                      {active ? 'Active ✓' : 'Apply'}
                    </span>
                  </button>
                )
              })}
            </div>
          </div>
        )}

        {/* Tab 3: 20 Realistic Category Icons */}
        {labTab === 'icons' && (
          <div>
            <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: '12px', marginBottom: '22px' }}>
              <span style={{ fontSize: '13px', color: 'var(--ntm3-muted)' }}>20 multi-layered editorial vector icons. Tap any icon to copy raw SVG.</span>
              <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                <div style={{ display: 'inline-flex', padding: '3px', borderRadius: '999px', background: 'var(--ntm3-sheet)' }}>
                  {['color', 'duotone', 'outline', 'solid'].map((v) => (
                    <button key={v} onClick={() => setIconVariant(v)} style={{ border: 0, cursor: 'pointer', padding: '6px 12px', borderRadius: '999px', fontSize: '12px', fontWeight: 700, textTransform: 'capitalize', background: iconVariant === v ? 'var(--ntm3-chip-on-bg)' : 'transparent', color: iconVariant === v ? 'var(--ntm3-chip-on-ink)' : 'var(--ntm3-muted)' }}>{v}</button>
                  ))}
                </div>
                <div style={{ display: 'inline-flex', padding: '3px', borderRadius: '999px', background: 'var(--ntm3-sheet)' }}>
                  {[20, 26, 36].map((sz) => (
                    <button key={sz} onClick={() => setIconSize(sz)} style={{ border: 0, cursor: 'pointer', padding: '6px 11px', borderRadius: '999px', fontSize: '12px', fontWeight: 700, background: iconSize === sz ? 'var(--ntm3-chip-on-bg)' : 'transparent', color: iconSize === sz ? 'var(--ntm3-chip-on-ink)' : 'var(--ntm3-muted)' }}>{sz}px</button>
                  ))}
                </div>
              </div>
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(140px, 1fr))', gap: '14px' }}>
              {NT_ICON_DEFS.map((def) => (
                <button
                  key={def.id}
                  onClick={() => copySvg(def)}
                  style={{
                    border: 0, cursor: 'pointer', padding: '20px 10px', borderRadius: '18px',
                    background: 'var(--ntm3-sheet)', color: 'var(--ntm3-ink)',
                    display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '10px',
                  }}
                >
                  <CategoryIcon name={def.id} variant={iconVariant} size={iconSize} style={{ color: iconVariant === 'color' ? def.accent : 'var(--ntm3-accent)' }} />
                  <span style={{ fontSize: '12.5px', fontWeight: 750 }}>{def.label}</span>
                  <span className="ntm3-meta" style={{ fontSize: '11px', color: 'var(--ntm3-muted)' }}>{def.group}</span>
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Tab 4: UX Principles */}
        {labTab === 'specs' && (
          <div style={{ display: 'grid', gap: '18px', maxWidth: '720px' }}>
            {[
              ['Zero-boxy fluid canvas', 'No 4-sided card borders or nested boxes. Breathing room and single 1px bottom hairlines guide scanning effortlessly.'],
              ['6 live typography pairings', 'Switch between Newsreader Serif, Inter Sans, Plus Jakarta Humanist, Lora Classical, Space Grotesk, and JetBrains Mono Newsroom.'],
              ['20 sculpted realistic icons', 'Authentic multi-layer accents (Tricolor National, stitched Cricket ball, Parliament dome, live tower, candlestick Business) in 4 styles.'],
              ['Instant Search & Saved Shelf', 'Press / anytime for live search across stories; bookmark items into a persistent offline-ready reading shelf.'],
            ].map(([title, desc]) => (
              <div key={title} className="ntm3-hairline-b" style={{ paddingBottom: '16px' }}>
                <h3 className="ntm3-head" style={{ margin: '0 0 5px', fontSize: '17px', fontWeight: 800 }}>{title}</h3>
                <p style={{ margin: 0, fontSize: '14px', lineHeight: 1.62, color: 'var(--ntm3-ink-2)' }}>{desc}</p>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Instant Search Overlay */}
      {searchOpen && (
        <div onClick={() => setSearchOpen(false)} style={{ position: 'fixed', inset: 0, zIndex: 55, background: 'rgba(0,0,0,0.6)', backdropFilter: 'blur(8px)', display: 'flex', alignItems: 'flex-start', justifyContent: 'center', padding: '64px 16px 16px' }}>
          <div onClick={(e) => e.stopPropagation()} style={{ width: '100%', maxWidth: '580px', borderRadius: '24px', background: 'var(--ntm3-elevated)', color: 'var(--ntm3-ink)', overflow: 'hidden', boxShadow: '0 24px 64px rgba(0,0,0,0.55)' }}>
            <div className="ntm3-hairline-b" style={{ display: 'flex', alignItems: 'center', gap: '10px', padding: '14px 18px' }}>
              <input autoFocus value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search live NewsTally stories…" style={{ flex: 1, border: 0, outline: 'none', background: 'transparent', color: 'var(--ntm3-ink)', fontSize: '14.5px' }} />
              <button onClick={() => setSearchOpen(false)} style={{ border: 0, background: 'transparent', color: 'var(--ntm3-muted)', fontSize: '12px', fontWeight: 700, cursor: 'pointer' }}>Esc</button>
            </div>
            <div style={{ maxHeight: '340px', overflowY: 'auto' }}>
              {searchHits.map((item) => (
                <Link key={item.id} to={storyHref(item)} onClick={() => setSearchOpen(false)} className="ntm3-hairline-b" style={{ display: 'flex', alignItems: 'center', gap: '12px', padding: '12px 18px', color: 'inherit', textDecoration: 'none' }}>
                  <CategoryIcon name={String(item.category || 'general').toLowerCase()} variant="color" size={18} />
                  <span style={{ flex: 1, fontSize: '13.5px', fontWeight: 650 }}>{item.title}</span>
                </Link>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Saved Reading Shelf Drawer */}
      {savedOpen && (
        <div onClick={() => setSavedOpen(false)} style={{ position: 'fixed', inset: 0, zIndex: 55, background: 'rgba(0,0,0,0.54)', backdropFilter: 'blur(6px)', display: 'flex', justifyContent: 'flex-end' }}>
          <aside onClick={(e) => e.stopPropagation()} style={{ width: 'min(100%, 380px)', height: '100%', background: 'var(--ntm3-elevated)', color: 'var(--ntm3-ink)', padding: '20px', overflowY: 'auto' }}>
            <div className="ntm3-hairline-b" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', paddingBottom: '14px', marginBottom: '10px' }}>
              <strong style={{ fontSize: '15px' }}>Saved Shelf ({savedItems.length})</strong>
              <button onClick={() => setSavedOpen(false)} style={{ border: 0, borderRadius: '999px', padding: '6px 12px', background: 'var(--ntm3-sheet)', color: 'var(--ntm3-ink)', fontSize: '12px', fontWeight: 700, cursor: 'pointer' }}>Close</button>
            </div>
            {savedItems.length === 0 ? (
              <p style={{ fontSize: '13px', color: 'var(--ntm3-muted)' }}>Tap Save on any story to keep it here.</p>
            ) : savedItems.map((item) => (
              <div key={item.id} className="ntm3-hairline-b" style={{ padding: '14px 0', display: 'flex', gap: '10px', alignItems: 'flex-start' }}>
                <Link to={storyHref(item)} onClick={() => setSavedOpen(false)} style={{ flex: 1, color: 'inherit', textDecoration: 'none', fontSize: '13.5px', fontWeight: 700, lineHeight: 1.4 }}>{item.title}</Link>
                <button onClick={() => toggleSave(item)} style={{ border: 0, background: 'transparent', color: 'var(--ntm3-muted)', fontSize: '12px', cursor: 'pointer' }}>Remove</button>
              </div>
            ))}
          </aside>
        </div>
      )}

      {/* Floating Frosted Capsule Dock */}
      <div className="ntm3-dock-wrap">
        <nav className="ntm3-dock" aria-label="NTM UI 3.1 Navigation">
          <Link to="/" className="ntm3-dock-item"><CategoryIcon name="all" variant="color" size={16} /><span>Home</span></Link>
          <Link to="/live" className="ntm3-dock-item"><CategoryIcon name="live" variant="color" size={16} /><span>Live</span></Link>
          <button onClick={() => { setLabTab('feed'); window.scrollTo({ top: 0, behavior: 'smooth' }) }} className={`ntm3-dock-item ${labTab === 'feed' ? 'is-active' : ''}`}><CategoryIcon name="editors-choice" variant={labTab === 'feed' ? 'solid' : 'color'} size={16} /><span>Lab</span></button>
          <button onClick={() => setLabTab('typo')} className={`ntm3-dock-item ${labTab === 'typo' ? 'is-active' : ''}`}><CategoryIcon name="daybook" variant={labTab === 'typo' ? 'solid' : 'color'} size={16} /><span>Type</span></button>
          <button onClick={() => setLabTab('icons')} className={`ntm3-dock-item ${labTab === 'icons' ? 'is-active' : ''}`}><CategoryIcon name="general" variant={labTab === 'icons' ? 'solid' : 'color'} size={16} /><span>Icons</span></button>
        </nav>
      </div>

      {copiedMsg && (
        <div style={{ position: 'fixed', right: '20px', bottom: '86px', padding: '9px 16px', borderRadius: '999px', background: 'var(--ntm3-chip-on-bg)', color: 'var(--ntm3-chip-on-ink)', fontSize: '12px', fontWeight: 700, zIndex: 60 }}>
          {copiedMsg}
        </div>
      )}
    </div>
  )
}
"""
    (pages_dir / "NtmLabPage.jsx").write_text(page_jsx, encoding="utf-8")

    # 4) Idempotent App.jsx wiring
    app_text = app_jsx.read_text(encoding="utf-8")
    imp_line = "const NtmLabPage            = lazy(() => import('./pages/NtmLabPage'))"
    while f"{imp_line}\n{imp_line}" in app_text:
        app_text = app_text.replace(f"{imp_line}\n{imp_line}", imp_line)
    if imp_line not in app_text:
        anchor = "const NewsCollections       = lazy(() => import('./pages/NewsCollections'))"
        if anchor not in app_text:
            raise SystemExit("Anchor missing for App.jsx NtmLabPage import")
        app_text = app_text.replace(anchor, f"{anchor}\n{imp_line}", 1)

    route_block = """          <Route path="/ntm-lab"                 element={<NtmLabPage />} />
          <Route path="/ntm-ui-3"                element={<Navigate to="/ntm-lab" replace />} />"""
    while f"{route_block}\n{route_block}" in app_text:
        app_text = app_text.replace(f"{route_block}\n{route_block}", route_block)
    if 'path="/ntm-lab"' not in app_text:
        route_anchor = """          <Route path="/trending"                element={<NewsCollections />} />"""
        if route_anchor not in app_text:
            raise SystemExit("Anchor missing for App.jsx /ntm-lab route")
        app_text = app_text.replace(route_anchor, f"{route_block}\n{route_anchor}", 1)

    app_jsx.write_text(app_text, encoding="utf-8")
    print("Patched NewsTally web with NTM UI 3.1 (6 typography pairings, 20 realistic icons, refined UX)!")


if __name__ == "__main__":
    main()
