#!/usr/bin/env python3
from __future__ import annotations
import pathlib, shutil, sys

SOURCE = pathlib.Path(sys.argv[1]).resolve()
BUILDER = pathlib.Path(sys.argv[2]).resolve()
PATCH = BUILDER / "source-patches" / "india-newsroom" / "files"

def read(rel: str) -> str:
    path = SOURCE / rel
    if not path.is_file():
        raise RuntimeError("Missing private source file: " + rel)
    return path.read_text(encoding="utf-8")

def write(rel: str, content: str) -> None:
    path = SOURCE / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")

def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected exactly one patch anchor, found {count}")
    return text.replace(old, new, 1)

def copy_additions() -> None:
    files = [
        ("workers/newstally-universal-crawler/india-newsroom.js",
         "workers/newstally-universal-crawler/india-newsroom.js"),
        ("workers/newstally-universal-crawler/migrations/0003_india_newsroom.sql",
         "workers/newstally-universal-crawler/migrations/0003_india_newsroom.sql"),
        ("src/admin/IndiaNewsroom.jsx", "src/admin/IndiaNewsroom.jsx"),
    ]
    for staged, destination in files:
        source_path = PATCH / staged
        if not source_path.is_file():
            raise RuntimeError("Missing staged feature file: " + str(source_path))
        target = SOURCE / destination
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_path, target)

def patch_crawler() -> None:
    rel = "workers/newstally-universal-crawler/worker.js"
    text = read(rel)
    text = replace_once(
        text,
        'const MAX_FEED_FETCHES=80,MAX_FEED_ITEMS=250,MAX_WEB_PAGES_DAY=100;',
        'import { handleNewsroomRequest, runIndiaNewsroomTick } from "./india-newsroom.js";\n'
        'const MAX_FEED_FETCHES=80,MAX_FEED_ITEMS=250,MAX_WEB_PAGES_DAY=100;',
        "India newsroom Worker module import",
    )
    text = replace_once(
        text,
        '"https://newstally.in","https://www.newstally.in",',
        '"https://newstally.in","https://www.newstally.in","https://admin.newstally.in",',
        "admin subdomain CORS allowlist",
    )
    old_tick = (
        'async function runTick(env,hours){const [feeds,web]=await Promise.all([crawlFeeds(env,hours),crawlWebsites(env)]);'
        'return{status:feeds.status==="success"&&web.status==="success"?"success":"partial",feeds,web}}'
    )
    new_tick = (
        'async function runTick(env,hours){const [feeds,web,newsroom]=await Promise.all(['
        'crawlFeeds(env,hours),crawlWebsites(env),runIndiaNewsroomTick(env)]);'
        'return{status:feeds.status==="success"&&web.status==="success"?"success":"partial",feeds,web,newsroom}}'
    )
    text = replace_once(text, old_tick, new_tick, "scheduled newsroom collection hook")
    route_anchor = 'if(req.method==="OPTIONS")return new Response(null,{status:204,headers:corsFor(origin)});'
    route = route_anchor + 'if(u.pathname.startsWith("/api/newsroom/"))return handleNewsroomRequest(req,env,origin);'
    text = replace_once(text, route_anchor, route, "India newsroom authenticated API route")
    write(rel, text)

def patch_admin() -> None:
    rel = "src/admin/ManagerPage.jsx"
    text = read(rel)
    text = replace_once(
        text,
        "const ScheduledArticlesPanel = lazy(() => import('./ScheduledArticlesPanel'))",
        "const ScheduledArticlesPanel = lazy(() => import('./ScheduledArticlesPanel'))\n"
        "const IndiaNewsroom = lazy(() => import('./IndiaNewsroom'))",
        "IndiaNewsroom lazy import",
    )
    tab_anchor = "    { id:'rss',       icon:'fas fa-rss',                  label:'RSS Feeds',      sub:'Live feed from your sources — rewrite any story with AI' },"
    text = replace_once(
        text,
        tab_anchor,
        tab_anchor + "\n"
        "    { id:'india-newsroom', icon:'fas fa-earth-asia', label:'India AI Newsroom', sub:'Government releases and local publishers across 36 jurisdictions' },",
        "India AI Newsroom admin tab",
    )
    render_anchor = "          {tab==='rss'&&<RSSFeedsPanel onRewrite={handleRewriteFromRss}/>}"
    text = replace_once(
        text,
        render_anchor,
        render_anchor + "\n"
        "          {tab==='india-newsroom'&&<Suspense fallback={<AdminPanelLoader/>}><IndiaNewsroom user={user}/></Suspense>}",
        "India AI Newsroom admin render",
    )
    write(rel, text)

def patch_frontend_api_path() -> None:
    rel = "src/admin/IndiaNewsroom.jsx"
    text = read(rel)
    text = replace_once(
        text,
        "const response = await fetch(API + path, {",
        "const response = await fetch(API + '/api/newsroom' + path, {",
        "route requests through authenticated newsroom API namespace",
    )
    write(rel, text)

def main() -> None:
    if not SOURCE.is_dir():
        raise RuntimeError("Private source checkout does not exist.")
    copy_additions()
    patch_crawler()
    patch_admin()
    patch_frontend_api_path()
    print("India Newsroom additions copied and existing Worker/admin entry points patched.")
    print("No Cloudflare production migration/deploy, Netlify deploy, APK build, commit or push performed here.")

if __name__ == "__main__":
    main()
