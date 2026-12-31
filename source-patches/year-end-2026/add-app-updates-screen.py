from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()

def replace_once(path, old, new, label):
    target = root / path
    source = target.read_text(encoding="utf-8")
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one match in {path}; found {count}")
    target.write_text(source.replace(old, new, 1), encoding="utf-8")

# Structured release notes returned by the custom updates Worker.
updater_path = "native-android/app/src/main/java/in/newstally/app/update/NativeAppUpdater.kt"
updater_file = root / updater_path
updater = updater_file.read_text(encoding="utf-8")
if "data class NewsTallyReleaseNote(" not in updater:
    insertion = '''data class NewsTallyReleaseNote(
    val id: String,
    val date: String,
    val title: String,
    val summary: String,
    val highlights: List<String>,
)

'''
    anchor = "data class NewsTallyUpdate("
    if updater.count(anchor) != 1:
        raise SystemExit("Could not find NewsTallyUpdate declaration.")
    updater = updater.replace(anchor, insertion + anchor, 1)
if "suspend fun releaseNotes()" not in updater:
    method = '''    suspend fun releaseNotes(): List<NewsTallyReleaseNote> = withContext(Dispatchers.IO) {
        val request = Request.Builder()
            .url("https://updates.newstally.in/v1/app/changelog")
            .header("Accept", "application/json")
            .header("Cache-Control", "no-cache")
            .build()
        client.newCall(request).execute().use { response ->
            if (!response.isSuccessful) throw IOException("Release notes returned HTTP " + response.code + ".")
            val payload = JSONObject(response.body?.string().orEmpty())
            val items = payload.optJSONArray("items") ?: org.json.JSONArray()
            (0 until items.length()).mapNotNull { index ->
                val item = items.optJSONObject(index) ?: return@mapNotNull null
                val highlights = item.optJSONArray("highlights") ?: org.json.JSONArray()
                NewsTallyReleaseNote(
                    id = item.optString("id"),
                    date = item.optString("date"),
                    title = item.optString("title"),
                    summary = item.optString("summary"),
                    highlights = (0 until highlights.length()).mapNotNull { n ->
                        highlights.optString(n).takeIf { it.isNotBlank() }
                    },
                )
            }
        }
    }

'''
    anchor = "    suspend fun downloadAndInstall(update: NewsTallyUpdate)"
    if updater.count(anchor) != 1:
        raise SystemExit("Could not find updater download method insertion point.")
    updater = updater.replace(anchor, method + anchor, 1)
updater_file.write_text(updater, encoding="utf-8")

# Give the existing Profile hub a real entry point for update checks and release notes.
hub_path = "native-android/app/src/main/java/in/newstally/app/ui/NativeProfileHub.kt"
replace_once(
    hub_path,
    "import androidx.compose.material.icons.filled.Tune",
    "import androidx.compose.material.icons.filled.Tune\nimport androidx.compose.material.icons.filled.SystemUpdate",
    "profile hub update icon import",
)
replace_once(
    hub_path,
    '''        ProfileHubGroup(
            title = "Library",
            links = listOf(
                ProfileHubLink("Saved & History", icon = Icons.Default.Bookmark, accent = Color(0xFF1769E0), destination = "library"),
                ProfileHubLink("Followed Topics", icon = Icons.Default.Tune, accent = Color(0xFF0F766E), destination = "topics"),
            ),
            onOpen = onOpen,
        )
        if (Build.VERSION.SDK_INT >= 35) {''',
    '''        ProfileHubGroup(
            title = "Library",
            links = listOf(
                ProfileHubLink("Saved & History", icon = Icons.Default.Bookmark, accent = Color(0xFF1769E0), destination = "library"),
                ProfileHubLink("Followed Topics", icon = Icons.Default.Tune, accent = Color(0xFF0F766E), destination = "topics"),
            ),
            onOpen = onOpen,
        )
        ProfileHubGroup(
            title = "NewsTally",
            links = listOf(
                ProfileHubLink("App updates", icon = Icons.Default.SystemUpdate, accent = Color(0xFF1769E0), destination = "app-updates"),
            ),
            onOpen = onOpen,
        )
        if (Build.VERSION.SDK_INT >= 35) {''',
    "profile app updates entry",
)

# Connect the new Profile link to its native screen.
ui_path = "native-android/app/src/main/java/in/newstally/app/ui/NewsTallyApp.kt"
replace_once(
    ui_path,
    "PROFILE, AUTHENT, DAYBOOK, YEAR_END, ARTICLE, AUTH, APPEARANCE, SETTINGS, ACCOUNT_EDIT",
    "PROFILE, AUTHENT, DAYBOOK, YEAR_END, APP_UPDATES, ARTICLE, AUTH, APPEARANCE, SETTINGS, ACCOUNT_EDIT",
    "AppTab update screen enum",
)
replace_once(
    ui_path,
    '''                                            "notifications" -> pushTab(AppTab.NOTIFICATIONS)
                                            "authent" -> if (Build.VERSION.SDK_INT >= 35) pushTab(AppTab.AUTHENT)''',
    '''                                            "notifications" -> pushTab(AppTab.NOTIFICATIONS)
                                            "app-updates" -> pushTab(AppTab.APP_UPDATES)
                                            "authent" -> if (Build.VERSION.SDK_INT >= 35) pushTab(AppTab.AUTHENT)''',
    "Profile app updates navigation",
)
replace_once(
    ui_path,
    '''                            AppTab.YEAR_END -> NativeYearEndEditionScreen(repository) { item ->
                                selectedArticle = item
                                articleOrigin = AppTab.YEAR_END
                                tab = AppTab.ARTICLE
                            }
                            AppTab.ASK -> AskNewsTallyScreen(repository)''',
    '''                            AppTab.YEAR_END -> NativeYearEndEditionScreen(repository) { item ->
                                selectedArticle = item
                                articleOrigin = AppTab.YEAR_END
                                tab = AppTab.ARTICLE
                            }
                            AppTab.APP_UPDATES -> NativeAppUpdatesScreen(activity.applicationContext)
                            AppTab.ASK -> AskNewsTallyScreen(repository)''',
    "App updates screen route",
)
replace_once(
    ui_path,
    "tab == AppTab.DAYBOOK || tab == AppTab.YEAR_END || tab == AppTab.VIDEOS",
    "tab == AppTab.DAYBOOK || tab == AppTab.YEAR_END || tab == AppTab.APP_UPDATES || tab == AppTab.VIDEOS",
    "bottom nav update selection",
)

screen = '''package `in`.newstally.app.ui

import android.content.Context
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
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
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.launch
import `in`.newstally.app.update.NativeAppUpdater
import `in`.newstally.app.update.NewsTallyReleaseNote
import `in`.newstally.app.update.NewsTallyUpdate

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
            modifier = Modifier.fillMaxWidth().height(58.dp).padding(horizontal = 4.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            IconButton(onClick = { if (subpageBack != null) subpageBack() else openDrawer() }) {
                Icon(
                    if (subpageBack != null) Icons.AutoMirrored.Filled.ArrowBack else Icons.Default.Menu,
                    contentDescription = if (subpageBack != null) "Back" else "Open menu",
                    tint = MaterialTheme.colorScheme.onSurface,
                )
            }
            Column(Modifier.weight(1f)) {
                NTText("App updates", fontWeight = FontWeight.ExtraBold, fontSize = 18.sp)
                NTText("NewsTally releases and announcements", fontSize = 10.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            Icon(Icons.Default.SystemUpdate, contentDescription = null, tint = MaterialTheme.colorScheme.primary)
        }
        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.6f))
        LazyColumn(
            modifier = Modifier.fillMaxSize(),
            contentPadding = PaddingValues(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            item(key = "update-check") {
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(20.dp),
                    colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                ) {
                    Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                        NTText("Check your NewsTally version", fontWeight = FontWeight.Bold, fontSize = 16.sp)
                        NTText(
                            "Updates are checked against the official NewsTally release manifest. Downloads keep the publisher certificate check.",
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            fontSize = 12.sp,
                        )
                        Button(
                            enabled = !checking && !installing,
                            onClick = {
                                scope.launch {
                                    checking = true
                                    status = ""
                                    update = null
                                    try {
                                        update = updater.check()
                                        notes = updater.releaseNotes()
                                        status = if (update == null) "No newer update was found." else "A new update is available."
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
                            if (checking) CircularProgressIndicator(modifier = Modifier.padding(end = 8.dp).height(16.dp), strokeWidth = 2.dp)
                            NTText("Check for updates", fontWeight = FontWeight.Bold, color = Color.White)
                        }
                        if (status.isNotBlank()) {
                            NTText(status, fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                        update?.let { available ->
                            NTText("NewsTally ${available.version}", fontSize = 14.sp, fontWeight = FontWeight.Bold)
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
                                NTText("Install update", fontWeight = FontWeight.Bold)
                            }
                        }
                    }
                }
            }
            item(key = "release-notes-heading") {
                NTText("Release notes", fontWeight = FontWeight.ExtraBold, fontSize = 18.sp)
            }
            if (notes.isEmpty()) {
                item(key = "release-notes-empty") {
                    NTText("No release notes are available right now.", fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
            } else {
                items(notes, key = { it.id.ifBlank { it.title } }) { note ->
                    Card(
                        modifier = Modifier.fillMaxWidth(),
                        shape = RoundedCornerShape(18.dp),
                        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                    ) {
                        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                            NTText(note.date, fontSize = 10.sp, color = MaterialTheme.colorScheme.primary, fontWeight = FontWeight.Bold)
                            NTText(note.title, fontSize = 15.sp, fontWeight = FontWeight.ExtraBold)
                            NTText(note.summary, fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            note.highlights.forEach { highlight ->
                                NTText("•  " + highlight, fontSize = 12.sp)
                            }
                        }
                    }
                }
            }
        }
    }
}
'''
screen_path = root / "native-android/app/src/main/java/in/newstally/app/ui/NativeAppUpdatesScreen.kt"
screen_path.parent.mkdir(parents=True, exist_ok=True)
screen_path.write_text(screen, encoding="utf-8")

print("Added a Profile-linked App updates screen with Worker release notes, live update checks and the existing verified download flow.")
