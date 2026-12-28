package `in`.newstally.app.ui

import android.os.Build
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.AutoAwesome
import androidx.compose.material.icons.filled.Bookmark
import androidx.compose.material.icons.filled.BugReport
import androidx.compose.material.icons.filled.CalendarToday
import androidx.compose.material.icons.filled.ChevronRight
import androidx.compose.material.icons.filled.Cloud
import androidx.compose.material.icons.filled.HelpOutline
import androidx.compose.material.icons.filled.History
import androidx.compose.material.icons.filled.Info
import androidx.compose.material.icons.filled.LocationOn
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.Notifications
import androidx.compose.material.icons.filled.NotificationsActive
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.School
import androidx.compose.material.icons.filled.TrendingUp
import androidx.compose.material.icons.filled.Tune
import androidx.compose.material.icons.filled.Widgets
import androidx.compose.material.icons.filled.Whatshot
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import `in`.newstally.app.R

private data class ProfileHubLink(
    val title: String,
    val description: String,
    val icon: ImageVector? = null,
    val drawableRes: Int? = null,
    val accent: Color,
    val destination: String,
)

@Composable
fun NativeProfileHub(onOpen: (String) -> Unit) {
    Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
        ProfileHubGroup(
            title = "Reading & Library",
            links = listOf(
                ProfileHubLink("Saved & History", "Bookmarks, videos & recently read stories", icon = Icons.Default.Bookmark, accent = Color(0xFF1769E0), destination = "library"),
                ProfileHubLink("Daybook Archive", "Daily curated news briefings", icon = Icons.Default.CalendarToday, accent = Color(0xFF6B4C8C), destination = "daybook"),
                ProfileHubLink("Followed Topics", "Personalize your For You & Home feed", icon = Icons.Default.Tune, accent = Color(0xFF0F766E), destination = "topics"),
            ),
            onOpen = onOpen,
        )
        ProfileHubGroup(
            title = "Discover",
            links = listOf(
                ProfileHubLink("Trending 10", "Views, reads & AI velocity ranking", icon = Icons.Default.TrendingUp, accent = Color(0xFFEA580C), destination = "trending"),
                ProfileHubLink("Top 50 Headlines", "Essential daily news digest", icon = Icons.Default.Whatshot, accent = Color(0xFFDC2626), destination = "headlines"),
                ProfileHubLink("Year-wise Archive", "Browse past NewsTally editions", icon = Icons.Default.History, accent = Color(0xFF2563EB), destination = "year"),
                ProfileHubLink("Ask NewsTally AI", "Get sourced summaries & answers", icon = Icons.Default.AutoAwesome, accent = Color(0xFF4F46E5), destination = "ask"),
            ),
            onOpen = onOpen,
        )
        ProfileHubGroup(
            title = "Explore Channels",
            links = listOf(
                ProfileHubLink("NTquick & Videos", "Quick stories & desk video briefings", drawableRes = R.drawable.ic_ntquick_filled, accent = Color(0xFFBE185D), destination = "videos"),
                ProfileHubLink("India Map", "Regional coverage across 28 states & 8 UTs", icon = Icons.Default.LocationOn, accent = Color(0xFFC2410C), destination = "india"),
                ProfileHubLink("Weather", "Local conditions & forecasts", icon = Icons.Default.Cloud, accent = Color(0xFF0284C7), destination = "weather"),
                ProfileHubLink("Education", "Exams, results & education news", icon = Icons.Default.School, accent = Color(0xFF0369A1), destination = "education"),
            ),
            onOpen = onOpen,
        )
        if (Build.VERSION.SDK_INT >= 35) {
            ProfileHubGroup(
                title = "Security",
                links = listOf(
                    ProfileHubLink("autheNT Password Manager", "Encrypted passwords stored only on this device", icon = Icons.Default.Lock, accent = Color(0xFF1A73E8), destination = "authent"),
                ),
                onOpen = onOpen,
            )
        }
        ProfileHubGroup(
            title = "Preferences & Support",
            links = listOf(
                ProfileHubLink("Home-screen Widgets", "Search & scrollable Feed widget defaults", icon = Icons.Default.Widgets, accent = Color(0xFF1769E0), destination = "widgets"),
                ProfileHubLink("News Alerts", "Breaking alerts & topic notifications", icon = Icons.Default.NotificationsActive, accent = Color(0xFFDC2626), destination = "alerts"),
                ProfileHubLink("Notifications Inbox", "All recent NewsTally updates", icon = Icons.Default.Notifications, accent = Color(0xFF6B4C8C), destination = "notifications"),
                ProfileHubLink("Help Centre", "FAQs, tips & reader support", icon = Icons.Default.HelpOutline, accent = Color(0xFF475569), destination = "help"),
                ProfileHubLink("Report a Bug", "Send feedback directly to our team", icon = Icons.Default.BugReport, accent = Color(0xFFB91C1C), destination = "bug"),
                ProfileHubLink("About NewsTally", "Newsroom, mission & privacy", icon = Icons.Default.Info, accent = Color(0xFF1769E0), destination = "about"),
            ),
            onOpen = onOpen,
        )
    }
}

@Composable
private fun ProfileHubGroup(
    title: String,
    links: List<ProfileHubLink>,
    onOpen: (String) -> Unit,
) {
    Column(verticalArrangement = Arrangement.spacedBy(7.dp)) {
        NTText(
            title.uppercase(),
            modifier = Modifier.padding(start = 4.dp),
            fontSize = 11.sp,
            letterSpacing = 0.6.sp,
            fontWeight = FontWeight.ExtraBold,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
        Card(
            modifier = Modifier.fillMaxWidth(),
            shape = RoundedCornerShape(18.dp),
            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
            elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
            border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.75f)),
        ) {
            Column {
                links.forEachIndexed { index, link ->
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .clickable { onOpen(link.destination) }
                            .padding(horizontal = 14.dp, vertical = 11.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(12.dp),
                    ) {
                        Box(
                            modifier = Modifier
                                .size(36.dp)
                                .background(link.accent.copy(alpha = 0.12f), RoundedCornerShape(10.dp)),
                            contentAlignment = Alignment.Center,
                        ) {
                            when {
                                link.drawableRes != null -> Icon(
                                    painter = painterResource(link.drawableRes),
                                    contentDescription = null,
                                    tint = link.accent,
                                    modifier = Modifier.size(19.dp),
                                )
                                link.icon != null -> Icon(
                                    link.icon,
                                    contentDescription = null,
                                    tint = link.accent,
                                    modifier = Modifier.size(19.dp),
                                )
                            }
                        }
                        Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(1.dp)) {
                            NTText(link.title, style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.SemiBold)
                            NTText(
                                link.description,
                                style = MaterialTheme.typography.labelSmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                maxLines = 1,
                            )
                        }
                        Icon(
                            Icons.Default.ChevronRight,
                            contentDescription = null,
                            tint = MaterialTheme.colorScheme.onSurfaceVariant.copy(alpha = 0.7f),
                            modifier = Modifier.size(18.dp),
                        )
                    }
                    if (index < links.lastIndex) {
                        HorizontalDivider(
                            modifier = Modifier.padding(start = 62.dp),
                            color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.5f),
                        )
                    }
                }
            }
        }
    }
}
