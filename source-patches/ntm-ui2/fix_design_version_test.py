#!/usr/bin/env python3
"""Fix the stale NTM design-token version assertion in the native unit test."""
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()
test_path = root / "native-android/ntm-design/src/test/java/in/newstally/ntmdesign/NtmDesignTokensTest.kt"
theme_path = root / "native-android/ntm-design/src/main/java/in/newstally/ntmdesign/NtmDesignTheme.kt"

if not test_path.is_file() or not theme_path.is_file():
    raise SystemExit("Required NTM design test or theme source is missing.")

test = test_path.read_text(encoding="utf-8")
theme = theme_path.read_text(encoding="utf-8")
if 'const val NtmDesignVersion = "2.0.0"' not in theme:
    raise SystemExit("The NTM design source is not version 2.0.0; refusing to rewrite the test.")
old = 'assertEquals("1.0.0", NtmDesignVersion)'
new = 'assertEquals("2.0.0", NtmDesignVersion)'
if test.count(old) == 1:
    test_path.write_text(test.replace(old, new, 1), encoding="utf-8")
elif test.count(new) == 1:
    print("NTM design version assertion is already up to date.")
else:
    raise SystemExit("Expected exactly one stale NTM design version assertion.")
assert new in test_path.read_text(encoding="utf-8")
print("Updated NtmDesignTokensTest to assert NTM UI 2 version 2.0.0.")
