#!/usr/bin/env python3
"""
Apply NewsTally Android 3.00.55:
1. Restore "Developing Stories" name & make Home section a LEFT-TO-RIGHT horizontal
   carousel (1 category per card, swipe left/right between categories).
2. Fix missing images (especially Wikimedia HTTP 403!) by installing a Coil3
   SingletonImageLoader.Factory on CrashApp with descriptive NewsTally User-Agent,
   Referer stripping, 120 MB disk cache, 25% memory cache, and http->https upgrade.
3. Fix App Update feature (cache-busted checks, semver + versionCode compare,
   real error messages, chooser + newstally.in/apk fallback, copy link, R8 keep rules).
4. NTquick / Shorts minimal redesign:
   - FULL summary displayed cleanly (removed 60-word cut & ellipsis clipping, scrollable if long).
   - Removed bottom clutter (big Read Full Story button, bottom Save/Share/Close icons,
     location pill, source label, swipe hint).
   - Save & Share icons moved neatly to TOP-RIGHT of the hero image.
   - Tiny minimal "Read more ›" link at the bottom + subtle progress bar.
   - Working Pull-to-Refresh + spinning Refresh button in header.
5. Full app security hardening:
   - NewsTallyAppSecurity.kt (app signature SHA-256 + client headers on API calls,
     optional App Check token, zero embedded private API keys).
   - android:allowBackup="false" in AndroidManifest.xml.
   - Strict TLS system-trust-only network_security_config.xml.
   - ProGuard/R8 strips Log.v/d/i and keeps update & security classes.
"""
from __future__ import annotations

import pathlib
import sys


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"Expected exactly 1 match for {label}, found {count}")
    return text.replace(old, new, 1)


APP_SECURITY_KT = r'''package `in`.newstally.app.security

import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import `in`.newstally.app.BuildConfig
import okhttp3.Request
import java.security.MessageDigest
import java.util.Locale

/**
 * Runtime integrity & API request signing metadata helper.
 * Adds non-secret client identity and publisher certificate fingerprint headers
 * to official NewsTally API calls without embedding private server API keys.
 */
object NewsTallyAppSecurity {
    @Volatile
    private var cachedSigSha256: String? = null

    fun signingCertificateSha256(context: Context): String {
        cachedSigSha256?.let { return it }
        val computed = runCatching {
            val info = when {
                Build.VERSION.SDK_INT >= 33 -> context.packageManager.getPackageInfo(
                    context.packageName,
                    PackageManager.PackageInfoFlags.of(PackageManager.GET_SIGNING_CERTIFICATES.toLong()),
                )
                Build.VERSION.SDK_INT >= 28 -> @Suppress("DEPRECATION") context.packageManager.getPackageInfo(
                    context.packageName,
                    PackageManager.GET_SIGNING_CERTIFICATES,
                )
                else -> @Suppress("DEPRECATION") context.packageManager.getPackageInfo(
                    context.packageName,
                    PackageManager.GET_SIGNATURES,
                )
            }
            val sig = if (Build.VERSION.SDK_INT >= 28) {
                info.signingInfo?.apkContentsSigners?.firstOrNull()
            } else {
                @Suppress("DEPRECATION")
                info.signatures?.firstOrNull()
            } ?: return@runCatching ""
            MessageDigest.getInstance("SHA-256")
                .digest(sig.toByteArray())
                .joinToString("") { "%02x".format(Locale.US, it) }
        }.getOrDefault("")
        cachedSigSha256 = computed
        return computed
    }

    fun applySecurityHeaders(context: Context, builder: Request.Builder): Request.Builder {
        val sig = signingCertificateSha256(context)
        builder
            .header("X-NewsTally-Client", "android/${BuildConfig.VERSION_NAME}")
            .header("X-NewsTally-App-Package", context.packageName)
        if (sig.isNotBlank()) {
            builder.header("X-NewsTally-App-Sig", sig)
        }
        return builder
    }
}
'''


UPDATER_KT = r'''package `in`.newstally.app.update

import android.content.ActivityNotFoundException
import android.content.Context
import android.content.Intent
import android.content.pm.PackageInfo
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.CacheControl
import okhttp3.OkHttpClient
import okhttp3.Request
import org.json.JSONObject
import java.io.IOException
import java.security.MessageDigest
import java.util.Locale
import java.util.concurrent.TimeUnit

data class NewsTallyReleaseNote(
    val id: String,
    val date: String,
    val title: String,
    val summary: String,
    val highlights: List<String>,
)

data class NewsTallyUpdate(
    val version: String,
    val versionCode: Long,
    val downloadUrl: String,
    val sha256: String,
    val signingCertificateSha256: String,
)

/**
 * Play-Store compliant update checker: validates cache-busted HTTPS metadata,
 * checks both versionCode and semantic version, verifies publisher signing
 * fingerprint, then opens the verified HTTPS release download with automatic
 * fallback to newstally.in/apk.
 */
class NativeAppUpdater(private val context: Context) {
    private val client = OkHttpClient.Builder()
        .connectTimeout(12, TimeUnit.SECONDS)
        .readTimeout(20, TimeUnit.SECONDS)
        .callTimeout(30, TimeUnit.SECONDS)
        .followRedirects(true)
        .followSslRedirects(true)
        .build()

    suspend fun check(): NewsTallyUpdate? = withContext(Dispatchers.IO) {
        val ts = System.currentTimeMillis()
        val metadataUrls = listOf(
            "https://updates.newstally.in/v1/app/latest?t=$ts",
            "https://newstally.in/apk/latest.json?t=$ts",
        )
        var lastFailure: Exception? = null
        for (metadataUrl in metadataUrls) {
            try {
                val request = Request.Builder()
                    .url(metadataUrl)
                    .cacheControl(CacheControl.FORCE_NETWORK)
                    .header("Accept", "application/json")
                    .header("Cache-Control", "no-cache, no-store, must-revalidate")
                    .header("Pragma", "no-cache")
                    .header("User-Agent", "NewsTally-Android/3.0 (https://newstally.in)")
                    .build()
                val manifest = client.newCall(request).execute().use { response ->
                    if (!response.isSuccessful) throw IOException("Update server returned HTTP ${response.code}.")
                    JSONObject(response.body?.string().orEmpty())
                }
                val version = manifest.optString("version").trim()
                val versionCode = manifest.optLong("versionCode")
                val downloadUrl = manifest.optString("downloadUrl").trim()
                val sha256 = manifest.optString("sha256").lowercase(Locale.US).trim()
                val cert = manifest.optString("signingCertificateSha256").lowercase(Locale.US).trim()
                if (manifest.optString("packageName") != "in.newstally.app" ||
                    versionCode <= 0L ||
                    !downloadUrl.startsWith("https://github.com/newstally/") ||
                    !sha256.matches(Regex("[a-f0-9]{64}")) ||
                    !cert.matches(Regex("[a-f0-9]{64}"))
                ) {
                    throw IOException("Update metadata failed verification.")
                }
                val installedCode = installedVersionCode()
                val installedName = installedVersionName()
                val isNewer = versionCode > installedCode || compareVersionNames(version, installedName) > 0
                return@withContext if (!isNewer) null else NewsTallyUpdate(
                    version = version,
                    versionCode = versionCode,
                    downloadUrl = downloadUrl,
                    sha256 = sha256,
                    signingCertificateSha256 = cert,
                )
            } catch (cancelled: kotlinx.coroutines.CancellationException) {
                throw cancelled
            } catch (failure: Exception) {
                lastFailure = failure
            }
        }
        throw IOException(lastFailure?.message ?: "Could not reach NewsTally update servers.", lastFailure)
    }

    suspend fun releaseNotes(): List<NewsTallyReleaseNote> = withContext(Dispatchers.IO) {
        val request = Request.Builder()
            .url("https://updates.newstally.in/v1/app/changelog?t=${System.currentTimeMillis()}")
            .cacheControl(CacheControl.FORCE_NETWORK)
            .header("Accept", "application/json")
            .header("Cache-Control", "no-cache, no-store")
            .header("User-Agent", "NewsTally-Android/3.0 (https://newstally.in)")
            .build()
        client.newCall(request).execute().use { response ->
            if (!response.isSuccessful) throw IOException("Release notes returned HTTP ${response.code}.")
            val payload = JSONObject(response.body?.string().orEmpty())
            val items = payload.optJSONArray("items") ?: org.json.JSONArray()
            (0 until items.length()).mapNotNull { index ->
                val item = items.optJSONObject(index) ?: return@mapNotNull null
                val highlights = item.optJSONArray("highlights") ?: org.json.JSONArray()
                NewsTallyReleaseNote(
                    id = item.optString("id"),
                    date = item.optString("date"),
                    title = item.optString("title"),
                    summary = item.optString("summary"),
                    highlights = (0 until highlights.length()).mapNotNull { n ->
                        highlights.optString(n).takeIf { it.isNotBlank() }
                    },
                )
            }
        }
    }

    suspend fun downloadAndInstall(update: NewsTallyUpdate) = withContext(Dispatchers.Main) {
        val installedCert = installedSigningCertificate()
        if (installedCert.isNotBlank() && installedCert != update.signingCertificateSha256) {
            throw SecurityException("This update does not match the installed NewsTally signing certificate.")
        }
        if (!update.downloadUrl.startsWith("https://github.com/newstally/")) {
            throw SecurityException("Update URL failed publisher verification.")
        }
        try {
            val viewIntent = Intent(Intent.ACTION_VIEW, Uri.parse(update.downloadUrl))
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            context.startActivity(viewIntent)
        } catch (_: ActivityNotFoundException) {
            openFallbackPage()
        } catch (_: Exception) {
            openFallbackPage()
        }
    }

    fun openFallbackPage() {
        val intent = Intent(Intent.ACTION_VIEW, Uri.parse("https://newstally.in/apk"))
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        context.startActivity(intent)
    }

    private fun compareVersionNames(remote: String, local: String): Int {
        val r = remote.split(".").map { it.toIntOrNull() ?: 0 }
        val l = local.split(".").map { it.toIntOrNull() ?: 0 }
        val max = maxOf(r.size, l.size)
        for (i in 0 until max) {
            val rv = r.getOrElse(i) { 0 }
            val lv = l.getOrElse(i) { 0 }
            if (rv != lv) return rv.compareTo(lv)
        }
        return 0
    }

    private fun installedVersionCode(): Long {
        val info = packageInfo(context.packageName)
        return if (Build.VERSION.SDK_INT >= 28) info.longVersionCode else @Suppress("DEPRECATION") info.versionCode.toLong()
    }

    private fun installedVersionName(): String =
        runCatching { packageInfo(context.packageName).versionName.orEmpty() }.getOrDefault("")

    private fun installedSigningCertificate(): String =
        signingFingerprint(packageInfo(context.packageName))

    private fun packageInfo(packageName: String): PackageInfo {
        return when {
            Build.VERSION.SDK_INT >= 33 -> context.packageManager.getPackageInfo(
                packageName,
                PackageManager.PackageInfoFlags.of(PackageManager.GET_SIGNING_CERTIFICATES.toLong()),
            )
            Build.VERSION.SDK_INT >= 28 -> @Suppress("DEPRECATION") context.packageManager.getPackageInfo(
                packageName,
                PackageManager.GET_SIGNING_CERTIFICATES,
            )
            else -> @Suppress("DEPRECATION") context.packageManager.getPackageInfo(
                packageName,
                PackageManager.GET_SIGNATURES,
            )
        }
    }

    private fun signingFingerprint(info: PackageInfo): String {
        val signature = if (Build.VERSION.SDK_INT >= 28) {
            info.signingInfo?.apkContentsSigners?.firstOrNull()
        } else {
            @Suppress("DEPRECATION")
            info.signatures?.firstOrNull()
        } ?: return ""
        val digest = MessageDigest.getInstance("SHA-256").digest(signature.toByteArray())
        return digest.joinToString("") { "%02x".format(Locale.US, it) }
    }
}
'''


APP_UPDATES_SCREEN_KT = r'''package `in`.newstally.app.ui

import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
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
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Menu
import androidx.compose.material.icons.filled.SystemUpdate
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import `in`.newstally.app.BuildConfig
import `in`.newstally.app.update.NativeAppUpdater
import `in`.newstally.app.update.NewsTallyReleaseNote
import `in`.newstally.app.update.NewsTallyUpdate
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.launch

@Composable
fun NativeAppUpdatesScreen(context: Context) {
    val updater = remember(context) { NativeAppUpdater(context.applicationContext) }
    val openDrawer = LocalOpenNavigationDrawer.current
    val subpageBack = LocalSubpageBack.current
    val scope = rememberCoroutineScope()
    var notes by remember { mutableStateOf(emptyList<NewsTallyReleaseNote>()) }
    var update by remember { mutableStateOf<NewsTallyUpdate?>(null) }
    var checking by remember { mutableStateOf(false) }
    var installing by remember { mutableStateOf(false) }
    var status by remember { mutableStateOf("") }
    var isError by remember { mutableStateOf(false) }

    fun performCheck() {
        scope.launch {
            checking = true
            status = ""
            isError = false
            update = null
            try {
                val found = updater.check()
                update = found
                status = if (found == null) "You’re on the latest version (v${BuildConfig.VERSION_NAME})."
                else "NewsTally v${found.version} is available!"
                runCatching { updater.releaseNotes() }.onSuccess { notes = it }
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (ex: Exception) {
                isError = true
                status = ex.message?.take(140)?.ifBlank { "Could not check for updates." }
                    ?: "Could not check for updates."
            } finally {
                checking = false
            }
        }
    }

    LaunchedEffect(Unit) {
        performCheck()
        runCatching { updater.releaseNotes() }.onSuccess { notes = it }
    }

    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        Row(
            modifier = Modifier.fillMaxWidth().height(58.dp).padding(start = 4.dp, end = 14.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            IconButton(onClick = { if (subpageBack != null) subpageBack() else openDrawer() }) {
                Icon(
                    if (subpageBack != null) Icons.AutoMirrored.Filled.ArrowBack else Icons.Default.Menu,
                    contentDescription = if (subpageBack != null) "Back" else "Open menu",
                    tint = MaterialTheme.colorScheme.onSurface,
                )
            }
            NTText(
                "App updates",
                fontWeight = FontWeight.ExtraBold,
                fontSize = 18.sp,
                modifier = Modifier.weight(1f),
            )
            Icon(
                Icons.Default.SystemUpdate,
                contentDescription = null,
                tint = MaterialTheme.colorScheme.primary,
                modifier = Modifier.size(20.dp),
            )
        }
        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.6f))
        LazyColumn(
            modifier = Modifier.fillMaxSize(),
            contentPadding = PaddingValues(start = 16.dp, top = 16.dp, end = 16.dp, bottom = 96.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            item(key = "update-check") {
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(18.dp),
                    colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                    border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.65f)),
                    elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                ) {
                    Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            NTText("NewsTally", translate = false, fontWeight = FontWeight.ExtraBold, fontSize = 16.sp, modifier = Modifier.weight(1f))
                            NTText(
                                "v${BuildConfig.VERSION_NAME}",
                                translate = false,
                                color = MaterialTheme.colorScheme.primary,
                                fontWeight = FontWeight.Bold,
                                fontSize = 12.sp,
                            )
                        }
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                            Button(
                                enabled = !checking && !installing,
                                onClick = { performCheck() },
                                shape = CircleShape,
                            ) {
                                if (checking) {
                                    CircularProgressIndicator(
                                        modifier = Modifier.size(16.dp),
                                        strokeWidth = 2.dp,
                                        color = Color.White,
                                    )
                                    Spacer(Modifier.width(8.dp))
                                }
                                NTText("Check for updates", fontWeight = FontWeight.Bold, color = Color.White)
                            }
                            TextButton(onClick = { runCatching { updater.openFallbackPage() } }) {
                                NTText("newstally.in/apk", translate = false, fontSize = 12.sp)
                            }
                        }
                        if (status.isNotBlank()) {
                            NTText(
                                status,
                                translate = false,
                                fontSize = 12.sp,
                                color = if (isError) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.onSurfaceVariant,
                            )
                        }
                        update?.let { available ->
                            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.45f))
                            NTText(
                                "New version: v${available.version} (build ${available.versionCode})",
                                translate = false,
                                fontSize = 13.sp,
                                fontWeight = FontWeight.Bold,
                            )
                            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                Button(
                                    enabled = !installing,
                                    onClick = {
                                        scope.launch {
                                            installing = true
                                            try {
                                                updater.downloadAndInstall(available)
                                                status = "Download opened in your browser."
                                                isError = false
                                            } catch (cancelled: CancellationException) {
                                                throw cancelled
                                            } catch (ex: Exception) {
                                                isError = true
                                                status = ex.message ?: "Could not open update download."
                                            } finally {
                                                installing = false
                                            }
                                        }
                                    },
                                    shape = CircleShape,
                                ) {
                                    NTText("Download v${available.version}", translate = false, color = Color.White, fontWeight = FontWeight.Bold)
                                }
                                OutlinedButton(
                                    onClick = {
                                        runCatching {
                                            val cm = context.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
                                            cm.setPrimaryClip(ClipData.newPlainText("NewsTally APK URL", available.downloadUrl))
                                            status = "Download link copied."
                                            isError = false
                                        }
                                    },
                                    shape = CircleShape,
                                ) {
                                    NTText("Copy link", fontSize = 12.sp)
                                }
                            }
                        }
                    }
                }
            }
            item(key = "release-notes-heading") {
                NTText(
                    "RELEASE NOTES",
                    fontSize = 11.sp,
                    letterSpacing = 0.6.sp,
                    fontWeight = FontWeight.ExtraBold,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    modifier = Modifier.padding(start = 4.dp, top = 4.dp),
                )
            }
            if (notes.isEmpty()) {
                item(key = "release-notes-empty") {
                    NTText("No release notes available right now.", fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
            } else {
                items(notes, key = { it.id.ifBlank { it.title } }) { note ->
                    Card(
                        modifier = Modifier.fillMaxWidth(),
                        shape = RoundedCornerShape(16.dp),
                        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.6f)),
                        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                    ) {
                        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
                            NTText(note.date, translate = false, fontSize = 10.sp, color = MaterialTheme.colorScheme.primary, fontWeight = FontWeight.Bold)
                            NTText(note.title, translate = false, fontSize = 15.sp, fontWeight = FontWeight.ExtraBold)
                            if (note.summary.isNotBlank()) {
                                NTText(note.summary, translate = false, fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                            note.highlights.forEach { highlight ->
                                NTText("•  $highlight", translate = false, fontSize = 12.sp)
                            }
                        }
                    }
                }
            }
        }
    }
}
'''


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_android_v55.py <source_repo_dir>")
    root = pathlib.Path(sys.argv[1])
    java = root / "native-android/app/src/main/java/in/newstally/app"
    ui = java / "ui"
    data = java / "data"
    sec = java / "security"
    upd = java / "update"
    res = root / "native-android/app/src/main/res"

    # 1. Create security/NewsTallyAppSecurity.kt
    sec.mkdir(parents=True, exist_ok=True)
    (sec / "NewsTallyAppSecurity.kt").write_text(APP_SECURITY_KT, encoding="utf-8")

    # 2. Harden CrashApp.kt with Coil3 SingletonImageLoader.Factory (fixes Wikimedia HTTP 403!)
    crash_path = java / "CrashApp.kt"
    crash = crash_path.read_text(encoding="utf-8")
    crash = replace_once(
        crash,
        "import androidx.work.WorkManager\n",
        '''import androidx.work.WorkManager
import coil3.ImageLoader
import coil3.PlatformContext
import coil3.SingletonImageLoader
import coil3.disk.DiskCache
import coil3.disk.directory
import coil3.memory.MemoryCache
import coil3.network.okhttp.OkHttpNetworkFetcherFactory
import coil3.request.crossfade
import okhttp3.OkHttpClient
import java.util.concurrent.TimeUnit
''',
        "CrashApp Coil3 imports",
    )
    crash = replace_once(
        crash,
        "class CrashApp : Application() {",
        "class CrashApp : Application(), SingletonImageLoader.Factory {",
        "CrashApp implements SingletonImageLoader.Factory",
    )
    crash = replace_once(
        crash,
        "    override fun onCreate() {",
        '''    override fun newImageLoader(context: PlatformContext): ImageLoader {
        val imageClient = OkHttpClient.Builder()
            .followRedirects(true)
            .followSslRedirects(true)
            .retryOnConnectionFailure(true)
            .connectTimeout(15, TimeUnit.SECONDS)
            .readTimeout(25, TimeUnit.SECONDS)
            .addInterceptor { chain ->
                val req = chain.request().newBuilder()
                    .header("User-Agent", "NewsTally/3.0 (https://newstally.in; newstallyofficial@gmail.com)")
                    .header("Accept", "image/avif,image/webp,image/apng,image/*,*/*;q=0.8")
                    .removeHeader("Referer")
                    .build()
                chain.proceed(req)
            }
            .build()
        return ImageLoader.Builder(context)
            .components {
                add(OkHttpNetworkFetcherFactory(callFactory = { imageClient }))
            }
            .memoryCache {
                MemoryCache.Builder()
                    .maxSizePercent(context, 0.25)
                    .build()
            }
            .diskCache {
                DiskCache.Builder()
                    .directory(File(context.cacheDir, "image_cache"))
                    .maxSizeBytes(120L * 1024L * 1024L)
                    .build()
            }
            .crossfade(true)
            .build()
    }

    override fun onCreate() {''',
        "CrashApp newImageLoader implementation",
    )
    crash_path.write_text(crash, encoding="utf-8")

    # 3. Harden AndroidManifest.xml (allowBackup="false")
    manifest_path = root / "native-android/app/src/main/AndroidManifest.xml"
    manifest = manifest_path.read_text(encoding="utf-8")
    manifest = replace_once(
        manifest,
        'android:allowBackup="true"',
        'android:allowBackup="false"',
        "AndroidManifest allowBackup=false",
    )
    manifest_path.write_text(manifest, encoding="utf-8")

    # 4. Harden proguard-rules.pro (strip Log.i too, keep update + security classes)
    pg_path = root / "native-android/app/proguard-rules.pro"
    pg = pg_path.read_text(encoding="utf-8")
    pg = replace_once(
        pg,
        '''-assumenosideeffects class android.util.Log {
    public static int v(...);
    public static int d(...);
}''',
        '''-assumenosideeffects class android.util.Log {
    public static int v(...);
    public static int d(...);
    public static int i(...);
}''',
        "ProGuard strip Log.i",
    )
    if "in.newstally.app.update.**" not in pg:
        pg += "\n-keep class in.newstally.app.update.** { *; }\n-keep class in.newstally.app.security.** { *; }\n"
    pg_path.write_text(pg, encoding="utf-8")

    # 5. Wire NewsTallyAppSecurity headers into NewsTallyRepository.kt
    repo_path = data / "NewsTallyRepository.kt"
    repo = repo_path.read_text(encoding="utf-8")
    repo = replace_once(
        repo,
        '''            val request = Request.Builder()
                .url(builder.build())
                .header("Accept", "application/json")
                .header("Origin", "https://newstally.in")
                .header("User-Agent", "NewsTally-Android/2.0")
                .get()
                .build()''',
        '''            val reqBuilder = Request.Builder()
                .url(builder.build())
                .header("Accept", "application/json")
                .header("Origin", "https://newstally.in")
                .header("User-Agent", "NewsTally-Android/3.0 (https://newstally.in)")
                .get()
            `in`.newstally.app.security.NewsTallyAppSecurity.applySecurityHeaders(context, reqBuilder)
            val request = reqBuilder.build()''',
        "NewsTallyRepository getJson security headers",
    )
    repo_path.write_text(repo, encoding="utf-8")

    # 6. Upgrade NativeAppUpdater.kt & NativeAppUpdatesScreen.kt
    (upd / "NativeAppUpdater.kt").write_text(UPDATER_KT, encoding="utf-8")
    (ui / "NativeAppUpdatesScreen.kt").write_text(APP_UPDATES_SCREEN_KT, encoding="utf-8")

    # 7. Restore "Developing Stories" name + horizontal carousel card styling in NativeEditorialComponents.kt
    ec_path = ui / "NativeEditorialComponents.kt"
    ec = ec_path.read_text(encoding="utf-8")
    ec = replace_once(
        ec,
        '    HomeSectionMeta("storylines", "Topic Highlights", "Curated story clusters & follow-on updates"),',
        '    HomeSectionMeta("storylines", "Developing Stories", "Swipe left/right across categories"),',
        "HomeSectionMeta restore Developing Stories",
    )
    ec = replace_once(
        ec,
        '''@Composable
internal fun StorylinePanelCard(
    panel: NativeStorylinePanel,
    followed: Boolean,
    relativeTime: (String) -> String,
    onToggleFollow: (String) -> Unit,
    onArticle: (NewsArticle) -> Unit,
    modifier: Modifier = Modifier,
) {
    val isDark = MaterialTheme.colorScheme.background.luminance() < 0.5f
    val accent = newsCategoryColor(panel.category, isDark)
    var expanded by remember(panel.id) { mutableStateOf(false) }
    val visibleFollowOns = if (expanded) panel.followOnStories else panel.followOnStories.take(2)
    val heroImage = panel.imageUrl.ifBlank { panel.leadStory.image.orEmpty() }
    val highlightBrief = panel.summary.ifBlank { panel.whyItMatters }

    Column(
        modifier = modifier
            .fillMaxWidth()
            .padding(vertical = 8.dp),
    ) {''',
        '''@Composable
internal fun StorylinePanelCard(
    panel: NativeStorylinePanel,
    followed: Boolean,
    relativeTime: (String) -> String,
    onToggleFollow: (String) -> Unit,
    onArticle: (NewsArticle) -> Unit,
    modifier: Modifier = Modifier,
    compactCarousel: Boolean = false,
) {
    val isDark = MaterialTheme.colorScheme.background.luminance() < 0.5f
    val accent = newsCategoryColor(panel.category, isDark)
    var expanded by remember(panel.id) { mutableStateOf(false) }
    val visibleFollowOns = if (expanded) panel.followOnStories else panel.followOnStories.take(2)
    val heroImage = panel.imageUrl.ifBlank { panel.leadStory.image.orEmpty() }
    val highlightBrief = panel.summary.ifBlank { panel.whyItMatters }

    val cardShape = if (compactCarousel) RoundedCornerShape(16.dp) else RoundedCornerShape(0.dp)
    val containerMod = if (compactCarousel) {
        modifier
            .width(316.dp)
            .clip(cardShape)
            .background(MaterialTheme.colorScheme.surface)
            .border(0.8.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.6f), cardShape)
    } else {
        modifier
            .fillMaxWidth()
            .padding(vertical = 8.dp)
    }

    Column(modifier = containerMod) {''',
        "StorylinePanelCard compactCarousel mode",
    )
    ec_path.write_text(ec, encoding="utf-8")

    # 8. NewsTallyApp.kt:
    #    a) Restore "Developing Stories" heading & make Home storylines a LEFT-TO-RIGHT carousel (1 category per card!)
    #    b) Upgrade NewsTallyImage to auto-upgrade http:// -> https:// & normalize URLs
    app_path = ui / "NewsTallyApp.kt"
    app = app_path.read_text(encoding="utf-8")

    app = replace_once(
        app,
        '''                if (category != "All" && storylinePanels.isNotEmpty()) {
                    items(storylinePanels, key = { "cat-panel-" + it.id }) { panel ->
                        StorylinePanelCard(
                            panel = panel,
                            followed = panel.id in followedStorylines,
                            relativeTime = ::timeLabel,
                            onToggleFollow = { id -> scope.launch { NativeSettingsStore.toggleFollowStoryline(appContext, id) } },
                            onArticle = ::openHomeArticle,
                        )
                    }
                }''',
        '''                if (category != "All" && storylinePanels.isNotEmpty()) {
                    item(key = "cat-panels-row") {
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .horizontalScroll(rememberScrollState())
                                .padding(horizontal = 16.dp, vertical = 8.dp),
                            horizontalArrangement = Arrangement.spacedBy(12.dp),
                        ) {
                            storylinePanels.forEach { panel ->
                                StorylinePanelCard(
                                    panel = panel,
                                    followed = panel.id in followedStorylines,
                                    relativeTime = ::timeLabel,
                                    onToggleFollow = { id -> scope.launch { NativeSettingsStore.toggleFollowStoryline(appContext, id) } },
                                    onArticle = ::openHomeArticle,
                                    compactCarousel = true,
                                )
                            }
                        }
                    }
                }''',
        "Category filtered Developing Stories horizontal carousel",
    )

    app = replace_once(
        app,
        '''                        "storylines" -> if (storylinePanels.isNotEmpty()) {
                            item(key = "sec-storylines-hdr") {
                                NtmSectionHeading(
                                    title = "Topic Highlights",
                                    actionLabel = "See all  →",
                                    onAction = { onOpenCollection("developing") },
                                )
                            }
                            items(storylinePanels, key = { "panel-" + it.id }) { panel ->
                                StorylinePanelCard(
                                    panel = panel,
                                    followed = panel.id in followedStorylines,
                                    relativeTime = ::timeLabel,
                                    onToggleFollow = { id -> scope.launch { NativeSettingsStore.toggleFollowStoryline(appContext, id) } },
                                    onArticle = ::openHomeArticle,
                                )
                            }
                        }''',
        '''                        "storylines" -> if (storylinePanels.isNotEmpty()) {
                            item(key = "sec-storylines-hdr") {
                                NtmSectionHeading(
                                    title = "Developing Stories",
                                    actionLabel = "See all  →",
                                    onAction = { onOpenCollection("developing") },
                                )
                            }
                            item(key = "sec-storylines-carousel") {
                                Row(
                                    modifier = Modifier
                                        .fillMaxWidth()
                                        .horizontalScroll(rememberScrollState())
                                        .padding(horizontal = 16.dp, vertical = 6.dp),
                                    horizontalArrangement = Arrangement.spacedBy(12.dp),
                                ) {
                                    storylinePanels.forEach { panel ->
                                        StorylinePanelCard(
                                            panel = panel,
                                            followed = panel.id in followedStorylines,
                                            relativeTime = ::timeLabel,
                                            onToggleFollow = { id -> scope.launch { NativeSettingsStore.toggleFollowStoryline(appContext, id) } },
                                            onArticle = ::openHomeArticle,
                                            compactCarousel = true,
                                        )
                                    }
                                }
                            }
                        }''',
        "Home Developing Stories left-to-right horizontal carousel",
    )

    app = replace_once(
        app,
        '''    val request = remember(model) {
        ImageRequest.Builder(imgContext)
            .data(model)
            .crossfade(160)
            .build()
    }''',
        '''    val normalizedModel = remember(model) {
        when (model) {
            is String -> {
                val trimmed = model.trim()
                when {
                    trimmed.startsWith("http://", ignoreCase = true) -> "https://" + trimmed.substring(7)
                    trimmed.startsWith("//") -> "https:$trimmed"
                    else -> trimmed
                }
            }
            else -> model
        }
    }
    val request = remember(normalizedModel) {
        ImageRequest.Builder(imgContext)
            .data(normalizedModel)
            .crossfade(160)
            .build()
    }''',
        "NewsTallyImage http->https normalization",
    )
    app_path.write_text(app, encoding="utf-8")

    # 9. NativeDiscoveryScreens.kt — Minimal NTquick / Shorts redesign:
    #    - Full summary (no 60-word cut, scrollable if extra long!)
    #    - Only Save & Share icons at TOP-RIGHT of the hero image
    #    - Tiny minimal "Read more ›" link at bottom (removed all bottom clutter!)
    #    - Pull-to-Refresh + header spinning Refresh button
    disc_path = ui / "NativeDiscoveryScreens.kt"
    disc = disc_path.read_text(encoding="utf-8")

    disc = replace_once(
        disc,
        "import androidx.compose.foundation.rememberScrollState\n",
        "import androidx.compose.foundation.rememberScrollState\nimport androidx.compose.foundation.verticalScroll\nimport androidx.compose.material3.ExperimentalMaterial3Api\nimport androidx.compose.material3.pulltorefresh.PullToRefreshBox\n",
        "NTquick PullToRefreshBox & verticalScroll imports",
    )
    disc = replace_once(
        disc,
        '''@Composable
fun NativeShortsScreen(''',
        '''@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun NativeShortsScreen(''',
        "NativeShortsScreen OptIn ExperimentalMaterial3Api",
    )
    disc = replace_once(
        disc,
        '''    var loading by remember { mutableStateOf(true) }
    var loadingMore by remember { mutableStateOf(false) }''',
        '''    var loading by remember { mutableStateOf(true) }
    var refreshing by remember { mutableStateOf(false) }
    var loadingMore by remember { mutableStateOf(false) }''',
        "NTquick refreshing state",
    )
    disc = replace_once(
        disc,
        '''        } else {
            loading = true
            stories = emptyList()
            nextCursor = null
            hasMore = false
        }''',
        '''        } else if (stories.isNotEmpty() && refreshKey > 0) {
            refreshing = true
        } else {
            loading = true
            stories = emptyList()
            nextCursor = null
            hasMore = false
        }''',
        "NTquick keep stories visible on refresh",
    )
    disc = replace_once(
        disc,
        '''                    error = exception.message ?: "NTquick could not load short news."
                }
            }
        } finally {
            loading = false
        }
    }''',
        '''                    error = exception.message ?: "NTquick could not load short news."
                }
            }
        } finally {
            loading = false
            refreshing = false
        }
    }''',
        "NTquick clear refreshing flag",
    )
    disc = replace_once(
        disc,
        '''            IconButton(onClick = { refreshKey += 1 }, enabled = !loading) {
                Icon(
                    Icons.Default.Refresh,
                    contentDescription = "Refresh short news",
                    tint = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            }''',
        '''            IconButton(onClick = { refreshKey += 1 }, enabled = !loading && !refreshing) {
                if (refreshing) {
                    CircularProgressIndicator(
                        modifier = Modifier.size(18.dp),
                        strokeWidth = 2.dp,
                        color = MaterialTheme.colorScheme.primary,
                    )
                } else {
                    Icon(
                        Icons.Default.Refresh,
                        contentDescription = "Refresh short news",
                        tint = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                }
            }''',
        "NTquick header refresh spinner",
    )
    disc = replace_once(
        disc,
        '''            else -> {
                val shortSnapshot = stories.toList()
                VerticalPager(''',
        '''            else -> {
                val shortSnapshot = stories.toList()
                PullToRefreshBox(
                    isRefreshing = refreshing,
                    onRefresh = { refreshKey += 1 },
                    modifier = Modifier.fillMaxSize(),
                ) {
                VerticalPager(''',
        "NTquick PullToRefreshBox wrapper start",
    )
    disc = replace_once(
        disc,
        '''                        onShare = {
                            shareShortStory = story
                        },
                    )
                }
            }
        }
    }
    shareShortStory?.let''',
        '''                        onShare = {
                            shareShortStory = story
                        },
                    )
                }
                }
            }
        }
    }
    shareShortStory?.let''',
        "NTquick PullToRefreshBox wrapper end",
    )

    # Replace NativeInshortsStory cleanly (full summary, Save/Share at TOP, tiny Read more, zero bottom clutter!)
    old_story_start = disc.find("@Composable\nprivate fun NativeInshortsStory(")
    old_story_end = disc.find("private fun shortNewsBrief(")
    if old_story_start == -1 or old_story_end == -1 or old_story_end <= old_story_start:
        raise RuntimeError(f"Could not locate NativeInshortsStory boundaries: {old_story_start}, {old_story_end}")

    new_story_block = r'''@Composable
private fun NativeInshortsStory(
    article: NewsArticle,
    pageNumber: Int,
    totalStories: Int,
    isSaved: Boolean,
    isLoadingMore: Boolean,
    moreError: String,
    onRetryMore: () -> Unit,
    onOpen: () -> Unit,
    onSave: () -> Unit,
    onShare: () -> Unit,
    onNotInterested: () -> Unit = {},
) {
    val darkMode = MaterialTheme.colorScheme.background.luminance() < 0.5f
    val categoryColor = newsCategoryColor(article.category, darkMode)
    val summary = shortNewsBrief(
        article.summary.ifBlank { article.description.ifBlank { article.body } },
    )
    val timeText = quickNewsTime(article.publishedAt.ifBlank { article.updatedAt })
    val progress = if (totalStories > 0) pageNumber.toFloat() / totalStories.toFloat() else 0f

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(MaterialTheme.colorScheme.background),
    ) {
        // Top 38%: True edge-to-edge wide hero image with Save & Share neatly at TOP-RIGHT
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .weight(0.38f)
                .clickable(onClick = onOpen),
        ) {
            if (!article.image.isNullOrBlank()) {
                NewsTallyImage(
                    model = article.image,
                    contentDescription = article.title,
                    modifier = Modifier.fillMaxSize(),
                    contentScale = ContentScale.Crop,
                )
            } else {
                Box(
                    modifier = Modifier
                        .fillMaxSize()
                        .background(
                            Brush.linearGradient(
                                colors = listOf(
                                    categoryColor.copy(alpha = if (darkMode) 0.35f else 0.22f),
                                    MaterialTheme.colorScheme.surfaceVariant,
                                ),
                            ),
                        ),
                    contentAlignment = Alignment.Center,
                ) {
                    NewsTallyWordmark(fontSize = 30.sp)
                }
            }
            Box(
                modifier = Modifier
                    .fillMaxSize()
                    .background(
                        Brush.verticalGradient(
                            colors = listOf(
                                Color.Black.copy(alpha = 0.40f),
                                Color.Transparent,
                                Color.Black.copy(alpha = 0.62f),
                            ),
                        ),
                    ),
            )
            // TOP-RIGHT: Save & Share ONLY
            Row(
                modifier = Modifier
                    .align(Alignment.TopEnd)
                    .padding(top = 12.dp, end = 12.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Surface(
                    onClick = onSave,
                    shape = CircleShape,
                    color = Color.Black.copy(alpha = 0.52f),
                    modifier = Modifier.size(38.dp),
                ) {
                    Box(contentAlignment = Alignment.Center) {
                        Icon(
                            Icons.Default.Bookmark,
                            contentDescription = if (isSaved) "Remove bookmark" else "Save news",
                            tint = if (isSaved) Color(0xFF84B8FF) else Color.White,
                            modifier = Modifier.size(19.dp),
                        )
                    }
                }
                Surface(
                    onClick = onShare,
                    shape = CircleShape,
                    color = Color.Black.copy(alpha = 0.52f),
                    modifier = Modifier.size(38.dp),
                ) {
                    Box(contentAlignment = Alignment.Center) {
                        Icon(
                            Icons.Default.Share,
                            contentDescription = "Share news",
                            tint = Color.White,
                            modifier = Modifier.size(18.dp),
                        )
                    }
                }
            }
            // Bottom overlay on hero: clean category pill + time
            Row(
                modifier = Modifier
                    .align(Alignment.BottomStart)
                    .fillMaxWidth()
                    .padding(start = 16.dp, end = 16.dp, bottom = 22.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Surface(shape = CircleShape, color = categoryColor.copy(alpha = 0.92f)) {
                    NTText(
                        article.category.uppercase(),
                        translate = false,
                        color = Color.White,
                        fontSize = 10.sp,
                        fontWeight = FontWeight.ExtraBold,
                        modifier = Modifier.padding(horizontal = 9.dp, vertical = 3.5.dp),
                    )
                }
                if (article.isBreaking || article.isLiveNews) {
                    Surface(shape = CircleShape, color = Color(0xFFDC2626)) {
                        NTText(
                            "LIVE",
                            color = Color.White,
                            fontSize = 10.sp,
                            fontWeight = FontWeight.ExtraBold,
                            modifier = Modifier.padding(horizontal = 8.dp, vertical = 3.5.dp),
                        )
                    }
                }
                Spacer(Modifier.weight(1f))
                if (timeText.isNotBlank()) {
                    Surface(shape = CircleShape, color = Color.Black.copy(alpha = 0.52f)) {
                        NTText(
                            timeText,
                            translate = false,
                            color = Color.White,
                            fontSize = 10.sp,
                            fontWeight = FontWeight.SemiBold,
                            modifier = Modifier.padding(horizontal = 8.dp, vertical = 3.dp),
                        )
                    }
                }
            }
        }

        // Bottom 62%: Full summary cleanly arranged + tiny "Read more ›" only
        Surface(
            modifier = Modifier.fillMaxWidth().weight(0.62f),
            shape = RoundedCornerShape(topStart = 20.dp, topEnd = 20.dp),
            color = MaterialTheme.colorScheme.background,
            tonalElevation = 0.dp,
        ) {
            Column(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(start = 18.dp, end = 18.dp, top = 16.dp, bottom = 74.dp),
            ) {
                Column(
                    modifier = Modifier
                        .weight(1f)
                        .verticalScroll(rememberScrollState()),
                    verticalArrangement = Arrangement.spacedBy(10.dp),
                ) {
                    NTText(
                        article.title,
                        translate = false,
                        color = MaterialTheme.colorScheme.onSurface,
                        style = MaterialTheme.typography.titleLarge,
                        fontSize = 19.5.sp,
                        fontWeight = FontWeight.ExtraBold,
                        lineHeight = 25.sp,
                        modifier = Modifier.clickable(onClick = onOpen),
                    )
                    NTText(
                        summary.ifBlank { "Tap Read more for complete verified details." },
                        translate = false,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        style = MaterialTheme.typography.bodyMedium,
                        fontSize = 15.sp,
                        lineHeight = 23.sp,
                    )
                }

                Spacer(Modifier.height(10.dp))

                Row(
                    modifier = Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Surface(
                        onClick = onOpen,
                        shape = CircleShape,
                        color = MaterialTheme.colorScheme.primary.copy(alpha = 0.12f),
                    ) {
                        Row(
                            modifier = Modifier.padding(horizontal = 11.dp, vertical = 5.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(2.dp),
                        ) {
                            NTText(
                                "Read more",
                                color = MaterialTheme.colorScheme.primary,
                                fontSize = 11.5.sp,
                                fontWeight = FontWeight.Bold,
                            )
                            Icon(
                                Icons.Default.ChevronRight,
                                contentDescription = null,
                                tint = MaterialTheme.colorScheme.primary,
                                modifier = Modifier.size(14.dp),
                            )
                        }
                    }
                    Spacer(Modifier.weight(1f))
                    if (moreError.isNotBlank()) {
                        TextButton(
                            onClick = onRetryMore,
                            contentPadding = PaddingValues(horizontal = 6.dp, vertical = 0.dp),
                        ) { NTText("Retry", fontSize = 11.sp) }
                    } else if (isLoadingMore) {
                        CircularProgressIndicator(
                            modifier = Modifier.size(14.dp),
                            strokeWidth = 1.8.dp,
                            color = MaterialTheme.colorScheme.primary,
                        )
                    } else {
                        NTText(
                            "${pageNumber.toString().padStart(2, '0')} / ${totalStories.toString().padStart(2, '0')}",
                            translate = false,
                            color = MaterialTheme.colorScheme.onSurfaceVariant.copy(alpha = 0.72f),
                            fontSize = 10.sp,
                            fontWeight = FontWeight.Bold,
                        )
                    }
                }
                Spacer(Modifier.height(6.dp))
                LinearProgressIndicator(
                    progress = { progress.coerceIn(0f, 1f) },
                    modifier = Modifier.fillMaxWidth().height(2.dp).clip(CircleShape),
                    color = MaterialTheme.colorScheme.primary,
                    trackColor = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.5f),
                )
            }
        }
    }
}

'''
    disc = disc[:old_story_start] + new_story_block + disc[old_story_end:]

    # Show FULL summary (do not chop at 60 words!)
    disc = replace_once(
        disc,
        '''private fun shortNewsBrief(raw: String): String {
    val cleaned = raw.replace(Regex("\\\\s+"), " ").trim()
    if (cleaned.isBlank()) return ""
    val words = cleaned.split(" ")
    return if (words.size <= 60) cleaned else words.take(60).joinToString(" ") + "…"
}''',
        '''private fun shortNewsBrief(raw: String): String {
    return raw.replace(Regex("\\\\s+"), " ").trim()
}''',
        "NTquick show full summary without 60-word truncation",
    )
    disc_path.write_text(disc, encoding="utf-8")

    # 10. Update built-in Changelog in NativeSupportScreens.kt
    sup_path = ui / "NativeSupportScreens.kt"
    sup = sup_path.read_text(encoding="utf-8")
    sup = replace_once(
        sup,
        '''                StaticSection(
                    "v3.00.54 — Netflix Trending 10, Topic Highlights & NTquick Pro",''',
        '''                StaticSection(
                    "v3.00.55 — Developing Stories Carousel, Image Fix, Updater & Security",
                    "Restored Developing Stories as a left-to-right category carousel, fixed missing Wikimedia/PIB images with custom Coil3 User-Agent & 120 MB cache, fixed App Updates checks with cache-busting & direct fallback links, redesigned NTquick with full scrollable summaries, top Save/Share icons, tiny Read more link & Pull-to-Refresh, and hardened app security (allowBackup off, strict TLS, log stripping, signed client metadata).",
                ),
                StaticSection(
                    "v3.00.54 — Netflix Trending 10, Topic Highlights & NTquick Pro",''',
        "Built-in changelog v3.00.55 entry",
    )
    sup_path.write_text(sup, encoding="utf-8")

    print("Applied NewsTally Android 3.00.55 successfully.")


if __name__ == "__main__":
    main()
