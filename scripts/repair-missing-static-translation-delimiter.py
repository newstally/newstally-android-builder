#!/usr/bin/env python3
"""Remove the premature close of the bundled regional UI phrases map.

Applied only inside the temporary private source checkout on the public runner.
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
pattern = '        ),\n    )\n\n        "Appearance" to listOf('
replacement = '        ),\n        "Appearance" to listOf('

count = source.count(pattern)
if count == 1:
    source = source.replace(pattern, replacement, 1)
    path.write_text(source, encoding="utf-8")
    print("Removed the premature close before Appearance.")
elif count == 0 and '        "Appearance" to listOf(' in source:
    print("Premature close already absent; no source change needed.")
else:
    raise SystemExit(f"Expected exactly one premature-close pattern, found {count}.")

updated = path.read_text(encoding="utf-8")
dynamic_marker = "    private data class DynamicTemplate("
dynamic_index = updated.find(dynamic_marker)
if dynamic_index < 0:
    raise SystemExit("DynamicTemplate declaration not found.")
before_dynamic = updated[:dynamic_index].rstrip().splitlines()
if not before_dynamic or before_dynamic[-1].strip() != ")":
    raise SystemExit("Outer phrases map is not closed immediately before DynamicTemplate.")
if updated.count('    private val hinglish = mapOf(') != 1:
    raise SystemExit("Expected exactly one Hinglish map declaration.")
print("Regional phrases map delimiters passed structural validation.")
