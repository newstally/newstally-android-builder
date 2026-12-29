#!/usr/bin/env python3
"""NewsTally Android 3.00.33: Full Audit, Security & Play Store Compliance + Dedicated Sign In/Sign Up Page.

Fixes:
1. Network Security Config (HTTPS-only, system CAs only).
2. Android 12-17 Backup & Data Extraction rules (exclude push tokens, settings/session, cache).
3. Remove deprecated USE_FINGERPRINT & Play-restricted REQUEST_INSTALL_PACKAGES permissions.
4. Strip Log.v / Log.d in release ProGuard + keep credentials/biometric classes.
5. NativeAppUpdater: fix API 24-27 signing cert bug + Play-safe browser HTTPS update launch.
6. MainActivity: strict deep-link destination validation.
7. NativeAuthRepository: proper email regex, 8+ char Sign Up password, displayName, email verification, deleteAccount().
8. NativeLibrarySync: add deleteUserDocument(uid) for Play Store mandatory account deletion.
9. NativeSettingsStore: add clearAccountData(context) preserving device language/theme.
10. Safe HTTPS-only URL launcher across NewsTallyApp & NativeSupportScreens + hardened WebView lifecycle.
11. Dedicated full-screen NativeAuthScreen.kt (Sign In / Create Account) with Google button, name, eye toggles, password strength bar, match indicator, Terms/Privacy consent, Forgot Password dialog, skip option.
12. ProfileScreen: opens dedicated AuthScreen, explicit messageIsError flag, email verification banner, Account & Privacy card with Delete Account dialog, version footer.
13. Remove redundant duplicate headlines beneath contextual headers across sub-screens.
14. Fix Bug Report FilterChip horizontal overflow & oversized spinner; Weather on-demand location permission UX; webPageOrigin Back routing.
"""

from pathlib import Path
import sys


def replace_exact(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{path.name}: expected 1 match for [{label}], found {count}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def write_xml_security_configs(repo: Path) -> None:
    xml_dir = repo / "native-android" / "app" / "src" / "main" / "res" / "xml"
    xml_dir.mkdir(parents=True, exist_ok=True)

    (xml_dir / "network_security_config.xml").write_text(
        """<?xml version="1.0" encoding="utf-8"?>
<network-security-config>
    <base-config cleartextTrafficPermitted="false">
        <trust-anchors>
            <certificates src="system" />
        </trust-anchors>
    </base-config>
</network-security-config>
""",
        encoding="utf-8",
    )

    (xml_dir / "data_extraction_rules.xml").write_text(
        """<?xml version="1.0" encoding="utf-8"?>
<data-extraction-rules>
    <cloud-backup>
        <exclude domain="sharedpref" path="newstally_push.xml" />
        <exclude domain="file" path="datastore/newstally_native_settings.preferences_pb" />
        <exclude domain="file" path="newstally-last-crash.txt" />
    </cloud-backup>
    <device-transfer>
        <exclude domain="sharedpref" path="newstally_push.xml" />
        <exclude domain="file" path="datastore/newstally_native_settings.preferences_pb" />
        <exclude domain="file" path="newstally-last-crash.txt" />
    </device-transfer>
</data-extraction-rules>
""",
        encoding="utf-8",
    )

    (xml_dir / "backup_rules.xml").write_text(
        """<?xml version="1.0" encoding="utf-8"?>
<full-backup-content>
    <exclude domain="sharedpref" path="newstally_push.xml" />
    <exclude domain="file" path="datastore/newstally_native_settings.preferences_pb" />
    <exclude domain="file" path="newstally-last-crash.txt" />
</full-backup-content>
""",
        encoding="utf-8",
    )
    print("Wrote network_security_config.xml, data_extraction_rules.xml, backup_rules.xml")


def patch_manifest_and_proguard(repo: Path) -> None:
    manifest = repo / "native-android" / "app" / "src" / "main" / "AndroidManifest.xml"
    replace_exact(
        manifest,
        """    <uses-permission android:name="android.permission.USE_BIOMETRIC" />
    <uses-permission android:name="android.permission.USE_FINGERPRINT" />
    <uses-permission android:name="android.permission.REQUEST_INSTALL_PACKAGES" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE" />""",
        """    <uses-permission android:name="android.permission.USE_BIOMETRIC" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE" />""",
        "remove deprecated USE_FINGERPRINT and Play-restricted REQUEST_INSTALL_PACKAGES",
    )
    replace_exact(
        manifest,
        """        android:name=".CrashApp"
        android:allowBackup="true"
        android:resizeableActivity="true\"""",
        """        android:name=".CrashApp"
        android:allowBackup="true"
        android:dataExtractionRules="@xml/data_extraction_rules"
        android:fullBackupContent="@xml/backup_rules"
        android:networkSecurityConfig="@xml/network_security_config"
        android:resizeableActivity="true\"""",
        "bind network security config and backup rules",
    )
    print("Patched AndroidManifest.xml -> HTTPS-only, backup rules, Play-safe permissions")

    proguard = repo / "native-android" / "app" / "proguard-rules.pro"
    pg = proguard.read_text(encoding="utf-8")
    addition = """
# Keep Credential Manager & Biometric classes referenced reflectively.
-keep class androidx.credentials.** { *; }
-keep class androidx.biometric.** { *; }

# Strip verbose and debug logs in production release builds.
-assumenosideeffects class android.util.Log {
    public static int v(...);
    public static int d(...);
}
"""
    if "assumenosideeffects class android.util.Log" not in pg:
        proguard.write_text(pg.rstrip() + "\n" + addition, encoding="utf-8")
    print("Patched proguard-rules.pro -> keep credentials/biometrics + strip v/d logs")


def patch_main_activity(repo: Path) -> None:
    ma = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app" / "MainActivity.kt"
    replace_exact(
        ma,
        """    private fun publishDestinationRequest(intent: Intent?) {
        val destination = intent?.getStringExtra(EXTRA_OPEN_DESTINATION)?.trim().orEmpty()
        destinationRequests.value = if (destination.isBlank()) null else "$destination#${++destinationRequestId}"
    }""",
        """    private fun publishDestinationRequest(intent: Intent?) {
        val raw = intent?.getStringExtra(EXTRA_OPEN_DESTINATION)?.trim().orEmpty()
        val safe = raw.takeIf { it.length in 1..160 && it.matches(SAFE_DESTINATION_PATTERN) }
        destinationRequests.value = if (safe == null) null else "$safe#${++destinationRequestId}"
    }""",
        "MainActivity deep-link destination validation",
    )
    replace_exact(
        ma,
        """    companion object {
        const val EXTRA_OPEN_DESTINATION = "in.newstally.app.OPEN_DESTINATION"
    }""",
        """    companion object {
        const val EXTRA_OPEN_DESTINATION = "in.newstally.app.OPEN_DESTINATION"
        private val SAFE_DESTINATION_PATTERN = Regex("^[A-Za-z0-9:_-]+$")
    }""",
        "MainActivity SAFE_DESTINATION_PATTERN",
    )
    print("Patched MainActivity.kt -> validated deep-link destination extras")


def patch_updater(repo: Path) -> None:
    updater = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app" / "update" / "NativeAppUpdater.kt"
    new_updater = r'''package `in`.newstally.app.update

import android.content.Context
import android.content.Intent
import android.content.pm.PackageInfo
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.OkHttpClient
import okhttp3.Request
import org.json.JSONObject
import java.io.IOException
import java.security.MessageDigest
import java.util.Locale
import java.util.concurrent.TimeUnit

data class NewsTallyUpdate(
    val version: String,
    val versionCode: Long,
    val downloadUrl: String,
    val sha256: String,
    val signingCertificateSha256: String,
)

/**
 * Play-Store compliant update checker: validates HTTPS metadata and publisher
 * signing fingerprint, then opens the verified official HTTPS release URL in
 * the device browser without declaring REQUEST_INSTALL_PACKAGES.
 */
class NativeAppUpdater(private val context: Context) {
    private val client = OkHttpClient.Builder()
        .connectTimeout(10, TimeUnit.SECONDS)
        .readTimeout(20, TimeUnit.SECONDS)
        .callTimeout(30, TimeUnit.SECONDS)
        .build()

    suspend fun check(): NewsTallyUpdate? = withContext(Dispatchers.IO) {
        val request = Request.Builder()
            .url("https://newstally.in/apk/latest.json")
            .header("Accept", "application/json")
            .header("Cache-Control", "no-cache")
            .build()
        client.newCall(request).execute().use { response ->
            if (!response.isSuccessful) throw IOException("Update check returned ${response.code}.")
            val json = JSONObject(response.body?.string().orEmpty())
            val versionCode = json.optLong("versionCode")
            val downloadUrl = json.optString("downloadUrl")
            val sha256 = json.optString("sha256").lowercase(Locale.US)
            val cert = json.optString("signingCertificateSha256").lowercase(Locale.US)
            if (versionCode <= 0 || !downloadUrl.startsWith("https://github.com/newstally/") ||
                !sha256.matches(Regex("[a-f0-9]{64}")) || !cert.matches(Regex("[a-f0-9]{64}"))
            ) throw IOException("NewsTally update metadata failed validation.")
            if (versionCode <= installedVersionCode()) null else NewsTallyUpdate(
                version = json.optString("version"),
                versionCode = versionCode,
                downloadUrl = downloadUrl,
                sha256 = sha256,
                signingCertificateSha256 = cert,
            )
        }
    }

    suspend fun downloadAndInstall(update: NewsTallyUpdate) = withContext(Dispatchers.Main) {
        val installedCert = installedSigningCertificate()
        if (installedCert.isNotBlank() && installedCert != update.signingCertificateSha256) {
            throw SecurityException("This update does not match the installed NewsTally publisher certificate.")
        }
        if (!update.downloadUrl.startsWith("https://github.com/newstally/")) {
            throw SecurityException("Update URL failed publisher verification.")
        }
        val intent = Intent(Intent.ACTION_VIEW, Uri.parse(update.downloadUrl))
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        context.startActivity(intent)
    }

    private fun installedVersionCode(): Long {
        val info = packageInfo(context.packageName)
        return if (Build.VERSION.SDK_INT >= 28) info.longVersionCode else @Suppress("DEPRECATION") info.versionCode.toLong()
    }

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
    updater.write_text(new_updater, encoding="utf-8")
    print("Patched NativeAppUpdater.kt -> API 24-27 cert fix + Play-safe HTTPS update handoff")


def patch_auth_sync_settings(repo: Path) -> None:
    auth_repo = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app" / "auth" / "NativeAuthRepository.kt"
    new_auth_repo = r'''package `in`.newstally.app.auth

import android.app.Activity
import android.util.Patterns
import androidx.credentials.CredentialManager
import androidx.credentials.CustomCredential
import androidx.credentials.GetCredentialRequest
import com.google.android.libraries.identity.googleid.GetGoogleIdOption
import com.google.android.libraries.identity.googleid.GoogleIdTokenCredential
import com.google.firebase.appcheck.FirebaseAppCheck
import com.google.firebase.auth.FirebaseAuth
import com.google.firebase.auth.FirebaseUser
import com.google.firebase.auth.GoogleAuthProvider
import com.google.firebase.auth.UserProfileChangeRequest
import kotlinx.coroutines.tasks.await

class NativeAuthRepository {
    private val auth: FirebaseAuth get() = FirebaseAuth.getInstance()

    fun currentUser(): FirebaseUser? = auth.currentUser

    private fun isValidEmail(email: String): Boolean {
        val clean = email.trim()
        return clean.length in 5..254 && Patterns.EMAIL_ADDRESS.matcher(clean).matches()
    }

    /**
     * Force a fresh Play Integrity App Check token before account actions.
     * The token value is intentionally never logged or exposed to the UI.
     */
    suspend fun verifyAppCheckToken(): Long {
        val result = FirebaseAppCheck.getInstance().getAppCheckToken(true).await()
        check(result.token.isNotBlank()) { "Firebase App Check returned an empty security token." }
        return result.expireTimeMillis
    }

    suspend fun signInWithEmail(email: String, password: String): FirebaseUser {
        require(isValidEmail(email) && password.isNotBlank()) { "Enter a valid email address and your password." }
        return auth.signInWithEmailAndPassword(email.trim(), password).await().user
            ?: error("Firebase did not return a signed-in user.")
    }

    suspend fun createAccount(email: String, password: String, fullName: String = ""): FirebaseUser {
        require(isValidEmail(email)) { "Enter a valid email address." }
        require(password.length >= 8) { "Use a password of at least 8 characters." }
        val user = auth.createUserWithEmailAndPassword(email.trim(), password).await().user
            ?: error("Firebase did not return the created user.")
        val cleanName = fullName.trim().replace(Regex("\\s+"), " ").take(60)
        if (cleanName.isNotBlank()) {
            runCatching {
                val request = UserProfileChangeRequest.Builder()
                    .setDisplayName(cleanName)
                    .build()
                user.updateProfile(request).await()
            }
        }
        runCatching { user.sendEmailVerification().await() }
        return user
    }

    suspend fun sendEmailVerification() {
        val user = auth.currentUser ?: error("Sign in first to verify your email.")
        user.sendEmailVerification().await()
    }

    suspend fun reloadCurrentUser(): FirebaseUser? {
        val user = auth.currentUser ?: return null
        user.reload().await()
        return auth.currentUser
    }

    suspend fun sendPasswordReset(email: String) {
        require(isValidEmail(email)) { "Enter the valid email address on your NewsTally account." }
        auth.sendPasswordResetEmail(email.trim()).await()
    }

    /**
     * Permanently deletes the signed-in Firebase Authentication account as
     * required by Google Play Account Deletion policy.
     */
    suspend fun deleteAccount() {
        val user = auth.currentUser ?: error("No signed-in account was found.")
        user.delete().await()
    }

    suspend fun signInWithGoogle(activity: Activity): FirebaseUser {
        val googleOption = GetGoogleIdOption.Builder()
            .setServerClientId(WEB_OAUTH_CLIENT_ID)
            .setFilterByAuthorizedAccounts(false)
            .setAutoSelectEnabled(false)
            .build()
        val request = GetCredentialRequest.Builder()
            .addCredentialOption(googleOption)
            .build()
        val manager = CredentialManager.create(activity)
        val response = manager.getCredential(activity, request)
        val credential = response.credential
        if (credential !is CustomCredential ||
            credential.type != GoogleIdTokenCredential.TYPE_GOOGLE_ID_TOKEN_CREDENTIAL
        ) {
            error("Google did not return a supported sign-in credential.")
        }
        val googleToken = GoogleIdTokenCredential.createFrom(credential.data).idToken
        val firebaseCredential = GoogleAuthProvider.getCredential(googleToken, null)
        return auth.signInWithCredential(firebaseCredential).await().user
            ?: error("Firebase did not return a signed-in user.")
    }

    fun signOut() {
        auth.signOut()
    }

    companion object {
        const val WEB_OAUTH_CLIENT_ID = "138745053550-9eqjsfqou8jskc73dsbumpuk3dl95756.apps.googleusercontent.com"
    }
}
'''
    auth_repo.write_text(new_auth_repo, encoding="utf-8")
    print("Patched NativeAuthRepository.kt -> email validation, displayName, verification, deleteAccount()")

    sync = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app" / "sync" / "NativeLibrarySync.kt"
    replace_exact(
        sync,
        """    @Synchronized
    fun stop() {
        syncJob?.cancel()
        syncJob = null
        activeUid = null
    }""",
        """    suspend fun deleteUserDocument(uid: String) {
        if (uid.isBlank()) return
        runCatching {
            FirebaseFirestore.getInstance()
                .collection("users")
                .document(uid)
                .delete()
                .await()
        }.onFailure { exception ->
            Log.w("NewsTallyLibrary", "Could not delete remote user document; continuing account removal.", exception)
        }
    }

    @Synchronized
    fun stop() {
        syncJob?.cancel()
        syncJob = null
        activeUid = null
    }""",
        "NativeLibrarySync deleteUserDocument",
    )
    print("Patched NativeLibrarySync.kt -> deleteUserDocument()")

    settings = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app" / "settings" / "NativeSettingsStore.kt"
    replace_exact(
        settings,
        """    private fun toJsonArray(items: List<NewsArticle>): JSONArray =
        JSONArray().apply { items.forEach { put(it.toJson()) } }
}""",
        """    /**
     * Clears personal/account-scoped DataStore entries when a user deletes
     * their account or resets their local library, while keeping device theme
     * and language preferences intact.
     */
    suspend fun clearAccountData(context: Context) {
        context.nativeSettings.edit { prefs ->
            prefs.remove(savedKey)
            prefs.remove(readKey)
            prefs.remove(seenArticleIdsKey)
            prefs.remove(savedPayloadsKey)
            prefs.remove(readPayloadsKey)
            prefs.remove(searchKey)
            prefs.remove(followedTopicsKey)
            prefs.remove(readerPositionsKey)
            prefs.remove(libraryOwnerKey)
            prefs.remove(readerPreferencesKey)
            prefs.remove(aiSearchHistoryKey)
            prefs.remove(shortVideoWatchKey)
            prefs.remove(shortVideoCategoryWatchKey)
            prefs.remove(savedVideoIdsKey)
            prefs.remove(followedStorylinesKey)
        }
    }

    private fun toJsonArray(items: List<NewsArticle>): JSONArray =
        JSONArray().apply { items.forEach { put(it.toJson()) } }
}""",
        "NativeSettingsStore clearAccountData",
    )
    print("Patched NativeSettingsStore.kt -> clearAccountData()")


def write_auth_screen(repo: Path) -> None:
    auth_ui = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app" / "ui" / "NativeAuthScreen.kt"
    auth_ui.write_text(
        r'''package `in`.newstally.app.ui

import android.util.Patterns
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ArrowBack
import androidx.compose.material.icons.filled.AutoAwesome
import androidx.compose.material.icons.filled.Bookmark
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.Email
import androidx.compose.material.icons.filled.ErrorOutline
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.NotificationsActive
import androidx.compose.material.icons.filled.Person
import androidx.compose.material.icons.filled.Security
import androidx.compose.material.icons.filled.Visibility
import androidx.compose.material.icons.filled.VisibilityOff
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Checkbox
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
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
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.fragment.app.FragmentActivity
import com.google.firebase.auth.FirebaseAuth
import com.google.firebase.auth.FirebaseUser
import `in`.newstally.app.NewsTallyApplication
import `in`.newstally.app.auth.NativeAuthRepository
import kotlinx.coroutines.launch

private fun computePasswordStrength(password: String): Pair<Int, String> {
    if (password.isEmpty()) return 0 to ""
    var score = 0
    if (password.length >= 8) score++
    if (password.any { it.isUpperCase() } && password.any { it.isLowerCase() }) score++
    if (password.any { it.isDigit() }) score++
    if (password.any { !it.isLetterOrDigit() } || password.length >= 12) score++
    val label = when (score) {
        0, 1 -> "Weak"
        2 -> "Fair"
        3 -> "Good"
        else -> "Strong"
    }
    return score.coerceIn(1, 4) to label
}

@Composable
internal fun NativeAuthScreen(
    activity: FragmentActivity,
    startInSignUp: Boolean = false,
    onBack: () -> Unit,
    onOpenWebPage: (String) -> Unit,
    onAuthenticated: (FirebaseUser, Boolean) -> Unit,
) {
    val context = activity.applicationContext
    val nativeAuth = remember { NativeAuthRepository() }
    val scope = rememberCoroutineScope()
    var accountRetry by remember { mutableStateOf(0) }
    val authInitialization = remember(accountRetry) {
        runCatching {
            val firebaseApp = NewsTallyApplication.initializeAccountServices(context)
                ?: error(NewsTallyApplication.accountServicesError ?: "Firebase account services could not initialize.")
            FirebaseAuth.getInstance(firebaseApp)
        }
    }
    val auth = authInitialization.getOrNull()
    val authInitializationError = authInitialization.exceptionOrNull()?.let(::friendlyAuthError)

    var createAccount by remember(startInSignUp) { mutableStateOf(startInSignUp) }
    var fullName by remember { mutableStateOf("") }
    var email by remember { mutableStateOf("") }
    var password by remember { mutableStateOf("") }
    var confirmPassword by remember { mutableStateOf("") }
    var showPassword by remember { mutableStateOf(false) }
    var showConfirmPassword by remember { mutableStateOf(false) }
    var acceptedPolicies by remember { mutableStateOf(false) }
    var busy by remember { mutableStateOf(false) }
    var statusMessage by remember { mutableStateOf("") }
    var statusIsError by remember { mutableStateOf(false) }
    var showForgotDialog by remember { mutableStateOf(false) }
    var resetEmail by remember { mutableStateOf("") }
    var appCheckStatus by remember {
        mutableStateOf(if (auth == null) "Account security is unavailable." else "Checking device security…")
    }
    var appCheckReady by remember { mutableStateOf(false) }

    val cleanEmail = email.trim()
    val emailValid = cleanEmail.length in 5..254 && Patterns.EMAIL_ADDRESS.matcher(cleanEmail).matches()
    val (strengthScore, strengthLabel) = remember(password) { computePasswordStrength(password) }
    val passwordsMatch = confirmPassword.isNotBlank() && confirmPassword == password

    LaunchedEffect(auth, accountRetry) {
        if (auth == null) {
            appCheckStatus = authInitializationError ?: NewsTallyApplication.accountServicesError ?: "Firebase account services are unavailable."
        } else {
            appCheckStatus = "Checking device security…"
            try {
                nativeAuth.verifyAppCheckToken()
                appCheckReady = true
                appCheckStatus = "Device security verification ready."
            } catch (_: Exception) {
                appCheckReady = false
                appCheckStatus = "Device verification is unavailable. You can still sign in."
            }
        }
    }

    fun submitEmailAuth() {
        if (busy || auth == null) return
        if (!emailValid) {
            statusIsError = true
            statusMessage = "Enter a valid email address."
            return
        }
        if (createAccount) {
            if (password.length < 8) {
                statusIsError = true
                statusMessage = "Password must be at least 8 characters."
                return
            }
            if (confirmPassword != password) {
                statusIsError = true
                statusMessage = "Your passwords do not match."
                return
            }
            if (!acceptedPolicies) {
                statusIsError = true
                statusMessage = "Please accept the Terms & Conditions and Privacy Policy to continue."
                return
            }
        } else if (password.isBlank()) {
            statusIsError = true
            statusMessage = "Enter your password."
            return
        }
        scope.launch {
            busy = true
            statusMessage = ""
            statusIsError = false
            try {
                val signedIn = if (createAccount) {
                    nativeAuth.createAccount(cleanEmail, password, fullName)
                } else {
                    nativeAuth.signInWithEmail(cleanEmail, password)
                }
                onAuthenticated(signedIn, createAccount)
            } catch (exception: Exception) {
                statusIsError = true
                statusMessage = friendlyAuthError(exception)
            } finally {
                busy = false
            }
        }
    }

    if (showForgotDialog) {
        AlertDialog(
            onDismissRequest = { if (!busy) showForgotDialog = false },
            title = { NTText("Reset password", fontWeight = FontWeight.Bold) },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    NTText(
                        "Enter the email address on your NewsTally account and we will send a password reset link.",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                    OutlinedTextField(
                        value = resetEmail,
                        onValueChange = { resetEmail = it },
                        label = { NTText("Email address") },
                        singleLine = true,
                        modifier = Modifier.fillMaxWidth(),
                        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Email, imeAction = ImeAction.Done),
                        shape = RoundedCornerShape(14.dp),
                    )
                }
            },
            confirmButton = {
                Button(
                    enabled = !busy && resetEmail.trim().length in 5..254 && Patterns.EMAIL_ADDRESS.matcher(resetEmail.trim()).matches(),
                    onClick = {
                        scope.launch {
                            busy = true
                            try {
                                nativeAuth.sendPasswordReset(resetEmail)
                                statusIsError = false
                                statusMessage = "Password reset link sent to ${resetEmail.trim()}. Check your inbox."
                                showForgotDialog = false
                            } catch (exception: Exception) {
                                statusIsError = true
                                statusMessage = friendlyAuthError(exception)
                                showForgotDialog = false
                            } finally {
                                busy = false
                            }
                        }
                    },
                ) { NTText("Send link") }
            },
            dismissButton = {
                TextButton(enabled = !busy, onClick = { showForgotDialog = false }) {
                    NTText("Cancel")
                }
            },
        )
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(MaterialTheme.colorScheme.background)
            .imePadding(),
    ) {
        // Clean full-screen top bar with optional Skip (Play Store friendly: reading never requires login).
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .height(58.dp)
                .padding(horizontal = 8.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            IconButton(onClick = onBack) {
                Icon(Icons.Default.ArrowBack, contentDescription = "Back", tint = MaterialTheme.colorScheme.onSurface)
            }
            NTText(
                if (createAccount) "Create account" else "Sign in",
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.Bold,
                modifier = Modifier.weight(1f),
            )
            TextButton(onClick = onBack) {
                NTText("Skip", fontWeight = FontWeight.SemiBold)
            }
        }

        Column(
            modifier = Modifier
                .fillMaxSize()
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 20.dp, vertical = 10.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp),
        ) {
            // Brand Hero Section
            Column(
                modifier = Modifier.fillMaxWidth().padding(top = 6.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                NewsTallyWordmark(fontSize = 34.sp)
                NTText(
                    if (createAccount) "Join India's independent news reader" else "Welcome back to your newsroom",
                    style = MaterialTheme.typography.titleLarge,
                    fontWeight = FontWeight.ExtraBold,
                    textAlign = TextAlign.Center,
                )
                NTText(
                    "Sync saved stories, topics, and breaking news alerts seamlessly across your devices.",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    textAlign = TextAlign.Center,
                )
                Row(
                    modifier = Modifier.fillMaxWidth().padding(top = 4.dp),
                    horizontalArrangement = Arrangement.spacedBy(8.dp, Alignment.CenterHorizontally),
                ) {
                    AuthBenefitChip(Icons.Default.Bookmark, "Cloud Sync")
                    AuthBenefitChip(Icons.Default.AutoAwesome, "For You AI")
                    AuthBenefitChip(Icons.Default.NotificationsActive, "Alerts")
                }
            }

            // Sleek Pill Segmented Switcher
            Surface(
                modifier = Modifier.fillMaxWidth(),
                shape = CircleShape,
                color = MaterialTheme.colorScheme.surface,
                border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
            ) {
                Row(Modifier.fillMaxWidth().padding(4.dp)) {
                    listOf(false to "Sign in", true to "Create account").forEach { (isSignUp, label) ->
                        val active = createAccount == isSignUp
                        Surface(
                            onClick = {
                                createAccount = isSignUp
                                statusMessage = ""
                                statusIsError = false
                            },
                            modifier = Modifier.weight(1f).height(42.dp),
                            shape = CircleShape,
                            color = if (active) MaterialTheme.colorScheme.primary else Color.Transparent,
                        ) {
                            Box(contentAlignment = Alignment.Center) {
                                NTText(
                                    label,
                                    style = MaterialTheme.typography.labelLarge,
                                    fontWeight = FontWeight.Bold,
                                    color = if (active) MaterialTheme.colorScheme.onPrimary else MaterialTheme.colorScheme.onSurfaceVariant,
                                )
                            }
                        }
                    }
                }
            }

            // Google One-Tap / Credential Manager button
            OutlinedButton(
                enabled = !busy && auth != null,
                onClick = {
                    scope.launch {
                        busy = true
                        statusMessage = ""
                        statusIsError = false
                        try {
                            val signedIn = nativeAuth.signInWithGoogle(activity)
                            onAuthenticated(signedIn, false)
                        } catch (exception: Exception) {
                            statusIsError = true
                            statusMessage = friendlyAuthError(exception)
                        } finally {
                            busy = false
                        }
                    }
                },
                modifier = Modifier.fillMaxWidth().height(50.dp),
                shape = RoundedCornerShape(14.dp),
                border = BorderStroke(1.dp, MaterialTheme.colorScheme.outline),
                colors = ButtonDefaults.outlinedButtonColors(
                    containerColor = MaterialTheme.colorScheme.surface,
                    contentColor = MaterialTheme.colorScheme.onSurface,
                ),
            ) {
                if (busy) {
                    CircularProgressIndicator(modifier = Modifier.size(18.dp), strokeWidth = 2.dp)
                } else {
                    Surface(
                        modifier = Modifier.size(22.dp),
                        shape = CircleShape,
                        color = MaterialTheme.colorScheme.primaryContainer,
                    ) {
                        Box(contentAlignment = Alignment.Center) {
                            NTText("G", translate = false, fontWeight = FontWeight.ExtraBold, fontSize = 13.sp, color = MaterialTheme.colorScheme.primary)
                        }
                    }
                    Spacer(Modifier.width(10.dp))
                    NTText("Continue with Google", fontWeight = FontWeight.Bold, style = MaterialTheme.typography.bodyMedium)
                }
            }

            Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.fillMaxWidth()) {
                HorizontalDivider(Modifier.weight(1f), color = MaterialTheme.colorScheme.outlineVariant)
                NTText("  or with email  ", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                HorizontalDivider(Modifier.weight(1f), color = MaterialTheme.colorScheme.outlineVariant)
            }

            // Main Auth Form Card
            Card(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(20.dp),
                colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
                elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
            ) {
                Column(
                    modifier = Modifier.fillMaxWidth().padding(16.dp),
                    verticalArrangement = Arrangement.spacedBy(12.dp),
                ) {
                    if (createAccount) {
                        OutlinedTextField(
                            value = fullName,
                            onValueChange = { fullName = it.take(60) },
                            label = { NTText("Full name") },
                            placeholder = { NTText("e.g. Aarav Sharma") },
                            leadingIcon = { Icon(Icons.Default.Person, contentDescription = null) },
                            singleLine = true,
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(14.dp),
                            keyboardOptions = KeyboardOptions(
                                capitalization = KeyboardCapitalization.Words,
                                imeAction = ImeAction.Next,
                            ),
                        )
                    }
                    OutlinedTextField(
                        value = email,
                        onValueChange = { email = it.take(254) },
                        label = { NTText("Email address") },
                        placeholder = { NTText("you@example.com") },
                        leadingIcon = { Icon(Icons.Default.Email, contentDescription = null) },
                        isError = cleanEmail.isNotBlank() && !emailValid,
                        supportingText = if (cleanEmail.isNotBlank() && !emailValid) {
                            { NTText("Enter a valid email address.") }
                        } else null,
                        singleLine = true,
                        modifier = Modifier.fillMaxWidth(),
                        shape = RoundedCornerShape(14.dp),
                        keyboardOptions = KeyboardOptions(
                            keyboardType = KeyboardType.Email,
                            imeAction = ImeAction.Next,
                        ),
                    )
                    OutlinedTextField(
                        value = password,
                        onValueChange = { password = it.take(128) },
                        label = { NTText(if (createAccount) "Password (8+ characters)" else "Password") },
                        leadingIcon = { Icon(Icons.Default.Lock, contentDescription = null) },
                        trailingIcon = {
                            IconButton(onClick = { showPassword = !showPassword }) {
                                Icon(
                                    if (showPassword) Icons.Default.VisibilityOff else Icons.Default.Visibility,
                                    contentDescription = if (showPassword) "Hide password" else "Show password",
                                )
                            }
                        },
                        visualTransformation = if (showPassword) VisualTransformation.None else PasswordVisualTransformation(),
                        singleLine = true,
                        modifier = Modifier.fillMaxWidth(),
                        shape = RoundedCornerShape(14.dp),
                        keyboardOptions = KeyboardOptions(
                            keyboardType = KeyboardType.Password,
                            imeAction = if (createAccount) ImeAction.Next else ImeAction.Done,
                        ),
                        keyboardActions = KeyboardActions(onDone = { if (!createAccount) submitEmailAuth() }),
                    )
                    if (createAccount && password.isNotEmpty()) {
                        val barColor = when (strengthScore) {
                            1 -> Color(0xFFEF4444)
                            2 -> Color(0xFFF59E0B)
                            3 -> MaterialTheme.colorScheme.primary
                            else -> Color(0xFF16A34A)
                        }
                        Column(verticalArrangement = Arrangement.spacedBy(5.dp)) {
                            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                for (step in 1..4) {
                                    Box(
                                        Modifier.weight(1f).height(4.dp).clip(CircleShape).background(
                                            if (step <= strengthScore) barColor else MaterialTheme.colorScheme.outlineVariant,
                                        ),
                                    )
                                }
                            }
                            NTText(
                                "Strength: $strengthLabel",
                                translate = false,
                                style = MaterialTheme.typography.labelSmall,
                                color = barColor,
                                fontWeight = FontWeight.SemiBold,
                            )
                        }
                    }
                    if (createAccount) {
                        OutlinedTextField(
                            value = confirmPassword,
                            onValueChange = { confirmPassword = it.take(128) },
                            label = { NTText("Confirm password") },
                            leadingIcon = { Icon(Icons.Default.Lock, contentDescription = null) },
                            trailingIcon = {
                                IconButton(onClick = { showConfirmPassword = !showConfirmPassword }) {
                                    Icon(
                                        if (showConfirmPassword) Icons.Default.VisibilityOff else Icons.Default.Visibility,
                                        contentDescription = if (showConfirmPassword) "Hide confirm password" else "Show confirm password",
                                    )
                                }
                            },
                            isError = confirmPassword.isNotBlank() && !passwordsMatch,
                            supportingText = if (confirmPassword.isNotBlank()) {
                                {
                                    NTText(
                                        if (passwordsMatch) "Passwords match" else "Passwords do not match",
                                        color = if (passwordsMatch) Color(0xFF16A34A) else MaterialTheme.colorScheme.error,
                                    )
                                }
                            } else null,
                            visualTransformation = if (showConfirmPassword) VisualTransformation.None else PasswordVisualTransformation(),
                            singleLine = true,
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(14.dp),
                            keyboardOptions = KeyboardOptions(
                                keyboardType = KeyboardType.Password,
                                imeAction = ImeAction.Done,
                            ),
                            keyboardActions = KeyboardActions(onDone = { submitEmailAuth() }),
                        )
                        Row(
                            modifier = Modifier.fillMaxWidth().clickable { acceptedPolicies = !acceptedPolicies },
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            Checkbox(checked = acceptedPolicies, onCheckedChange = { acceptedPolicies = it })
                            Column(Modifier.weight(1f)) {
                                Row(horizontalArrangement = Arrangement.spacedBy(4.dp), verticalAlignment = Alignment.CenterVertically) {
                                    NTText("I agree to the", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                                    NTText(
                                        "Terms",
                                        style = MaterialTheme.typography.labelSmall,
                                        color = MaterialTheme.colorScheme.primary,
                                        fontWeight = FontWeight.Bold,
                                        textDecoration = TextDecoration.Underline,
                                        modifier = Modifier.clickable { onOpenWebPage("https://newstally.in/terms") },
                                    )
                                    NTText("and", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                                    NTText(
                                        "Privacy Policy",
                                        style = MaterialTheme.typography.labelSmall,
                                        color = MaterialTheme.colorScheme.primary,
                                        fontWeight = FontWeight.Bold,
                                        textDecoration = TextDecoration.Underline,
                                        modifier = Modifier.clickable { onOpenWebPage("https://newstally.in/privacy") },
                                    )
                                }
                            }
                        }
                    } else {
                        Box(Modifier.fillMaxWidth()) {
                            TextButton(
                                onClick = {
                                    resetEmail = cleanEmail
                                    showForgotDialog = true
                                },
                                modifier = Modifier.align(Alignment.CenterEnd),
                            ) {
                                NTText("Forgot password?", fontWeight = FontWeight.SemiBold)
                            }
                        }
                    }

                    Button(
                        enabled = !busy && auth != null && emailValid &&
                            (if (createAccount) password.length >= 8 && passwordsMatch && acceptedPolicies else password.isNotBlank()),
                        onClick = { submitEmailAuth() },
                        modifier = Modifier.fillMaxWidth().height(50.dp),
                        shape = RoundedCornerShape(14.dp),
                    ) {
                        if (busy) {
                            CircularProgressIndicator(modifier = Modifier.size(18.dp), strokeWidth = 2.dp, color = MaterialTheme.colorScheme.onPrimary)
                        } else {
                            NTText(
                                if (createAccount) "Create free account" else "Sign in",
                                fontWeight = FontWeight.ExtraBold,
                                style = MaterialTheme.typography.bodyMedium,
                            )
                        }
                    }
                }
            }

            if (statusMessage.isNotBlank()) {
                Surface(
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(14.dp),
                    color = if (statusIsError) MaterialTheme.colorScheme.error.copy(alpha = 0.12f) else MaterialTheme.colorScheme.primaryContainer,
                    border = BorderStroke(
                        1.dp,
                        if (statusIsError) MaterialTheme.colorScheme.error.copy(alpha = 0.45f) else MaterialTheme.colorScheme.primary.copy(alpha = 0.35f),
                    ),
                ) {
                    Row(
                        modifier = Modifier.padding(12.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(10.dp),
                    ) {
                        Icon(
                            if (statusIsError) Icons.Default.ErrorOutline else Icons.Default.CheckCircle,
                            contentDescription = null,
                            tint = if (statusIsError) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.primary,
                            modifier = Modifier.size(20.dp),
                        )
                        NTText(
                            statusMessage,
                            translate = false,
                            style = MaterialTheme.typography.bodySmall,
                            color = if (statusIsError) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.onSurface,
                            modifier = Modifier.weight(1f),
                        )
                    }
                }
            }

            // Compact diagnostic security strip (never blocks sign-in)
            Surface(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(14.dp),
                color = MaterialTheme.colorScheme.surface,
                border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
            ) {
                Row(
                    modifier = Modifier.padding(horizontal = 12.dp, vertical = 10.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    Icon(
                        Icons.Default.Security,
                        contentDescription = null,
                        tint = if (appCheckReady) Color(0xFF16A34A) else MaterialTheme.colorScheme.onSurfaceVariant,
                        modifier = Modifier.size(18.dp),
                    )
                    NTText(
                        appCheckStatus,
                        style = MaterialTheme.typography.labelSmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        modifier = Modifier.weight(1f),
                    )
                    if (auth == null) {
                        TextButton(onClick = { accountRetry += 1 }) { NTText("Retry") }
                    } else if (!appCheckReady && !appCheckStatus.contains("checking", true)) {
                        TextButton(onClick = {
                            scope.launch {
                                appCheckStatus = "Checking device security…"
                                try {
                                    nativeAuth.verifyAppCheckToken()
                                    appCheckReady = true
                                    appCheckStatus = "Device security verification ready."
                                } catch (_: Exception) {
                                    appCheckReady = false
                                    appCheckStatus = "Device verification is unavailable. You can still sign in."
                                }
                            }
                        }) { NTText("Retry") }
                    }
                }
            }

            // Switch helper at bottom
            Row(
                modifier = Modifier.fillMaxWidth().padding(bottom = 16.dp),
                horizontalArrangement = Arrangement.Center,
                verticalAlignment = Alignment.CenterVertically,
            ) {
                NTText(
                    if (createAccount) "Already have an account?" else "New to NewsTally?",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
                TextButton(onClick = {
                    createAccount = !createAccount
                    statusMessage = ""
                    statusIsError = false
                }) {
                    NTText(if (createAccount) "Sign in" else "Create account", fontWeight = FontWeight.Bold)
                }
            }
        }
    }
}

@Composable
private fun AuthBenefitChip(icon: androidx.compose.ui.graphics.vector.ImageVector, label: String) {
    Surface(
        shape = CircleShape,
        color = MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.55f),
    ) {
        Row(
            modifier = Modifier.padding(horizontal = 10.dp, vertical = 5.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(4.dp),
        ) {
            Icon(icon, contentDescription = null, modifier = Modifier.size(13.dp), tint = MaterialTheme.colorScheme.primary)
            NTText(label, fontSize = 11.sp, fontWeight = FontWeight.SemiBold, color = MaterialTheme.colorScheme.onPrimaryContainer)
        }
    }
}
''',
        encoding="utf-8",
    )
    print("Created NativeAuthScreen.kt -> dedicated full-screen Sign In / Sign Up page")


def patch_app_kt(repo: Path) -> None:
    app = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app" / "ui" / "NewsTallyApp.kt"

    # 1. Import BuildConfig for version footer
    replace_exact(
        app,
        "import `in`.newstally.app.NewsTallyApplication\n",
        """import `in`.newstally.app.BuildConfig
import `in`.newstally.app.NewsTallyApplication
""",
        "BuildConfig import",
    )

    # 2. Add AUTH tab to AppTab enum (keep PROFILE, AUTHENT, DAYBOOK intact for build-android.yml strip step)
    replace_exact(
        app,
        "PROFILE, AUTHENT, DAYBOOK, ARTICLE }",
        "PROFILE, AUTHENT, DAYBOOK, ARTICLE, AUTH }",
        "add AppTab.AUTH",
    )

    # 3. Add webPageOrigin + authStartSignUp state and safe URL helper
    replace_exact(
        app,
        '    var selectedWebPage by remember { mutableStateOf("https://newstally.in/about") }\n',
        """    var selectedWebPage by remember { mutableStateOf("https://newstally.in/about") }
    var webPageOrigin by remember { mutableStateOf(AppTab.ABOUT) }
    var authStartSignUp by remember { mutableStateOf(false) }
""",
        "webPageOrigin & authStartSignUp state",
    )

    # 4. Update BackHandler & isProfileSubpage to handle AUTH and webPageOrigin cleanly
    replace_exact(
        app,
        """            else -> {
                tab = if (tab == AppTab.WEB_PAGE) AppTab.ABOUT else AppTab.PROFILE
            }""",
        """            else -> {
                tab = if (tab == AppTab.WEB_PAGE) webPageOrigin else AppTab.PROFILE
            }""",
        "BackHandler uses webPageOrigin",
    )
    replace_exact(
        app,
        "tab == AppTab.ALERTS || tab == AppTab.INFO || tab == AppTab.HELP || tab == AppTab.ABOUT || tab == AppTab.BUG_REPORT || tab == AppTab.WEB_PAGE || tab == AppTab.AUTHENT",
        "tab == AppTab.ALERTS || tab == AppTab.INFO || tab == AppTab.HELP || tab == AppTab.ABOUT || tab == AppTab.BUG_REPORT || tab == AppTab.WEB_PAGE || tab == AppTab.AUTH || tab == AppTab.AUTHENT",
        "include AUTH in isProfileSubpage",
    )

    # 5. Hide bottom bar on AUTH as well as ARTICLE
    replace_exact(
        app,
        "if (tab != AppTab.ARTICLE) {",
        "if (tab != AppTab.ARTICLE && tab != AppTab.AUTH) {",
        "hide bottom nav on full-screen AUTH page",
    )

    # 6. Wire onOpenAuth + onOpenWebPage into ProfileScreen and route AppTab.AUTH + update WEB_PAGE origin
    replace_exact(
        app,
        """                                AppTab.PROFILE -> ProfileScreen(
                                    activity = activity,
                                    scrollToTopTick = profileScrollTick,
                                    onAppLockChange = onAppLockChange,
                                    languagePreference = languagePreference,
                                    languageCode = languageCode,
                                    onLanguageChange = onLanguageChange,
                                    themeMode = themeMode,
                                    onThemeModeChange = onThemeModeChange,
                                    onOpenDestination = { destination ->""",
        """                                AppTab.PROFILE -> ProfileScreen(
                                    activity = activity,
                                    scrollToTopTick = profileScrollTick,
                                    onAppLockChange = onAppLockChange,
                                    languagePreference = languagePreference,
                                    languageCode = languageCode,
                                    onLanguageChange = onLanguageChange,
                                    themeMode = themeMode,
                                    onThemeModeChange = onThemeModeChange,
                                    onOpenAuth = { signUp ->
                                        authStartSignUp = signUp
                                        tab = AppTab.AUTH
                                    },
                                    onOpenWebPage = { url ->
                                        selectedWebPage = url
                                        webPageOrigin = AppTab.PROFILE
                                        tab = AppTab.WEB_PAGE
                                    },
                                    onOpenDestination = { destination ->""",
        "ProfileScreen onOpenAuth & onOpenWebPage",
    )

    replace_exact(
        app,
        'AppTab.ABOUT -> NativeAboutScreen(activity.applicationContext) { url -> selectedWebPage = url; tab = AppTab.WEB_PAGE }',
        """AppTab.ABOUT -> NativeAboutScreen(activity.applicationContext) { url -> selectedWebPage = url; webPageOrigin = AppTab.ABOUT; tab = AppTab.WEB_PAGE }
                            AppTab.AUTH -> NativeAuthScreen(
                                activity = activity,
                                startInSignUp = authStartSignUp,
                                onBack = { tab = AppTab.PROFILE },
                                onOpenWebPage = { url ->
                                    selectedWebPage = url
                                    webPageOrigin = AppTab.AUTH
                                    tab = AppTab.WEB_PAGE
                                },
                                onAuthenticated = { _, _ ->
                                    tab = AppTab.PROFILE
                                },
                            )""",
        "route AppTab.AUTH to NativeAuthScreen",
    )

    # 6b. Make friendlyAuthError visible to NativeAuthScreen in the same package
    replace_exact(
        app,
        "private fun friendlyAuthError(error: Throwable): String {",
        "internal fun friendlyAuthError(error: Throwable): String {",
        "friendlyAuthError internal visibility",
    )

    # 7. Safe HTTPS validation for all external link opens in NewsTallyApp.kt
    replace_exact(
        app,
        'onClick = { source.url?.let { url -> runCatching { uriHandler.openUri(url) } } },',
        'onClick = { source.url?.takeIf { it.startsWith("https://", ignoreCase = true) }?.let { url -> runCatching { uriHandler.openUri(url) } } },',
        "Search AI source HTTPS guard",
    )
    replace_exact(
        app,
        'TextButton(onClick = { runCatching { uriHandler.openUri(url) } }) {',
        'TextButton(onClick = { if (url.startsWith("https://", ignoreCase = true)) runCatching { uriHandler.openUri(url) } }) {',
        "AskNewsTally source HTTPS guard",
    )
    replace_exact(
        app,
        'runCatching { uriHandler.openUri(link.url) }',
        'if (link.url.startsWith("https://", ignoreCase = true)) runCatching { uriHandler.openUri(link.url) }',
        "Article sourceLinks HTTPS guard",
    )
    replace_exact(
        app,
        """    fun openStoryOnWeb(item: NewsArticle) {
        val link = canonicalUrl(item)
        runCatching {""",
        """    fun openStoryOnWeb(item: NewsArticle) {
        val link = canonicalUrl(item)
        if (!link.startsWith("https://", ignoreCase = true)) {
            Toast.makeText(context, "Invalid article link.", Toast.LENGTH_SHORT).show()
            return
        }
        runCatching {""",
        "openStoryOnWeb HTTPS guard",
    )

    # 8. Remove redundant duplicate headlines beneath contextual headers
    replace_exact(
        app,
        """        BrandHeader(onSearch = {}, title = "Ask NewsTally AI", showSearch = false, showNotifications = false)
        Column(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 10.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    NTText("NewsTally AI", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.ExtraBold)
                    NTText("Ask follow-up questions and explore sourced NewsTally coverage.",""",
        """        BrandHeader(onSearch = {}, title = "Ask NewsTally AI", showSearch = false, showNotifications = false)
        Column(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 8.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    NTText("Ask follow-up questions and explore sourced NewsTally coverage.",""",
        "dedupe AskNewsTallyScreen header",
    )
    replace_exact(
        app,
        """        BrandHeader(onSearch = {}, title = "Notifications", showSearch = false, showNotifications = false)
        Column(Modifier.padding(horizontal = 16.dp, vertical = 10.dp)) {
            NTText("Notifications", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.ExtraBold)
            NTText("Breaking alerts, NewsTally announcements and reader updates", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }""",
        """        BrandHeader(onSearch = {}, title = "Notifications", showSearch = false, showNotifications = false)
        NTText(
            "Breaking alerts, NewsTally announcements and reader updates",
            modifier = Modifier.padding(horizontal = 16.dp, vertical = 8.dp),
            style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )""",
        "dedupe NotificationsScreen header",
    )

    # 9. Upgrade ProfileScreen: dedicated AuthScreen buttons, AuthStateListener, email verification banner,
    #    explicit messageIsError flag, Account & Privacy card with Play Store Delete Account dialog, version footer.
    old_profile_start = "@Composable\nprivate fun ProfileScreen("
    old_profile_end = "@Composable\nprivate fun LoadingFeed()"
    p_start = app.read_text(encoding="utf-8").find(old_profile_start)
    p_end = app.read_text(encoding="utf-8").find(old_profile_end, p_start + 1)
    if p_start < 0 or p_end < 0:
        raise SystemExit("ProfileScreen boundaries not found")

    new_profile = r'''@Composable
private fun ProfileScreen(
    activity: FragmentActivity,
    scrollToTopTick: Int = 0,
    onAppLockChange: (Boolean) -> Unit,
    languagePreference: String,
    languageCode: String,
    onLanguageChange: (String) -> Unit,
    themeMode: String,
    onThemeModeChange: (String) -> Unit,
    onOpenAuth: (signUp: Boolean) -> Unit = {},
    onOpenWebPage: (String) -> Unit = {},
    onOpenDestination: (String) -> Unit,
) {
    val context = activity.applicationContext
    var accountRetry by remember { mutableStateOf(0) }
    val authInitialization = remember(accountRetry) {
        runCatching {
            val firebaseApp = NewsTallyApplication.initializeAccountServices(context)
                ?: error(NewsTallyApplication.accountServicesError ?: "Firebase account services could not initialize.")
            FirebaseAuth.getInstance(firebaseApp)
        }
    }
    val auth = authInitialization.getOrNull()
    val nativeAuth = remember { NativeAuthRepository() }
    val updater = remember { NativeAppUpdater(context) }
    val scope = rememberCoroutineScope()
    val profileListState = rememberLazyListState()
    LaunchedEffect(scrollToTopTick) {
        if (scrollToTopTick > 0) runCatching { profileListState.animateScrollToItem(0) }
    }
    var languagePickerOpen by remember { mutableStateOf(false) }
    var deleteDialogOpen by remember { mutableStateOf(false) }
    var followedTopicsCount by remember { mutableStateOf(0) }
    var user by remember { mutableStateOf(auth?.currentUser) }
    var busy by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf("") }
    var messageIsError by remember { mutableStateOf(false) }
    var lockEnabled by remember { mutableStateOf(false) }
    var savedCount by remember { mutableStateOf(0) }
    var readCount by remember { mutableStateOf(0) }
    var availableUpdate by remember { mutableStateOf<NewsTallyUpdate?>(null) }
    var updateBusy by remember { mutableStateOf(false) }
    var appCheckStatus by remember {
        mutableStateOf(if (auth == null) "Account security is unavailable." else "Checking device security…")
    }

    // Stay reactively synced with sign-in / sign-out from the dedicated AuthScreen.
    DisposableEffect(auth) {
        val listener = FirebaseAuth.AuthStateListener { firebaseAuth ->
            user = firebaseAuth.currentUser
        }
        runCatching { auth?.addAuthStateListener(listener) }
        onDispose { runCatching { auth?.removeAuthStateListener(listener) } }
    }

    LaunchedEffect(user?.uid) {
        val uid = user?.uid
        if (uid.isNullOrBlank()) {
            NativeLibrarySync.stop()
        } else {
            NativeLibrarySync.start(context, uid)
            NativePushManager.register(context, uid)
        }
        savedCount = runCatching { NativeSettingsStore.savedArticleIds(context).size }.getOrDefault(0)
        followedTopicsCount = runCatching { NativeSettingsStore.followedTopics(context).size }.getOrDefault(0)
        readCount = runCatching { NativeSettingsStore.readHistory(context).size }.getOrDefault(0)
    }

    LaunchedEffect(auth, accountRetry) {
        if (auth == null) {
            appCheckStatus = NewsTallyApplication.accountServicesError ?: "Firebase account services are unavailable."
        } else {
            try {
                nativeAuth.verifyAppCheckToken()
                appCheckStatus = "Device security verification ready."
            } catch (_: Exception) {
                appCheckStatus = "Device verification is unavailable. You can still sign in."
            }
        }
    }

    LaunchedEffect(Unit) {
        try {
            lockEnabled = NativeSettingsStore.appLockEnabled(context)
            savedCount = NativeSettingsStore.savedArticleIds(context).size
            followedTopicsCount = runCatching { NativeSettingsStore.followedTopics(context).size }.getOrDefault(0)
            readCount = NativeSettingsStore.readHistory(context).size
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (_: Exception) {
            lockEnabled = false
            savedCount = 0
            readCount = 0
            messageIsError = true
            message = "Some local settings could not be read. NewsTally is still available."
        }
    }

    if (deleteDialogOpen) {
        AlertDialog(
            onDismissRequest = { if (!busy) deleteDialogOpen = false },
            title = { NTText("Delete account?", fontWeight = FontWeight.ExtraBold) },
            text = {
                NTText(
                    "This permanently deletes your NewsTally account, synced saved stories, topics, and reading history from our servers and this device. This action cannot be undone.",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            },
            confirmButton = {
                Button(
                    enabled = !busy,
                    colors = androidx.compose.material3.ButtonDefaults.buttonColors(
                        containerColor = MaterialTheme.colorScheme.error,
                        contentColor = Color.White,
                    ),
                    onClick = {
                        scope.launch {
                            busy = true
                            message = ""
                            messageIsError = false
                            val uid = user?.uid
                            try {
                                if (!uid.isNullOrBlank()) {
                                    NativePushManager.unregister(context, uid)
                                    NativeLibrarySync.stop()
                                    NativeLibrarySync.deleteUserDocument(uid)
                                }
                                nativeAuth.deleteAccount()
                                NativeSettingsStore.clearAccountData(context)
                                user = null
                                savedCount = 0
                                readCount = 0
                                followedTopicsCount = 0
                                deleteDialogOpen = false
                                messageIsError = false
                                message = "Your NewsTally account and synced data have been permanently deleted."
                            } catch (exception: Exception) {
                                deleteDialogOpen = false
                                messageIsError = true
                                val text = exception.message.orEmpty().lowercase()
                                message = if ("recent" in text) {
                                    "For your security, please sign out, sign in again, and then retry deleting your account."
                                } else {
                                    friendlyAuthError(exception)
                                }
                            } finally {
                                busy = false
                            }
                        }
                    },
                ) {
                    if (busy) CircularProgressIndicator(modifier = Modifier.size(16.dp), strokeWidth = 2.dp, color = Color.White)
                    else NTText("Delete permanently")
                }
            },
            dismissButton = {
                TextButton(enabled = !busy, onClick = { deleteDialogOpen = false }) { NTText("Cancel") }
            },
        )
    }

    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        BrandHeader(onSearch = {}, title = "Profile", showSearch = false, showNotifications = false)
        LazyColumn(state = profileListState, contentPadding = androidx.compose.foundation.layout.PaddingValues(bottom = 92.dp)) {
            item {
                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
                    // Reader identity header card
                    Card(
                        modifier = Modifier.fillMaxWidth(),
                        shape = RoundedCornerShape(20.dp),
                        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.75f)),
                        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                    ) {
                        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(13.dp),
                            ) {
                                val profilePhoto = user?.photoUrl?.toString().orEmpty()
                                val initial = (user?.displayName ?: user?.email ?: "N").trim().firstOrNull()?.uppercaseChar()?.toString() ?: "N"
                                Box(
                                    modifier = Modifier
                                        .size(62.dp)
                                        .clip(CircleShape)
                                        .background(MaterialTheme.colorScheme.primaryContainer),
                                    contentAlignment = Alignment.Center,
                                ) {
                                    if (profilePhoto.isNotBlank()) {
                                        SubcomposeAsyncImage(
                                            model = profilePhoto,
                                            contentDescription = "Profile photo",
                                            modifier = Modifier.fillMaxSize().clip(CircleShape),
                                            contentScale = ContentScale.Crop,
                                        )
                                    } else {
                                        NTText(
                                            if (user != null) initial else "NT",
                                            translate = false,
                                            style = MaterialTheme.typography.titleLarge,
                                            fontWeight = FontWeight.ExtraBold,
                                            color = MaterialTheme.colorScheme.primary,
                                        )
                                    }
                                }
                                Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                                    NTText(
                                        user?.displayName?.takeIf { it.isNotBlank() } ?: if (user != null) "NewsTally Reader" else "Guest Reader",
                                        translate = false,
                                        style = MaterialTheme.typography.titleMedium,
                                        fontWeight = FontWeight.ExtraBold,
                                        maxLines = 1,
                                    )
                                    NTText(
                                        user?.email ?: "Sign in to sync saved stories & topics",
                                        translate = user == null,
                                        style = MaterialTheme.typography.labelSmall,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                                        maxLines = 1,
                                    )
                                    Surface(
                                        shape = CircleShape,
                                        color = MaterialTheme.colorScheme.primary.copy(alpha = 0.12f),
                                    ) {
                                        NTText(
                                            when {
                                                user == null -> "Optional Account"
                                                user?.isEmailVerified == true -> "Verified · Synced"
                                                else -> "Cloud Synced"
                                            },
                                            modifier = Modifier.padding(horizontal = 8.dp, vertical = 2.dp),
                                            fontSize = 10.sp,
                                            fontWeight = FontWeight.Bold,
                                            color = MaterialTheme.colorScheme.primary,
                                        )
                                    }
                                }
                            }
                            if (user != null) {
                                if (user?.isEmailVerified == false) {
                                    Surface(
                                        shape = RoundedCornerShape(12.dp),
                                        color = MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.45f),
                                        border = BorderStroke(1.dp, MaterialTheme.colorScheme.primary.copy(alpha = 0.3f)),
                                    ) {
                                        Row(
                                            Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 8.dp),
                                            verticalAlignment = Alignment.CenterVertically,
                                        ) {
                                            NTText(
                                                "Verify your email address",
                                                style = MaterialTheme.typography.labelSmall,
                                                fontWeight = FontWeight.SemiBold,
                                                modifier = Modifier.weight(1f),
                                            )
                                            TextButton(
                                                enabled = !busy,
                                                onClick = {
                                                    scope.launch {
                                                        busy = true
                                                        try {
                                                            nativeAuth.sendEmailVerification()
                                                            messageIsError = false
                                                            message = "Verification email sent. Check your inbox."
                                                        } catch (exception: Exception) {
                                                            messageIsError = true
                                                            message = friendlyAuthError(exception)
                                                        } finally {
                                                            busy = false
                                                        }
                                                    }
                                                },
                                            ) { NTText("Send link", fontWeight = FontWeight.Bold) }
                                            TextButton(
                                                enabled = !busy,
                                                onClick = {
                                                    scope.launch {
                                                        busy = true
                                                        try {
                                                            user = nativeAuth.reloadCurrentUser()
                                                            messageIsError = false
                                                            message = if (user?.isEmailVerified == true) "Email verified!" else "Still waiting for verification."
                                                        } catch (exception: Exception) {
                                                            messageIsError = true
                                                            message = friendlyAuthError(exception)
                                                        } finally {
                                                            busy = false
                                                        }
                                                    }
                                                },
                                            ) { NTText("Refresh") }
                                        }
                                    }
                                }
                                OutlinedButton(
                                    onClick = {
                                        user?.uid?.let { NativePushManager.unregister(context, it) }
                                        nativeAuth.signOut()
                                        NativeLibrarySync.stop()
                                        user = null
                                        messageIsError = false
                                        message = "Signed out."
                                    },
                                    modifier = Modifier.fillMaxWidth().height(42.dp),
                                    shape = CircleShape,
                                ) { NTText("Sign out", fontWeight = FontWeight.SemiBold) }
                            } else {
                                Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                                    Button(
                                        onClick = { onOpenAuth(false) },
                                        modifier = Modifier.weight(1f).height(44.dp),
                                        shape = CircleShape,
                                    ) {
                                        NTText("Sign in", fontWeight = FontWeight.Bold)
                                    }
                                    OutlinedButton(
                                        onClick = { onOpenAuth(true) },
                                        modifier = Modifier.weight(1f).height(44.dp),
                                        shape = CircleShape,
                                    ) {
                                        NTText("Create account", fontWeight = FontWeight.Bold, maxLines = 1)
                                    }
                                }
                            }
                        }
                    }

                    if (message.isNotBlank()) {
                        Surface(
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(14.dp),
                            color = if (messageIsError) MaterialTheme.colorScheme.error.copy(alpha = 0.12f) else MaterialTheme.colorScheme.primaryContainer,
                        ) {
                            NTText(
                                message,
                                translate = false,
                                modifier = Modifier.padding(12.dp),
                                color = if (messageIsError) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.onSurface,
                                style = MaterialTheme.typography.bodySmall,
                            )
                        }
                    }

                    // Compact 3-column reading activity strip
                    Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                        Card(
                            onClick = { onOpenDestination("library") },
                            modifier = Modifier.weight(1f),
                            shape = RoundedCornerShape(14.dp),
                            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                            border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.7f)),
                            elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                        ) {
                            Column(Modifier.padding(12.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                                NTText(savedCount.toString(), translate = false, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.ExtraBold, color = MaterialTheme.colorScheme.primary)
                                NTText("Saved", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                        }
                        Card(
                            onClick = { onOpenDestination("library") },
                            modifier = Modifier.weight(1f),
                            shape = RoundedCornerShape(14.dp),
                            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                            border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.7f)),
                            elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                        ) {
                            Column(Modifier.padding(12.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                                NTText(readCount.toString(), translate = false, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.ExtraBold, color = MaterialTheme.colorScheme.primary)
                                NTText("Read", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                        }
                        Card(
                            onClick = { onOpenDestination("topics") },
                            modifier = Modifier.weight(1f),
                            shape = RoundedCornerShape(14.dp),
                            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                            border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.7f)),
                            elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                        ) {
                            Column(Modifier.padding(12.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                                NTText(followedTopicsCount.toString(), translate = false, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.ExtraBold, color = MaterialTheme.colorScheme.primary)
                                NTText("Topics", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                        }
                    }

                    // Grouped quick settings card
                    Card(
                        modifier = Modifier.fillMaxWidth(),
                        shape = RoundedCornerShape(18.dp),
                        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.75f)),
                        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                    ) {
                        Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                            NTText("APP SETTINGS", fontSize = 11.sp, letterSpacing = 0.6.sp, fontWeight = FontWeight.ExtraBold, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            NTText("Appearance", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.SemiBold)
                            NativeCategoryTabs(
                                items = listOf("System", "Light", "Dark"),
                                selected = when (themeMode) { "light" -> "Light"; "dark" -> "Dark"; else -> "System" },
                                modifier = Modifier.fillMaxWidth(),
                            ) { value -> onThemeModeChange(value.lowercase()) }
                            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.5f))
                            Row(
                                modifier = Modifier.fillMaxWidth().clickable { languagePickerOpen = true }.padding(vertical = 4.dp),
                                verticalAlignment = Alignment.CenterVertically,
                            ) {
                                Column(modifier = Modifier.weight(1f)) {
                                    NTText("App language", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.SemiBold)
                                    NTText(
                                        if (languagePreference == "auto") "Automatic · ${NewsTallyLanguages.label(languageCode)}"
                                        else NewsTallyLanguages.label(languagePreference),
                                        style = MaterialTheme.typography.labelSmall,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                                    )
                                }
                                NTText("Change", style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.primary, fontWeight = FontWeight.Bold)
                            }
                        }
                    }

                    if (languagePickerOpen) {
                        NativeLanguagePickerDialog(
                            selectedLanguageTag = languagePreference,
                            onLanguageSelected = { preference ->
                                onLanguageChange(preference)
                                languagePickerOpen = false
                            },
                            onDismiss = { languagePickerOpen = false },
                        )
                    }

                    NativeProfileHub(onOpen = onOpenDestination)
                    HorizontalDivider()
                    NTText("Security", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                    NTText("Use your phone’s fingerprint, face unlock or secure screen lock to protect NewsTally.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    NTText(appCheckStatus, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    Button(
                        onClick = {
                            NativeBiometricAuth.authenticate(
                                activity,
                                onSuccess = {
                                    scope.launch {
                                        NativeSettingsStore.setAppLockEnabled(context, !lockEnabled)
                                        lockEnabled = !lockEnabled
                                        onAppLockChange(lockEnabled)
                                        messageIsError = false
                                        message = if (lockEnabled) "App Lock enabled." else "App Lock disabled."
                                    }
                                },
                                onFailure = {
                                    messageIsError = true
                                    message = it
                                },
                            )
                        },
                        modifier = Modifier.fillMaxWidth(),
                    ) {
                        Icon(Icons.Default.Lock, contentDescription = null)
                        Spacer(Modifier.width(8.dp))
                        NTText(if (lockEnabled) "Disable fingerprint App Lock" else "Enable fingerprint App Lock")
                    }
                    HorizontalDivider()
                    NTText("App updates", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                    Button(
                        enabled = !updateBusy,
                        onClick = {
                            scope.launch {
                                updateBusy = true
                                message = ""
                                messageIsError = false
                                try {
                                    availableUpdate = updater.check()
                                    message = if (availableUpdate != null) "NewsTally ${availableUpdate?.version} is available."
                                        else "NewsTally is up to date."
                                } catch (exception: Exception) {
                                    messageIsError = true
                                    message = exception.message ?: "Update check failed."
                                } finally { updateBusy = false }
                            }
                        },
                        modifier = Modifier.fillMaxWidth(),
                    ) {
                        if (updateBusy) CircularProgressIndicator(modifier = Modifier.size(18.dp), strokeWidth = 2.dp, color = MaterialTheme.colorScheme.onPrimary)
                        else {
                            Icon(Icons.Default.SystemUpdate, contentDescription = null)
                            Spacer(Modifier.width(8.dp))
                            NTText("Check for updates")
                        }
                    }
                    availableUpdate?.let { update ->
                        Button(
                            enabled = !updateBusy,
                            onClick = {
                                scope.launch {
                                    updateBusy = true
                                    try {
                                        updater.downloadAndInstall(update)
                                        messageIsError = false
                                        message = "Opening official NewsTally download page."
                                    } catch (exception: Exception) {
                                        messageIsError = true
                                        message = exception.message ?: "Could not open update link."
                                    } finally { updateBusy = false }
                                }
                            },
                            modifier = Modifier.fillMaxWidth(),
                        ) { NTText("Download NewsTally ${update.version}") }
                    }
                    HorizontalDivider()
                    NTText("Privacy & Account", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                    Card(
                        modifier = Modifier.fillMaxWidth(),
                        shape = RoundedCornerShape(16.dp),
                        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.7f)),
                        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                    ) {
                        Column(Modifier.fillMaxWidth()) {
                            listOf(
                                "Privacy Policy" to "https://newstally.in/privacy",
                                "Terms & Conditions" to "https://newstally.in/terms",
                                "Corrections Policy" to "https://newstally.in/corrections",
                            ).forEachIndexed { idx, (label, url) ->
                                Row(
                                    Modifier.fillMaxWidth().clickable { onOpenWebPage(url) }.padding(horizontal = 14.dp, vertical = 13.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                ) {
                                    NTText(label, modifier = Modifier.weight(1f), style = MaterialTheme.typography.bodyMedium)
                                    NTText("›", color = MaterialTheme.colorScheme.onSurfaceVariant, style = MaterialTheme.typography.titleMedium)
                                }
                                if (idx < 2) HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.5f))
                            }
                            if (user != null) {
                                HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.5f))
                                Row(
                                    Modifier.fillMaxWidth().clickable { deleteDialogOpen = true }.padding(horizontal = 14.dp, vertical = 13.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                ) {
                                    NTText(
                                        "Delete account & data",
                                        modifier = Modifier.weight(1f),
                                        style = MaterialTheme.typography.bodyMedium,
                                        color = MaterialTheme.colorScheme.error,
                                        fontWeight = FontWeight.SemiBold,
                                    )
                                }
                            }
                        }
                    }
                    HorizontalDivider()
                    NTText("Notifications", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                    NTText("Allow Android notifications and stay signed in to receive breaking alerts and important updates.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    NTText(
                        "NewsTally v${BuildConfig.VERSION_NAME} · Independent News · India",
                        translate = false,
                        modifier = Modifier.fillMaxWidth().padding(top = 6.dp),
                        style = MaterialTheme.typography.labelSmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                }
            }
        }
    }
}

'''
    text = app.read_text(encoding="utf-8")
    app.write_text(text[:p_start] + new_profile + text[p_end:], encoding="utf-8")
    print("Patched NewsTallyApp.kt -> AppTab.AUTH, safe HTTPS links, deduped headers, Play-compliant ProfileScreen")


def patch_other_screens(repo: Path) -> None:
    ui = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app" / "ui"

    # 1. NativeDiscoveryScreens.kt: remove redundant duplicate titles beneath contextual headers
    disc = ui / "NativeDiscoveryScreens.kt"
    replace_exact(
        disc,
        """        NativeBrandHeader("Videos")
        Column(Modifier.padding(horizontal = 16.dp, vertical = 12.dp)) {
            NTText("NewsTally Videos", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.ExtraBold)
            NTText("Watch NewsTally desk videos without leaving the app.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }""",
        """        NativeBrandHeader("Videos")
        NTText("Watch NewsTally desk videos without leaving the app.", modifier = Modifier.padding(horizontal = 16.dp, vertical = 8.dp), style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)""",
        "dedupe Videos header",
    )
    replace_exact(
        disc,
        """        NativeBrandHeader("Daybook")
        Column(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 14.dp)) {
            NTText("Daybook Archive", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.ExtraBold)
            NTText(
                "Daily NewsTally briefings, organised by edition date.",""",
        """        NativeBrandHeader("Daybook")
        Column(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 8.dp)) {
            NTText(
                "Daily NewsTally briefings, organised by edition date.",""",
        "dedupe Daybook header",
    )
    replace_exact(
        disc,
        """        NativeBrandHeader("Your Library")
        Column(Modifier.padding(horizontal = 16.dp, vertical = 12.dp)) {
            NTText("Your Library", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.ExtraBold)""",
        """        NativeBrandHeader("Your Library")
        Column(Modifier.padding(horizontal = 16.dp, vertical = 8.dp)) {""",
        "dedupe Library header",
    )
    replace_exact(
        disc,
        """        NativeBrandHeader("More")
        LazyColumn(contentPadding = PaddingValues(start = 16.dp, top = 14.dp, end = 16.dp, bottom = 92.dp)) {
            item { NTText("More", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.ExtraBold) }""",
        """        NativeBrandHeader("More")
        LazyColumn(contentPadding = PaddingValues(start = 16.dp, top = 8.dp, end = 16.dp, bottom = 92.dp)) {""",
        "dedupe More header",
    )

    # 2. NativeMoreFeatureScreens.kt: dedupe titles + stop auto-prompting location permission on Weather entry
    feat = ui / "NativeMoreFeatureScreens.kt"
    replace_exact(
        feat,
        """    LaunchedEffect(Unit) {
        val hasPermission = appContext.checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED
        if (hasPermission) loadCurrentLocation()
        else locationPermissionLauncher.launch(Manifest.permission.ACCESS_COARSE_LOCATION)
    }""",
        """    LaunchedEffect(Unit) {
        val hasPermission = appContext.checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED
        if (hasPermission) loadCurrentLocation()
    }""",
        "Weather on-demand location permission UX",
    )
    replace_exact(
        feat,
        """                Column(Modifier.weight(1f)) {
                    NTText("Weather", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.ExtraBold)
                    NTText("Live local conditions, air quality and a 7-day outlook.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                }""",
        """                Column(Modifier.weight(1f)) {
                    NTText("Live local conditions, air quality and a 7-day outlook.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                }""",
        "dedupe Weather header",
    )
    replace_exact(
        feat,
        """        NativeBrandHeader("Education")
        Column(Modifier.padding(horizontal = 16.dp, vertical = 12.dp)) {
            NTText("NewsTally Education", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.ExtraBold)
            NTText("Education news, exams and learning updates.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }""",
        """        NativeBrandHeader("Education")
        NTText("Education news, exams and learning updates.", modifier = Modifier.padding(horizontal = 16.dp, vertical = 8.dp), style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)""",
        "dedupe Education header",
    )
    replace_exact(
        feat,
        """        NativeBrandHeader("India Map")
        Column(Modifier.padding(horizontal = 16.dp, vertical = 12.dp)) {
            NTText("India News Map", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.ExtraBold)
            NTText("Browse local news by state and union territory.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }""",
        """        NativeBrandHeader("India Map")
        NTText("Browse local news by state and union territory.", modifier = Modifier.padding(horizontal = 16.dp, vertical = 8.dp), style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)""",
        "dedupe India Map header",
    )
    replace_exact(
        feat,
        """        NativeBrandHeader("News Alerts")
        Column(Modifier.padding(18.dp)) {
            NTText("News Alerts", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.ExtraBold)""",
        """        NativeBrandHeader("News Alerts")
        Column(Modifier.padding(horizontal = 16.dp, vertical = 12.dp)) {""",
        "dedupe Alerts header",
    )

    # 3. NativeSupportScreens.kt: hardened WebView + safe HTTPS openSupportUri + Bug Report scroll & spinner fix + dedupe headers
    sup = ui / "NativeSupportScreens.kt"
    replace_exact(
        sup,
        """import androidx.compose.foundation.layout.padding""",
        """import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.runtime.DisposableEffect""",
        "NativeSupportScreens imports",
    )
    replace_exact(
        sup,
        """        NativeBrandHeader("Help Centre")
        LazyColumn(contentPadding = androidx.compose.foundation.layout.PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            item {
                NTText("NewsTally Help Centre", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.ExtraBold)""",
        """        NativeBrandHeader("Help Centre")
        LazyColumn(contentPadding = androidx.compose.foundation.layout.PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            item {""",
        "dedupe Help header",
    )
    replace_exact(
        sup,
        """        NativeBrandHeader("About NewsTally")
        LazyColumn(contentPadding = androidx.compose.foundation.layout.PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            item {
                NTText("About NewsTally", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.ExtraBold)""",
        """        NativeBrandHeader("About NewsTally")
        LazyColumn(contentPadding = androidx.compose.foundation.layout.PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            item {""",
        "dedupe About header",
    )
    replace_exact(
        sup,
        """        NativeBrandHeader("Report a Bug")
        LazyColumn(contentPadding = androidx.compose.foundation.layout.PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            item {
                NTText("Report a problem", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.ExtraBold)""",
        """        NativeBrandHeader("Report a Bug")
        LazyColumn(contentPadding = androidx.compose.foundation.layout.PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            item {""",
        "dedupe Bug Report header",
    )
    replace_exact(
        sup,
        """                    Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {""",
        """                    Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {""",
        "Bug Report FilterChip horizontal scroll fix",
    )
    replace_exact(
        sup,
        """                            if (sending) CircularProgressIndicator()""",
        """                            if (sending) CircularProgressIndicator(modifier = Modifier.size(18.dp), strokeWidth = 2.dp, color = MaterialTheme.colorScheme.onPrimary)""",
        "Bug Report spinner size fix",
    )
    replace_exact(
        sup,
        """@Composable
fun NativeWebsitePageScreen(context: Context, url: String) {
    AndroidView(
        modifier = Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background),
        factory = { viewContext ->
            WebView(viewContext).apply {
                settings.javaScriptEnabled = true
                settings.domStorageEnabled = true
                settings.allowFileAccess = false
                settings.allowContentAccess = false
                settings.mixedContentMode = android.webkit.WebSettings.MIXED_CONTENT_NEVER_ALLOW
                webViewClient = object : WebViewClient() {
                    override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                        val target = request.url
                        val host = target.host.orEmpty().lowercase()
                        val isNewsTally = host == "newstally.in" || host.endsWith(".newstally.in")
                        if (isNewsTally) return false
                        runCatching { openSupportUri(context, target.toString()) }
                        return true
                    }
                }
                loadUrl(url)
            }
        },
        update = { view ->
            if (view.url != url) view.loadUrl(url)
        },
    )
}""",
        """@Composable
fun NativeWebsitePageScreen(context: Context, url: String) {
    val parsed = remember(url) { runCatching { Uri.parse(url) }.getOrNull() }
    val safeHost = parsed?.host.orEmpty().lowercase()
    val safeUrl = if (
        parsed?.scheme.equals("https", ignoreCase = true) &&
        (safeHost == "newstally.in" || safeHost.endsWith(".newstally.in"))
    ) url else "https://newstally.in/privacy"
    val pageTitle = remember(safeUrl) {
        when {
            safeUrl.contains("/privacy") -> "Privacy Policy"
            safeUrl.contains("/terms") -> "Terms & Conditions"
            safeUrl.contains("/editorial") -> "Editorial Standards"
            safeUrl.contains("/corrections") -> "Corrections Policy"
            else -> "NewsTally"
        }
    }
    var webViewRef by remember { mutableStateOf<WebView?>(null) }
    DisposableEffect(Unit) {
        onDispose {
            runCatching { webViewRef?.stopLoading(); webViewRef?.destroy() }
            webViewRef = null
        }
    }
    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        NativeBrandHeader(pageTitle)
        AndroidView(
            modifier = Modifier.weight(1f).fillMaxWidth().background(MaterialTheme.colorScheme.background),
            factory = { viewContext ->
                WebView(viewContext).apply {
                    settings.javaScriptEnabled = true
                    settings.domStorageEnabled = true
                    settings.allowFileAccess = false
                    settings.allowContentAccess = false
                    settings.saveFormData = false
                    settings.setSupportMultipleWindows(false)
                    settings.javaScriptCanOpenWindowsAutomatically = false
                    settings.mixedContentMode = android.webkit.WebSettings.MIXED_CONTENT_NEVER_ALLOW
                    webViewClient = object : WebViewClient() {
                        override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                            val target = request.url
                            val scheme = target.scheme.orEmpty().lowercase()
                            val host = target.host.orEmpty().lowercase()
                            val isNewsTally = scheme == "https" && (host == "newstally.in" || host.endsWith(".newstally.in"))
                            if (isNewsTally) return false
                            if (scheme == "https") runCatching { openSupportUri(context, target.toString()) }
                            return true
                        }
                    }
                    loadUrl(safeUrl)
                    webViewRef = this
                }
            },
            update = { view ->
                if (view.url != safeUrl) view.loadUrl(safeUrl)
            },
        )
    }
}""",
        "hardened NativeWebsitePageScreen WebView",
    )
    replace_exact(
        sup,
        """private fun openSupportUri(context: Context, url: String) {
    runCatching {
        context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
    }
}""",
        """private fun openSupportUri(context: Context, url: String) {
    val parsed = runCatching { Uri.parse(url) }.getOrNull() ?: return
    if (!parsed.scheme.equals("https", ignoreCase = true)) return
    runCatching {
        context.startActivity(Intent(Intent.ACTION_VIEW, parsed).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
    }
}""",
        "safe HTTPS openSupportUri",
    )
    print("Patched NativeDiscoveryScreens, NativeMoreFeatureScreens, NativeSupportScreens")


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_audit_play_auth.py <private-repo-root>")
    repo = Path(sys.argv[1]).resolve()
    write_xml_security_configs(repo)
    patch_manifest_and_proguard(repo)
    patch_main_activity(repo)
    patch_updater(repo)
    patch_auth_sync_settings(repo)
    write_auth_screen(repo)
    patch_app_kt(repo)
    patch_other_screens(repo)
    print("ALL audit-play-auth patches applied successfully.")


if __name__ == "__main__":
    main()
