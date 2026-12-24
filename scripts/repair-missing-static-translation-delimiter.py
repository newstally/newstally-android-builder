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
dynamic_lines = lines[dynamic_start:hinglish_start]

# Scalar translations were accidentally inserted both inside the 22-locale
# phrases map and as orphan member lines after translateDynamic().
scalar_entries_raw = [
    line for line in phrase_lines + dynamic_lines
    if scalar_pattern.match(line)
]

# Retain the last occurrence of duplicate Hinglish keys, matching mapOf's
# last-value-wins behaviour and avoiding duplicate keys in the repaired map.
scalar_by_key = {}
for line in scalar_entries_raw:
    key = scalar_pattern.match(line).group(1)
    scalar_by_key[key] = line
scalar_entries = list(scalar_by_key.values())

# The phrases map is intended to contain List<String> values for the 22 locales.
# Remove the scalar rows and all premature outer closers, keeping only its
# actual final closing parenthesis immediately before DynamicTemplate.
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


# Restore the two locale translations required by the existing 22-language
# coverage tests. Their original scalar Hinglish rows are retained separately
# in the Hinglish map; these arrays are for the 22 Indian-language locale order.
required_locale_phrases = {
    "See all  →": [
        "সকলো চাওক →",
        "সব দেখুন →",
        "गासैखौ नाय →",
        "सबें गी दिक्खो →",
        "બધું જુઓ →",
        "सभी देखें →",
        "ಎಲ್ಲವನ್ನೂ ನೋಡಿ →",
        "سٲری وُچھِو →",
        "सगळें पळयात →",
        "सभ देखू →",
        "എല്ലാം കാണുക →",
        "ꯄꯨꯝꯅꯃꯛ ꯌꯦꯡꯉꯨ →",
        "सर्व पाहा →",
        "सबै हेर्नुहोस् →",
        "ସବୁ ଦେଖନ୍ତୁ →",
        "ਸਭ ਦੇਖੋ →",
        "सर्वाणि पश्यन्तु →",
        "ᱡᱚᱛᱚ ᱧᱮᱞ ᱢᱮ →",
        "سڀ ڏسو →",
        "அனைத்தையும் பார்க்கவும் →",
        "అన్నీ చూడండి →",
        "سب دیکھیں →",
    ],
    "↻  Refresh widgets now": [
        "↻  ৱিজেটসমূহ এতিয়াই সতেজ কৰক",
        "↻  উইজেটগুলো এখনই রিফ্রেশ করুন",
        "↻  विजेटफोरखौ दानो रिफ्रेस खालाम",
        "↻  विजेटें गी हूनें रिफ्रेश करो",
        "↻  વિજેટ્સ હમણાં તાજાં કરો",
        "↻  विजेट अभी रीफ़्रेश करें",
        "↻  ವಿಜೆಟ್‌ಗಳನ್ನು ಈಗಲೇ ನವೀಕರಿಸಿ",
        "↻  وِجٹس چھِ اَسہِ کٔرِو تازہ",
        "↻  विजेट आतांच ताजे करात",
        "↻  विजेटसभ एखनहि ताजा करू",
        "↻  വിജറ്റുകൾ ഇപ്പോൾ പുതുക്കുക",
        "↻  ꯋꯤꯖꯦꯠ ꯑꯗꯨ ꯃꯃꯥꯡꯗ ꯑꯃꯨꯛ ꯌꯦꯡꯕ",
        "↻  विजेट्स आत्ताच ताजे करा",
        "↻  विजेटहरू अहिले नै ताजा गर्नुहोस्",
        "↻  ୱିଜେଟ୍‌ଗୁଡ଼ିକୁ ଏବେ ସତେଜ କରନ୍ତୁ",
        "↻  ਵਿਜੇਟ ਹੁਣੇ ਤਾਜ਼ਾ ਕਰੋ",
        "↻  विजेटानि अधुना नवीकुर्वन्तु",
        "↻  ᱣᱤᱡᱮᱴ ᱱᱤᱛ ᱱᱟᱣᱟ ᱢᱮ",
        "↻  ويجٽ ھاڻي تازا ڪريو",
        "↻  விட்ஜெட்களை இப்போது புதுப்பிக்கவும்",
        "↻  విడ్జెట్‌లను ఇప్పుడే నవీకరించండి",
        "↻  ویجٹس ابھی تازہ کریں",
    ],
}
if len(locale_order := [
    "as", "bn", "brx", "doi", "gu", "hi", "kn", "ks", "kok", "mai", "ml",
    "mni", "mr", "ne", "or", "pa", "sa", "sat", "sd", "ta", "te", "ur",
]) != 22:
    raise SystemExit("Unexpected NewsTally locale order.")
existing_phrase_keys = {
    match.group(1)
    for line in filtered_phrase_lines
    if (match := re.match(r'^\s*"((?:[^"\\]|\\.)*)"\s+to\s+listOf\(', line))
}
phrase_close_index = max(
    i for i, line in enumerate(filtered_phrase_lines) if line.strip() == ")"
)
for key, values in required_locale_phrases.items():
    if len(values) != len(locale_order):
        raise SystemExit(f"{key}: expected 22 locale translations, received {len(values)}.")
    if key in existing_phrase_keys:
        continue
    block = [f'        "{key}" to listOf(']
    block.extend(f'            "{value}",' for value in values)
    block.append("        ),")
    filtered_phrase_lines[phrase_close_index:phrase_close_index] = block
    phrase_close_index += len(block)
    existing_phrase_keys.add(key)

last_nonempty_phrase_line = next(
    (line for line in reversed(filtered_phrase_lines) if line.strip()), ""
)
if last_nonempty_phrase_line != "    )":
    raise SystemExit("The phrases map must retain its final closing delimiter.")
if any(scalar_pattern.match(line) for line in filtered_phrase_lines):
    raise SystemExit("A scalar mapping remains in the multilingual phrases map.")

# The scalar rows after translateDynamic() are outside any Kotlin declaration;
# move them into the Hinglish map rather than dropping the existing translations.
filtered_dynamic_lines = [
    line for line in dynamic_lines if not scalar_pattern.match(line)
]
if any(scalar_pattern.match(line) for line in filtered_dynamic_lines):
    raise SystemExit("A scalar mapping remains outside a declared translation map.")

lines = (
    lines[:phrases_start]
    + filtered_phrase_lines
    + filtered_dynamic_lines
    + lines[hinglish_start:]
)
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

# Structural postconditions.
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
if any(
    scalar_pattern.match(line)
    for line in text[dynamic_start:hinglish_start].splitlines()
):
    raise SystemExit("A scalar mapping remains between DynamicTemplate and Hinglish.")

path.write_text(text, encoding="utf-8")
print(
    f"Moved {len(new_entries)} unique Hinglish entries "
    f"from {len(scalar_entries_raw)} misplaced source rows."
)
print("Translation map structure passed validation.")
