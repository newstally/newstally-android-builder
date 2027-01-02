#!/usr/bin/env python3
"""
Apply NewsTally Android 3.00.53 — Review & Polish on top of PR #109 (v3.00.52):
Preserves 100% of Daybook B2 API, 2026 Year-End Edition, Cloudflare Updates Worker,
Notifications Center v50, and v51 De-Clutter + Offline Static Pages.

Fixes found while auditing 3.00.52:
1. Move YearEndEditionPromoCard below TOP STORY Hero lead & make it compact so Home
   opens cleanly with single-line greeting + lead story above the fold.
2. Remove duplicate "App updates" group from NativeProfileHub.kt and wire Settings ->
   "App Updates" directly to NativeAppUpdatesScreen (with Cloudflare Worker release notes).
3. NativeAppUpdatesScreen.kt:
   - Separate updater.check() from releaseNotes() so notes failure never falsely fails update check.
   - Fix stretched CircularProgressIndicator (height(16.dp) -> size(16.dp)).
   - Fix bottom padding (16.dp -> bottom = 96.dp) and header trailing icon padding.
   - Strip noisy subtitles/filler text; show current installed BuildConfig.VERSION_NAME.
4. NativeYearEndEditionScreen.kt:
   - Remove repeated "A special NewsTally edition" header subtitle and duplicate
     "The year in stories" intro block.
   - Fix bottom nav overlap (bottom = 28.dp -> bottom = 96.dp).
5. Add v3.00.52 and v3.00.53 entries to built-in Changelog in NativeSupportScreens.kt.
"""
from __future__ import annotations

import pathlib
import sys


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"Expected exactly 1 match for {label}, found {count}")
    return text.replace(old, new, 1)


APP_UPDATES_SCREEN_KT = r'''package `in`.newstally.app.ui

import android.content.Context
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Menu
import androidx.compose.material.icons.filled.SystemUpdate
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import `in`.newstally.app.BuildConfig
import `in`.newstally.app.update.NativeAppUpdater
import `in`.newstally.app.update.NewsTallyReleaseNote
import `in`.newstally.app.update.NewsTallyUpdate
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.launch

@Composable
fun NativeAppUpdatesScreen(context: Context) {
    val updater = remember(context) { NativeAppUpdater(context.applicationContext) }
    val openDrawer = LocalOpenNavigationDrawer.current
    val subpageBack = LocalSubpageBack.current
    val scope = rememberCoroutineScope()
    var notes by remember { mutableStateOf(emptyList<NewsTallyReleaseNote>()) }
    var update by remember { mutableStateOf<NewsTallyUpdate?>(null) }
    var checking by remember { mutableStateOf(false) }
    var installing by remember { mutableStateOf(false) }
    var status by remember { mutableStateOf("") }

    LaunchedEffect(Unit) {
        runCatching { updater.releaseNotes() }.onSuccess { notes = it }
    }

    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        Row(
            modifier = Modifier.fillMaxWidth().height(58.dp).padding(start = 4.dp, end = 14.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            IconButton(onClick = { if (subpageBack != null) subpageBack() else openDrawer() }) {
                Icon(
                    if (subpageBack != null) Icons.AutoMirrored.Filled.ArrowBack else Icons.Default.Menu,
                    contentDescription = if (subpageBack != null) "Back" else "Open menu",
                    tint = MaterialTheme.colorScheme.onSurface,
                )
            }
            NTText(
                "App updates",
                fontWeight = FontWeight.ExtraBold,
                fontSize = 18.sp,
                modifier = Modifier.weight(1f),
            )
            Icon(
                Icons.Default.SystemUpdate,
                contentDescription = null,
                tint = MaterialTheme.colorScheme.primary,
                modifier = Modifier.size(20.dp),
            )
        }
        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.6f))
        LazyColumn(
            modifier = Modifier.fillMaxSize(),
            contentPadding = PaddingValues(start = 16.dp, top = 16.dp, end = 16.dp, bottom = 96.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            item(key = "update-check") {
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(18.dp),
                    colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                    border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.65f)),
                    elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                ) {
                    Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            NTText("NewsTally", translate = false, fontWeight = FontWeight.ExtraBold, fontSize = 16.sp, modifier = Modifier.weight(1f))
                            NTText(
                                "v${BuildConfig.VERSION_NAME}",
                                translate = false,
                                color = MaterialTheme.colorScheme.primary,
                                fontWeight = FontWeight.Bold,
                                fontSize = 12.sp,
                            )
                        }
                        Button(
                            enabled = !checking && !installing,
                            onClick = {
                                scope.launch {
                                    checking = true
                                    status = ""
                                    update = null
                                    try {
                                        update = updater.check()
                                        status = if (update == null) "You’re on the latest version." else "NewsTally ${update?.version} is available."
                                        runCatching { updater.releaseNotes() }.onSuccess { notes = it }
                                    } catch (cancelled: CancellationException) {
                                        throw cancelled
                                    } catch (_: Exception) {
                                        status = "Could not check for updates."
                                    } finally {
                                        checking = false
                                    }
                                }
                            },
                            shape = CircleShape,
                        ) {
                            if (checking) {
                                CircularProgressIndicator(
                                    modifier = Modifier.size(16.dp),
                                    strokeWidth = 2.dp,
                                    color = Color.White,
                                )
                                Spacer(Modifier.width(8.dp))
                            }
                            NTText("Check for updates", fontWeight = FontWeight.Bold, color = Color.White)
                        }
                        if (status.isNotBlank()) {
                            NTText(status, translate = false, fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                        update?.let { available ->
                            OutlinedButton(
                                enabled = !installing,
                                onClick = {
                                    scope.launch {
                                        installing = true
                                        try {
                                            updater.downloadAndInstall(available)
                                        } catch (cancelled: CancellationException) {
                                            throw cancelled
                                        } catch (_: Exception) {
                                            status = "The official update page could not be opened."
                                        } finally {
                                            installing = false
                                        }
                                    }
                                },
                                shape = CircleShape,
                            ) {
                                NTText("Download v${available.version}", translate = false, fontWeight = FontWeight.Bold)
                            }
                        }
                    }
                }
            }
            item(key = "release-notes-heading") {
                NTText(
                    "RELEASE NOTES",
                    fontSize = 11.sp,
                    letterSpacing = 0.6.sp,
                    fontWeight = FontWeight.ExtraBold,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    modifier = Modifier.padding(start = 4.dp, top = 4.dp),
                )
            }
            if (notes.isEmpty()) {
                item(key = "release-notes-empty") {
                    NTText("No release notes available right now.", fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
            } else {
                items(notes, key = { it.id.ifBlank { it.title } }) { note ->
                    Card(
                        modifier = Modifier.fillMaxWidth(),
                        shape = RoundedCornerShape(16.dp),
                        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.6f)),
                        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                    ) {
                        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
                            NTText(note.date, translate = false, fontSize = 10.sp, color = MaterialTheme.colorScheme.primary, fontWeight = FontWeight.Bold)
                            NTText(note.title, translate = false, fontSize = 15.sp, fontWeight = FontWeight.ExtraBold)
                            if (note.summary.isNotBlank()) {
                                NTText(note.summary, translate = false, fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                            note.highlights.forEach { highlight ->
                                NTText("•  $highlight", translate = false, fontSize = 12.sp)
                            }
                        }
                    }
                }
            }
        }
    }
}
'''


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_android_v53.py <source_repo_dir>")
    root = pathlib.Path(sys.argv[1])
    ui = root / "native-android/app/src/main/java/in/newstally/app/ui"

    # 1. Replace NativeAppUpdatesScreen.kt with bug-fixed, clean version
    (ui / "NativeAppUpdatesScreen.kt").write_text(APP_UPDATES_SCREEN_KT, encoding="utf-8")

    # 2. Remove duplicate "App updates" group from NativeProfileHub.kt
    hub_path = ui / "NativeProfileHub.kt"
    hub = hub_path.read_text(encoding="utf-8")
    hub = replace_once(
        hub,
        "import androidx.compose.material.icons.filled.SystemUpdate\n",
        "",
        "NativeProfileHub unused SystemUpdate import",
    )
    hub = replace_once(
        hub,
        '''        ProfileHubGroup(
            title = "NewsTally",
            links = listOf(
                ProfileHubLink("App updates", icon = Icons.Default.SystemUpdate, accent = Color(0xFF1769E0), destination = "app-updates"),
            ),
            onOpen = onOpen,
        )
''',
        "",
        "NativeProfileHub duplicate App updates group",
    )
    hub_path.write_text(hub, encoding="utf-8")

    # 3. Wire Settings -> "App Updates" directly to NativeAppUpdatesScreen (no duplicate in-row check)
    acc_path = ui / "NativeAccountAndSettingsScreens.kt"
    acc = acc_path.read_text(encoding="utf-8")
    old_upd_row = '''                    SettingsActionRow(Icons.Default.SystemUpdate, "Check for Updates", "v${BuildConfig.VERSION_NAME}") {
                        scope.launch {
                            busy = true
                            try {
                                availableUpdate = updater.check()
                                isError = false
                                message = if (availableUpdate != null) "NewsTally ${availableUpdate?.version} is available!" else "You're on the latest version."
                            } catch (e: Exception) {
                                isError = true
                                message = e.message ?: "Update check failed."
                            } finally { busy = false }
                        }
                    }
                    availableUpdate?.let { upd ->
                        SettingsDivider()
                        SettingsActionRow(Icons.Default.SystemUpdate, "Download NewsTally ${upd.version}", "") {
                            scope.launch { runCatching { updater.downloadAndInstall(upd) } }
                        }
                    }'''
    new_upd_row = '''                    SettingsActionRow(Icons.Default.SystemUpdate, "App Updates", "v${BuildConfig.VERSION_NAME}") {
                        onOpenDestination("app-updates")
                    }'''
    acc = replace_once(acc, old_upd_row, new_upd_row, "Settings App Updates route")
    acc_path.write_text(acc, encoding="utf-8")

    # 4. Polish NativeYearEndEditionScreen.kt (compact Home promo card, dedupe text, bottom = 96.dp)
    ye_path = ui / "NativeYearEndEditionScreen.kt"
    ye = ye_path.read_text(encoding="utf-8")
    old_promo = '''        Box(
            modifier = Modifier
                .background(Brush.linearGradient(listOf(Color(0xFF0C1830), Color(0xFF173F79), Color(0xFF145C79))))
                .padding(horizontal = 18.dp, vertical = 17.dp),
        ) {
            Column(verticalArrangement = Arrangement.spacedBy(7.dp)) {
                YearEndLabel("A special NewsTally edition", color = Color(0xFFB9D5FF), fontSize = 10.sp, fontWeight = FontWeight.ExtraBold)
                YearEndLabel("2026 Year-End Edition", color = Color.White, fontSize = 21.sp, fontWeight = FontWeight.ExtraBold)
                YearEndLabel("Stories from the NewsTally 2026 archive", color = Color(0xFFE0EAF8), fontSize = 12.sp, maxLines = 2)
                YearEndLabel("Explore the 2026 archive", color = Color(0xFFB9D5FF), fontSize = 12.sp, fontWeight = FontWeight.Bold)
            }
        }'''
    new_promo = '''        Row(
            modifier = Modifier
                .background(Brush.linearGradient(listOf(Color(0xFF0C1830), Color(0xFF173F79), Color(0xFF145C79))))
                .padding(horizontal = 16.dp, vertical = 13.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                YearEndLabel("2026 Year-End Edition", color = Color.White, fontSize = 15.sp, fontWeight = FontWeight.ExtraBold, maxLines = 1)
                YearEndLabel("Explore the 2026 archive", color = Color(0xFFB9D5FF), fontSize = 11.sp, fontWeight = FontWeight.SemiBold, maxLines = 1)
            }
            Text("→", color = Color(0xFFB9D5FF), fontSize = 18.sp, fontWeight = FontWeight.Bold)
        }'''
    ye = replace_once(ye, old_promo, new_promo, "Compact YearEndEditionPromoCard")
    ye = replace_once(
        ye,
        '''            Column(Modifier.weight(1f)) {
                YearEndLabel("2026 Year-End Edition", fontSize = 17.sp, fontWeight = FontWeight.ExtraBold, maxLines = 1)
                YearEndLabel("A special NewsTally edition", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 10.sp)
            }''',
        '            YearEndLabel("2026 Year-End Edition", fontSize = 17.sp, fontWeight = FontWeight.ExtraBold, maxLines = 1, modifier = Modifier.weight(1f))',
        "YearEnd header subtitle removal",
    )
    ye = replace_once(
        ye,
        'contentPadding = PaddingValues(start = 16.dp, top = 14.dp, end = 16.dp, bottom = 28.dp),',
        'contentPadding = PaddingValues(start = 16.dp, top = 14.dp, end = 16.dp, bottom = 96.dp),',
        "YearEnd bottom nav padding fix",
    )
    ye = replace_once(
        ye,
        '''            item(key = "year-end-intro") {
                Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    YearEndLabel("Stories published by NewsTally in 2026.", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 12.sp)
                    YearEndLabel("The year in stories", fontSize = 19.sp, fontWeight = FontWeight.ExtraBold)
                }
            }
''',
        '',
        "YearEnd duplicate intro removal",
    )
    ye_path.write_text(ye, encoding="utf-8")

    # 5. Move YearEndEditionPromoCard below TOP STORY Hero lead in NewsTallyApp.kt
    app_path = ui / "NewsTallyApp.kt"
    app = app_path.read_text(encoding="utf-8")
    old_top_promo = '''                if (category == "All") {
                    item(key = "year-end-2026-promo") {
                        YearEndEditionPromoCard(
                            modifier = Modifier.padding(horizontal = 16.dp, vertical = 10.dp),
                            onClick = onOpenYearEnd,
                        )
                    }
                }
                item(key = "home-pulse-header") {'''
    app = replace_once(
        app,
        old_top_promo,
        '                item(key = "home-pulse-header") {',
        "Remove YearEnd promo from above Home greeting",
    )
    anchor_after_hero = '''                        EditorialHeroCard(
                            article = leadHome,
                            relativeTime = timeLabel(leadHome.publishedAt),
                            onArticle = ::openHomeArticle,
                        )
                    }
                }'''
    new_after_hero = '''                        EditorialHeroCard(
                            article = leadHome,
                            relativeTime = timeLabel(leadHome.publishedAt),
                            onArticle = ::openHomeArticle,
                        )
                    }
                }
                if (category == "All") {
                    item(key = "year-end-2026-promo") {
                        YearEndEditionPromoCard(
                            modifier = Modifier.padding(horizontal = 16.dp, vertical = 8.dp),
                            onClick = onOpenYearEnd,
                        )
                    }
                }'''
    app = replace_once(app, anchor_after_hero, new_after_hero, "Place compact YearEnd promo below TOP STORY")
    app_path.write_text(app, encoding="utf-8")

    # 6. Update built-in Changelog in NativeSupportScreens.kt
    sup_path = ui / "NativeSupportScreens.kt"
    sup = sup_path.read_text(encoding="utf-8")
    sup = replace_once(
        sup,
        '''                StaticSection(
                    "v3.00.51 — Minimal Aesthetic & Offline Pages",''',
        '''                StaticSection(
                    "v3.00.53 — Home Above-the-Fold & Updates Polish",
                    "Moved the compact 2026 Year-End banner below TOP STORY, unified App Updates inside Settings with Cloudflare release notes, fixed update-check error isolation and loading spinner, and fixed bottom navigation padding on Year-End & Updates screens.",
                ),
                StaticSection(
                    "v3.00.52 — Daybook B2 API & 2026 Year-End Edition",
                    "Switched Daybook editions to the live Backblaze B2-backed API (api.newstally.in/daybook/editions), added the 2026 Year-End Edition archive reader, and integrated updates.newstally.in release checks.",
                ),
                StaticSection(
                    "v3.00.51 — Minimal Aesthetic & Offline Pages",''',
        "Built-in changelog v52/v53 entries",
    )
    sup_path.write_text(sup, encoding="utf-8")

    print("Applied NewsTally Android 3.00.53 (v3.00.52 Audit Fixes & Polish) successfully.")


if __name__ == "__main__":
    main()
