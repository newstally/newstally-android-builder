#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()
rel = "native-android/app/src/main/java/in/newstally/app/settings/NativeSettingsStore.kt"
path = root / rel
if not path.is_file():
    raise RuntimeError("Missing " + rel)

source = path.read_text(encoding="utf-8")
old = r'legacyReadRaw.split("\\n")'
new = r'legacyReadRaw.split("\n")'
if source.count(old) != 1:
    raise RuntimeError("Expected one legacy read-history delimiter, found " + str(source.count(old)))
source = source.replace(old, new, 1)
path.write_text(source, encoding="utf-8")
print("Corrected legacy read-history parsing to split the stored newline delimiter.")
