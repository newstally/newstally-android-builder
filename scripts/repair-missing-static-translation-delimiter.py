#!/usr/bin/env python3
"""Repair malformed mixed translation maps in the bundled Android UI copy.

The private source is fetched into the temporary public CI runner. This script
only restructures existing translations; it does not alter their wording.
No private application source is committed to this public repository.
"""
from pathlib import Path
import re
import sys

path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
    "native-android/app/src/main/java/in/newstally/app/ui/NativeStaticTranslations.kt"
)
if not path.is_file():
    raise SystemExit(f"Native static translations source not found: {path}")

lines = path.read_text(encoding="utf-8").splitlines()
phrases_start = next((i for i, line in enumerate(lines) if "private val phrases:" in line), -1)
dynamic_start = next((i for i, line in enumerate(lines) if "private data class DynamicTemplate(" in line), -1)
hinglish_start = next((i for i, line in enumerate(lines) if "private val hinglish = mapOf(" in line), -1)
if min(phrases_start, dynamic_start, hinglish_start) < 0:
    raise SystemExit("Could not locate the phrases, DynamicTemplate and Hinglish declarations.")
if not phrases_start < dynamic_start < hinglish_start:
    raise SystemExit("Unexpected translation declaration order.")

scalar_pattern = re.compile(r'^\s*"((?:[^"\\]|\\.)*)"\s+to\s+"((?:[^"\\]|\\.)*)",?$')
phrase_lines = lines[phrases_start:dynamic_start]
scalar_entries = [line for line in phrase_lines if scalar_pattern.match(line)]

# The phrases map is intended to contain List<String> values for the 22 locales.
# A batch of Hinglish String values was accidentally mixed into it.
if not scalar_entries:
    print("No misplaced scalar translations remain in the phrases map.")
else:
    scalar_keys = [scalar_pattern.match(line).group(1) for line in scalar_entries]
    if len(scalar_keys) != len(set(scalar_keys)):
        raise SystemExit("Misplaced Hinglish block contains duplicate source keys.")

# Remove only premature four-space map closers inside phrases; keep its final
# closing parenthesis immediately before DynamicTemplate.
outer_closes = [i for i, line in enumerate(phrase_lines) if line == "    )"]
if not outer_closes:
    raise SystemExit("The phrases map closing delimiter was not found.")
final_close = outer_closes[-1]
filtered_phrase_lines = []
for i, line in enumerate(phrase_lines):
    if scalar_pattern.match(line):
        continue
    if line == "    )" and i != final_close:
        continue
    filtered_phrase_lines.append(line)

if not filtered_phrase_lines or filtered_phrase_lines[-1] != "    )":
    raise SystemExit("The phrases map must retain its final closing delimiter.")
if any(scalar_pattern.match(line) for line in filtered_phrase_lines):
    raise SystemExit("Scalar Hinglish values still remain inside the phrases map.")

lines = lines[:phrases_start] + filtered_phrase_lines + lines[dynamic_start:]
hinglish_start = next(i for i, line in enumerate(lines) if "private val hinglish = mapOf(" in line)
hinglish_end = next(
    (i for i in range(hinglish_start + 1, len(lines)) if lines[i] == "    )"),
    -1,
)
if hinglish_end < 0:
    raise SystemExit("The Hinglish map closing delimiter was not found.")

existing_keys = {
    match.group(1)
    for line in lines[hinglish_start + 1:hinglish_end]
    if (match := scalar_pattern.match(line))
}
new_entries = []
for line in scalar_entries:
    key = scalar_pattern.match(line).group(1)
    if key not in existing_keys:
        new_entries.append(line)
        existing_keys.add(key)

lines = lines[:hinglish_start + 1] + new_entries + lines[hinglish_start + 1:]
text = "\n".join(lines) + "\n"

# Structural postconditions: the locale map closes before DynamicTemplate, all
# multilingual values remain list-based, and the Hinglish map has unique keys.
phrases_start = text.index("    private val phrases:")
dynamic_start = text.index("    private data class DynamicTemplate(")
phrases_text = text[phrases_start:dynamic_start]
if len(re.findall(r"(?m)^    \)$", phrases_text)) != 1:
    raise SystemExit("Expected exactly one phrases-map closing delimiter.")
if any(scalar_pattern.match(line) for line in phrases_text.splitlines()):
    raise SystemExit("A scalar mapping remains in the multilingual phrases map.")

hinglish_start = text.index("    private val hinglish = mapOf(")
translate_start = text.index("    fun translate(")
hinglish_text = text[hinglish_start:translate_start]
keys = [
    scalar_pattern.match(line).group(1)
    for line in hinglish_text.splitlines()
    if scalar_pattern.match(line)
]
if len(keys) != len(set(keys)):
    raise SystemExit("Hinglish map contains duplicate keys after repair.")
if not new_entries and scalar_entries:
    print("Misplaced Hinglish entries were already present in the Hinglish map.")
else:
    print(f"Moved {len(new_entries)} scalar Hinglish entries into the Hinglish map.")
path.write_text(text, encoding="utf-8")
print("Translation map structure passed validation.")
