package `in`.newstally.app.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Menu
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import coil.compose.SubcomposeAsyncImage
import kotlinx.coroutines.CancellationException
import `in`.newstally.app.data.NewsArticle
import `in`.newstally.app.data.NewsTallyRepository

@Composable
private fun YearEndLabel(
    value: String,
    modifier: Modifier = Modifier,
    color: Color = MaterialTheme.colorScheme.onSurface,
    fontSize: androidx.compose.ui.unit.TextUnit = 14.sp,
    fontWeight: FontWeight = FontWeight.Normal,
    maxLines: Int = Int.MAX_VALUE,
) {
    Text(
        text = NativeStaticTranslations.translate(value, LocalNewsTallyLanguageCode.current),
        modifier = modifier,
        color = color,
        fontSize = fontSize,
        fontWeight = fontWeight,
        maxLines = maxLines,
        overflow = TextOverflow.Ellipsis,
    )
}

@Composable
fun YearEndEditionPromoCard(
    modifier: Modifier = Modifier,
    onClick: () -> Unit,
) {
    Surface(
        modifier = modifier.fillMaxWidth().clickable(onClick = onClick),
        shape = RoundedCornerShape(22.dp),
        color = Color.Transparent,
        shadowElevation = 0.dp,
    ) {
        Box(
            modifier = Modifier
                .background(Brush.linearGradient(listOf(Color(0xFF0C1830), Color(0xFF173F79), Color(0xFF145C79))))
                .padding(horizontal = 18.dp, vertical = 17.dp),
        ) {
            Column(verticalArrangement = Arrangement.spacedBy(7.dp)) {
                YearEndLabel("A special NewsTally edition", color = Color(0xFFB9D5FF), fontSize = 10.sp, fontWeight = FontWeight.ExtraBold)
                YearEndLabel("2026 Year-End Edition", color = Color.White, fontSize = 21.sp, fontWeight = FontWeight.ExtraBold)
                YearEndLabel("Stories from the NewsTally 2026 archive", color = Color(0xFFE0EAF8), fontSize = 12.sp, maxLines = 2)
                YearEndLabel("Explore the 2026 archive", color = Color(0xFFB9D5FF), fontSize = 12.sp, fontWeight = FontWeight.Bold)
            }
        }
    }
}

@Composable
fun NativeYearEndEditionScreen(
    repository: NewsTallyRepository,
    onOpenArticle: (NewsArticle) -> Unit,
) {
    val openDrawer = LocalOpenNavigationDrawer.current
    val subpageBack = LocalSubpageBack.current
    var articles by remember { mutableStateOf(emptyList<NewsArticle>()) }
    var loading by remember { mutableStateOf(true) }
    var error by remember { mutableStateOf(false) }
    var retryToken by remember { mutableStateOf(0) }

    LaunchedEffect(retryToken) {
        loading = true
        error = false
        try {
            articles = repository.yearEndEdition2026().distinctBy { it.id }
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (_: Exception) {
            error = true
            articles = emptyList()
        } finally {
            loading = false
        }
    }

    Column(modifier = Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        Row(
            modifier = Modifier.fillMaxWidth().height(58.dp).padding(horizontal = 4.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            IconButton(onClick = { if (subpageBack != null) subpageBack() else openDrawer() }) {
                Icon(
                    if (subpageBack != null) Icons.AutoMirrored.Filled.ArrowBack else Icons.Default.Menu,
                    contentDescription = if (subpageBack != null) "Back" else "Open menu",
                    tint = MaterialTheme.colorScheme.onSurface,
                )
            }
            Column(Modifier.weight(1f)) {
                YearEndLabel("2026 Year-End Edition", fontSize = 17.sp, fontWeight = FontWeight.ExtraBold, maxLines = 1)
                YearEndLabel("A special NewsTally edition", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 10.sp)
            }
        }
        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.6f))
        LazyColumn(
            modifier = Modifier.fillMaxSize(),
            contentPadding = PaddingValues(start = 16.dp, top = 14.dp, end = 16.dp, bottom = 28.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            item(key = "year-end-hero") {
                Surface(shape = RoundedCornerShape(26.dp), color = Color.Transparent) {
                    Box(
                        modifier = Modifier
                            .fillMaxWidth()
                            .background(Brush.linearGradient(listOf(Color(0xFF0A1428), Color(0xFF153E73), Color(0xFF146078))))
                            .padding(horizontal = 20.dp, vertical = 24.dp),
                    ) {
                        Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                            YearEndLabel("A special NewsTally edition", color = Color(0xFFB9D5FF), fontSize = 10.sp, fontWeight = FontWeight.ExtraBold)
                            Text("2026", color = Color.White, fontSize = 58.sp, lineHeight = 60.sp, fontWeight = FontWeight.Black)
                            YearEndLabel("The year in stories", color = Color.White, fontSize = 24.sp, fontWeight = FontWeight.ExtraBold)
                            YearEndLabel("Stories from the NewsTally 2026 archive", color = Color(0xFFE0EAF8), fontSize = 13.sp)
                            if (articles.isNotEmpty()) {
                                Text(articles.size.toString() + " stories", color = Color(0xFFB9D5FF), fontWeight = FontWeight.Bold, fontSize = 11.sp)
                            }
                        }
                    }
                }
            }
            item(key = "year-end-intro") {
                Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    YearEndLabel("Stories published by NewsTally in 2026.", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 12.sp)
                    YearEndLabel("The year in stories", fontSize = 19.sp, fontWeight = FontWeight.ExtraBold)
                }
            }
            if (loading) {
                item(key = "year-end-loading") {
                    Box(Modifier.fillMaxWidth().height(180.dp), contentAlignment = Alignment.Center) {
                        Column(horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(12.dp)) {
                            CircularProgressIndicator()
                            YearEndLabel("Loading the 2026 edition…", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 12.sp)
                        }
                    }
                }
            } else if (error) {
                item(key = "year-end-error") {
                    Column(
                        modifier = Modifier.fillMaxWidth().padding(vertical = 26.dp),
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.spacedBy(10.dp),
                    ) {
                        YearEndLabel("Could not load the 2026 edition.", color = MaterialTheme.colorScheme.error, fontWeight = FontWeight.SemiBold)
                        Button(onClick = { retryToken++ }, shape = CircleShape) {
                            YearEndLabel("Try again", color = Color.White, fontWeight = FontWeight.Bold)
                        }
                    }
                }
            } else if (articles.isEmpty()) {
                item(key = "year-end-empty") {
                    Column(modifier = Modifier.fillMaxWidth().padding(vertical = 28.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                        YearEndLabel("No 2026 archive stories are available yet.", color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
            } else {
                items(articles, key = { "year-end-" + it.id }) { article ->
                    YearEndStoryRow(article = article, onClick = { onOpenArticle(article) })
                }
            }
        }
    }
}

@Composable
private fun YearEndStoryRow(article: NewsArticle, onClick: () -> Unit) {
    Column(
        modifier = Modifier.fillMaxWidth().clickable(onClick = onClick).padding(vertical = 5.dp),
        verticalArrangement = Arrangement.spacedBy(9.dp),
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Text(article.category.uppercase(), color = MaterialTheme.colorScheme.primary, fontSize = 9.sp, fontWeight = FontWeight.ExtraBold, maxLines = 1)
                Text(
                    article.title,
                    color = MaterialTheme.colorScheme.onSurface,
                    fontSize = 15.sp,
                    lineHeight = 20.sp,
                    fontWeight = FontWeight.Bold,
                    maxLines = 3,
                    overflow = TextOverflow.Ellipsis,
                )
                if (article.summary.isNotBlank()) {
                    Text(article.summary, color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 11.sp, lineHeight = 15.sp, maxLines = 2, overflow = TextOverflow.Ellipsis)
                }
                Text(article.publishedAt.take(10).ifBlank { "2026" }, color = MaterialTheme.colorScheme.onSurfaceVariant.copy(alpha = 0.75f), fontSize = 10.sp)
            }
            if (!article.image.isNullOrBlank()) {
                SubcomposeAsyncImage(
                    model = article.image,
                    contentDescription = article.imageCaption.ifBlank { article.title },
                    modifier = Modifier.size(width = 108.dp, height = 88.dp).clip(RoundedCornerShape(14.dp)),
                    contentScale = ContentScale.Crop,
                )
            }
        }
        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.55f))
    }
}
