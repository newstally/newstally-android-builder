package `in`.newstally.app.ui

import android.content.Context
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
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
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.AutoAwesome
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.TouchApp
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.luminance
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.glance.appwidget.updateAll
import `in`.newstally.app.R
import `in`.newstally.app.settings.NativeSettingsStore
import `in`.newstally.app.widgets.NativeWidgetRefreshWorker
import `in`.newstally.app.widgets.NewsTallyLatestWidget
import `in`.newstally.app.widgets.NewsTallySearchWidget
import kotlinx.coroutines.launch

@Composable
fun NativeWidgetSettingsScreen(context: Context) {
    val appContext = context.applicationContext
    val scope = rememberCoroutineScope()
    var articleCount by remember { mutableIntStateOf(3) }
    var saving by remember { mutableStateOf(false) }
    var refreshing by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf("") }
    val dark = MaterialTheme.colorScheme.background.luminance() < 0.5f

    LaunchedEffect(Unit) {
        articleCount = NativeSettingsStore.widgetArticleCount(appContext)
    }

    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        NativeBrandHeader()
        LazyColumn(
            modifier = Modifier.fillMaxSize(),
            contentPadding = androidx.compose.foundation.layout.PaddingValues(start = 16.dp, end = 16.dp, top = 14.dp, bottom = 92.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            item {
                Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    NTText("Home-screen widgets", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.ExtraBold)
                    NTText(
                        "Long-press any NewsTally widget on your home screen and tap Edit to customize its theme, feed source, opacity, corner shape & density individually.",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                }
            }
            item {
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(16.dp),
                    colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.5f)),
                    border = BorderStroke(1.dp, MaterialTheme.colorScheme.primary.copy(alpha = 0.25f)),
                ) {
                    Row(
                        modifier = Modifier.padding(12.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(10.dp),
                    ) {
                        Icon(Icons.Default.TouchApp, contentDescription = null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(20.dp))
                        NTText(
                            "Tip: Long-press the widget → tap the pencil icon to customize each widget right from your home screen.",
                            style = MaterialTheme.typography.bodySmall,
                            fontWeight = FontWeight.SemiBold,
                            color = MaterialTheme.colorScheme.onPrimaryContainer,
                        )
                    }
                }
            }
            item {
                // Google-style Search Widget mini preview
                Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    NTText("Search widget", style = MaterialTheme.typography.labelLarge, fontWeight = FontWeight.Bold)
                    Surface(
                        modifier = Modifier.fillMaxWidth().height(50.dp),
                        shape = CircleShape,
                        color = MaterialTheme.colorScheme.surface,
                        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
                    ) {
                        Row(
                            modifier = Modifier.fillMaxSize().padding(start = 14.dp, end = 10.dp),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            Image(
                                painter = painterResource(if (dark) R.drawable.ic_nt_logo_white else R.drawable.ic_nt_logo_blue),
                                contentDescription = null,
                                modifier = Modifier.size(24.dp),
                            )
                            Spacer(Modifier.width(12.dp))
                            NTText("Search NewsTally...", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 13.sp, modifier = Modifier.weight(1f))
                            Box(
                                modifier = Modifier.size(30.dp).clip(CircleShape).background(MaterialTheme.colorScheme.primary.copy(alpha = 0.14f)),
                                contentAlignment = Alignment.Center,
                            ) {
                                Icon(Icons.Default.AutoAwesome, contentDescription = null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(16.dp))
                            }
                            Spacer(Modifier.width(6.dp))
                            Icon(Icons.Default.Search, contentDescription = null, tint = MaterialTheme.colorScheme.onSurface, modifier = Modifier.size(19.dp))
                        }
                    }
                }
            }
            item {
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(16.dp),
                    colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                    border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
                ) {
                    Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        NTText("Default headlines count", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold)
                        NativeCategoryTabs(
                            items = (1..5).map { it.toString() },
                            selected = articleCount.toString(),
                            modifier = Modifier.fillMaxWidth(),
                        ) { articleCount = it.toIntOrNull()?.coerceIn(1, 5) ?: 3 }
                        NTText(
                            articleCount.toString() + if (articleCount == 1) " headline default for new Feed widgets." else " headlines default for new Feed widgets. Existing widgets can show up to 10 scrollable stories via long-press Edit.",
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                        )
                        Button(
                            enabled = !saving,
                            onClick = {
                                scope.launch {
                                    saving = true
                                    message = ""
                                    try {
                                        NativeSettingsStore.setWidgetArticleCount(appContext, articleCount)
                                        NativeWidgetRefreshWorker.enqueueNow(appContext)
                                        NewsTallyLatestWidget().updateAll(appContext)
                                        NewsTallySearchWidget().updateAll(appContext)
                                        message = "Default widget settings saved and updated."
                                    } catch (exception: Exception) {
                                        message = exception.message ?: "Could not save widget settings."
                                    } finally {
                                        saving = false
                                    }
                                }
                            },
                            modifier = Modifier.fillMaxWidth().height(46.dp),
                            shape = CircleShape,
                        ) {
                            if (saving) CircularProgressIndicator(modifier = Modifier.size(18.dp), strokeWidth = 2.dp, color = Color.White)
                            else NTText("Save default settings", fontWeight = FontWeight.Bold)
                        }
                        OutlinedButton(
                            enabled = !refreshing,
                            onClick = {
                                scope.launch {
                                    refreshing = true
                                    message = ""
                                    try {
                                        NativeWidgetRefreshWorker.enqueueNow(appContext)
                                        NewsTallyLatestWidget().updateAll(appContext)
                                        NewsTallySearchWidget().updateAll(appContext)
                                        message = "Widgets are refreshing in the background."
                                    } catch (exception: Exception) {
                                        message = exception.message ?: "Widget refresh failed."
                                    } finally {
                                        refreshing = false
                                    }
                                }
                            },
                            modifier = Modifier.fillMaxWidth().height(44.dp),
                            shape = CircleShape,
                        ) {
                            if (refreshing) CircularProgressIndicator(modifier = Modifier.size(18.dp), strokeWidth = 2.dp)
                            else {
                                Icon(Icons.Default.Refresh, contentDescription = null, modifier = Modifier.size(17.dp))
                                Spacer(Modifier.width(6.dp))
                                NTText("Refresh widgets now", fontWeight = FontWeight.SemiBold)
                            }
                        }
                        if (message.isNotBlank()) {
                            NTText(message, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.primary)
                        }
                    }
                }
            }
        }
    }
}
