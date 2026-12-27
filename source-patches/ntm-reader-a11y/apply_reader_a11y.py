#!/usr/bin/env python3
"""Apply the reader accessibility follow-up to the staged private Android source."""
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()
path = root / "native-android/app/src/main/java/in/newstally/app/ui/NewsTallyApp.kt"
if not path.is_file():
    raise SystemExit("Native NewsTally app source was not found.")
source = path.read_text(encoding="utf-8")

old = """                                IconButton(
                                    onClick = {
                                        textScale = (textScale - 0.1f).coerceAtLeast(0.9f)
                                        scope.launch { NativeSettingsStore.setReaderTextScale(context, textScale) }
                                    },
                                    modifier = Modifier.size(32.dp).clip(CircleShape).background(MaterialTheme.colorScheme.surfaceVariant),
                                ) {
                                    NTText("A−", color = MaterialTheme.colorScheme.onSurface, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                }
                                IconButton(
                                    onClick = {
                                        textScale = (textScale + 0.1f).coerceAtMost(1.4f)
                                        scope.launch { NativeSettingsStore.setReaderTextScale(context, textScale) }
                                    },
                                    modifier = Modifier.size(32.dp).clip(CircleShape).background(MaterialTheme.colorScheme.surfaceVariant),
                                ) {
                                    NTText("A+", color = MaterialTheme.colorScheme.onSurface, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                }"""
new = """                                IconButton(
                                    onClick = {
                                        textScale = (textScale - 0.1f).coerceAtLeast(0.9f)
                                        scope.launch { NativeSettingsStore.setReaderTextScale(context, textScale) }
                                    },
                                    modifier = Modifier.size(48.dp).clip(CircleShape).background(MaterialTheme.colorScheme.surfaceVariant),
                                ) {
                                    NTText("A−", color = MaterialTheme.colorScheme.onSurface, fontSize = 12.sp, fontWeight = FontWeight.Bold)
                                }
                                IconButton(
                                    onClick = {
                                        textScale = (textScale + 0.1f).coerceAtMost(1.4f)
                                        scope.launch { NativeSettingsStore.setReaderTextScale(context, textScale) }
                                    },
                                    modifier = Modifier.size(48.dp).clip(CircleShape).background(MaterialTheme.colorScheme.surfaceVariant),
                                ) {
                                    NTText("A+", color = MaterialTheme.colorScheme.onSurface, fontSize = 12.sp, fontWeight = FontWeight.Bold)
                                }"""
count = source.count(old)
if count != 1:
    raise SystemExit(f"Reader control block anchor expected once, found {count}")
source = source.replace(old, new, 1)
if "Modifier.size(48.dp).clip(CircleShape).background(MaterialTheme.colorScheme.surfaceVariant)" not in source:
    raise SystemExit("48dp reader touch-target validation failed")
path.write_text(source, encoding="utf-8")
print("Reader accessibility patch applied: A-/A+ controls now have 48dp touch targets.")
