const FIREBASE_PROJECT_ID = 'newstallyin';
const FIREBASE_ISSUER = 'https://securetoken.google.com/' + FIREBASE_PROJECT_ID;
const FIREBASE_JWKS_URL = 'https://www.googleapis.com/service_accounts/v1/jwk/securetoken@system.gserviceaccount.com';
const MAX_EVENTS = 10;
const CANDIDATE_LIMIT = 220;
const EVENT_RETENTION_MS = 14 * 24 * 60 * 60 * 1000;
const STOP_WORDS = new Set(('about after again also among and any are because been before being both but can could did does doing down each few for from had has have having here how into its itself just more most news latest update says said report reports india indian world today live the a an is in on to of as at by it we us do its new their his her no per via may might has have be if pm am day days year years according officials sources').split(/\s+/));

let jwksCache = null;
let jwksCacheUntil = 0;

function responseJson(data, status = 200, headers = {}) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      'content-type': 'application/json; charset=utf-8',
      'cache-control': 'no-store',
      'access-control-allow-origin': '*',
      'access-control-allow-methods': 'GET, POST, OPTIONS',
      'access-control-allow-headers': 'Content-Type, Accept, Authorization',
      ...headers,
    },
  });
}

function safeJson(raw) {
  try { return JSON.parse(raw); } catch { return null; }
}

function boundedInteger(raw, fallback, max) {
  const n = Number.parseInt(String(raw || ''), 10);
  return Number.isFinite(n) && n >= 0 ? Math.min(n, max) : fallback;
}

function base64UrlBytes(value) {
  const normalized = String(value).replace(/-/g, '+').replace(/_/g, '/');
  const padded = normalized + '='.repeat((4 - normalized.length % 4) % 4);
  const binary = atob(padded);
  const out = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) out[i] = binary.charCodeAt(i);
  return out;
}

async function loadFirebaseJwks(force = false) {
  const now = Date.now();
  if (!force && jwksCache && jwksCacheUntil > now) return jwksCache;
  const response = await fetch(FIREBASE_JWKS_URL, { cf: { cacheTtl: 3600, cacheEverything: true } });
  if (!response.ok) throw new Error('Firebase signing keys are temporarily unavailable.');
  const payload = await response.json();
  if (!Array.isArray(payload.keys)) throw new Error('Firebase signing keys response was invalid.');
  jwksCache = payload.keys;
  jwksCacheUntil = now + 55 * 60 * 1000;
  return jwksCache;
}

async function verifyFirebaseUser(request) {
  const authorization = request.headers.get('authorization') || '';
  const match = authorization.match(/^Bearer\s+(.+)$/i);
  if (!match) return null;
  const token = match[1].trim();
  if (!token || token.length > 8192) return null;
  const parts = token.split('.');
  if (parts.length !== 3) return null;

  let header;
  let claims;
  try {
    header = JSON.parse(new TextDecoder().decode(base64UrlBytes(parts[0])));
    claims = JSON.parse(new TextDecoder().decode(base64UrlBytes(parts[1])));
  } catch {
    return null;
  }
  if (header.alg !== 'RS256' || !header.kid) return null;

  let keys = await loadFirebaseJwks();
  let jwk = keys.find((key) => key.kid === header.kid);
  if (!jwk) {
    keys = await loadFirebaseJwks(true);
    jwk = keys.find((key) => key.kid === header.kid);
  }
  if (!jwk) return null;

  const publicKey = await crypto.subtle.importKey(
    'jwk',
    jwk,
    { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' },
    false,
    ['verify'],
  );
  const signature = base64UrlBytes(parts[2]);
  const signedData = new TextEncoder().encode(parts[0] + '.' + parts[1]);
  const validSignature = await crypto.subtle.verify(
    { name: 'RSASSA-PKCS1-v1_5' },
    publicKey,
    signature,
    signedData,
  );
  if (!validSignature) return null;

  const nowSeconds = Math.floor(Date.now() / 1000);
  if (
    claims.aud !== FIREBASE_PROJECT_ID ||
    claims.iss !== FIREBASE_ISSUER ||
    typeof claims.sub !== 'string' ||
    claims.sub.length < 1 ||
    claims.sub.length > 128 ||
    !Number.isFinite(Number(claims.exp)) ||
    Number(claims.exp) <= nowSeconds ||
    !Number.isFinite(Number(claims.iat)) ||
    Number(claims.iat) > nowSeconds + 300
  ) return null;

  return claims.sub;
}

function normalizeTopics(row) {
  const values = [];
  for (const raw of [row.hashtags, row.seo_keywords]) {
    if (!raw) continue;
    const parsed = safeJson(raw);
    if (Array.isArray(parsed)) values.push(...parsed);
    else if (typeof parsed === 'string') values.push(...parsed.split(/[,|;]/));
    else if (typeof raw === 'string') values.push(...raw.split(/[,|;]/));
  }
  const titleWords = String(row.title || '').toLowerCase().match(/[\p{L}\p{N}]{4,}/gu) || [];
  values.push(...titleWords);
  return [...new Set(values.map((value) => String(value).toLowerCase().trim())
    .filter((value) => value.length >= 3 && value.length <= 48 && !STOP_WORDS.has(value))
    .slice(0, 8))];
}

function normalizeEntities(row) {
  const values = [];
  for (const raw of [row.hashtags, row.seo_keywords]) {
    const parsed = safeJson(raw);
    if (Array.isArray(parsed)) values.push(...parsed);
    else if (typeof parsed === 'string') values.push(...parsed.split(/[,|;]/));
  }
  return [...new Set(values.map((value) => String(value).replace(/^#/, '').trim())
    .filter((value) => value.length >= 3 && value.length <= 64)
    .filter((value) => /[A-Z]/.test(value) && (/[A-Z]{2,}/.test(value) || /[a-z][A-Z]/.test(value) || /[0-9]/.test(value)))
    .map((value) => value.toLowerCase()))].slice(0, 10);
}

function eventWeight(type, durationMs) {
  switch (type) {
    case 'ARTICLE_IMPRESSION': return 0.12;
    case 'ARTICLE_OPEN': return 0.9;
    case 'ARTICLE_READ': return 2.0;
    case 'ARTICLE_SHARE': return 3.0;
    case 'ARTICLE_BOOKMARK': return 3.2;
    case 'ARTICLE_NOT_INTERESTED': return -3.5;
    case 'SHORT_IMPRESSION': return 0.12;
    case 'SHORT_VIEW': return durationMs < 1000 ? 0 : Math.min(1.8, 0.35 + durationMs / 12000);
    case 'SHORT_SWIPE': return durationMs < 1200 ? -0.12 : durationMs > 5000 ? 0.12 : 0;
    case 'SHORT_OPEN_ARTICLE': return 1.7;
    case 'SHORT_SHARE': return 3.0;
    case 'SHORT_BOOKMARK': return 3.2;
    case 'SHORT_NOT_INTERESTED': return -3.5;
    default: return null;
  }
}

function validEventForSurface(surface, type) {
  if (surface === 'FOR_YOU') return [
    'ARTICLE_IMPRESSION', 'ARTICLE_OPEN', 'ARTICLE_READ', 'ARTICLE_SHARE',
    'ARTICLE_BOOKMARK', 'ARTICLE_NOT_INTERESTED',
  ].includes(type);
  if (surface === 'NTQUICK') return [
    'SHORT_IMPRESSION', 'SHORT_VIEW', 'SHORT_SWIPE', 'SHORT_OPEN_ARTICLE',
    'SHORT_SHARE', 'SHORT_BOOKMARK', 'SHORT_NOT_INTERESTED',
  ].includes(type);
  return false;
}

function articleIdForRow(row) {
  return row.collection === 'ddnews' ? 'dd_' + row.fid : row.fid;
}

function articleJson(row, rank, reason, score) {
  return {
    id: articleIdForRow(row),
    _collection: row.collection !== 'news' ? row.collection : undefined,
    _isAuthor: row.collection === 'author_posts' ? true : undefined,
    _isDDNews: row.collection === 'ddnews' ? true : undefined,
    title: row.title,
    description: row.description,
    summary: row.summary,
    whyItMatters: row.why_it_matters || undefined,
    image: row.image,
    category: row.category || 'News',
    source: 'NewsTally Desk',
    author: 'NewsTally Desk',
    url: row.url,
    publishedAt: row.published_at || row.saved_at,
    updatedAt: row.updated_at || row.saved_at,
    isBreaking: Number(row.is_breaking) === 1 &&
      (!Number(row.breaking_until_ms) || Number(row.breaking_until_ms) > Date.now()),
    trendingPriority: Number(row.trending_priority || 0),
    state: row.state || '',
    stateName: row.state_name || '',
    hashtags: row.hashtags ? safeJson(row.hashtags) || row.hashtags : [],
    seoKeywords: row.seo_keywords ? safeJson(row.seo_keywords) || row.seo_keywords : [],
    recommendationRank: rank,
    recommendationReason: reason,
    recommendationScore: Math.round(score * 100) / 100,
  };
}

function freshnessScore(row, now) {
  const published = Number(row.published_at_ms || row.updated_at_ms || row.saved_at_ms || 0);
  if (!published || published > now + 5 * 60 * 1000) return 35;
  const ageHours = Math.max(0, now - published) / 3600000;
  return Math.max(0, Math.min(100, 100 * Math.exp(-ageHours / 72)));
}

function importanceScore(row, now) {
  const breaking = Number(row.is_breaking) === 1 &&
    (!Number(row.breaking_until_ms) || Number(row.breaking_until_ms) > now);
  if (breaking) return 100;
  const trending = Math.max(0, Number(row.trending_priority || 0));
  return Math.max(0, Math.min(100, trending * 12));
}

function topicMatches(row, topicScores) {
  const tokens = normalizeTopics(row);
  let total = 0;
  let matches = 0;
  for (const token of tokens) {
    const score = topicScores.get(token);
    if (score !== undefined) {
      total += score;
      matches++;
    }
  }
  return matches ? total / matches : 50;
}

function chooseReason(row, interest, importance, surface) {
  if (Number(row.is_breaking) === 1 && (!Number(row.breaking_until_ms) || Number(row.breaking_until_ms) > Date.now())) return 'Important breaking update';
  if (importance >= 72) return 'Trending NewsTally update';
  if (interest >= 68) return surface === 'NTQUICK' ? 'Based on your NTquick interests' : 'Based on your reading interests';
  return 'Fresh NewsTally update';
}

function titleTokens(value) {
  return new Set(String(value || '').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').split(/\s+/)
    .filter((word) => word.length >= 3 && !STOP_WORDS.has(word)));
}

function similarDevelopingStory(left, right) {
  if (String(left.category || '').toLowerCase() !== String(right.category || '').toLowerCase()) return false;
  const aTime = Number(left.published_at_ms || left.saved_at_ms || 0);
  const bTime = Number(right.published_at_ms || right.saved_at_ms || 0);
  if (!aTime || !bTime || Math.abs(aTime - bTime) > 72 * 60 * 60 * 1000) return false;
  const a = titleTokens(left.title), b = titleTokens(right.title);
  if (a.size < 4 || b.size < 4) return false;
  let intersection = 0;
  for (const token of a) if (b.has(token)) intersection++;
  const union = a.size + b.size - intersection;
  return union > 0 && intersection / union >= 0.82;
}

export function rankCandidates(rows, interestRows, blockedIds, surface, now) {
  const categoryScores = new Map(), topicScores = new Map(), entityScores = new Map();
  for (const item of interestRows) {
    const key = String(item.interest_key || '').toLowerCase();
    const rawScore = Math.max(0, Math.min(100, Number(item.score ?? 50)));
    const explicit = Number(item.is_explicit || 0) === 1;
    const lastEvent = Number(item.last_event_ms || 0);
    const ageDays = lastEvent > 0 ? Math.max(0, now - lastEvent) / 86400000 : 0;
    const score = explicit ? rawScore : 50 + (rawScore - 50) * Math.max(0.35, Math.exp(-ageDays / 45));
    if (item.interest_type === 'category') categoryScores.set(key, score);
    else if (item.interest_type === 'topic') topicScores.set(key, score);
    else if (item.interest_type === 'entity') entityScores.set(key, score);
  }
  const candidates = [], seenContent = new Set(), seenTitles = new Set(), acceptedRows = [];
  for (const row of rows) {
    if (!row || !row.fid || !String(row.title || '').trim()) continue;
    const id = articleIdForRow(row);
    if (blockedIds.has(id) || seenContent.has(id)) continue;
    const title = String(row.title).toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
    if (title && seenTitles.has(title)) continue;
    if (acceptedRows.some((previous) => similarDevelopingStory(previous, row))) continue;
    seenContent.add(id);
    if (title) seenTitles.add(title);
    acceptedRows.push(row);

    const category = String(row.category || '').toLowerCase();
    const categoryScore = categoryScores.get(category) ?? 50;
    const topicValues = normalizeTopics(row).map((key) => topicScores.get(key)).filter((value) => value !== undefined);
    const topicScore = topicValues.length ? topicValues.reduce((sum, value) => sum + value, 0) / topicValues.length : 50;
    const entityValues = normalizeEntities(row).map((key) => entityScores.get(key)).filter((value) => value !== undefined);
    const entityScore = entityValues.length ? entityValues.reduce((sum, value) => sum + value, 0) / entityValues.length : 50;
    const interest = Math.max(0, Math.min(100, categoryScore * 0.45 + topicScore * 0.35 + entityScore * 0.20));
    const importance = importanceScore(row, now);
    const freshness = freshnessScore(row, now);
    const quality = (String(row.summary || row.description || '').trim() ? 60 : 20) +
      (String(row.image || '').trim() ? 20 : 0) +
      (String(row.why_it_matters || '').trim() ? 10 : 0) +
      (String(row.url || '').startsWith('https://newstally.in/') ? 10 : 0);
    const shortLength = String(row.summary || row.description || '').trim().length;
    const predictedConsumption = Math.max(0, Math.min(100,
      30 + interest * 0.35 + Math.min(30, shortLength / 12) +
      (String(row.image || '').trim() ? 10 : 0) + (Number(row.is_breaking) === 1 ? 15 : 0)
    ));
    const engagement = Math.max(20, Math.min(100, Number(row.trending_priority || 0) * 15));
    const score = surface === 'NTQUICK'
      ? interest * 0.30 + predictedConsumption * 0.25 + freshness * 0.20 + importance * 0.15 + 50 * 0.10
      : interest * 0.30 + importance * 0.25 + freshness * 0.20 + Math.min(100, quality) * 0.10 + engagement * 0.10 + 50 * 0.05;
    candidates.push({ row, id, score, interest, importance, category });
  }

  const selected = [], remaining = candidates.slice();
  while (remaining.length) {
    remaining.sort((a, b) => b.score - a.score || Number(b.row.saved_at_ms || 0) - Number(a.row.saved_at_ms || 0));
    const lastTwo = selected.slice(-2), lastFive = selected.slice(-5);
    const eligible = remaining.filter((item) =>
      !(lastTwo.length === 2 && lastTwo.every((x) => x.category === item.category)) &&
      lastFive.filter((x) => x.category === item.category).length < 3
    );
    const pool = eligible.length ? eligible : remaining;
    pool.sort((a, b) => {
      const aCount = selected.filter((x) => x.category === a.category).length;
      const bCount = selected.filter((x) => x.category === b.category).length;
      return (b.score - bCount * 4) - (a.score - aCount * 4) ||
        Number(b.row.saved_at_ms || 0) - Number(a.row.saved_at_ms || 0);
    });
    const chosen = pool[0];
    selected.push(chosen);
    remaining.splice(remaining.indexOf(chosen), 1);
  }
  return selected.map((item, index) => ({
    item: articleJson(item.row, index, chooseReason(item.row, item.interest, item.importance, surface), item.score),
    score: item.score,
  }));
}
async function loadCandidatePool(env, now) {
  const edgeKey = new Request('https://recommendation-data.newstally.internal/candidates/v2', { method: 'GET' });
  const edge = caches.default;
  const edgeHit = await edge.match(edgeKey);
  if (edgeHit) return edgeHit.json();

  const kvKey = 'nt:recommendation:candidates:v2';
  let rows = null;
  if (env.TRENDING_CACHE) {
    try {
      const cached = await env.TRENDING_CACHE.get(kvKey, { type: 'json' });
      if (Array.isArray(cached)) rows = cached;
    } catch (error) {
      console.warn('[newstally-api] recommendation KV read failed', error?.message || 'unknown error');
    }
  }
  if (!rows) {
    const since = now - 30 * 24 * 60 * 60 * 1000;
    const categorySeeds = [
      'National', 'World', 'Business', 'Technology', 'Sports', 'Cricket',
      'Politics', 'Entertainment', 'Health', 'Education', 'Science', 'General',
    ];
    const statements = categorySeeds.map((category) => env.DB.prepare(
      'SELECT * FROM articles INDEXED BY idx_articles_category_feed_cursor ' +
      'WHERE LOWER(category) = LOWER(?) AND saved_at_ms >= ? AND title IS NOT NULL AND TRIM(title) <> ? ' +
      'ORDER BY saved_at_ms DESC, collection ASC, fid ASC LIMIT 10'
    ).bind(category, since, ''));
    statements.push(env.DB.prepare(
      'SELECT * FROM articles INDEXED BY idx_articles_saved_feed_cursor_covering ' +
      'WHERE saved_at_ms >= ? AND title IS NOT NULL AND TRIM(title) <> ? ' +
      'ORDER BY saved_at_ms DESC, collection ASC, fid ASC LIMIT 40'
    ).bind(since, ''));
    statements.push(env.DB.prepare(
      'SELECT * FROM articles INDEXED BY idx_articles_breaking_feed ' +
      'WHERE is_breaking = 1 AND (breaking_until_ms IS NULL OR breaking_until_ms > ?) ' +
      'AND title IS NOT NULL AND TRIM(title) <> ? ORDER BY saved_at_ms DESC LIMIT 20'
    ).bind(now, ''));

    const batches = await env.DB.batch(statements);
    const merged = new Map();
    for (const batch of batches) {
      for (const row of batch.results || []) {
        if (!row?.fid || !row?.collection) continue;
        merged.set(String(row.collection) + ':' + String(row.fid), row);
      }
    }
    rows = [...merged.values()]
      .sort((a, b) => Number(b.saved_at_ms || 0) - Number(a.saved_at_ms || 0))
      .slice(0, CANDIDATE_LIMIT);
    if (env.TRENDING_CACHE) {
      try { await env.TRENDING_CACHE.put(kvKey, JSON.stringify(rows), { expirationTtl: 300 }); }
      catch (error) { console.warn('[newstally-api] recommendation KV write failed', error?.message || 'unknown error'); }
    }
  }
  await edge.put(edgeKey, new Response(JSON.stringify(rows), {
    headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'public, max-age=60' },
  }));
  return rows;
}
async function handleRecommendationFeed(request, env, userId, url) {
  const surface = String(url.searchParams.get('surface') || '').toUpperCase();
  if (surface !== 'FOR_YOU' && surface !== 'NTQUICK') return responseJson({ error: 'invalid recommendation surface' }, 400);
  const limit = boundedInteger(url.searchParams.get('limit'), surface === 'NTQUICK' ? 20 : 51, 51) || 1;
  const cursorRaw = url.searchParams.get('cursor') || '';
  const offsetMatch = cursorRaw.match(/^offset:(\d+)$/);
  const offset = offsetMatch ? boundedInteger(offsetMatch[1], 0, 220) : 0;
  const now = Date.now();

  // One compact indexed row read supplies the complete learned profile. This
  // avoids a D1 interests join and a second feedback query on every page.
  const profile = await env.DB.prepare(
    'SELECT paused, profile_version, interest_profile_json, blocked_content_ids_json ' +
    'FROM nt_recommendation_state WHERE user_id = ? AND surface = ? LIMIT 1'
  ).bind(userId, surface).first();

  const profileVersion = Number(profile?.profile_version || 0);
  const cacheDigest = await crypto.subtle.digest(
    'SHA-256',
    new TextEncoder().encode(userId + ':' + surface + ':' + profileVersion),
  );
  const cacheId = Array.from(new Uint8Array(cacheDigest))
    .map((byte) => byte.toString(16).padStart(2, '0')).join('');
  const cacheKey = new Request(
    'https://recommendation-cache.newstally.internal/' +
    cacheId + '?offset=' + offset + '&limit=' + limit,
    { method: 'GET' },
  );

  const cache = caches.default;
  const cached = await cache.match(cacheKey);
  if (cached) return new Response(cached.body, {
    status: cached.status,
    headers: {
      'content-type': 'application/json; charset=utf-8',
      'cache-control': 'no-store',
      'access-control-allow-origin': '*',
      'access-control-allow-methods': 'GET, POST, OPTIONS',
      'access-control-allow-headers': 'Content-Type, Accept, Authorization',
      'x-newstally-recommendations-cache': 'HIT',
    },
  });

  const paused = Number(profile?.paused || 0) === 1;
  let interestRows = [];
  let blockedIds = new Set();
  try {
    const parsedInterests = JSON.parse(profile?.interest_profile_json || '[]');
    if (Array.isArray(parsedInterests)) interestRows = parsedInterests;
  } catch {}
  try {
    const parsedBlocked = JSON.parse(profile?.blocked_content_ids_json || '[]');
    if (Array.isArray(parsedBlocked)) blockedIds = new Set(parsedBlocked.map(String));
  } catch {}
  if (paused) interestRows = [];

  const articleRows = await loadCandidatePool(env, now);
  const ranked = rankCandidates(articleRows, interestRows, blockedIds, surface, now);
  const pageItems = ranked.slice(offset, offset + limit).map((entry) => entry.item);
  const hasMore = offset + limit < ranked.length;
  const nextCursor = hasMore ? 'offset:' + (offset + limit) : null;
  const body = {
    items: pageItems,
    articles: pageItems,
    nextCursor,
    hasMore,
    personalized: !paused && interestRows.length > 0,
    surface,
    profileVersion,
    generatedAt: new Date(now).toISOString(),
  };
  const cacheResponse = new Response(JSON.stringify(body), {
    status: 200,
    headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'public, max-age=20' },
  });
  await cache.put(cacheKey, cacheResponse);
  return responseJson(body, 200, {
    'cache-control': 'no-store',
    'x-newstally-recommendations-cache': 'MISS',
  });
}

async function refreshUserRecommendationSnapshot(env, userId, surface) {
  await env.DB.prepare(
    'UPDATE nt_recommendation_state SET ' +
    'interest_profile_json = COALESCE((' +
      'SELECT json_group_array(json_object(\'interest_type\', interest_type, \'interest_key\', interest_key, \'score\', score, \'is_explicit\', is_explicit, \'last_event_ms\', last_event_ms)) ' +
      'FROM (SELECT interest_type, interest_key, score, is_explicit, last_event_ms FROM nt_recommendation_interests ' +
      'WHERE user_id = ? AND surface = ? ORDER BY score DESC LIMIT 80)' +
    '), \'[]\'), ' +
    'blocked_content_ids_json = COALESCE((' +
      'SELECT json_group_array(content_id) FROM (' +
        'SELECT content_id FROM nt_recommendation_feedback WHERE user_id = ? AND surface = ? ' +
        'AND feedback = \'NOT_INTERESTED\' ORDER BY created_at_ms DESC LIMIT 150' +
      ')' +
    '), \'[]\') ' +
    'WHERE user_id = ? AND surface = ?'
  ).bind(userId, surface, userId, surface, userId, surface).run();
}

async function handleRecommendationEvents(request, env, userId) {
  const declaredLength = Number(request.headers.get('content-length') || 0);
  if (declaredLength > 12000) return responseJson({ error: 'payload too large' }, 413);
  const raw = await request.text();
  if (raw.length > 12000) return responseJson({ error: 'payload too large' }, 413);
  const payload = safeJson(raw);
  const events = Array.isArray(payload?.events) ? payload.events : [];
  if (!events.length || events.length > MAX_EVENTS) return responseJson({ error: 'send 1 to 10 recommendation events' }, 400);

  const valid = [];
  for (const event of events) {
    const eventId = String(event?.eventId || '').trim().slice(0, 64);
    const contentId = String(event?.contentId || '').trim().slice(0, 180);
    const surface = String(event?.surface || '').toUpperCase();
    const type = String(event?.type || '').toUpperCase();
    const durationMs = boundedInteger(event?.durationMs, 0, 600000);
    const occurredAt = boundedInteger(event?.occurredAt, Date.now(), Date.now() + 300000);
    const weight = eventWeight(type, durationMs);
    if (!/^[a-zA-Z0-9_-]{8,64}$/.test(eventId) || !contentId || !validEventForSurface(surface, type) || weight === null) continue;
    valid.push({ eventId, contentId, surface, type, durationMs, occurredAt, weight });
  }
  if (!valid.length) return responseJson({ accepted: 0, ignored: events.length }, 200);

  const contentIds = [...new Set(valid.map((event) => event.contentId.replace(/^dd_/, '')))];
  const placeholders = contentIds.map(() => '?').join(',');
  const rowsResult = await env.DB.prepare(
    'SELECT fid, collection, title, category, hashtags, seo_keywords FROM articles WHERE fid IN (' +
    placeholders + ')'
  ).bind(...contentIds).all();
  const articleById = new Map();
  for (const row of rowsResult.results || []) articleById.set(articleIdForRow(row), row);

  const accepted = [];
  for (const event of valid) {
    const article = articleById.get(event.contentId);
    if (!article) continue;
    const age = Math.max(0, Date.now() - event.occurredAt);
    const decay = Math.max(0.15, Math.exp(-age / (45 * 24 * 60 * 60 * 1000)));
    accepted.push({
      ...event,
      weight: event.weight * decay,
      category: String(article.category || '').slice(0, 80),
      topicKeys: normalizeTopics(article),
      entityKeys: normalizeEntities(article),
    });
  }
  if (!accepted.length) return responseJson({ accepted: 0, ignored: events.length }, 200);

  const values = [];
  const bindings = [];
  for (const event of accepted) {
    values.push('(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)');
    bindings.push(
      event.eventId, userId, event.surface, event.contentId, event.type,
      event.durationMs, event.category, JSON.stringify(event.topicKeys), JSON.stringify(event.entityKeys),
      event.weight, event.occurredAt, Date.now(),
    );
  }

  const statements = [
    env.DB.prepare(
      'INSERT OR IGNORE INTO nt_recommendation_events ' +
      '(event_id, user_id, surface, content_id, event_type, duration_ms, category, topic_keys, entity_keys, weight, occurred_at_ms, created_at_ms, applied) ' +
      'VALUES ' + values.join(', ')
    ).bind(...bindings),
  ];

  for (const surface of ['FOR_YOU', 'NTQUICK']) {
    if (!accepted.some((event) => event.surface === surface)) continue;
    statements.push(env.DB.prepare(
      'INSERT INTO nt_recommendation_interests ' +
      '(user_id, surface, interest_type, interest_key, score, positive_events, negative_events, last_event_ms, updated_at_ms) ' +
      'SELECT user_id, surface, \'category\', category, ' +
      'MAX(0, MIN(100, 50 + SUM(weight) * 4)), ' +
      'SUM(CASE WHEN weight > 0 THEN 1 ELSE 0 END), ' +
      'SUM(CASE WHEN weight < 0 THEN 1 ELSE 0 END), MAX(occurred_at_ms), ? ' +
      'FROM nt_recommendation_events WHERE user_id = ? AND surface = ? AND applied = 0 AND category <> ? ' +
      'GROUP BY user_id, surface, category ' +
      'ON CONFLICT(user_id, surface, interest_type, interest_key) DO UPDATE SET ' +
      'score = CASE WHEN nt_recommendation_interests.is_explicit = 1 THEN nt_recommendation_interests.score ELSE MAX(0, MIN(100, nt_recommendation_interests.score * 0.985 + excluded.score - 50)) END, ' +
      'positive_events = nt_recommendation_interests.positive_events + excluded.positive_events, ' +
      'negative_events = nt_recommendation_interests.negative_events + excluded.negative_events, ' +
      'last_event_ms = MAX(nt_recommendation_interests.last_event_ms, excluded.last_event_ms), updated_at_ms = excluded.updated_at_ms'
    ).bind(Date.now(), userId, surface, ''));

    statements.push(env.DB.prepare(
      'INSERT INTO nt_recommendation_interests ' +
      '(user_id, surface, interest_type, interest_key, score, positive_events, negative_events, last_event_ms, updated_at_ms) ' +
      'SELECT e.user_id, e.surface, \'topic\', j.value, MAX(0, MIN(100, 50 + SUM(e.weight) * 2.2)), ' +
      'SUM(CASE WHEN e.weight > 0 THEN 1 ELSE 0 END), SUM(CASE WHEN e.weight < 0 THEN 1 ELSE 0 END), ' +
      'MAX(e.occurred_at_ms), ? FROM nt_recommendation_events e, json_each(e.topic_keys) j ' +
      'WHERE e.user_id = ? AND e.surface = ? AND e.applied = 0 ' +
      'GROUP BY e.user_id, e.surface, j.value ' +
      'ON CONFLICT(user_id, surface, interest_type, interest_key) DO UPDATE SET ' +
      'score = CASE WHEN nt_recommendation_interests.is_explicit = 1 THEN nt_recommendation_interests.score ELSE MAX(0, MIN(100, nt_recommendation_interests.score * 0.985 + excluded.score - 50)) END, ' +
      'positive_events = nt_recommendation_interests.positive_events + excluded.positive_events, ' +
      'negative_events = nt_recommendation_interests.negative_events + excluded.negative_events, ' +
      'last_event_ms = MAX(nt_recommendation_interests.last_event_ms, excluded.last_event_ms), updated_at_ms = excluded.updated_at_ms'
    ).bind(Date.now(), userId, surface));

    statements.push(env.DB.prepare(
      'INSERT INTO nt_recommendation_interests ' +
      '(user_id, surface, interest_type, interest_key, score, positive_events, negative_events, last_event_ms, updated_at_ms) ' +
      'SELECT e.user_id, e.surface, \'entity\', j.value, MAX(0, MIN(100, 50 + SUM(e.weight) * 1.8)), ' +
      'SUM(CASE WHEN e.weight > 0 THEN 1 ELSE 0 END), SUM(CASE WHEN e.weight < 0 THEN 1 ELSE 0 END), ' +
      'MAX(e.occurred_at_ms), ? FROM nt_recommendation_events e, json_each(e.entity_keys) j ' +
      'WHERE e.user_id = ? AND e.surface = ? AND e.applied = 0 ' +
      'GROUP BY e.user_id, e.surface, j.value ' +
      'ON CONFLICT(user_id, surface, interest_type, interest_key) DO UPDATE SET ' +
      'score = CASE WHEN nt_recommendation_interests.is_explicit = 1 THEN nt_recommendation_interests.score ' +
      'ELSE MAX(0, MIN(100, nt_recommendation_interests.score * 0.985 + excluded.score - 50)) END, ' +
      'positive_events = nt_recommendation_interests.positive_events + excluded.positive_events, ' +
      'negative_events = nt_recommendation_interests.negative_events + excluded.negative_events, ' +
      'last_event_ms = MAX(nt_recommendation_interests.last_event_ms, excluded.last_event_ms), updated_at_ms = excluded.updated_at_ms'
    ).bind(Date.now(), userId, surface));

    statements.push(env.DB.prepare(
      'INSERT INTO nt_recommendation_feedback (user_id, surface, content_id, feedback, created_at_ms) ' +
      'SELECT user_id, surface, content_id, \'NOT_INTERESTED\', MAX(created_at_ms) ' +
      'FROM nt_recommendation_events WHERE user_id = ? AND surface = ? AND applied = 0 ' +
      'AND event_type = ? GROUP BY user_id, surface, content_id ' +
      'ON CONFLICT(user_id, surface, content_id) DO UPDATE SET feedback = excluded.feedback, created_at_ms = excluded.created_at_ms'
    ).bind(userId, surface, surface === 'FOR_YOU' ? 'ARTICLE_NOT_INTERESTED' : 'SHORT_NOT_INTERESTED'));
    
    statements.push(env.DB.prepare(
      'INSERT INTO nt_recommendation_state (user_id, surface, paused, profile_version, updated_at_ms) ' +
      'VALUES (?, ?, 0, 2, ?) ON CONFLICT(user_id, surface) DO UPDATE SET ' +
      'profile_version = nt_recommendation_state.profile_version + 1, updated_at_ms = excluded.updated_at_ms'
    ).bind(userId, surface, Date.now()));

    statements.push(env.DB.prepare(
      'UPDATE nt_recommendation_events SET applied = 1 WHERE user_id = ? AND surface = ? AND applied = 0'
    ).bind(userId, surface));

    statements.push(env.DB.prepare(
      'UPDATE nt_recommendation_state SET ' +
      'interest_profile_json = COALESCE((' +
        'SELECT json_group_array(json_object(\'interest_type\', interest_type, \'interest_key\', interest_key, \'score\', score)) ' +
        'FROM (SELECT interest_type, interest_key, score FROM nt_recommendation_interests ' +
        'WHERE user_id = ? AND surface = ? ORDER BY score DESC LIMIT 80)' +
      '), \'[]\'), ' +
      'blocked_content_ids_json = COALESCE((' +
        'SELECT json_group_array(content_id) FROM (' +
          'SELECT content_id FROM nt_recommendation_feedback WHERE user_id = ? AND surface = ? ' +
          'AND feedback = \'NOT_INTERESTED\' ORDER BY created_at_ms DESC LIMIT 150' +
        ')' +
      '), \'[]\') ' +
      'WHERE user_id = ? AND surface = ?'
    ).bind(userId, surface, userId, surface, userId, surface));
  }

  await env.DB.batch(statements);
  return responseJson({ accepted: accepted.length, ignored: events.length - accepted.length }, 202);
}

async function handleRecommendationPreferences(request, env, userId) {
  const raw = await request.text();
  if (raw.length > 4000) return responseJson({ error: 'payload too large' }, 413);
  const payload = safeJson(raw) || {};
  const surface = String(payload.surface || '').toUpperCase();
  const action = String(payload.action || '').toLowerCase();
  const interestType = String(payload.interestType || 'category').toLowerCase();
  const interestKey = String(payload.interestKey || '').trim().slice(0, 80);
  const contentId = String(payload.contentId || '').trim().slice(0, 180);
  const now = Date.now();
  if (surface !== 'FOR_YOU' && surface !== 'NTQUICK') return responseJson({ error: 'invalid recommendation surface' }, 400);

  if (action === 'pause' || action === 'resume') {
    await env.DB.prepare(
      'INSERT INTO nt_recommendation_state (user_id, surface, paused, profile_version, updated_at_ms) ' +
      'VALUES (?, ?, ?, 1, ?) ON CONFLICT(user_id, surface) DO UPDATE SET paused = excluded.paused, ' +
      'profile_version = nt_recommendation_state.profile_version + 1, updated_at_ms = excluded.updated_at_ms'
    ).bind(userId, surface, action === 'pause' ? 1 : 0, now).run();
  } else if (action === 'follow' || action === 'unfollow') {
    if (!interestKey || !['category', 'topic', 'entity'].includes(interestType)) return responseJson({ error: 'interest key and type are required' }, 400);
    if (action === 'follow') {
      await env.DB.prepare(
        'INSERT INTO nt_recommendation_interests (user_id, surface, interest_type, interest_key, score, positive_events, negative_events, last_event_ms, updated_at_ms, is_explicit) ' +
        'VALUES (?, ?, ?, ?, 100, 1, 0, ?, ?, 1) ON CONFLICT(user_id, surface, interest_type, interest_key) DO UPDATE SET ' +
        'score = 100, is_explicit = 1, positive_events = nt_recommendation_interests.positive_events + 1, last_event_ms = excluded.last_event_ms, updated_at_ms = excluded.updated_at_ms'
      ).bind(userId, surface, interestType, interestKey.toLowerCase(), now, now).run();
    } else {
      await env.DB.prepare(
        'DELETE FROM nt_recommendation_interests WHERE user_id = ? AND surface = ? AND interest_type = ? AND interest_key = ?'
      ).bind(userId, surface, interestType, interestKey.toLowerCase()).run();
    }
    await env.DB.prepare(
      'INSERT INTO nt_recommendation_state (user_id, surface, paused, profile_version, updated_at_ms) ' +
      'VALUES (?, ?, 0, 1, ?) ON CONFLICT(user_id, surface) DO UPDATE SET profile_version = profile_version + 1, updated_at_ms = excluded.updated_at_ms'
    ).bind(userId, surface, now).run();
    await refreshUserRecommendationSnapshot(env, userId, surface);
  } else if (action === 'mute_interest') {
    if (!interestKey || !['category', 'topic', 'entity'].includes(interestType)) return responseJson({ error: 'interest key and type are required' }, 400);
    await env.DB.prepare(
      'INSERT INTO nt_recommendation_interests (user_id, surface, interest_type, interest_key, score, positive_events, negative_events, last_event_ms, updated_at_ms, is_explicit) ' +
      'VALUES (?, ?, ?, ?, 0, 0, 1, ?, ?, 1) ON CONFLICT(user_id, surface, interest_type, interest_key) DO UPDATE SET ' +
      'score = 0, is_explicit = 1, negative_events = nt_recommendation_interests.negative_events + 1, last_event_ms = excluded.last_event_ms, updated_at_ms = excluded.updated_at_ms'
    ).bind(userId, surface, interestType, interestKey.toLowerCase(), now, now).run();
    await env.DB.prepare(
      'INSERT INTO nt_recommendation_state (user_id, surface, paused, profile_version, updated_at_ms) ' +
      'VALUES (?, ?, 0, 1, ?) ON CONFLICT(user_id, surface) DO UPDATE SET profile_version = profile_version + 1, updated_at_ms = excluded.updated_at_ms'
    ).bind(userId, surface, now).run();
    await refreshUserRecommendationSnapshot(env, userId, surface);
  } else if (action === 'not_interested') {
    if (!contentId) return responseJson({ error: 'content id is required' }, 400);
    await env.DB.prepare(
      'INSERT INTO nt_recommendation_feedback (user_id, surface, content_id, feedback, created_at_ms) VALUES (?, ?, ?, ?, ?) ' +
      'ON CONFLICT(user_id, surface, content_id) DO UPDATE SET feedback = excluded.feedback, created_at_ms = excluded.created_at_ms'
    ).bind(userId, surface, contentId, 'NOT_INTERESTED', now).run();
    await env.DB.prepare(
      'INSERT INTO nt_recommendation_state (user_id, surface, paused, profile_version, updated_at_ms) ' +
      'VALUES (?, ?, 0, 1, ?) ON CONFLICT(user_id, surface) DO UPDATE SET profile_version = profile_version + 1, updated_at_ms = excluded.updated_at_ms'
    ).bind(userId, surface, now).run();
    await refreshUserRecommendationSnapshot(env, userId, surface);

    await env.DB.prepare(
      'INSERT INTO nt_recommendation_state (user_id, surface, paused, profile_version, updated_at_ms) ' +
      'VALUES (?, ?, 0, 1, ?) ON CONFLICT(user_id, surface) DO UPDATE SET profile_version = profile_version + 1, updated_at_ms = excluded.updated_at_ms'
    ).bind(userId, surface, now).run();
    await refreshUserRecommendationSnapshot(env, userId, surface);
  } else if (action === 'reset') {
    await env.DB.batch([
      env.DB.prepare('DELETE FROM nt_recommendation_interests WHERE user_id = ? AND surface = ?').bind(userId, surface),
      env.DB.prepare('DELETE FROM nt_recommendation_feedback WHERE user_id = ? AND surface = ?').bind(userId, surface),
      env.DB.prepare('DELETE FROM nt_recommendation_events WHERE user_id = ? AND surface = ?').bind(userId, surface),
      env.DB.prepare(
        'INSERT INTO nt_recommendation_state (user_id, surface, paused, profile_version, interest_profile_json, blocked_content_ids_json, updated_at_ms) ' +
        `VALUES (?, ?, 0, 1, '[]', '[]', ?)
        ON CONFLICT(user_id, surface) DO UPDATE SET paused = 0, profile_version = profile_version + 1,
        interest_profile_json = '[]', blocked_content_ids_json = '[]', updated_at_ms = excluded.updated_at_ms`
      ).bind(userId, surface, now),
    ]);
  } else {
    return responseJson({ error: 'unsupported recommendation action' }, 400);
  }
  return responseJson({ success: true, surface, action }, 200);
}

export function isRecommendationRequest(request) {
  return new URL(request.url).pathname.startsWith('/recommendations/');
}

export function isRecommendationWrite(request) {
  const url = new URL(request.url);
  return request.method === 'POST' && (
    url.pathname === '/recommendations/events' ||
    url.pathname === '/recommendations/preferences'
  );
}

export async function handleRecommendationRequest(request, env) {
  const userId = await verifyFirebaseUser(request);
  if (!userId) return responseJson({ error: 'authentication required' }, 401);
  const url = new URL(request.url);
  if (request.method === 'GET' && url.pathname === '/recommendations/feed') {
    return handleRecommendationFeed(request, env, userId, url);
  }
  if (request.method === 'POST' && url.pathname === '/recommendations/events') {
    return handleRecommendationEvents(request, env, userId);
  }
  if (request.method === 'POST' && url.pathname === '/recommendations/preferences') {
    return handleRecommendationPreferences(request, env, userId);
  }
  return responseJson({ error: 'not found' }, 404);
}

export async function cleanupRecommendationEvents(env) {
  const cutoff = Date.now() - EVENT_RETENTION_MS;
  await env.DB.prepare(
    'DELETE FROM nt_recommendation_events WHERE event_id IN (' +
    'SELECT event_id FROM nt_recommendation_events WHERE created_at_ms < ? ORDER BY created_at_ms ASC LIMIT 500' +
    ')'
  ).bind(cutoff).run();
}
