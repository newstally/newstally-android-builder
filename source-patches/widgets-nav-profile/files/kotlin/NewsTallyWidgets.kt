package `in`.newstally.app.widgets

import android.appwidget.AppWidgetManager
import android.content.Context
import android.content.Intent
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.glance.ColorFilter
import androidx.glance.GlanceId
import androidx.glance.GlanceModifier
import androidx.glance.Image
import androidx.glance.ImageProvider
import androidx.glance.action.ActionParameters
import androidx.glance.action.clickable
import androidx.glance.appwidget.GlanceAppWidget
import androidx.glance.appwidget.GlanceAppWidgetManager
import androidx.glance.appwidget.GlanceAppWidgetReceiver
import androidx.glance.appwidget.action.ActionCallback
import androidx.glance.appwidget.action.actionRunCallback
import androidx.glance.appwidget.action.actionStartActivity
import androidx.glance.appwidget.cornerRadius
import androidx.glance.appwidget.lazy.LazyColumn
import androidx.glance.appwidget.lazy.itemsIndexed
import androidx.glance.appwidget.provideContent
import androidx.glance.background
import androidx.glance.color.ColorProvider as DayNightColorProvider
import androidx.glance.layout.Alignment
import androidx.glance.layout.Box
import androidx.glance.layout.Column
import androidx.glance.layout.Row
import androidx.glance.layout.Spacer
import androidx.glance.layout.fillMaxHeight
import androidx.glance.layout.fillMaxSize
import androidx.glance.layout.fillMaxWidth
import androidx.glance.layout.height
import androidx.glance.layout.padding
import androidx.glance.layout.size
import androidx.glance.layout.width
import androidx.glance.text.FontWeight
import androidx.glance.text.Text
import androidx.glance.text.TextStyle
import androidx.glance.unit.ColorProvider
import `in`.newstally.app.MainActivity
import `in`.newstally.app.R
import `in`.newstally.app.data.NewsTallyRepository
import `in`.newstally.app.language.NewsTallyLanguages
import `in`.newstally.app.settings.NativeSettingsStore
import `in`.newstally.app.ui.NativeStaticTranslations

private val OPEN_DESTINATION_PARAMETER = ActionParameters.Key<String>(MainActivity.EXTRA_OPEN_DESTINATION)

private suspend fun localizedWidgetLabel(context: Context, source: String): String {
    // Widgets use the same bundled phrase table as the app. No network or model download.
    val preference = runCatching { NativeSettingsStore.languagePreference(context) }.getOrDefault("auto")
    val languageCode = if (preference == "auto") NewsTallyLanguages.deviceLanguageCode() else preference
    return NativeStaticTranslations.translate(source, languageCode)
}

private fun resolveWidgetId(context: Context, glanceId: GlanceId): Int =
    runCatching { GlanceAppWidgetManager(context).getAppWidgetId(glanceId) }
        .getOrDefault(AppWidgetManager.INVALID_APPWIDGET_ID)

private fun openAppIntent(context: Context, destination: String): Intent =
    Intent(context, MainActivity::class.java).apply {
        putExtra(MainActivity.EXTRA_OPEN_DESTINATION, destination)
        addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP)
    }

private fun openConfigIntent(context: Context, appWidgetId: Int): Intent =
    Intent(context, NewsTallyWidgetConfigActivity::class.java).apply {
        action = AppWidgetManager.ACTION_APPWIDGET_CONFIGURE
        putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, appWidgetId)
        addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP)
    }

private fun widgetBgProvider(prefs: NewsTallyWidgetPrefs): ColorProvider {
    val alpha = (prefs.opacityPercent.coerceIn(60, 100) / 100f)
    return when (prefs.themeMode) {
        "light" -> DayNightColorProvider(
            day = Color(0xFFFFFFFF).copy(alpha = alpha),
            night = Color(0xFFFFFFFF).copy(alpha = alpha),
        )
        "dark" -> DayNightColorProvider(
            day = Color(0xFF121821).copy(alpha = alpha),
            night = Color(0xFF121821).copy(alpha = alpha),
        )
        "translucent" -> DayNightColorProvider(
            day = Color(0xFFF8FAFC).copy(alpha = 0.80f),
            night = Color(0xFF0F172A).copy(alpha = 0.78f),
        )
        else -> ColorProvider(R.color.nt_widget_background)
    }
}

private fun widgetInkProvider(prefs: NewsTallyWidgetPrefs): ColorProvider = when (prefs.themeMode) {
    "light" -> DayNightColorProvider(day = Color(0xFF0F172A), night = Color(0xFF0F172A))
    "dark" -> DayNightColorProvider(day = Color(0xFFF8FAFC), night = Color(0xFFF8FAFC))
    "translucent" -> DayNightColorProvider(day = Color(0xFF0F172A), night = Color(0xFFF8FAFC))
    else -> ColorProvider(R.color.nt_widget_ink)
}

private fun widgetMutedProvider(prefs: NewsTallyWidgetPrefs): ColorProvider = when (prefs.themeMode) {
    "light" -> DayNightColorProvider(day = Color(0xFF64748B), night = Color(0xFF64748B))
    "dark" -> DayNightColorProvider(day = Color(0xFF94A3B8), night = Color(0xFF94A3B8))
    "translucent" -> DayNightColorProvider(day = Color(0xFF475569), night = Color(0xFFCBD5E1))
    else -> ColorProvider(R.color.nt_widget_muted)
}

private fun widgetDividerProvider(prefs: NewsTallyWidgetPrefs): ColorProvider = when (prefs.themeMode) {
    "light" -> DayNightColorProvider(day = Color(0xFFE2E8F0), night = Color(0xFFE2E8F0))
    "dark" -> DayNightColorProvider(day = Color(0xFF263244), night = Color(0xFF263244))
    else -> DayNightColorProvider(day = Color(0xFFE2E8F0), night = Color(0xFF263244))
}

private fun widgetAccentColor(prefs: NewsTallyWidgetPrefs): ColorProvider = when (prefs.accent) {
    "navy" -> DayNightColorProvider(day = Color(0xFF022470), night = Color(0xFF60A5FA))
    "red" -> DayNightColorProvider(day = Color(0xFFDC2626), night = Color(0xFFF87171))
    "monochrome" -> widgetInkProvider(prefs)
    else -> DayNightColorProvider(day = Color(0xFF1769E0), night = Color(0xFF79AEFF))
}

private fun widgetLogoDrawable(prefs: NewsTallyWidgetPrefs): Int = when {
    prefs.accent == "monochrome" && prefs.themeMode == "dark" -> R.drawable.ic_nt_logo_white
    prefs.accent == "monochrome" -> R.drawable.ic_nt_logo_dark
    prefs.accent == "navy" && prefs.themeMode == "dark" -> R.drawable.ic_nt_logo_white
    prefs.themeMode == "dark" -> R.drawable.ic_nt_logo_white
    else -> R.drawable.ic_nt_logo_blue
}

private fun widgetSearchCorner(prefs: NewsTallyWidgetPrefs): Dp = when (prefs.cornerStyle) {
    "soft" -> 12.dp
    "rounded" -> 20.dp
    else -> 28.dp
}

private fun widgetFeedCorner(prefs: NewsTallyWidgetPrefs): Dp = when (prefs.cornerStyle) {
    "soft" -> 10.dp
    "rounded" -> 18.dp
    else -> 26.dp
}

private fun relativeWidgetTime(raw: String): String {
    if (raw.isBlank()) return ""
    val ts = runCatching { java.time.Instant.parse(raw).toEpochMilli() }.getOrNull()
        ?: runCatching { java.time.OffsetDateTime.parse(raw).toInstant().toEpochMilli() }.getOrNull()
        ?: return raw.take(10)
    val diffMin = ((System.currentTimeMillis() - ts).coerceAtLeast(0L)) / 60_000L
    return when {
        diffMin < 2 -> "Just now"
        diffMin < 60 -> "${diffMin}m ago"
        diffMin < 24 * 60 -> "${diffMin / 60}h ago"
        else -> "${diffMin / (24 * 60)}d ago"
    }
}

/**
 * Clean Google-style pill Search Widget.
 * Shows ONLY the crisp NT notification logo, search hint, AI quick-ask button, and search icon.
 * NEVER renders news articles inside the Search widget.
 */
class NewsTallySearchWidget : GlanceAppWidget() {
    override suspend fun provideGlance(context: Context, id: GlanceId) {
        val appWidgetId = resolveWidgetId(context, id)
        val prefs = NewsTallyWidgetPrefsStore.load(context, appWidgetId, fallbackCount = 1)
        val searchLabel = localizedWidgetLabel(context, prefs.placeholderText)
        val bg = widgetBgProvider(prefs)
        val ink = widgetInkProvider(prefs)
        val muted = widgetMutedProvider(prefs)
        val accent = widgetAccentColor(prefs)
        val corner = widgetSearchCorner(prefs)
        val logoRes = widgetLogoDrawable(prefs)

        provideContent {
            Box(
                modifier = GlanceModifier
                    .fillMaxSize()
                    .padding(horizontal = 4.dp, vertical = 4.dp),
                contentAlignment = Alignment.Center,
            ) {
                Row(
                    modifier = GlanceModifier
                        .fillMaxWidth()
                        .height(50.dp)
                        .cornerRadius(corner)
                        .background(bg)
                        .padding(start = 14.dp, end = 8.dp)
                        .clickable(actionStartActivity(openAppIntent(context, "search"))),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Image(
                        provider = ImageProvider(logoRes),
                        contentDescription = "NewsTally",
                        modifier = GlanceModifier.size(26.dp),
                    )
                    Spacer(GlanceModifier.width(12.dp))
                    Text(
                        text = searchLabel,
                        maxLines = 1,
                        modifier = GlanceModifier.defaultWeight(),
                        style = TextStyle(color = muted, fontSize = 14.sp, fontWeight = FontWeight.Medium),
                    )
                    if (prefs.showAiButton) {
                        Box(
                            modifier = GlanceModifier
                                .size(34.dp)
                                .cornerRadius(17.dp)
                                .background(
                                    DayNightColorProvider(
                                        day = Color(0xFFEFF6FF),
                                        night = Color(0xFF1E3A8A).copy(alpha = 0.55f),
                                    )
                                )
                                .clickable(actionStartActivity(openAppIntent(context, "ask"))),
                            contentAlignment = Alignment.Center,
                        ) {
                            Image(
                                provider = ImageProvider(R.drawable.ic_widget_ai),
                                contentDescription = "Ask NewsTally AI",
                                modifier = GlanceModifier.size(18.dp),
                                colorFilter = ColorFilter.tint(accent),
                            )
                        }
                        Spacer(GlanceModifier.width(4.dp))
                    }
                    Box(
                        modifier = GlanceModifier
                            .size(34.dp)
                            .cornerRadius(17.dp)
                            .clickable(actionStartActivity(openAppIntent(context, "search"))),
                        contentAlignment = Alignment.Center,
                    ) {
                        Image(
                            provider = ImageProvider(R.drawable.ic_widget_search),
                            contentDescription = "Search",
                            modifier = GlanceModifier.size(20.dp),
                            colorFilter = ColorFilter.tint(ink),
                        )
                    }
                }
            }
        }
    }
}

/**
 * Full scrollable Google News-style NewsTally Feed Widget.
 * Supports per-widget customization via Android long-press -> Edit (NewsTallyWidgetConfigActivity).
 */
class NewsTallyLatestWidget : GlanceAppWidget() {
    override suspend fun provideGlance(context: Context, id: GlanceId) {
        val appWidgetId = resolveWidgetId(context, id)
        val fallbackCount = runCatching { NativeSettingsStore.widgetArticleCount(context) }.getOrDefault(5)
        val prefs = NewsTallyWidgetPrefsStore.load(context, appWidgetId, fallbackCount = fallbackCount)
        val targetCategory = prefs.feedCategory.ifBlank { "All" }
        val limit = prefs.articleCount.coerceIn(1, 10)

        val articles = loadWidgetContentOrFallback(
            timeoutMillis = 2_500L,
            fallback = emptyList(),
        ) {
            val repo = NewsTallyRepository(context.applicationContext)
            if (targetCategory.equals("Live", true)) {
                repo.cachedLiveWidgetFeed()
                    ?: repo.cachedHomeFeed("All")?.articles.orEmpty()
                        .filter { it.id.isNotBlank() && it.title.isNotBlank() }
                        .take(limit)
            } else {
                val primary = repo.cachedHomeFeed(targetCategory)?.articles.orEmpty()
                val source = if (primary.isNotEmpty()) primary else repo.cachedHomeFeed("All")?.articles.orEmpty()
                source.filter { it.id.isNotBlank() && it.title.isNotBlank() }.take(limit)
            }
        }

        val headerTitle = when {
            targetCategory.equals("All", true) -> localizedWidgetLabel(context, "Top Stories")
            targetCategory.equals("Live", true) -> localizedWidgetLabel(context, "Live News")
            else -> targetCategory
        }
        val emptyLabel = localizedWidgetLabel(context, "Tap refresh to load the latest NewsTally feed.")
        val viewAllLabel = localizedWidgetLabel(context, "View full feed  →")
        val bg = widgetBgProvider(prefs)
        val ink = widgetInkProvider(prefs)
        val muted = widgetMutedProvider(prefs)
        val divider = widgetDividerProvider(prefs)
        val accent = widgetAccentColor(prefs)
        val corner = widgetFeedCorner(prefs)
        val logoRes = widgetLogoDrawable(prefs)
        val rowPadV = if (prefs.compact) 6.dp else 9.dp
        val isLiveFeed = targetCategory.equals("Live", true)

        provideContent {
            Column(
                modifier = GlanceModifier
                    .fillMaxSize()
                    .cornerRadius(corner)
                    .background(bg)
                    .padding(horizontal = 12.dp, vertical = 10.dp),
            ) {
                // Header: Exact NT notification icon + Feed Title + LIVE badge + Refresh + Settings
                Row(
                    modifier = GlanceModifier.fillMaxWidth().padding(bottom = 8.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Row(
                        modifier = GlanceModifier
                            .defaultWeight()
                            .clickable(actionStartActivity(openAppIntent(context, if (isLiveFeed) "live" else "home"))),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Image(
                            provider = ImageProvider(logoRes),
                            contentDescription = "NewsTally",
                            modifier = GlanceModifier.size(22.dp),
                        )
                        Spacer(GlanceModifier.width(8.dp))
                        Text(
                            text = headerTitle,
                            maxLines = 1,
                            style = TextStyle(color = ink, fontSize = 15.sp, fontWeight = FontWeight.Bold),
                        )
                        if (isLiveFeed) {
                            Spacer(GlanceModifier.width(6.dp))
                            Box(
                                modifier = GlanceModifier
                                    .cornerRadius(8.dp)
                                    .background(Color(0x28EF4444))
                                    .padding(horizontal = 6.dp, vertical = 2.dp),
                            ) {
                                Text(
                                    text = "LIVE",
                                    style = TextStyle(color = DayNightColorProvider(Color(0xFFDC2626), Color(0xFFF87171)), fontSize = 9.sp, fontWeight = FontWeight.Bold),
                                )
                            }
                        }
                    }
                    if (prefs.showRefreshButton) {
                        Box(
                            modifier = GlanceModifier
                                .size(30.dp)
                                .cornerRadius(15.dp)
                                .clickable(actionRunCallback<RefreshLatestWidgetAction>()),
                            contentAlignment = Alignment.Center,
                        ) {
                            Image(
                                provider = ImageProvider(R.drawable.ic_widget_refresh),
                                contentDescription = "Refresh",
                                modifier = GlanceModifier.size(18.dp),
                                colorFilter = ColorFilter.tint(muted),
                            )
                        }
                    }
                    if (appWidgetId != AppWidgetManager.INVALID_APPWIDGET_ID) {
                        Spacer(GlanceModifier.width(2.dp))
                        Box(
                            modifier = GlanceModifier
                                .size(30.dp)
                                .cornerRadius(15.dp)
                                .clickable(actionStartActivity(openConfigIntent(context, appWidgetId))),
                            contentAlignment = Alignment.Center,
                        ) {
                            Image(
                                provider = ImageProvider(R.drawable.ic_widget_settings),
                                contentDescription = "Widget settings",
                                modifier = GlanceModifier.size(17.dp),
                                colorFilter = ColorFilter.tint(muted),
                            )
                        }
                    }
                }

                // Hairline divider
                Box(modifier = GlanceModifier.fillMaxWidth().height(1.dp).background(divider)) {}

                if (articles.isEmpty()) {
                    Box(
                        modifier = GlanceModifier.fillMaxWidth().defaultWeight(),
                        contentAlignment = Alignment.Center,
                    ) {
                        Text(
                            text = emptyLabel,
                            style = TextStyle(color = muted, fontSize = 12.sp),
                        )
                    }
                } else {
                    LazyColumn(
                        modifier = GlanceModifier.fillMaxWidth().defaultWeight(),
                    ) {
                        itemsIndexed(articles) { index, article ->
                            val destination = (if (article.isLiveNews || isLiveFeed) "live:" else "article:") + article.id
                            val metaParts = buildList {
                                if (prefs.showCategory && article.category.isNotBlank()) add(article.category.uppercase())
                                if (prefs.showTimestamp) {
                                    val t = relativeWidgetTime(article.publishedAt)
                                    if (t.isNotBlank()) add(t)
                                }
                            }
                            Column(
                                modifier = GlanceModifier
                                    .fillMaxWidth()
                                    .clickable(actionStartActivity(openAppIntent(context, destination)))
                                    .padding(vertical = rowPadV),
                            ) {
                                if (metaParts.isNotEmpty()) {
                                    Text(
                                        text = metaParts.joinToString("  ·  "),
                                        maxLines = 1,
                                        style = TextStyle(
                                            color = if (prefs.showCategory) accent else muted,
                                            fontSize = 10.sp,
                                            fontWeight = FontWeight.Bold,
                                        ),
                                    )
                                    Spacer(GlanceModifier.height(2.dp))
                                }
                                Text(
                                    text = article.title,
                                    maxLines = if (prefs.compact) 2 else 3,
                                    style = TextStyle(
                                        color = ink,
                                        fontSize = if (prefs.compact) 12.sp else 13.sp,
                                        fontWeight = FontWeight.Bold,
                                    ),
                                )
                                if (!prefs.compact && article.summary.isNotBlank()) {
                                    Spacer(GlanceModifier.height(2.dp))
                                    Text(
                                        text = article.summary,
                                        maxLines = 1,
                                        style = TextStyle(color = muted, fontSize = 11.sp),
                                    )
                                }
                            }
                            if (index < articles.lastIndex) {
                                Box(modifier = GlanceModifier.fillMaxWidth().height(1.dp).background(divider)) {}
                            }
                        }
                    }
                }

                // Compact footer bar
                Box(modifier = GlanceModifier.fillMaxWidth().height(1.dp).background(divider)) {}
                Row(
                    modifier = GlanceModifier.fillMaxWidth().padding(top = 6.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text(
                        text = viewAllLabel,
                        modifier = GlanceModifier
                            .defaultWeight()
                            .clickable(actionStartActivity(openAppIntent(context, if (isLiveFeed) "live" else "home"))),
                        style = TextStyle(color = accent, fontSize = 11.sp, fontWeight = FontWeight.Bold),
                    )
                    Text(
                        text = "Search",
                        modifier = GlanceModifier.clickable(actionStartActivity(openAppIntent(context, "search"))),
                        style = TextStyle(color = muted, fontSize = 11.sp, fontWeight = FontWeight.Medium),
                    )
                }
            }
        }
    }
}

class RefreshLatestWidgetAction : ActionCallback {
    override suspend fun onAction(
        context: Context,
        glanceId: GlanceId,
        parameters: ActionParameters,
    ) {
        NativeWidgetRefreshWorker.enqueueNow(context)
        NewsTallyLatestWidget().update(context, glanceId)
    }
}

class NewsTallySearchWidgetReceiver : GlanceAppWidgetReceiver() {
    override val glanceAppWidget: GlanceAppWidget = NewsTallySearchWidget()

    override fun onDeleted(context: Context, appWidgetIds: IntArray) {
        super.onDeleted(context, appWidgetIds)
        appWidgetIds.forEach { NewsTallyWidgetPrefsStore.delete(context, it) }
    }
}

class NewsTallyLatestWidgetReceiver : GlanceAppWidgetReceiver() {
    override val glanceAppWidget: GlanceAppWidget = NewsTallyLatestWidget()

    override fun onEnabled(context: Context) {
        super.onEnabled(context)
        NativeWidgetRefreshWorker.schedule(context)
    }

    override fun onUpdate(
        context: Context,
        appWidgetManager: AppWidgetManager,
        appWidgetIds: IntArray,
    ) {
        super.onUpdate(context, appWidgetManager, appWidgetIds)
        NativeWidgetRefreshWorker.enqueueNow(context)
    }

    override fun onDeleted(context: Context, appWidgetIds: IntArray) {
        super.onDeleted(context, appWidgetIds)
        appWidgetIds.forEach { NewsTallyWidgetPrefsStore.delete(context, it) }
    }

    override fun onDisabled(context: Context) {
        super.onDisabled(context)
        NativeWidgetRefreshWorker.cancel(context)
    }
}
