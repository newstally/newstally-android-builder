#!/usr/bin/env python3
"""
Apply NewsTally Android 3.00.51 — Minimal Aesthetic De-Clutter & Built-in Static Pages:
1. De-duplicates navigation across Drawer, Profile, ProfileHub, and Settings (zero features removed!).
2. Strips redundant filler subtitles across ProfileHub, Settings, Appearance, Videos, Daybook,
   Followed Topics, Weather, India Map, Help, About, and Report a Bug.
3. Redesigns HomePulseHeader into a sleek single-line greeting + inline location + Tune icon,
   removing the dead vertical gap above TOP STORY.
4. Hides category icons by default (showCategoryIcons = false in AppearancePreferences),
   with a one-tap toggle in Appearance Settings to re-enable them + icon styles anytime.
5. Replaces WebView-based static legal/info pages with rich, 100% built-in offline native
   screens for About, Privacy Policy, Terms & Conditions, Editorial Standards, Corrections
   Policy, Contact Us, Help/FAQ, and Changelog (with subtle optional web link at the bottom).
"""
from __future__ import annotations

import pathlib
import sys


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"Expected exactly 1 match for {label}, found {count}")
    return text.replace(old, new, 1)


PROFILE_HUB_KT = r'''package `in`.newstally.app.ui

import android.os.Build
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Bookmark
import androidx.compose.material.icons.filled.ChevronRight
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.Tune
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
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

private data class ProfileHubLink(
    val title: String,
    val icon: ImageVector,
    val accent: Color,
    val destination: String,
)

@Composable
fun NativeProfileHub(onOpen: (String) -> Unit) {
    Column(verticalArrangement = Arrangement.spacedBy(14.dp)) {
        ProfileHubGroup(
            title = "Library",
            links = listOf(
                ProfileHubLink("Saved & History", icon = Icons.Default.Bookmark, accent = Color(0xFF1769E0), destination = "library"),
                ProfileHubLink("Followed Topics", icon = Icons.Default.Tune, accent = Color(0xFF0F766E), destination = "topics"),
            ),
            onOpen = onOpen,
        )
        if (Build.VERSION.SDK_INT >= 35) {
            ProfileHubGroup(
                title = "Security",
                links = listOf(
                    ProfileHubLink("autheNT Password Manager", icon = Icons.Default.Lock, accent = Color(0xFF1A73E8), destination = "authent"),
                ),
                onOpen = onOpen,
            )
        }
    }
}

@Composable
private fun ProfileHubGroup(
    title: String,
    links: List<ProfileHubLink>,
    onOpen: (String) -> Unit,
) {
    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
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
            shape = RoundedCornerShape(16.dp),
            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
            elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
            border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.65f)),
        ) {
            Column {
                links.forEachIndexed { index, link ->
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .heightIn(min = 52.dp)
                            .clickable { onOpen(link.destination) }
                            .padding(horizontal = 14.dp, vertical = 10.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(12.dp),
                    ) {
                        Box(
                            modifier = Modifier
                                .size(34.dp)
                                .background(link.accent.copy(alpha = 0.12f), RoundedCornerShape(10.dp)),
                            contentAlignment = Alignment.Center,
                        ) {
                            Icon(
                                link.icon,
                                contentDescription = null,
                                tint = link.accent,
                                modifier = Modifier.size(18.dp),
                            )
                        }
                        NTText(
                            link.title,
                            style = MaterialTheme.typography.bodyMedium,
                            fontWeight = FontWeight.SemiBold,
                            modifier = Modifier.weight(1f),
                        )
                        Icon(
                            Icons.Default.ChevronRight,
                            contentDescription = null,
                            tint = MaterialTheme.colorScheme.onSurfaceVariant.copy(alpha = 0.65f),
                            modifier = Modifier.size(18.dp),
                        )
                    }
                    if (index < links.lastIndex) {
                        HorizontalDivider(
                            modifier = Modifier.padding(start = 60.dp),
                            color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.45f),
                        )
                    }
                }
            }
        }
    }
}
'''


SUPPORT_SCREENS_KT = r'''package `in`.newstally.app.ui

import android.content.Context
import android.content.Intent
import android.net.Uri
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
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
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ChevronRight
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.FilterChip
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.google.firebase.auth.FirebaseAuth
import `in`.newstally.app.NewsTallyApplication
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.tasks.await
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import java.io.IOException
import java.util.concurrent.TimeUnit

private data class HelpQuestion(val question: String, val answer: String)

private data class StaticSection(val heading: String, val body: String, val bullets: List<String> = emptyList())

private data class StaticPageDoc(
    val title: String,
    val updated: String,
    val webUrl: String,
    val sections: List<StaticSection>,
)

private val BUILTIN_FAQ = listOf(
    HelpQuestion(
        "What is NewsTally?",
        "NewsTally is an India-focused independent digital news publisher. The NewsTally Desk verifies developments across multiple reports and primary records before publishing original stories.",
    ),
    HelpQuestion(
        "Can I save articles offline?",
        "Tap the bookmark icon on any article. Saved stories and reading history live under Profile → Saved & History.",
    ),
    HelpQuestion(
        "How does Trending 10 differ from Top 50?",
        "Trending 10 reflects rapid 24-hour reader momentum and developing velocity. Top 50 is the broader daily digest of major stories.",
    ),
    HelpQuestion(
        "How do I turn category icons on or off?",
        "Open Profile → Settings → Appearance & Typography and toggle Show category icons.",
    ),
    HelpQuestion(
        "How do I change the app language?",
        "Open Profile → Settings → App Language and choose from 22 scheduled Indian languages, English, or Hinglish. Interface strings are bundled offline.",
    ),
    HelpQuestion(
        "How do I enable breaking news alerts?",
        "Tap the bell icon on Home → Settings icon, or go to Profile → Settings → News Alerts to configure categories and quiet hours.",
    ),
    HelpQuestion(
        "How is location used for Weather & Local News?",
        "Weather uses approximate location only after you grant permission. You can always pick any state or city manually.",
    ),
    HelpQuestion(
        "Is a mobile number mandatory to sign up?",
        "No. Creating a NewsTally Account only requires email verification. Adding a mobile number is optional.",
    ),
    HelpQuestion(
        "How do I report a factual correction?",
        "Open Profile → Settings → Corrections Policy and email the article link along with the specific detail to review.",
    ),
    HelpQuestion(
        "How can I delete my account?",
        "Go to Profile → Settings → Delete Account & Data to permanently remove your NewsTally ID, saved stories, and preferences.",
    ),
)

private fun resolveBuiltinStaticPage(url: String): StaticPageDoc {
    val clean = url.lowercase()
    return when {
        "/privacy" in clean -> StaticPageDoc(
            title = "Privacy Policy",
            updated = "Updated December 2026",
            webUrl = "https://newstally.in/privacy",
            sections = listOf(
                StaticSection(
                    "Information we collect",
                    "NewsTally collects only what is needed to deliver news, sync your library, and secure accounts.",
                    listOf(
                        "Account details (name, email, optional @username, optional mobile number, and city) when you create or connect a NewsTally ID.",
                        "Saved stories, followed topics, reading history, and appearance preferences synced when signed in.",
                        "Approximate location only when you explicitly grant permission for Weather or local news.",
                        "Anonymous crash and bug reports only when you submit a report.",
                    ),
                ),
                StaticSection(
                    "How we use your data",
                    "We use your information to personalize your feed, deliver alerts you opt into, keep your account safe, and improve app performance. We never sell your personal information to data brokers.",
                ),
                StaticSection(
                    "Service providers & storage",
                    "NewsTally operates on trusted infrastructure including Cloudflare (edge caching, API, D1 database), Google Firebase (Authentication, Firestore, App Check, Cloud Messaging), and Open-Meteo (weather forecasts).",
                ),
                StaticSection(
                    "Email verification & phone privacy",
                    "Account verification uses free email verification links. Providing a mobile number is completely optional and is never displayed publicly.",
                ),
                StaticSection(
                    "Permissions & controls",
                    "You can revoke notification or location permissions anytime in Android Settings. You can also pause feed personalization or enable Data Saver in NewsTally Settings.",
                ),
                StaticSection(
                    "Data deletion & rights",
                    "You may permanently delete your account, @username, saved library, and synced preferences directly inside the app under Profile → Settings → Delete Account & Data, or by emailing newstallyofficial@gmail.com.",
                ),
                StaticSection(
                    "Contact for privacy requests",
                    "Email: newstallyofficial@gmail.com · Publisher: NewsTally Media, India.",
                ),
            ),
        )
        "/terms" in clean -> StaticPageDoc(
            title = "Terms & Conditions",
            updated = "Updated December 2026",
            webUrl = "https://newstally.in/terms",
            sections = listOf(
                StaticSection(
                    "Acceptance of terms",
                    "By accessing or using the NewsTally app or newstally.in, you agree to these Terms & Conditions and our Privacy Policy.",
                ),
                StaticSection(
                    "Original content & copyright",
                    "NewsTally publishes original articles written by the NewsTally Desk. You may read, bookmark, and share links for personal, non-commercial use. Reproducing full articles or branding without permission is not permitted.",
                ),
                StaticSection(
                    "NewsTally accounts & usernames",
                    "You are responsible for safeguarding your login credentials. Official company, government, public institution, and NewsTally staff usernames are reserved to prevent impersonation.",
                ),
                StaticSection(
                    "Acceptable use",
                    "You agree not to scrape, overload, reverse-engineer, bypass security checks, or submit abusive/fraudulent bug reports or account impersonations.",
                ),
                StaticSection(
                    "Informational services",
                    "Developing news, market figures, weather forecasts, and AI-assisted summaries are provided for general information and may be updated as verified facts emerge.",
                ),
                StaticSection(
                    "Availability & changes",
                    "We may improve, pause, or update app features and these terms as NewsTally evolves. Continued use after updates constitutes acceptance.",
                ),
                StaticSection(
                    "Governing law",
                    "These terms are governed by the laws of India. Questions may be directed to newstallyofficial@gmail.com.",
                ),
            ),
        )
        "/editorial" in clean -> StaticPageDoc(
            title = "Editorial Standards",
            updated = "NewsTally Desk Charter",
            webUrl = "https://newstally.in/editorial-standards",
            sections = listOf(
                StaticSection(
                    "Original journalism",
                    "Every story published on NewsTally is drafted originally by the NewsTally Desk rather than copied from external publishers. Headlines, summaries, and full reports aim for clarity, balance, and speed.",
                ),
                StaticSection(
                    "Verification first",
                    "Material claims are checked against multiple independent reports, official filings, court orders, government releases, and public records wherever available.",
                ),
                StaticSection(
                    "AI-assisted workflow transparency",
                    "NewsTally uses automated research and writing assistance strictly inside our newsroom pipeline to accelerate synthesis, state-wise tagging, and developing story tracking. Stories avoid fabricated quotes or unverified speculation.",
                ),
                StaticSection(
                    "Neutrality & public interest",
                    "We distinguish clearly between confirmed facts, official statements, and developing reports. NewsTally remains free to read with no paywall blocking essential news.",
                ),
                StaticSection(
                    "Visuals & licensing",
                    "Editorial imagery prioritizes public-domain, Wikimedia Commons, PIB, and properly licensed or free-to-use visuals.",
                ),
            ),
        )
        "/corrections" in clean -> StaticPageDoc(
            title = "Corrections Policy",
            updated = "Updated December 2026",
            webUrl = "https://newstally.in/corrections",
            sections = listOf(
                StaticSection(
                    "Our commitment to accuracy",
                    "If we make a factual error, we aim to correct it promptly, transparently, and clearly across both the website and app.",
                ),
                StaticSection(
                    "How to report a correction",
                    "Email newstallyofficial@gmail.com with the subject line 'Correction Request', including:",
                    listOf(
                        "The headline or article link.",
                        "The exact sentence or fact that appears inaccurate.",
                        "A supporting official document, release, or credible source if available.",
                    ),
                ),
                StaticSection(
                    "How corrections are handled",
                    "Minor typos are fixed directly. Material factual updates are reviewed by the NewsTally Desk and reflected in the article body and summary. Stories that cannot be substantiated may be retracted.",
                ),
                StaticSection(
                    "Response timeline",
                    "We prioritize urgent factual corrections and typically acknowledge emails within 24–48 hours.",
                ),
            ),
        )
        "/contact" in clean -> StaticPageDoc(
            title = "Contact Us",
            updated = "NewsTally Media · India",
            webUrl = "https://newstally.in/contact",
            sections = listOf(
                StaticSection(
                    "Editorial & support email",
                    "Reach us directly at newstallyofficial@gmail.com for general feedback, partnerships, corrections, or privacy requests. Typical reply time is 24–48 hours.",
                ),
                StaticSection(
                    "Official social channels",
                    "Follow verified NewsTally updates on our official accounts:",
                    listOf(
                        "Instagram: @newstallyofficial",
                        "YouTube: @newstallyyoutube",
                        "X (English): @newstally_in",
                        "X (Hindi): @newstallyhindi",
                        "Website: https://newstally.in",
                    ),
                ),
                StaticSection(
                    "Grievance & privacy desk",
                    "For formal notices, content grievances, or data requests, email newstallyofficial@gmail.com with complete contact details and the relevant article URL.",
                ),
            ),
        )
        "/changelog" in clean -> StaticPageDoc(
            title = "Changelog",
            updated = "What’s new in NewsTally",
            webUrl = "https://newstally.in/changelog",
            sections = listOf(
                StaticSection(
                    "v3.00.51 — Minimal Aesthetic & Offline Pages",
                    "Cleaner navigation with zero duplicate links across Drawer, Profile, and Settings. Compact single-line Home greeting, text-only category tabs by default (toggle icons in Appearance), stripped clutter subtitles, and all legal/info pages built directly inside the app.",
                ),
                StaticSection(
                    "v3.00.50 — Notifications Center",
                    "Upgraded inbox with Unread/Breaking/Live/Updates/Pinned filters, search, time grouping, swipe actions with Undo, pull-to-refresh, and accurate unread bell counts.",
                ),
                StaticSection(
                    "v3.00.49 — Edit Profile & Settings Hub",
                    "Dedicated Edit Profile & NewsTally ID screen, standalone Settings behind the gear icon, and consistent Back navigation stack across all sub-pages.",
                ),
                StaticSection(
                    "v3.00.48 — Free Email Verification",
                    "Made mobile number optional while keeping free email verification for NewsTally Accounts.",
                ),
                StaticSection(
                    "v3.00.47 — Sign in with NewsTally",
                    "Launched first-party NewsTally ID with unique @username handles, reserved brand protection, and account linking.",
                ),
                StaticSection(
                    "v3.00.46 — Pro Inbuilt Browser & Widgets",
                    "Multi-tab NewsTally Browser with Reader Mode, bookmarks, history, find-in-page, desktop site, and responsive Glance widgets.",
                ),
            ),
        )
        else -> StaticPageDoc(
            title = "About NewsTally",
            updated = "Independent Digital News · India",
            webUrl = "https://newstally.in/about",
            sections = listOf(
                StaticSection(
                    "Our mission",
                    "NewsTally Desk researches current developments, checks important claims against multiple reports and primary records, and publishes original news without paywalls or noise.",
                ),
                StaticSection(
                    "Coverage & capabilities",
                    "Built for fast reading across India in all 22 scheduled languages, English, and Hinglish.",
                    listOf(
                        "National, State (28 states & 8 UTs), World, Business, Tech, Sports, Cricket, Health & Education.",
                        "Live News desk, Developing Stories, Trending 10, Top 50 Headlines & Daybook Archive.",
                        "NTquick short reader, built-in NewsTally Browser, widgets & smart notifications.",
                        "NewsTally ID with cloud-synced bookmarks and reading history.",
                    ),
                ),
                StaticSection(
                    "Publisher",
                    "NewsTally Media · India · newstally.in · newstallyofficial@gmail.com",
                ),
            ),
        )
    }
}

@Composable
fun NativeHelpScreen(context: Context, onReportBug: () -> Unit, onOpenProfile: () -> Unit) {
    var expanded by remember { mutableStateOf(-1) }
    var query by remember { mutableStateOf("") }
    val visible = BUILTIN_FAQ.filter {
        query.isBlank() || it.question.contains(query, true) || it.answer.contains(query, true)
    }
    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        NativeBrandHeader("Help Centre")
        LazyColumn(
            contentPadding = PaddingValues(16.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            item {
                OutlinedTextField(
                    query,
                    { query = it },
                    modifier = Modifier.fillMaxWidth(),
                    singleLine = true,
                    shape = RoundedCornerShape(14.dp),
                    label = { NTText("Search help") },
                )
                Spacer(Modifier.height(10.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button(onClick = onReportBug, modifier = Modifier.weight(1f)) { NTText("Report a bug") }
                    OutlinedButton(
                        onClick = { openSupportUri(context, "mailto:newstallyofficial@gmail.com") },
                        modifier = Modifier.weight(1f),
                    ) { NTText("Email support") }
                }
                NTText(
                    "FREQUENT QUESTIONS",
                    modifier = Modifier.padding(top = 14.dp, bottom = 2.dp),
                    fontSize = 11.sp,
                    letterSpacing = 0.6.sp,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    fontWeight = FontWeight.ExtraBold,
                )
            }
            items(visible) { item ->
                val index = BUILTIN_FAQ.indexOf(item)
                Card(
                    modifier = Modifier.fillMaxWidth().clickable { expanded = if (expanded == index) -1 else index },
                    shape = RoundedCornerShape(14.dp),
                    colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                    border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.6f)),
                    elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                ) {
                    Column(Modifier.padding(14.dp)) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            NTText(item.question, modifier = Modifier.weight(1f), fontWeight = FontWeight.SemiBold, style = MaterialTheme.typography.bodyMedium)
                            NTText(if (expanded == index) "−" else "+", color = MaterialTheme.colorScheme.primary, style = MaterialTheme.typography.titleLarge)
                        }
                        if (expanded == index) {
                            HorizontalDivider(Modifier.padding(vertical = 8.dp), color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.5f))
                            NTText(item.answer, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                    }
                }
            }
            item {
                Card(
                    shape = RoundedCornerShape(14.dp),
                    colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                    border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.6f)),
                    elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                    modifier = Modifier.fillMaxWidth().padding(top = 6.dp),
                ) {
                    Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        NTText("newstallyofficial@gmail.com", translate = false, color = MaterialTheme.colorScheme.primary, fontWeight = FontWeight.SemiBold, modifier = Modifier.clickable {
                            openSupportUri(context, "mailto:newstallyofficial@gmail.com")
                        })
                        NTText("Reply window: 24–48 hours", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
            }
        }
    }
}

@Composable
fun NativeAboutScreen(context: Context, onOpenPage: (String) -> Unit) {
    val pages = listOf(
        "Privacy Policy" to "/privacy",
        "Terms & Conditions" to "/terms",
        "Editorial Standards" to "/editorial-standards",
        "Corrections Policy" to "/corrections",
        "Contact Us" to "/contact",
        "Changelog" to "/changelog",
    )
    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        NativeBrandHeader("About NewsTally")
        LazyColumn(
            contentPadding = PaddingValues(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            item {
                Card(
                    shape = RoundedCornerShape(16.dp),
                    colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                    border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.65f)),
                    elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                ) {
                    Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        NewsTallyWordmark(fontSize = 24.sp)
                        NTText("Independent digital news · India · Since 2026", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        NTText(
                            "NewsTally Desk verifies developments across multiple reports and primary records, publishing original news in 22 Indian languages, English, and Hinglish—free and without paywalls.",
                            style = MaterialTheme.typography.bodyMedium,
                        )
                    }
                }
            }
            item {
                Card(
                    shape = RoundedCornerShape(16.dp),
                    colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                    border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.65f)),
                    elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                ) {
                    Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        NTText("Publisher & Connect", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold)
                        NTText("NewsTally Media · newstally.in", translate = false, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        NTText("newstallyofficial@gmail.com", translate = false, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.primary, modifier = Modifier.clickable { openSupportUri(context, "mailto:newstallyofficial@gmail.com") })
                        NTText("Instagram @newstallyofficial · YouTube @newstallyyoutube", translate = false, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        NTText("X @newstally_in · Hindi @newstallyhindi", translate = false, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
            }
            item {
                NTText(
                    "LEGAL & POLICIES",
                    fontSize = 11.sp,
                    letterSpacing = 0.6.sp,
                    fontWeight = FontWeight.ExtraBold,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    modifier = Modifier.padding(start = 4.dp),
                )
                Spacer(Modifier.height(4.dp))
                Card(
                    shape = RoundedCornerShape(16.dp),
                    colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                    border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.65f)),
                    elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                ) {
                    Column {
                        pages.forEachIndexed { index, page ->
                            Row(
                                Modifier
                                    .fillMaxWidth()
                                    .clickable { onOpenPage("https://newstally.in" + page.second) }
                                    .padding(horizontal = 14.dp, vertical = 13.dp),
                                verticalAlignment = Alignment.CenterVertically,
                            ) {
                                NTText(page.first, modifier = Modifier.weight(1f), fontWeight = FontWeight.SemiBold, style = MaterialTheme.typography.bodyMedium)
                                Icon(Icons.Default.ChevronRight, contentDescription = null, tint = MaterialTheme.colorScheme.onSurfaceVariant.copy(alpha = 0.65f), modifier = Modifier.size(18.dp))
                            }
                            if (index < pages.lastIndex) {
                                HorizontalDivider(modifier = Modifier.padding(start = 14.dp), color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.45f))
                            }
                        }
                    }
                }
            }
            item {
                NTText("© NewsTally Media · India", translate = false, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant, modifier = Modifier.padding(vertical = 8.dp))
            }
        }
    }
}

@Composable
fun NativeWebsitePageScreen(context: Context, url: String) {
    if (url.contains("/faq", ignoreCase = true)) {
        NativeHelpScreen(context = context, onReportBug = { openSupportUri(context, "https://newstally.in/report-bug") }, onOpenProfile = {})
        return
    }
    val doc = remember(url) { resolveBuiltinStaticPage(url) }
    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        NativeBrandHeader(doc.title)
        LazyColumn(
            contentPadding = PaddingValues(start = 16.dp, top = 12.dp, end = 16.dp, bottom = 96.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            item {
                NTText(
                    doc.updated,
                    translate = false,
                    style = MaterialTheme.typography.labelSmall,
                    color = MaterialTheme.colorScheme.primary,
                    fontWeight = FontWeight.Bold,
                )
            }
            items(doc.sections) { section ->
                Card(
                    shape = RoundedCornerShape(16.dp),
                    colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                    border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.6f)),
                    elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                    modifier = Modifier.fillMaxWidth(),
                ) {
                    Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
                        NTText(section.heading, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold)
                        NTText(section.body, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        section.bullets.forEach { bullet ->
                            NTText("•  $bullet", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                    }
                }
            }
            item {
                Row(
                    modifier = Modifier.fillMaxWidth().padding(top = 4.dp),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    NTText("© NewsTally Media", translate = false, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    TextButton(onClick = { openSupportUri(context, doc.webUrl) }) {
                        NTText("View on web ↗", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.primary)
                    }
                }
            }
        }
    }
}

@Composable
fun NativeBugReportScreen(context: Context, onOpenProfile: () -> Unit) {
    val app = remember { NewsTallyApplication.initializeAccountServices(context) }
    val auth = remember(app) { app?.let { FirebaseAuth.getInstance(it) } }
    val user = auth?.currentUser
    val scope = rememberCoroutineScope()
    var category by remember { mutableStateOf("bug") }
    var title by remember { mutableStateOf("") }
    var description by remember { mutableStateOf("") }
    var steps by remember { mutableStateOf("") }
    var expected by remember { mutableStateOf("") }
    var actual by remember { mutableStateOf("") }
    var sending by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf("") }
    var reference by remember { mutableStateOf("") }

    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        NativeBrandHeader("Report a Bug")
        LazyColumn(contentPadding = PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            if (user == null) {
                item {
                    Card(
                        shape = RoundedCornerShape(16.dp),
                        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.65f)),
                    ) {
                        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                            NTText("Sign in required", fontWeight = FontWeight.Bold)
                            Button(onClick = onOpenProfile) { NTText("Open Profile & sign in") }
                        }
                    }
                }
            } else {
                item {
                    NTText(user.email ?: user.displayName ?: "NewsTally Reader", translate = false, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.primary)
                    Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()).padding(top = 6.dp), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        listOf("bug" to "Bug", "visual" to "Visual", "performance" to "Slow", "content" to "Content", "security" to "Security", "other" to "Other").forEach { (value, label) ->
                            FilterChip(selected = category == value, onClick = { category = value }, label = { NTText(label) })
                        }
                    }
                    OutlinedTextField(title, { title = it.take(120) }, modifier = Modifier.fillMaxWidth().padding(top = 6.dp), label = { NTText("Title *") }, singleLine = true)
                    OutlinedTextField(description, { description = it.take(2400) }, modifier = Modifier.fillMaxWidth().padding(top = 8.dp), label = { NTText("What happened? *") }, minLines = 4)
                    OutlinedTextField(steps, { steps = it.take(1200) }, modifier = Modifier.fillMaxWidth().padding(top = 8.dp), label = { NTText("Steps to reproduce") }, minLines = 2)
                    OutlinedTextField(expected, { expected = it.take(1200) }, modifier = Modifier.fillMaxWidth().padding(top = 8.dp), label = { NTText("Expected result") }, minLines = 2)
                    OutlinedTextField(actual, { actual = it.take(1200) }, modifier = Modifier.fillMaxWidth().padding(top = 8.dp), label = { NTText("Actual result") }, minLines = 2)
                    if (error.isNotBlank()) NTText(error, translate = false, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall, modifier = Modifier.padding(top = 6.dp))
                    if (reference.isNotBlank()) {
                        Card(
                            shape = RoundedCornerShape(14.dp),
                            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                            modifier = Modifier.fillMaxWidth().padding(top = 10.dp),
                        ) {
                            Column(Modifier.padding(14.dp)) {
                                NTText("Report received", color = MaterialTheme.colorScheme.primary, fontWeight = FontWeight.Bold)
                                NTText("Ref: " + reference.take(8).uppercase(), translate = false, style = MaterialTheme.typography.labelSmall)
                            }
                        }
                    } else {
                        Button(
                            enabled = !sending && title.trim().length >= 5 && description.trim().length >= 10,
                            onClick = {
                                scope.launch {
                                    sending = true
                                    error = ""
                                    try {
                                        val token = user.getIdToken(false).await().token ?: throw IOException("Could not verify your account. Please sign in again.")
                                        val payload = JSONObject()
                                            .put("category", category)
                                            .put("title", title.trim())
                                            .put("description", description.trim())
                                            .put("steps", steps.trim())
                                            .put("expectedResult", expected.trim())
                                            .put("actualResult", actual.trim())
                                            .put("pageUrl", "https://newstally.in/app/android")
                                        val body = payload.toString().toRequestBody("application/json; charset=utf-8".toMediaType())
                                        val request = Request.Builder()
                                            .url("https://bugs-api.newstally.in/api/reports")
                                            .header("Authorization", "Bearer $token")
                                            .header("Accept", "application/json")
                                            .post(body)
                                            .build()
                                        val result = withContext(Dispatchers.IO) {
                                            OkHttpClient.Builder().callTimeout(25, TimeUnit.SECONDS).build().newCall(request).execute().use { response ->
                                                val text = response.body?.string().orEmpty()
                                                val json = runCatching { JSONObject(text) }.getOrDefault(JSONObject())
                                                if (!response.isSuccessful) throw IOException(json.optString("error").ifBlank { "Your report could not be submitted." })
                                                json.optString("id")
                                            }
                                        }
                                        reference = result.ifBlank { "received" }
                                    } catch (exception: Exception) {
                                        error = exception.message ?: "Your report could not be submitted."
                                    } finally {
                                        sending = false
                                    }
                                }
                            },
                            modifier = Modifier.fillMaxWidth().padding(top = 12.dp),
                        ) {
                            if (sending) CircularProgressIndicator(modifier = Modifier.size(18.dp), strokeWidth = 2.dp, color = MaterialTheme.colorScheme.onPrimary)
                            else NTText("Send report")
                        }
                    }
                }
            }
            item {
                NTText(
                    "Do not include passwords, OTPs, or payment details.",
                    style = MaterialTheme.typography.labelSmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            }
        }
    }
}

private fun openSupportUri(context: Context, url: String) {
    val parsed = runCatching { Uri.parse(url) }.getOrNull() ?: return
    val scheme = parsed.scheme.orEmpty().lowercase()
    if (scheme != "https" && scheme != "mailto") return
    runCatching {
        if (scheme == "https" && NewsTallyBrowserController.open(parsed.toString())) return@runCatching
        context.startActivity(Intent(Intent.ACTION_VIEW, parsed).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
    }
}
'''


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_android_v51.py <source_repo_dir>")
    root = pathlib.Path(sys.argv[1])
    ui = root / "native-android/app/src/main/java/in/newstally/app/ui"

    # 1. Update NewsTallyAppearance.kt — add showCategoryIcons = false default
    app_pref_path = ui / "NewsTallyAppearance.kt"
    ap = app_pref_path.read_text(encoding="utf-8")
    ap = replace_once(
        ap,
        '    val reducedMotion: Boolean = false,\n)',
        '    val reducedMotion: Boolean = false,\n    val showCategoryIcons: Boolean = false,\n)',
        "AppearancePreferences.showCategoryIcons field",
    )
    ap = replace_once(
        ap,
        '    private const val KEY_MOTION = "reduced_motion"',
        '    private const val KEY_MOTION = "reduced_motion"\n    private const val KEY_CATEGORY_ICONS = "show_category_icons"',
        "KEY_CATEGORY_ICONS constant",
    )
    ap = replace_once(
        ap,
        '            reducedMotion = sp.getBoolean(KEY_MOTION, false),\n        )',
        '            reducedMotion = sp.getBoolean(KEY_MOTION, false),\n            showCategoryIcons = sp.getBoolean(KEY_CATEGORY_ICONS, false),\n        )',
        "load showCategoryIcons",
    )
    ap = replace_once(
        ap,
        '                .putBoolean(KEY_MOTION, next.reducedMotion)\n                .apply()',
        '                .putBoolean(KEY_MOTION, next.reducedMotion)\n                .putBoolean(KEY_CATEGORY_ICONS, next.showCategoryIcons)\n                .apply()',
        "save showCategoryIcons",
    )
    app_pref_path.write_text(ap, encoding="utf-8")

    # 2. Update NativeAppearanceScreen.kt — add Show category icons toggle + de-clutter copy
    as_path = ui / "NativeAppearanceScreen.kt"
    asc = as_path.read_text(encoding="utf-8")
    asc = replace_once(
        asc,
        '''            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                NativeCategoryGlyph("national", style = prefs.iconStyle, size = 16.dp)
                NTText("National · 8m ago · 4 min read", style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.primary)
            }''',
        '''            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                if (prefs.showCategoryIcons) {
                    NativeCategoryGlyph("national", style = prefs.iconStyle, size = 16.dp)
                }
                NTText("National · 8m ago · 4 min read", style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.primary)
            }''',
        "Appearance live preview icon gate",
    )
    asc = replace_once(
        asc,
        '''        // Category Icon Style
        Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
            NTText("Category Icon Style", style = MaterialTheme.typography.titleMedium)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                NTM3_ICON_STYLES.forEach { (key, label) ->
                    val active = prefs.iconStyle == key
                    Box(
                        modifier = Modifier
                            .clip(CircleShape)
                            .background(if (active) MaterialTheme.colorScheme.onSurface else MaterialTheme.colorScheme.surfaceVariant)
                            .clickable { NewsTallyAppearanceStore.update(context) { it.copy(iconStyle = key) } }
                            .padding(horizontal = 14.dp, vertical = 9.dp),
                    ) {
                        NTText(
                            label,
                            style = MaterialTheme.typography.labelMedium,
                            color = if (active) MaterialTheme.colorScheme.surface else MaterialTheme.colorScheme.onSurfaceVariant,
                        )
                    }
                }
            }
            Row(
                modifier = Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()).padding(top = 4.dp),
                horizontalArrangement = Arrangement.spacedBy(16.dp),
            ) {
                NTM3_PREVIEW_CATEGORIES.forEach { (key, label) ->
                    Column(horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        NativeCategoryGlyph(category = key, style = prefs.iconStyle, size = 24.dp)
                        NTText(label, fontSize = 11.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
            }
        }''',
        '''        // Category Icons Toggle (OFF by default for a clean minimal look)
        Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
            AppearanceToggleRow(
                title = "Show category icons",
                subtitle = "",
                checked = prefs.showCategoryIcons,
                onCheckedChange = { checked -> NewsTallyAppearanceStore.update(context) { it.copy(showCategoryIcons = checked) } },
            )
            if (prefs.showCategoryIcons) {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    NTM3_ICON_STYLES.forEach { (key, label) ->
                        val active = prefs.iconStyle == key
                        Box(
                            modifier = Modifier
                                .clip(CircleShape)
                                .background(if (active) MaterialTheme.colorScheme.onSurface else MaterialTheme.colorScheme.surfaceVariant)
                                .clickable { NewsTallyAppearanceStore.update(context) { it.copy(iconStyle = key) } }
                                .padding(horizontal = 14.dp, vertical = 9.dp),
                        ) {
                            NTText(
                                label,
                                style = MaterialTheme.typography.labelMedium,
                                color = if (active) MaterialTheme.colorScheme.surface else MaterialTheme.colorScheme.onSurfaceVariant,
                            )
                        }
                    }
                }
                Row(
                    modifier = Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()).padding(top = 4.dp),
                    horizontalArrangement = Arrangement.spacedBy(16.dp),
                ) {
                    NTM3_PREVIEW_CATEGORIES.forEach { (key, label) ->
                        Column(horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(4.dp)) {
                            NativeCategoryGlyph(category = key, style = prefs.iconStyle, size = 24.dp)
                            NTText(label, fontSize = 11.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                    }
                }
            }
        }''',
        "Appearance category icon toggle",
    )
    asc = replace_once(
        asc,
        '''            NTText(
                "Sharp Grotesk (#5) is the NewsTally default. Choose any reading voice below.",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )''',
        '''            NTText(
                "Default: Sharp Grotesk (#5)",
                style = MaterialTheme.typography.labelSmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )''',
        "Appearance typography blurb",
    )
    asc = replace_once(
        asc,
        '''        AppearanceToggleRow(
            title = "Zero-Boxy Hairline Feed",
            subtitle = "Use clean borders-free editorial dividers across feeds.",
            checked = prefs.borderlessFeed,
            onCheckedChange = { checked -> NewsTallyAppearanceStore.update(context) { it.copy(borderlessFeed = checked) } },
        )
        AppearanceToggleRow(
            title = "Compact Feed Density",
            subtitle = "Show more headlines per screen with tighter spacing.",
            checked = prefs.compactRows,
            onCheckedChange = { checked -> NewsTallyAppearanceStore.update(context) { it.copy(compactRows = checked) } },
        )
        AppearanceToggleRow(
            title = "Reduce Motion",
            subtitle = "Calm transitions for battery and reading comfort.",
            checked = prefs.reducedMotion,
            onCheckedChange = { checked -> NewsTallyAppearanceStore.update(context) { it.copy(reducedMotion = checked) } },
        )''',
        '''        AppearanceToggleRow(
            title = "Borderless Hairline Feed",
            subtitle = "",
            checked = prefs.borderlessFeed,
            onCheckedChange = { checked -> NewsTallyAppearanceStore.update(context) { it.copy(borderlessFeed = checked) } },
        )
        AppearanceToggleRow(
            title = "Compact Feed Density",
            subtitle = "",
            checked = prefs.compactRows,
            onCheckedChange = { checked -> NewsTallyAppearanceStore.update(context) { it.copy(compactRows = checked) } },
        )
        AppearanceToggleRow(
            title = "Reduce Motion",
            subtitle = "",
            checked = prefs.reducedMotion,
            onCheckedChange = { checked -> NewsTallyAppearanceStore.update(context) { it.copy(reducedMotion = checked) } },
        )''',
        "Appearance toggle row clutter removal",
    )
    asc = replace_once(
        asc,
        '            NTText("Pause video autoplay on mobile data to save bandwidth and battery.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)\n',
        '',
        "Appearance Data Saver blurb",
    )
    asc = replace_once(
        asc,
        '''            NTText(title, style = MaterialTheme.typography.titleSmall)
            NTText(subtitle, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)''',
        '''            NTText(title, style = MaterialTheme.typography.titleSmall)
            if (subtitle.isNotBlank()) {
                NTText(subtitle, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }''',
        "AppearanceToggleRow optional subtitle",
    )
    as_path.write_text(asc, encoding="utf-8")

    # 3. Redesign HomePulseHeader in NativeEditorialComponents.kt (compact single-line!)
    ec_path = ui / "NativeEditorialComponents.kt"
    ec = ec_path.read_text(encoding="utf-8")
    old_pulse = '''    Row(
        modifier = Modifier
            .fillMaxWidth()
            .padding(horizontal = 16.dp, vertical = 10.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
            NTText(
                greeting,
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.ExtraBold,
                color = MaterialTheme.colorScheme.onBackground,
            )
            Row(
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                NTText(
                    dateLabel,
                    translate = false,
                    style = MaterialTheme.typography.labelSmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
                if (localStateName.isNotBlank()) {
                    Surface(
                        onClick = onLocalClick,
                        shape = CircleShape,
                        color = MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.7f),
                    ) {
                        Row(
                            modifier = Modifier.padding(horizontal = 7.dp, vertical = 2.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(3.dp),
                        ) {
                            Icon(
                                Icons.Default.LocationOn,
                                contentDescription = null,
                                tint = MaterialTheme.colorScheme.primary,
                                modifier = Modifier.size(11.dp),
                            )
                            NTText(
                                localStateName,
                                translate = false,
                                style = MaterialTheme.typography.labelSmall,
                                fontSize = 10.sp,
                                color = MaterialTheme.colorScheme.onPrimaryContainer,
                                fontWeight = FontWeight.SemiBold,
                                maxLines = 1,
                            )
                        }
                    }
                }
            }
        }
        Surface(
            onClick = onCustomize,
            shape = CircleShape,
            color = MaterialTheme.colorScheme.surface,
            border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
        ) {
            Row(
                modifier = Modifier.padding(horizontal = 10.dp, vertical = 6.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(5.dp),
            ) {
                Icon(
                    Icons.Default.Tune,
                    contentDescription = "Customize Home feed",
                    modifier = Modifier.size(14.dp),
                    tint = MaterialTheme.colorScheme.primary,
                )
                NTText(
                    "Customize",
                    style = MaterialTheme.typography.labelSmall,
                    fontWeight = FontWeight.Bold,
                    color = MaterialTheme.colorScheme.onSurface,
                )
            }
        }
    }'''
    new_pulse = '''    Row(
        modifier = Modifier
            .fillMaxWidth()
            .padding(start = 16.dp, end = 8.dp, top = 6.dp, bottom = 0.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        NTText(
            greeting,
            style = MaterialTheme.typography.titleSmall,
            fontWeight = FontWeight.ExtraBold,
            color = MaterialTheme.colorScheme.onBackground,
            maxLines = 1,
        )
        NTText(
            "· $dateLabel",
            translate = false,
            style = MaterialTheme.typography.labelSmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            maxLines = 1,
        )
        if (localStateName.isNotBlank()) {
            Row(
                modifier = Modifier
                    .clip(CircleShape)
                    .clickable(onClick = onLocalClick)
                    .padding(horizontal = 4.dp, vertical = 2.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(2.dp),
            ) {
                Icon(
                    Icons.Default.LocationOn,
                    contentDescription = "Change region",
                    tint = MaterialTheme.colorScheme.primary,
                    modifier = Modifier.size(12.dp),
                )
                NTText(
                    localStateName,
                    translate = false,
                    style = MaterialTheme.typography.labelSmall,
                    color = MaterialTheme.colorScheme.primary,
                    fontWeight = FontWeight.SemiBold,
                    maxLines = 1,
                )
            }
        }
        Spacer(Modifier.weight(1f))
        IconButton(
            onClick = onCustomize,
            modifier = Modifier.size(32.dp),
        ) {
            Icon(
                Icons.Default.Tune,
                contentDescription = "Customize Home feed",
                modifier = Modifier.size(17.dp),
                tint = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
    }'''
    ec = replace_once(ec, old_pulse, new_pulse, "HomePulseHeader compact minimal redesign")
    if "import androidx.compose.material3.IconButton" not in ec:
        ec = replace_once(
            ec,
            "import androidx.compose.material3.Icon\n",
            "import androidx.compose.material3.Icon\nimport androidx.compose.material3.IconButton\n",
            "NativeEditorialComponents IconButton import",
        )
    ec_path.write_text(ec, encoding="utf-8")

    # 4. De-clutter & deduplicate NativeProfileHub.kt (keep Security block for CI!)
    (ui / "NativeProfileHub.kt").write_text(PROFILE_HUB_KT, encoding="utf-8")

    # 5. Built-in native offline static pages in NativeSupportScreens.kt
    (ui / "NativeSupportScreens.kt").write_text(SUPPORT_SCREENS_KT, encoding="utf-8")

    # 6. De-clutter & deduplicate NativeSettingsScreen in NativeAccountAndSettingsScreens.kt
    acc_path = ui / "NativeAccountAndSettingsScreens.kt"
    acc = acc_path.read_text(encoding="utf-8")
    old_settings_groups = '''            item {
                SettingsGroupCard("Account") {
                    if (user != null) {
                        SettingsActionRow(Icons.Default.Edit, "Edit Profile & NewsTally ID", ntAccount?.username?.let { "@$it" } ?: "Name, email, mobile & city") {
                            onOpenDestination("account-edit")
                        }
                        SettingsDivider()
                        if (ntAccount == null || ntAccount?.emailVerified == false) {
                            SettingsActionRow(Icons.Default.Verified, "Connect / Verify NewsTally ID", "Claim @username & verify email") {
                                showConnectSheet = true
                            }
                            SettingsDivider()
                        }
                        SettingsActionRow(Icons.Default.Lock, "Reset Password", "Send password reset email") {
                            val em = user?.email.orEmpty()
                            if (em.isNotBlank()) {
                                scope.launch {
                                    runCatching { nativeAuth.sendPasswordReset(em) }
                                        .onSuccess { isError = false; message = "Password reset link sent to $em." }
                                        .onFailure { isError = true; message = it.message ?: "Failed to send reset link." }
                                }
                            }
                        }
                        SettingsDivider()
                        SettingsActionRow(Icons.AutoMirrored.Filled.Logout, "Sign Out", user?.email.orEmpty()) {
                            user?.uid?.let { NativePushManager.unregister(context, it) }
                            NewsTallyIdentityClient.clearLocal(context)
                            ntAccount = null
                            nativeAuth.signOut()
                            NativeLibrarySync.stop()
                            user = null
                            isError = false
                            message = "Signed out."
                        }
                        SettingsDivider()
                        SettingsActionRow(Icons.Default.DeleteForever, "Delete Account & Data", "Permanent removal", tint = MaterialTheme.colorScheme.error) {
                            deleteDialogOpen = true
                        }
                    } else {
                        SettingsActionRow(Icons.Default.Person, "Sign in / Create NewsTally Account", "Sync bookmarks, @username & preferences") {
                            onOpenAuth(false)
                        }
                    }
                }
            }

            item {
                SettingsGroupCard("Appearance & Language") {
                    SettingsActionRow(Icons.Default.Palette, "App Appearance & Typography", "Theme ($themeMode) · 6 font styles") {
                        onOpenDestination("appearance")
                    }
                    SettingsDivider()
                    val langLabel = if (languagePreference == "auto") "System Default" else NewsTallyLanguages.label(languagePreference)
                    SettingsActionRow(Icons.Default.Language, "App Language (22 Languages)", langLabel) {
                        languagePickerOpen = true
                    }
                    SettingsDivider()
                    Row(
                        Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 11.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(12.dp),
                    ) {
                        Icon(Icons.Default.DataSaverOn, contentDescription = null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(21.dp))
                        Column(Modifier.weight(1f)) {
                            NTText("Data Saver", fontWeight = FontWeight.SemiBold, fontSize = 14.sp)
                            NTText("Current: ${dataSaverMode.uppercase()}", translate = false, fontSize = 11.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                        Switch(
                            checked = dataSaverMode == "on",
                            onCheckedChange = { enabled ->
                                NativeDataSaverPrefs.setMode(context, if (enabled) "on" else "off")
                            },
                        )
                    }
                }
            }

            item {
                SettingsGroupCard("Personalization & Alerts") {
                    SettingsActionRow(Icons.Default.Tune, "Followed Topics", "Customize your For You feed") {
                        onOpenDestination("topics")
                    }
                    SettingsDivider()
                    SettingsActionRow(Icons.Default.Widgets, "Home-screen Widgets", "Search & Feed widget defaults") {
                        onOpenDestination("widgets")
                    }
                    SettingsDivider()
                    SettingsActionRow(Icons.Default.NotificationsActive, "News Alerts", "Breaking alerts & state updates") {
                        onOpenDestination("alerts")
                    }
                    SettingsDivider()
                    SettingsActionRow(Icons.Default.Notifications, "Notifications Inbox", "View recent NewsTally updates") {
                        onOpenDestination("notifications")
                    }
                }
            }

            item {
                SettingsGroupCard("Security & Privacy") {
                    Row(
                        Modifier.fillMaxWidth().clickable {
                            NativeBiometricAuth.authenticate(
                                activity,
                                onSuccess = {
                                    scope.launch {
                                        NativeSettingsStore.setAppLockEnabled(context, !lockEnabled)
                                        lockEnabled = !lockEnabled
                                        onAppLockChange(lockEnabled)
                                        isError = false
                                        message = if (lockEnabled) "App Lock enabled." else "App Lock disabled."
                                    }
                                },
                                onFailure = { isError = true; message = it },
                            )
                        }.padding(horizontal = 14.dp, vertical = 11.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(12.dp),
                    ) {
                        Icon(Icons.Default.Lock, contentDescription = null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(21.dp))
                        Column(Modifier.weight(1f)) {
                            NTText("Fingerprint / Screen App Lock", fontWeight = FontWeight.SemiBold, fontSize = 14.sp)
                            NTText("Protect NewsTally on this device", fontSize = 11.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                        Switch(checked = lockEnabled, onCheckedChange = null)
                    }
                    SettingsDivider()
                    SettingsActionRow(Icons.Default.Policy, "Privacy Policy", "newstally.in/privacy") { onOpenWebPage("https://newstally.in/privacy") }
                    SettingsDivider()
                    SettingsActionRow(Icons.Default.Policy, "Terms & Conditions", "newstally.in/terms") { onOpenWebPage("https://newstally.in/terms") }
                    SettingsDivider()
                    SettingsActionRow(Icons.Default.Policy, "Corrections Policy", "newstally.in/corrections") { onOpenWebPage("https://newstally.in/corrections") }
                }
            }

            item {
                SettingsGroupCard("Updates & Support") {
                    SettingsActionRow(Icons.Default.SystemUpdate, "Check for Updates", "Current: v${BuildConfig.VERSION_NAME}") {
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
                        SettingsActionRow(Icons.Default.SystemUpdate, "Download NewsTally ${upd.version}", "Official release APK") {
                            scope.launch { runCatching { updater.downloadAndInstall(upd) } }
                        }
                    }
                    SettingsDivider()
                    SettingsActionRow(Icons.Default.HelpOutline, "Help Centre", "FAQs & reader support") { onOpenDestination("help") }
                    SettingsDivider()
                    SettingsActionRow(Icons.Default.BugReport, "Report a Bug", "Send feedback to our team") { onOpenDestination("bug") }
                    SettingsDivider()
                    SettingsActionRow(Icons.Default.Info, "About NewsTally", "Newsroom & mission") { onOpenDestination("about") }
                }
            }'''
    new_settings_groups = '''            item {
                SettingsGroupCard("Account") {
                    if (user != null) {
                        if (ntAccount == null || ntAccount?.emailVerified == false) {
                            SettingsActionRow(Icons.Default.Verified, "Verify NewsTally ID", "") {
                                showConnectSheet = true
                            }
                            SettingsDivider()
                        }
                        SettingsActionRow(Icons.Default.Lock, "Reset Password", "") {
                            val em = user?.email.orEmpty()
                            if (em.isNotBlank()) {
                                scope.launch {
                                    runCatching { nativeAuth.sendPasswordReset(em) }
                                        .onSuccess { isError = false; message = "Password reset link sent to $em." }
                                        .onFailure { isError = true; message = it.message ?: "Failed to send reset link." }
                                }
                            }
                        }
                        SettingsDivider()
                        SettingsActionRow(Icons.AutoMirrored.Filled.Logout, "Sign Out", user?.email.orEmpty()) {
                            user?.uid?.let { NativePushManager.unregister(context, it) }
                            NewsTallyIdentityClient.clearLocal(context)
                            ntAccount = null
                            nativeAuth.signOut()
                            NativeLibrarySync.stop()
                            user = null
                            isError = false
                            message = "Signed out."
                        }
                        SettingsDivider()
                        SettingsActionRow(Icons.Default.DeleteForever, "Delete Account", "", tint = MaterialTheme.colorScheme.error) {
                            deleteDialogOpen = true
                        }
                    } else {
                        SettingsActionRow(Icons.Default.Person, "Sign in / Create Account", "") {
                            onOpenAuth(false)
                        }
                    }
                }
            }

            item {
                SettingsGroupCard("Preferences") {
                    val themeLabel = when (themeMode) {
                        "dark" -> "OLED Black"
                        "light" -> "Paper Light"
                        else -> "System"
                    }
                    SettingsActionRow(Icons.Default.Palette, "Appearance & Typography", themeLabel) {
                        onOpenDestination("appearance")
                    }
                    SettingsDivider()
                    val langLabel = if (languagePreference == "auto") "System Default" else NewsTallyLanguages.label(languagePreference)
                    SettingsActionRow(Icons.Default.Language, "App Language", langLabel) {
                        languagePickerOpen = true
                    }
                    SettingsDivider()
                    Row(
                        Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 10.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(12.dp),
                    ) {
                        Icon(Icons.Default.DataSaverOn, contentDescription = null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(21.dp))
                        NTText("Data Saver", fontWeight = FontWeight.SemiBold, fontSize = 14.sp, modifier = Modifier.weight(1f))
                        Switch(
                            checked = dataSaverMode == "on",
                            onCheckedChange = { enabled ->
                                NativeDataSaverPrefs.setMode(context, if (enabled) "on" else "off")
                            },
                        )
                    }
                    SettingsDivider()
                    SettingsActionRow(Icons.Default.Widgets, "Home-screen Widgets", "") {
                        onOpenDestination("widgets")
                    }
                    SettingsDivider()
                    SettingsActionRow(Icons.Default.NotificationsActive, "News Alerts", "") {
                        onOpenDestination("alerts")
                    }
                    SettingsDivider()
                    Row(
                        Modifier.fillMaxWidth().clickable {
                            NativeBiometricAuth.authenticate(
                                activity,
                                onSuccess = {
                                    scope.launch {
                                        NativeSettingsStore.setAppLockEnabled(context, !lockEnabled)
                                        lockEnabled = !lockEnabled
                                        onAppLockChange(lockEnabled)
                                        isError = false
                                        message = if (lockEnabled) "App Lock enabled." else "App Lock disabled."
                                    }
                                },
                                onFailure = { isError = true; message = it },
                            )
                        }.padding(horizontal = 14.dp, vertical = 10.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(12.dp),
                    ) {
                        Icon(Icons.Default.Lock, contentDescription = null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(21.dp))
                        NTText("App Lock", fontWeight = FontWeight.SemiBold, fontSize = 14.sp, modifier = Modifier.weight(1f))
                        Switch(checked = lockEnabled, onCheckedChange = null)
                    }
                }
            }

            item {
                SettingsGroupCard("Support & Updates") {
                    SettingsActionRow(Icons.Default.SystemUpdate, "Check for Updates", "v${BuildConfig.VERSION_NAME}") {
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
                    }
                    SettingsDivider()
                    SettingsActionRow(Icons.Default.HelpOutline, "Help Centre", "") { onOpenDestination("help") }
                    SettingsDivider()
                    SettingsActionRow(Icons.Default.BugReport, "Report a Bug", "") { onOpenDestination("bug") }
                }
            }

            item {
                SettingsGroupCard("About & Policies") {
                    SettingsActionRow(Icons.Default.Info, "About NewsTally", "") { onOpenDestination("about") }
                    SettingsDivider()
                    SettingsActionRow(Icons.Default.Policy, "Privacy Policy", "") { onOpenWebPage("https://newstally.in/privacy") }
                    SettingsDivider()
                    SettingsActionRow(Icons.Default.Policy, "Terms & Conditions", "") { onOpenWebPage("https://newstally.in/terms") }
                    SettingsDivider()
                    SettingsActionRow(Icons.Default.Policy, "Editorial Standards", "") { onOpenWebPage("https://newstally.in/editorial-standards") }
                    SettingsDivider()
                    SettingsActionRow(Icons.Default.Policy, "Corrections Policy", "") { onOpenWebPage("https://newstally.in/corrections") }
                    SettingsDivider()
                    SettingsActionRow(Icons.Default.Info, "Contact Us", "") { onOpenWebPage("https://newstally.in/contact") }
                    SettingsDivider()
                    SettingsActionRow(Icons.Default.Info, "Changelog", "") { onOpenWebPage("https://newstally.in/changelog") }
                }
            }'''
    acc = replace_once(acc, old_settings_groups, new_settings_groups, "NativeSettingsScreen de-clutter & dedupe")
    acc_path.write_text(acc, encoding="utf-8")

    # 7. Strip verbose subtitles in NativeDiscoveryScreens.kt & NativeMoreFeatureScreens.kt
    disc_path = ui / "NativeDiscoveryScreens.kt"
    disc = disc_path.read_text(encoding="utf-8")
    disc = replace_once(
        disc,
        '        NTText("Watch NewsTally desk videos without leaving the app.", modifier = Modifier.padding(horizontal = 16.dp, vertical = 8.dp), style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)\n',
        '',
        "Videos screen filler subtitle",
    )
    disc = replace_once(
        disc,
        '''        Column(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 8.dp)) {
            NTText(
                "Daily NewsTally briefings, organised by edition date.",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                modifier = Modifier.padding(top = 4.dp),
            )
        }\n''',
        '',
        "Daybook screen filler subtitle",
    )
    disc = replace_once(
        disc,
        '''            NTText("Your news, your choice", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.ExtraBold)
            NTText(
                "NewsTally learns from the topics you follow, what you read and save, recent searches and questions to NewsTally AI. You can pause or reset personalisation whenever you like.",
                modifier = Modifier.padding(top = 6.dp),
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )''',
        '            NTText("Pick topics for your feed", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)',
        "Followed Topics verbose paragraph",
    )
    disc_path.write_text(disc, encoding="utf-8")

    feat_path = ui / "NativeMoreFeatureScreens.kt"
    feat = feat_path.read_text(encoding="utf-8")
    feat = replace_once(
        feat,
        '''            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    NTText("Live local conditions, air quality and a 7-day outlook.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                }''',
        '''            Row(verticalAlignment = Alignment.CenterVertically) {
                Spacer(Modifier.weight(1f))''',
        "Weather filler subtitle",
    )
    feat = replace_once(
        feat,
        '        NTText("Browse local news by state and union territory.", modifier = Modifier.padding(horizontal = 16.dp, vertical = 8.dp), style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)\n',
        '',
        "India Map filler subtitle",
    )
    feat_path.write_text(feat, encoding="utf-8")

    # 8. NewsTallyApp.kt — Category icons gated by showCategoryIcons (default false),
    #    deduplicated Drawer, and clean ProfileScreen (no duplicate settings cards!)
    app_path = ui / "NewsTallyApp.kt"
    app = app_path.read_text(encoding="utf-8")

    # 8a. Gate NativeCategoryGlyph in NativeCategoryTabs behind LocalAppearancePreferences.current.showCategoryIcons
    app = replace_once(
        app,
        '''    val tabHaptics = LocalHapticFeedback.current
    Row(
        modifier.horizontalScroll(rememberScrollState()),
        horizontalArrangement = Arrangement.spacedBy(4.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        items.forEach { label ->
            val isSelected = selected == label
            if (isNewsCategoryLabel(label)) {''',
        '''    val tabHaptics = LocalHapticFeedback.current
    val showIcons = LocalAppearancePreferences.current.showCategoryIcons
    Row(
        modifier.horizontalScroll(rememberScrollState()),
        horizontalArrangement = Arrangement.spacedBy(4.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        items.forEach { label ->
            val isSelected = selected == label
            if (showIcons && isNewsCategoryLabel(label)) {''',
        "NativeCategoryTabs icon toggle gate",
    )

    # 8b. Deduplicate Drawer items — Newsroom & Editions only (+ Year-wise Archive added!)
    old_drawer_body_start = app.find('                    NavigationDrawerItem(\n                        modifier = Modifier.heightIn(min = 46.dp),\n                        shape = CircleShape,\n                        colors = drawerItemColors,\n                        label = { NTText("Your Library"')
    old_drawer_body_end = app.find('                    if (Build.VERSION.SDK_INT >= 35) {\n                        NavigationDrawerItem(\n                            modifier = Modifier.heightIn(min = 46.dp),\n                            shape = CircleShape,\n                            colors = drawerItemColors,\n                            label = { NTText("autheNT Vault"')
    if old_drawer_body_start == -1 or old_drawer_body_end == -1 or old_drawer_body_end <= old_drawer_body_start:
        raise RuntimeError(f"Could not locate Drawer middle block: {old_drawer_body_start}, {old_drawer_body_end}")

    new_drawer_middle = '''                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 46.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("Year-wise Archive", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.COLLECTIONS && collectionMode == "year",
                        onClick = { collectionMode = "year"; navigateTo(AppTab.COLLECTIONS) },
                        icon = { Icon(Icons.Default.History, contentDescription = null, modifier = Modifier.size(21.dp)) },
                    )
                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 46.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("Ask NewsTally AI", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.ASK,
                        onClick = { navigateTo(AppTab.ASK) },
                        icon = { Icon(Icons.Default.AutoAwesome, contentDescription = null, modifier = Modifier.size(21.dp)) },
                    )
                    HorizontalDivider(Modifier.padding(vertical = 8.dp), color = MaterialTheme.colorScheme.outlineVariant)
                    NTText(
                        "CHANNELS",
                        style = MaterialTheme.typography.labelSmall,
                        color = MaterialTheme.colorScheme.primary,
                        fontWeight = FontWeight.ExtraBold,
                        letterSpacing = 0.7.sp,
                        modifier = Modifier.padding(start = 12.dp, top = 2.dp, bottom = 4.dp),
                    )
                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 46.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("India Map", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.INDIA,
                        onClick = { navigateTo(AppTab.INDIA) },
                        icon = { Icon(Icons.Outlined.Map, contentDescription = null, modifier = Modifier.size(21.dp)) },
                    )
                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 46.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("Weather", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.WEATHER,
                        onClick = { navigateTo(AppTab.WEATHER) },
                        icon = { Icon(Icons.Outlined.WbSunny, contentDescription = null, modifier = Modifier.size(21.dp)) },
                    )
                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 46.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("Education", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.EDUCATION,
                        onClick = { navigateTo(AppTab.EDUCATION) },
                        icon = { Icon(Icons.Outlined.School, contentDescription = null, modifier = Modifier.size(21.dp)) },
                    )
                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 46.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("Videos", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.VIDEOS,
                        onClick = { navigateTo(AppTab.VIDEOS) },
                        icon = { Icon(if (tab == AppTab.VIDEOS) Icons.Filled.PlayArrow else Icons.Outlined.PlayArrow, contentDescription = null, modifier = Modifier.size(21.dp)) },
                    )
'''
    app = app[:old_drawer_body_start] + new_drawer_middle + app[old_drawer_body_end:]

    # Remove duplicate Help / Report a Bug / About footer from Drawer (they live cleanly in Profile -> Settings!)
    old_drawer_footer = '''                    HorizontalDivider(Modifier.padding(vertical = 8.dp), color = MaterialTheme.colorScheme.outlineVariant)
                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 44.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("Help Centre", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.HELP,
                        onClick = { navigateTo(AppTab.HELP) },
                        icon = { Icon(Icons.Outlined.HelpOutline, contentDescription = null, modifier = Modifier.size(20.dp)) },
                    )
                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 44.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("Report a Bug", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.BUG_REPORT,
                        onClick = { navigateTo(AppTab.BUG_REPORT) },
                        icon = { Icon(Icons.Outlined.BugReport, contentDescription = null, modifier = Modifier.size(20.dp)) },
                    )
                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 44.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("About NewsTally", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.ABOUT,
                        onClick = { navigateTo(AppTab.ABOUT) },
                        icon = { Icon(Icons.Outlined.Info, contentDescription = null, modifier = Modifier.size(20.dp)) },
                    )
'''
    app = replace_once(app, old_drawer_footer, '', "Drawer duplicate support footer removal")

    # 8c. Remove duplicate APP SETTINGS inline card from ProfileScreen (already behind gear icon Settings!)
    old_profile_settings_start = app.find('                    // Grouped quick settings card\n')
    old_profile_settings_end = app.find('                    // Notify existing Google / legacy users to connect their official NewsTally Account!\n')
    if old_profile_settings_start == -1 or old_profile_settings_end == -1 or old_profile_settings_end <= old_profile_settings_start:
        raise RuntimeError(f"Could not locate ProfileScreen duplicate APP SETTINGS block: {old_profile_settings_start}, {old_profile_settings_end}")
    app = app[:old_profile_settings_start] + app[old_profile_settings_end:]

    # 8d. Remove duplicate bottom "Settings & Preferences" card from ProfileScreen (gear icon already at top!)
    old_profile_bottom_settings = '''                    Card(
                        onClick = { onOpenDestination("settings") },
                        modifier = Modifier.fillMaxWidth(),
                        shape = RoundedCornerShape(18.dp),
                        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.75f)),
                        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                    ) {
                        Row(
                            Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 13.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(12.dp),
                        ) {
                            Icon(Icons.Default.Settings, contentDescription = null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(21.dp))
                            Column(Modifier.weight(1f)) {
                                NTText("Settings & Preferences", fontWeight = FontWeight.Bold, fontSize = 14.sp)
                                NTText("Language, theme, typography, lock, alerts & updates", fontSize = 11.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                            NTText("›", color = MaterialTheme.colorScheme.onSurfaceVariant, style = MaterialTheme.typography.titleMedium)
                        }
                    }'''
    app = replace_once(app, old_profile_bottom_settings, '', "ProfileScreen duplicate bottom Settings card removal")

    app_path.write_text(app, encoding="utf-8")
    print("Applied NewsTally Android 3.00.51 (Minimal Aesthetic De-Clutter & Built-in Static Pages) successfully.")


if __name__ == "__main__":
    main()
