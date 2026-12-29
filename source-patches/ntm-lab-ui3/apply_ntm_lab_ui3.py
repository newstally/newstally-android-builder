#!/usr/bin/env python3
"""Add NTM UI 3.0 tokens, 20 custom SVG category icons, and live /ntm-lab page to NewsTally web."""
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

    # 1) Production NTM UI 3.0 additive borderless CSS token sheet
    ntm3_css = """/* NTM UI 3.0 — Fluid Editorial System (NewsTally Media).
 * Scoped additive layer so existing NTM UI 2 pages remain untouched until opted in.
 */
:root {
  --ntm3-bg: #ffffff;
  --ntm3-sheet: #f6f7f9;
  --ntm3-wash: #eef1f5;
  --ntm3-hairline: rgba(15, 23, 42, 0.09);
  --ntm3-hairline-strong: rgba(15, 23, 42, 0.16);
  --ntm3-ink: #0d1321;
  --ntm3-ink-2: #364152;
  --ntm3-muted: #647084;
  --ntm3-accent: #1769e0;
  --ntm3-accent-soft: rgba(23, 105, 224, 0.10);
  --ntm3-live: #dc2626;
  --ntm3-dock: rgba(255, 255, 255, 0.84);
  --ntm3-chip-on-bg: #0d1321;
  --ntm3-chip-on-ink: #ffffff;
  --ntm3-radius-media: 16px;
  --ntm3-radius-hero: 22px;
  --ntm3-reading-max: 62ch;
  --ntm3-spring: cubic-bezier(0.22, 1, 0.36, 1);
  --ntm3-dur: 240ms;
}

[data-theme="dark"],
.ntm3-oled {
  --ntm3-bg: #000000;
  --ntm3-sheet: #0c0c0f;
  --ntm3-wash: #16161b;
  --ntm3-hairline: rgba(255, 255, 255, 0.10);
  --ntm3-hairline-strong: rgba(255, 255, 255, 0.18);
  --ntm3-ink: #f5f7fa;
  --ntm3-ink-2: #c5ccd8;
  --ntm3-muted: #8b95a6;
  --ntm3-accent: #84b8ff;
  --ntm3-accent-soft: rgba(132, 184, 255, 0.14);
  --ntm3-live: #ff5b57;
  --ntm3-dock: rgba(18, 18, 22, 0.80);
  --ntm3-chip-on-bg: #f5f7fa;
  --ntm3-chip-on-ink: #000000;
  color-scheme: dark;
}

.ntm3-paper {
  --ntm3-bg: #ffffff;
  --ntm3-sheet: #f6f7f9;
  --ntm3-wash: #eef1f5;
  --ntm3-hairline: rgba(15, 23, 42, 0.09);
  --ntm3-hairline-strong: rgba(15, 23, 42, 0.16);
  --ntm3-ink: #0d1321;
  --ntm3-ink-2: #364152;
  --ntm3-muted: #647084;
  --ntm3-accent: #1769e0;
  --ntm3-accent-soft: rgba(23, 105, 224, 0.10);
  --ntm3-live: #dc2626;
  --ntm3-dock: rgba(255, 255, 255, 0.84);
  --ntm3-chip-on-bg: #0d1321;
  --ntm3-chip-on-ink: #ffffff;
  color-scheme: light;
}

.ntm3-canvas {
  background: var(--ntm3-bg);
  color: var(--ntm3-ink);
  transition: background-color 260ms var(--ntm3-spring), color 200ms ease;
}

.ntm3-shell {
  max-width: 1180px;
  margin-inline: auto;
  padding: 20px clamp(16px, 3vw, 32px) 104px;
}

.ntm3-hairline-b {
  border-bottom: 1px solid var(--ntm3-hairline);
}

.ntm3-hairline-t {
  border-top: 1px solid var(--ntm3-hairline);
}

.ntm3-display {
  letter-spacing: -0.032em;
  line-height: 1.1;
  text-wrap: balance;
}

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
.ntm3-cat-btn:hover { color: var(--ntm3-ink); }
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
  padding: 18px 8px;
  margin-inline: -8px;
  border-radius: 14px;
  border-bottom: 1px solid var(--ntm3-hairline);
  color: inherit;
  text-decoration: none;
  transition: background-color 180ms ease;
}
.ntm3-story-row:hover { background: var(--ntm3-sheet); }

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
  backdrop-filter: blur(22px) saturate(165%);
  -webkit-backdrop-filter: blur(22px) saturate(165%);
  box-shadow: 0 18px 46px rgba(0, 0, 0, 0.36), inset 0 0.5px 0 var(--ntm3-hairline-strong);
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

@keyframes ntm3Pulse {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.4; transform: scale(0.8); }
}
.ntm3-live-dot {
  width: 7px;
  height: 7px;
  border-radius: 999px;
  background: var(--ntm3-live);
  animation: ntm3Pulse 1.8s ease-in-out infinite;
}

@media (prefers-reduced-motion: reduce) {
  .ntm3-canvas, .ntm3-cat-btn, .ntm3-story-row, .ntm3-dock-item { transition: none !important; }
  .ntm3-live-dot { animation: none !important; }
}
"""
    (src_dir / "ntm-ui3.css").write_text(ntm3_css, encoding="utf-8")

    # 2) Reusable 20 Custom Editorial Category Vector Icons
    icons_jsx = r"""import React from 'react'

export const NT_ICON_DEFS = [
  {
    id: 'all', label: 'Top Stories', group: 'Editorial',
    duotone: '<rect x="4" y="4" width="16" height="16" rx="4" fill="currentColor" fill-opacity="0.16"/><path d="M8 9h8M8 13h8M8 17h5" stroke="currentColor" stroke-width="1.85" stroke-linecap="round"/><rect x="4" y="4" width="16" height="16" rx="4" stroke="currentColor" stroke-width="1.75"/>',
    outline: '<rect x="4" y="4" width="16" height="16" rx="4" stroke="currentColor" stroke-width="1.75"/><path d="M8 9h8M8 13h8M8 17h5" stroke="currentColor" stroke-width="1.75" stroke-linecap="round"/>',
    solid: '<path d="M8 3.5h8A4.5 4.5 0 0 1 20.5 8v8a4.5 4.5 0 0 1-4.5 4.5H8A4.5 4.5 0 0 1 3.5 16V8A4.5 4.5 0 0 1 8 3.5Zm0 5a.85.85 0 0 0 0 1.7h8a.85.85 0 0 0 0-1.7H8Zm0 3.7a.85.85 0 0 0 0 1.7h8a.85.85 0 0 0 0-1.7H8Zm0 3.7a.85.85 0 0 0 0 1.7h4.8a.85.85 0 0 0 0-1.7H8Z" fill="currentColor"/>',
  },
  {
    id: 'live', label: 'Live', group: 'Editorial',
    duotone: '<circle cx="12" cy="12" r="9" fill="currentColor" fill-opacity="0.12"/><path d="M7.6 16.4a6.2 6.2 0 0 1 0-8.8M16.4 7.6a6.2 6.2 0 0 1 0 8.8" stroke="currentColor" stroke-width="1.75" stroke-linecap="round"/><path d="M5 19a9.9 9.9 0 0 1 0-14M19 5a9.9 9.9 0 0 1 0 14" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" opacity="0.65"/><circle cx="12" cy="12" r="2.7" fill="currentColor"/>',
    outline: '<circle cx="12" cy="12" r="2.4" stroke="currentColor" stroke-width="1.8"/><path d="M7.8 16.2a6 6 0 0 1 0-8.4M16.2 7.8a6 6 0 0 1 0 8.4M5 19a9.9 9.9 0 0 1 0-14M19 5a9.9 9.9 0 0 1 0 14" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/>',
    solid: '<circle cx="12" cy="12" r="3.2" fill="currentColor"/><path d="M7.4 16.6a6.5 6.5 0 0 1 0-9.2M16.6 7.4a6.5 6.5 0 0 1 0 9.2" stroke="currentColor" stroke-width="2.1" stroke-linecap="round"/><path d="M4.6 19.4a10.4 10.4 0 0 1 0-14.8M19.4 4.6a10.4 10.4 0 0 1 0 14.8" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>',
  },
  {
    id: 'national', label: 'National', group: 'Core Beats',
    duotone: '<circle cx="12" cy="12" r="8.5" fill="currentColor" fill-opacity="0.14" stroke="currentColor" stroke-width="1.75"/><circle cx="12" cy="12" r="2.2" fill="currentColor"/><path d="M12 3.5v4.2M12 16.3v4.2M3.5 12h4.2M16.3 12h4.2M6 6l3 3M15 15l3 3M18 6l-3 3M9 15l-3 3" stroke="currentColor" stroke-width="1.45" stroke-linecap="round"/>',
    outline: '<circle cx="12" cy="12" r="8.5" stroke="currentColor" stroke-width="1.75"/><circle cx="12" cy="12" r="1.9" stroke="currentColor" stroke-width="1.6"/><path d="M12 3.5v4.5M12 16v4.5M3.5 12H8M16 12h4.5M6.1 6.1l3.2 3.2M14.7 14.7l3.2 3.2M17.9 6.1l-3.2 3.2M9.3 14.7l-3.2 3.2" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/>',
    solid: '<path d="M12 2.8a9.2 9.2 0 1 0 0 18.4 9.2 9.2 0 0 0 0-18.4Zm0 2.4a6.8 6.8 0 0 1 6.6 5.3l-4.2 1a2.5 2.5 0 0 0-1.9-1.9l1-4.2a6.9 6.9 0 0 0-1.5-.2Zm0 4.8a2 2 0 1 1 0 4 2 2 0 0 1 0-4Zm-6.8 2a6.8 6.8 0 0 1 5.3-6.6l-1 4.2a2.5 2.5 0 0 0-1.9 1.9l-2.4.5Zm1.7 4.4 2.8-2.2a2.5 2.5 0 0 0 1.4.8l-.6 3.7a6.8 6.8 0 0 1-3.6-2.3Zm6.1 2.3-.6-3.7a2.5 2.5 0 0 0 1.4-.8l2.8 2.2a6.8 6.8 0 0 1-3.6 2.3Z" fill="currentColor"/>',
  },
  {
    id: 'world', label: 'World', group: 'Core Beats',
    duotone: '<circle cx="12" cy="12" r="8.5" fill="currentColor" fill-opacity="0.14" stroke="currentColor" stroke-width="1.75"/><ellipse cx="12" cy="12" rx="3.7" ry="8.5" stroke="currentColor" stroke-width="1.6"/><path d="M3.8 9.2h16.4M3.8 14.8h16.4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>',
    outline: '<circle cx="12" cy="12" r="8.5" stroke="currentColor" stroke-width="1.75"/><ellipse cx="12" cy="12" rx="3.6" ry="8.5" stroke="currentColor" stroke-width="1.6"/><path d="M3.8 9.3h16.4M3.8 14.7h16.4" stroke="currentColor" stroke-width="1.5"/>',
    solid: '<circle cx="12" cy="12" r="9" fill="currentColor"/><ellipse cx="12" cy="12" rx="3.5" ry="8.2" stroke="var(--ntm3-bg, #000)" stroke-width="1.4" fill="none"/><path d="M3.8 9.4h16.4M3.8 14.6h16.4" stroke="var(--ntm3-bg, #000)" stroke-width="1.4"/>',
  },
  {
    id: 'politics', label: 'Politics', group: 'Core Beats',
    duotone: '<path d="M4 10h16l-8-5.5L4 10Z" fill="currentColor" fill-opacity="0.20" stroke="currentColor" stroke-width="1.75" stroke-linejoin="round"/><path d="M6.5 10v7M10.2 10v7M13.8 10v7M17.5 10v7M4 19.2h16" stroke="currentColor" stroke-width="1.75" stroke-linecap="round"/>',
    outline: '<path d="M4 10h16l-8-5.5L4 10Z" stroke="currentColor" stroke-width="1.75" stroke-linejoin="round"/><path d="M6.5 10v7M10.2 10v7M13.8 10v7M17.5 10v7M4 19.2h16" stroke="currentColor" stroke-width="1.75" stroke-linecap="round"/>',
    solid: '<path d="M12 3.8 3.2 9.5a.8.8 0 0 0 .45 1.45H20.35a.8.8 0 0 0 .45-1.45L12 3.8ZM5.5 12v5.6h2.2V12H5.5Zm4.2 0v5.6h2.1V12H9.7Zm4.1 0v5.6h2.1V12h-2.1Zm4.1 0v5.6h2.1V12h-2.1ZM3.5 18.8a.9.9 0 0 0 0 1.8h17a.9.9 0 0 0 0-1.8h-17Z" fill="currentColor"/>',
  },
  {
    id: 'business', label: 'Business', group: 'Core Beats',
    duotone: '<path d="M4 18V9.5l5-3.2 4.6 3.5L20 5v13H4Z" fill="currentColor" fill-opacity="0.16"/><path d="M4 18h16M5.5 14l4-4 3.6 3.2L19 7.2M15.2 7.2H19V11" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round"/>',
    outline: '<path d="M4 18.5h16M5.5 14.2l4-4 3.6 3.2L19 7.2M15.2 7.2H19V11" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>',
    solid: '<path d="M4 15.2 9.3 9.9l3.7 3.3L18.4 7.8l-2.6-.1a1 1 0 0 1 0-2H20a1 1 0 0 1 1 1v4.2a1 1 0 1 1-2 0V8.4l-5.3 6.1a1 1 0 0 1-1.4.1L9.3 11.9l-3.9 4.7A1 1 0 0 1 4 15.2ZM4 18.2h16a1 1 0 1 1 0 2H4a1 1 0 1 1 0-2Z" fill="currentColor"/>',
  },
  {
    id: 'technology', label: 'Technology', group: 'Core Beats',
    duotone: '<rect x="7" y="7" width="10" height="10" rx="2.5" fill="currentColor" fill-opacity="0.20" stroke="currentColor" stroke-width="1.75"/><rect x="10.2" y="10.2" width="3.6" height="3.6" rx="0.9" fill="currentColor"/><path d="M9.5 3.8v3M14.5 3.8v3M9.5 17.2v3M14.5 17.2v3M3.8 9.5h3M3.8 14.5h3M17.2 9.5h3M17.2 14.5h3" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/>',
    outline: '<rect x="7" y="7" width="10" height="10" rx="2.5" stroke="currentColor" stroke-width="1.75"/><rect x="10.2" y="10.2" width="3.6" height="3.6" rx="0.9" stroke="currentColor" stroke-width="1.5"/><path d="M9.5 3.8v3M14.5 3.8v3M9.5 17.2v3M14.5 17.2v3M3.8 9.5h3M3.8 14.5h3M17.2 9.5h3M17.2 14.5h3" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/>',
    solid: '<path d="M9.5 3a1 1 0 0 1 1 1v2h3V4a1 1 0 1 1 2 0v2h.5A2.5 2.5 0 0 1 18.5 8.5V9h2a1 1 0 1 1 0 2h-2v2h2a1 1 0 1 1 0 2h-2v.5a2.5 2.5 0 0 1-2.5 2.5H15v2a1 1 0 1 1-2 0v-2h-2v2a1 1 0 1 1-2 0v-2h-.5A2.5 2.5 0 0 1 6 15.5V15H4a1 1 0 1 1 0-2h2v-2H4a1 1 0 1 1 0-2h2v-.5A2.5 2.5 0 0 1 8.5 6H9V4a1 1 0 0 1 .5-.87V3Zm.7 7.2v3.6h3.6v-3.6h-3.6Z" fill="currentColor"/>',
  },
  {
    id: 'cricket', label: 'Cricket', group: 'Core Beats',
    duotone: '<path d="M16.5 4.2 19.8 7.5 11.4 16l-3.3-3.3 8.4-8.5Z" fill="currentColor" fill-opacity="0.22" stroke="currentColor" stroke-width="1.75" stroke-linejoin="round"/><path d="M9.7 14.4 6.2 17.9a1.4 1.4 0 0 0 2 2l3.5-3.5" stroke="currentColor" stroke-width="1.75" stroke-linecap="round"/><circle cx="7" cy="7" r="2.6" fill="currentColor" fill-opacity="0.24" stroke="currentColor" stroke-width="1.65"/>',
    outline: '<path d="M16.5 4.2 19.8 7.5 11.4 16l-3.3-3.3 8.4-8.5ZM9.7 14.4 6.2 17.9a1.4 1.4 0 0 0 2 2l3.5-3.5" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"/><circle cx="7" cy="7" r="2.5" stroke="currentColor" stroke-width="1.65"/>',
    solid: '<path d="M7 4.2a2.8 2.8 0 1 1 0 5.6 2.8 2.8 0 0 1 0-5.6Zm9-.4a1.2 1.2 0 0 1 1.7 0l2.5 2.5a1.2 1.2 0 0 1 0 1.7l-7.9 7.9-1 1-3.3 3.3a1.8 1.8 0 0 1-2.6-2.5l3.4-3.4-.7-.7a1.1 1.1 0 0 1 0-1.6L16 3.8Z" fill="currentColor"/>',
  },
  {
    id: 'sports', label: 'Sports', group: 'Core Beats',
    duotone: '<path d="M7 5h10v4.8a5 5 0 0 1-10 0V5Z" fill="currentColor" fill-opacity="0.18" stroke="currentColor" stroke-width="1.75" stroke-linejoin="round"/><path d="M7 6.8H4.6A2.2 2.2 0 0 0 6.8 10.6M17 6.8h2.4a2.2 2.2 0 0 1-2.2 3.8M12 14.8v3.7M8.5 19h7" stroke="currentColor" stroke-width="1.75" stroke-linecap="round"/>',
    outline: '<path d="M7 5h10v4.8a5 5 0 0 1-10 0V5ZM7 6.8H4.6A2.2 2.2 0 0 0 6.8 10.6M17 6.8h2.4a2.2 2.2 0 0 1-2.2 3.8M12 14.8v3.7M8.5 19h7" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"/>',
    solid: '<path d="M6.2 4h11.6a1 1 0 0 1 1 1v.8h1a2.8 2.8 0 0 1-2 5.4A6 6 0 0 1 13 15.6V18h2.8a1 1 0 1 1 0 2H8.2a1 1 0 1 1 0-2H11v-2.4a6 6 0 0 1-4.8-4.4 2.8 2.8 0 0 1-2-5.4h1V5a1 1 0 0 1 1-1Z" fill="currentColor"/>',
  },
  {
    id: 'health', label: 'Health', group: 'Core Beats',
    duotone: '<path d="M12 19.6S4.5 14.8 4.5 9.4A4.2 4.2 0 0 1 12 6.8a4.2 4.2 0 0 1 7.5 2.6c0 5.4-7.5 10.2-7.5 10.2Z" fill="currentColor" fill-opacity="0.16" stroke="currentColor" stroke-width="1.75" stroke-linejoin="round"/><path d="M8.2 11.8h2.1l1.2-2.4 1.5 4.4 1.1-2h1.9" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>',
    outline: '<path d="M12 19.6S4.5 14.8 4.5 9.4A4.2 4.2 0 0 1 12 6.8a4.2 4.2 0 0 1 7.5 2.6c0 5.4-7.5 10.2-7.5 10.2Z" stroke="currentColor" stroke-width="1.75" stroke-linejoin="round"/><path d="M8.2 11.8h2.1l1.2-2.4 1.5 4.4 1.1-2h1.9" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"/>',
    solid: '<path d="M12 20.2C9.8 18.8 4 14.4 4 9.2A4.6 4.6 0 0 1 12 6.1a4.6 4.6 0 0 1 8 3.1c0 5.2-5.8 9.6-8 11Z" fill="currentColor"/>',
  },
  {
    id: 'education', label: 'Education', group: 'Core Beats',
    duotone: '<path d="M3.5 9.2 12 5l8.5 4.2L12 13.4 3.5 9.2Z" fill="currentColor" fill-opacity="0.20" stroke="currentColor" stroke-width="1.75" stroke-linejoin="round"/><path d="M7 11.2V16c0 1.4 2.2 2.8 5 2.8s5-1.4 5-2.8v-4.8M20.5 9.2v5.4" stroke="currentColor" stroke-width="1.75" stroke-linecap="round"/>',
    outline: '<path d="M3.5 9.2 12 5l8.5 4.2L12 13.4 3.5 9.2ZM7 11.2V16c0 1.4 2.2 2.8 5 2.8s5-1.4 5-2.8v-4.8M20.5 9.2v5.4" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"/>',
    solid: '<path d="m12 4.2 9.4 4.7a.7.7 0 0 1 0 1.26l-.8.4v4.2a1 1 0 1 1-2 0v-3.2L12 14.9 2.6 10.16a.7.7 0 0 1 0-1.26L12 4.2ZM6.3 12.6l5.7 2.85 5.7-2.85V16c0 1.9-2.6 3.5-5.7 3.5S6.3 17.9 6.3 16v-3.4Z" fill="currentColor"/>',
  },
  {
    id: 'entertainment', label: 'Entertainment', group: 'Core Beats',
    duotone: '<rect x="3.8" y="6" width="16.4" height="12.5" rx="3" fill="currentColor" fill-opacity="0.14" stroke="currentColor" stroke-width="1.75"/><path d="m10.2 9.6 4.6 2.65-4.6 2.65V9.6Z" fill="currentColor"/>',
    outline: '<rect x="3.8" y="6" width="16.4" height="12.5" rx="3" stroke="currentColor" stroke-width="1.75"/><path d="m10.2 9.6 4.6 2.65-4.6 2.65V9.6Z" stroke="currentColor" stroke-width="1.65" stroke-linejoin="round"/>',
    solid: '<path d="M6.8 5.2h10.4a3.6 3.6 0 0 1 3.6 3.6v6.4a3.6 3.6 0 0 1-3.6 3.6H6.8a3.6 3.6 0 0 1-3.6-3.6V8.8a3.6 3.6 0 0 1 3.6-3.6Zm3.4 4.1a.7.7 0 0 0-1 .62v4.16a.7.7 0 0 0 1.05.6l3.6-2.08a.7.7 0 0 0 0-1.2l-3.65-2.1Z" fill="currentColor"/>',
  },
  {
    id: 'science', label: 'Science', group: 'Core Beats',
    duotone: '<circle cx="12" cy="12" r="2.1" fill="currentColor"/><ellipse cx="12" cy="12" rx="9" ry="3.7" transform="rotate(30 12 12)" fill="currentColor" fill-opacity="0.09" stroke="currentColor" stroke-width="1.65"/><ellipse cx="12" cy="12" rx="9" ry="3.7" transform="rotate(-30 12 12)" stroke="currentColor" stroke-width="1.65"/>',
    outline: '<circle cx="12" cy="12" r="1.9" stroke="currentColor" stroke-width="1.6"/><ellipse cx="12" cy="12" rx="9" ry="3.7" transform="rotate(30 12 12)" stroke="currentColor" stroke-width="1.65"/><ellipse cx="12" cy="12" rx="9" ry="3.7" transform="rotate(-30 12 12)" stroke="currentColor" stroke-width="1.65"/>',
    solid: '<circle cx="12" cy="12" r="2.5" fill="currentColor"/><ellipse cx="12" cy="12" rx="9" ry="3.6" transform="rotate(30 12 12)" stroke="currentColor" stroke-width="2" fill="none"/><ellipse cx="12" cy="12" rx="9" ry="3.6" transform="rotate(-30 12 12)" stroke="currentColor" stroke-width="2" fill="none"/>',
  },
  {
    id: 'weather', label: 'Weather', group: 'Core Beats',
    duotone: '<circle cx="15.2" cy="8.4" r="3" fill="currentColor" fill-opacity="0.30" stroke="currentColor" stroke-width="1.55"/><path d="M7.5 18.2h8.8a3.2 3.2 0 0 0 .5-6.36A4.7 4.7 0 0 0 7.9 12a3.1 3.1 0 0 0-.4 6.2Z" fill="currentColor" fill-opacity="0.16" stroke="currentColor" stroke-width="1.75" stroke-linejoin="round"/>',
    outline: '<path d="M12.6 6.8a3.2 3.2 0 1 1 4.6 3.5" stroke="currentColor" stroke-width="1.65" stroke-linecap="round"/><path d="M7.5 18.2h8.8a3.2 3.2 0 0 0 .5-6.36A4.7 4.7 0 0 0 7.9 12a3.1 3.1 0 0 0-.4 6.2Z" stroke="currentColor" stroke-width="1.75" stroke-linejoin="round"/>',
    solid: '<circle cx="15.5" cy="8.2" r="3.4" fill="currentColor" opacity="0.65"/><path d="M7.4 19h9a3.6 3.6 0 0 0 .5-7.15A5 5 0 0 0 7.4 11.7a3.6 3.6 0 0 0 0 7.3Z" fill="currentColor"/>',
  },
  {
    id: 'general', label: 'General', group: 'Core Beats',
    duotone: '<rect x="4" y="4" width="7" height="7" rx="2.2" fill="currentColor" fill-opacity="0.20" stroke="currentColor" stroke-width="1.75"/><rect x="13" y="4" width="7" height="7" rx="2.2" stroke="currentColor" stroke-width="1.75"/><rect x="4" y="13" width="7" height="7" rx="2.2" stroke="currentColor" stroke-width="1.75"/><rect x="13" y="13" width="7" height="7" rx="2.2" fill="currentColor" fill-opacity="0.20" stroke="currentColor" stroke-width="1.75"/>',
    outline: '<rect x="4" y="4" width="7" height="7" rx="2.2" stroke="currentColor" stroke-width="1.75"/><rect x="13" y="4" width="7" height="7" rx="2.2" stroke="currentColor" stroke-width="1.75"/><rect x="4" y="13" width="7" height="7" rx="2.2" stroke="currentColor" stroke-width="1.75"/><rect x="13" y="13" width="7" height="7" rx="2.2" stroke="currentColor" stroke-width="1.75"/>',
    solid: '<rect x="3.8" y="3.8" width="7.4" height="7.4" rx="2.2" fill="currentColor"/><rect x="12.8" y="3.8" width="7.4" height="7.4" rx="2.2" fill="currentColor" opacity="0.72"/><rect x="3.8" y="12.8" width="7.4" height="7.4" rx="2.2" fill="currentColor" opacity="0.72"/><rect x="12.8" y="12.8" width="7.4" height="7.4" rx="2.2" fill="currentColor"/>',
  },
  {
    id: 'ntquick', label: 'NTquick', group: 'Editorial',
    duotone: '<rect x="5" y="3.8" width="14" height="16.4" rx="3.4" fill="currentColor" fill-opacity="0.16" stroke="currentColor" stroke-width="1.75"/><path d="M12.8 7.5 8.8 12.6h3.4l-1 3.9 4-5.1h-3.4l1-3.9Z" fill="currentColor"/>',
    outline: '<rect x="5" y="3.8" width="14" height="16.4" rx="3.4" stroke="currentColor" stroke-width="1.75"/><path d="M12.8 7.5 8.8 12.6h3.4l-1 3.9 4-5.1h-3.4l1-3.9Z" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/>',
    solid: '<path d="M8.4 3.2h7.2A3.8 3.8 0 0 1 19.4 7v10a3.8 3.8 0 0 1-3.8 3.8H8.4A3.8 3.8 0 0 1 4.6 17V7a3.8 3.8 0 0 1 3.8-3.8Zm4.6 4-4.2 5.4h3.2l-1 4.2 4.2-5.4H12l1-4.2Z" fill="currentColor"/>',
  },
  {
    id: 'developing', label: 'Developing', group: 'Editorial',
    duotone: '<path d="M6 6.5v11" stroke="currentColor" stroke-width="1.75" stroke-linecap="round"/><circle cx="6" cy="6.5" r="2.2" fill="currentColor"/><circle cx="6" cy="12" r="2" fill="currentColor" fill-opacity="0.28" stroke="currentColor" stroke-width="1.6"/><circle cx="6" cy="17.5" r="2" stroke="currentColor" stroke-width="1.6"/><path d="M11 6.5h8.5M11 12h6.8M11 17.5h4.8" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>',
    outline: '<path d="M6 8.5v1.5M6 14v1.5M11 6.5h8.5M11 12h6.8M11 17.5h4.8" stroke="currentColor" stroke-width="1.75" stroke-linecap="round"/><circle cx="6" cy="6.5" r="2" stroke="currentColor" stroke-width="1.65"/><circle cx="6" cy="12" r="2" stroke="currentColor" stroke-width="1.65"/><circle cx="6" cy="17.5" r="2" stroke="currentColor" stroke-width="1.65"/>',
    solid: '<circle cx="6" cy="6.5" r="2.5" fill="currentColor"/><circle cx="6" cy="12" r="2.2" fill="currentColor"/><circle cx="6" cy="17.5" r="2" fill="currentColor"/><path d="M11 5.6h8.5a.9.9 0 0 1 0 1.8H11a.9.9 0 0 1 0-1.8Zm0 5.5h6.8a.9.9 0 0 1 0 1.8H11a.9.9 0 0 1 0-1.8Zm0 5.5h4.8a.9.9 0 0 1 0 1.8H11a.9.9 0 0 1 0-1.8Z" fill="currentColor"/>',
  },
  {
    id: 'editors-choice', label: "Editor's Choice", group: 'Editorial',
    duotone: '<path d="M6.5 4.5h11a1.5 1.5 0 0 1 1.5 1.5v13.6l-7-4-7 4V6a1.5 1.5 0 0 1 1.5-1.5Z" fill="currentColor" fill-opacity="0.18" stroke="currentColor" stroke-width="1.75" stroke-linejoin="round"/><path d="m12 7.8.9 1.9 2.1.3-1.5 1.5.35 2.1L12 12.6l-1.85 1 .35-2.1L9 10l2.1-.3L12 7.8Z" fill="currentColor"/>',
    outline: '<path d="M6.5 4.5h11a1.5 1.5 0 0 1 1.5 1.5v13.6l-7-4-7 4V6a1.5 1.5 0 0 1 1.5-1.5Z" stroke="currentColor" stroke-width="1.75" stroke-linejoin="round"/><path d="m12 7.8.9 1.9 2.1.3-1.5 1.5.35 2.1L12 12.6l-1.85 1 .35-2.1L9 10l2.1-.3L12 7.8Z" stroke="currentColor" stroke-width="1.35" stroke-linejoin="round"/>',
    solid: '<path d="M6.5 3.8h11A2.2 2.2 0 0 1 19.7 6v14.2a.6.6 0 0 1-.9.52L12 16.8l-6.8 3.92a.6.6 0 0 1-.9-.52V6a2.2 2.2 0 0 1 2.2-2.2Zm5.5 3.6-1 2.1-2.3.33 1.66 1.62-.4 2.28L12 12.65l2.04 1.08-.4-2.28 1.66-1.62-2.3-.33L12 7.4Z" fill="currentColor"/>',
  },
  {
    id: 'trending', label: 'Trending', group: 'Editorial',
    duotone: '<path d="M3.8 16.6 9.3 11l3.6 3.5 6.8-7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><path d="M15.6 7.5h4.1v4.1" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><path d="M3.8 16.6 9.3 11l3.6 3.5 6.8-7V18H3.8v-1.4Z" fill="currentColor" fill-opacity="0.14"/>',
    outline: '<path d="M3.8 16.6 9.3 11l3.6 3.5 6.8-7M15.6 7.5h4.1v4.1" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>',
    solid: '<path d="M15.4 6.5h4.8a1 1 0 0 1 1 1v4.8a1 1 0 1 1-2 0V9.9l-5.6 5.6a1.1 1.1 0 0 1-1.55 0L9.2 12.65l-4.7 4.7a1 1 0 1 1-1.42-1.42l5.42-5.4a1.1 1.1 0 0 1 1.55 0l2.85 2.84 4.88-4.87h-2.38a1 1 0 1 1 0-2Z" fill="currentColor"/>',
  },
  {
    id: 'daybook', label: 'Daybook', group: 'Editorial',
    duotone: '<rect x="4.5" y="4" width="15" height="16" rx="3" fill="currentColor" fill-opacity="0.15" stroke="currentColor" stroke-width="1.75"/><path d="M8.5 4v16M11.6 9h4.6M11.6 13h3.4" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/>',
    outline: '<rect x="4.5" y="4" width="15" height="16" rx="3" stroke="currentColor" stroke-width="1.75"/><path d="M8.5 4v16M11.6 9h4.6M11.6 13h3.4" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/>',
    solid: '<path d="M7.5 3.4h9A3.5 3.5 0 0 1 20 6.9v10.2a3.5 3.5 0 0 1-3.5 3.5h-9A3.5 3.5 0 0 1 4 17.1V6.9a3.5 3.5 0 0 1 3.5-3.5Zm1.4 2.2v12.8h1.5V5.6H8.9Zm3.3 2.8a.85.85 0 0 0 0 1.7h4.2a.85.85 0 0 0 0-1.7h-4.2Zm0 4a.85.85 0 0 0 0 1.7h3a.85.85 0 0 0 0-1.7h-3Z" fill="currentColor"/>',
  },
]

export function CategoryIcon({ name = 'all', variant = 'duotone', size = 20, className = '', style }) {
  const key = String(name || 'all').toLowerCase().trim().replace(/\s+/g, '-')
  const def = NT_ICON_DEFS.find((d) => d.id === key) || NT_ICON_DEFS[0]
  const markup = def[variant] || def.duotone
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

    # 3) Live NTM Lab React Page (/ntm-lab) pulling real NewsTally stories
    page_jsx = r"""import React, { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import '../ntm-ui3.css'
import CategoryIcon, { NT_ICON_DEFS } from '../components/CategoryIcons'

const API_BASE = (import.meta.env.VITE_NEWS_API_URL || 'https://newstally-api.newstallyofficial.workers.dev').replace(/\/+$/, '')

const FEED_CATS = ['all', 'live', 'national', 'world', 'politics', 'business', 'technology', 'cricket', 'sports', 'health', 'education', 'entertainment', 'science', 'weather']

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
  const [cat, setCat] = useState('all')
  const [iconVariant, setIconVariant] = useState('duotone')
  const [iconSize, setIconSize] = useState(24)
  const [copiedMsg, setCopiedMsg] = useState('')
  const [feed, setFeed] = useState([])
  const [developing, setDeveloping] = useState([])
  const [trending, setTrending] = useState([])
  const [picks, setPicks] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let alive = true
    document.title = 'NTM Lab — NTM UI 3.0 | NewsTally Media'
    Promise.all([
      fetch(`${API_BASE}/feed?limit=18`).then((r) => r.json()).catch(() => ({ items: [] })),
      fetch(`${API_BASE}/ai/developing`).then((r) => r.json()).catch(() => ({ items: [] })),
      fetch(`${API_BASE}/ai/trending-10`).then((r) => r.json()).catch(() => ({ items: [] })),
      fetch(`${API_BASE}/ai/editors-choice`).then((r) => r.json()).catch(() => ({ items: [] })),
    ]).then(([f, d, t, e]) => {
      if (!alive) return
      setFeed(Array.isArray(f?.items) ? f.items : [])
      setDeveloping(Array.isArray(d?.items) ? d.items : [])
      setTrending(Array.isArray(t?.items) ? t.items : [])
      setPicks(Array.isArray(e?.items) ? e.items : [])
    }).finally(() => {
      if (alive) setLoading(false)
    })
    return () => { alive = false }
  }, [])

  const visibleStories = useMemo(() => {
    if (cat === 'all' || cat === 'live') return feed
    return feed.filter((item) => String(item.category || '').toLowerCase().includes(cat))
  }, [feed, cat])

  const hero = visibleStories[0] || feed[0]
  const rest = (visibleStories.length ? visibleStories : feed).slice(1, 9)

  function copySvg(def) {
    const svg = `<svg width="${iconSize}" height="${iconSize}" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">${def[iconVariant]}</svg>`
    navigator.clipboard?.writeText(svg).catch(() => {})
    setCopiedMsg(`Copied ${def.label} (${iconVariant}) SVG`)
    window.setTimeout(() => setCopiedMsg(''), 1900)
  }

  return (
    <div className={`ntm3-canvas ${surface === 'oled' ? 'ntm3-oled' : 'ntm3-paper'}`} style={{ minHeight: '100vh' }}>
      <div className="ntm3-shell">
        {/* Lab Header */}
        <header style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'flex-end', justifyContent: 'space-between', gap: '16px', paddingBottom: '20px', borderBottom: '1px solid var(--ntm3-hairline)' }}>
          <div>
            <div style={{ fontSize: '12px', fontWeight: 700, letterSpacing: '0.06em', textTransform: 'uppercase', color: 'var(--ntm3-accent)', marginBottom: '6px' }}>
              NTM Lab · NewsTally Media · UI 3.0
            </div>
            <h1 className="ntm3-display" style={{ margin: 0, fontSize: 'clamp(1.7rem, 3.2vw, 2.35rem)', fontWeight: 800 }}>
              Fluid Editorial Preview
            </h1>
            <p style={{ margin: '6px 0 0', fontSize: '14px', color: 'var(--ntm3-muted)', maxWidth: '600px' }}>
              Borderless, zero-boxy reading experience powered by live NewsTally stories and 20 custom vector category icons.
            </p>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
            <div style={{ display: 'inline-flex', padding: '3px', borderRadius: '999px', background: 'var(--ntm3-sheet)' }}>
              {[['oled', 'OLED Black'], ['paper', 'Paper Light']].map(([k, label]) => (
                <button
                  key={k}
                  onClick={() => setSurface(k)}
                  style={{
                    border: 0, cursor: 'pointer', padding: '7px 14px', borderRadius: '999px', fontSize: '12px', fontWeight: 700,
                    background: surface === k ? 'var(--ntm3-chip-on-bg)' : 'transparent',
                    color: surface === k ? 'var(--ntm3-chip-on-ink)' : 'var(--ntm3-muted)',
                  }}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>
        </header>

        {/* Lab Section Tabs */}
        <div className="ntm3-cat-rail" style={{ marginBottom: '24px' }}>
          {[
            ['feed', 'Today Feed (Live)'],
            ['icons', `Category Icons (${NT_ICON_DEFS.length})`],
            ['specs', 'Design System Specs'],
          ].map(([key, label]) => (
            <button key={key} onClick={() => setLabTab(key)} className={`ntm3-cat-btn ${labTab === key ? 'is-active' : ''}`}>
              {label}
            </button>
          ))}
        </div>

        {/* Tab 1: Live Borderless Feed */}
        {labTab === 'feed' && (
          <div>
            <div className="ntm3-cat-rail" style={{ marginBottom: '24px' }}>
              {FEED_CATS.map((id) => {
                const def = NT_ICON_DEFS.find((x) => x.id === id)
                const active = cat === id
                return (
                  <button key={id} onClick={() => setCat(id)} className={`ntm3-cat-btn ${active ? 'is-active' : ''}`}>
                    <CategoryIcon name={id} variant={active ? 'solid' : 'duotone'} size={17} />
                    <span>{def?.label || id}</span>
                  </button>
                )
              })}
            </div>

            {loading ? (
              <div style={{ padding: '48px 0', color: 'var(--ntm3-muted)', fontSize: '14px' }}>Loading live NewsTally stories…</div>
            ) : (
              <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1fr)', gap: '36px' }}>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(290px, 1fr))', gap: '36px', alignItems: 'start' }}>
                  {/* Primary Editorial Column */}
                  <div style={{ gridColumn: 'span 1', minWidth: 0 }}>
                    {hero && (
                      <Link to={storyHref(hero)} style={{ display: 'block', color: 'inherit', textDecoration: 'none', marginBottom: '24px' }}>
                        <div style={{ position: 'relative', aspectRatio: '16 / 9', borderRadius: 'var(--ntm3-radius-hero)', overflow: 'hidden', background: 'var(--ntm3-sheet)', marginBottom: '14px' }}>
                          {hero.image && (
                            <img src={hero.image} alt={hero.title} style={{ width: '100%', height: '100%', objectFit: 'cover', display: 'block' }} />
                          )}
                          <div style={{ position: 'absolute', inset: 0, background: 'linear-gradient(to top, rgba(0,0,0,0.78), rgba(0,0,0,0.12) 55%, transparent)' }} />
                          <div style={{ position: 'absolute', top: '14px', left: '14px', display: 'inline-flex', alignItems: 'center', gap: '7px', padding: '5px 11px', borderRadius: '999px', background: 'rgba(0,0,0,0.58)', color: '#fff', fontSize: '12px', fontWeight: 700, backdropFilter: 'blur(12px)' }}>
                            <span className="ntm3-live-dot" />
                            <span>Lead Story</span>
                          </div>
                          <div style={{ position: 'absolute', left: '18px', right: '18px', bottom: '18px', color: '#fff' }}>
                            <div style={{ fontSize: '12px', fontWeight: 650, opacity: 0.85, marginBottom: '6px' }}>
                              {hero.category || 'Top'} · {relativeTime(hero.publishedAt || hero.updatedAt)}
                            </div>
                            <h2 className="ntm3-display" style={{ margin: 0, fontSize: 'clamp(1.25rem, 2.3vw, 1.85rem)', fontWeight: 800 }}>
                              {hero.title}
                            </h2>
                          </div>
                        </div>
                        {(hero.summary || hero.description) && (
                          <p style={{ margin: 0, fontSize: '15px', lineHeight: 1.65, color: 'var(--ntm3-ink-2)' }}>
                            {String(hero.summary || hero.description).split('\n')[0]}
                          </p>
                        )}
                      </Link>
                    )}

                    <div className="ntm3-hairline-t">
                      {rest.map((item) => {
                        const cKey = String(item.category || 'general').toLowerCase().trim()
                        return (
                          <Link key={item.id} to={storyHref(item)} className="ntm3-story-row">
                            <div style={{ minWidth: 0, flex: 1 }}>
                              <div style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', fontSize: '12px', fontWeight: 700, color: 'var(--ntm3-accent)', marginBottom: '5px' }}>
                                <CategoryIcon name={cKey} variant="duotone" size={14} />
                                <span>{item.category || 'News'}</span>
                                <span style={{ color: 'var(--ntm3-muted)', fontWeight: 500 }}>· {relativeTime(item.publishedAt || item.updatedAt)}</span>
                              </div>
                              <h3 style={{ margin: 0, fontSize: '15.5px', fontWeight: 750, lineHeight: 1.35, letterSpacing: '-0.015em' }}>
                                {item.title}
                              </h3>
                            </div>
                            {item.image && (
                              <img src={item.image} alt="" loading="lazy" style={{ width: '96px', height: '72px', borderRadius: '12px', objectFit: 'cover', flexShrink: 0, background: 'var(--ntm3-sheet)' }} />
                            )}
                          </Link>
                        )
                      })}
                    </div>
                  </div>

                  {/* Secondary Column: Developing + Trending 10 + Editor's Choice (Zero Boxes) */}
                  <aside style={{ display: 'grid', gap: '30px', minWidth: 0 }}>
                    {developing.length > 0 && (
                      <section>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
                          <span style={{ display: 'inline-flex', alignItems: 'center', gap: '7px', fontSize: '15px', fontWeight: 800 }}>
                            <CategoryIcon name="developing" variant="duotone" size={18} style={{ color: 'var(--ntm3-accent)' }} />
                            Developing Stories
                          </span>
                          <Link to="/developing" style={{ fontSize: '12px', fontWeight: 700, color: 'var(--ntm3-accent)', textDecoration: 'none' }}>See all →</Link>
                        </div>
                        <div style={{ borderLeft: '1.5px solid var(--ntm3-hairline-strong)', paddingLeft: '14px', display: 'grid', gap: '16px' }}>
                          {developing.slice(0, 4).map((g) => (
                            <Link key={g.id} to="/developing" style={{ color: 'inherit', textDecoration: 'none', display: 'grid', gap: '3px' }}>
                              <span style={{ fontSize: '12px', fontWeight: 700, color: 'var(--ntm3-accent)' }}>{g.category}</span>
                              <span style={{ fontSize: '14px', fontWeight: 750, lineHeight: 1.35 }}>{g.title}</span>
                              {g.summary && <span style={{ fontSize: '12.5px', color: 'var(--ntm3-muted)', lineHeight: 1.5 }}>{g.summary}</span>}
                            </Link>
                          ))}
                        </div>
                      </section>
                    )}

                    {trending.length > 0 && (
                      <section className="ntm3-hairline-t" style={{ paddingTop: '22px' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
                          <span style={{ display: 'inline-flex', alignItems: 'center', gap: '7px', fontSize: '15px', fontWeight: 800 }}>
                            <CategoryIcon name="trending" variant="duotone" size={18} style={{ color: 'var(--ntm3-accent)' }} />
                            Trending 10
                          </span>
                        </div>
                        <ol style={{ listStyle: 'none', padding: 0, margin: 0 }}>
                          {trending.slice(0, 10).map((item, idx) => (
                            <li key={item.id || idx} className="ntm3-hairline-b">
                              <Link to={storyHref(item)} style={{ display: 'flex', alignItems: 'baseline', gap: '14px', padding: '12px 0', color: 'inherit', textDecoration: 'none' }}>
                                <span style={{ fontSize: '17px', fontWeight: 800, fontVariantNumeric: 'tabular-nums', width: '24px', color: idx < 3 ? 'var(--ntm3-accent)' : 'var(--ntm3-muted)', flexShrink: 0 }}>
                                  {String(idx + 1).padStart(2, '0')}
                                </span>
                                <span style={{ fontSize: '13.5px', fontWeight: 650, lineHeight: 1.35 }}>{item.title}</span>
                              </Link>
                            </li>
                          ))}
                        </ol>
                      </section>
                    )}

                    {picks.length > 0 && (
                      <section className="ntm3-hairline-t" style={{ paddingTop: '22px' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                          <span style={{ display: 'inline-flex', alignItems: 'center', gap: '7px', fontSize: '15px', fontWeight: 800 }}>
                            <CategoryIcon name="editors-choice" variant="duotone" size={18} style={{ color: 'var(--ntm3-accent)' }} />
                            Editor's Choice
                          </span>
                          <Link to="/editors-choice" style={{ fontSize: '12px', fontWeight: 700, color: 'var(--ntm3-accent)', textDecoration: 'none' }}>See all →</Link>
                        </div>
                        <div style={{ display: 'grid', gap: '12px' }}>
                          {picks.slice(0, 4).map((p) => (
                            <Link key={p.id} to={storyHref(p)} className="ntm3-hairline-b" style={{ paddingBottom: '12px', color: 'inherit', textDecoration: 'none', display: 'grid', gap: '3px' }}>
                              <span style={{ fontSize: '12px', fontWeight: 700, color: 'var(--ntm3-accent)' }}>{p.category || 'Editorial'}</span>
                              <span style={{ fontSize: '14px', fontWeight: 700, lineHeight: 1.35 }}>{p.title}</span>
                            </Link>
                          ))}
                        </div>
                      </section>
                    )}
                  </aside>
                </div>
              </div>
            )}
          </div>
        )}

        {/* Tab 2: 20 Custom Real SVG Category Icons */}
        {labTab === 'icons' && (
          <div>
            <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: '12px', marginBottom: '22px' }}>
              <span style={{ fontSize: '13px', color: 'var(--ntm3-muted)' }}>Tap any icon to copy clean SVG markup (24×24 optical grid).</span>
              <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                <div style={{ display: 'inline-flex', padding: '3px', borderRadius: '999px', background: 'var(--ntm3-sheet)' }}>
                  {['duotone', 'outline', 'solid'].map((v) => (
                    <button key={v} onClick={() => setIconVariant(v)} style={{ border: 0, cursor: 'pointer', padding: '6px 12px', borderRadius: '999px', fontSize: '12px', fontWeight: 700, textTransform: 'capitalize', background: iconVariant === v ? 'var(--ntm3-chip-on-bg)' : 'transparent', color: iconVariant === v ? 'var(--ntm3-chip-on-ink)' : 'var(--ntm3-muted)' }}>{v}</button>
                  ))}
                </div>
                <div style={{ display: 'inline-flex', padding: '3px', borderRadius: '999px', background: 'var(--ntm3-sheet)' }}>
                  {[18, 24, 32].map((sz) => (
                    <button key={sz} onClick={() => setIconSize(sz)} style={{ border: 0, cursor: 'pointer', padding: '6px 11px', borderRadius: '999px', fontSize: '12px', fontWeight: 700, background: iconSize === sz ? 'var(--ntm3-chip-on-bg)' : 'transparent', color: iconSize === sz ? 'var(--ntm3-chip-on-ink)' : 'var(--ntm3-muted)' }}>{sz}px</button>
                  ))}
                </div>
              </div>
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(136px, 1fr))', gap: '12px' }}>
              {NT_ICON_DEFS.map((def) => (
                <button
                  key={def.id}
                  onClick={() => copySvg(def)}
                  style={{
                    border: 0, cursor: 'pointer', padding: '18px 10px', borderRadius: '18px',
                    background: 'var(--ntm3-sheet)', color: 'var(--ntm3-ink)',
                    display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '10px',
                  }}
                >
                  <CategoryIcon name={def.id} variant={iconVariant} size={iconSize} style={{ color: 'var(--ntm3-accent)' }} />
                  <span style={{ fontSize: '12.5px', fontWeight: 750 }}>{def.label}</span>
                  <span style={{ fontSize: '11px', color: 'var(--ntm3-muted)' }}>{def.group}</span>
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Tab 3: Design Specs */}
        {labTab === 'specs' && (
          <div style={{ display: 'grid', gap: '16px', maxWidth: '720px' }}>
            {[
              ['Zero-boxy canvas', 'No 4-sided card borders or nested boxes. Separation comes strictly from breathing whitespace and whisper-thin 1px bottom hairlines.'],
              ['True OLED Black + Brand Blue', '#000000 canvas, #0C0C0F elevated tonal surface, #84B8FF NewsTally accent reserved for active states and links.'],
              ['20 real custom SVG icons', 'Consistent 24×24 optical grid in Duotone, Outline, and Solid weights — zero emoji clutter across categories and navigation.'],
              ['Fluid capsule navigation', 'Floating translucent dock using cubic-bezier(0.22, 1, 0.36, 1) spring motion with full prefers-reduced-motion compliance.'],
            ].map(([title, desc]) => (
              <div key={title} className="ntm3-hairline-b" style={{ paddingBottom: '16px' }}>
                <h3 style={{ margin: '0 0 4px', fontSize: '16px', fontWeight: 800 }}>{title}</h3>
                <p style={{ margin: 0, fontSize: '14px', lineHeight: 1.6, color: 'var(--ntm3-ink-2)' }}>{desc}</p>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Floating Frosted Capsule Dock */}
      <div className="ntm3-dock-wrap">
        <nav className="ntm3-dock" aria-label="NTM UI 3.0 Navigation">
          <Link to="/" className="ntm3-dock-item"><CategoryIcon name="all" variant="outline" size={16} /><span>Home</span></Link>
          <Link to="/live" className="ntm3-dock-item"><CategoryIcon name="live" variant="outline" size={16} /><span>Live</span></Link>
          <Link to="/ntm-lab" className="ntm3-dock-item is-active"><CategoryIcon name="editors-choice" variant="solid" size={16} /><span>NTM Lab</span></Link>
          <Link to="/developing" className="ntm3-dock-item"><CategoryIcon name="developing" variant="outline" size={16} /><span>Stories</span></Link>
        </nav>
      </div>

      {copiedMsg && (
        <div style={{ position: 'fixed', right: '20px', bottom: '84px', padding: '9px 16px', borderRadius: '999px', background: 'var(--ntm3-chip-on-bg)', color: 'var(--ntm3-chip-on-ink)', fontSize: '12px', fontWeight: 700, zIndex: 60 }}>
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
    print("Patched NewsTally web with NTM UI 3.0 tokens, 20 custom SVG icons, and live /ntm-lab!")


if __name__ == "__main__":
    main()
