#!/usr/bin/env python3
"""Full NTM UI 3.1 rollout on NewsTally web: real category icons everywhere, zero-boxy tabs/cards, locked logo gradient."""
from pathlib import Path
import sys


def replace_exact(path: Path, old: str, new: str, label: str):
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"Anchor missing for {label} in {path}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_web_ui3_rollout.py <private-repo-root>")
    root = Path(sys.argv[1]).resolve()
    src = root / "src"

    # 1) Upgrade src/components/CategoryIcons.jsx with alias mapping, 'for-you' icon & reactive iconStyle
    icons_path = src / "components/CategoryIcons.jsx"
    icons_jsx = r"""import React, { useEffect, useState } from 'react'

export const NT_ICON_DEFS = [
  {
    id: 'all', label: 'Top Stories', group: 'Editorial', accent: '#60a5fa',
    color: '<rect x="3.2" y="4.2" width="17.6" height="15.6" rx="3.6" fill="#3b82f6" fill-opacity="0.18" stroke="#60a5fa" stroke-width="1.55"/><rect x="6.2" y="7" width="11.6" height="3.2" rx="1" fill="#60a5fa"/><path d="M6.2 13h5.2M6.2 16.2h5.2" stroke="#93c5fd" stroke-width="1.65" stroke-linecap="round"/><rect x="13.4" y="12.2" width="4.4" height="4.8" rx="1.1" fill="#60a5fa" fill-opacity="0.65"/>',
    duotone: '<rect x="3.2" y="4.2" width="17.6" height="15.6" rx="3.6" fill="currentColor" fill-opacity="0.16" stroke="currentColor" stroke-width="1.55"/><rect x="6.2" y="7" width="11.6" height="3.2" rx="1" fill="currentColor"/><path d="M6.2 13h5.2M6.2 16.2h5.2" stroke="currentColor" stroke-width="1.65" stroke-linecap="round"/><rect x="13.4" y="12.2" width="4.4" height="4.8" rx="1.1" fill="currentColor" fill-opacity="0.55"/>',
    outline: '<rect x="3.2" y="4.2" width="17.6" height="15.6" rx="3.6" stroke="currentColor" stroke-width="1.65"/><path d="M6.5 8.2h11M6.5 12.6h5M6.5 16h5" stroke="currentColor" stroke-width="1.65" stroke-linecap="round"/><rect x="13.5" y="12" width="4" height="4.6" rx="0.9" stroke="currentColor" stroke-width="1.5"/>',
    solid: '<path d="M6.8 3.5h10.4A3.8 3.8 0 0 1 21 7.3v9.4a3.8 3.8 0 0 1-3.8 3.8H6.8A3.8 3.8 0 0 1 3 16.7V7.3a3.8 3.8 0 0 1 3.8-3.8ZM6.2 6.8v3h11.6v-3H6.2Zm0 5.4a.85.85 0 0 0 0 1.7h5a.85.85 0 0 0 0-1.7h-5Zm0 3.4a.85.85 0 0 0 0 1.7h5a.85.85 0 0 0 0-1.7h-5Zm7.2-3.4V17h4.4v-4.8h-4.4Z" fill="currentColor"/>',
  },
  {
    id: 'for-you', label: 'For You', group: 'Editorial', accent: '#60a5fa',
    color: '<path d="M12 3.2 14.3 9l5.9 2.3-5.9 2.3L12 19.4l-2.3-5.8L3.8 11.3 9.7 9 12 3.2Z" fill="#60a5fa" fill-opacity="0.24" stroke="#60a5fa" stroke-width="1.55" stroke-linejoin="round"/><circle cx="18.2" cy="5.6" r="1.4" fill="#fbbf24"/>',
    duotone: '<path d="M12 3.2 14.3 9l5.9 2.3-5.9 2.3L12 19.4l-2.3-5.8L3.8 11.3 9.7 9 12 3.2Z" fill="currentColor" fill-opacity="0.22" stroke="currentColor" stroke-width="1.55" stroke-linejoin="round"/>',
    outline: '<path d="M12 3.2 14.3 9l5.9 2.3-5.9 2.3L12 19.4l-2.3-5.8L3.8 11.3 9.7 9 12 3.2Z" stroke="currentColor" stroke-width="1.65" stroke-linejoin="round"/>',
    solid: '<path d="M12 2.8 14.5 8.9l6.1 2.4-6.1 2.4L12 19.8l-2.5-6.1L3.4 11.3l6.1-2.4L12 2.8Z" fill="currentColor"/>',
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
    solid: '<circle cx="12" cy="12" r="9" fill="currentColor"/><path d="M12 3.3c-1.8 0-3.4 3.9-3.4 8.7s1.6 8.7 3.4 8.7 3.4-3.9 3.4-8.7-1.6-8.7-3.4-8.7Z" fill="none" stroke="var(--bg,#000)" stroke-width="1.4"/><path d="M3.7 9.5h16.6M3.7 14.5h16.6" stroke="var(--bg,#000)" stroke-width="1.35"/>',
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

const ICON_ALIASES = {
  india: 'national',
  'top-stories': 'all',
  'top': 'all',
  'latest': 'all',
  international: 'world',
  tech: 'technology',
  finance: 'business',
  markets: 'business',
  news: 'general',
  foryou: 'for-you',
}

function resolveIconDef(name) {
  const raw = String(name || 'all').toLowerCase().trim().replace(/\s+/g, '-')
  const key = ICON_ALIASES[raw] || raw
  return NT_ICON_DEFS.find((d) => d.id === key) || NT_ICON_DEFS[0]
}

function readActiveIconStyle() {
  if (typeof document === 'undefined') return 'color'
  return document.documentElement.getAttribute('data-ntm-icons') || 'color'
}

export function CategoryIcon({ name = 'all', variant, size = 18, className = '', style }) {
  const [globalStyle, setGlobalStyle] = useState(readActiveIconStyle)
  useEffect(() => {
    if (variant) return undefined
    const sync = (e) => setGlobalStyle(e?.detail?.iconStyle || readActiveIconStyle())
    window.addEventListener('ntm-appearance-change', sync)
    return () => window.removeEventListener('ntm-appearance-change', sync)
  }, [variant])

  const effective = variant || globalStyle
  const def = resolveIconDef(name)
  const markup = def[effective] || def.color || def.duotone
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      className={className}
      style={{ flexShrink: 0, ...style }}
      aria-hidden="true"
      dangerouslySetInnerHTML={{ __html: markup }}
    />
  )
}

export default CategoryIcon
"""
    icons_path.write_text(icons_jsx, encoding="utf-8")

    # 2) Mobile NewsTally.jsx category bar icons
    nt_jsx = src / "pages/NewsTally.jsx"
    nt_text = nt_jsx.read_text(encoding="utf-8")
    if "import NtmCategoryIcon from '../components/CategoryIcons'" not in nt_text:
        replace_exact(
            nt_jsx,
            "import DesktopCategoryBar from '../components/DesktopCategoryBar'",
            "import DesktopCategoryBar from '../components/DesktopCategoryBar'\nimport NtmCategoryIcon from '../components/CategoryIcons'",
            "NewsTally.jsx import NtmCategoryIcon",
        )
    nt_text = nt_jsx.read_text(encoding="utf-8")
    if "<NtmCategoryIcon name={c}" not in nt_text:
        replace_exact(
            nt_jsx,
            "{cats.map(c => <button key={c} type=\"button\" role=\"tab\" aria-selected={cat===c} className={`cat-btn ${cat===c?'active':''}`} onClick={() => setCat(c)}>{t(c)}</button>)}",
            "{cats.map(c => <button key={c} type=\"button\" role=\"tab\" aria-selected={cat===c} className={`cat-btn ${cat===c?'active':''}`} onClick={() => setCat(c)}><NtmCategoryIcon name={c} size={16} /><span>{t(c)}</span></button>)}",
            "NewsTally.jsx mobile category icons",
        )

    # 3) DesktopCategoryBar.jsx real icons
    dcb = src / "components/DesktopCategoryBar.jsx"
    dcb_text = dcb.read_text(encoding="utf-8")
    if "import NtmCategoryIcon from './CategoryIcons'" not in dcb_text:
        replace_exact(
            dcb,
            "import { useTranslation } from '../context/TranslationContext'",
            "import { useTranslation } from '../context/TranslationContext'\nimport NtmCategoryIcon from './CategoryIcons'",
            "DesktopCategoryBar import NtmCategoryIcon",
        )
    dcb_text = dcb.read_text(encoding="utf-8")
    if "<NtmCategoryIcon name={cat}" not in dcb_text:
        replace_exact(
            dcb,
            """              onClick={() => onSelect(cat)}
            >
              {t(cat)}
            </button>""",
            """              onClick={() => onSelect(cat)}
            >
              <NtmCategoryIcon name={cat} size={16} />
              <span>{t(cat)}</span>
            </button>""",
            "DesktopCategoryBar category icons",
        )

    # 4) LiveNews.jsx real icons
    live_jsx = src / "pages/LiveNews.jsx"
    live_text = live_jsx.read_text(encoding="utf-8")
    if "import NtmCategoryIcon from '../components/CategoryIcons'" not in live_text:
        replace_exact(
            live_jsx,
            "import BottomNav from '../components/BottomNav'",
            "import BottomNav from '../components/BottomNav'\nimport NtmCategoryIcon from '../components/CategoryIcons'",
            "LiveNews.jsx import NtmCategoryIcon",
        )
    live_text = live_jsx.read_text(encoding="utf-8")
    if "<NtmCategoryIcon name={item}" not in live_text:
        replace_exact(
            live_jsx,
            """                onClick={() => setCategory(item)}
              >
                {t(item)}
              </button>""",
            """                onClick={() => setCategory(item)}
              >
                <NtmCategoryIcon name={item} size={16} />
                <span>{t(item)}</span>
              </button>""",
            "LiveNews.jsx category icons",
        )

    # 5) Append NTM UI 3.1 category tab & brand lock CSS rules to src/ntm-ui3-global.css
    gcss = src / "ntm-ui3-global.css"
    gtext = gcss.read_text(encoding="utf-8")
    marker = "/* NTM UI 3.1 Real Category Tabs & Locked Brand Wordmark */"
    if marker not in gtext:
        gtext += """

/* NTM UI 3.1 Real Category Tabs & Locked Brand Wordmark */
.nt-brand-wordmark {
  background: linear-gradient(105deg, #1A73E8 0%, #3978DC 48%, #E53935 100%) !important;
  -webkit-background-clip: text !important;
  background-clip: text !important;
  -webkit-text-fill-color: transparent !important;
}
.cat-btn,
.dcb-pill,
.nt-live-categories button {
  display: inline-flex !important;
  align-items: center !important;
  gap: 6px !important;
  white-space: nowrap !important;
  border-radius: 0 !important;
  border: 0 !important;
  border-bottom: 2px solid transparent !important;
  background: transparent !important;
  box-shadow: none !important;
  color: var(--muted) !important;
  padding-inline: 10px !important;
}
.cat-btn.active,
.dcb-pill.active,
.nt-live-categories button.active {
  color: var(--ink) !important;
  border-bottom-color: var(--blue) !important;
  background: transparent !important;
}
html[data-ntm-borderless="true"] .nt-live-card,
html[data-ntm-borderless="true"] .nt-live-story,
html[data-ntm-borderless="true"] .nt-home-top50-row,
html[data-ntm-borderless="true"] .ntp-settings-list {
  border-color: transparent !important;
  border-bottom: 1px solid var(--ntm3-hairline) !important;
  border-radius: 0 !important;
  box-shadow: none !important;
  background: transparent !important;
}
"""
        gcss.write_text(gtext, encoding="utf-8")

    print("Patched web platform with real NTM UI 3.1 category icons, zero-boxy tabs & locked logo gradient!")


if __name__ == "__main__":
    main()
