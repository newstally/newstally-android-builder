#!/usr/bin/env python3
"""Apply reader accessibility preferences to a private NTM UI 2 Android checkout."""
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()

def read(rel):
    path = root / rel
    if not path.is_file():
        raise SystemExit(f"Required source file is missing: {rel}")
    return path, path.read_text(encoding="utf-8")

def write(path, content):
    path.write_text(content, encoding="utf-8")

def replace_once(text, old, new, label):
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return text.replace(old, new, 1)

# Persist reader spacing separately from the existing font-size preference.
p, s = read("native-android/app/src/main/java/in/newstally/app/settings/NativeSettingsStore.kt")
s = replace_once(
    s,
    '    private val readerTextScaleKey = stringPreferencesKey("reader_text_scale")\n',
    '    private val readerTextScaleKey = stringPreferencesKey("reader_text_scale")\n'
    '    private val readerComfortModeKey = booleanPreferencesKey("reader_comfort_mode")\n',
    "reader comfort preference key",
)
old_scale_methods = '''    suspend fun setReaderTextScale(context: Context, scale: Float) {
        context.nativeSettings.edit { it[readerTextScaleKey] = scale.coerceIn(0.9f, 1.4f).toString() }
    }

'''
new_scale_methods = old_scale_methods + '''    suspend fun readerComfortMode(context: Context): Boolean =
        context.nativeSettings.data.first()[readerComfortModeKey] ?: false

    suspend fun setReaderComfortMode(context: Context, enabled: Boolean) {
        context.nativeSettings.edit { it[readerComfortModeKey] = enabled }
    }

'''
s = replace_once(s, old_scale_methods, new_scale_methods, "reader comfort DataStore methods")
write(p, s)

# Expose a saved comfort-spacing toggle in the article reader, while keeping
# the existing text-scale, offline, translation, speech and bookmark behavior.
p, s = read("native-android/app/src/main/java/in/newstally/app/ui/NewsTallyApp.kt")
s = replace_once(
    s,
    '    var textScale by remember(selected?.id) { mutableStateOf(1f) }\n',
    '    var textScale by remember(selected?.id) { mutableStateOf(1f) }\n'
    '    var comfortableReading by remember(selected?.id) { mutableStateOf(false) }\n',
    "article reader comfort state",
)
s = replace_once(
    s,
    '        textScale = runCatching { NativeSettingsStore.readerTextScale(context) }.getOrDefault(1f)\n',
    '        textScale = runCatching { NativeSettingsStore.readerTextScale(context) }.getOrDefault(1f)\n'
    '        comfortableReading = runCatching { NativeSettingsStore.readerComfortMode(context) }.getOrDefault(false)\n',
    "load persisted reader comfort mode",
)

reader_start = s.index("private fun ArticleScreen(")
body_start = s.index("private fun ArticleBodyContent(", reader_start)
if body_start <= reader_start:
    raise SystemExit("ArticleScreen / ArticleBodyContent structure could not be located.")
reader = s[reader_start:body_start]

old_touch = 'modifier = Modifier.size(32.dp).clip(CircleShape).background(MaterialTheme.colorScheme.surfaceVariant),'
if reader.count(old_touch) != 2:
    raise SystemExit(f"Reader font controls: expected two 32dp controls, found {reader.count(old_touch)}.")
reader = reader.replace(old_touch, 'modifier = Modifier.size(48.dp).clip(CircleShape).background(MaterialTheme.colorScheme.surfaceVariant),')

old_chip_anchor = '''                                Spacer(Modifier.weight(1f))
                                IconButton(
                                    onClick = {
                                        textScale = (textScale - 0.1f).coerceAtLeast(0.9f)'''
new_chip_anchor = '''                                Spacer(Modifier.weight(1f))
                                FilterChip(
                                    selected = comfortableReading,
                                    onClick = {
                                        val next = !comfortableReading
                                        comfortableReading = next
                                        scope.launch { NativeSettingsStore.setReaderComfortMode(context, next) }
                                    },
                                    label = { NTText("Comfort", fontSize = 11.sp, fontWeight = FontWeight.SemiBold) },
                                    modifier = Modifier.heightIn(min = 48.dp),
                                )
                                IconButton(
                                    onClick = {
                                        textScale = (textScale - 0.1f).coerceAtLeast(0.9f)'''
reader = replace_once(reader, old_chip_anchor, new_chip_anchor, "reader comfort toggle")
reader = replace_once(
    reader,
    "ArticleBodyContent(bodyText, textScale)",
    "ArticleBodyContent(bodyText, textScale, comfortableReading)",
    "pass reader comfort preference to body",
)
s = s[:reader_start] + reader + s[body_start:]

body_start = s.index("private fun ArticleBodyContent(")
body = s[body_start:]
body = replace_once(
    body,
    "private fun ArticleBodyContent(rawBody: String, textScale: Float = 1f) {",
    "private fun ArticleBodyContent(rawBody: String, textScale: Float = 1f, comfortableReading: Boolean = false) {",
    "reader body comfort parameter",
)
body = replace_once(
    body,
    "Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {",
    "Column(verticalArrangement = Arrangement.spacedBy(if (comfortableReading) 16.dp else 12.dp)) {",
    "reader paragraph rhythm",
)
body = body.replace("lineHeight = 26.sp,", "lineHeight = if (comfortableReading) 30.sp else 26.sp,")
body = replace_once(
    body,
    "lineHeight = 27.sp * textScale,",
    "lineHeight = (if (comfortableReading) 31.sp else 27.sp) * textScale,",
    "reader paragraph line height",
)
body = replace_once(
    body,
    "style = MaterialTheme.typography.bodyLarge, lineHeight = 26.sp)",
    "style = MaterialTheme.typography.bodyLarge, lineHeight = if (comfortableReading) 31.sp else 26.sp)",
    "reader list line height",
)
if "comfortableReading: Boolean = false" not in body or "if (comfortableReading) 31.sp else 27.sp" not in body:
    raise SystemExit("Reader comfort mode was not applied to the complete article body.")
s = s[:body_start] + body
write(p, s)

# Keep the native design contract accurate as the control becomes available.
p, s = read("native-android/docs/NTM_UI_2.md")
s = replace_once(
    s,
    "## Acceptance checks\n",
    "## Reader accessibility additions\n"
    "- Reader font scaling remains saved across articles and app restarts.\n"
    "- A separate comfortable-spacing preference persists in Android DataStore.\n"
    "- Reader A− / A+ controls and the spacing toggle meet a 48dp touch target.\n"
    "- Comfortable mode increases paragraph line height and vertical rhythm without changing article text.\n\n"
    "## Acceptance checks\n",
    "NTM reader accessibility documentation",
)
write(p, s)

# Static acceptance assertions: fail before commit on missing or partial edits.
store = (root / "native-android/app/src/main/java/in/newstally/app/settings/NativeSettingsStore.kt").read_text(encoding="utf-8")
app = (root / "native-android/app/src/main/java/in/newstally/app/ui/NewsTallyApp.kt").read_text(encoding="utf-8")
assert 'booleanPreferencesKey("reader_comfort_mode")' in store
assert "suspend fun readerComfortMode(context: Context): Boolean" in store
assert "suspend fun setReaderComfortMode(context: Context, enabled: Boolean)" in store
assert "FilterChip(" in app and "selected = comfortableReading" in app
assert "ArticleBodyContent(bodyText, textScale, comfortableReading)" in app
assert "if (comfortableReading) 31.sp else 27.sp" in app
print("Native reader accessibility patch applied; static assertions passed.")
