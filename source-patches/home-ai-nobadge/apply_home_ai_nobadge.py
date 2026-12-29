#!/usr/bin/env python3
"""NewsTally Android 3.00.36:
1. Home feed uses the exact same backend-curated Developing Stories, Trending 10,
   and Editor's Choice feeds (/ai/developing, /ai/trending-10, /ai/editors-choice).
2. Add 'See all ->' links on Developing Stories and Editor's Choice sections on Home.
3. Remove all internal 'GROQ AI' / 'SMART DESK' / 'Groq' vendor labels from Android UI.
"""

from pathlib import Path
import sys


def replace_exact(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{path.name}: expected 1 match for [{label}], found {count}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def patch_app_kt(repo: Path) -> None:
    app = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app" / "ui" / "NewsTallyApp.kt"

    # 1. Add state for backend-curated Developing Stories & Trending 10 on HomeScreen
    replace_exact(
        app,
        "    var editorChoices by remember { mutableStateOf(emptyList<NewsArticle>()) }\n",
        """    var editorChoices by remember { mutableStateOf(emptyList<NewsArticle>()) }
    var aiDevelopingPanels by remember { mutableStateOf(emptyList<`in`.newstally.app.data.NativeStorylinePanel>()) }
    var aiTrending10 by remember { mutableStateOf(emptyList<NewsArticle>()) }
""",
        "HomeScreen aiDevelopingPanels & aiTrending10 state",
    )

    # 2. Fetch /ai/developing, /ai/trending-10, /ai/editors-choice right inside HomeScreen's startup loader
    replace_exact(
        app,
        """        val trending = runCatching { repository.trending("24h") }.getOrDefault(emptyList())
        val trending7d = runCatching { repository.trending("7d") }.getOrDefault(emptyList())
        trendingArticles = trending.distinctBy { it.id }.take(25)
        trending7dArticles = trending7d.distinctBy { it.id }.take(25)
        val top50 = runCatching { repository.discoveryFeed("top50", 50).articles }.getOrDefault(emptyList())
        discoveryTop50 = top50.distinctBy { it.id }.take(50)
        val editorialPicks = runCatching { repository.discoveryFeed("editors-choice", 5).articles }.getOrDefault(emptyList())
        editorChoices = editorialPicks.filter { it.whyItMatters.isNotBlank() }.distinctBy { it.id }.take(5)""",
        """        coroutineScope {
            val devTask = async { runCatching { repository.groqDevelopingStories().items }.getOrDefault(emptyList()) }
            val trend10Task = async { runCatching { repository.groqTrending10().items }.getOrDefault(emptyList()) }
            val ecTask = async { runCatching { repository.groqEditorsChoice().items }.getOrDefault(emptyList()) }
            val trendingTask = async { runCatching { repository.trending("24h") }.getOrDefault(emptyList()) }
            val trending7dTask = async { runCatching { repository.trending("7d") }.getOrDefault(emptyList()) }
            val top50Task = async { runCatching { repository.discoveryFeed("top50", 50).articles }.getOrDefault(emptyList()) }

            val devGroups = devTask.await()
            aiDevelopingPanels = devGroups.mapNotNull { g ->
                val lead = g.stories.firstOrNull() ?: return@mapNotNull null
                `in`.newstally.app.data.NativeStorylinePanel(
                    id = g.id,
                    label = g.title,
                    category = g.category,
                    isMatchOrLiveEvent = g.category.equals("Cricket", true) ||
                        g.category.equals("Sports", true) ||
                        g.stories.any { it.isLiveNews },
                    leadStory = lead,
                    followOnStories = g.stories.drop(1),
                    totalUpdates = g.storyCount.coerceAtLeast(g.stories.size),
                    totalViews = g.stories.sumOf { it.views },
                    latestTimestamp = System.currentTimeMillis(),
                )
            }

            val aiTrend = trend10Task.await().distinctBy { it.id }.take(10)
            aiTrending10 = aiTrend

            trendingArticles = trendingTask.await().distinctBy { it.id }.take(25)
            trending7dArticles = trending7dTask.await().distinctBy { it.id }.take(25)
            discoveryTop50 = top50Task.await().distinctBy { it.id }.take(50)

            val aiEc = ecTask.await()
                .map { pick ->
                    val note = pick.discoveryReason.ifBlank { pick.whyItMatters }
                    pick.copy(whyItMatters = note)
                }
                .distinctBy { it.id }
                .take(6)
            editorChoices = if (aiEc.isNotEmpty()) {
                aiEc
            } else {
                val fallbackPicks = runCatching { repository.discoveryFeed("editors-choice", 5).articles }.getOrDefault(emptyList())
                fallbackPicks.filter { it.whyItMatters.isNotBlank() }.distinctBy { it.id }.take(5)
            }
        }""",
        "HomeScreen parallel backend AI feeds loader",
    )

    # 3. Prefer backend-curated Trending 10 & Developing Stories on Home (All tab)
    replace_exact(
        app,
        "    val visibleTrending = remember(trendingEntries) { trendingEntries.map { it.article } }\n",
        "    val visibleTrending = remember(aiTrending10, trendingEntries) { if (aiTrending10.isNotEmpty()) aiTrending10 else trendingEntries.map { it.article } }\n",
        "HomeScreen visibleTrending uses backend Trending 10",
    )
    replace_exact(
        app,
        """    val storylinePanels = remember(visibleArticles, trending7dArticles, category, followedStorylines) {
        val pool = (visibleArticles + (if (category == "All") trending7dArticles else emptyList())).distinctBy { it.id }
        val built = NativeForYouIntelligence.buildStorylinePanels(pool, limit = if (category == "All") 3 else 2)
        built.sortedByDescending { it.id in followedStorylines }
    }""",
        """    val storylinePanels = remember(aiDevelopingPanels, visibleArticles, trending7dArticles, category, followedStorylines) {
        val built = if (category == "All" && aiDevelopingPanels.isNotEmpty()) {
            aiDevelopingPanels.take(4)
        } else {
            val pool = (visibleArticles + (if (category == "All") trending7dArticles else emptyList())).distinctBy { it.id }
            NativeForYouIntelligence.buildStorylinePanels(pool, limit = if (category == "All") 3 else 2)
        }
        built.sortedByDescending { it.id in followedStorylines }
    }""",
        "HomeScreen storylinePanels uses backend Developing Stories",
    )

    # 4. Add clean "See all ->" navigation on Home Developing Stories & Editor's Choice headings
    replace_exact(
        app,
        '                                NtmSectionHeading(title = "Developing Stories")',
        """                                NtmSectionHeading(
                                    title = "Developing Stories",
                                    actionLabel = "See all  →",
                                    onAction = { onOpenCollection("developing") },
                                )""",
        "HomeScreen Developing Stories See all",
    )
    replace_exact(
        app,
        '                                    NtmSectionHeading(title = "Editor\'s Choice")',
        """                                    NtmSectionHeading(
                                        title = "Editor's Choice",
                                        actionLabel = "See all  →",
                                        onAction = { onOpenCollection("editors-choice") },
                                    )""",
        "HomeScreen Editor's Choice See all",
    )
    print("Patched NewsTallyApp.kt -> Home uses backend Developing Stories, Trending 10, and Editor's Choice")


def patch_remove_vendor_labels(repo: Path) -> None:
    ui = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app" / "ui"

    # NativeDiscoveryScreens.kt -> remove GROQ AI / SMART DESK badge chip & unused engineBadge variable completely
    disc = ui / "NativeDiscoveryScreens.kt"
    replace_exact(
        disc,
        '    var engineBadge by remember { mutableStateOf("SMART DESK") }\n',
        '',
        "NativeCollectionsScreen remove engineBadge state",
    )
    disc_txt = disc.read_text(encoding="utf-8")
    for line_to_drop in [
        '                    engineBadge = if (res.engine == "groq") "GROQ AI" else "SMART DESK"\n',
        '                        engineBadge = if (groqRes.engine == "groq") "GROQ AI" else "SMART DESK"\n',
        '                        engineBadge = "SMART DESK"\n',
        '                    engineBadge = "ARCHIVE"\n',
        '                    engineBadge = "DIGEST"\n',
    ]:
        disc_txt = disc_txt.replace(line_to_drop, "")
    disc.write_text(disc_txt, encoding="utf-8")
    replace_exact(
        disc,
        """            Surface(shape = CircleShape, color = MaterialTheme.colorScheme.primaryContainer) {
                NTText(
                    engineBadge,
                    translate = false,
                    fontSize = 9.sp,
                    fontWeight = FontWeight.ExtraBold,
                    color = MaterialTheme.colorScheme.onPrimaryContainer,
                    modifier = Modifier.padding(horizontal = 8.dp, vertical = 3.dp),
                )
            }""",
        "",
        "NativeCollectionsScreen remove GROQ AI / SMART DESK badge",
    )
    replace_exact(
        disc,
        '                    "trending" -> "Views, reads & AI velocity — separate from Top 50."',
        '                    "trending" -> "Most-read momentum stories right now."',
        "NativeCollectionsScreen clean Trending 10 subtitle",
    )

    # NativeProfileHub.kt -> remove "Groq AI" wording
    hub = ui / "NativeProfileHub.kt"
    replace_exact(
        hub,
        '"Groq AI storyline clusters & live timelines"',
        '"Connected storylines & live timelines"',
        "NativeProfileHub remove Groq wording",
    )
    print("Removed all internal GROQ AI / SMART DESK vendor labels from Android UI")


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_home_ai_nobadge.py <private-repo-root>")
    repo = Path(sys.argv[1]).resolve()
    patch_app_kt(repo)
    patch_remove_vendor_labels(repo)
    print("ALL home-ai-nobadge patches applied successfully.")


if __name__ == "__main__":
    main()
