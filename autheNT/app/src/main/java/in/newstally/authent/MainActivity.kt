package com.newstally.authent

import android.app.Activity
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.provider.Settings
import android.view.WindowManager
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.biometric.BiometricManager
import androidx.biometric.BiometricPrompt
import androidx.core.content.ContextCompat
import androidx.core.view.WindowCompat
import androidx.fragment.app.FragmentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.asPaddingValues
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.outlined.ArrowBack
import androidx.compose.material.icons.outlined.Add
import androidx.compose.material.icons.outlined.ContentCopy
import androidx.compose.material.icons.outlined.Fingerprint
import androidx.compose.material.icons.outlined.Key
import androidx.compose.material.icons.outlined.Language
import androidx.compose.material.icons.outlined.Lock
import androidx.compose.material.icons.outlined.Password
import androidx.compose.material.icons.outlined.Security
import androidx.compose.material.icons.outlined.Settings
import androidx.compose.material.icons.outlined.Shield
import androidx.compose.material.icons.outlined.Visibility
import androidx.compose.material.icons.outlined.VisibilityOff
import androidx.compose.material.icons.outlined.DeleteOutline
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Divider
import androidx.compose.material3.FilledTonalButton
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FloatingActionButton
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.lightColorScheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.newstally.authent.auth.TotpGenerator
import com.newstally.authent.data.EntryKind
import com.newstally.authent.data.VaultItem
import com.newstally.authent.security.AppSigningCertificate
import com.newstally.authent.security.VaultSession
import com.newstally.authent.security.VaultStore
import com.newstally.authent.importer.CsvCredentialImporter
import com.newstally.authent.autofill.AutofillSaveCredentialCache
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.security.SecureRandom
import java.io.ByteArrayOutputStream

private val Navy = Color(0xFF101A33)
private val Blue = Color(0xFF2869D0)
private val Canvas = Color(0xFFF4F6FA)
private val Muted = Color(0xFF68758B)

class MainActivity : FragmentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.setFlags(WindowManager.LayoutParams.FLAG_SECURE, WindowManager.LayoutParams.FLAG_SECURE)
        window.statusBarColor = android.graphics.Color.rgb(16, 26, 51)
        window.navigationBarColor = android.graphics.Color.rgb(16, 26, 51)
        val store = VaultStore(applicationContext)
        setContent { AutheNTApp(store = store, activity = this, pendingSaveId = intent.takeIf { it.action == com.newstally.authent.autofill.AutheNTAutofillService.ACTION_UNLOCK_AND_SAVE }?.getStringExtra(com.newstally.authent.autofill.AutheNTAutofillService.EXTRA_PENDING_SAVE_ID)) }
    }
}

@Composable
private fun AutheNTApp(store: VaultStore, activity: FragmentActivity, pendingSaveId: String?) {
    val context = LocalContext.current
    val preferences = remember { context.getSharedPreferences("authent_ui", Activity.MODE_PRIVATE) }
    var language by rememberSaveable { mutableStateOf(preferences.getString("language", "en") ?: "en") }
    var hasVault by remember { mutableStateOf(store.hasVault()) }
    var unlocked by remember { mutableStateOf(VaultSession.isUnlocked()) }
    var entries by remember { mutableStateOf(if (unlocked) store.load() else emptyList()) }
    var masterPassword by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf("") }
    var selectedTab by rememberSaveable { mutableIntStateOf(0) }
    var themeMode by rememberSaveable { mutableStateOf(preferences.getString("theme_mode", "system") ?: "system") }
    var biometricEnabled by remember { mutableStateOf(store.isBiometricUnlockEnabled()) }
    var importPreview by remember { mutableStateOf<com.newstally.authent.importer.CsvImportResult?>(null) }
    var pendingCredential by remember { mutableStateOf(AutofillSaveCredentialCache.take(pendingSaveId)) }
    val scope = rememberCoroutineScope()

    LaunchedEffect(unlocked, pendingCredential) {
        val credential = pendingCredential
        if (unlocked && credential != null) {
            val merged = entries.toMutableList()
            val existing = merged.indexOfFirst {
                it.kind == EntryKind.LOGIN &&
                    it.website.equals(credential.website, ignoreCase = true) &&
                    it.username.equals(credential.username, ignoreCase = true)
            }
            if (existing >= 0) {
                merged[existing] = credential.copy(id = merged[existing].id)
            } else {
                merged.add(credential)
            }
            runCatching { withContext(Dispatchers.IO) { store.save(merged) } }
                .onSuccess {
                    entries = merged
                    pendingCredential = null
                    Toast.makeText(context, text(language, "Login saved securely to your vault.", "Login आपके vault में सुरक्षित सेव हुआ।"), Toast.LENGTH_LONG).show()
                }
                .onFailure {
                    Toast.makeText(context, it.message ?: "Could not save this login.", Toast.LENGTH_LONG).show()
                }
        }
    }

    val csvPicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) {
            scope.launch {
                val parsed = runCatching {
                    withContext(Dispatchers.IO) {
                        val bytes = context.contentResolver.openInputStream(uri)?.use { input ->
                            val output = ByteArrayOutputStream()
                            val buffer = ByteArray(8192)
                            var total = 0
                            while (true) {
                                val count = input.read(buffer)
                                if (count < 0) break
                                total += count
                                require(total <= 5 * 1024 * 1024) { "CSV is larger than 5 MB." }
                                output.write(buffer, 0, count)
                            }
                            output.toByteArray()
                        } ?: error("Could not open the selected CSV file.")
                        try {
                            CsvCredentialImporter.parse(String(bytes, Charsets.UTF_8))
                        } finally {
                            java.util.Arrays.fill(bytes, 0)
                        }
                    }
                }
                parsed.onSuccess { importPreview = it }
                    .onFailure { Toast.makeText(context, it.message ?: "CSV import failed", Toast.LENGTH_LONG).show() }
            }
        }
    }

    fun runBiometric(enrolling: Boolean) {
        scope.launch {
            val biometricManager = BiometricManager.from(context)
            if (biometricManager.canAuthenticate(BiometricManager.Authenticators.BIOMETRIC_STRONG) != BiometricManager.BIOMETRIC_SUCCESS) {
                Toast.makeText(context, text(language, "Set up a strong fingerprint or biometric in Android Settings first.", "पहले Android Settings में fingerprint सेट करें।"), Toast.LENGTH_LONG).show()
                return@launch
            }
            val cipher = runCatching {
                withContext(Dispatchers.IO) {
                    if (enrolling) store.prepareBiometricEnrollmentCipher() else store.prepareBiometricUnlockCipher()
                }
            }.getOrElse {
                if (!enrolling) {
                    // Biometric enrollment may be invalidated after lock-screen or
                    // fingerprint changes; fall back cleanly to the master password.
                    store.disableBiometricUnlock()
                    biometricEnabled = false
                }
                Toast.makeText(context, it.message ?: "Biometric unlock is unavailable. Use your master password.", Toast.LENGTH_LONG).show()
                return@launch
            }
            val prompt = BiometricPrompt(
                activity,
                ContextCompat.getMainExecutor(context),
                object : BiometricPrompt.AuthenticationCallback() {
                    override fun onAuthenticationSucceeded(result: BiometricPrompt.AuthenticationResult) {
                        super.onAuthenticationSucceeded(result)
                        val authenticatedCipher = result.cryptoObject?.cipher ?: cipher
                        scope.launch {
                            val success = runCatching {
                                withContext(Dispatchers.IO) {
                                    if (enrolling) {
                                        store.completeBiometricEnrollment(authenticatedCipher)
                                        true
                                    } else {
                                        store.unlockWithBiometric(authenticatedCipher)
                                    }
                                }
                            }.getOrDefault(false)
                            if (enrolling && success) {
                                biometricEnabled = store.isBiometricUnlockEnabled()
                                Toast.makeText(context, text(language, "Fingerprint unlock enabled.", "Fingerprint unlock चालू हो गया।"), Toast.LENGTH_SHORT).show()
                            } else if (!enrolling && success) {
                                entries = withContext(Dispatchers.IO) { store.load() }
                                unlocked = true
                                error = ""
                            } else {
                                if (!enrolling) {
                                    store.disableBiometricUnlock()
                                    biometricEnabled = false
                                }
                                error = text(language, "Biometric verification could not unlock the vault. Use your master password.", "Biometric से वॉल्ट नहीं खुला। मास्टर पासवर्ड इस्तेमाल करें।")
                            }
                        }
                    }
                    override fun onAuthenticationError(errorCode: Int, errString: CharSequence) {
                        super.onAuthenticationError(errorCode, errString)
                        if (errorCode != BiometricPrompt.ERROR_NEGATIVE_BUTTON && errorCode != BiometricPrompt.ERROR_USER_CANCELED) {
                            Toast.makeText(context, errString, Toast.LENGTH_SHORT).show()
                        }
                    }
                }
            )
            val promptInfo = BiometricPrompt.PromptInfo.Builder()
                .setTitle(if (enrolling) "Enable fingerprint unlock" else "Unlock autheNT")
                .setSubtitle(if (enrolling) "Confirm your biometric to protect the vault key" else "Verify to unlock your encrypted vault")
                .setNegativeButtonText("Use master password")
                .setAllowedAuthenticators(BiometricManager.Authenticators.BIOMETRIC_STRONG)
                .build()
            prompt.authenticate(promptInfo, BiometricPrompt.CryptoObject(cipher))
        }
    }

    LaunchedEffect(unlocked) {
        while (unlocked) {
            delay(5_000)
            if (!VaultSession.isUnlocked()) {
                unlocked = false
                entries = emptyList()
                masterPassword = ""
                error = text(language, "Vault locked after inactivity.", "निष्क्रियता के कारण वॉल्ट लॉक हो गया।")
            }
        }
    }

    val systemDark = isSystemInDarkTheme()
    val darkMode = themeMode == "dark" || (themeMode == "system" && systemDark)
    val appColors = if (darkMode) {
        darkColorScheme(
            primary = Color(0xFF8AB4F8),
            onPrimary = Color(0xFF10213D),
            secondary = Color(0xFFB9C7DE),
            background = Color(0xFF0B1220),
            surface = Color(0xFF151F31),
            onSurface = Color(0xFFE8EEF8),
            surfaceVariant = Color(0xFF233149),
            onSurfaceVariant = Color(0xFFB5C1D4),
            error = Color(0xFFFFB4AB)
        )
    } else {
        lightColorScheme(
            primary = Blue,
            onPrimary = Color.White,
            secondary = Navy,
            background = Color(0xFFF4F6FA),
            surface = Color.White,
            onSurface = Navy,
            surfaceVariant = Color(0xFFE9EEF6),
            onSurfaceVariant = Muted
        )
    }
    MaterialTheme(colorScheme = appColors) {
        androidx.compose.runtime.SideEffect {
            activity.window.statusBarColor = if (darkMode) android.graphics.Color.rgb(11, 18, 32) else android.graphics.Color.rgb(244, 246, 250)
            activity.window.navigationBarColor = if (darkMode) android.graphics.Color.rgb(11, 18, 32) else android.graphics.Color.rgb(244, 246, 250)
            val controller = WindowCompat.getInsetsController(activity.window, activity.window.decorView)
            controller.isAppearanceLightStatusBars = !darkMode
            controller.isAppearanceLightNavigationBars = !darkMode
        }
        Surface(modifier = Modifier.fillMaxSize(), color = MaterialTheme.colorScheme.background) {
            if (!unlocked) {
                UnlockScreen(
                    language = language,
                    hasVault = hasVault,
                    password = masterPassword,
                    onPasswordChange = { masterPassword = it; error = "" },
                    busy = busy,
                    error = error,
                    onSubmit = {
                        if (masterPassword.isBlank()) {
                            error = text(language, "Enter your master password.", "मास्टर पासवर्ड दर्ज करें।")
                        } else {
                            busy = true
                            error = ""
                            val password = masterPassword.toCharArray()
                            scope.launch {
                                val success = withContext(Dispatchers.IO) {
                                    if (hasVault) {
                                        store.unlock(password)
                                    } else {
                                        runCatching { store.create(password) }.isSuccess
                                    }
                                }
                                busy = false
                                masterPassword = ""
                                if (success) {
                                    hasVault = true
                                    entries = withContext(Dispatchers.IO) { store.load() }
                                    unlocked = true
                                } else {
                                    error = text(language, "Could not unlock the vault. Check your password and try again.", "वॉल्ट अनलॉक नहीं हुआ। पासवर्ड जाँचकर दोबारा कोशिश करें।")
                                }
                            }
                        }
                    },
                    onLanguage = {
                        language = if (language == "en") "hi" else "en"
                        preferences.edit().putString("language", language).apply()
                    },
                    biometricEnabled = biometricEnabled,
                    onBiometricUnlock = { runBiometric(false) }
                )
            } else if (selectedTab == 3) {
                SettingsScreen(
                    language = language,
                    onLanguage = {
                        language = if (language == "en") "hi" else "en"
                        preferences.edit().putString("language", language).apply()
                    },
                    onBack = { selectedTab = 0 },
                    onAutofill = {
                        runCatching {
                            activity.startActivity(
                                Intent(Settings.ACTION_REQUEST_SET_AUTOFILL_SERVICE, Uri.parse("package:" + activity.packageName))
                            )
                        }.onFailure {
                            Toast.makeText(context, text(language, "Open Android Settings to choose autheNT as Autofill.", "Android Settings में autheNT को Autofill चुनें।"), Toast.LENGTH_LONG).show()
                        }
                    },
                    onLock = {
                        store.lock()
                        entries = emptyList()
                        unlocked = false
                        selectedTab = 0
                    },
                    themeMode = themeMode,
                    onThemeChange = {
                        themeMode = it
                        preferences.edit().putString("theme_mode", it).apply()
                    },
                    biometricEnabled = biometricEnabled,
                    onBiometricToggle = {
                        if (biometricEnabled) {
                            store.disableBiometricUnlock()
                            biometricEnabled = false
                        } else {
                            runBiometric(true)
                        }
                    },
                    onImport = {
                        csvPicker.launch(arrayOf("text/csv", "text/comma-separated-values", "application/csv", "text/*"))
                    },
                    onLegal = {
                        runCatching {
                            activity.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("https://newstally.in/ntstore/apps/authent")))
                        }
                    }
                )
            } else {
                VaultHome(
                    language = language,
                    selectedTab = selectedTab,
                    onTabChange = { selectedTab = it },
                    entries = entries,
                    onAdd = { item ->
                        val updated = entries + item
                        scope.launch {
                            runCatching { withContext(Dispatchers.IO) { store.save(updated) } }
                                .onSuccess { entries = updated }
                                .onFailure { Toast.makeText(context, it.message ?: "Could not save entry", Toast.LENGTH_LONG).show() }
                        }
                    },
                    onDelete = { item ->
                        val updated = entries.filterNot { it.id == item.id }
                        scope.launch {
                            runCatching { withContext(Dispatchers.IO) { store.save(updated) } }
                                .onSuccess { entries = updated }
                                .onFailure { Toast.makeText(context, it.message ?: "Could not delete entry", Toast.LENGTH_LONG).show() }
                        }
                    },
                    onSettings = { selectedTab = 3 }
                )
            }

            importPreview?.let { preview ->
                AlertDialog(
                    onDismissRequest = { importPreview = null },
                    title = { Text(text(language, "Import passwords?", "पासवर्ड इम्पोर्ट करें?")) },
                    text = {
                        Text(
                            text(
                                language,
                                preview.items.size.toString() + " credentials are ready to import. " + preview.skippedRows + " incomplete rows will be skipped. The CSV stays on this device.",
                                preview.items.size.toString() + " credentials इम्पोर्ट के लिए तैयार हैं। " + preview.skippedRows + " अधूरी rows छोड़ दी जाएँगी। CSV इसी डिवाइस पर रहेगी।"
                            ),
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    },
                    confirmButton = {
                        Button(onClick = {
                            val existingKeys = entries.map {
                                it.website.lowercase() + "|" + it.username.lowercase() + "|" + it.secret
                            }.toMutableSet()
                            val additions = preview.items.filter {
                                existingKeys.add(it.website.lowercase() + "|" + it.username.lowercase() + "|" + it.secret)
                            }
                            val merged = entries + additions
                            scope.launch {
                                runCatching { withContext(Dispatchers.IO) { store.save(merged) } }
                                    .onSuccess {
                                        entries = merged
                                        importPreview = null
                                        Toast.makeText(context, "Imported " + additions.size + " passwords.", Toast.LENGTH_LONG).show()
                                    }
                                    .onFailure { Toast.makeText(context, it.message ?: "Import failed", Toast.LENGTH_LONG).show() }
                            }
                        }) { Text(text(language, "Import securely", "सुरक्षित इम्पोर्ट करें")) }
                    },
                    dismissButton = { TextButton(onClick = { importPreview = null }) { Text(text(language, "Cancel", "रद्द करें")) } },
                    containerColor = MaterialTheme.colorScheme.surface
                )
            }
        }
    }
}

@Composable
private fun UnlockScreen(
    language: String,
    hasVault: Boolean,
    password: String,
    onPasswordChange: (String) -> Unit,
    busy: Boolean,
    error: String,
    onSubmit: () -> Unit,
    onLanguage: () -> Unit,
    biometricEnabled: Boolean,
    onBiometricUnlock: () -> Unit
) {
    var visible by rememberSaveable { mutableStateOf(false) }
    Column(
        modifier = Modifier.fillMaxSize().padding(horizontal = 26.dp, vertical = 24.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.Center
    ) {
        Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
            TextButton(onClick = onLanguage) {
                Icon(Icons.Outlined.Language, contentDescription = null, modifier = Modifier.size(17.dp))
                Spacer(Modifier.width(6.dp))
                Text(if (language == "en") "हिन्दी" else "English")
            }
        }
        Spacer(Modifier.weight(1f))
        Box(
            modifier = Modifier.size(78.dp).background(Navy, RoundedCornerShape(25.dp)),
            contentAlignment = Alignment.Center
        ) {
            Icon(Icons.Outlined.Shield, contentDescription = null, tint = Color.White, modifier = Modifier.size(42.dp))
        }
        Spacer(Modifier.height(18.dp))
        Text("autheNT", color = MaterialTheme.colorScheme.onSurface, fontSize = 31.sp, fontWeight = FontWeight.Black, letterSpacing = (-1.2).sp)
        Text(
            text(language, "Your secure sign-in vault", "आपका सुरक्षित साइन-इन वॉल्ट"),
            color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 14.sp
        )
        Spacer(Modifier.height(34.dp))
        Text(
            text(language, if (hasVault) "Welcome back" else "Create your vault", if (hasVault) "वापसी पर स्वागत है" else "अपना वॉल्ट बनाएँ"),
            color = MaterialTheme.colorScheme.onSurface, fontSize = 22.sp, fontWeight = FontWeight.Bold
        )
        Spacer(Modifier.height(8.dp))
        Text(
            text(language,
                if (hasVault) "Enter your master password to unlock your encrypted vault."
                else "Choose a strong master password with at least 12 characters. It cannot be reset by NewsTally.",
                if (hasVault) "एन्क्रिप्टेड वॉल्ट अनलॉक करने के लिए मास्टर पासवर्ड दर्ज करें।"
                else "कम से कम 12 अक्षरों का मज़बूत मास्टर पासवर्ड चुनें। NewsTally इसे रीसेट नहीं कर सकता।"),
            color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 12.sp, lineHeight = 19.sp
        )
        Spacer(Modifier.height(22.dp))
        OutlinedTextField(
            value = password,
            onValueChange = onPasswordChange,
            modifier = Modifier.fillMaxWidth(),
            label = { Text(text(language, "Master password", "मास्टर पासवर्ड")) },
            singleLine = true,
            visualTransformation = if (visible) VisualTransformation.None else PasswordVisualTransformation(),
            trailingIcon = {
                IconButton(onClick = { visible = !visible }) {
                    Icon(if (visible) Icons.Outlined.VisibilityOff else Icons.Outlined.Visibility, contentDescription = text(language, "Show password", "पासवर्ड दिखाएँ"))
                }
            }
        )
        if (error.isNotBlank()) {
            Spacer(Modifier.height(10.dp))
            Text(error, color = Color(0xFFB3261E), fontSize = 12.sp)
        }
        Spacer(Modifier.height(16.dp))
        Button(onClick = onSubmit, enabled = !busy && password.isNotEmpty(), modifier = Modifier.fillMaxWidth().height(52.dp), shape = RoundedCornerShape(14.dp)) {
            Icon(Icons.Outlined.Lock, contentDescription = null)
            Spacer(Modifier.width(8.dp))
            Text(if (busy) text(language, "Please wait…", "कृपया प्रतीक्षा करें…") else text(language, if (hasVault) "Unlock vault" else "Create encrypted vault", if (hasVault) "वॉल्ट अनलॉक करें" else "एन्क्रिप्टेड वॉल्ट बनाएँ"))
        }
        if (hasVault && biometricEnabled) {
            Spacer(Modifier.height(10.dp))
            OutlinedButton(onClick = onBiometricUnlock, modifier = Modifier.fillMaxWidth().height(50.dp)) {
                Icon(Icons.Outlined.Fingerprint, contentDescription = null)
                Spacer(Modifier.width(8.dp))
                Text(text(language, "Unlock with fingerprint", "Fingerprint से अनलॉक करें"))
            }
        }
        Spacer(Modifier.height(14.dp))
        Row(verticalAlignment = Alignment.CenterVertically) {
            Icon(Icons.Outlined.Security, tint = Blue, modifier = Modifier.size(15.dp), contentDescription = null)
            Spacer(Modifier.width(6.dp))
            Text(text(language, "Encrypted on this device", "इस डिवाइस पर एन्क्रिप्टेड"), color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 11.sp)
        }
        Spacer(Modifier.weight(1f))
        Text(text(language, "No account required · Works offline", "अकाउंट ज़रूरी नहीं · ऑफलाइन काम करता है"), color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 10.sp)
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun VaultHome(
    language: String,
    selectedTab: Int,
    onTabChange: (Int) -> Unit,
    entries: List<VaultItem>,
    onAdd: (VaultItem) -> Unit,
    onDelete: (VaultItem) -> Unit,
    onSettings: () -> Unit
) {
    var addOpen by remember { mutableStateOf(false) }
    var nowSeconds by remember { mutableIntStateOf((System.currentTimeMillis() / 1000L).toInt()) }
    var search by rememberSaveable { mutableStateOf("") }
    LaunchedEffect(Unit) {
        while (true) {
            nowSeconds = (System.currentTimeMillis() / 1000L).toInt()
            delay(1_000)
        }
    }

    val visibleEntries = entries.filter { item ->
        val typeMatch = when (selectedTab) {
            1 -> item.kind == EntryKind.TOTP
            2 -> item.kind == EntryKind.LOGIN
            else -> true
        }
        typeMatch && (item.title.contains(search, true) || item.username.contains(search, true) || item.website.contains(search, true))
    }

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TopAppBar(
                title = {
                    Column {
                        Text("autheNT", color = MaterialTheme.colorScheme.onSurface, fontWeight = FontWeight.Black, fontSize = 21.sp)
                        Text(text(language, "Your secure vault", "आपका सुरक्षित वॉल्ट"), color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 10.sp)
                    }
                },
                actions = {
                    IconButton(onClick = onSettings) {
                        Icon(Icons.Outlined.Settings, contentDescription = text(language, "Settings", "सेटिंग्स"), tint = MaterialTheme.colorScheme.onSurface)
                    }
                }
            )
        },
        floatingActionButton = {
            FloatingActionButton(onClick = { addOpen = true }, containerColor = Blue, contentColor = Color.White) {
                Icon(Icons.Outlined.Add, contentDescription = text(language, "Add entry", "एंट्री जोड़ें"))
            }
        },
        bottomBar = {
            NavigationBar(containerColor = MaterialTheme.colorScheme.surface) {
                NavigationBarItem(selected = selectedTab == 0, onClick = { onTabChange(0) }, icon = { Icon(Icons.Outlined.Shield, contentDescription = null) }, label = { Text(text(language, "Home", "होम")) })
                NavigationBarItem(selected = selectedTab == 1, onClick = { onTabChange(1) }, icon = { Icon(Icons.Outlined.Security, contentDescription = null) }, label = { Text(text(language, "Codes", "कोड")) })
                NavigationBarItem(selected = selectedTab == 2, onClick = { onTabChange(2) }, icon = { Icon(Icons.Outlined.Key, contentDescription = null) }, label = { Text(text(language, "Passwords", "पासवर्ड")) })
            }
        }
    ) { padding ->
        Column(
            modifier = Modifier.fillMaxSize().padding(padding).padding(horizontal = 18.dp)
                .padding(bottom = WindowInsets.navigationBars.asPaddingValues().calculateBottomPadding()),
            verticalArrangement = Arrangement.spacedBy(13.dp)
        ) {
            Card(shape = RoundedCornerShape(20.dp), colors = CardDefaults.cardColors(containerColor = Navy)) {
                Row(modifier = Modifier.fillMaxWidth().padding(18.dp), verticalAlignment = Alignment.CenterVertically) {
                    Column(modifier = Modifier.weight(1f)) {
                        Text(text(language, "Protected on this device", "इस डिवाइस पर सुरक्षित"), color = Color(0xFFB8CCF2), fontSize = 11.sp, fontWeight = FontWeight.SemiBold)
                        Text(entries.size.toString() + " " + text(language, "saved items", "सेव एंट्री"), color = Color.White, fontWeight = FontWeight.Bold, fontSize = 23.sp)
                        Text(text(language, "Encrypted vault · Offline ready", "एन्क्रिप्टेड वॉल्ट · ऑफलाइन"), color = Color(0xFFCFD9EC), fontSize = 10.sp)
                    }
                    Box(Modifier.size(48.dp).background(Color(0xFF233D69), CircleShape), contentAlignment = Alignment.Center) {
                        Icon(Icons.Outlined.Lock, tint = Color.White, contentDescription = null, modifier = Modifier.size(25.dp))
                    }
                }
            }
            OutlinedTextField(
                value = search, onValueChange = { search = it }, modifier = Modifier.fillMaxWidth(),
                label = { Text(text(language, "Search your vault", "वॉल्ट में खोजें")) },
                singleLine = true, shape = RoundedCornerShape(14.dp)
            )
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(
                    when (selectedTab) {
                        1 -> text(language, "Authenticator codes", "ऑथेंटिकेटर कोड")
                        2 -> text(language, "Saved passwords", "सेव पासवर्ड")
                        else -> text(language, "Your entries", "आपकी एंट्री")
                    },
                    color = MaterialTheme.colorScheme.onSurface, fontWeight = FontWeight.Bold, fontSize = 16.sp, modifier = Modifier.weight(1f)
                )
                Text(entries.size.toString(), color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 11.sp)
            }
            if (visibleEntries.isEmpty()) {
                Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface), shape = RoundedCornerShape(18.dp)) {
                    Column(Modifier.fillMaxWidth().padding(24.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                        Icon(Icons.Outlined.Key, tint = Blue, modifier = Modifier.size(32.dp), contentDescription = null)
                        Spacer(Modifier.height(10.dp))
                        Text(text(language, "Your vault is ready", "आपका वॉल्ट तैयार है"), color = MaterialTheme.colorScheme.onSurface, fontWeight = FontWeight.Bold)
                        Text(text(language, "Add your first password or authenticator setup key.", "अपना पहला पासवर्ड या ऑथेंटिकेटर सेटअप की जोड़ें।"), color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 11.sp)
                    }
                }
            } else {
                LazyColumn(verticalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.weight(1f)) {
                    items(visibleEntries, key = { it.id }) { item ->
                        EntryCard(item = item, language = language, nowSeconds = nowSeconds.toLong(), onDelete = { onDelete(item) })
                    }
                    item { Spacer(Modifier.height(80.dp)) }
                }
            }
        }
    }

    if (addOpen) {
        AddEntryDialog(language = language, onDismiss = { addOpen = false }, onSave = {
            onAdd(it)
            addOpen = false
            search = ""
            onTabChange(if (it.kind == EntryKind.TOTP) 1 else 2)
        })
    }
}

@Composable
private fun EntryCard(item: VaultItem, language: String, nowSeconds: Long, onDelete: () -> Unit) {
    val clipboard = LocalClipboardManager.current
    val context = LocalContext.current
    var revealed by rememberSaveable(item.id) { mutableStateOf(false) }
    val isTotp = item.kind == EntryKind.TOTP
    val code = remember(item.secret, nowSeconds / 30L, isTotp) {
        if (isTotp) runCatching { TotpGenerator.generate(item.secret, nowSeconds) }.getOrNull() else null
    }
    Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface), shape = RoundedCornerShape(17.dp)) {
        Column(Modifier.fillMaxWidth().padding(15.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Box(Modifier.size(37.dp).background(if (isTotp) Color(0xFFEAF1FF) else Color(0xFFEFF2F7), RoundedCornerShape(11.dp)), contentAlignment = Alignment.Center) {
                    Icon(if (isTotp) Icons.Outlined.Security else Icons.Outlined.Key, tint = Blue, contentDescription = null)
                }
                Spacer(Modifier.width(10.dp))
                Column(Modifier.weight(1f)) {
                    Text(item.title, color = MaterialTheme.colorScheme.onSurface, fontWeight = FontWeight.Bold, fontSize = 14.sp)
                    Text(if (item.website.isNotBlank()) item.website else item.username, color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 10.sp)
                }
                IconButton(onClick = onDelete) {
                    Icon(Icons.Outlined.DeleteOutline, tint = Muted, contentDescription = text(language, "Delete entry", "एंट्री हटाएँ"))
                }
            }
            Spacer(Modifier.height(12.dp))
            Divider(color = MaterialTheme.colorScheme.outlineVariant)
            Spacer(Modifier.height(10.dp))
            if (isTotp) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(code ?: text(language, "Invalid secret", "गलत secret"), color = if (code == null) Color(0xFFB3261E) else Blue, fontWeight = FontWeight.ExtraBold, fontSize = 25.sp, letterSpacing = 2.sp, modifier = Modifier.weight(1f))
                    Text((30 - (nowSeconds % 30)).toString() + "s", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 11.sp)
                    IconButton(onClick = { if (code != null) clipboard.setText(AnnotatedString(code)) }) {
                        Icon(Icons.Outlined.ContentCopy, contentDescription = text(language, "Copy code", "कोड कॉपी करें"), tint = Blue)
                    }
                }
            } else {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(
                        if (revealed) item.secret else "••••••••••••",
                        color = MaterialTheme.colorScheme.onSurface, fontSize = 15.sp, fontWeight = FontWeight.SemiBold, modifier = Modifier.weight(1f)
                    )
                    IconButton(onClick = { revealed = !revealed }) {
                        Icon(if (revealed) Icons.Outlined.VisibilityOff else Icons.Outlined.Visibility, contentDescription = text(language, "Reveal password", "पासवर्ड दिखाएँ"), tint = Muted)
                    }
                    IconButton(onClick = {
                        clipboard.setText(AnnotatedString(item.secret))
                        Toast.makeText(context, text(language, "Copied to clipboard", "क्लिपबोर्ड पर कॉपी किया"), Toast.LENGTH_SHORT).show()
                    }) {
                        Icon(Icons.Outlined.ContentCopy, contentDescription = text(language, "Copy password", "पासवर्ड कॉपी करें"), tint = Blue)
                    }
                }
            }
        }
    }
}

@Composable
private fun AddEntryDialog(language: String, onDismiss: () -> Unit, onSave: (VaultItem) -> Unit) {
    val context = LocalContext.current
    var kind by remember { mutableStateOf(EntryKind.LOGIN) }
    var title by remember { mutableStateOf("") }
    var username by remember { mutableStateOf("") }
    var secret by remember { mutableStateOf("") }
    var website by remember { mutableStateOf("") }
    var notes by remember { mutableStateOf("") }
    var showSecret by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf("") }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(text(language, "Add to your vault", "वॉल्ट में जोड़ें"), color = MaterialTheme.colorScheme.onSurface, fontWeight = FontWeight.Bold) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(9.dp)) {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    FilterChoice(text(language, "Password", "पासवर्ड"), kind == EntryKind.LOGIN) { kind = EntryKind.LOGIN }
                    FilterChoice(text(language, "Authenticator", "ऑथेंटिकेटर"), kind == EntryKind.TOTP) { kind = EntryKind.TOTP }
                }
                OutlinedTextField(title, { title = it }, modifier = Modifier.fillMaxWidth(), label = { Text(text(language, "Account / service name", "अकाउंट / सेवा का नाम")) }, singleLine = true)
                if (kind == EntryKind.LOGIN) {
                    OutlinedTextField(username, { username = it }, modifier = Modifier.fillMaxWidth(), label = { Text(text(language, "Username or email", "यूज़रनेम या ईमेल")) }, singleLine = true)
                    OutlinedTextField(website, { website = it }, modifier = Modifier.fillMaxWidth(), label = { Text(text(language, "App package (optional)", "ऐप पैकेज (वैकल्पिक)")) }, singleLine = true)
                }
                OutlinedTextField(
                    secret, { secret = it }, modifier = Modifier.fillMaxWidth(),
                    label = { Text(if (kind == EntryKind.LOGIN) text(language, "Password", "पासवर्ड") else text(language, "Base32 setup key", "Base32 सेटअप की")) },
                    singleLine = true,
                    visualTransformation = if (showSecret) VisualTransformation.None else PasswordVisualTransformation(),
                    trailingIcon = { IconButton(onClick = { showSecret = !showSecret }) { Icon(if (showSecret) Icons.Outlined.VisibilityOff else Icons.Outlined.Visibility, contentDescription = null) } }
                )
                if (kind == EntryKind.LOGIN) {
                    OutlinedTextField(notes, { notes = it }, modifier = Modifier.fillMaxWidth(), label = { Text(text(language, "Secure note (optional)", "सुरक्षित नोट (वैकल्पिक)")) }, minLines = 2)
                    TextButton(onClick = { secret = generatePassword() }) { Text(text(language, "Generate strong password", "मज़बूत पासवर्ड बनाएँ")) }
                } else {
                    Text(text(language, "QR scanning and website autofill verification will be added later. Website entries are stored, but autofill currently requires a matching installed-app signing certificate.", "QR स्कैनिंग और वेबसाइट ऑटोफिल सत्यापन बाद में आएगा। वेबसाइट सेव होगी, लेकिन अभी ऑटोफिल के लिए इंस्टॉल ऐप का साइनिंग सर्टिफिकेट मैच होना ज़रूरी है।"), color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 10.sp)
                }
                if (error.isNotBlank()) Text(error, color = Color(0xFFB3261E), fontSize = 11.sp)
            }
        },
        confirmButton = {
            Button(onClick = {
                if (title.isBlank() || secret.isBlank()) {
                    error = text(language, "Enter a name and secret.", "नाम और secret दर्ज करें।")
                } else if (kind == EntryKind.TOTP && !TotpGenerator.isValidSecret(secret)) {
                    error = text(language, "Enter a valid Base32 setup key.", "सही Base32 सेटअप की दर्ज करें।")
                } else {
                    val savedPackage = website.trim()
                    val signingCert = if (kind == EntryKind.LOGIN) AppSigningCertificate.sha256(context, savedPackage).orEmpty() else ""
                    onSave(VaultItem(kind = kind, title = title.trim(), username = username.trim(), secret = if (kind == EntryKind.LOGIN) secret else secret.trim(), website = savedPackage, appSigningCertSha256 = signingCert, notes = notes.trim()))
                }
            }) { Text(text(language, "Save securely", "सुरक्षित सेव करें")) }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text(text(language, "Cancel", "रद्द करें")) } },
        containerColor = MaterialTheme.colorScheme.surface
    )
}

@Composable
private fun FilterChoice(label: String, selected: Boolean, onClick: () -> Unit) {
    if (selected) {
        Button(onClick = onClick, modifier = Modifier.height(38.dp), contentPadding = androidx.compose.foundation.layout.PaddingValues(horizontal = 12.dp, vertical = 0.dp)) { Text(label, fontSize = 11.sp) }
    } else {
        OutlinedButton(onClick = onClick, modifier = Modifier.height(38.dp), contentPadding = androidx.compose.foundation.layout.PaddingValues(horizontal = 12.dp, vertical = 0.dp)) { Text(label, fontSize = 11.sp) }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun SettingsScreen(
    language: String,
    onLanguage: () -> Unit,
    onBack: () -> Unit,
    onAutofill: () -> Unit,
    onLock: () -> Unit,
    themeMode: String,
    onThemeChange: (String) -> Unit,
    biometricEnabled: Boolean,
    onBiometricToggle: () -> Unit,
    onImport: () -> Unit,
    onLegal: () -> Unit
) {
    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TopAppBar(
                navigationIcon = {
                    IconButton(onClick = onBack) {
                        Icon(Icons.AutoMirrored.Outlined.ArrowBack, contentDescription = text(language, "Back", "वापस"))
                    }
                },
                title = { Text(text(language, "Settings", "सेटिंग्स"), color = MaterialTheme.colorScheme.onSurface, fontWeight = FontWeight.Bold) }
            )
        }
    ) { padding ->
        Column(Modifier.fillMaxSize().padding(padding).padding(18.dp).verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface), shape = RoundedCornerShape(18.dp)) {
                Column(Modifier.fillMaxWidth().padding(17.dp)) {
                    Text(text(language, "Security", "सुरक्षा"), color = MaterialTheme.colorScheme.onSurface, fontWeight = FontWeight.Bold, fontSize = 16.sp)
                    Spacer(Modifier.height(6.dp))
                    Text(text(language, "Vault contents stay encrypted on this device. Autofill can show save prompts in apps and sites that expose compatible Android autofill fields.", "वॉल्ट का डेटा इसी डिवाइस पर एन्क्रिप्टेड रहता है। जिन apps और sites में Android Autofill fields उपलब्ध हैं, वहाँ save prompt मिल सकता है।"), color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 12.sp)
                    Spacer(Modifier.height(12.dp))
                    FilledTonalButton(onClick = onBiometricToggle, modifier = Modifier.fillMaxWidth()) {
                        Icon(Icons.Outlined.Fingerprint, contentDescription = null)
                        Spacer(Modifier.width(8.dp))
                        Text(if (biometricEnabled) text(language, "Disable fingerprint unlock", "Fingerprint unlock बंद करें") else text(language, "Enable fingerprint unlock", "Fingerprint unlock चालू करें"))
                    }
                    Spacer(Modifier.height(8.dp))
                    FilledTonalButton(onClick = onAutofill, modifier = Modifier.fillMaxWidth()) {
                        Icon(Icons.Outlined.Password, contentDescription = null)
                        Spacer(Modifier.width(8.dp))
                        Text(text(language, "Set up Android Autofill", "Android ऑटोफिल सेट करें"))
                    }
                }
            }
            Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface), shape = RoundedCornerShape(18.dp)) {
                Column(Modifier.fillMaxWidth().padding(17.dp)) {
                    Text(text(language, "Appearance", "दिखावट"), color = MaterialTheme.colorScheme.onSurface, fontWeight = FontWeight.Bold)
                    Spacer(Modifier.height(10.dp))
                    Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        FilterChoice(text(language, "System", "सिस्टम"), themeMode == "system") { onThemeChange("system") }
                        FilterChoice(text(language, "Light", "लाइट"), themeMode == "light") { onThemeChange("light") }
                        FilterChoice(text(language, "Dark", "डार्क"), themeMode == "dark") { onThemeChange("dark") }
                    }
                }
            }
            Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface), shape = RoundedCornerShape(18.dp)) {
                Row(Modifier.fillMaxWidth().clickable(onClick = onLanguage).padding(17.dp), verticalAlignment = Alignment.CenterVertically) {
                    Icon(Icons.Outlined.Language, tint = Blue, contentDescription = null)
                    Spacer(Modifier.width(12.dp))
                    Column(Modifier.weight(1f)) {
                        Text(text(language, "App language", "ऐप की भाषा"), color = MaterialTheme.colorScheme.onSurface, fontWeight = FontWeight.Bold)
                        Text(if (language == "en") "English" else "हिन्दी", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 11.sp)
                    }
                    Text(text(language, "Change", "बदलें"), color = Blue, fontSize = 12.sp, fontWeight = FontWeight.Bold)
                }
            }
            Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface), shape = RoundedCornerShape(18.dp)) {
                Column(Modifier.fillMaxWidth().padding(17.dp)) {
                    Text(text(language, "Password import", "पासवर्ड इम्पोर्ट"), color = MaterialTheme.colorScheme.onSurface, fontWeight = FontWeight.Bold)
                    Text(text(language, "Import CSV exports from Google Password Manager and other password managers. Review the count before adding entries.", "Google Password Manager और दूसरे password managers की CSV export इम्पोर्ट करें। एंट्री जोड़ने से पहले count देखें।"), color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 12.sp)
                    Spacer(Modifier.height(10.dp))
                    FilledTonalButton(onClick = onImport, modifier = Modifier.fillMaxWidth()) {
                        Icon(Icons.Outlined.Add, contentDescription = null)
                        Spacer(Modifier.width(8.dp))
                        Text(text(language, "Import CSV file", "CSV फ़ाइल इम्पोर्ट करें"))
                    }
                }
            }
            Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface), shape = RoundedCornerShape(18.dp)) {
                Column(Modifier.fillMaxWidth().padding(17.dp)) {
                    Text(text(language, "Backup", "बैकअप"), color = MaterialTheme.colorScheme.onSurface, fontWeight = FontWeight.Bold)
                    Text(text(language, "Encrypted cloud backup is not enabled yet. Keep a separate secure copy of your CSV export.", "Encrypted cloud backup अभी चालू नहीं है। CSV export की अलग सुरक्षित copy रखें।"), color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 12.sp)
                }
            }
            Card(
                colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                shape = RoundedCornerShape(18.dp),
                modifier = Modifier.fillMaxWidth().clickable(onClick = onLegal)
            ) {
                Row(Modifier.fillMaxWidth().padding(17.dp), verticalAlignment = Alignment.CenterVertically) {
                    Icon(Icons.Outlined.Info, tint = Blue, contentDescription = null)
                    Spacer(Modifier.width(12.dp))
                    Column(Modifier.weight(1f)) {
                        Text(text(language, "Legal & license", "कानूनी जानकारी और लाइसेंस"), color = MaterialTheme.colorScheme.onSurface, fontWeight = FontWeight.Bold)
                        Text(text(language, "NewsTally software license and end-user agreement", "NewsTally सॉफ़्टवेयर लाइसेंस और उपयोगकर्ता समझौता"), color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 11.sp)
                    }
                    Icon(Icons.AutoMirrored.Outlined.ArrowForward, tint = MaterialTheme.colorScheme.onSurfaceVariant, contentDescription = null)
                }
            }
            Spacer(Modifier.height(8.dp))
            OutlinedButton(onClick = onLock, modifier = Modifier.fillMaxWidth().height(50.dp)) {
                Icon(Icons.Outlined.Lock, contentDescription = null)
                Spacer(Modifier.width(8.dp))
                Text(text(language, "Lock vault", "वॉल्ट लॉक करें"))
            }
            Text("autheNT · 0.2.0", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 10.sp, modifier = Modifier.align(Alignment.CenterHorizontally))
        }
    }
}

private fun generatePassword(): String {
    val alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789!@#%+-_"
    val random = SecureRandom()
    return buildString { repeat(20) { append(alphabet[random.nextInt(alphabet.length)]) } }
}

private fun text(language: String, english: String, hindi: String): String =
    if (language == "hi") hindi else english
