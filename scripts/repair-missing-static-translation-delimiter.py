#!/usr/bin/env python3
"""Repair the missing closing delimiter in the bundled regional UI translations map.

This fix is applied only to the private source checkout on the public CI runner.
It never copies private application source into the public builder repository.
"""
from pathlib import Path
import sys

path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
    "native-android/app/src/main/java/in/newstally/app/ui/NativeStaticTranslations.kt"
)
if not path.is_file():
    raise SystemExit(f"Native static translations source not found: {path}")

source = path.read_text(encoding="utf-8")
marker = "    private val hinglish = mapOf("
count = source.count(marker)
if count != 1:
    raise SystemExit(f"Expected one Hinglish map declaration, found {count}.")

marker_index = source.index(marker)
prefix = source[:marker_index]
previous_lines = [line.strip() for line in prefix.rstrip().splitlines()]
if not previous_lines:
    raise SystemExit("Regional translations map appears to be missing.")

if previous_lines[-1] in {")", "),"}:
    print("Regional translations map already has its closing delimiter.")
else:
    source = source[:marker_index] + "    )\n\n" + source[marker_index:]
    path.write_text(source, encoding="utf-8")
    print("Inserted the missing closing delimiter before the Hinglish translations map.")

