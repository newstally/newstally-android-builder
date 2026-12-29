#!/usr/bin/env python3
"""
Upgrade native Android Kotlin networking to hit Cloudflare CDN-cached custom
domains (api.newstally.in, live-api.newstally.in, edu-api.newstally.in) with
a tuned OkHttp ConnectionPool, Dispatcher, 32 MB HTTP disk cache, and tighter
timeouts for ultra-fast mobile news loading and near-zero Worker/D1 load.
"""
from __future__ import annotations

import pathlib
import sys


def patch_repository(root: pathlib.Path) -> bool:
    repo = root / "native-android/app/src/main/java/in/newstally/app/data/NewsTallyRepository.kt"
    src = repo.read_text(encoding="utf-8")
    orig = src

    # Ensure OkHttp ConnectionPool + Dispatcher imports exist
    if "import okhttp3.ConnectionPool" not in src:
        anchor = "import okhttp3.Cache\n"
        if anchor not in src:
            raise RuntimeError("Could not find okhttp3.Cache import in NewsTallyRepository.kt")
        src = src.replace(
            anchor,
            "import okhttp3.Cache\nimport okhttp3.ConnectionPool\nimport okhttp3.Dispatcher\n",
            1,
        )

    # Switch public high-volume APIs onto Cloudflare Zone-cached custom domains
    src = src.replace(
        'private val mainApi = "https://newstally-api.newstallyofficial.workers.dev"',
        'private val mainApi = "https://api.newstally.in"',
    )
    src = src.replace(
        'private val liveApi = "https://newstally-live-news.newstallyofficial.workers.dev"',
        'private val liveApi = "https://live-api.newstally.in"',
    )
    src = src.replace(
        'private val educationApi = "https://newstally-education.newstallyofficial.workers.dev"',
        'private val educationApi = "https://edu-api.newstally.in"',
    )

    # Tune OkHttp disk cache (32 MB), parallel burst dispatcher, warm HTTP/2 pool, crisp timeouts
    old_cache = """    private val cache = runCatching {
        Cache(File(context.cacheDir, "http"), 24L * 1024L * 1024L)
    }.getOrNull()
    private val client = OkHttpClient.Builder()
        .cache(cache)
        .connectTimeout(10, TimeUnit.SECONDS)
        .readTimeout(15, TimeUnit.SECONDS)
        .callTimeout(20, TimeUnit.SECONDS)
        .build()"""
    new_cache = """    private val cache = runCatching {
        Cache(File(context.cacheDir, "http"), 32L * 1024L * 1024L)
    }.getOrNull()
    private val dispatcher = Dispatcher().apply {
        maxRequests = 32
        maxRequestsPerHost = 12
    }
    private val client = OkHttpClient.Builder()
        .cache(cache)
        .dispatcher(dispatcher)
        .connectionPool(ConnectionPool(10, 5, TimeUnit.MINUTES))
        .retryOnConnectionFailure(true)
        .connectTimeout(6, TimeUnit.SECONDS)
        .readTimeout(10, TimeUnit.SECONDS)
        .callTimeout(15, TimeUnit.SECONDS)
        .build()"""
    if old_cache in src:
        src = src.replace(old_cache, new_cache, 1)

    if src == orig:
        print("[android-speed] already up to date.")
        return False

    repo.write_text(src, encoding="utf-8")
    print(f"[android-speed] patched {repo.relative_to(root)}")
    return True


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: apply_android_speed_edge.py <newstallyv1_dir>", file=sys.stderr)
        return 2
    root = pathlib.Path(sys.argv[1]).resolve()
    patch_repository(root)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
