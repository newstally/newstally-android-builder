package `in`.newstally.app.data

import `in`.newstally.app.settings.NativeAiSearchEntry
import `in`.newstally.app.settings.NativeReaderPreferences
import java.text.SimpleDateFormat
import java.util.Locale
import java.util.TimeZone
import kotlin.math.exp
import kotlin.math.ln

data class NativeLocalState(val slug: String, val name: String)
data class NativeRankedStory(val article: NewsArticle, val reason: String, val score: Double, val originalIndex: Int)
data class NativeTrendingTopic(val topic: String, val count: Int, val score: Double)

data class NativeTrendingEntry(
    val article: NewsArticle,
    val rank: Int,
    val score: Double,
    val views: Int,
    val reads: Int,
    val shares: Int,
    val badgeLabel: String,
)

data class NativeStorylinePanel(
    val id: String,
    val label: String,
    val category: String,
    val isMatchOrLiveEvent: Boolean,
    val leadStory: NewsArticle,
    val followOnStories: List<NewsArticle>,
    val totalUpdates: Int,
    val totalViews: Int,
    val latestTimestamp: Long,
)

object NativeForYouIntelligence {
    private val stopWords = (
        "about after again also among and any are because been before being both but can could did does doing down each few for from had has have having here how into its itself just more most not now off once only other our out over own same she should some such than that the their them then there these they this those through too under until very was were what when where which while who will with would your you news latest update updates says said report reports india indian world today live the a an is in on to of as at by it we us do its new their his her no per via may might has have be if pm am day days year years tally desk government minister state court company group officials according sources amid after since yesterday tomorrow video photo watch read"
    ).split(Regex("\\s+")).toSet()

    private val teamAliases = mapOf(
        "ind" to "india", "india" to "india",
        "sl" to "sri lanka", "srilanka" to "sri lanka", "sri" to "sri lanka", "lanka" to "sri lanka",
        "aus" to "australia", "australia" to "australia",
        "eng" to "england", "england" to "england",
        "pak" to "pakistan", "pakistan" to "pakistan",
        "sa" to "south africa", "rsa" to "south africa",
        "nz" to "new zealand", "nzl" to "new zealand",
        "wi" to "west indies", "ban" to "bangladesh", "bangladesh" to "bangladesh",
        "afg" to "afghanistan", "afghanistan" to "afghanistan",
        "zim" to "zimbabwe", "ire" to "ireland",
        "csk" to "csk", "mi" to "mi", "rcb" to "rcb", "kkr" to "kkr",
        "srh" to "srh", "rr" to "rr", "dc" to "dc", "pbks" to "pbks",
        "lsg" to "lsg", "gt" to "gt",
    )

    private val displayCodes = mapOf(
        "india" to "IND", "sri lanka" to "SL", "australia" to "AUS",
        "england" to "ENG", "pakistan" to "PAK", "south africa" to "SA",
        "new zealand" to "NZ", "west indies" to "WI", "bangladesh" to "BAN",
        "afghanistan" to "AFG", "zimbabwe" to "ZIM", "ireland" to "IRE",
    )

    private val matchRegex = Regex(
        """\b([a-z]{2,12})\s+(?:vs\.?|v/s|versus)\s+([a-z]{2,12})\b""",
        RegexOption.IGNORE_CASE,
    )

    private val eventKeywords = setOf(
        "t20", "t20i", "odi", "test", "ipl", "wtc", "final", "semifinal", "series",
        "cricket", "match", "wicket", "century", "squad", "innings", "chase",
        "budget", "election", "verdict", "supreme", "parliament", "earthquake",
        "cyclone", "summit", "treaty", "deal", "strike", "attack", "crash", "launch",
    )

    private val stateNames = mapOf(
        "andhra-pradesh" to "Andhra Pradesh",
        "arunachal-pradesh" to "Arunachal Pradesh",
        "assam" to "Assam",
        "bihar" to "Bihar",
        "chhattisgarh" to "Chhattisgarh",
        "goa" to "Goa",
        "gujarat" to "Gujarat",
        "haryana" to "Haryana",
        "himachal-pradesh" to "Himachal Pradesh",
        "jharkhand" to "Jharkhand",
        "karnataka" to "Karnataka",
        "kerala" to "Kerala",
        "madhya-pradesh" to "Madhya Pradesh",
        "maharashtra" to "Maharashtra",
        "manipur" to "Manipur",
        "meghalaya" to "Meghalaya",
        "mizoram" to "Mizoram",
        "nagaland" to "Nagaland",
        "odisha" to "Odisha",
        "punjab" to "Punjab",
        "rajasthan" to "Rajasthan",
        "sikkim" to "Sikkim",
        "tamil-nadu" to "Tamil Nadu",
        "telangana" to "Telangana",
        "tripura" to "Tripura",
        "uttar-pradesh" to "Uttar Pradesh",
        "uttarakhand" to "Uttarakhand",
        "west-bengal" to "West Bengal",
        "andaman-and-nicobar" to "Andaman & Nicobar Islands",
        "chandigarh" to "Chandigarh",
        "dnh-and-dd" to "Dadra & Nagar Haveli and Daman & Diu",
        "delhi" to "Delhi",
        "jammu-and-kashmir" to "Jammu & Kashmir",
        "ladakh" to "Ladakh",
        "lakshadweep" to "Lakshadweep",
        "puducherry" to "Puducherry",
    )

    fun stateDetailsForSlug(rawSlug: String): NativeLocalState? {
        val slug = rawSlug.trim().lowercase(Locale.ROOT)
        val name = stateNames[slug] ?: return null
        return NativeLocalState(slug, name)
    }

    private val timestampFormats = listOf(
        "yyyy-MM-dd'T'HH:mm:ss.SSSX",
        "yyyy-MM-dd'T'HH:mm:ssX",
        "yyyy-MM-dd HH:mm:ss",
        "yyyy-MM-dd",
    )

    fun storyTimestamp(article: NewsArticle, now: Long = System.currentTimeMillis()): Long {
        val raw = article.publishedAt.ifBlank { article.updatedAt }
        if (raw.isBlank()) return 0L
        for (pattern in timestampFormats) {
            val parsed = runCatching {
                SimpleDateFormat(pattern, Locale.US).apply {
                    timeZone = TimeZone.getTimeZone("UTC")
                    isLenient = false
                }.parse(raw)?.time
            }.getOrNull()
            if (parsed != null && parsed > 0L) return parsed
        }
        return 0L
    }

    fun storyTokens(value: String): Set<String> =
        Regex("[\\p{L}\\p{M}\\p{N}]{3,}")
            .findAll(value.lowercase(Locale.ROOT))
            .map { it.value }
            .filterNot { it in stopWords }
            .toSet()

    private fun signalText(article: NewsArticle): String =
        article.title + " " + article.summary.ifBlank { article.description }

    private fun normalizedMatchKey(article: NewsArticle): Pair<String, String>? {
        val combined = article.title + " " + article.summary.take(140)
        val match = matchRegex.find(combined)
        if (match != null) {
            val rawA = match.groupValues[1].lowercase(Locale.ROOT)
            val rawB = match.groupValues[2].lowercase(Locale.ROOT)
            val a = teamAliases[rawA] ?: rawA
            val b = teamAliases[rawB] ?: rawB
            if (a != b && a.length >= 2 && b.length >= 2) {
                val sorted = listOf(a, b).sorted()
                val labelA = displayCodes[rawA] ?: displayCodes[a] ?: rawA.uppercase(Locale.ROOT)
                val labelB = displayCodes[rawB] ?: displayCodes[b] ?: rawB.uppercase(Locale.ROOT)
                val key = "match:${sorted[0]}-vs-${sorted[1]}"
                val label = "$labelA vs $labelB"
                return key to label
            }
        }
        return null
    }

    private fun normalizedTagSet(article: NewsArticle): Set<String> =
        article.tags.map { it.trim().lowercase(Locale.ROOT).removePrefix("#") }
            .filter { it.length >= 3 && it !in stopWords && !it.equals(article.category, true) }
            .toSet()

    private fun derivePanelLabel(group: List<NewsArticle>): String {
        val matchInfo = group.firstNotNullOfOrNull { normalizedMatchKey(it) }
        if (matchInfo != null) return matchInfo.second
        val freq = mutableMapOf<String, Int>()
        val displayForm = mutableMapOf<String, String>()
        group.forEach { article ->
            val words = Regex("[A-Za-z][A-Za-z0-9'-]{2,}")
                .findAll(article.title)
                .map { it.value }
                .toList()
            val seen = mutableSetOf<String>()
            words.forEach { raw ->
                val lower = raw.lowercase(Locale.ROOT)
                if (lower in stopWords) return@forEach
                if (seen.add(lower)) {
                    freq[lower] = (freq[lower] ?: 0) + 1
                    val existing = displayForm[lower]
                    if (existing == null || raw.first().isUpperCase()) {
                        displayForm[lower] = raw
                    }
                }
            }
        }
        val topWords = freq.entries
            .filter { it.value >= 2 }
            .sortedWith(compareByDescending<Map.Entry<String, Int>> {
                it.value * 10 + (if (displayForm[it.key]?.firstOrNull()?.isUpperCase() == true) 3 else 0) + (if (it.key in eventKeywords) 4 else 0)
            }.thenByDescending { it.key.length })
            .take(3)
            .map { displayForm[it.key] ?: it.key.replaceFirstChar { c -> c.uppercase(Locale.ROOT) } }
        return when {
            topWords.isNotEmpty() -> topWords.joinToString(" ")
            else -> group.first().category.ifBlank { "Developing Story" }
        }
    }

    /**
     * Builds rich developing-story / live-match panels (e.g., "IND vs SL", "Union Budget",
     * or any event with 2+ related stories) across Home, Live, Category, Search, and For You feeds.
     */
    fun buildStorylinePanels(
        items: List<NewsArticle>,
        now: Long = System.currentTimeMillis(),
        maxAgeHours: Long = 120,
        limit: Int = 4,
    ): List<NativeStorylinePanel> {
        val candidates = items.distinctBy { it.id }
            .filter { it.id.isNotBlank() && it.title.isNotBlank() }
            .filter { item ->
                val timestamp = storyTimestamp(item, now)
                timestamp == 0L || now - timestamp <= maxAgeHours * 3_600_000L
            }
        if (candidates.size < 2) return emptyList()

        val parent = IntArray(candidates.size) { it }
        fun find(start: Int): Int {
            var value = start
            while (parent[value] != value) {
                parent[value] = parent[parent[value]]
                value = parent[value]
            }
            return value
        }
        fun union(a: Int, b: Int) {
            val rootA = find(a)
            val rootB = find(b)
            if (rootA != rootB) parent[rootB] = rootA
        }

        val titleTokens = candidates.map { storyTokens(it.title) }
        val tags = candidates.map { normalizedTagSet(it) }
        val matchKeys = candidates.map { normalizedMatchKey(it)?.first }
        val times = candidates.map { storyTimestamp(it, now) }

        for (i in candidates.indices) {
            val a = candidates[i]
            for (j in i + 1 until candidates.size) {
                val b = candidates[j]
                val timeA = times[i]
                val timeB = times[j]
                if (timeA > 0L && timeB > 0L && kotlin.math.abs(timeA - timeB) > 96L * 3_600_000L) continue

                // 1. Explicit backend storyline link
                val explicitGroup = (a.storyGroupId.isNotBlank() && a.storyGroupId == b.storyGroupId) ||
                    (a.followUpTo.isNotBlank() && (a.followUpTo == b.id || a.followUpTo == b.followUpTo)) ||
                    (b.followUpTo.isNotBlank() && b.followUpTo == a.id)
                if (explicitGroup) {
                    union(i, j)
                    continue
                }

                // 2. Match / vs rivalry event (e.g. IND vs SL in Cricket)
                if (matchKeys[i] != null && matchKeys[i] == matchKeys[j]) {
                    union(i, j)
                    continue
                }

                // 3. Shared specific tags (stronger inside same category)
                val sameCategory = a.category.equals(b.category, ignoreCase = true)
                val sharedTags = tags[i].intersect(tags[j])
                if (sharedTags.size >= 3 || (sameCategory && sharedTags.size >= 2)) {
                    union(i, j)
                    continue
                }

                // 4. Smart token / entity overlap (slightly softer inside same category so follow-on reports group cleanly)
                val shared = titleTokens[i].intersect(titleTokens[j]).size
                val minSize = maxOf(1, minOf(titleTokens[i].size, titleTokens[j].size))
                val unionSize = maxOf(1, titleTokens[i].size + titleTokens[j].size - shared)
                val overlapRatio = shared.toDouble() / minSize
                val jaccard = shared.toDouble() / unionSize
                val strongEvent = titleTokens[i].intersect(titleTokens[j]).any { it in eventKeywords }
                if (
                    (shared >= 2 && overlapRatio >= 0.56 && jaccard >= 0.28) ||
                    (sameCategory && shared >= 2 && strongEvent && overlapRatio >= 0.42) ||
                    (sameCategory && shared >= 3 && jaccard >= 0.25)
                ) {
                    union(i, j)
                }
            }
        }

        val groups = linkedMapOf<Int, MutableList<NewsArticle>>()
        candidates.forEachIndexed { index, item ->
            groups.getOrPut(find(index)) { mutableListOf() }.add(item)
        }

        return groups.values
            .filter { it.size >= 2 }
            .map { group ->
                val sorted = group.sortedWith(
                    compareByDescending<NewsArticle> { it.isBreaking }
                        .thenByDescending { storyTimestamp(it, now) }
                        .thenByDescending { it.views + it.reads * 2 }
                )
                val lead = sorted.first()
                val followOns = sorted.drop(1).take(6)
                val isMatch = sorted.any { normalizedMatchKey(it) != null } ||
                    sorted.any { it.category.equals("Cricket", true) || it.isBreaking }
                val label = derivePanelLabel(sorted)
                NativeStorylinePanel(
                    id = lead.storyGroupId.ifBlank { "panel-" + label.lowercase(Locale.ROOT).replace(Regex("[^a-z0-9]+"), "-") },
                    label = label,
                    category = lead.category.ifBlank { "News" },
                    isMatchOrLiveEvent = isMatch,
                    leadStory = lead,
                    followOnStories = followOns,
                    totalUpdates = sorted.size,
                    totalViews = sorted.sumOf { it.views },
                    latestTimestamp = sorted.maxOfOrNull { storyTimestamp(it, now) } ?: 0L,
                )
            }
            .sortedWith(
                compareByDescending<NativeStorylinePanel> { it.isMatchOrLiveEvent && it.totalUpdates >= 2 }
                    .thenByDescending { it.totalUpdates }
                    .thenByDescending { it.totalViews }
                    .thenByDescending { it.latestTimestamp }
            )
            .take(limit.coerceIn(1, 12))
    }

    /**
     * Produces a genuine, strictly Top-50-distinct Trending 10 ranked by real user views/reads/shares
     * plus AI/editorial velocity, recency decay, cross-source coverage, and category diversity.
     */
    fun buildDistinctTrending10(
        analytics24h: List<NewsArticle>,
        analytics7d: List<NewsArticle>,
        feedPool: List<NewsArticle>,
        top50Ids: Set<String>,
        signalsHistory: List<NewsArticle> = emptyList(),
        signalsSaved: List<NewsArticle> = emptyList(),
        now: Long = System.currentTimeMillis(),
        limit: Int = 10,
    ): List<NativeTrendingEntry> {
        val merged = linkedMapOf<String, NewsArticle>()
        fun upsert(article: NewsArticle, boostEngagement: Boolean) {
            if (article.id.isBlank() || article.title.isBlank()) return
            if (article.id in top50Ids) return
            val existing = merged[article.id]
            if (existing == null) {
                merged[article.id] = article
            } else if (boostEngagement) {
                merged[article.id] = existing.copy(
                    views = maxOf(existing.views, article.views),
                    reads = maxOf(existing.reads, article.reads),
                    shares = maxOf(existing.shares, article.shares),
                    engagementScore = maxOf(existing.engagementScore, article.engagementScore),
                    image = existing.image ?: article.image,
                    summary = existing.summary.ifBlank { article.summary },
                    whyItMatters = existing.whyItMatters.ifBlank { article.whyItMatters },
                )
            }
        }
        analytics24h.forEach { upsert(it, true) }
        analytics7d.forEach { upsert(it, true) }
        feedPool.forEach { upsert(it, false) }

        val recent24hIds = analytics24h.map { it.id }.toSet()
        val recent7dIds = analytics7d.map { it.id }.toSet()
        val interestTokens = mutableSetOf<String>()
        (signalsSaved.take(30) + signalsHistory.take(30)).forEach { interestTokens += storyTokens(it.title) }

        data class Scored(val article: NewsArticle, val score: Double, val badge: String)

        val candidates = merged.values.map { article ->
            val ts = storyTimestamp(article, now)
            val ageHours = if (ts > 0L) ((now - ts).coerceAtLeast(0L) / 3_600_000.0) else 72.0
            val engagement = (article.views * 2.8) + (article.reads * 6.5) + (article.shares * 14.0) +
                (ln(1.0 + maxOf(0.0, article.engagementScore)) * 4.0)
            val recencyBoost = 18.0 * exp(-ageHours / 36.0)
            val breakingBoost = if (article.isBreaking) 14.0 else 0.0
            val coverageBoost = minOf(12.0, (article.sourceCount - 1).coerceAtLeast(0) * 3.5)
            val richSummaryBoost = if (article.summary.length >= 60) 3.0 else 0.0
            val imageBoost = if (!article.image.isNullOrBlank()) 2.5 else 0.0
            val windowBoost = when {
                article.id in recent24hIds -> 16.0
                article.id in recent7dIds -> 9.0
                else -> 0.0
            }
            val tokenHits = storyTokens(article.title).intersect(interestTokens).size
            val aiInterestBoost = minOf(6.0, tokenHits * 1.5)
            val totalScore = engagement + recencyBoost + breakingBoost + coverageBoost + richSummaryBoost + imageBoost + windowBoost + aiInterestBoost
            val badge = when {
                article.views > 0 && article.reads > 0 -> "${article.views} views · ${article.reads} reads"
                article.views > 0 -> "${article.views} views"
                article.reads > 0 -> "${article.reads} reads"
                article.isBreaking -> "Breaking · AI Pick"
                article.sourceCount >= 2 -> "${article.sourceCount} reports · AI Velocity"
                else -> "AI Velocity"
            }
            Scored(article, totalScore, badge)
        }.toMutableList()

        val selected = mutableListOf<NativeTrendingEntry>()
        val categoryCount = mutableMapOf<String, Int>()
        val target = limit.coerceIn(1, 20)
        while (candidates.isNotEmpty() && selected.size < target) {
            candidates.sortByDescending { item ->
                val penalty = (categoryCount[item.article.category] ?: 0) * 10.0
                item.score - penalty
            }
            val best = candidates.removeAt(0)
            val rank = selected.size + 1
            selected += NativeTrendingEntry(
                article = best.article,
                rank = rank,
                score = best.score,
                views = best.article.views,
                reads = best.article.reads,
                shares = best.article.shares,
                badgeLabel = best.badge,
            )
            categoryCount[best.article.category] = (categoryCount[best.article.category] ?: 0) + 1
        }
        return selected
    }

    fun rankForYouStories(
        items: List<NewsArticle>,
        history: List<NewsArticle>,
        saved: List<NewsArticle>,
        aiHistory: List<NativeAiSearchEntry>,
        searchHistory: List<String>,
        prefs: NativeReaderPreferences,
        localState: NativeLocalState? = null,
        now: Long = System.currentTimeMillis(),
        limit: Int = Int.MAX_VALUE,
    ): List<NativeRankedStory> {
        if (!prefs.personalizationPaused && items.any { it.recommendationRank != null }) {
            return items.asSequence()
                .filter { it.id.isNotBlank() && it.title.isNotBlank() }
                .filterNot { it.id in prefs.hiddenStories || it.category in prefs.hiddenCategories }
                .sortedBy { it.recommendationRank ?: Int.MAX_VALUE }
                .mapIndexed { index, article -> NativeRankedStory(
                    article = article,
                    reason = article.recommendationReason.ifBlank { "Based on your interests" },
                    score = article.recommendationScore ?: 0.0,
                    originalIndex = index,
                ) }
                .take(limit.coerceAtLeast(1)).toList()
        }
        val hidden = prefs.hiddenStories
        val hiddenCategories = prefs.hiddenCategories
        val categorySignals = mutableMapOf<String, Double>()
        val keywordSignals = mutableMapOf<String, Double>()
        val aiKeywordSignals = mutableMapOf<String, Double>()
        val searchKeywordSignals = mutableMapOf<String, Double>()

        fun addSignal(article: NewsArticle, weight: Double, target: MutableMap<String, Double>, includeCategory: Boolean) {
            if (article.title.isBlank()) return
            if (includeCategory && article.category.isNotBlank()) {
                val category = article.category.lowercase(Locale.ROOT)
                categorySignals[category] = (categorySignals[category] ?: 0.0) + weight
            }
            storyTokens(signalText(article)).forEach { token ->
                target[token] = (target[token] ?: 0.0) + weight
            }
        }

        val paused = prefs.personalizationPaused
        if (!paused) {
            history.take(80).forEach { addSignal(it, 1.4, keywordSignals, true) }
            saved.take(80).forEach { addSignal(it, 2.2, keywordSignals, true) }
            searchHistory.take(12).forEachIndexed { index, query ->
                val weight = 1.55 * exp(-index / 6.0)
                addSignal(NewsArticle(id = "search-$index", title = query), weight, searchKeywordSignals, false)
            }
            aiHistory.take(50).forEach { entry ->
                val ageDays = if (entry.savedAt > 0L) {
                    ((now - entry.savedAt).coerceAtLeast(0L) / 86_400_000.0)
                } else 61.0
                if (ageDays <= 60.0) {
                    val weight = 1.35 * exp(-ageDays / 25.0)
                    addSignal(
                        NewsArticle(id = "ai-${entry.savedAt}", title = entry.query, summary = entry.answer),
                        weight,
                        aiKeywordSignals,
                        false,
                    )
                }
            }
        }

        val followed = if (paused) emptySet() else prefs.followedCategories
        val ranked = items.mapIndexedNotNull { index, article ->
            if (article.id.isBlank() || article.title.isBlank()) return@mapIndexedNotNull null
            if (article.id in hidden || article.category in hiddenCategories) return@mapIndexedNotNull null
            val tokens = storyTokens(signalText(article))
            var topicScore = 0.0
            var aiTopicScore = 0.0
            var searchTopicScore = 0.0
            tokens.forEach { token ->
                topicScore += keywordSignals[token] ?: 0.0
                aiTopicScore += aiKeywordSignals[token] ?: 0.0
                searchTopicScore += searchKeywordSignals[token] ?: 0.0
            }
            val categoryScore = categorySignals[article.category.lowercase(Locale.ROOT)] ?: 0.0
            val followedScore = if (article.category in followed) 30.0 else 0.0
            val localScore = if (!paused && localState != null && (
                    article.state.equals(localState.slug, true) ||
                        article.stateName.equals(localState.name, true)
                )
            ) 18.0 else 0.0
            val published = storyTimestamp(article, now)
            val ageHours = if (published > 0L) ((now - published).coerceAtLeast(0L) / 3_600_000.0) else 120.0
            val freshness = 22.0 * exp(-ageHours / 60.0)
            val relevance = minOf(
                48.0,
                categoryScore * 4.0 + topicScore * 2.2 + aiTopicScore * 1.6 + searchTopicScore * 1.5,
            )
            val engagementBoost = minOf(8.0, article.views * 0.4 + article.reads * 1.0)
            val completeness = (if (article.summary.isNotBlank() || article.description.isNotBlank()) 3.0 else 0.0) +
                (if (!article.image.isNullOrBlank()) 2.0 else 0.0)
            val score = relevance + followedScore + localScore + freshness + completeness + engagementBoost - (index * 0.0001)
            val reason = when {
                paused -> "Personalisation paused · Recent coverage"
                localScore > 0 -> "Local to you"
                article.category in followed -> "A topic you follow"
                aiTopicScore >= 2.0 -> "Based on your NewsTally AI searches"
                searchTopicScore >= 1.5 -> "Based on your recent searches"
                relevance >= 9.0 -> "Based on your reading interests"
                else -> "A fresh NewsTally update"
            }
            NativeRankedStory(article, reason, score, index)
        }.toMutableList()

        val selected = mutableListOf<NativeRankedStory>()
        val categoryCounts = mutableMapOf<String, Int>()
        val selectionLimit = limit.coerceAtLeast(1).coerceAtMost(ranked.size)
        while (ranked.isNotEmpty() && selected.size < selectionLimit) {
            ranked.sortWith(
                compareByDescending<NativeRankedStory> {
                    it.score - ((categoryCounts[it.article.category] ?: 0) * 8.0)
                }.thenBy { it.originalIndex }
            )
            val next = ranked.removeAt(0)
            selected += next
            categoryCounts[next.article.category] = (categoryCounts[next.article.category] ?: 0) + 1
        }
        return selected
    }

    fun buildStoryClusters(
        items: List<NewsArticle>,
        now: Long = System.currentTimeMillis(),
        maxAgeHours: Long = 96,
        limit: Int = 3,
    ): List<List<NewsArticle>> {
        val panels = buildStorylinePanels(items, now = now, maxAgeHours = maxAgeHours, limit = limit)
        return panels.map { listOf(it.leadStory) + it.followOnStories }
    }

    fun buildTrendingTopics(
        items: List<NewsArticle>,
        now: Long = System.currentTimeMillis(),
    ): List<NativeTrendingTopic> {
        val terms = mutableMapOf<String, Pair<Int, Double>>()
        items.forEach { article ->
            if (article.title.isBlank()) return@forEach
            val timestamp = storyTimestamp(article, now)
            val ageHours = if (timestamp > 0L) ((now - timestamp).coerceAtLeast(0L) / 3_600_000.0) else 96.0
            if (ageHours > 96.0) return@forEach
            val weight = exp(-ageHours / 48.0) + minOf(1.5, article.views * 0.08 + article.reads * 0.15)
            storyTokens(article.title).forEach { token ->
                val old = terms[token] ?: (0 to 0.0)
                terms[token] = (old.first + 1) to (old.second + weight)
            }
        }
        return terms.entries.filter { it.value.first >= 2 }
            .map { NativeTrendingTopic(it.key, it.value.first, it.value.second) }
            .sortedWith(compareByDescending<NativeTrendingTopic> { it.score }.thenByDescending { it.count }.thenBy { it.topic })
            .take(8)
    }

    fun getStateStories(items: List<NewsArticle>, state: NativeLocalState?): List<NewsArticle> {
        if (state == null) return emptyList()
        return items.filter {
            it.state.equals(state.slug, true) || it.stateName.equals(state.name, true)
        }.sortedByDescending { storyTimestamp(it) }.take(6)
    }
}
