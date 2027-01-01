#!/usr/bin/env python3
"""Switch native Android Daybook index from the retired static manifest to the live B2-backed API."""
from pathlib import Path
import sys

def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_daybook_b2_android.py <private-repo-root>")
    root = Path(sys.argv[1]).resolve()
    path = root / "native-android/app/src/main/java/in/newstally/app/data/NewsTallyRepository.kt"
    source = path.read_text(encoding="utf-8")
    old = '.url("https://newstally.in/daybook/editions.json")'
    new = '.url("$mainApi/daybook/editions")'
    if new in source:
        print("[skip] Android Daybook already reads the B2-backed API.")
        return
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"Expected exactly one legacy Daybook manifest URL, found {count}.")
    source = source.replace(old, new, 1)
    path.write_text(source, encoding="utf-8")
    check = path.read_text(encoding="utf-8")
    if new not in check or old in check:
        raise SystemExit("Android Daybook endpoint verification failed.")
    print("[ok] Android Daybook index now reads api.newstally.in/daybook/editions.")
if __name__ == "__main__":
    main()
