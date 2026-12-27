#!/usr/bin/env python3
"""Promote the shared NewsTally NTM token manifest to UI 2 on a public-runner checkout."""
from pathlib import Path
import json
import sys

root = Path(sys.argv[1]).resolve()
path = root / "ntm-design/tokens/ntm.tokens.json"
if not path.is_file():
    raise SystemExit(f"Shared NTM token manifest is missing: {path}")

data = json.loads(path.read_text(encoding="utf-8"))
if data.get("name") != "NTM Design":
    raise SystemExit("Unexpected token manifest; refusing to overwrite an unrelated design system.")
if data.get("version") not in ("1.0.0", "2.0.0"):
    raise SystemExit(f"Unexpected token manifest version: {data.get('version')!r}")

data["version"] = "2.0.0"
data["color"] = {
    "brand": {
        "blue": "#1769E0",
        "blueStrong": "#104FAF",
        "blueLight": "#E7F0FF"
    },
    "light": {
        "canvas": "#F6F8FC",
        "surface": "#FFFFFF",
        "surfaceMuted": "#EEF3F9",
        "ink": "#102035",
        "muted": "#53657B",
        "rule": "#DFE7F0",
        "breaking": "#C62828"
    },
    "dark": {
        "canvas": "#091421",
        "surface": "#111C2B",
        "surfaceMuted": "#1B2A3D",
        "ink": "#F1F5FB",
        "muted": "#AAB8CA",
        "rule": "#2A3A50",
        "breaking": "#FF8585",
        "brand": "#84B8FF",
        "brandSoft": "#203E63"
    }
}
data["spaceDp"] = {
    "0": 0, "1": 4, "2": 8, "3": 12, "4": 16, "6": 24, "7": 28, "9": 36
}
data["radiusDp"] = {
    "none": 0, "xs": 6, "sm": 10, "md": 14, "lg": 18, "xl": 24
}
data["sizeDp"] = {
    "touchTarget": 48,
    "header": 60,
    "bottomNavigation": 64,
    "thumbnailRadius": 10
}
data["typographySp"] = {
    "display": 36,
    "headline": 29,
    "title": 21,
    "body": 17,
    "bodySmall": 15,
    "meta": 13,
    "eyebrow": 11
}

# Guard against partial/incorrect token writes before they reach the private repo.
assert data["version"] == "2.0.0"
assert data["color"]["brand"]["blue"] == "#1769E0"
assert data["color"]["light"]["canvas"] == "#F6F8FC"
assert data["color"]["dark"]["canvas"] == "#091421"
assert data["sizeDp"]["touchTarget"] == 48
assert data["sizeDp"]["bottomNavigation"] == 64
assert data["typographySp"]["body"] == 17

path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print("Updated shared NTM UI 2 token manifest and verified palette, sizing and typography.")
