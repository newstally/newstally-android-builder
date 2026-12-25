#!/usr/bin/env python3
from __future__ import annotations
import pathlib, sys

source = pathlib.Path(sys.argv[1]).resolve()

def once(text: str, old: str, new: str, label: str) -> str:
    n = text.count(old)
    if n != 1:
        raise RuntimeError(f"{label}: expected exactly one anchor, found {n}")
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

    search_start = text.find("async function handleSearch(")
    search_end = text.find("\nfunction safeAnalyticsText(", search_start)
    if search_start < 0 or search_end < 0:
        raise RuntimeError("Could not locate handleSearch function boundaries")
    old_search = text[search_start:search_end]
    terms_lines = [line for line in old_search.splitlines() if "const terms = " in line]
    if len(terms_lines) != 1:
        raise RuntimeError("Could not preserve the current Unicode FTS tokenization line")
    terms_line = terms_lines[0]

    new_search = """async function handleSearch(env, query, limit, offset = 0) {
  const q = (query || "").trim();
  if (q.length < 2) return json({ items: [], hasMore: false, nextOffset: null });

  // Preserve the existing Unicode-safe NewsTally FTS tokenization.
  // No LIKE fallback or external news source is introduced.
  __TERMS_LINE__
  const ftsQuery = terms.slice(0, 8).map(term => '"' + term.replace(/"/g, '""') + '"').join(" AND ");
  if (!ftsQuery) return json({ items: [], hasMore: false, nextOffset: null });

  try {
    // Fetch one extra FTS row to detect another page without a count query.
    const result = await env.DB.prepare(
      "SELECT a.* FROM articles_fts f " +
      "JOIN articles a ON a.rowid = f.rowid " +
      "WHERE articles_fts MATCH ? " +
      "ORDER BY rank, a.saved_at_ms DESC, a.collection ASC, a.fid ASC LIMIT ? OFFSET ?"
    ).bind(ftsQuery, limit + 1, offset).all();

    const hasMore = result.results.length > limit;
    const items = result.results.slice(0, limit).map(rowToArticle).filter(item => item.title);
    return json({
      items,
      hasMore,
      nextOffset: hasMore ? offset + limit : null,
    });
  } catch (error) {
    console.error("[newstally-api] FTS search failed", error && error.message ? error.message : "query failed");
    return json({ error: "search temporarily unavailable" }, 503);
  }
}
""".replace("__TERMS_LINE__", terms_line)
    text = text[:search_start] + new_search.rstrip("\n") + text[search_end:]

    text = once(
        text,
        """      if (parts[0] === "search" && parts.length === 1) {
        return await withEdgeCache(request, url, () => handleSearch(
          env,
          url.searchParams.get("q") || "",
          boundedLimit(url.searchParams.get("limit"), 30, 100)
        ));
      }""",
        """      if (parts[0] === "search" && parts.length === 1) {
        return await withEdgeCache(request, url, () => handleSearch(
          env,
          url.searchParams.get("q") || "",
          boundedLimit(url.searchParams.get("limit"), 30, 100),
          boundedOffset(url.searchParams.get("offset"), 100000)
        ));
      }""",
        "search route bounded offset",
    )

    path.write_text(text, encoding="utf-8")
    print("Added bounded FTS search pagination: offset, hasMore, nextOffset.")
    print("Existing Unicode FTS tokenization, ranking and article source preserved.")

if __name__ == "__main__":
    main()
