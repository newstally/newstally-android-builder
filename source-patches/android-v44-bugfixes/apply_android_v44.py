#!/usr/bin/env python3
"""
NewsTally Android 3.00.44 — Functional & UI/UX Bug Fixes for v3.00.43 suite:
  1. NativeNewsAudioManager.kt:
     - Call engine.language/setSpeechRate/speak on main thread (fixes silent TTS drops).
     - Show "Translating audio..." state while translating non-English speech.
     - Skip translation when text has no Latin letters.
     - Check POST_NOTIFICATIONS on Android 13+, use real media drawable icons (not 0),
       and call updateNotification() on completion/error so notification never gets stuck.
  2. DailyOfflinePackWorker.kt:
     - Add replace=true (ExistingPeriodicWorkPolicy.UPDATE) so Wi-Fi toggle reschedules immediately.
  3. NativeOfflineAndHistoryStore.kt:
     - Collapsible compact Offline Pack & Reading Goal card (fixes cramped Library UI).
     - Separate Goal chips row (3/5/10 + Recap) to prevent text squeezing on 360dp phones.
     - Wire DailyOfflinePackWorker.schedule(context, replace = true) on Wi-Fi toggle.
  4. NativeDiscoveryScreens.kt (NativeLibraryScreen):
     - Move NativeOfflinePackCard inside LazyColumn header for smooth full-screen scrolling.
     - Add "+ New" folder chip + custom folder delete chip.
     - Fix empty folder message ("No stories in '<folder>' yet").
  5. NativeVideoPlayer.kt:
     - Observe NativeDataSaverPrefs.modeFlow reactively.
     - Fix ON_RESUME Data Saver bypass (must check allowDataPlay).
  6. NativeAppearanceScreen.kt:
     - Load persisted Data Saver mode on mount + add statusBarsPadding/navigationBarsPadding.
  7. NativeHighlightsAndPdf.kt:
     - Make NativeHighlightNoteDialog vertically scrollable (fixes keyboard clipping).
     - Dynamic briefY in shareStoryCard9x16 (fixes title/summary overlap).
     - Two-tone NewsTally blue wordmark + cache pruning in shareWeeklyRecapCard.
     - Decode HTML entities in exportArticleAsPdf via Html.fromHtml.
  8. NativeShareSheet.kt:
     - Clean header crowding by moving "Card 1:1" into scrollable quick-action chip row.
     - Trigger onShared() + haptic feedback cleanly on quick-copy actions.
"""
from __future__ import annotations

import pathlib
import sys


def replace_once(path: pathlib.Path, old: str, new: str, label: str) -> None:
    src = path.read_text(encoding="utf-8")
    if new in src:
        print(f"[v44] skip (already patched): {label}")
        return
    c = src.count(old)
    if c != 1:
        raise RuntimeError(f"[v44] {label}: expected 1 anchor in {path.name}, found {c}")
    path.write_text(src.replace(old, new, 1), encoding="utf-8")
    print(f"[v44] patched: {label}")


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: apply_android_v44.py <newstallyv1_dir>", file=sys.stderr)
        return 2
    root = pathlib.Path(sys.argv[1]).resolve()
    java = root / "native-android/app/src/main/java/in/newstally/app"

    # 1) NativeNewsAudioManager.kt
    audio = java / "audio/NativeNewsAudioManager.kt"
    replace_once(
        audio,
        "import android.os.Build\nimport android.speech.tts.TextToSpeech",
        """import android.Manifest
import android.content.pm.PackageManager
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.speech.tts.TextToSpeech
import androidx.core.content.ContextCompat""",
        "AudioManager main-thread & permission imports",
    )
    replace_once(
        audio,
        """            .setVisibility(NotificationCompat.VISIBILITY_PUBLIC)
            .addAction(0, if (s.playing) "Pause" else "Play", togglePi)
        if (s.total > 1) builder.addAction(0, "Next", nextPi)
        builder.addAction(0, "Close", stopPi)
        runCatching { NotificationManagerCompat.from(ctx).notify(NOTIF_ID, builder.build()) }""",
        """            .setVisibility(NotificationCompat.VISIBILITY_PUBLIC)
            .addAction(
                if (s.playing) android.R.drawable.ic_media_pause else android.R.drawable.ic_media_play,
                if (s.playing) "Pause" else "Play",
                togglePi,
            )
        if (s.total > 1) builder.addAction(android.R.drawable.ic_media_next, "Next", nextPi)
        builder.addAction(android.R.drawable.ic_menu_close_clear_cancel, "Close", stopPi)
        val canNotify = Build.VERSION.SDK_INT < 33 ||
            ContextCompat.checkSelfPermission(ctx, Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED
        if (canNotify) {
            runCatching { NotificationManagerCompat.from(ctx).notify(NOTIF_ID, builder.build()) }
        }""",
        "AudioManager real icons & POST_NOTIFICATIONS check",
    )
    replace_once(
        audio,
        """                                } else {
                                    _state.value = _state.value.copy(playing = false, subtitle = "Briefing complete")
                                }""",
        """                                } else {
                                    _state.value = _state.value.copy(playing = false, subtitle = "Briefing complete")
                                    updateNotification()
                                }""",
        "AudioManager updateNotification on completion",
    )
    replace_once(
        audio,
        """                            if (utteranceId == expected) {
                                _state.value = _state.value.copy(playing = false, error = "Audio playback interrupted")
                            }""",
        """                            if (utteranceId == expected) {
                                _state.value = _state.value.copy(playing = false, error = "Audio playback interrupted")
                                updateNotification()
                            }""",
        "AudioManager updateNotification on error",
    )
    replace_once(
        audio,
        """        audioScope.launch {
            val ctx = appContextRef
            val spoken = if (tl != "en" && ctx != null) {
                runCatching { NativeGlobalTranslator.translateLongText(ctx, rawSpoken, tl) }.getOrDefault(rawSpoken)
            } else rawSpoken
            if (token != sessionToken) return@launch
            val locale = pickLocaleForText(spoken)
            runCatching { engine.language = locale }
            runCatching { engine.setSpeechRate(_state.value.rate) }
            runCatching { engine.speak(spoken, TextToSpeech.QUEUE_FLUSH, null, "nt_${token}_$idx") }
        }""",
        """        val needsTranslation = tl != "en" && rawSpoken.any { it in 'a'..'z' || it in 'A'..'Z' }
        if (needsTranslation) {
            _state.value = _state.value.copy(subtitle = "Translating audio…")
        }
        audioScope.launch {
            val ctx = appContextRef
            val spoken = if (needsTranslation && ctx != null) {
                runCatching { NativeGlobalTranslator.translateLongText(ctx, rawSpoken, tl) }.getOrDefault(rawSpoken)
            } else rawSpoken
            if (token != sessionToken) return@launch
            Handler(Looper.getMainLooper()).post {
                if (token != sessionToken) return@post
                val locale = pickLocaleForText(spoken)
                runCatching { engine.language = locale }
                runCatching { engine.setSpeechRate(_state.value.rate) }
                _state.value = _state.value.copy(
                    subtitle = if (queue.size > 1) "Briefing ${idx + 1} of ${queue.size}" else item.category.ifBlank { "Listening" },
                )
                updateNotification()
                runCatching { engine.speak(spoken, TextToSpeech.QUEUE_FLUSH, null, "nt_${token}_$idx") }
            }
        }""",
        "AudioManager main-thread TTS + translating subtitle",
    )

    # 2) DailyOfflinePackWorker.kt: support replace=true on Wi-Fi toggle
    worker = java / "data/DailyOfflinePackWorker.kt"
    replace_once(
        worker,
        """        fun schedule(context: Context) {
            val appCtx = context.applicationContext
            val wifiOnly = NativeOfflineAndHistoryStore.wifiOnly(appCtx)
            val constraints = Constraints.Builder()
                .setRequiredNetworkType(if (wifiOnly) NetworkType.UNMETERED else NetworkType.CONNECTED)
                .setRequiresBatteryNotLow(true)
                .build()
            val req = PeriodicWorkRequestBuilder<DailyOfflinePackWorker>(24, TimeUnit.HOURS)
                .setInitialDelay(initialDelayToMorningMinutes(), TimeUnit.MINUTES)
                .setConstraints(constraints)
                .setBackoffCriteria(BackoffPolicy.EXPONENTIAL, 15, TimeUnit.MINUTES)
                .build()
            runCatching {
                WorkManager.getInstance(appCtx)
                    .enqueueUniquePeriodicWork(UNIQUE_NAME, ExistingPeriodicWorkPolicy.KEEP, req)
            }
        }""",
        """        fun schedule(context: Context, replace: Boolean = false) {
            val appCtx = context.applicationContext
            val wifiOnly = NativeOfflineAndHistoryStore.wifiOnly(appCtx)
            val constraints = Constraints.Builder()
                .setRequiredNetworkType(if (wifiOnly) NetworkType.UNMETERED else NetworkType.CONNECTED)
                .setRequiresBatteryNotLow(true)
                .build()
            val req = PeriodicWorkRequestBuilder<DailyOfflinePackWorker>(24, TimeUnit.HOURS)
                .setInitialDelay(initialDelayToMorningMinutes(), TimeUnit.MINUTES)
                .setConstraints(constraints)
                .setBackoffCriteria(BackoffPolicy.EXPONENTIAL, 15, TimeUnit.MINUTES)
                .build()
            runCatching {
                WorkManager.getInstance(appCtx)
                    .enqueueUniquePeriodicWork(
                        UNIQUE_NAME,
                        if (replace) ExistingPeriodicWorkPolicy.UPDATE else ExistingPeriodicWorkPolicy.KEEP,
                        req,
                    )
            }
        }""",
        "DailyOfflinePackWorker replace policy support",
    )

    # 3) NativeOfflineAndHistoryStore.kt: collapsible compact card + clean Goal chips row + Wi-Fi reschedule
    off = java / "data/NativeOfflineAndHistoryStore.kt"
    replace_once(
        off,
        """    var saving by remember { mutableStateOf(false) }
    var status by remember { mutableStateOf("") }
    var searchQuery by remember { mutableStateOf("") }""",
        """    var saving by remember { mutableStateOf(false) }
    var status by remember { mutableStateOf("") }
    var searchQuery by remember { mutableStateOf("") }
    var expanded by remember { mutableStateOf(false) }
    var goal by remember { mutableIntStateOf(streak.dailyGoal) }""",
        "OfflinePackCard collapsible state",
    )
    replace_once(
        off,
        """            var goal by remember { mutableIntStateOf(streak.dailyGoal) }
            val progress = (streak.readToday.toFloat() / goal.coerceAtLeast(1).toFloat()).coerceIn(0f, 1f)
            LinearProgressIndicator(progress = { progress }, modifier = Modifier.fillMaxWidth())
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                NTText("Goal: ${streak.readToday}/$goal · ${streak.weekTotal} this week", fontSize = 11.sp, color = MaterialTheme.colorScheme.onSurfaceVariant, modifier = Modifier.weight(1f))
                listOf(3, 5, 10).forEach { target ->
                    FilterChip(
                        selected = goal == target,
                        onClick = { goal = target; NativeOfflineAndHistoryStore.setDailyGoal(context, target) },
                        label = { NTText("$target", translate = false, fontSize = 10.sp) },
                    )
                }
                TextButton(onClick = { shareWeeklyRecapCard(context, streak.streakDays, streak.weekTotal, goal) }) {
                    NTText("Recap", fontSize = 11.sp)
                }
            }
            Row(verticalAlignment = Alignment.CenterVertically) {
                NTText("Auto-save on Wi-Fi only", style = MaterialTheme.typography.labelMedium, modifier = Modifier.weight(1f))
                Switch(
                    checked = wifiOnly,
                    onCheckedChange = {
                        wifiOnly = it
                        NativeOfflineAndHistoryStore.setWifiOnly(context, it)
                    },
                )
            }""",
        """            val progress = (streak.readToday.toFloat() / goal.coerceAtLeast(1).toFloat()).coerceIn(0f, 1f)
            LinearProgressIndicator(progress = { progress }, modifier = Modifier.fillMaxWidth())
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                NTText(
                    "Goal: ${streak.readToday}/$goal · ${streak.weekTotal} this week",
                    fontSize = 11.sp,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    modifier = Modifier.weight(1f),
                )
                TextButton(onClick = { shareWeeklyRecapCard(context, streak.streakDays, streak.weekTotal, goal) }) {
                    NTText("Recap", fontSize = 11.sp)
                }
                TextButton(onClick = { expanded = !expanded }) {
                    NTText(if (expanded) "Hide" else "Manage", fontSize = 11.sp)
                }
            }
            if (expanded) {
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    NTText("Daily goal:", fontSize = 11.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    listOf(3, 5, 10).forEach { target ->
                        FilterChip(
                            selected = goal == target,
                            onClick = { goal = target; NativeOfflineAndHistoryStore.setDailyGoal(context, target) },
                            label = { NTText("$target", translate = false, fontSize = 10.sp) },
                        )
                    }
                }
                Row(verticalAlignment = Alignment.CenterVertically) {
                    NTText("Auto-save on Wi-Fi only", style = MaterialTheme.typography.labelMedium, modifier = Modifier.weight(1f))
                    Switch(
                        checked = wifiOnly,
                        onCheckedChange = {
                            wifiOnly = it
                            NativeOfflineAndHistoryStore.setWifiOnly(context, it)
                            DailyOfflinePackWorker.schedule(context, replace = true)
                        },
                    )
                }
            }""",
        "OfflinePackCard clean Goal chips & Wi-Fi reschedule",
    )
    replace_once(
        off,
        """            if (packCount > 0) {
                OutlinedTextField(""",
        """            if (expanded && packCount > 0) {
                OutlinedTextField(""",
        "OfflinePackCard collapse search box when minimized",
    )

    # 4) NativeDiscoveryScreens.kt: move NativeOfflinePackCard into scrollable list, add +New folder & delete & clear empty message
    disc = java / "ui/NativeDiscoveryScreens.kt"
    replace_once(
        disc,
        """    var folderPickerArticle by remember { mutableStateOf<NewsArticle?>(null) }""",
        """    var folderPickerArticle by remember { mutableStateOf<NewsArticle?>(null) }
    var showCreateFolder by remember { mutableStateOf(false) }
    var newFolderName by remember { mutableStateOf("") }""",
        "LibraryScreen create folder state",
    )
    replace_once(
        disc,
        """        NativeBrandHeader("Your Library")
        NativeOfflinePackCard(appContext, repository, onOpenArticle)
        folderPickerArticle?.let { art ->
            NativeFolderPickerDialog(appContext, art, onDismiss = { folderPickerArticle = null }, onUpdated = { folderVersion++ })
        }""",
        """        NativeBrandHeader("Your Library")
        folderPickerArticle?.let { art ->
            NativeFolderPickerDialog(appContext, art, onDismiss = { folderPickerArticle = null }, onUpdated = { folderVersion++ })
        }
        if (showCreateFolder) {
            androidx.compose.material3.AlertDialog(
                onDismissRequest = { showCreateFolder = false },
                title = { NTText("New Folder") },
                text = {
                    androidx.compose.material3.OutlinedTextField(
                        value = newFolderName,
                        onValueChange = { if (it.length <= 28) newFolderName = it },
                        placeholder = { NTText("e.g. Budget 2026") },
                        singleLine = true,
                    )
                },
                confirmButton = {
                    androidx.compose.material3.Button(onClick = {
                        val cleaned = newFolderName.trim()
                        if (cleaned.isNotBlank()) {
                            NativeBookmarkFoldersStore.addFolder(appContext, cleaned)
                            activeFolder = cleaned
                            folderVersion++
                        }
                        newFolderName = ""
                        showCreateFolder = false
                    }) { NTText("Create") }
                },
                dismissButton = {
                    TextButton(onClick = { newFolderName = ""; showCreateFolder = false }) { NTText("Cancel") }
                },
            )
        }""",
        "LibraryScreen create folder dialog",
    )
    replace_once(
        disc,
        """                    androidx.compose.material3.FilterChip(
                        selected = activeFolder == folder,
                        onClick = { activeFolder = folder },
                        label = { NTText(folder, fontSize = 11.sp) },
                    )
                }
            }""",
        """                    androidx.compose.material3.FilterChip(
                        selected = activeFolder == folder,
                        onClick = { activeFolder = folder },
                        label = { NTText(folder, fontSize = 11.sp) },
                    )
                }
                androidx.compose.material3.FilterChip(
                    selected = false,
                    onClick = { showCreateFolder = true },
                    label = { NTText("+ New", fontSize = 11.sp) },
                )
                if (activeFolder != "All" && activeFolder !in listOf("Read Later", "Exams / UPSC", "Tech", "Finance")) {
                    TextButton(onClick = {
                        NativeBookmarkFoldersStore.deleteFolder(appContext, activeFolder)
                        activeFolder = "All"
                        folderVersion++
                    }) { NTText("Delete", fontSize = 11.sp, color = MaterialTheme.colorScheme.error) }
                }
            }""",
        "LibraryScreen +New & Delete custom folder chips",
    )
    replace_once(
        disc,
        """        when {
            loading -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator() }
            mode == "videos" && savedVideos.isEmpty() -> NativeEmptyState("No saved videos yet")
            mode != "videos" && current.isEmpty() -> NativeEmptyState(if (mode == "saved") "No saved articles yet" else "No reading history yet")
            mode == "videos" -> LazyColumn(contentPadding = PaddingValues(bottom = 92.dp)) {
                items(savedVideos, key = { it.id }) { video ->""",
        """        when {
            loading -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator() }
            mode == "videos" && savedVideos.isEmpty() -> LazyColumn(contentPadding = PaddingValues(bottom = 92.dp)) {
                item(key = "lib-offline-card-ev") { NativeOfflinePackCard(appContext, repository, onOpenArticle) }
                item { NativeEmptyState("No saved videos yet") }
            }
            mode != "videos" && current.isEmpty() -> LazyColumn(contentPadding = PaddingValues(bottom = 92.dp)) {
                item(key = "lib-offline-card-ea") { NativeOfflinePackCard(appContext, repository, onOpenArticle) }
                item {
                    NativeEmptyState(
                        if (mode == "saved") {
                            if (activeFolder != "All") "No stories in '$activeFolder' yet" else "No saved articles yet"
                        } else "No reading history yet"
                    )
                }
            }
            mode == "videos" -> LazyColumn(contentPadding = PaddingValues(bottom = 92.dp)) {
                item(key = "lib-offline-card-v") { NativeOfflinePackCard(appContext, repository, onOpenArticle) }
                items(savedVideos, key = { it.id }) { video ->""",
        "LibraryScreen scroll offline card & clear empty folder message",
    )
    replace_once(
        disc,
        """            else -> LazyColumn(contentPadding = PaddingValues(bottom = 92.dp)) {
                items(current, key = { it.id }) { article ->""",
        """            else -> LazyColumn(contentPadding = PaddingValues(bottom = 92.dp)) {
                item(key = "lib-offline-card-a") { NativeOfflinePackCard(appContext, repository, onOpenArticle) }
                items(current, key = { it.id }) { article ->""",
        "LibraryScreen scroll offline card above saved/history list",
    )

    # 5) NativeVideoPlayer.kt: reactive Data Saver + ON_RESUME fix
    video = java / "ui/NativeVideoPlayer.kt"
    replace_once(
        video,
        "import androidx.compose.runtime.getValue",
        "import androidx.compose.runtime.collectAsState\nimport androidx.compose.runtime.getValue",
        "VideoPlayer collectAsState import",
    )
    replace_once(
        video,
        """    val dataSaverBlocked = remember(videoUrl) { `in`.newstally.app.data.NativeDataSaverPrefs.isActive(context) }
    var allowDataPlay by remember(videoUrl) { mutableStateOf(!dataSaverBlocked) }""",
        """    val dataSaverMode by `in`.newstally.app.data.NativeDataSaverPrefs.modeFlow.collectAsState()
    LaunchedEffect(context) { `in`.newstally.app.data.NativeDataSaverPrefs.mode(context) }
    val dataSaverBlocked = remember(videoUrl, dataSaverMode) { `in`.newstally.app.data.NativeDataSaverPrefs.isActive(context) }
    var allowDataPlay by remember(videoUrl, dataSaverBlocked) { mutableStateOf(!dataSaverBlocked) }""",
        "VideoPlayer reactive Data Saver state",
    )
    replace_once(
        video,
        """                Lifecycle.Event.ON_RESUME -> if (isActive && !userPaused && !playbackError) exoPlayer.play()""",
        """                Lifecycle.Event.ON_RESUME -> if (isActive && allowDataPlay && !userPaused && !playbackError) exoPlayer.play()""",
        "VideoPlayer respect Data Saver on ON_RESUME",
    )

    # 6) NativeAppearanceScreen.kt: edge-to-edge padding + load Data Saver mode on mount
    app_scr = java / "ui/NativeAppearanceScreen.kt"
    replace_once(
        app_scr,
        "import androidx.compose.foundation.layout.padding",
        """import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding""",
        "AppearanceScreen system bars imports",
    )
    replace_once(
        app_scr,
        "import androidx.compose.runtime.collectAsState",
        "import androidx.compose.runtime.LaunchedEffect\nimport androidx.compose.runtime.collectAsState",
        "AppearanceScreen LaunchedEffect import",
    )
    replace_once(
        app_scr,
        """            .background(MaterialTheme.colorScheme.background)
            .verticalScroll(scroll)""",
        """            .background(MaterialTheme.colorScheme.background)
            .statusBarsPadding()
            .navigationBarsPadding()
            .verticalScroll(scroll)""",
        "AppearanceScreen edge-to-edge padding",
    )
    replace_once(
        app_scr,
        """        val dataSaverMode by `in`.newstally.app.data.NativeDataSaverPrefs.modeFlow.collectAsState()""",
        """        val dataSaverMode by `in`.newstally.app.data.NativeDataSaverPrefs.modeFlow.collectAsState()
        LaunchedEffect(context) { `in`.newstally.app.data.NativeDataSaverPrefs.mode(context) }""",
        "AppearanceScreen load saved Data Saver mode",
    )

    # 7) NativeHighlightsAndPdf.kt: scrollable dialog, dynamic 9:16 briefY, two-tone recap wordmark, HTML entity decode in PDF
    hl = java / "ui/NativeHighlightsAndPdf.kt"
    replace_once(
        hl,
        "import android.text.Layout",
        """import android.text.Html
import android.text.Layout
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll""",
        "HighlightsAndPdf imports",
    )
    replace_once(
        hl,
        """            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {""",
        """            Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {""",
        "HighlightsAndPdf scrollable dialog",
    )
    replace_once(
        hl,
        """            val full = article.body.ifBlank { article.description }
                .replace(Regex("<[^>]+>"), " ")
                .replace(Regex("[#*`]+"), "")
                .trim()""",
        """            val rawFull = article.body.ifBlank { article.description }
                .replace(Regex("[#*`]+"), "")
            val full = Html.fromHtml(rawFull, Html.FROM_HTML_MODE_COMPACT).toString().trim()""",
        "HighlightsAndPdf decode HTML entities in PDF",
    )
    replace_once(
        hl,
        """            c.save()
            c.translate(90f, 1140f)
            bl.draw(c)
            c.restore()""",
        """            val briefY = (520f + titleLayout.height + 64f).coerceIn(820f, 1280f)
            c.save()
            c.translate(90f, briefY)
            bl.draw(c)
            c.restore()""",
        "HighlightsAndPdf dynamic 9:16 briefY prevents overlap",
    )
    replace_once(
        hl,
        """        val brand = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.WHITE; textSize = 54f; typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD) }
        c.drawText("NewsTally", 84f, 130f, brand)""",
        """        val brand = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.WHITE; textSize = 54f; typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD) }
        c.drawText("News", 84f, 130f, brand)
        val rnW = brand.measureText("News")
        brand.color = Color.parseColor("#84B8FF")
        c.drawText("Tally", 84f + rnW, 130f, brand)""",
        "HighlightsAndPdf two-tone blue NewsTally logo on Recap",
    )
    replace_once(
        hl,
        """        val dir = File(context.cacheDir, "story_cards").apply { mkdirs() }
        val out = File(dir, "newstally-recap-${System.currentTimeMillis()}.png")""",
        """        val dir = File(context.cacheDir, "story_cards").apply { mkdirs() }
        dir.listFiles()?.sortedByDescending { it.lastModified() }?.drop(4)?.forEach { runCatching { it.delete() } }
        val out = File(dir, "newstally-recap-${System.currentTimeMillis()}.png")""",
        "HighlightsAndPdf prune old recap cards",
    )

    # 8) NativeShareSheet.kt: clean header + move Card 1:1 into quick-action chip row + onShared()
    share = java / "ui/NativeShareSheet.kt"
    replace_once(
        share,
        """                if (onQuoteCard != null) {
                    Surface(
                        onClick = { onDismiss(); onQuoteCard() },
                        shape = CircleShape,
                        color = MaterialTheme.colorScheme.surfaceVariant,
                    ) {
                        Row(
                            Modifier.padding(horizontal = 10.dp, vertical = 7.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(4.dp),
                        ) {
                            Icon(Icons.Default.FormatQuote, contentDescription = null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(14.dp))
                            NTText("Card", fontSize = 11.sp, fontWeight = FontWeight.Bold)
                        }
                    }
                }""",
        """                // Card 1:1 moved into scrollable quick-action row below preview to keep header spacious""",
        "ShareSheet declutter header row",
    )
    replace_once(
        share,
        """                Surface(
                    shape = CircleShape,
                    color = MaterialTheme.colorScheme.primaryContainer,
                    modifier = Modifier.clickable {
                        haptics.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                        onShared()
                        shareStoryCard9x16(context, article)
                        onDismiss()
                    },
                ) { NTText("Story 9:16", fontSize = 11.sp, fontWeight = FontWeight.Bold, color = MaterialTheme.colorScheme.primary, modifier = Modifier.padding(horizontal = 11.dp, vertical = 7.dp)) }""",
        """                if (onQuoteCard != null) {
                    Surface(
                        shape = CircleShape,
                        color = MaterialTheme.colorScheme.primaryContainer,
                        modifier = Modifier.clickable {
                            haptics.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                            onDismiss()
                            onQuoteCard()
                        },
                    ) { NTText("Quote 1:1", fontSize = 11.sp, fontWeight = FontWeight.Bold, color = MaterialTheme.colorScheme.primary, modifier = Modifier.padding(horizontal = 11.dp, vertical = 7.dp)) }
                }
                Surface(
                    shape = CircleShape,
                    color = MaterialTheme.colorScheme.primaryContainer,
                    modifier = Modifier.clickable {
                        haptics.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                        onShared()
                        shareStoryCard9x16(context, article)
                        onDismiss()
                    },
                ) { NTText("Story 9:16", fontSize = 11.sp, fontWeight = FontWeight.Bold, color = MaterialTheme.colorScheme.primary, modifier = Modifier.padding(horizontal = 11.dp, vertical = 7.dp)) }""",
        "ShareSheet add Quote 1:1 chip next to Story 9:16",
    )

    print("[v44] ALL Android functional & UI/UX bug fixes applied cleanly!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
