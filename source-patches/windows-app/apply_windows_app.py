#!/usr/bin/env python3
"""Ensure NewsTally.Windows.csproj maps Platform to RuntimeIdentifier cleanly."""
from pathlib import Path
import sys


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: apply_windows_app.py <private-repo-dir>", file=sys.stderr)
        return 2

    repo_dir = Path(sys.argv[1]).resolve()
    csproj_path = repo_dir / "native-windows" / "src" / "NewsTally.Windows" / "NewsTally.Windows.csproj"
    if not csproj_path.is_file():
        raise FileNotFoundError(f"Missing project file: {csproj_path}")

    original = csproj_path.read_text(encoding="utf-8")
    anchor = "    <RuntimeIdentifiers>win-x64;win-arm64</RuntimeIdentifiers>"
    if anchor not in original:
        raise ValueError("Expected <RuntimeIdentifiers> line not found in NewsTally.Windows.csproj")

    addition = (
        f"{anchor}\n"
        "    <RuntimeIdentifier Condition=\"'$(Platform)' == 'x64'\">win-x64</RuntimeIdentifier>\n"
        "    <RuntimeIdentifier Condition=\"'$(Platform)' == 'ARM64' Or '$(Platform)' == 'arm64'\">win-arm64</RuntimeIdentifier>"
    )

    if "RuntimeIdentifier Condition=\"'$(Platform)' == 'x64'\"" in original:
        print("Conditional RuntimeIdentifier mappings already present; no change needed.")
        return 0

    if original.count(anchor) != 1:
        raise ValueError("Expected exactly one <RuntimeIdentifiers> occurrence in NewsTally.Windows.csproj")

    updated = original.replace(anchor, addition, 1)
    csproj_path.write_text(updated, encoding="utf-8")
    print(f"Updated {csproj_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
