#!/usr/bin/env python3
from __future__ import annotations
import pathlib, sys

source = pathlib.Path(sys.argv[1]).resolve()

def once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected exactly one anchor, found {count}")
    return text.replace(old, new, 1)

def main() -> None:
    path = source / "workers/newstally-api/worker.js"
    if not path.is_file():
        raise RuntimeError("Existing newstally-api Worker source is missing")
    text = path.read_text(encoding="utf-8")

    text = once(
        text,
        """function boundedLimit(rawValue, fallback, maximum) {
  const parsed = Number.parseInt(rawValue || String(fallback), 10);
  if (!Number.isFinite(parsed) || parsed < 1) return fallback;
  return Math.min(parsed, maximum);
}""",
        """function boundedLimit(rawValue, fallback, maximum) {
  const parsed = Number.parseInt(rawValue || String(fallback), 10);
  if (!Number.isFinite(parsed) || parsed < 1) return fallback;
  return Math.min(parsed, maximum);
}

function boundedOffset(rawValue, maximum = 100000) {
  const parsed = Number.parseInt(String(rawValue ?? "0"), 10);
  if (!Number.isSafeInteger(parsed) || parsed < 0) return 0;
  return Math.min(parsed, maximum);
}""",
        "bounded non-negative search offset helper",
    )

    old_search = r"""async function handleSearch(env, query, limit) {
  const q = (query || "").trim();
  if (q.length < 2) return json({ items: [] });

  // Normalize natural-language input into safe FTS tokens. This avoids
  // malformed FTS syntax falling back to a full-table LIKE scan.
  const terms = q.normalize("NFKC").match(/[\\\\p{L}\\\\p{N}]+/gu) || [];
  const ftsQuery = terms.slice(0, 8).map(term => '"' + term.replace(/"/g, '""') + '"').join(" AND ");
  if (!ftsQuery) return json({ items: [] });

  try {
    const result = await env.DB.prepare(
      "SELECT a.* FROM articles_fts f " +
      "JOIN articles a ON a.rowid = f.rowid " +
      "WHERE articles_fts MATCH ? " +
      "ORDER BY rank LIMIT ?"
    ).bind(ftsQuery, limit).all();

    return json({ items: result.results.map(rowToArticle).filter(item => item.title) });
  } catch (error) {
    console.error("[newstally-api] FTS search failed", error && error.message ? error.message : "query failed");
    return json({ error: "search temporarily unavailable" }, 503);
  }
}"""
    new_search = r"""async function handleSearch(env, query, limit, offset = 0) {
  const q = (query || "").trim();
  if (q.length < 2) return json({ items: [], hasMore: false, nextOffset: null });

  // Normalize natural-language input into safe FTS tokens. This avoids
  // malformed FTS syntax falling back to a full-table LIKE scan.
  const terms = q.normalize("NFKC").match(/[\\\\p{L}\\\\p{N}]+/gu) || [];
  const ftsQuery = terms.slice(0, 8).map(term => '"' + term.replace(/"/g, '""') + '"').join(" AND ");
  if (!ftsQuery) return json({ items: [], hasMore: false, nextOffset: null });

  try {
    // Fetch one extra row to determine whether another page exists. FTS remains
    // the indexed candidate source; LIMIT and OFFSET are always bounded by the
    // route before this function is called.
    const result = await env.DB.prepare(
      "SELECT a.* FROM articles_fts f " +
      "JOIN articles a ON a.rowid = f.rowid " +
      "WHERE articles_fts MATCH ? " +
      "ORDER BY rank, a.saved_at_ms DESC, a.collection ASC, a.fid ASC LIMIT ? OFFSET ?"
    ).bind(ftsQuery, limit + 1, offset).all();

    const hasMore = result.results.length > limit;
    const pageRows = result.results.slice(0, limit);
    const items = pageRows.map(rowToArticle).filter(item => item.title);
    return json({
      items,
      hasMore,
      nextOffset: hasMore ? offset + limit : null,
    });
  } catch (error) {
    console.error("[newstally-api] FTS search failed", error && error.message ? error.message : "query failed");
    return json({ error: "search temporarily unavailable" }, 503);
  }
}"""
    text = once(text, old_search, new_search, "FTS search pagination handler")

    old_route = """      if (parts[0] === "search" && parts.length === 1) {
        return await withEdgeCache(request, url, () => handleSearch(
          env,
          url.searchParams.get("q") || "",
          boundedLimit(url.searchParams.get("limit"), 30, 100)
        ));
      }"""
    new_route = """      if (parts[0] === "search" && parts.length === 1) {
        return await withEdgeCache(request, url, () => handleSearch(
          env,
          url.searchParams.get("q") || "",
          boundedLimit(url.searchParams.get("limit"), 30, 100),
          boundedOffset(url.searchParams.get("offset"), 100000)
        ));
      }"""
    text = once(text, old_route, new_route, "search route bounded offset")

    path.write_text(text, encoding="utf-8")
    print("Added bounded FTS search pagination: offset, hasMore, nextOffset.")
    print("Existing FTS ranking, route, Worker, D1 and user-content source preserved.")

if __name__ == "__main__":
    main()
