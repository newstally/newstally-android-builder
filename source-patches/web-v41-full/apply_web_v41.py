#!/usr/bin/env python3
"""
NewsTally Web v4.1 upgrade:
  1. Core Web Vitals: merge duplicate Google Fonts stylesheets & preconnects in index.html
     and add preconnect for translate.googleapis.com.
  2. Global 22-Language Full-Site Auto-Translator (src/lib/globalDomTranslator.js)
     translating ALL UI copy + news headlines/summaries/articles into the selected
     Indian scheduled language while keeping the NewsTally logo (.nt-brand-wordmark)
     100% untranslated in English brand colors.
  3. Web Parity Reader Suite (src/components/WebReaderSuite.jsx):
     - Audio TTS Mini Player ("Sunke Padhein" / Morning Briefing via SpeechSynthesis)
     - Branded 1080x1080 Quote Card PNG generator (HTML5 Canvas + Download / Share)
     - Focus Mode toggle (distraction-free reading)
     - Local Reading Streak badge
"""
from __future__ import annotations

import pathlib
import sys


GLOBAL_DOM_TRANSLATOR_JS = r"""// Global 22-language full-site translator for NewsTally Web.
// Uses free client-side Google Translate (gtx) with batching, localStorage cache,
// and MutationObserver. Strictly NEVER translates the NewsTally brand logo
// (.nt-brand-wordmark), [translate="no"], .notranslate, code, or form inputs.
import { normalizeGoogleLang } from './freeGoogleTranslate.js'

const SUPPORTED_NON_EN = new Set([
  'hi','as','bn','brx','doi','gu','kn','ks','kok','mai','ml','mni','mr','ne','or','pa','sa','sat','sd','ta','te','ur','hx',
  'hin','asm','ben','guj','kan','kas','mal','mar','nep','ori','pan','san','snd','tam','tel','urd',
])

const PROTECTED_RE = /^(?:NewsTally|News|Tally|NTquick|NTcric|NTLY|NTM(?:\s+UI(?:\s+\d+(?:\.\d+)*)?)?|OK|PDF|AI|URL|RSS|IST|UTC|PM|AM|[\d\s.,:%+\-–—·•/|()]+)$/i
const SKIP_TAGS = new Set(['SCRIPT','STYLE','NOSCRIPT','CODE','PRE','INPUT','TEXTAREA','SELECT','OPTION','SVG','PATH','MATH','CANVAS'])
const CACHE_LIMIT = 1200
const BATCH_SIZE = 18
const SEP = '\n[[[NT]]]\n'

let activeLang = 'en'
let observer = null
let flushTimer = null
let pendingNodes = new Set()
let origTextMap = new WeakMap()
let memCache = new Map()
let inFlight = new Set()

function getStorageKey(lang) {
  return `nt_ui_tr_v1_${lang}`
}

function loadCache(lang) {
  if (memCache.has(lang)) return memCache.get(lang)
  const map = new Map()
  try {
    const raw = window.localStorage.getItem(getStorageKey(lang))
    if (raw) {
      const obj = JSON.parse(raw)
      if (obj && typeof obj === 'object') {
        for (const [k, v] of Object.entries(obj)) {
          if (typeof v === 'string' && v) map.set(k, v)
        }
      }
    }
  } catch {}
  memCache.set(lang, map)
  return map
}

function saveCache(lang, map) {
  try {
    const entries = [...map.entries()]
    const sliced = entries.length > CACHE_LIMIT ? entries.slice(entries.length - CACHE_LIMIT) : entries
    window.localStorage.setItem(getStorageKey(lang), JSON.stringify(Object.fromEntries(sliced)))
  } catch {}
}

export function detectSiteLanguage() {
  if (typeof window === 'undefined') return 'en'
  try {
    const seg = window.location.pathname.split('/').filter(Boolean)[0]?.toLowerCase() || ''
    if (seg === 'en') return 'en'
    if (SUPPORTED_NON_EN.has(seg)) return seg === 'hx' ? 'hi' : seg
    const stored = (window.localStorage.getItem('nt_lang') || '').toLowerCase()
    if (SUPPORTED_NON_EN.has(stored)) return stored === 'hx' ? 'hi' : stored
  } catch {}
  return 'en'
}

function isExcludedElement(el) {
  if (!el || el.nodeType !== 1) return false
  if (SKIP_TAGS.has(el.tagName)) return true
  if (el.getAttribute('translate') === 'no') return true
  if (el.classList?.contains('notranslate') || el.classList?.contains('nt-brand-wordmark')) return true
  if (el.closest?.('.nt-brand-wordmark, .notranslate, [translate="no"], [contenteditable="true"]')) return true
  return false
}

function shouldTranslateText(raw) {
  const t = String(raw || '').trim()
  if (t.length < 2 || t.length > 480) return false
  if (PROTECTED_RE.test(t)) return false
  if (/^https?:\/\//i.test(t) || /^[\w.+-]+@[\w.-]+\.[a-z]{2,}$/i.test(t)) return false
  return /[A-Za-z]/.test(t)
}

function lockBrandWordmarks() {
  try {
    document.querySelectorAll('.nt-brand-wordmark, [data-brand="newstally"]').forEach(el => {
      el.setAttribute('translate', 'no')
      el.classList.add('notranslate')
    })
  } catch {}
}

function applyTranslation(node, rawOrig, translated) {
  if (!node?.parentNode || !translated) return
  const leading = rawOrig.match(/^\s*/)?.[0] || ''
  const trailing = rawOrig.match(/\s*$/)?.[0] || ''
  const nextVal = leading + translated + trailing
  if (node.nodeValue !== nextVal) {
    node.nodeValue = nextVal
  }
}

async function fetchBatch(texts, tl) {
  const joined = texts.join(SEP)
  const url = 'https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl=' +
    encodeURIComponent(tl) + '&dt=t&q=' + encodeURIComponent(joined)
  const resp = await fetch(url)
  if (!resp.ok) return null
  const data = await resp.json()
  if (!Array.isArray(data) || !Array.isArray(data[0])) return null
  const combined = data[0].map(p => (Array.isArray(p) && p[0] ? p[0] : '')).join('')
  const parts = combined.split(/\s*\[\[\[NT\]\]\]\s*/)
  if (parts.length !== texts.length) return null
  return parts
}

async function flushQueue() {
  flushTimer = null
  if (!activeLang || activeLang === 'en') {
    pendingNodes.clear()
    return
  }
  const tl = normalizeGoogleLang(activeLang)
  const cache = loadCache(tl)
  const batchMap = new Map()

  for (const node of [...pendingNodes]) {
    pendingNodes.delete(node)
    if (!node?.parentNode || isExcludedElement(node.parentElement)) continue
    const orig = origTextMap.get(node) ?? node.nodeValue ?? ''
    if (!origTextMap.has(node)) origTextMap.set(node, orig)
    const trimmed = orig.trim()
    if (!shouldTranslateText(trimmed)) continue
    if (cache.has(trimmed)) {
      applyTranslation(node, orig, cache.get(trimmed))
      continue
    }
    if (inFlight.has(tl + ':' + trimmed)) continue
    if (!batchMap.has(trimmed)) batchMap.set(trimmed, [])
    batchMap.get(trimmed).push({ node, orig })
  }

  const keys = [...batchMap.keys()]
  for (let i = 0; i < keys.length; i += BATCH_SIZE) {
    const slice = keys.slice(i, i + BATCH_SIZE)
    slice.forEach(k => inFlight.add(tl + ':' + k))
    try {
      const translatedList = await fetchBatch(slice, tl)
      if (translatedList) {
        slice.forEach((srcText, idx) => {
          const out = String(translatedList[idx] || '').trim()
          if (out) {
            cache.set(srcText, out)
            for (const { node, orig } of batchMap.get(srcText) || []) {
              applyTranslation(node, orig, out)
            }
          }
        })
        saveCache(tl, cache)
      }
    } catch {} finally {
      slice.forEach(k => inFlight.delete(tl + ':' + k))
    }
  }
}

function enqueueTree(root) {
  if (!root || !activeLang || activeLang === 'en') return
  lockBrandWordmarks()
  try {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode(node) {
        if (!node.parentElement || isExcludedElement(node.parentElement)) return NodeFilter.FILTER_REJECT
        return shouldTranslateText(origTextMap.get(node) ?? node.nodeValue) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP
      }
    })
    let n
    while ((n = walker.nextNode())) {
      pendingNodes.add(n)
    }
    if (pendingNodes.size && !flushTimer) {
      flushTimer = window.setTimeout(flushQueue, 240)
    }
  } catch {}
}

function restoreEnglish() {
  try {
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
    let n
    while ((n = walker.nextNode())) {
      if (origTextMap.has(n)) {
        n.nodeValue = origTextMap.get(n)
      }
    }
  } catch {}
}

export function setGlobalSiteLanguage(lang) {
  const next = String(lang || 'en').toLowerCase()
  const normalized = next === 'hx' ? 'hi' : (SUPPORTED_NON_EN.has(next) ? next : 'en')
  if (normalized === activeLang) return
  activeLang = normalized
  document.documentElement.lang = normalized
  document.documentElement.dir = ['ur', 'ks', 'sd', 'urd', 'kas', 'snd'].includes(normalized) ? 'rtl' : 'ltr'
  if (normalized === 'en') {
    restoreEnglish()
    return
  }
  enqueueTree(document.body)
}

export function initGlobalDomTranslator() {
  if (typeof window === 'undefined' || typeof MutationObserver === 'undefined') return
  lockBrandWordmarks()
  activeLang = detectSiteLanguage()
  document.documentElement.dir = ['ur', 'ks', 'sd', 'urd', 'kas', 'snd'].includes(activeLang) ? 'rtl' : 'ltr'

  if (!observer) {
    observer = new MutationObserver((mutations) => {
      if (activeLang === 'en') return
      for (const m of mutations) {
        if (m.type === 'childList') {
          m.addedNodes.forEach(node => {
            if (node.nodeType === 1) enqueueTree(node)
            else if (node.nodeType === 3 && node.parentElement && !isExcludedElement(node.parentElement)) {
              pendingNodes.add(node)
              if (!flushTimer) flushTimer = window.setTimeout(flushQueue, 240)
            }
          })
        }
      }
    })
    observer.observe(document.body, { childList: true, subtree: true })
  }

  if (activeLang !== 'en') {
    window.setTimeout(() => enqueueTree(document.body), 450)
  }

  // Re-evaluate whenever SPA route or localStorage language changes
  window.addEventListener('nt-language-changed', (ev) => {
    setGlobalSiteLanguage(ev?.detail?.lang || detectSiteLanguage())
  })
  window.addEventListener('popstate', () => setGlobalSiteLanguage(detectSiteLanguage()))
  window.addEventListener('storage', (ev) => {
    if (ev.key === 'nt_lang') setGlobalSiteLanguage(detectSiteLanguage())
  })
}
"""

WEB_READER_SUITE_JSX = r"""import React, { useEffect, useState } from 'react'

function readStreak() {
  try {
    const raw = JSON.parse(localStorage.getItem('nt_streak_v1') || '{}')
    const today = new Date().toISOString().slice(0, 10)
    const yest = new Date(Date.now() - 86400000).toISOString().slice(0, 10)
    if (raw.lastDay === today) return { days: raw.days || 1, todayCount: raw.todayCount || 1 }
    if (raw.lastDay === yest) return { days: raw.days || 1, todayCount: 0 }
    return { days: 0, todayCount: 0 }
  } catch {
    return { days: 0, todayCount: 0 }
  }
}

function recordArticleVisit() {
  try {
    const today = new Date().toISOString().slice(0, 10)
    const yest = new Date(Date.now() - 86400000).toISOString().slice(0, 10)
    const raw = JSON.parse(localStorage.getItem('nt_streak_v1') || '{}')
    const days = raw.lastDay === today ? (raw.days || 1) : (raw.lastDay === yest ? (raw.days || 0) + 1 : 1)
    const todayCount = raw.lastDay === today ? (raw.todayCount || 0) + 1 : 1
    const next = { lastDay: today, days, todayCount }
    localStorage.setItem('nt_streak_v1', JSON.stringify(next))
    return next
  } catch {
    return { days: 1, todayCount: 1 }
  }
}

function renderAndDownloadQuoteCard(title, quote) {
  const size = 1080
  const canvas = document.createElement('canvas')
  canvas.width = size
  canvas.height = size
  const ctx = canvas.getContext('2d')
  if (!ctx) return

  const bg = ctx.createLinearGradient(0, 0, size, size)
  bg.addColorStop(0, '#0A1020')
  bg.addColorStop(0.5, '#060911')
  bg.addColorStop(1, '#0D1528')
  ctx.fillStyle = bg
  ctx.fillRect(0, 0, size, size)

  const stripe = ctx.createLinearGradient(0, 0, size, 0)
  stripe.addColorStop(0, '#1769E0')
  stripe.addColorStop(0.6, '#104FAF')
  stripe.addColorStop(1, '#DC2626')
  ctx.fillStyle = stripe
  ctx.fillRect(0, 0, size, 16)

  ctx.font = 'bold 54px system-ui, -apple-system, sans-serif'
  ctx.fillStyle = '#FFFFFF'
  ctx.fillText('News', 84, 126)
  const w = ctx.measureText('News').width
  ctx.fillStyle = '#84B8FF'
  ctx.fillText('Tally', 84 + w, 126)

  ctx.font = 'bold 140px Georgia, serif'
  ctx.fillStyle = '#1769E0'
  ctx.fillText('“', 72, 320)

  ctx.fillStyle = '#FFFFFF'
  ctx.font = 'bold 48px Georgia, serif'
  const words = String(quote || title || '').trim().slice(0, 260).split(/\s+/)
  let line = ''
  let y = 390
  for (const word of words) {
    const test = line ? line + ' ' + word : word
    if (ctx.measureText(test).width > size - 168 && line) {
      ctx.fillText(line, 84, y)
      line = word
      y += 66
      if (y > 830) break
    } else {
      line = test
    }
  }
  if (line && y <= 830) ctx.fillText(line, 84, y)

  ctx.strokeStyle = 'rgba(255,255,255,0.2)'
  ctx.lineWidth = 2
  ctx.beginPath()
  ctx.moveTo(84, 905)
  ctx.lineTo(size - 84, 905)
  ctx.stroke()

  ctx.font = '600 28px system-ui, sans-serif'
  ctx.fillStyle = '#B8C5DC'
  ctx.fillText('NewsTally Desk', 84, 960)
  ctx.fillStyle = '#84B8FF'
  ctx.fillText('newstally.in', 84, 1002)

  canvas.toBlob(async (blob) => {
    if (!blob) return
    const file = new File([blob], 'newstally-quote.png', { type: 'image/png' })
    if (navigator.canShare?.({ files: [file] })) {
      try { await navigator.share({ files: [file], title: title || 'NewsTally Quote' }); return } catch {}
    }
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'newstally-quote.png'
    a.click()
    window.setTimeout(() => URL.revokeObjectURL(url), 4000)
  }, 'image/png')
}

export default function WebReaderSuite() {
  const [isArticle, setIsArticle] = useState(false)
  const [focus, setFocus] = useState(false)
  const [speaking, setSpeaking] = useState(false)
  const [rate, setRate] = useState(1.0)
  const [streak, setStreak] = useState(readStreak)
  const [quoteOpen, setQuoteOpen] = useState(false)
  const [quoteText, setQuoteText] = useState('')
  const [activeTitle, setActiveTitle] = useState('')

  useEffect(() => {
    const check = () => {
      const p = window.location.pathname
      const onArt = /\/(?:news|live-news)\/[^/]+/.test(p)
      setIsArticle(onArt)
      if (onArt) setStreak(recordArticleVisit())
      else {
        setFocus(false)
        document.documentElement.removeAttribute('data-nt-focus')
      }
    }
    check()
    const t = window.setInterval(check, 1200)
    window.addEventListener('popstate', check)
    return () => {
      window.clearInterval(t)
      window.removeEventListener('popstate', check)
      try { window.speechSynthesis?.cancel() } catch {}
    }
  }, [])

  const toggleFocus = () => {
    const next = !focus
    setFocus(next)
    if (next) document.documentElement.setAttribute('data-nt-focus', 'true')
    else document.documentElement.removeAttribute('data-nt-focus')
  }

  const toggleSpeak = () => {
    if (!('speechSynthesis' in window)) return
    if (speaking) {
      window.speechSynthesis.cancel()
      setSpeaking(false)
      return
    }
    const h1 = document.querySelector('main h1, article h1, h1')?.textContent?.trim() || document.title
    const articleEl = document.querySelector('article, main')
    const bodyText = articleEl?.innerText?.replace(/\s+/g, ' ').trim().slice(0, 3500) || h1
    const hasDeva = /[\u0900-\u097F]/.test(bodyText)
    const utt = new SpeechSynthesisUtterance(bodyText)
    utt.lang = hasDeva ? 'hi-IN' : 'en-IN'
    utt.rate = rate
    utt.onend = () => setSpeaking(false)
    utt.onerror = () => setSpeaking(false)
    window.speechSynthesis.cancel()
    setActiveTitle(h1)
    setSpeaking(true)
    window.speechSynthesis.speak(utt)
  }

  const cycleRate = () => {
    const options = [0.9, 1.0, 1.25, 1.5]
    const next = options[(options.indexOf(rate) + 1) % options.length]
    setRate(next)
  }

  const openQuote = () => {
    const sel = String(window.getSelection?.() || '').trim()
    const h1 = document.querySelector('main h1, article h1, h1')?.textContent?.trim() || document.title
    setActiveTitle(h1)
    setQuoteText((sel || h1).slice(0, 260))
    setQuoteOpen(true)
  }

  if (!isArticle && !speaking) return null

  return (
    <>
      <div className="ntm-reader-dock notranslate" translate="no" aria-label="Reader tools">
        {speaking ? (
          <>
            <span className="ntm-dock-title">{activeTitle.slice(0, 28)}</span>
            <button type="button" onClick={cycleRate}>{rate}x</button>
            <button type="button" onClick={toggleSpeak}>Stop</button>
          </>
        ) : (
          <>
            <button type="button" onClick={toggleSpeak} title="Listen to article">Listen</button>
            <button type="button" onClick={openQuote} title="Share Quote Card PNG">Quote</button>
            <button type="button" onClick={toggleFocus} title="Toggle Focus Mode">{focus ? 'Exit Focus' : 'Focus'}</button>
            {streak.days > 0 && <span className="ntm-dock-streak">{streak.days}d</span>}
          </>
        )}
      </div>
      {quoteOpen && (
        <div className="ntm-quote-backdrop" onClick={() => setQuoteOpen(false)}>
          <div className="ntm-quote-modal" onClick={e => e.stopPropagation()}>
            <h4>Share Branded Quote Card</h4>
            <textarea rows={4} maxLength={280} value={quoteText} onChange={e => setQuoteText(e.target.value)} />
            <div className="ntm-quote-actions">
              <button type="button" onClick={() => setQuoteOpen(false)}>Cancel</button>
              <button type="button" className="primary" onClick={() => { renderAndDownloadQuoteCard(activeTitle, quoteText); setQuoteOpen(false) }}>Download / Share PNG</button>
            </div>
          </div>
        </div>
      )}
    </>
  )
}
"""

READER_SUITE_CSS = """
/* === NewsTally Web v4.1: Reader Dock, Focus Mode, Brand Lock & Quote Card === */
.nt-brand-wordmark { unicode-bidi: isolate; }
.ntm-reader-dock {
  position: fixed;
  right: 16px;
  bottom: 84px;
  z-index: 950;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 8px;
  border-radius: 999px;
  background: rgba(12, 16, 26, 0.88);
  backdrop-filter: blur(14px);
  border: 1px solid rgba(255, 255, 255, 0.14);
  box-shadow: 0 10px 28px rgba(0, 0, 0, 0.28);
  color: #fff;
  font-size: 12px;
  font-weight: 700;
}
.ntm-reader-dock button {
  appearance: none;
  border: 0;
  border-radius: 999px;
  padding: 6px 11px;
  background: rgba(255, 255, 255, 0.12);
  color: #fff;
  font: inherit;
  cursor: pointer;
}
.ntm-reader-dock button:hover { background: #1769E0; }
.ntm-dock-streak { padding: 4px 8px; border-radius: 999px; background: rgba(23,105,224,0.28); color: #84B8FF; font-size: 11px; }
.ntm-dock-title { max-width: 140px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; padding: 0 6px; }
html[data-nt-focus="true"] header,
html[data-nt-focus="true"] nav,
html[data-nt-focus="true"] footer,
html[data-nt-focus="true"] aside { display: none !important; }
html[data-nt-focus="true"] main { max-width: 720px !important; margin: 0 auto !important; padding-top: 24px !important; }
.ntm-quote-backdrop {
  position: fixed; inset: 0; z-index: 1200;
  display: flex; align-items: center; justify-content: center;
  background: rgba(0, 0, 0, 0.65); padding: 16px;
}
.ntm-quote-modal {
  width: min(440px, 100%); background: #0D1117; color: #fff;
  border: 1px solid rgba(255,255,255,0.14); border-radius: 18px; padding: 18px;
}
.ntm-quote-modal h4 { margin: 0 0 10px; font-size: 16px; }
.ntm-quote-modal textarea {
  width: 100%; box-sizing: border-box; border-radius: 12px; padding: 10px;
  background: #161B22; color: #fff; border: 1px solid rgba(255,255,255,0.16);
  font: inherit;
}
.ntm-quote-actions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 12px; }
.ntm-quote-actions button { border: 0; border-radius: 10px; padding: 8px 14px; font-weight: 700; cursor: pointer; background: rgba(255,255,255,0.1); color: #fff; }
.ntm-quote-actions button.primary { background: #1769E0; color: #fff; }
"""


def patch_index_html(root: pathlib.Path) -> None:
    p = root / "index.html"
    src = p.read_text(encoding="utf-8")
    # Merge the 2 duplicate Google Fonts blocks into 1 single fast request + preconnect translate.googleapis.com
    old_block_1 = (
        '  <!-- ═══ Fonts ═══ -->\n'
        '  <link rel="preconnect" href="https://fonts.googleapis.com"/>\n'
        '  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin/>\n'
        '  <link rel="preload" as="style" href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,340..760;1,9..144,420..600&family=Manrope:wght@400;500;600;700;800&display=optional"/>\n'
        '  <link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,340..760;1,9..144,420..600&family=Manrope:wght@400;500;600;700;800&display=optional" rel="stylesheet" media="print" onload="this.media=\'all\'"/>\n'
        '  <noscript><link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,340..760;1,9..144,420..600&family=Manrope:wght@400;500;600;700;800&display=optional" rel="stylesheet"/></noscript>'
    )
    old_block_2 = (
        '  <!-- ntm3-platform-fonts: NTM UI 3.1 (default #5 Sharp Grotesk) -->\n'
        '  <link rel="preconnect" href="https://fonts.googleapis.com"/>\n'
        '  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin/>\n'
        '  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&family=Lora:wght@600;700&family=Newsreader:opsz,wght@6..72,600;6..72,700;6..72,800&family=Plus+Jakarta+Sans:wght@600;700;800&family=Space+Grotesk:wght@500;600;700&display=swap"/>'
    )
    merged = (
        '  <!-- ═══ Merged Fonts (single non-blocking request for max LCP speed) ═══ -->\n'
        '  <link rel="preconnect" href="https://fonts.googleapis.com"/>\n'
        '  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin/>\n'
        '  <link rel="preconnect" href="https://translate.googleapis.com" crossorigin/>\n'
        '  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500..700&family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&family=Lora:wght@600;700&family=Manrope:wght@500;600;700;800&family=Newsreader:opsz,wght@6..72,600..800&family=Plus+Jakarta+Sans:wght@600;700;800&family=Space+Grotesk:wght@500;600;700&display=swap" media="print" onload="this.media=\'all\'"/>\n'
        '  <noscript><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Space+Grotesk:wght@500;600;700&display=swap"/></noscript>'
    )
    if old_block_1 in src and old_block_2 in src:
        src = src.replace(old_block_1, merged, 1).replace(old_block_2, "", 1)
        p.write_text(src, encoding="utf-8")
        print("[web-v41] merged duplicate Google Fonts in index.html")
    else:
        print("[web-v41] index.html fonts block already merged or differed; skipping")


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: apply_web_v41.py <newstallyv1_dir>", file=sys.stderr)
        return 2
    root = pathlib.Path(sys.argv[1]).resolve()

    (root / "src/lib/globalDomTranslator.js").write_text(GLOBAL_DOM_TRANSLATOR_JS, encoding="utf-8")
    (root / "src/components/WebReaderSuite.jsx").write_text(WEB_READER_SUITE_JSX, encoding="utf-8")
    print("[web-v41] wrote globalDomTranslator.js & WebReaderSuite.jsx")

    patch_index_html(root)

    # Append Web v4.1 CSS to src/ntm-ui3-global.css
    css_path = root / "src/ntm-ui3-global.css"
    css = css_path.read_text(encoding="utf-8") if css_path.exists() else ""
    if "ntm-reader-dock" not in css:
        css_path.write_text(css + "\n" + READER_SUITE_CSS, encoding="utf-8")
        print("[web-v41] appended Web v4.1 CSS")

    # Wire both cleanly into src/main.jsx
    main_path = root / "src/main.jsx"
    m = main_path.read_text(encoding="utf-8")
    if "initGlobalDomTranslator" not in m:
        m = m.replace(
            "import AppErrorBoundary from './components/AppErrorBoundary.jsx'\n",
            "import AppErrorBoundary from './components/AppErrorBoundary.jsx'\nimport WebReaderSuite from './components/WebReaderSuite.jsx'\nimport { initGlobalDomTranslator } from './lib/globalDomTranslator.js'\n",
            1,
        )
        m = m.replace(
            "            <App />\n",
            "            <App />\n            {getSubdomainMode() === 'main' && <WebReaderSuite />}\n",
            1,
        )
        m = m.replace(
            "initNewsTallyWidgetDeepLinks()\n",
            "initNewsTallyWidgetDeepLinks()\nif (getSubdomainMode() === 'main') { window.addEventListener('load', () => initGlobalDomTranslator(), { once: true }) }\n",
            1,
        )
        main_path.write_text(m, encoding="utf-8")
        print("[web-v41] wired WebReaderSuite & globalDomTranslator into src/main.jsx")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
