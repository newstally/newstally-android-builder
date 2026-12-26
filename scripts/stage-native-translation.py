#!/usr/bin/env python3
"""Apply the native NewsTally Hindi article-reader integration in the public builder pipeline."""
from pathlib import Path
import sys

ROOT = Path(sys.argv[1]).resolve()


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one patch anchor, found {count}")
    return source.replace(old, new, 1)


models_path = ROOT / "native-android/app/src/main/java/in/newstally/app/data/NewsTallyModels.kt"
models = models_path.read_text(encoding="utf-8")
models = replace_once(
    models,
    "data class ArticleSourceLink(",
    """data class NewsArticleTranslation(
    val targetLanguage: String,
    val title: String,
    val summary: String,
    val body: String,
)

data class ArticleSourceLink(""",
    "translation model",
)
models_path.write_text(models, encoding="utf-8")

repository_path = ROOT / "native-android/app/src/main/java/in/newstally/app/data/NewsTallyRepository.kt"
repository = repository_path.read_text(encoding="utf-8")
repository = replace_once(
    repository,
    '    private val mainApi = "https://newstally-api.newstallyofficial.workers.dev"',
    '    private val mainApi = "https://newstally-api.newstallyofficial.workers.dev"\n'
    '    private val translationApi = "https://newstally-translation-gateway.newstallyofficial.workers.dev"',
    "translation API base",
)
repository = replace_once(
    repository,
    "    suspend fun article(id: String): NewsArticle = articleDetails(id).article",
    """    suspend fun article(id: String): NewsArticle = articleDetails(id).article

    suspend fun articleTranslation(id: String, language: String = "hin"): NewsArticleTranslation {
        require(language == "hin") { "Only Hindi article translations are enabled in this release." }
        val safeId = id.trim()
        require(safeId.isNotBlank()) { "Article id is missing." }
        val encodedId = URLEncoder.encode(safeId, "UTF-8")
        val payload = getJson(translationApi, "/v1/articles/" + encodedId, mapOf("lang" to language))
        val body = payload.optString("translated_body").trim()
        if (body.isBlank()) throw IOException("The Hindi translation is not available yet.")
        return NewsArticleTranslation(
            targetLanguage = payload.optString("target_language", language),
            title = payload.optString("translated_title"),
            summary = payload.optString("translated_summary"),
            body = body,
        )
    }""",
    "translation repository method",
)
repository_path.write_text(repository, encoding="utf-8")

ui_path = ROOT / "native-android/app/src/main/java/in/newstally/app/ui/NewsTallyApp.kt"
ui = ui_path.read_text(encoding="utf-8")
ui = replace_once(\n    ui,\n    "import `in`.newstally.app.data.NewsArticle\\n",\n    "import `in`.newstally.app.data.NewsArticle\\nimport `in`.newstally.app.data.NewsArticleTranslation\\n",\n    "translation model import",\n)
ui = replace_once(
    ui,
    "    var ttsReady by remember { mutableStateOf(false) }",
    """    var ttsReady by remember { mutableStateOf(false) }
    var translationLanguage by remember(selected?.id) { mutableStateOf("original") }
    var translatedArticle by remember(selected?.id) { mutableStateOf<NewsArticleTranslation?>(null) }
    var translationLoading by remember(selected?.id) { mutableStateOf(false) }
    var translationError by remember(selected?.id) { mutableStateOf("") }""",
    "article translation state",
)
ui = replace_once(
    ui,
    "    fun canonicalUrl(item: NewsArticle): String =",
    """    LaunchedEffect(selected?.id, translationLanguage) {
        val id = selected?.id ?: return@LaunchedEffect
        if (selected?.isLiveNews == true || translationLanguage == "original") {
            translatedArticle = null
            translationError = ""
            translationLoading = false
            return@LaunchedEffect
        }
        translationLoading = true
        translationError = ""
        try {
            translatedArticle = repository.articleTranslation(id, "hin")
        } catch (_: Exception) {
            translatedArticle = null
            translationError = "Hindi translation is not available yet."
        } finally {
            translationLoading = false
        }
    }

    fun canonicalUrl(item: NewsArticle): String =""",
    "article translation request",
)
ui = replace_once(
    ui,
    "    fun speakStory(item: NewsArticle) {",
    "    fun speakStory(item: NewsArticle, alreadyHindiTranslated: Boolean = false) {",
    "Hindi text-to-speech signature",
)
ui = replace_once(
    ui,
    '            val spokenText = if (articleLanguage == "en") sourceText',
    '            val spokenText = if (alreadyHindiTranslated || articleLanguage == "en") sourceText',
    "Hindi text-to-speech content",
)
ui = replace_once(
    ui,
    "            val locale = when (articleLanguage) {",
    '            val speechLanguage = if (alreadyHindiTranslated) "hi" else articleLanguage\n'
    "            val locale = when (speechLanguage) {",
    "Hindi text-to-speech locale",
)
ui = replace_once(
    ui,
    "                val articleItem = article!!\n                val bodyText = articleItem.body.ifBlank { articleItem.description }",
    """                val articleItem = article!!
                val displayArticle = if (translationLanguage == "hin" && translatedArticle != null) {
                    articleItem.copy(
                        title = translatedArticle?.title?.ifBlank { articleItem.title } ?: articleItem.title,
                        summary = translatedArticle?.summary?.ifBlank { articleItem.summary } ?: articleItem.summary,
                        description = translatedArticle?.body ?: articleItem.description,
                        body = translatedArticle?.body ?: articleItem.body,
                    )
                } else articleItem
                val bodyText = displayArticle.body.ifBlank { displayArticle.description }""",
    "translated article display model",
)
ui = replace_once(ui, "                            ArticleCategory(articleItem)", "                            ArticleCategory(displayArticle)", "translated article category")
ui = replace_once(ui, "                                articleItem.title,", "                                displayArticle.title,", "translated article headline")
ui = replace_once(ui, "                val plainSummary = cleanReaderText(articleItem.summary).ifBlank {", "                val plainSummary = cleanReaderText(displayArticle.summary).ifBlank {", "translated article summary")
ui = replace_once(ui, "                        if (isSpeaking) stopSpeaking() else speakStory(articleItem)", "                        if (isSpeaking) stopSpeaking() else speakStory(displayArticle, translationLanguage == \"hin\" && translatedArticle != null)", "translated article speech action")
ui = replace_once(ui, "TextButton(onClick = { shareStory(articleItem) })", "TextButton(onClick = { shareStory(displayArticle) })", "translated article share action")
selector_anchor = """                            HorizontalDivider(color = MaterialTheme.colorScheme.surfaceVariant)
                            if (plainSummary.isNotBlank()) {"""
selector = """                            if (!articleItem.isLiveNews) {
                                Row(
                                    Modifier.fillMaxWidth().padding(top = 7.dp, bottom = 11.dp),
                                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                ) {
                                    NTText("READ IN", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant, fontWeight = FontWeight.Bold)
                                    FilterChip(
                                        selected = translationLanguage == "original",
                                        onClick = { translationLanguage = "original" },
                                        label = { NTText("Original") },
                                    )
                                    FilterChip(
                                        selected = translationLanguage == "hin",
                                        onClick = { translationLanguage = "hin" },
                                        label = { NTText("हिन्दी") },
                                    )
                                    if (translationLoading) CircularProgressIndicator(modifier = Modifier.size(16.dp), strokeWidth = 2.dp)
                                }
                                if (translationError.isNotBlank()) {
                                    NTText(
                                        translationError,
                                        modifier = Modifier.padding(bottom = 8.dp),
                                        style = MaterialTheme.typography.labelSmall,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                                    )
                                }
                            }
                            HorizontalDivider(color = MaterialTheme.colorScheme.surfaceVariant)
                            if (plainSummary.isNotBlank()) {"""
ui = replace_once(ui, selector_anchor, selector, "native Hindi reader selector")
ui_path.write_text(ui, encoding="utf-8")

print("Applied native Hindi article translation integration.")
