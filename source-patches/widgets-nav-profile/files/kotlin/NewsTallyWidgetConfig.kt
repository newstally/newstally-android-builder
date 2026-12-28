package `in`.newstally.app.widgets

import android.content.Context
import org.json.JSONObject

data class NewsTallyWidgetPrefs(
    val feedCategory: String = "All",
    val articleCount: Int = 7,
    val themeMode: String = "system",       // system | light | dark | translucent
    val opacityPercent: Int = 100,          // 65 | 80 | 90 | 100
    val cornerStyle: String = "rounded",    // pill | rounded | soft
    val compact: Boolean = false,
    val showCategory: Boolean = true,
    val showTimestamp: Boolean = true,
    val showAiButton: Boolean = true,
    val showRefreshButton: Boolean = true,
    val placeholderText: String = "Search NewsTally...",
    val accent: String = "blue",            // blue | navy | red | monochrome
)

object NewsTallyWidgetPrefsStore {
    private const val PREF_NAME = "newstally_widget_instance_prefs"

    val feedCategories = listOf("All", "Live", "National", "World", "Cricket", "Sports", "Technology", "Business")
    val themeModes = listOf("system" to "System", "light" to "Light", "dark" to "Dark", "translucent" to "Glass")
    val opacityOptions = listOf(100, 90, 80, 65)
    val countOptions = listOf(3, 5, 7, 10)
    val cornerOptions = listOf("pill" to "Pill", "rounded" to "Rounded", "soft" to "Crisp")
    val accentOptions = listOf("blue" to "Blue", "navy" to "Navy", "red" to "Red", "monochrome" to "Mono")

    fun load(context: Context, appWidgetId: Int, fallbackCount: Int = 7): NewsTallyWidgetPrefs {
        val raw = context.applicationContext
            .getSharedPreferences(PREF_NAME, Context.MODE_PRIVATE)
            .getString("widget_$appWidgetId", null)
            ?: return NewsTallyWidgetPrefs(articleCount = fallbackCount.coerceIn(1, 10))
        return runCatching {
            val obj = JSONObject(raw)
            NewsTallyWidgetPrefs(
                feedCategory = obj.optString("feedCategory", "All").ifBlank { "All" },
                articleCount = obj.optInt("articleCount", fallbackCount).coerceIn(1, 10),
                themeMode = obj.optString("themeMode", "system").ifBlank { "system" },
                opacityPercent = obj.optInt("opacityPercent", 100).coerceIn(60, 100),
                cornerStyle = obj.optString("cornerStyle", "rounded").ifBlank { "rounded" },
                compact = obj.optBoolean("compact", false),
                showCategory = obj.optBoolean("showCategory", true),
                showTimestamp = obj.optBoolean("showTimestamp", true),
                showAiButton = obj.optBoolean("showAiButton", true),
                showRefreshButton = obj.optBoolean("showRefreshButton", true),
                placeholderText = obj.optString("placeholderText", "Search NewsTally...").ifBlank { "Search NewsTally..." },
                accent = obj.optString("accent", "blue").ifBlank { "blue" },
            )
        }.getOrDefault(NewsTallyWidgetPrefs(articleCount = fallbackCount.coerceIn(1, 10)))
    }

    fun save(context: Context, appWidgetId: Int, prefs: NewsTallyWidgetPrefs) {
        val json = JSONObject()
            .put("feedCategory", prefs.feedCategory)
            .put("articleCount", prefs.articleCount.coerceIn(1, 10))
            .put("themeMode", prefs.themeMode)
            .put("opacityPercent", prefs.opacityPercent.coerceIn(60, 100))
            .put("cornerStyle", prefs.cornerStyle)
            .put("compact", prefs.compact)
            .put("showCategory", prefs.showCategory)
            .put("showTimestamp", prefs.showTimestamp)
            .put("showAiButton", prefs.showAiButton)
            .put("showRefreshButton", prefs.showRefreshButton)
            .put("placeholderText", prefs.placeholderText.take(40))
            .put("accent", prefs.accent)
        context.applicationContext
            .getSharedPreferences(PREF_NAME, Context.MODE_PRIVATE)
            .edit()
            .putString("widget_$appWidgetId", json.toString())
            .apply()
    }

    fun delete(context: Context, appWidgetId: Int) {
        context.applicationContext
            .getSharedPreferences(PREF_NAME, Context.MODE_PRIVATE)
            .edit()
            .remove("widget_$appWidgetId")
            .apply()
    }

    fun usedCategories(context: Context, widgetIds: IntArray): Set<String> {
        val out = mutableSetOf("All")
        widgetIds.forEach { id ->
            val cat = load(context, id).feedCategory
            if (cat.isNotBlank()) out.add(cat)
        }
        return out
    }
}
