// NewsTally India Newsroom worker module.
// Reads metadata-only RSS feeds after explicit source/rights approval.
// Government portals and publishers stay disabled until reviewed by an admin.

const ADMIN_EMAIL = "newstallyofficial@gmail.com";
const FIREBASE_PROJECT = "newstallyin";
const MAX_NEWSROOM_FEEDS_PER_DAY = 20;
const MAX_ITEMS_PER_FEED = 5;
const MAX_ITEM_AGE_HOURS = 36;
const MAX_FEED_BYTES = 262144;
const USER_AGENT = "NewsTallyNewsroom/1.0 (+https://newstally.in/editorial-standards)";

let jwksCache = { keys: null, expiresAt: 0 };

function json(data, status, origin) {
  const headers = {
    "content-type": "application/json; charset=utf-8",
    "cache-control": "no-store",
    "x-content-type-options": "nosniff",
    "access-control-allow-origin": origin || "https://admin.newstally.in",
    "access-control-allow-methods": "GET, POST, PATCH, OPTIONS",
    "access-control-allow-headers": "content-type, authorization",
    "vary": "Origin"
  };
  return new Response(JSON.stringify(data), { status: status || 200, headers: headers });
}

function decodeBase64Url(value) {
  const input = String(value || "").replace(/-/g, "+").replace(/_/g, "/");
  const padded = input + "=".repeat((4 - input.length % 4) % 4);
  const binary = atob(padded);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i += 1) bytes[i] = binary.charCodeAt(i);
  return bytes;
}

function decodeJwtPart(value) {
  return JSON.parse(new TextDecoder().decode(decodeBase64Url(value)));
}

async function getFirebaseJwks() {
  if (jwksCache.keys && jwksCache.expiresAt > Date.now()) return jwksCache.keys;
  const response = await fetch("https://www.googleapis.com/service_accounts/v1/jwk/securetoken@system.gserviceaccount.com", {
    headers: { "accept": "application/json" },
    signal: AbortSignal.timeout(7000)
  });
  if (!response.ok) throw new Error("Firebase token verification keys are temporarily unavailable.");
  const data = await response.json();
  if (!Array.isArray(data.keys) || !data.keys.length) throw new Error("Firebase verification keys were empty.");
  jwksCache = { keys: data.keys, expiresAt: Date.now() + 45 * 60 * 1000 };
  return jwksCache.keys;
}

async function verifyNewsroomAdmin(request) {
  const authorization = request.headers.get("authorization") || "";
  const token = authorization.replace(/^Bearer\s+/i, "").trim();
  const parts = token.split(".");
  if (parts.length !== 3) throw new Error("Admin sign-in is required.");
  const header = decodeJwtPart(parts[0]);
  const claims = decodeJwtPart(parts[1]);
  if (header.alg !== "RS256" || !header.kid) throw new Error("Unsupported Firebase token signature.");
  const now = Math.floor(Date.now() / 1000);
  if (claims.aud !== FIREBASE_PROJECT ||
      claims.iss !== "https://securetoken.google.com/" + FIREBASE_PROJECT ||
      !claims.sub || claims.exp <= now || claims.iat > now + 60 ||
      claims.email_verified !== true ||
      String(claims.email || "").toLowerCase() !== ADMIN_EMAIL) {
    throw new Error("Only the verified NewsTally admin account can use this newsroom.");
  }
  const keys = await getFirebaseJwks();
  const jwk = keys.find(function (key) { return key.kid === header.kid; });
  if (!jwk) {
    jwksCache.expiresAt = 0;
    throw new Error("Firebase token signing key was not recognised. Sign in again.");
  }
  const cryptoKey = await crypto.subtle.importKey(
    "jwk",
    jwk,
    { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" },
    false,
    ["verify"]
  );
  const signature = decodeBase64Url(parts[2]);
  const signed = new TextEncoder().encode(parts[0] + "." + parts[1]);
  const valid = await crypto.subtle.verify({ name: "RSASSA-PKCS1-v1_5" }, cryptoKey, signature, signed);
  if (!valid) throw new Error("Firebase token signature is invalid.");
  return { uid: claims.sub, email: ADMIN_EMAIL };
}

function safeHttpsUrl(raw) {
  try {
    const value = new URL(String(raw || "").trim());
    if (value.protocol !== "https:" || value.username || value.password) return null;
    const host = value.hostname.toLowerCase();
    if (!host || host === "localhost" || host.endsWith(".localhost") || host.endsWith(".local") ||
        /^\d{1,3}(\.\d{1,3}){3}$/.test(host) || host.includes(":")) return null;
    value.hash = "";
    return value;
  } catch (_) {
    return null;
  }
}

function hostMatches(sourceUrl, feedUrl) {
  const sourceHost = sourceUrl.hostname.replace(/^www\./, "").toLowerCase();
  const feedHost = feedUrl.hostname.replace(/^www\./, "").toLowerCase();
  return feedHost === sourceHost || feedHost.endsWith("." + sourceHost) || sourceHost.endsWith("." + feedHost);
}

function cleanText(value, maxLength) {
  return String(value || "")
    .replace(/<!\[CDATA\[/gi, "")
    .replace(/\]\]>/g, "")
    .replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi, " ")
    .replace(/<style\b[^>]*>[\s\S]*?<\/style>/gi, " ")
    .replace(/<[^>]*>/g, " ")
    .replace(/&nbsp;/gi, " ")
    .replace(/&amp;/gi, "&")
    .replace(/&quot;/gi, '"')
    .replace(/&#39;|&apos;/gi, "'")
    .replace(/&lt;/gi, "<")
    .replace(/&gt;/gi, ">")
    .replace(/\s+/g, " ")
    .trim()
    .slice(0, maxLength || 1200);
}

function tagValue(xml, tag) {
  const safeTag = tag.replace(/[.*+?^$\{\}()|[\]\\]/g, "\\$&");
  const match = String(xml || "").match(new RegExp("<" + safeTag + "(?:\\s[^>]*)?>([\\s\\S]*?)</" + safeTag + ">", "i"));
  return match ? cleanText(match[1], 1200) : "";
}

function parseFeed(xml, baseUrl) {
  const result = [];
  const blocks = String(xml || "").match(/<item\b[^>]*>[\s\S]*?<\/item>/gi) ||
    String(xml || "").match(/<entry\b[^>]*>[\s\S]*?<\/entry>/gi) || [];
  for (const block of blocks.slice(0, 20)) {
    const title = tagValue(block, "title");
    let rawLink = tagValue(block, "link");
    if (!rawLink) {
      const linkMatch = block.match(/<link\b([^>]*)\/?\s*>/i);
      const href = linkMatch && linkMatch[1].match(/\bhref=["']([^"']+)["']/i);
      rawLink = href ? href[1] : "";
    }
    let link = null;
    if (rawLink) {
      try { link = safeHttpsUrl(new URL(rawLink, baseUrl).toString()); } catch (_) { link = null; }
    }
    const summary = tagValue(block, "description") || tagValue(block, "summary") || tagValue(block, "content");
    const dateText = tagValue(block, "pubDate") || tagValue(block, "published") || tagValue(block, "updated") || tagValue(block, "dc:date");
    const publishedAt = Date.parse(dateText);
    if (title && link && Number.isFinite(publishedAt)) {
      result.push({ title: title.slice(0, 300), url: link.toString(), summary: summary.slice(0, 1100), publishedAt: publishedAt });
    }
  }
  return result;
}

function normalizeStoryTitle(value) {
  const stop = new Set(["the", "and", "for", "with", "from", "that", "this", "after", "over", "into", "says", "said", "में", "का", "की", "के", "और", "से", "पर"]);
  const tokens = String(value || "").normalize("NFKC").toLocaleLowerCase("en-IN")
    .match(/[\p{L}\p{M}\p{N}]{2,}/gu) || [];
  return [...new Set(tokens.filter(function (token) { return !stop.has(token); }))].slice(0, 18).sort().join(" ");
}

async function sha256(value) {
  const bytes = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(value));
  return Array.from(new Uint8Array(bytes)).map(function (byte) { return byte.toString(16).padStart(2, "0"); }).join("");
}

function getDomain(url) {
  try { return new URL(url).hostname.toLowerCase().replace(/^www\./, ""); } catch (_) { return ""; }
}

function inferCategory(title) {
  const text = String(title || "").toLowerCase();
  if (/police|crime|arrest|court|fir|accident|murder|theft/.test(text)) return "National";
  if (/school|college|university|exam|education|student/.test(text)) return "Education";
  if (/hospital|health|disease|medical|doctor/.test(text)) return "Health";
  if (/agriculture|farmer|crop|monsoon|mandi/.test(text)) return "Business";
  if (/election|minister|cabinet|government|assembly|politic/.test(text)) return "Politics";
  if (/cricket|football|sports|match|tournament/.test(text)) return "Sports";
  return "National";
}

async function addUsage(db, day, fetches, inserted, writes) {
  await db.prepare(
    "INSERT INTO nt_newsroom_daily_usage(day,source_fetches,items_inserted,rows_written_estimate,updated_at_ms) VALUES(?,?,?,?,?) " +
    "ON CONFLICT(day) DO UPDATE SET source_fetches=source_fetches+excluded.source_fetches,items_inserted=items_inserted+excluded.items_inserted,rows_written_estimate=rows_written_estimate+excluded.rows_written_estimate,updated_at_ms=excluded.updated_at_ms"
  ).bind(day, fetches, inserted, writes, Date.now()).run();
}

async function runIndiaNewsroomTick(env) {
  const db = env.KNOWLEDGE_DB;
  if (!db) return { status: "disabled", reason: "D1 binding is missing." };
  const now = Date.now();
  const day = new Date(now).toISOString().slice(0, 10);
  const usage = await db.prepare("SELECT source_fetches,items_inserted,rows_written_estimate FROM nt_newsroom_daily_usage WHERE day=?").bind(day).first() ||
    { source_fetches: 0, items_inserted: 0, rows_written_estimate: 0 };
  if (Number(usage.source_fetches || 0) >= MAX_NEWSROOM_FEEDS_PER_DAY) {
    return { status: "daily-cap-reached", dailyFeedFetches: usage.source_fetches, dailyFeedCap: MAX_NEWSROOM_FEEDS_PER_DAY };
  }
  const source = await db.prepare(
    "SELECT id,name,feed_url,site_url,language,category,source_role,region,jurisdiction_slug,interval_minutes,etag,last_modified " +
    "FROM nt_knowledge_sources WHERE source_type='newsroom_rss' AND enabled=1 AND permission_status='approved' " +
    "AND feed_url IS NOT NULL AND jurisdiction_slug IS NOT NULL AND next_check_at_ms<=? " +
    "ORDER BY priority ASC,next_check_at_ms ASC LIMIT 1"
  ).bind(now).first();
  if (!source) return { status: "no-approved-source-due", dailyFeedFetches: usage.source_fetches, dailyFeedCap: MAX_NEWSROOM_FEEDS_PER_DAY };

  const siteUrl = safeHttpsUrl(source.site_url);
  const feedUrl = safeHttpsUrl(source.feed_url);
  if (!siteUrl || !feedUrl || !hostMatches(siteUrl, feedUrl)) {
    const reason = "Feed URL must use HTTPS and the same registered publisher/government host.";
    await db.prepare("UPDATE nt_knowledge_sources SET enabled=0,last_error=?,permission_status='review_required',updated_at_ms=? WHERE id=?")
      .bind(reason, now, source.id).run();
    return { status: "source-disabled-for-review", sourceId: source.id, error: reason };
  }

  try {
    const headers = {
      "user-agent": USER_AGENT,
      "accept": "application/rss+xml, application/atom+xml, application/xml, text/xml;q=0.9"
    };
    if (source.etag) headers["if-none-match"] = source.etag;
    if (source.last_modified) headers["if-modified-since"] = source.last_modified;
    const response = await fetch(feedUrl.toString(), {
      method: "GET",
      headers: headers,
      redirect: "manual",
      signal: AbortSignal.timeout(9000)
    });
    if (response.status === 304) {
      await db.prepare("UPDATE nt_knowledge_sources SET last_checked_at_ms=?,next_check_at_ms=?,failure_count=0,last_error=NULL,updated_at_ms=? WHERE id=?")
        .bind(now, now + Math.max(360, Number(source.interval_minutes) || 360) * 60000, now, source.id).run();
      await addUsage(db, day, 1, 0, 2);
      return { status: "not-modified", sourceId: source.id, dailyFeedFetches: Number(usage.source_fetches || 0) + 1 };
    }
    if (response.status >= 300 && response.status < 400) throw new Error("Feed redirected; update and re-review the registered feed URL.");
    if (!response.ok) throw new Error("Feed request returned HTTP " + response.status + ".");
    const contentType = (response.headers.get("content-type") || "").toLowerCase();
    const length = Number(response.headers.get("content-length") || 0);
    if (length > MAX_FEED_BYTES) throw new Error("RSS feed exceeded the 256 KB collection limit.");
    if (contentType && !/(xml|rss|atom|text\/plain)/.test(contentType)) throw new Error("The approved endpoint no longer appears to serve an RSS/Atom feed.");
    const xml = await response.text();
    if (new TextEncoder().encode(xml).byteLength > MAX_FEED_BYTES) throw new Error("RSS feed exceeded the 256 KB collection limit.");
    if (!/<(rss|feed|rdf:RDF)\b/i.test(xml)) throw new Error("The endpoint did not return a recognised RSS/Atom feed.");
    const items = parseFeed(xml, feedUrl.toString()).filter(function (item) {
      return item.publishedAt <= now + 5 * 60 * 1000 && item.publishedAt >= now - MAX_ITEM_AGE_HOURS * 3600000;
    }).sort(function (a, b) { return b.publishedAt - a.publishedAt; }).slice(0, MAX_ITEMS_PER_FEED);

    let inserted = 0;
    let evidenceWrites = 0;
    for (const item of items) {
      const normalizedTitle = normalizeStoryTitle(item.title);
      if (!normalizedTitle) continue;
      const itemId = await sha256(source.id + "|" + item.url);
      const contentHash = await sha256(item.title + "|" + item.summary + "|" + item.url + "|" + item.publishedAt);
      const sourceDomain = getDomain(item.url);
      const category = source.category || inferCategory(item.title);
      const published = new Date(item.publishedAt).toISOString();
      const itemWrite = await db.prepare(
        "INSERT OR IGNORE INTO nt_knowledge_items(id,source_id,title,summary,source_name,source_type,category,language,published_at,published_at_ms,url,license_status,attribution,content_hash,fetched_at_ms,updated_at_ms,jurisdiction_slug,region) " +
        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)"
      ).bind(itemId, source.id, item.title, item.summary, source.name, "newsroom_rss", category, source.language || "en", published, item.publishedAt, item.url, "metadata_only_approved", source.name + " — " + item.url, contentHash, now, now, source.jurisdiction_slug, source.region).run();
      if (itemWrite.meta && itemWrite.meta.changes) inserted += Number(itemWrite.meta.changes);

      const storyId = await sha256(source.jurisdiction_slug + "|" + normalizedTitle);
      await db.prepare(
        "INSERT OR IGNORE INTO nt_newsroom_story_groups(id,jurisdiction_slug,region,title,normalized_title,category,first_seen_at_ms,last_seen_at_ms,status) " +
        "VALUES(?,?,?,?,?,?,?,?, 'new')"
      ).bind(storyId, source.jurisdiction_slug, source.region || "India", item.title, normalizedTitle, category, now, now).run();
      await db.prepare("UPDATE nt_newsroom_story_groups SET last_seen_at_ms=?,title=? WHERE id=?")
        .bind(now, item.title, storyId).run();
      const evidenceWrite = await db.prepare(
        "INSERT OR IGNORE INTO nt_newsroom_story_evidence(story_id,item_id,source_id,source_role,source_domain,added_at_ms) VALUES(?,?,?,?,?,?)"
      ).bind(storyId, itemId, source.id, source.source_role || "publisher", sourceDomain, now).run();
      if (evidenceWrite.meta && evidenceWrite.meta.changes) evidenceWrites += Number(evidenceWrite.meta.changes);
    }

    const nextCheck = now + Math.max(360, Number(source.interval_minutes) || 360) * 60000;
    await db.prepare("UPDATE nt_knowledge_sources SET last_checked_at_ms=?,next_check_at_ms=?,etag=?,last_modified=?,failure_count=0,last_error=NULL,discovery_status='feed_active',updated_at_ms=? WHERE id=?")
      .bind(now, nextCheck, response.headers.get("etag"), response.headers.get("last-modified"), now, source.id).run();
    const writes = 2 + inserted + items.length * 2 + evidenceWrites;
    await addUsage(db, day, 1, inserted, writes);
    return {
      status: "success",
      sourceId: source.id,
      sourceName: source.name,
      jurisdiction: source.jurisdiction_slug,
      itemsSeen: items.length,
      itemsInserted: inserted,
      evidenceAdded: evidenceWrites,
      dailyFeedFetches: Number(usage.source_fetches || 0) + 1,
      dailyFeedCap: MAX_NEWSROOM_FEEDS_PER_DAY,
      dailyItemCap: MAX_NEWSROOM_FEEDS_PER_DAY * MAX_ITEMS_PER_FEED
    };
  } catch (error) {
    await db.prepare("UPDATE nt_knowledge_sources SET next_check_at_ms=?,failure_count=failure_count+1,last_error=?,updated_at_ms=? WHERE id=?")
      .bind(now + 6 * 60 * 60 * 1000, String(error.message || error).slice(0, 220), now, source.id).run();
    await addUsage(db, day, 1, 0, 2);
    return { status: "partial", sourceId: source.id, error: String(error.message || error).slice(0, 220) };
  }
}

async function discoverFeeds(siteUrlRaw) {
  const siteUrl = safeHttpsUrl(siteUrlRaw);
  if (!siteUrl) throw new Error("Enter a valid HTTPS publisher or government portal URL.");
  const root = siteUrl.origin;
  const robotsUrl = root + "/robots.txt";
  let robots = "";
  try {
    const r = await fetch(robotsUrl, { headers: { "user-agent": USER_AGENT }, redirect: "manual", signal: AbortSignal.timeout(5000) });
    if (r.status === 401 || r.status === 403) throw new Error("robots.txt blocks access; discovery stopped.");
    if (r.ok) robots = (await r.text()).slice(0, 65536);
  } catch (error) {
    if (/blocks access/.test(String(error.message || error))) throw error;
  }
  function allowed(path) {
    let active = false;
    for (const rawLine of robots.split(/\r?\n/)) {
      const line = rawLine.split("#")[0].trim();
      if (!line) continue;
      const parts = line.split(":");
      const key = parts.shift().trim().toLowerCase();
      const value = parts.join(":").trim();
      if (key === "user-agent") active = value === "*" || value.toLowerCase().includes("newstallynewsroom");
      else if (active && key === "disallow" && value && path.startsWith(value)) return false;
    }
    return true;
  }
  if (!allowed(siteUrl.pathname || "/")) throw new Error("robots.txt disallows the requested portal path.");
  const response = await fetch(siteUrl.toString(), {
    headers: { "user-agent": USER_AGENT, "accept": "text/html,application/xhtml+xml" },
    redirect: "manual",
    signal: AbortSignal.timeout(7000)
  });
  if (response.status >= 300 && response.status < 400) throw new Error("The portal redirects. Register its final HTTPS URL and retry.");
  if (!response.ok) throw new Error("Portal discovery returned HTTP " + response.status + ".");
  const html = (await response.text()).slice(0, 512000);
  const candidates = new Set();
  const links = html.match(/<link\b[^>]*>/gi) || [];
  for (const tag of links) {
    if (!/rel=["'][^"']*alternate[^"']*["']/i.test(tag) || !/type=["'][^"']*(rss|atom|xml)[^"']*["']/i.test(tag)) continue;
    const href = tag.match(/href=["']([^"']+)["']/i);
    if (href) {
      const u = safeHttpsUrl(new URL(href[1], root).toString());
      if (u && hostMatches(siteUrl, u) && allowed(u.pathname)) candidates.add(u.toString());
    }
  }
  const commonPaths = ["/feed", "/rss", "/rss.xml", "/feed.xml", "/atom.xml", "/news/rss"];
  for (const path of commonPaths) if (allowed(path)) candidates.add(root + path);
  const detected = [];
  for (const candidate of Array.from(candidates).slice(0, 8)) {
    try {
      const r = await fetch(candidate, {
        headers: { "user-agent": USER_AGENT, "accept": "application/rss+xml,application/atom+xml,application/xml,text/xml" },
        redirect: "manual",
        signal: AbortSignal.timeout(4500)
      });
      if (!r.ok || r.status >= 300 || Number(r.headers.get("content-length") || 0) > MAX_FEED_BYTES) continue;
      const type = (r.headers.get("content-type") || "").toLowerCase();
      const body = await r.text();
      if (new TextEncoder().encode(body).byteLength > MAX_FEED_BYTES) continue;
      if (/(xml|rss|atom)/.test(type) || /<(rss|feed|rdf:RDF)\b/i.test(body)) {
        const preview = parseFeed(body, candidate).slice(0, 3).map(function (item) {
          return { title: item.title, publishedAt: new Date(item.publishedAt).toISOString() };
        });
        detected.push({ feedUrl: candidate, contentType: type, sample: preview });
      }
    } catch (_) { /* a bad candidate does not stop the remaining checks */ }
  }
  return { siteUrl: siteUrl.toString(), robotsChecked: true, feedCount: detected.length, feeds: detected, policy: "Metadata discovery only; no article body stored." };
}

async function getStory(db, storyId) {
  const story = await db.prepare(
    "SELECT id,jurisdiction_slug,region,title,category,first_seen_at_ms,last_seen_at_ms,status FROM nt_newsroom_story_groups WHERE id=?"
  ).bind(storyId).first();
  if (!story) return null;
  const evidence = await db.prepare(
    "SELECT e.item_id,e.source_role,e.source_domain,s.name AS source_name,i.title,i.summary,i.url,i.published_at,i.published_at_ms,i.language " +
    "FROM nt_newsroom_story_evidence e JOIN nt_knowledge_items i ON i.id=e.item_id " +
    "JOIN nt_knowledge_sources s ON s.id=e.source_id WHERE e.story_id=? ORDER BY i.published_at_ms DESC LIMIT 12"
  ).bind(storyId).all();
  const refs = evidence.results || [];
  const domains = new Set(refs.map(function (item) { return item.source_domain; }).filter(Boolean));
  const governmentCount = refs.filter(function (item) { return item.source_role === "government"; }).length;
  let evidenceLevel = "single-source";
  if (domains.size >= 2) evidenceLevel = "multi-source";
  if (governmentCount > 0) evidenceLevel = domains.size >= 2 ? "official-plus-independent-media" : "official-primary";
  return { ...story, evidence: refs, evidenceCount: refs.length, sourceDomains: domains.size, governmentSources: governmentCount, evidenceLevel: evidenceLevel };
}

async function handleNewsroomRequest(request, env, origin) {
  let admin;
  try {
    admin = await verifyNewsroomAdmin(request);
  } catch (error) {
    return json({ error: error.message || "Unauthorized" }, 401, origin);
  }

  const db = env.KNOWLEDGE_DB;
  const url = new URL(request.url);
  const path = url.pathname.replace(/^\/api\/newsroom/, "") || "/";
  const method = request.method.toUpperCase();

  try {
    if (path === "/overview" && method === "GET") {
      const day = new Date().toISOString().slice(0, 10);
      const results = await Promise.all([
        db.prepare("SELECT COUNT(*) AS total FROM nt_newsroom_jurisdictions WHERE enabled=1").first(),
        db.prepare("SELECT COUNT(*) AS total,SUM(CASE WHEN enabled=1 AND permission_status='approved' THEN 1 ELSE 0 END) AS active,SUM(CASE WHEN permission_status='review_required' THEN 1 ELSE 0 END) AS review FROM nt_knowledge_sources WHERE source_type IN ('newsroom_candidate','newsroom_rss')").first(),
        db.prepare("SELECT COUNT(*) AS total FROM nt_newsroom_story_groups WHERE last_seen_at_ms>=?").bind(Date.now() - 24 * 60 * 60 * 1000).first(),
        db.prepare("SELECT COUNT(*) AS total,SUM(CASE WHEN status='review' THEN 1 ELSE 0 END) AS review,SUM(CASE WHEN status='approved' THEN 1 ELSE 0 END) AS approved,SUM(CASE WHEN status='published' THEN 1 ELSE 0 END) AS published FROM nt_newsroom_drafts").first(),
        db.prepare("SELECT source_fetches,items_inserted,rows_written_estimate,day FROM nt_newsroom_daily_usage WHERE day=?").bind(day).first()
      ]);
      return json({ jurisdictions: results[0].total || 0, sources: results[1], storiesLast24h: results[2].total || 0, drafts: results[3], usage: results[4] || { day: day, source_fetches: 0, items_inserted: 0, rows_written_estimate: 0 }, limits: { feedFetchesPerDay: MAX_NEWSROOM_FEEDS_PER_DAY, itemsPerFeed: MAX_ITEMS_PER_FEED, totalNewItemsPerDay: MAX_NEWSROOM_FEEDS_PER_DAY * MAX_ITEMS_PER_FEED, intervalFloorMinutes: 360 } }, 200, origin);
    }

    if (path === "/jurisdictions" && method === "GET") {
      const result = await db.prepare("SELECT slug,name,region,jurisdiction_type,official_portal_url,language_codes FROM nt_newsroom_jurisdictions WHERE enabled=1 ORDER BY region,name").all();
      return json({ jurisdictions: result.results || [] }, 200, origin);
    }

    if (path === "/discover" && method === "POST") {
      const input = await request.json();
      const result = await discoverFeeds(input.siteUrl);
      return json(result, 200, origin);
    }

    if (path === "/collect" && method === "POST") {
      return json({ collection: await runIndiaNewsroomTick(env) }, 200, origin);
    }

    if (path === "/sources" && method === "GET") {
      const state = String(url.searchParams.get("jurisdiction") || "").slice(0, 80);
      const clauses = ["source_type IN ('newsroom_candidate','newsroom_rss')"];
      const binds = [];
      if (state) { clauses.push("jurisdiction_slug=?"); binds.push(state); }
      const result = await db.prepare(
        "SELECT id,name,category,source_type,feed_url,site_url,language,license_status,enabled,priority,trust_score,interval_minutes,last_checked_at_ms,next_check_at_ms,failure_count,last_error,region,jurisdiction_slug,source_role,permission_status,permission_code,permission_note,discovery_status " +
        "FROM nt_knowledge_sources WHERE " + clauses.join(" AND ") + " ORDER BY region,jurisdiction_slug,source_role,name LIMIT 100"
      ).bind(...binds).all();
      return json({ sources: result.results || [] }, 200, origin);
    }

    if (path === "/sources" && method === "POST") {
      const input = await request.json();
      const name = String(input.name || "").trim().slice(0, 140);
      const jurisdiction = String(input.jurisdiction || "");
      const role = input.role === "government" ? "government" : input.role === "publisher" ? "publisher" : "";
      const siteUrl = safeHttpsUrl(input.siteUrl);
      const feedUrl = input.feedUrl ? safeHttpsUrl(input.feedUrl) : null;
      const lang = String(input.language || "en").trim().slice(0, 12);
      const category = String(input.category || (role === "government" ? "Government" : "Local News")).trim().slice(0, 60);
      if (!name || !role || !siteUrl) return json({ error: "Name, role and a valid HTTPS website are required." }, 400, origin);
      const jurisdictionRow = await db.prepare("SELECT slug,name,region FROM nt_newsroom_jurisdictions WHERE slug=? AND enabled=1").bind(jurisdiction).first();
      if (!jurisdictionRow) return json({ error: "Select one of the 36 registered states/UTs." }, 400, origin);
      if (feedUrl && !hostMatches(siteUrl, feedUrl)) return json({ error: "RSS feed must belong to the same registered website host." }, 400, origin);
      const id = "nr-src-" + crypto.randomUUID().replace(/-/g, "").slice(0, 20);
      const now = Date.now();
      await db.prepare(
        "INSERT INTO nt_knowledge_sources(id,name,category,source_type,feed_url,site_url,language,country,license_status,enabled,priority,trust_score,interval_minutes,next_check_at_ms,created_at_ms,updated_at_ms,crawl_enabled,next_site_crawl_at_ms,max_pages_per_day,region,jurisdiction_slug,source_role,permission_status,discovery_status) " +
        "VALUES(?,?,?,?,?,?,?,?,?,0,?,?,?,?,?,?,0,0,0,?,?,?,'review_required','not_checked')"
      ).bind(id, name, category, feedUrl ? "newsroom_rss" : "newsroom_candidate", feedUrl ? feedUrl.toString() : null, siteUrl.toString(), lang, "IN", "review_required", role === "government" ? 5 : 20, role === "government" ? 95 : 70, 360, now, now, now, jurisdictionRow.region, jurisdiction, role).run();
      return json({ ok: true, sourceId: id, status: "review_required", message: "Source added disabled. Discover its feed, check terms/robots and record permission before approving." }, 201, origin);
    }

    const sourceAction = path.match(/^\/sources\/([A-Za-z0-9_-]+)\/(approve|disable|feed)$/);
    if (sourceAction && method === "POST") {
      const sourceId = sourceAction[1];
      const action = sourceAction[2];
      const source = await db.prepare("SELECT id,source_role,site_url,feed_url,source_type FROM nt_knowledge_sources WHERE id=? AND source_type IN ('newsroom_candidate','newsroom_rss')").bind(sourceId).first();
      if (!source) return json({ error: "Source not found." }, 404, origin);
      if (action === "feed") {
        const input = await request.json();
        const siteUrl = safeHttpsUrl(source.site_url);
        const feedUrl = safeHttpsUrl(input.feedUrl);
        if (!siteUrl || !feedUrl || !hostMatches(siteUrl, feedUrl)) return json({ error: "The feed must use HTTPS and belong to the registered source website." }, 400, origin);
        const now = Date.now();
        await db.prepare("UPDATE nt_knowledge_sources SET source_type='newsroom_rss',feed_url=?,enabled=0,permission_status='review_required',license_status='review_required',discovery_status='feed_found',next_check_at_ms=0,last_error=NULL,updated_at_ms=? WHERE id=?")
          .bind(feedUrl.toString(), now, sourceId).run();
        return json({ ok: true, status: "review_required", sourceId: sourceId, feedUrl: feedUrl.toString(), message: "Feed attached but remains disabled until its legal/permission basis is approved." }, 200, origin);
      }
      if (action === "disable") {
        await db.prepare("UPDATE nt_knowledge_sources SET enabled=0,permission_status='review_required',next_check_at_ms=0,updated_at_ms=? WHERE id=?").bind(Date.now(), sourceId).run();
        return json({ ok: true, status: "disabled" }, 200, origin);
      }
      const input = await request.json();
      const permissionCode = String(input.permissionCode || "");
      const permissionNote = String(input.permissionNote || "").trim().slice(0, 1000);
      const allowedGovernment = ["official_government_release", "public_information_feed", "open_license", "owner_authorized"];
      const allowedPublisher = ["publisher_permission", "licensed_rss", "open_license", "owner_authorized"];
      const allowed = source.source_role === "government" ? allowedGovernment : allowedPublisher;
      if (!allowed.includes(permissionCode) || permissionNote.length < 12) {
        return json({ error: "Approval requires a valid source-rights basis and a short audit note (at least 12 characters)." }, 400, origin);
      }
      if (!source.feed_url) return json({ error: "Discover and save an RSS/Atom feed before approving this source." }, 400, origin);
      const siteUrl = safeHttpsUrl(source.site_url);
      const feedUrl = safeHttpsUrl(source.feed_url);
      if (!siteUrl || !feedUrl || !hostMatches(siteUrl, feedUrl)) return json({ error: "Registered feed host does not match the source website." }, 400, origin);
      const now = Date.now();
      await db.prepare(
        "UPDATE nt_knowledge_sources SET source_type='newsroom_rss',license_status=?,permission_code=?,permission_note=?,permission_status='approved',enabled=1,interval_minutes=360,next_check_at_ms=?,last_error=NULL,updated_at_ms=? WHERE id=?"
      ).bind(permissionCode, permissionCode, permissionNote, now, now, sourceId).run();
      return json({ ok: true, status: "approved", intervalMinutes: 360, sourceId: sourceId }, 200, origin);
    }

    if (path === "/stories" && method === "GET") {
      const jurisdiction = String(url.searchParams.get("jurisdiction") || "");
      const region = String(url.searchParams.get("region") || "");
      const limit = Math.min(30, Math.max(1, Number(url.searchParams.get("limit") || 20)));
      const clauses = ["1=1"];
      const binds = [];
      if (jurisdiction) { clauses.push("g.jurisdiction_slug=?"); binds.push(jurisdiction); }
      if (region) { clauses.push("g.region=?"); binds.push(region); }
      const result = await db.prepare(
        "SELECT g.id,g.jurisdiction_slug,g.region,g.title,g.category,g.first_seen_at_ms,g.last_seen_at_ms,g.status," +
        "COUNT(DISTINCT e.source_domain) AS source_domains,COUNT(e.item_id) AS evidence_count," +
        "SUM(CASE WHEN e.source_role='government' THEN 1 ELSE 0 END) AS government_sources," +
        "SUM(CASE WHEN e.source_role='publisher' THEN 1 ELSE 0 END) AS publisher_sources " +
        "FROM nt_newsroom_story_groups g LEFT JOIN nt_newsroom_story_evidence e ON e.story_id=g.id " +
        "WHERE " + clauses.join(" AND ") + " GROUP BY g.id ORDER BY g.last_seen_at_ms DESC LIMIT ?"
      ).bind(...binds, limit).all();
      return json({ stories: result.results || [] }, 200, origin);
    }

    const storyMatch = path.match(/^\/stories\/([a-f0-9]{64})$/);
    if (storyMatch && method === "GET") {
      const story = await getStory(db, storyMatch[1]);
      return story ? json({ story: story }, 200, origin) : json({ error: "Story not found." }, 404, origin);
    }

    if (path === "/drafts" && method === "GET") {
      const status = String(url.searchParams.get("status") || "");
      const clauses = [];
      const binds = [];
      if (status) { clauses.push("status=?"); binds.push(status); }
      const result = await db.prepare(
        "SELECT id,story_id,jurisdiction_slug,region,title,summary,body,category,language,seo_title,meta_description,keywords_json,source_refs_json,evidence_level,status,created_by,created_at_ms,updated_at_ms,reviewed_by,reviewed_at_ms,published_author_post_id " +
        "FROM nt_newsroom_drafts " + (clauses.length ? "WHERE " + clauses.join(" AND ") : "") + " ORDER BY created_at_ms DESC LIMIT 50"
      ).bind(...binds).all();
      return json({ drafts: result.results || [] }, 200, origin);
    }

    if (path === "/drafts" && method === "POST") {
      const input = await request.json();
      const storyId = String(input.storyId || "");
      const story = await getStory(db, storyId);
      if (!story) return json({ error: "The source story or its references are no longer available." }, 404, origin);
      const title = String(input.title || "").trim().slice(0, 220);
      const body = String(input.body || "").trim().slice(0, 24000);
      const summary = String(input.summary || "").trim().slice(0, 700);
      if (title.length < 12 || body.length < 250) return json({ error: "The article needs a meaningful headline and at least 250 characters of body text." }, 400, origin);
      const now = Date.now();
      const draftId = "nr-draft-" + crypto.randomUUID().replace(/-/g, "").slice(0, 20);
      const refs = story.evidence.map(function (item) {
        return { itemId: item.item_id, title: item.title, url: item.url, sourceName: item.source_name, sourceRole: item.source_role, domain: item.source_domain, publishedAt: item.published_at, summary: item.summary };
      });
      const evidenceLevel = story.evidenceLevel;
      await db.prepare(
        "INSERT INTO nt_newsroom_drafts(id,story_id,jurisdiction_slug,region,title,summary,body,category,language,seo_title,meta_description,keywords_json,source_refs_json,evidence_level,status,created_by,created_at_ms,updated_at_ms) " +
        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,'review',?,?,?)"
      ).bind(draftId, story.id, story.jurisdiction_slug, story.region, title, summary, body, String(input.category || story.category || "National").slice(0, 60), String(input.language || "en").slice(0, 12), String(input.seoTitle || title).slice(0, 220), String(input.metaDescription || summary).slice(0, 320), JSON.stringify(Array.isArray(input.keywords) ? input.keywords.slice(0, 12).map(function (x) { return String(x).slice(0, 60); }) : []), JSON.stringify(refs), evidenceLevel, admin.email, now, now).run();
      return json({ ok: true, draftId: draftId, status: "review", evidenceLevel: evidenceLevel, sourceCount: refs.length }, 201, origin);
    }

    const draftMatch = path.match(/^\/drafts\/([A-Za-z0-9_-]+)$/);
    if (draftMatch && method === "PATCH") {
      const draftId = draftMatch[1];
      const existing = await db.prepare("SELECT id,status FROM nt_newsroom_drafts WHERE id=?").bind(draftId).first();
      if (!existing) return json({ error: "Draft not found." }, 404, origin);
      const input = await request.json();
      const updates = [];
      const binds = [];
      for (const pair of [["title", "title", 220], ["summary", "summary", 700], ["body", "body", 24000], ["seoTitle", "seo_title", 220], ["metaDescription", "meta_description", 320], ["category", "category", 60]]) {
        if (input[pair[0]] !== undefined) { updates.push(pair[1] + "=?"); binds.push(String(input[pair[0]] || "").trim().slice(0, pair[2])); }
      }
      if (input.keywords !== undefined) { updates.push("keywords_json=?"); binds.push(JSON.stringify(Array.isArray(input.keywords) ? input.keywords.slice(0, 12).map(function (x) { return String(x).slice(0, 60); }) : [])); }
      const nextStatus = input.status ? String(input.status) : "";
      if (nextStatus) {
        if (!["approved", "rejected", "published"].includes(nextStatus)) return json({ error: "Invalid editorial status." }, 400, origin);
        if (nextStatus === "published" && existing.status !== "approved") return json({ error: "A draft must be approved before it can be marked published." }, 409, origin);
        updates.push("status=?"); binds.push(nextStatus);
        if (nextStatus === "approved") { updates.push("reviewed_by=?"); binds.push(admin.email); updates.push("reviewed_at_ms=?"); binds.push(Date.now()); }
        if (nextStatus === "published") { updates.push("published_author_post_id=?"); binds.push(String(input.publishedAuthorPostId || "").slice(0, 180)); }
      }
      if (!updates.length) return json({ error: "No editable fields were supplied." }, 400, origin);
      updates.push("updated_at_ms=?"); binds.push(Date.now()); binds.push(draftId);
      await db.prepare("UPDATE nt_newsroom_drafts SET " + updates.join(",") + " WHERE id=?").bind(...binds).run();
      return json({ ok: true, status: nextStatus || existing.status }, 200, origin);
    }

    return json({ error: "Not found", routes: ["/overview", "/jurisdictions", "/sources", "/discover", "/stories", "/drafts", "/collect"] }, 404, origin);
  } catch (error) {
    return json({ error: String(error && error.message || error).slice(0, 300) }, 500, origin);
  }
}

export { handleNewsroomRequest, runIndiaNewsroomTick };
