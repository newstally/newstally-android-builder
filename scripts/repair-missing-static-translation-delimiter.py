#!/usr/bin/env python3
"""Repair a premature closing parenthesis in the bundled regional UI phrases map.

Applied only inside the temporary private source checkout on the public CI runner.
No private application source is copied to this public repository.
"""
from pathlib import Path
import sys

path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
    "native-android/app/src/main/java/in/newstally/app/ui/NativeStaticTranslations.kt"
)
if not path.is_file():
    raise SystemExit(f"Native static translations source not found: {path}")

source = path.read_text(encoding="utf-8")
marker = '        "Appearance" to listOf('
count = source.count(marker)
if count != 1:
    raise SystemExit(f"Expected one Appearance phrase entry, found {count}.")

marker_index = source.index(marker)
prefix = source[:marker_index]
lines = prefix.splitlines(keepends=True)
if len(lines) < 2:
    raise SystemExit("Not enough context before the Appearance phrase entry.")

# The previous translations list ends with '        ),'. The following
# standalone '    )' prematurely closes the outer phrases map; remove only
# that one delimiter. The actual outer map closes after all phrase entries.
last = lines[-1].strip()
previous = lines[-2].strip()
if last == "" and len(lines) >= 3:
    last = lines[-2].strip()
    previous = lines[-3].strip()

if last == '    )' and previous == '),':
    # Remove the final standalone closing paren and preserve all other text.
    candidate = "".join(lines[:-1]) + source[marker_index:]
    path.write_text(candidate, encoding="utf-8")
    print("Removed premature closing delimiter before Appearance; phrase map remains open.")
elif last == '),' and previous != '    )':
    print("Premature delimiter already absent; no source change needed.")
else:
    raise SystemExit(
        f"Unexpected delimiter context before Appearance: previous={previous!r}, last={last!r}"
    )

# Ensure the map has its existing closing delimiter before DynamicTemplate.
updated = path.read_text(encoding="utf-8")
dynamic_marker = "    private data class DynamicTemplate("
dynamic_index = updated.find(dynamic_marker)
if dynamic_index < 0:
    raise SystemExit("DynamicTemplate declaration not found.")
before_dynamic = updated[:dynamic_index].rstrip().splitlines()
if not before_dynamic or before_dynamic[-1].strip() != ")":
    raise SystemExit("Outer phrases map is not closed immediately before DynamicTemplate.")

