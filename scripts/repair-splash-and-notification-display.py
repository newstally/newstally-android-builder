#!/usr/bin/env python3
"""Patch the private Kotlin Android source on the public CI runner.

Fixes:
- Render the original horizontal NewsTally wordmark on the Android 12+ splash,
  with safe insets so the ends of the wordmark are not clipped.
- Register the monochrome NewsTally icon as Firebase Messaging's default icon.
- Render article headlines with BigTextStyle so the full headline is visible
  when the notification shade entry is expanded.
This script is idempotent and only edits the temporary private source checkout.
"""
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("native-android")
manifest = root / "app/src/main/AndroidManifest.xml"
theme_files = [
    root / "app/src/main/res/values/themes.xml",
    root / "app/src/main/res/values-night/themes.xml",
]
notification = root / "app/src/main/java/in/newstally/app/notifications/NewsTallyMessagingService.kt"
wordmark = root / "app/src/main/res/drawable-nodpi/newstally_wordmark.png"
splash_drawable = root / "app/src/main/res/drawable/newstally_splash_logo.xml"

for required in (manifest, notification, wordmark,
                 root / "app/src/main/res/drawable/ic_notification.xml"):
    if not required.is_file():
        raise SystemExit(f"Required NewsTally Android source asset is missing: {required}")

# Check that the source logo is a readable PNG before referencing it at splash.
png_header = wordmark.read_bytes()[:24]
if len(png_header) != 24 or png_header[:8] != b"\x89PNG\r\n\x1a\n" or png_header[12:16] != b"IHDR":
    raise SystemExit("newstally_wordmark.png is not a valid PNG image.")
width = int.from_bytes(png_header[16:20], "big")
height = int.from_bytes(png_header[20:24], "big")
if width <= height or width < 500 or height < 80:
    raise SystemExit(f"Expected the original horizontal NewsTally wordmark; got {width}x{height}.")

# Use a dedicated splash drawable rather than the square launcher icon. The
# 24dp all-around inset reserves a safe area inside Android's splash icon mask.
splash_xml = """<?xml version="1.0" encoding="utf-8"?>
<inset xmlns:android="http://schemas.android.com/apk/res/android"
    android:drawable="@drawable/newstally_wordmark"
    android:insetLeft="24dp"
    android:insetTop="24dp"
    android:insetRight="24dp"
    android:insetBottom="24dp" />
"""
if splash_drawable.exists():
    existing = splash_drawable.read_text(encoding="utf-8")
    if existing != splash_xml:
        splash_drawable.write_text(splash_xml, encoding="utf-8")
else:
    splash_drawable.parent.mkdir(parents=True, exist_ok=True)
    splash_drawable.write_text(splash_xml, encoding="utf-8")

for theme_path in theme_files:
    if not theme_path.is_file():
        raise SystemExit(f"Android theme resource is missing: {theme_path}")
    theme_text = theme_path.read_text(encoding="utf-8")
    theme_text, theme_count = re.subn(
        r'(<item\s+name="windowSplashScreenAnimatedIcon"\s*>)@drawable/[^<]+(</item>)',
        r'\1@drawable/newstally_splash_logo\2',
        theme_text,
        count=1,
    )
    if theme_count != 1 and "@drawable/newstally_splash_logo" not in theme_text:
        raise SystemExit(f"Could not locate windowSplashScreenAnimatedIcon in {theme_path}.")
    if "@drawable/newstally_splash_logo" not in theme_text:
        raise SystemExit(f"Splash theme does not reference the full NewsTally wordmark: {theme_path}")
    theme_path.write_text(theme_text, encoding="utf-8")

# FCM displays background data-only messages through the app service. Keep the
# default metadata as a fallback as well, so the status-bar icon never falls
# back to the launcher image.
manifest_text = manifest.read_text(encoding="utf-8")
app_match = re.search(r"<application\b[^>]*>", manifest_text, flags=re.S)
if not app_match:
    raise SystemExit("Could not locate the Android application manifest element.")

metadata = [
    ('com.google.firebase.messaging.default_notification_icon',
     '@drawable/ic_notification'),
    ('com.google.firebase.messaging.default_notification_color',
     '@color/nt_blue'),
]
for name, resource in metadata:
    pattern = re.compile(
        r'<meta-data\b(?=[^>]*\bandroid:name="' + re.escape(name) +
        r'")[^>]*/>', re.S
    )
    canonical = (
        f'        <meta-data android:name="{name}" '
        f'android:resource="{resource}" />'
    )
    matches = list(pattern.finditer(manifest_text))
    if len(matches) > 1:
        raise SystemExit(f"Duplicate Firebase metadata entry: {name}")
    if matches:
        manifest_text = pattern.sub(canonical, manifest_text, count=1)
    else:
        pos = app_match.end()
        # Recalculate the application start in case an earlier metadata item
        # was inserted into the manifest text.
        app_match = re.search(r"<application\b[^>]*>", manifest_text, flags=re.S)
        pos = app_match.end()
        manifest_text = manifest_text[:pos] + "\n" + canonical + manifest_text[pos:]
        app_match = re.search(r"<application\b[^>]*>", manifest_text, flags=re.S)

manifest.write_text(manifest_text, encoding="utf-8")

# Ensure article notifications have a headline-only expanded body. The system
# must be able to show the entire headline without a generic summary replacing it.
service_text = notification.read_text(encoding="utf-8")
old_call = "showNotification(id, title, body, destination)"
new_call = "showNotification(id, title, body, destination, isArticleAlert)"
if old_call in service_text:
    service_text = service_text.replace(old_call, new_call, 1)
elif new_call not in service_text:
    raise SystemExit("Could not locate the notification display call.")

old_signature = (
    "private fun showNotification(id: String, title: String, body: String, destination: String) {"
)
new_signature = (
    "private fun showNotification(\n"
    "        id: String,\n"
    "        title: String,\n"
    "        body: String,\n"
    "        destination: String,\n"
    "        isArticleAlert: Boolean,\n"
    "    ) {"
)
if old_signature in service_text:
    service_text = service_text.replace(old_signature, new_signature, 1)
elif "isArticleAlert: Boolean" not in service_text:
    raise SystemExit("Could not locate the notification builder method signature.")

old_builder = """.setSmallIcon(R.drawable.ic_notification)
            .setContentTitle(title)
            .setPriority(NotificationCompat.PRIORITY_HIGH)"""
new_builder = """.setSmallIcon(R.drawable.ic_notification)
            .setContentTitle(if (isArticleAlert) "NewsTally" else title)
            .setPriority(NotificationCompat.PRIORITY_HIGH)"""
if old_builder in service_text:
    service_text = service_text.replace(old_builder, new_builder, 1)
elif '.setContentTitle(if (isArticleAlert) "NewsTally" else title)' not in service_text:
    raise SystemExit("Could not locate the notification content title configuration.")

old_style = """        if (body.isNotBlank()) {
            builder.setContentText(body)
                .setStyle(NotificationCompat.BigTextStyle().bigText(body))
        }"""
new_style = """        if (isArticleAlert) {
            // Keep the app identity in the title and put the complete headline
            // in BigTextStyle. Android may shorten the collapsed preview, but
            // the expanded notification shows the entire headline.
            builder.setContentText(title)
                .setStyle(
                    NotificationCompat.BigTextStyle()
                        .bigText(title)
                        .setBigContentTitle("NewsTally"),
                )
        } else if (body.isNotBlank()) {
            builder.setContentText(body)
                .setStyle(NotificationCompat.BigTextStyle().bigText(body))
        }"""
if old_style in service_text:
    service_text = service_text.replace(old_style, new_style, 1)
elif "NotificationCompat.BigTextStyle()" not in service_text or ".bigText(title)" not in service_text:
    raise SystemExit("Could not locate the notification body style configuration.")

if '.setSmallIcon(R.drawable.ic_notification)' not in service_text:
    raise SystemExit("NewsTally's monochrome small icon is not assigned.")
if "isArticleAlert: Boolean" not in service_text or ".bigText(title)" not in service_text:
    raise SystemExit("Full-headline notification behavior did not apply.")

notification.write_text(service_text, encoding="utf-8")

# Validate the three edited Android XML resources are well-formed.
for path in (manifest, *theme_files, splash_drawable):
    ET.parse(path)
print(f"Validated full wordmark splash asset ({width}x{height}) in light and dark themes, Firebase fallback icon, and expanded full-headline notification.")
