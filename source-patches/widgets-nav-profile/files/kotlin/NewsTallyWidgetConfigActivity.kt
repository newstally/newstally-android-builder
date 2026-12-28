package `in`.newstally.app.widgets

import android.appwidget.AppWidgetManager
import android.content.Intent
import android.os.Bundle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.appcompat.app.AppCompatActivity
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.AutoAwesome
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ColorFilter
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.glance.appwidget.GlanceAppWidgetManager
import `in`.newstally.app.R
import `in`.newstally.app.ui.NewsTallyTheme
import kotlinx.coroutines.launch

/**
 * Native Android widget configuration Activity opened automatically when a user:
 *  - places a NewsTally Search or Feed widget on their home screen, OR
 *  - long-presses an existing NewsTally widget and taps the Edit/Settings pencil icon.
 */
class NewsTallyWidgetConfigActivity : AppCompatActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setResult(RESULT_CANCELED)

        val appWidgetId = intent?.extras?.getInt(
            AppWidgetManager.EXTRA_APPWIDGET_ID,
            AppWidgetManager.INVALID_APPWIDGET_ID,
        ) ?: AppWidgetManager.INVALID_APPWIDGET_ID

        if (appWidgetId == AppWidgetManager.INVALID_APPWIDGET_ID) {
            finish()
            return
        }

        val info = AppWidgetManager.getInstance(this).getAppWidgetInfo(appWidgetId)
        val isSearchWidget = info?.provider?.className?.contains("SearchWidget", ignoreCase = true) == true
        val initialPrefs = NewsTallyWidgetPrefsStore.load(this, appWidgetId)

        setContent {
            NewsTallyTheme(themeMode = "system") {
                WidgetConfigScreen(
                    isSearchWidget = isSearchWidget,
                    initialPrefs = initialPrefs,
                    onCancel = { finish() },
                    onSave = { updated ->
                        NewsTallyWidgetPrefsStore.save(this, appWidgetId, updated)
                        val resultIntent = Intent().putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, appWidgetId)
                        setResult(RESULT_OK, resultIntent)
                        if (!isSearchWidget) {
                            NativeWidgetRefreshWorker.enqueueNow(this)
                        }
                        finish()
                    },
                    onUpdateGlance = { updated ->
                        NewsTallyWidgetPrefsStore.save(this, appWidgetId, updated)
                        val glanceManager = GlanceAppWidgetManager(this)
                        val glanceId = runCatching { glanceManager.getGlanceIdBy(appWidgetId) }.getOrNull()
                        if (glanceId != null) {
                            if (isSearchWidget) NewsTallySearchWidget().update(this, glanceId)
                            else NewsTallyLatestWidget().update(this, glanceId)
                        }
                    },
                )
            }
        }
    }
}

@Composable
private fun WidgetConfigScreen(
    isSearchWidget: Boolean,
    initialPrefs: NewsTallyWidgetPrefs,
    onCancel: () -> Unit,
    onSave: (NewsTallyWidgetPrefs) -> Unit,
    onUpdateGlance: suspend (NewsTallyWidgetPrefs) -> Unit,
) {
    var prefs by remember { mutableStateOf(initialPrefs) }
    val scope = rememberCoroutineScope()

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(MaterialTheme.colorScheme.background)
            .padding(top = 36.dp),
    ) {
        // Header bar
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 12.dp, vertical = 8.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            IconButton(onClick = onCancel) {
                Icon(Icons.Default.Close, contentDescription = "Cancel")
            }
            Column(modifier = Modifier.weight(1f)) {
                Text(
                    if (isSearchWidget) "Customize Search Widget" else "Customize Feed Widget",
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.ExtraBold,
                )
                Text(
                    "Changes apply to this widget",
                    style = MaterialTheme.typography.labelSmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            }
            Button(
                onClick = {
                    scope.launch {
                        runCatching { onUpdateGlance(prefs) }
                        onSave(prefs)
                    }
                },
                shape = CircleShape,
            ) {
                Icon(Icons.Default.Check, contentDescription = null, modifier = Modifier.size(16.dp))
                Spacer(Modifier.width(5.dp))
                Text("Save", fontWeight = FontWeight.Bold)
            }
        }

        // Live preview card (simulates home-screen wallpaper backdrop)
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 16.dp, vertical = 8.dp)
                .clip(RoundedCornerShape(20.dp))
                .background(Color(0xFFCBD5E1))
                .padding(16.dp),
            contentAlignment = Alignment.Center,
        ) {
            if (isSearchWidget) {
                SearchWidgetPreview(prefs)
            } else {
                FeedWidgetPreview(prefs)
            }
        }

        LazyColumn(
            modifier = Modifier.fillMaxSize(),
            contentPadding = androidx.compose.foundation.layout.PaddingValues(start = 16.dp, end = 16.dp, top = 8.dp, bottom = 36.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            if (!isSearchWidget) {
                item {
                    ConfigOptionGroup("Feed source") {
                        Row(
                            modifier = Modifier.horizontalScroll(rememberScrollState()),
                            horizontalArrangement = Arrangement.spacedBy(7.dp),
                        ) {
                            NewsTallyWidgetPrefsStore.feedCategories.forEach { cat ->
                                ChoicePill(
                                    label = if (cat == "All") "Top Stories" else cat,
                                    selected = prefs.feedCategory == cat,
                                    onClick = { prefs = prefs.copy(feedCategory = cat) },
                                )
                            }
                        }
                    }
                }
                item {
                    ConfigOptionGroup("Headlines count") {
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            NewsTallyWidgetPrefsStore.countOptions.forEach { count ->
                                ChoicePill(
                                    label = "$count stories",
                                    selected = prefs.articleCount == count,
                                    onClick = { prefs = prefs.copy(articleCount = count) },
                                )
                            }
                        }
                    }
                }
            }

            item {
                ConfigOptionGroup("Theme") {
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        NewsTallyWidgetPrefsStore.themeModes.forEach { (id, label) ->
                            ChoicePill(
                                label = label,
                                selected = prefs.themeMode == id,
                                onClick = { prefs = prefs.copy(themeMode = id) },
                            )
                        }
                    }
                }
            }

            item {
                ConfigOptionGroup("NT logo accent") {
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        NewsTallyWidgetPrefsStore.accentOptions.forEach { (id, label) ->
                            ChoicePill(
                                label = label,
                                selected = prefs.accent == id,
                                onClick = { prefs = prefs.copy(accent = id) },
                            )
                        }
                    }
                }
            }

            item {
                ConfigOptionGroup("Corner shape") {
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        NewsTallyWidgetPrefsStore.cornerOptions.forEach { (id, label) ->
                            ChoicePill(
                                label = label,
                                selected = prefs.cornerStyle == id,
                                onClick = { prefs = prefs.copy(cornerStyle = id) },
                            )
                        }
                    }
                }
            }

            item {
                ConfigOptionGroup("Background opacity") {
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        NewsTallyWidgetPrefsStore.opacityOptions.forEach { pct ->
                            ChoicePill(
                                label = "$pct%",
                                selected = prefs.opacityPercent == pct,
                                onClick = { prefs = prefs.copy(opacityPercent = pct) },
                            )
                        }
                    }
                }
            }

            item {
                Card(
                    shape = RoundedCornerShape(16.dp),
                    colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                    border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
                ) {
                    Column(modifier = Modifier.padding(horizontal = 14.dp, vertical = 6.dp)) {
                        if (isSearchWidget) {
                            ToggleRow("Show AI Ask shortcut", prefs.showAiButton) {
                                prefs = prefs.copy(showAiButton = it)
                            }
                        } else {
                            ToggleRow("Compact density", prefs.compact) {
                                prefs = prefs.copy(compact = it)
                            }
                            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.5f))
                            ToggleRow("Show category label", prefs.showCategory) {
                                prefs = prefs.copy(showCategory = it)
                            }
                            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.5f))
                            ToggleRow("Show timestamps", prefs.showTimestamp) {
                                prefs = prefs.copy(showTimestamp = it)
                            }
                            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.5f))
                            ToggleRow("Show refresh button", prefs.showRefreshButton) {
                                prefs = prefs.copy(showRefreshButton = it)
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun SearchWidgetPreview(prefs: NewsTallyWidgetPrefs) {
    val alpha = prefs.opacityPercent / 100f
    val bg = when (prefs.themeMode) {
        "dark" -> Color(0xFF121821).copy(alpha = alpha)
        "translucent" -> Color(0xFFF8FAFC).copy(alpha = 0.80f)
        else -> Color.White.copy(alpha = alpha)
    }
    val ink = if (prefs.themeMode == "dark") Color(0xFFF8FAFC) else Color(0xFF0F172A)
    val muted = if (prefs.themeMode == "dark") Color(0xFF94A3B8) else Color(0xFF64748B)
    val accent = when (prefs.accent) {
        "navy" -> Color(0xFF022470)
        "red" -> Color(0xFFDC2626)
        "monochrome" -> ink
        else -> Color(0xFF1769E0)
    }
    val corner = when (prefs.cornerStyle) { "soft" -> 12.dp; "rounded" -> 20.dp; else -> 28.dp }
    Surface(
        modifier = Modifier.fillMaxWidth().height(52.dp),
        shape = RoundedCornerShape(corner),
        color = bg,
    ) {
        Row(
            modifier = Modifier.fillMaxSize().padding(start = 14.dp, end = 10.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Image(
                painter = painterResource(
                    if (prefs.themeMode == "dark" && prefs.accent != "red") R.drawable.ic_nt_logo_white else R.drawable.ic_nt_logo_blue
                ),
                contentDescription = null,
                modifier = Modifier.size(24.dp),
                colorFilter = if (prefs.accent == "monochrome") ColorFilter.tint(ink) else if (prefs.accent == "red") ColorFilter.tint(accent) else null,
            )
            Spacer(Modifier.width(12.dp))
            Text(prefs.placeholderText, color = muted, fontSize = 14.sp, modifier = Modifier.weight(1f), maxLines = 1)
            if (prefs.showAiButton) {
                Box(
                    modifier = Modifier.size(32.dp).clip(CircleShape).background(accent.copy(alpha = 0.14f)),
                    contentAlignment = Alignment.Center,
                ) {
                    Icon(Icons.Default.AutoAwesome, contentDescription = null, tint = accent, modifier = Modifier.size(16.dp))
                }
                Spacer(Modifier.width(6.dp))
            }
            Icon(Icons.Default.Search, contentDescription = null, tint = ink, modifier = Modifier.size(20.dp))
        }
    }
}

@Composable
private fun FeedWidgetPreview(prefs: NewsTallyWidgetPrefs) {
    val alpha = prefs.opacityPercent / 100f
    val bg = when (prefs.themeMode) {
        "dark" -> Color(0xFF121821).copy(alpha = alpha)
        "translucent" -> Color(0xFFF8FAFC).copy(alpha = 0.80f)
        else -> Color.White.copy(alpha = alpha)
    }
    val ink = if (prefs.themeMode == "dark") Color(0xFFF8FAFC) else Color(0xFF0F172A)
    val muted = if (prefs.themeMode == "dark") Color(0xFF94A3B8) else Color(0xFF64748B)
    val accent = when (prefs.accent) {
        "navy" -> Color(0xFF022470)
        "red" -> Color(0xFFDC2626)
        "monochrome" -> ink
        else -> Color(0xFF1769E0)
    }
    val corner = when (prefs.cornerStyle) { "soft" -> 10.dp; "rounded" -> 18.dp; else -> 26.dp }
    Surface(
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(corner),
        color = bg,
    ) {
        Column(modifier = Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(if (prefs.compact) 5.dp else 8.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Image(
                    painter = painterResource(if (prefs.themeMode == "dark") R.drawable.ic_nt_logo_white else R.drawable.ic_nt_logo_blue),
                    contentDescription = null,
                    modifier = Modifier.size(20.dp),
                )
                Spacer(Modifier.width(7.dp))
                Text(
                    if (prefs.feedCategory == "All") "Top Stories" else prefs.feedCategory,
                    color = ink, fontWeight = FontWeight.Bold, fontSize = 14.sp, modifier = Modifier.weight(1f),
                )
                if (prefs.showRefreshButton) {
                    Icon(Icons.Default.Refresh, contentDescription = null, tint = muted, modifier = Modifier.size(16.dp))
                    Spacer(Modifier.width(8.dp))
                }
                Icon(Icons.Default.Settings, contentDescription = null, tint = muted, modifier = Modifier.size(15.dp))
            }
            HorizontalDivider(color = muted.copy(alpha = 0.25f))
            listOf(
                Triple("CRICKET", "4m ago", "India seals thrilling win in final over"),
                Triple("NATIONAL", "18m ago", "Key infrastructure bill clears Parliament"),
            ).forEach { (cat, time, title) ->
                Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
                    if (prefs.showCategory || prefs.showTimestamp) {
                        val line = listOfNotNull(cat.takeIf { prefs.showCategory }, time.takeIf { prefs.showTimestamp }).joinToString(" · ")
                        Text(line, color = if (prefs.showCategory) accent else muted, fontSize = 10.sp, fontWeight = FontWeight.Bold)
                    }
                    Text(title, color = ink, fontSize = if (prefs.compact) 12.sp else 13.sp, fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
                }
            }
        }
    }
}

@Composable
private fun ConfigOptionGroup(title: String, content: @Composable () -> Unit) {
    Column(verticalArrangement = Arrangement.spacedBy(7.dp)) {
        Text(title, style = MaterialTheme.typography.labelLarge, fontWeight = FontWeight.Bold)
        content()
    }
}

@Composable
private fun ChoicePill(label: String, selected: Boolean, onClick: () -> Unit) {
    Surface(
        modifier = Modifier.clickable(onClick = onClick),
        shape = CircleShape,
        color = if (selected) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.surfaceVariant,
        border = if (selected) null else BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
    ) {
        Text(
            label,
            modifier = Modifier.padding(horizontal = 12.dp, vertical = 7.dp),
            fontSize = 12.sp,
            fontWeight = FontWeight.Bold,
            color = if (selected) MaterialTheme.colorScheme.onPrimary else MaterialTheme.colorScheme.onSurface,
        )
    }
}

@Composable
private fun ToggleRow(label: String, checked: Boolean, onChange: (Boolean) -> Unit) {
    Row(
        modifier = Modifier.fillMaxWidth().padding(vertical = 4.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(label, modifier = Modifier.weight(1f), style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Medium)
        Switch(checked = checked, onCheckedChange = onChange)
    }
}
