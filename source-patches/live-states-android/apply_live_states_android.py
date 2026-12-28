#!/usr/bin/env python3
"""Patch NewsTally Kotlin-native Android LiveScreen with Google News-style 28 States + 8 UTs selector."""

from pathlib import Path
import sys


def replace_exact(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if new in text:
        print(f"[skip] {label}: already applied")
        return
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected 1 match in {path}, found {count}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"[ok]   {label}")


def patch_repository(root: Path) -> None:
    path = root / "native-android/app/src/main/java/in/newstally/app/data/NewsTallyRepository.kt"
    old_fn = """    suspend fun liveNews(category: String = "All", query: String = "", cursor: String? = null): LiveNewsPage {
        val params = linkedMapOf("limit" to "30")
        if (!category.equals("All", true)) params["category"] = category
        if (query.length >= 2) params["q"] = query"""
    new_fn = """    suspend fun liveNews(category: String = "All", query: String = "", cursor: String? = null, state: String = "ALL"): LiveNewsPage {
        val params = linkedMapOf("limit" to "30")
        if (!category.equals("All", true)) params["category"] = category
        if (state.isNotBlank() && !state.equals("ALL", true)) params["state"] = state.uppercase()
        if (query.length >= 2) params["q"] = query"""
    replace_exact(path, old_fn, new_fn, "NewsTallyRepository.kt state parameter")


def patch_live_screen(root: Path) -> None:
    path = root / "native-android/app/src/main/java/in/newstally/app/ui/NewsTallyApp.kt"
    old_state = """@Composable
private fun LiveScreen(repository: NewsTallyRepository, onArticle: (NewsArticle) -> Unit) {
    val categories = listOf("All", "National", "World", "Business", "Sports", "Cricket", "Technology")
    var selectedCategory by remember { mutableStateOf("All") }"""
    new_state = """private data class IndiaRegionOption(val code: String, val name: String, val short: String, val type: String)

private val INDIA_LIVE_REGIONS = listOf(
    IndiaRegionOption("ALL", "All India", "All India", "all"),
    IndiaRegionOption("AP", "Andhra Pradesh", "Andhra Pradesh", "state"),
    IndiaRegionOption("AR", "Arunachal Pradesh", "Arunachal", "state"),
    IndiaRegionOption("AS", "Assam", "Assam", "state"),
    IndiaRegionOption("BR", "Bihar", "Bihar", "state"),
    IndiaRegionOption("CG", "Chhattisgarh", "Chhattisgarh", "state"),
    IndiaRegionOption("GA", "Goa", "Goa", "state"),
    IndiaRegionOption("GJ", "Gujarat", "Gujarat", "state"),
    IndiaRegionOption("HR", "Haryana", "Haryana", "state"),
    IndiaRegionOption("HP", "Himachal Pradesh", "Himachal", "state"),
    IndiaRegionOption("JH", "Jharkhand", "Jharkhand", "state"),
    IndiaRegionOption("KA", "Karnataka", "Karnataka", "state"),
    IndiaRegionOption("KL", "Kerala", "Kerala", "state"),
    IndiaRegionOption("MP", "Madhya Pradesh", "MP", "state"),
    IndiaRegionOption("MH", "Maharashtra", "Maharashtra", "state"),
    IndiaRegionOption("MN", "Manipur", "Manipur", "state"),
    IndiaRegionOption("ML", "Meghalaya", "Meghalaya", "state"),
    IndiaRegionOption("MZ", "Mizoram", "Mizoram", "state"),
    IndiaRegionOption("NL", "Nagaland", "Nagaland", "state"),
    IndiaRegionOption("OD", "Odisha", "Odisha", "state"),
    IndiaRegionOption("PB", "Punjab", "Punjab", "state"),
    IndiaRegionOption("RJ", "Rajasthan", "Rajasthan", "state"),
    IndiaRegionOption("SK", "Sikkim", "Sikkim", "state"),
    IndiaRegionOption("TN", "Tamil Nadu", "Tamil Nadu", "state"),
    IndiaRegionOption("TS", "Telangana", "Telangana", "state"),
    IndiaRegionOption("TR", "Tripura", "Tripura", "state"),
    IndiaRegionOption("UP", "Uttar Pradesh", "UP", "state"),
    IndiaRegionOption("UK", "Uttarakhand", "Uttarakhand", "state"),
    IndiaRegionOption("WB", "West Bengal", "West Bengal", "state"),
    IndiaRegionOption("AN", "Andaman and Nicobar Islands", "Andaman & Nicobar", "ut"),
    IndiaRegionOption("CH", "Chandigarh", "Chandigarh", "ut"),
    IndiaRegionOption("DN", "Dadra and Nagar Haveli and Daman and Diu", "Daman & Diu", "ut"),
    IndiaRegionOption("DL", "Delhi", "Delhi", "ut"),
    IndiaRegionOption("JK", "Jammu and Kashmir", "J&K", "ut"),
    IndiaRegionOption("LA", "Ladakh", "Ladakh", "ut"),
    IndiaRegionOption("LD", "Lakshadweep", "Lakshadweep", "ut"),
    IndiaRegionOption("PY", "Puducherry", "Puducherry", "ut"),
)

@Composable
private fun LiveScreen(repository: NewsTallyRepository, onArticle: (NewsArticle) -> Unit) {
    val categories = listOf("All", "National", "World", "Business", "Sports", "Cricket", "Technology")
    var selectedCategory by remember { mutableStateOf("All") }
    var selectedState by remember { mutableStateOf("ALL") }
    var showStatePicker by remember { mutableStateOf(false) }
    val activeRegion = remember(selectedState) { INDIA_LIVE_REGIONS.firstOrNull { it.code == selectedState } ?: INDIA_LIVE_REGIONS.first() }"""
    replace_exact(path, old_state, new_state, "LiveScreen INDIA_LIVE_REGIONS state")

    replace_exact(
        path,
        "val page = repository.liveNews(category = selectedCategory)",
        "val page = repository.liveNews(category = selectedCategory, state = selectedState)",
        "LiveScreen refresh state param",
    )
    replace_exact(
        path,
        "val page = repository.liveNews(category = selectedCategory, cursor = cursor)",
        "val page = repository.liveNews(category = selectedCategory, cursor = cursor, state = selectedState)",
        "LiveScreen loadMore state param",
    )
    replace_exact(
        path,
        "    LaunchedEffect(selectedCategory) {\n        articles = emptyList()",
        "    LaunchedEffect(selectedCategory, selectedState) {\n        articles = emptyList()",
        "LiveScreen reload on state change",
    )
    replace_exact(
        path,
        "    LaunchedEffect(selectedCategory) {\n        while (true) {",
        "    LaunchedEffect(selectedCategory, selectedState) {\n        while (true) {",
        "LiveScreen auto-refresh on state change",
    )

    old_tabs = "        NativeCategoryTabs(items = categories, selected = selectedCategory) { selectedCategory = it }"
    new_tabs = """        NativeCategoryTabs(items = categories, selected = selectedCategory) { selectedCategory = it }
        Row(
            Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()).padding(horizontal = 14.dp, vertical = 4.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            listOf("ALL", "MH", "DL", "UP", "MP", "KA", "TN", "GJ", "RJ", "WB", "BR", "JK").forEach { code ->
                val region = INDIA_LIVE_REGIONS.firstOrNull { it.code == code } ?: return@forEach
                val active = selectedState == code
                Surface(
                    onClick = { selectedState = code },
                    shape = CircleShape,
                    color = if (active) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.surfaceVariant,
                    border = if (active) null else BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
                ) {
                    NTText(
                        if (region.type == "ut") region.short + " (UT)" else region.short,
                        translate = false,
                        modifier = Modifier.padding(horizontal = 12.dp, vertical = 6.dp),
                        style = MaterialTheme.typography.labelMedium,
                        fontWeight = FontWeight.Bold,
                        color = if (active) MaterialTheme.colorScheme.onPrimary else MaterialTheme.colorScheme.onSurface,
                    )
                }
            }
            Surface(
                onClick = { showStatePicker = true },
                shape = CircleShape,
                color = MaterialTheme.colorScheme.primary.copy(alpha = 0.12f),
                border = BorderStroke(1.dp, MaterialTheme.colorScheme.primary.copy(alpha = 0.45f)),
            ) {
                NTText(
                    if (selectedState == "ALL") "All States & UTs ▾" else activeRegion.short + " ▾",
                    translate = false,
                    modifier = Modifier.padding(horizontal = 12.dp, vertical = 6.dp),
                    style = MaterialTheme.typography.labelMedium,
                    fontWeight = FontWeight.ExtraBold,
                    color = MaterialTheme.colorScheme.primary,
                )
            }
        }
        if (showStatePicker) {
            androidx.compose.material3.AlertDialog(
                onDismissRequest = { showStatePicker = false },
                title = { NTText("Select State / Union Territory", fontWeight = FontWeight.ExtraBold) },
                text = {
                    LazyColumn(Modifier.heightIn(max = 420.dp)) {
                        items(INDIA_LIVE_REGIONS, key = { it.code }) { region ->
                            val isSelected = selectedState == region.code
                            Row(
                                Modifier.fillMaxWidth().clickable {
                                    selectedState = region.code
                                    showStatePicker = false
                                }.padding(horizontal = 8.dp, vertical = 12.dp),
                                verticalAlignment = Alignment.CenterVertically,
                            ) {
                                Column(Modifier.weight(1f)) {
                                    NTText(
                                        region.name,
                                        translate = false,
                                        style = MaterialTheme.typography.bodyMedium,
                                        fontWeight = if (isSelected) FontWeight.ExtraBold else FontWeight.Medium,
                                        color = if (isSelected) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurface,
                                    )
                                    NTText(
                                        when (region.type) {
                                            "ut" -> "Union Territory"
                                            "state" -> "State"
                                            else -> "National + All Regions"
                                        },
                                        translate = false,
                                        style = MaterialTheme.typography.labelSmall,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                                    )
                                }
                                NTText(region.code, translate = false, style = MaterialTheme.typography.labelSmall, fontWeight = FontWeight.Bold)
                            }
                        }
                    }
                },
                confirmButton = {
                    androidx.compose.material3.TextButton(onClick = { showStatePicker = false }) {
                        NTText("Close")
                    }
                },
            )
        }"""
    replace_exact(path, old_tabs, new_tabs, "LiveScreen Google News State/UT bar & picker dialog")


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_live_states_android.py <repo-root>")
    root = Path(sys.argv[1]).resolve()
    patch_repository(root)
    patch_live_screen(root)
    print("Android Live News States & UTs patch applied successfully.")


if __name__ == "__main__":
    main()
