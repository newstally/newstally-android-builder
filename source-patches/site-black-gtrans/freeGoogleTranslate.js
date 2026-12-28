// Free, unlimited client-side Google Translate utility (zero API key, zero B2/Cloudflare cost).
// Uses Google's public gtx translate endpoint with paragraph chunking and sessionStorage caching.

const LANG_MAP = {
  original: 'original',
  eng: 'en', en: 'en',
  hin: 'hi', hi: 'hi',
  ben: 'bn', bn: 'bn',
  tam: 'ta', ta: 'ta',
  tel: 'te', te: 'te',
  mar: 'mr', mr: 'mr',
  guj: 'gu', gu: 'gu',
  kan: 'kn', kn: 'kn',
  mal: 'ml', ml: 'ml',
  pan: 'pa', pa: 'pa',
  urd: 'ur', ur: 'ur',
  ori: 'or', or: 'or',
  asm: 'as', as: 'as',
  san: 'sa', sa: 'sa',
  mai: 'mai',
  nep: 'ne', ne: 'ne',
  kok: 'gom',
  snd: 'sd', 'snd-arab': 'sd', 'snd-deva': 'sd',
  doi: 'doi',
  sat: 'sat',
  brx: 'brx',
  kas: 'ks', 'kas-arab': 'ks', 'kas-deva': 'ks',
  mni: 'mni-Mtei', 'mni-beng': 'mni-Mtei', 'mni-mtei': 'mni-Mtei',
}

const memoryCache = new Map()

export function normalizeGoogleLang(code) {
  const key = String(code || '').trim().toLowerCase()
  return LANG_MAP[key] || (key.length === 2 ? key : 'hi')
}

async function translateChunk(text, targetLang, signal) {
  const trimmed = String(text || '').trim()
  if (!trimmed) return ''
  const url =
    'https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl=' +
    encodeURIComponent(targetLang) +
    '&dt=t&q=' +
    encodeURIComponent(trimmed)
  const response = await fetch(url, { signal })
  if (!response.ok) throw new Error('google_translate_http_' + response.status)
  const data = await response.json()
  if (!Array.isArray(data) || !Array.isArray(data[0])) return trimmed
  return data[0].map(part => (Array.isArray(part) && part[0] ? part[0] : '')).join('')
}

function splitIntoChunks(text, maxLen = 1600) {
  const paras = String(text || '').split(/\n{2,}/)
  const chunks = []
  let current = ''
  for (const raw of paras) {
    const p = raw.trim()
    if (!p) continue
    if (p.length > maxLen) {
      if (current) { chunks.push(current); current = '' }
      const sentences = p.match(/[^.!?।]+[.!?।]*/g) || [p]
      let buf = ''
      for (const s of sentences) {
        if ((buf + ' ' + s).length > maxLen && buf) {
          chunks.push(buf.trim())
          buf = s
        } else {
          buf = buf ? buf + ' ' + s : s
        }
      }
      if (buf.trim()) chunks.push(buf.trim())
    } else if ((current + '\n\n' + p).length > maxLen && current) {
      chunks.push(current)
      current = p
    } else {
      current = current ? current + '\n\n' + p : p
    }
  }
  if (current) chunks.push(current)
  return chunks
}

async function translateLongText(text, targetLang, signal) {
  const chunks = splitIntoChunks(text)
  if (!chunks.length) return ''
  const translated = []
  for (const chunk of chunks) {
    translated.push(await translateChunk(chunk, targetLang, signal))
  }
  return translated.join('\n\n')
}

export async function translateArticleFree({ articleId, title, summary, body, targetLanguage, signal }) {
  const tl = normalizeGoogleLang(targetLanguage)
  if (!tl || tl === 'original') return null
  const cacheKey = `nt_gt_v1_${tl}_${String(articleId || '').slice(0, 120)}`
  if (memoryCache.has(cacheKey)) return memoryCache.get(cacheKey)
  try {
    const cached = window.sessionStorage.getItem(cacheKey)
    if (cached) {
      const parsed = JSON.parse(cached)
      if (parsed?.translated_title) {
        memoryCache.set(cacheKey, parsed)
        return parsed
      }
    }
  } catch {}

  const [translated_title, translated_summary, translated_body] = await Promise.all([
    translateChunk(title || '', tl, signal),
    summary ? translateChunk(summary, tl, signal) : Promise.resolve(''),
    body ? translateLongText(body, tl, signal) : Promise.resolve(''),
  ])

  const result = {
    lang: targetLanguage,
    googleLang: tl,
    provider: 'google-free',
    translated_title,
    translated_summary,
    translated_body,
  }
  memoryCache.set(cacheKey, result)
  try {
    window.sessionStorage.setItem(cacheKey, JSON.stringify(result))
  } catch {}
  return result
}
