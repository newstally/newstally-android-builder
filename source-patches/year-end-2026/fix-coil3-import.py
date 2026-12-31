from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()
path = root / "native-android/app/src/main/java/in/newstally/app/ui/NativeYearEndEditionScreen.kt"
source = path.read_text(encoding="utf-8")
old = "import coil.compose.SubcomposeAsyncImage"
new = "import coil3.compose.SubcomposeAsyncImage"
if source.count(old) != 1:
    raise SystemExit("Expected exactly one old Coil v2 import.")
path.write_text(source.replace(old, new, 1), encoding="utf-8")
print("Updated the year-end screen to use the project's Coil 3 namespace.")
