#!/usr/bin/env python3
"""
NewsTally Android 3.00.49 (versionCode 100):
  1. Full Real Profile Experience + Clickable Account Details & Edit Profile screen:
     - Tap Profile ID card / @username / Edit Profile -> NativeAccountDetailsScreen.
     - Shows ALL user details: Avatar, Full Name, @username (+ Verified badge), Email
       (with live Send Link / Check Status verification), optional Mobile, State, City,
       DOB, Account ID, Connected Providers, Member Since date.
     - Real Save Changes -> syncs to BOTH https://auth-api.newstally.in/v1/account/profile
       AND Firebase UserProfileChangeRequest.displayName!
  2. Dedicated Settings Screen behind gear icon (⚙️) on Profile header:
     - Moves ALL settings cleanly into NativeSettingsScreen:
       Account (Edit ID, Connect/Verify, Reset Password, Sign Out, Delete Account),
       Appearance & Language (Theme, 6 Typography styles, 22 Languages, Data Saver),
       Personalization & Widgets, Notifications & Alerts,
       Security & Privacy (App Lock, autheNT Vault, Privacy/Terms/Corrections),
       Updates & Support (Check Updates, Help, Bug Report, About, Version).
     - Main Profile screen stays super clean, aesthetic, and content-focused.
  3. Hamburger ONLY on main bottom-nav tabs + Real Back Arrow & Back-Stack on ALL sub-pages:
     - Adds LocalSubpageBack CompositionLocal read by BOTH BrandHeader and NativeBrandHeader.
     - 5 bottom-nav primary tabs keep Hamburger (☰); EVERY sub-page automatically shows
       a crisp Back Arrow (←) with a real `tabBackStack` history stack!
     - Bottom nav bar hides cleanly on focused flows (ARTICLE, AUTH, SETTINGS, ACCOUNT_EDIT).
"""
from __future__ import annotations

import pathlib
import sys


ACCOUNT_AND_SETTINGS_KT = r'''package `in`.newstally.app.ui

import android.os.Build
import android.widget.Toast
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.automirrored.filled.Logout
import androidx.compose.material.icons.filled.BugReport
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.ChevronRight
import androidx.compose.material.icons.filled.DataSaverOn
import androidx.compose.material.icons.filled.DeleteForever
import androidx.compose.material.icons.filled.Edit
import androidx.compose.material.icons.filled.Email
import androidx.compose.material.icons.filled.HelpOutline
import androidx.compose.material.icons.filled.Info
import androidx.compose.material.icons.filled.Language
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.Notifications
import androidx.compose.material.icons.filled.NotificationsActive
import androidx.compose.material.icons.filled.Palette
import androidx.compose.material.icons.filled.Person
import androidx.compose.material.icons.filled.Phone
import androidx.compose.material.icons.filled.Policy
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.SystemUpdate
import androidx.compose.material.icons.filled.Tune
import androidx.compose.material.icons.filled.Verified
import androidx.compose.material.icons.filled.Widgets
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.fragment.app.FragmentActivity
import coil3.compose.SubcomposeAsyncImage
import com.google.firebase.auth.FirebaseAuth
import com.google.firebase.auth.FirebaseUser
import com.google.firebase.auth.UserProfileChangeRequest
import `in`.newstally.app.BuildConfig
import `in`.newstally.app.NewsTallyApplication
import `in`.newstally.app.auth.IdentityStatusResult
import `in`.newstally.app.auth.NativeAuthRepository
import `in`.newstally.app.auth.NewsTallyAccountProfile
import `in`.newstally.app.auth.NewsTallyIdentityClient
import `in`.newstally.app.data.NativeDataSaverPrefs
import `in`.newstally.app.language.NewsTallyLanguages
import `in`.newstally.app.notifications.NativePushManager
import `in`.newstally.app.security.NativeBiometricAuth
import `in`.newstally.app.settings.NativeSettingsStore
import `in`.newstally.app.sync.NativeLibrarySync
import `in`.newstally.app.update.NewsTallyUpdate
import `in`.newstally.app.update.NativeAppUpdater
import kotlinx.coroutines.launch
import kotlinx.coroutines.tasks.await
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

@Composable
private fun SubpageBackHeader(title: String, onBack: () -> Unit, trailing: (@Composable () -> Unit)? = null) {
    Surface(color = MaterialTheme.colorScheme.background, shadowElevation = 0.dp) {
        Column(Modifier.fillMaxWidth()) {
            Row(
                Modifier.fillMaxWidth().height(58.dp).padding(horizontal = 6.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                IconButton(onClick = onBack, modifier = Modifier.size(42.dp)) {
                    Icon(
                        Icons.AutoMirrored.Filled.ArrowBack,
                        contentDescription = "Back",
                        tint = MaterialTheme.colorScheme.onSurface,
                        modifier = Modifier.size(22.dp),
                    )
                }
                NTText(
                    title,
                    style = MaterialTheme.typography.titleLarge,
                    fontWeight = FontWeight.ExtraBold,
                    color = MaterialTheme.colorScheme.onSurface,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.padding(start = 4.dp).weight(1f),
                )
                trailing?.invoke()
            }
            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
        }
    }
}

@Composable
internal fun NativeAccountDetailsScreen(
    activity: FragmentActivity,
    onBack: () -> Unit,
    onOpenAuth: (Boolean) -> Unit,
) {
    val context = activity.applicationContext
    val nativeAuth = remember { NativeAuthRepository() }
    val scope = rememberCoroutineScope()
    val auth = remember {
        NewsTallyApplication.initializeAccountServices(context)?.let { FirebaseAuth.getInstance(it) }
    }
    var user by remember { mutableStateOf<FirebaseUser?>(auth?.currentUser) }
    var ntAccount by remember(context) { mutableStateOf<NewsTallyAccountProfile?>(NewsTallyIdentityClient.loadCached(context)) }
    var ntStatus by remember { mutableStateOf<IdentityStatusResult?>(null) }
    var showConnectSheet by remember { mutableStateOf(false) }

    var fullName by remember(ntAccount, user) {
        mutableStateOf(ntAccount?.fullName?.ifBlank { null } ?: user?.displayName.orEmpty())
    }
    var phone by remember(ntAccount, user) {
        mutableStateOf(ntAccount?.phone?.ifBlank { null } ?: user?.phoneNumber.orEmpty())
    }
    var stateField by remember(ntAccount) { mutableStateOf(ntAccount?.state.orEmpty()) }
    var cityField by remember(ntAccount) { mutableStateOf(ntAccount?.city.orEmpty()) }
    var dobField by remember(ntAccount) { mutableStateOf(ntAccount?.dob.orEmpty()) }

    var busy by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf("") }
    var isError by remember { mutableStateOf(false) }

    LaunchedEffect(user?.uid) {
        val fb = user ?: return@LaunchedEffect
        runCatching {
            val token = fb.getIdToken(false).await()?.token
            if (!token.isNullOrBlank()) {
                val st = NewsTallyIdentityClient.fetchStatus(context, token)
                ntStatus = st
                if (st.account != null) {
                    ntAccount = st.account
                    fullName = st.account.fullName.ifBlank { fb.displayName.orEmpty() }
                    phone = st.account.phone.ifBlank { fb.phoneNumber.orEmpty() }
                    stateField = st.account.state
                    cityField = st.account.city
                    dobField = st.account.dob
                }
            }
        }
    }

    if (showConnectSheet && user != null) {
        NewsTallyIdentitySheet(
            activity = activity,
            initialMode = NewsTallyIdentityMode.CONNECT,
            existingUser = user,
            existingAccount = ntAccount,
            onDismiss = { showConnectSheet = false },
            onSuccess = { acc, fb ->
                ntAccount = acc
                if (fb != null) user = fb
                fullName = acc.fullName
                phone = acc.phone
                stateField = acc.state
                cityField = acc.city
                dobField = acc.dob
                ntStatus = IdentityStatusResult(
                    linked = true,
                    needsConnect = !acc.emailVerified,
                    missingFields = if (!acc.emailVerified) listOf("email_verified") else emptyList(),
                    account = acc,
                )
                showConnectSheet = false
                isError = false
                message = "Connected as @${acc.username}!"
            },
        )
    }

    fun saveChanges() {
        val fb = user ?: return
        val cleanName = fullName.trim()
        if (cleanName.length < 2) {
            isError = true
            message = "Enter your full name (at least 2 characters)."
            return
        }
        scope.launch {
            busy = true
            message = ""
            isError = false
            try {
                runCatching {
                    fb.updateProfile(UserProfileChangeRequest.Builder().setDisplayName(cleanName).build()).await()
                    fb.reload().await()
                    user = auth?.currentUser
                }
                if (ntAccount != null) {
                    val token = auth?.currentUser?.getIdToken(true)?.await()?.token
                        ?: error("Could not verify your session.")
                    val updated = NewsTallyIdentityClient.updateProfile(
                        context = context,
                        firebaseIdToken = token,
                        fullName = cleanName,
                        phone = phone,
                        state = stateField,
                        city = cityField,
                        dob = dobField,
                    )
                    ntAccount = updated
                    message = "Profile saved & synced!"
                } else {
                    message = "Name updated! Connect NewsTally ID to save @username, mobile & city."
                }
                isError = false
            } catch (e: Exception) {
                isError = true
                message = e.message ?: "Could not save profile changes."
            } finally {
                busy = false
            }
        }
    }

    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background).imePadding()) {
        SubpageBackHeader(title = "Account & Edit Profile", onBack = onBack)
        if (user == null) {
            Column(
                Modifier.fillMaxSize().padding(24.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp, Alignment.CenterVertically),
                horizontalAlignment = Alignment.CenterHorizontally,
            ) {
                NTText("Sign in to view and edit your NewsTally profile.", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                Button(onClick = { onOpenAuth(false) }, shape = CircleShape) { NTText("Sign in / Create account") }
            }
        } else {
            val fb = user!!
            val photoUrl = fb.photoUrl?.toString().orEmpty()
            val initials = (fullName.ifBlank { fb.email ?: "N" }).firstOrNull()?.uppercaseChar()?.toString() ?: "N"
            val emailVerified = fb.isEmailVerified || ntAccount?.emailVerified == true
            val memberSince = remember(fb.metadata?.creationTimestamp) {
                val ts = fb.metadata?.creationTimestamp ?: 0L
                if (ts > 0L) SimpleDateFormat("dd MMM yyyy", Locale.getDefault()).format(Date(ts)) else ""
            }
            val providers = remember(ntAccount, fb) {
                buildSet {
                    ntAccount?.providers?.forEach { add(it) }
                    fb.providerData.forEach {
                        when (it.providerId) {
                            "google.com" -> add("Google")
                            "password" -> add("Email")
                            "phone" -> add("Phone")
                        }
                    }
                    if (ntAccount != null) add("NewsTally")
                }.map { it.replaceFirstChar { c -> c.uppercase() } }
            }

            LazyColumn(
                modifier = Modifier.fillMaxSize(),
                contentPadding = PaddingValues(16.dp),
                verticalArrangement = Arrangement.spacedBy(14.dp),
            ) {
                item {
                    // Identity Hero Card
                    Card(
                        modifier = Modifier.fillMaxWidth(),
                        shape = RoundedCornerShape(20.dp),
                        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
                    ) {
                        Column(
                            Modifier.fillMaxWidth().padding(18.dp),
                            horizontalAlignment = Alignment.CenterHorizontally,
                            verticalArrangement = Arrangement.spacedBy(6.dp),
                        ) {
                            Box(
                                Modifier.size(78.dp).clip(CircleShape).background(MaterialTheme.colorScheme.primaryContainer),
                                contentAlignment = Alignment.Center,
                            ) {
                                if (photoUrl.isNotBlank()) {
                                    SubcomposeAsyncImage(model = photoUrl, contentDescription = "Avatar", modifier = Modifier.fillMaxSize().clip(CircleShape), contentScale = ContentScale.Crop)
                                } else {
                                    NTText(initials, translate = false, fontSize = 28.sp, fontWeight = FontWeight.ExtraBold, color = MaterialTheme.colorScheme.primary)
                                }
                            }
                            NTText(fullName.ifBlank { "NewsTally Reader" }, translate = false, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.ExtraBold)
                            if (ntAccount != null) {
                                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                                    NTText("@${ntAccount!!.username}", translate = false, color = MaterialTheme.colorScheme.primary, fontWeight = FontWeight.Bold, fontSize = 14.sp)
                                    if (ntAccount!!.verifiedBadge) {
                                        Icon(Icons.Default.Verified, contentDescription = "Verified", tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(16.dp))
                                    }
                                }
                            } else {
                                TextButton(onClick = { showConnectSheet = true }) {
                                    NTText("Claim your unique @username →", fontWeight = FontWeight.Bold, fontSize = 12.sp)
                                }
                            }
                            NTText(fb.email.orEmpty(), translate = false, fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            if (memberSince.isNotBlank()) {
                                NTText("Member since $memberSince", translate = false, fontSize = 11.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                        }
                    }
                }

                if (message.isNotBlank()) {
                    item {
                        Surface(
                            shape = RoundedCornerShape(14.dp),
                            color = if (isError) MaterialTheme.colorScheme.error.copy(alpha = 0.12f) else Color(0xFF16A34A).copy(alpha = 0.12f),
                            border = BorderStroke(1.dp, if (isError) MaterialTheme.colorScheme.error.copy(alpha = 0.4f) else Color(0xFF16A34A).copy(alpha = 0.4f)),
                        ) {
                            NTText(
                                message,
                                translate = false,
                                fontSize = 12.sp,
                                color = if (isError) MaterialTheme.colorScheme.error else Color(0xFF16A34A),
                                modifier = Modifier.fillMaxWidth().padding(12.dp),
                            )
                        }
                    }
                }

                item {
                    // Verification Status Card
                    Card(
                        modifier = Modifier.fillMaxWidth(),
                        shape = RoundedCornerShape(18.dp),
                        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
                    ) {
                        Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                            NTText("Account Details", fontWeight = FontWeight.ExtraBold, fontSize = 13.sp)
                            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                                Icon(Icons.Default.Email, contentDescription = null, modifier = Modifier.size(18.dp), tint = if (emailVerified) Color(0xFF16A34A) else MaterialTheme.colorScheme.primary)
                                Spacer(Modifier.width(10.dp))
                                Column(Modifier.weight(1f)) {
                                    NTText("Email Verification", fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
                                    NTText(if (emailVerified) "Verified" else "Pending verification", fontSize = 11.sp, color = if (emailVerified) Color(0xFF16A34A) else MaterialTheme.colorScheme.onSurfaceVariant)
                                }
                                if (emailVerified) {
                                    Icon(Icons.Default.CheckCircle, contentDescription = null, tint = Color(0xFF16A34A), modifier = Modifier.size(19.dp))
                                } else {
                                    Row {
                                        TextButton(enabled = !busy, onClick = {
                                            scope.launch {
                                                busy = true
                                                runCatching { nativeAuth.sendEmailVerification() }
                                                    .onSuccess { isError = false; message = "Verification email sent. Check your inbox." }
                                                    .onFailure { isError = true; message = it.message ?: "Failed to send email." }
                                                busy = false
                                            }
                                        }) { NTText("Send", fontSize = 12.sp, fontWeight = FontWeight.Bold) }
                                        IconButton(enabled = !busy, onClick = {
                                            scope.launch {
                                                busy = true
                                                runCatching {
                                                    val fresh = nativeAuth.reloadCurrentUser()
                                                    user = fresh
                                                    val tok = fresh?.getIdToken(true)?.await()?.token
                                                    if (!tok.isNullOrBlank() && ntAccount != null) {
                                                        ntAccount = NewsTallyIdentityClient.verifySync(context, tok)
                                                    }
                                                }
                                                busy = false
                                                isError = false
                                                message = if (user?.isEmailVerified == true) "Email verified!" else "Still waiting for email click."
                                            }
                                        }, modifier = Modifier.size(34.dp)) { Icon(Icons.Default.Refresh, contentDescription = "Refresh", modifier = Modifier.size(18.dp)) }
                                    }
                                }
                            }
                            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.5f))
                            AccountInfoRow("Account ID", ntAccount?.id?.ifBlank { fb.uid.take(16) } ?: fb.uid.take(16))
                            AccountInfoRow("Connected Sign-In", providers.joinToString(" · "))
                            if (ntAccount != null && ntStatus?.needsConnect == false) {
                                AccountInfoRow("NewsTally ID Status", "Active & Verified ✓")
                            }
                        }
                    }
                }

                item {
                    // Edit Profile Form Card
                    Card(
                        modifier = Modifier.fillMaxWidth(),
                        shape = RoundedCornerShape(18.dp),
                        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
                    ) {
                        Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                Icon(Icons.Default.Edit, contentDescription = null, modifier = Modifier.size(17.dp), tint = MaterialTheme.colorScheme.primary)
                                NTText("Edit Profile", fontWeight = FontWeight.ExtraBold, fontSize = 14.sp)
                            }
                            OutlinedTextField(
                                value = fullName,
                                onValueChange = { fullName = it },
                                label = { NTText("Full Name") },
                                leadingIcon = { Icon(Icons.Default.Person, contentDescription = null) },
                                keyboardOptions = KeyboardOptions(capitalization = KeyboardCapitalization.Words),
                                singleLine = true,
                                modifier = Modifier.fillMaxWidth(),
                                shape = RoundedCornerShape(14.dp),
                            )
                            OutlinedTextField(
                                value = phone,
                                onValueChange = { phone = it },
                                label = { NTText("Mobile Number (optional)") },
                                leadingIcon = { Icon(Icons.Default.Phone, contentDescription = null) },
                                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Phone),
                                singleLine = true,
                                modifier = Modifier.fillMaxWidth(),
                                shape = RoundedCornerShape(14.dp),
                            )
                            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                OutlinedTextField(
                                    value = stateField,
                                    onValueChange = { stateField = it },
                                    label = { NTText("State") },
                                    singleLine = true,
                                    modifier = Modifier.weight(1f),
                                    shape = RoundedCornerShape(14.dp),
                                )
                                OutlinedTextField(
                                    value = cityField,
                                    onValueChange = { cityField = it },
                                    label = { NTText("City") },
                                    singleLine = true,
                                    modifier = Modifier.weight(1f),
                                    shape = RoundedCornerShape(14.dp),
                                )
                            }
                            OutlinedTextField(
                                value = dobField,
                                onValueChange = { dobField = it.take(10) },
                                label = { NTText("Date of Birth (YYYY-MM-DD)") },
                                singleLine = true,
                                modifier = Modifier.fillMaxWidth(),
                                shape = RoundedCornerShape(14.dp),
                            )
                            Button(
                                enabled = !busy,
                                onClick = { saveChanges() },
                                modifier = Modifier.fillMaxWidth().height(48.dp),
                                shape = CircleShape,
                            ) {
                                if (busy) CircularProgressIndicator(Modifier.size(18.dp), strokeWidth = 2.dp, color = MaterialTheme.colorScheme.onPrimary)
                                else NTText("Save Changes", fontWeight = FontWeight.Bold)
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun AccountInfoRow(label: String, value: String) {
    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        NTText(label, fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant, modifier = Modifier.weight(1f))
        NTText(value, translate = false, fontSize = 12.sp, fontWeight = FontWeight.SemiBold, maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
}

@Composable
internal fun NativeSettingsScreen(
    activity: FragmentActivity,
    languagePreference: String,
    themeMode: String,
    onBack: () -> Unit,
    onLanguageChange: (String) -> Unit,
    onThemeModeChange: (String) -> Unit,
    onAppLockChange: (Boolean) -> Unit,
    onOpenAuth: (Boolean) -> Unit,
    onOpenDestination: (String) -> Unit,
    onOpenWebPage: (String) -> Unit,
) {
    val context = activity.applicationContext
    val nativeAuth = remember { NativeAuthRepository() }
    val updater = remember { NativeAppUpdater(context) }
    val scope = rememberCoroutineScope()
    val auth = remember {
        NewsTallyApplication.initializeAccountServices(context)?.let { FirebaseAuth.getInstance(it) }
    }
    var user by remember { mutableStateOf<FirebaseUser?>(auth?.currentUser) }
    var ntAccount by remember(context) { mutableStateOf<NewsTallyAccountProfile?>(NewsTallyIdentityClient.loadCached(context)) }
    var lockEnabled by remember { mutableStateOf(false) }
    var languagePickerOpen by remember { mutableStateOf(false) }
    var deleteDialogOpen by remember { mutableStateOf(false) }
    var showConnectSheet by remember { mutableStateOf(false) }
    var availableUpdate by remember { mutableStateOf<NewsTallyUpdate?>(null) }
    var busy by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf("") }
    var isError by remember { mutableStateOf(false) }
    val dataSaverMode by NativeDataSaverPrefs.modeFlow.collectAsState()

    LaunchedEffect(Unit) {
        lockEnabled = runCatching { NativeSettingsStore.appLockEnabled(context) }.getOrDefault(false)
        NativeDataSaverPrefs.mode(context)
    }

    if (languagePickerOpen) {
        NativeLanguagePickerDialog(
            selectedLanguageTag = languagePreference,
            onLanguageSelected = { pref ->
                onLanguageChange(pref)
                languagePickerOpen = false
            },
            onDismiss = { languagePickerOpen = false },
        )
    }

    if (showConnectSheet && user != null) {
        NewsTallyIdentitySheet(
            activity = activity,
            initialMode = NewsTallyIdentityMode.CONNECT,
            existingUser = user,
            existingAccount = ntAccount,
            onDismiss = { showConnectSheet = false },
            onSuccess = { acc, fb ->
                ntAccount = acc
                if (fb != null) user = fb
                showConnectSheet = false
                isError = false
                message = "Connected as @${acc.username}!"
            },
        )
    }

    if (deleteDialogOpen) {
        AlertDialog(
            onDismissRequest = { if (!busy) deleteDialogOpen = false },
            title = { NTText("Delete account & data?", fontWeight = FontWeight.Bold) },
            text = { NTText("This permanently deletes your NewsTally account, @username, saved stories, and synced preferences. This cannot be undone.") },
            confirmButton = {
                Button(
                    enabled = !busy,
                    colors = ButtonDefaults.buttonColors(containerColor = MaterialTheme.colorScheme.error),
                    onClick = {
                        scope.launch {
                            busy = true
                            try {
                                val uid = user?.uid
                                if (!uid.isNullOrBlank()) {
                                    NativePushManager.unregister(context, uid)
                                    NativeLibrarySync.stop()
                                    NativeLibrarySync.deleteUserDocument(uid)
                                }
                                runCatching {
                                    val tok = user?.getIdToken(false)?.await()?.token
                                    if (!tok.isNullOrBlank()) NewsTallyIdentityClient.deleteAccount(context, tok)
                                }
                                nativeAuth.deleteAccount()
                                NativeSettingsStore.clearAccountData(context)
                                user = null
                                ntAccount = null
                                deleteDialogOpen = false
                                isError = false
                                message = "Your account and data have been permanently deleted."
                            } catch (e: Exception) {
                                deleteDialogOpen = false
                                isError = true
                                message = e.message ?: "Could not delete account."
                            } finally {
                                busy = false
                            }
                        }
                    },
                ) { NTText("Delete permanently") }
            },
            dismissButton = { TextButton(enabled = !busy, onClick = { deleteDialogOpen = false }) { NTText("Cancel") } },
        )
    }

    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        SubpageBackHeader(title = "Settings", onBack = onBack)
        LazyColumn(
            modifier = Modifier.fillMaxSize(),
            contentPadding = PaddingValues(16.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp),
        ) {
            if (message.isNotBlank()) {
                item {
                    Surface(
                        shape = RoundedCornerShape(14.dp),
                        color = if (isError) MaterialTheme.colorScheme.error.copy(alpha = 0.12f) else MaterialTheme.colorScheme.primaryContainer,
                    ) {
                        NTText(
                            message,
                            translate = false,
                            modifier = Modifier.fillMaxWidth().padding(12.dp),
                            color = if (isError) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.onSurface,
                            fontSize = 12.sp,
                        )
                    }
                }
            }

            item {
                SettingsGroupCard("Account") {
                    if (user != null) {
                        SettingsActionRow(Icons.Default.Edit, "Edit Profile & NewsTally ID", ntAccount?.username?.let { "@$it" } ?: "Name, email, mobile & city") {
                            onOpenDestination("account-edit")
                        }
                        SettingsDivider()
                        if (ntAccount == null || ntAccount?.emailVerified == false) {
                            SettingsActionRow(Icons.Default.Verified, "Connect / Verify NewsTally ID", "Claim @username & verify email") {
                                showConnectSheet = true
                            }
                            SettingsDivider()
                        }
                        SettingsActionRow(Icons.Default.Lock, "Reset Password", "Send password reset email") {
                            val em = user?.email.orEmpty()
                            if (em.isNotBlank()) {
                                scope.launch {
                                    runCatching { nativeAuth.sendPasswordReset(em) }
                                        .onSuccess { isError = false; message = "Password reset link sent to $em." }
                                        .onFailure { isError = true; message = it.message ?: "Failed to send reset link." }
                                }
                            }
                        }
                        SettingsDivider()
                        SettingsActionRow(Icons.AutoMirrored.Filled.Logout, "Sign Out", user?.email.orEmpty()) {
                            user?.uid?.let { NativePushManager.unregister(context, it) }
                            NewsTallyIdentityClient.clearLocal(context)
                            ntAccount = null
                            nativeAuth.signOut()
                            NativeLibrarySync.stop()
                            user = null
                            isError = false
                            message = "Signed out."
                        }
                        SettingsDivider()
                        SettingsActionRow(Icons.Default.DeleteForever, "Delete Account & Data", "Permanent removal", tint = MaterialTheme.colorScheme.error) {
                            deleteDialogOpen = true
                        }
                    } else {
                        SettingsActionRow(Icons.Default.Person, "Sign in / Create NewsTally Account", "Sync bookmarks, @username & preferences") {
                            onOpenAuth(false)
                        }
                    }
                }
            }

            item {
                SettingsGroupCard("Appearance & Language") {
                    SettingsActionRow(Icons.Default.Palette, "App Appearance & Typography", "Theme ($themeMode) · 6 font styles") {
                        onOpenDestination("appearance")
                    }
                    SettingsDivider()
                    val langLabel = if (languagePreference == "auto") "System Default" else NewsTallyLanguages.label(languagePreference)
                    SettingsActionRow(Icons.Default.Language, "App Language (22 Languages)", langLabel) {
                        languagePickerOpen = true
                    }
                    SettingsDivider()
                    Row(
                        Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 11.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(12.dp),
                    ) {
                        Icon(Icons.Default.DataSaverOn, contentDescription = null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(21.dp))
                        Column(Modifier.weight(1f)) {
                            NTText("Data Saver", fontWeight = FontWeight.SemiBold, fontSize = 14.sp)
                            NTText("Current: ${dataSaverMode.uppercase()}", translate = false, fontSize = 11.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                        Switch(
                            checked = dataSaverMode == "on",
                            onCheckedChange = { enabled ->
                                NativeDataSaverPrefs.setMode(context, if (enabled) "on" else "off")
                            },
                        )
                    }
                }
            }

            item {
                SettingsGroupCard("Personalization & Alerts") {
                    SettingsActionRow(Icons.Default.Tune, "Followed Topics", "Customize your For You feed") {
                        onOpenDestination("topics")
                    }
                    SettingsDivider()
                    SettingsActionRow(Icons.Default.Widgets, "Home-screen Widgets", "Search & Feed widget defaults") {
                        onOpenDestination("widgets")
                    }
                    SettingsDivider()
                    SettingsActionRow(Icons.Default.NotificationsActive, "News Alerts", "Breaking alerts & state updates") {
                        onOpenDestination("alerts")
                    }
                    SettingsDivider()
                    SettingsActionRow(Icons.Default.Notifications, "Notifications Inbox", "View recent NewsTally updates") {
                        onOpenDestination("notifications")
                    }
                }
            }

            item {
                SettingsGroupCard("Security & Privacy") {
                    Row(
                        Modifier.fillMaxWidth().clickable {
                            NativeBiometricAuth.authenticate(
                                activity,
                                onSuccess = {
                                    scope.launch {
                                        NativeSettingsStore.setAppLockEnabled(context, !lockEnabled)
                                        lockEnabled = !lockEnabled
                                        onAppLockChange(lockEnabled)
                                        isError = false
                                        message = if (lockEnabled) "App Lock enabled." else "App Lock disabled."
                                    }
                                },
                                onFailure = { isError = true; message = it },
                            )
                        }.padding(horizontal = 14.dp, vertical = 11.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(12.dp),
                    ) {
                        Icon(Icons.Default.Lock, contentDescription = null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(21.dp))
                        Column(Modifier.weight(1f)) {
                            NTText("Fingerprint / Screen App Lock", fontWeight = FontWeight.SemiBold, fontSize = 14.sp)
                            NTText("Protect NewsTally on this device", fontSize = 11.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                        Switch(checked = lockEnabled, onCheckedChange = null)
                    }
                    SettingsDivider()
                    SettingsActionRow(Icons.Default.Policy, "Privacy Policy", "newstally.in/privacy") { onOpenWebPage("https://newstally.in/privacy") }
                    SettingsDivider()
                    SettingsActionRow(Icons.Default.Policy, "Terms & Conditions", "newstally.in/terms") { onOpenWebPage("https://newstally.in/terms") }
                    SettingsDivider()
                    SettingsActionRow(Icons.Default.Policy, "Corrections Policy", "newstally.in/corrections") { onOpenWebPage("https://newstally.in/corrections") }
                }
            }

            item {
                SettingsGroupCard("Updates & Support") {
                    SettingsActionRow(Icons.Default.SystemUpdate, "Check for Updates", "Current: v${BuildConfig.VERSION_NAME}") {
                        scope.launch {
                            busy = true
                            try {
                                availableUpdate = updater.check()
                                isError = false
                                message = if (availableUpdate != null) "NewsTally ${availableUpdate?.version} is available!" else "You're on the latest version."
                            } catch (e: Exception) {
                                isError = true
                                message = e.message ?: "Update check failed."
                            } finally { busy = false }
                        }
                    }
                    availableUpdate?.let { upd ->
                        SettingsDivider()
                        SettingsActionRow(Icons.Default.SystemUpdate, "Download NewsTally ${upd.version}", "Official release APK") {
                            scope.launch { runCatching { updater.downloadAndInstall(upd) } }
                        }
                    }
                    SettingsDivider()
                    SettingsActionRow(Icons.Default.HelpOutline, "Help Centre", "FAQs & reader support") { onOpenDestination("help") }
                    SettingsDivider()
                    SettingsActionRow(Icons.Default.BugReport, "Report a Bug", "Send feedback to our team") { onOpenDestination("bug") }
                    SettingsDivider()
                    SettingsActionRow(Icons.Default.Info, "About NewsTally", "Newsroom & mission") { onOpenDestination("about") }
                }
            }

            item {
                NTText(
                    "NewsTally v${BuildConfig.VERSION_NAME} · Independent News · India",
                    translate = false,
                    fontSize = 11.sp,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    modifier = Modifier.fillMaxWidth().padding(bottom = 18.dp),
                )
            }
        }
    }
}

@Composable
private fun SettingsGroupCard(title: String, content: @Composable () -> Unit) {
    Column(verticalArrangement = Arrangement.spacedBy(7.dp)) {
        NTText(
            title.uppercase(),
            modifier = Modifier.padding(start = 4.dp),
            fontSize = 11.sp,
            letterSpacing = 0.6.sp,
            fontWeight = FontWeight.ExtraBold,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
        Card(
            modifier = Modifier.fillMaxWidth(),
            shape = RoundedCornerShape(18.dp),
            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
            border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.75f)),
            elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
        ) {
            Column(Modifier.fillMaxWidth()) { content() }
        }
    }
}

@Composable
private fun SettingsActionRow(
    icon: ImageVector,
    title: String,
    subtitle: String = "",
    tint: Color = MaterialTheme.colorScheme.primary,
    onClick: () -> Unit,
) {
    Row(
        Modifier.fillMaxWidth().clickable(onClick = onClick).padding(horizontal = 14.dp, vertical = 12.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Icon(icon, contentDescription = null, tint = tint, modifier = Modifier.size(21.dp))
        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(1.dp)) {
            NTText(title, fontWeight = FontWeight.SemiBold, fontSize = 14.sp, color = if (tint == MaterialTheme.colorScheme.error) tint else MaterialTheme.colorScheme.onSurface)
            if (subtitle.isNotBlank()) {
                NTText(subtitle, translate = false, fontSize = 11.sp, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 1, overflow = TextOverflow.Ellipsis)
            }
        }
        Icon(Icons.Default.ChevronRight, contentDescription = null, tint = MaterialTheme.colorScheme.onSurfaceVariant.copy(alpha = 0.7f), modifier = Modifier.size(18.dp))
    }
}

@Composable
private fun SettingsDivider() {
    HorizontalDivider(modifier = Modifier.padding(start = 47.dp), color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.5f))
}
'''


def replace_once(path: pathlib.Path, old: str, new: str, label: str) -> None:
    src = path.read_text(encoding="utf-8")
    if new in src and old not in src:
        print(f"[v49] skip (already patched): {label}")
        return
    c = src.count(old)
    if c != 1:
        raise RuntimeError(f"[v49] {label}: expected 1 anchor in {path.name}, found {c}")
    path.write_text(src.replace(old, new, 1), encoding="utf-8")
    print(f"[v49] patched: {label}")


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: apply_android_v49.py <newstallyv1_dir>", file=sys.stderr)
        return 2
    root = pathlib.Path(sys.argv[1]).resolve()
    java = root / "native-android/app/src/main/java/in/newstally/app"

    # 1) Add updateProfile() to NewsTallyIdentityClient.kt
    client = java / "auth/NewsTallyIdentityClient.kt"
    replace_once(
        client,
        """    suspend fun deleteAccount(context: Context, firebaseIdToken: String) = withContext(Dispatchers.IO) {""",
        """    suspend fun updateProfile(
        context: Context,
        firebaseIdToken: String,
        fullName: String,
        phone: String = "",
        state: String = "",
        city: String = "",
        dob: String = "",
    ): NewsTallyAccountProfile = withContext(Dispatchers.IO) {
        val payload = JSONObject()
            .put("fullName", fullName.trim())
            .put("phone", phone.trim())
            .put("state", state.trim())
            .put("city", city.trim())
            .put("dob", dob.trim())
            .toString()
        val req = Request.Builder()
            .url("$BASE_URL/v1/account/profile")
            .addHeader("Authorization", "Bearer $firebaseIdToken")
            .addHeader("X-NT-Client", "android")
            .post(payload.toRequestBody(JSON_TYPE))
            .build()
        http.newCall(req).execute().use { res ->
            val json = JSONObject(res.body?.string().orEmpty().ifBlank { "{}" })
            if (!res.isSuccessful) error(json.optString("error", "Could not update profile."))
            val account = parseAccount(json.getJSONObject("account"))
            saveSession(context, null, account)
            val missing = if (!account.emailVerified) listOf("email_verified") else emptyList()
            _status.value = IdentityStatusResult(
                linked = true,
                needsConnect = missing.isNotEmpty(),
                missingFields = missing,
                account = account,
            )
            account
        }
    }

    suspend fun deleteAccount(context: Context, firebaseIdToken: String) = withContext(Dispatchers.IO) {""",
        "NewsTallyIdentityClient add updateProfile()",
    )

    # 2) Create NativeAccountAndSettingsScreens.kt
    (java / "ui/NativeAccountAndSettingsScreens.kt").write_text(ACCOUNT_AND_SETTINGS_KT, encoding="utf-8")
    print("[v49] created ui/NativeAccountAndSettingsScreens.kt")

    # 3) Clean up NativeProfileHub.kt (keep retired Security block so build-android.yml strips it cleanly; move Preferences & Support into SettingsScreen!)
    hub = java / "ui/NativeProfileHub.kt"
    replace_once(
        hub,
        """                ProfileHubLink("Followed Topics", "Personalize your For You & Home feed", icon = Icons.Default.Tune, accent = Color(0xFF0F766E), destination = "topics"),""",
        """                ProfileHubLink("Followed Topics", "Personalize your For You & Home feed", icon = Icons.Default.Tune, accent = Color(0xFF0F766E), destination = "topics"),
                ProfileHubLink("Edit Profile & ID", "View or edit your NewsTally account details", icon = Icons.Default.Star, accent = Color(0xFF1769E0), destination = "account-edit"),""",
        "NativeProfileHub add Edit Profile shortcut",
    )
    replace_once(
        hub,
        """        ProfileHubGroup(
            title = "Preferences & Support",
            links = listOf(
                ProfileHubLink("App Appearance & Typography", "Theme, 6 font styles (Sharp Grotesk default), icons & density", icon = Icons.Default.Tune, accent = Color(0xFF1769E0), destination = "appearance"),
                ProfileHubLink("Home-screen Widgets", "Search & scrollable Feed widget defaults", icon = Icons.Default.Widgets, accent = Color(0xFF1769E0), destination = "widgets"),
                ProfileHubLink("News Alerts", "Breaking alerts & topic notifications", icon = Icons.Default.NotificationsActive, accent = Color(0xFFDC2626), destination = "alerts"),
                ProfileHubLink("Notifications Inbox", "All recent NewsTally updates", icon = Icons.Default.Notifications, accent = Color(0xFF6B4C8C), destination = "notifications"),
                ProfileHubLink("Help Centre", "FAQs, tips & reader support", icon = Icons.Default.HelpOutline, accent = Color(0xFF475569), destination = "help"),
                ProfileHubLink("Report a Bug", "Send feedback directly to our team", icon = Icons.Default.BugReport, accent = Color(0xFFB91C1C), destination = "bug"),
                ProfileHubLink("About NewsTally", "Newsroom, mission & privacy", icon = Icons.Default.Info, accent = Color(0xFF1769E0), destination = "about"),
            ),
            onOpen = onOpen,
        )""",
        """        // All Settings, Appearance, Widgets, Alerts & Support live cleanly under Profile -> Settings (gear icon)!""",
        "NativeProfileHub move Preferences & Support under Settings screen",
    )

    # 4) Update NativeBrandHeader in NativeDiscoveryScreens.kt to auto-render Back Arrow on sub-pages!
    disc = java / "ui/NativeDiscoveryScreens.kt"
    replace_once(
        disc,
        """import androidx.compose.material.icons.filled.Menu""",
        """import androidx.compose.material.icons.filled.Menu
import androidx.compose.material.icons.automirrored.filled.ArrowBack""",
        "NativeDiscoveryScreens import AutoMirrored ArrowBack",
    )
    replace_once(
        disc,
        """@Composable
fun NativeBrandHeader(title: String? = null) {
    val openDrawer = LocalOpenNavigationDrawer.current
    Surface(color = MaterialTheme.colorScheme.background, shadowElevation = 0.dp) {
        Column(Modifier.fillMaxWidth()) {
            Row(Modifier.fillMaxWidth().height(58.dp).padding(horizontal = 8.dp), verticalAlignment = Alignment.CenterVertically) {
                IconButton(onClick = openDrawer, modifier = Modifier.size(40.dp)) {
                    Icon(Icons.Default.Menu, contentDescription = "Open navigation menu", modifier = Modifier.size(22.dp), tint = MaterialTheme.colorScheme.onSurface)
                }""",
        """@Composable
fun NativeBrandHeader(title: String? = null) {
    val openDrawer = LocalOpenNavigationDrawer.current
    val onBack = LocalSubpageBack.current
    Surface(color = MaterialTheme.colorScheme.background, shadowElevation = 0.dp) {
        Column(Modifier.fillMaxWidth()) {
            Row(Modifier.fillMaxWidth().height(58.dp).padding(horizontal = 8.dp), verticalAlignment = Alignment.CenterVertically) {
                if (onBack != null) {
                    IconButton(onClick = onBack, modifier = Modifier.size(40.dp)) {
                        Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Back", modifier = Modifier.size(22.dp), tint = MaterialTheme.colorScheme.onSurface)
                    }
                } else {
                    IconButton(onClick = openDrawer, modifier = Modifier.size(40.dp)) {
                        Icon(Icons.Default.Menu, contentDescription = "Open navigation menu", modifier = Modifier.size(22.dp), tint = MaterialTheme.colorScheme.onSurface)
                    }
                }""",
        "NativeBrandHeader show Back arrow on sub-pages, Hamburger only on bottom-nav tabs",
    )

    # 5) Update NewsTallyApp.kt: LocalSubpageBack, AppTab.SETTINGS + AppTab.ACCOUNT_EDIT,
    #    real tabBackStack, BrandHeader auto Back arrow, Profile gear icon & clickable ID card,
    #    clean Profile screen!
    app_kt = java / "ui/NewsTallyApp.kt"
    replace_once(
        app_kt,
        """import androidx.compose.material.icons.filled.Menu""",
        """import androidx.compose.material.icons.filled.Menu
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material.icons.automirrored.filled.ArrowBack""",
        "NewsTallyApp import Settings and AutoMirrored ArrowBack",
    )
    replace_once(
        app_kt,
        """val LocalOpenNavigationDrawer = staticCompositionLocalOf<() -> Unit> { {} }

private enum class AppTab { HOME, LIVE, SEARCH, SHORTS, VIDEOS, WEATHER, EDUCATION, INDIA, ALERTS, INFO, HELP, ABOUT, BUG_REPORT, WEB_PAGE, COLLECTIONS, LIBRARY, TOPICS, WIDGETS, ASK, NOTIFICATIONS, PROFILE, AUTHENT, DAYBOOK, ARTICLE, AUTH, APPEARANCE }""",
        """val LocalOpenNavigationDrawer = staticCompositionLocalOf<() -> Unit> { {} }
val LocalSubpageBack = staticCompositionLocalOf<(() -> Unit)?> { null }

private enum class AppTab { HOME, LIVE, SEARCH, SHORTS, VIDEOS, WEATHER, EDUCATION, INDIA, ALERTS, INFO, HELP, ABOUT, BUG_REPORT, WEB_PAGE, COLLECTIONS, LIBRARY, TOPICS, WIDGETS, ASK, NOTIFICATIONS, PROFILE, AUTHENT, DAYBOOK, ARTICLE, AUTH, APPEARANCE, SETTINGS, ACCOUNT_EDIT }""",
        "NewsTallyApp add LocalSubpageBack and SETTINGS/ACCOUNT_EDIT AppTabs",
    )
    replace_once(
        app_kt,
        """    var tab by remember { mutableStateOf(AppTab.HOME) }""",
        """    var tab by remember { mutableStateOf(AppTab.HOME) }
    var tabBackStack by remember { mutableStateOf(emptyList<AppTab>()) }""",
        "NewsTallyShell add tabBackStack",
    )
    replace_once(
        app_kt,
        """    fun navigateTo(destination: AppTab) {
        tab = destination
        val idx = primaryTabs.indexOf(destination)
        scope.launch {
            if (idx >= 0 && pagerState.currentPage != idx) {
                pagerState.scrollToPage(idx)
            }
            drawerState.close()
        }
    }

    fun switchPrimary(destination: AppTab, onRetap: () -> Unit) {
        if (tab == destination) {
            onRetap()
        } else {
            tab = destination
            val idx = primaryTabs.indexOf(destination)
            if (idx >= 0 && pagerState.currentPage != idx) {
                scope.launch { pagerState.scrollToPage(idx) }
            }
        }
    }

    val isProfileSubpage = tab == AppTab.NOTIFICATIONS || tab == AppTab.DAYBOOK ||
        tab == AppTab.COLLECTIONS || tab == AppTab.LIBRARY || tab == AppTab.ASK ||
        tab == AppTab.TOPICS || tab == AppTab.WIDGETS || tab == AppTab.VIDEOS ||
        tab == AppTab.WEATHER || tab == AppTab.EDUCATION || tab == AppTab.INDIA ||
        tab == AppTab.ALERTS || tab == AppTab.INFO || tab == AppTab.HELP || tab == AppTab.ABOUT || tab == AppTab.BUG_REPORT || tab == AppTab.WEB_PAGE || tab == AppTab.AUTH || tab == AppTab.AUTHENT || tab == AppTab.APPEARANCE

    BackHandler(enabled = drawerOpenOrOpening || tab == AppTab.ARTICLE || isProfileSubpage) {
        when {
            drawerOpenOrOpening -> scope.launch { drawerState.close() }
            tab == AppTab.ARTICLE -> {
                tab = articleOrigin
                selectedArticle = null
            }
            else -> {
                tab = if (tab == AppTab.WEB_PAGE) webPageOrigin else AppTab.PROFILE
            }
        }
    }""",
        """    fun pushTab(destination: AppTab) {
        if (destination == tab) return
        if (destination in primaryTabs) {
            tabBackStack = emptyList()
        } else {
            tabBackStack = (tabBackStack + tab).takeLast(20)
        }
        tab = destination
    }

    fun popBack() {
        val prev = tabBackStack.lastOrNull()
        if (prev != null) {
            tabBackStack = tabBackStack.dropLast(1)
            tab = prev
        } else if (tab == AppTab.ARTICLE) {
            tab = articleOrigin
            selectedArticle = null
        } else if (tab == AppTab.WEB_PAGE) {
            tab = webPageOrigin
        } else {
            tab = AppTab.PROFILE
        }
    }

    fun navigateTo(destination: AppTab) {
        pushTab(destination)
        val idx = primaryTabs.indexOf(destination)
        scope.launch {
            if (idx >= 0 && pagerState.currentPage != idx) {
                pagerState.scrollToPage(idx)
            }
            drawerState.close()
        }
    }

    fun switchPrimary(destination: AppTab, onRetap: () -> Unit) {
        if (tab == destination) {
            onRetap()
        } else {
            tabBackStack = emptyList()
            tab = destination
            val idx = primaryTabs.indexOf(destination)
            if (idx >= 0 && pagerState.currentPage != idx) {
                scope.launch { pagerState.scrollToPage(idx) }
            }
        }
    }

    val isSubpage = tab !in primaryTabs

    BackHandler(enabled = drawerOpenOrOpening || isSubpage) {
        if (drawerOpenOrOpening) {
            scope.launch { drawerState.close() }
        } else {
            if (tab == AppTab.ARTICLE) selectedArticle = null
            popBack()
        }
    }""",
        "NewsTallyShell real pushTab/popBack back stack & unified BackHandler",
    )
    replace_once(
        app_kt,
        """        CompositionLocalProvider(
            LocalOpenNavigationDrawer provides { scope.launch { drawerState.open() } },
        ) {""",
        """        val subpageBackHandler: (() -> Unit)? = if (tab !in primaryTabs) ({ popBack() }) else null
        CompositionLocalProvider(
            LocalOpenNavigationDrawer provides { scope.launch { drawerState.open() } },
            LocalSubpageBack provides subpageBackHandler,
        ) {""",
        "NewsTallyShell provide LocalSubpageBack only for non-primary sub-pages",
    )
    replace_once(
        app_kt,
        """            NtmIconAction(description = "Open menu", onClick = openDrawer) {
                Icon(Icons.Default.Menu, contentDescription = null, modifier = Modifier.size(23.dp), tint = MaterialTheme.colorScheme.onSurface)
            }""",
        """            val onSubBack = LocalSubpageBack.current
            if (onSubBack != null) {
                NtmIconAction(description = "Back", onClick = onSubBack) {
                    Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = null, modifier = Modifier.size(22.dp), tint = MaterialTheme.colorScheme.onSurface)
                }
            } else {
                NtmIconAction(description = "Open menu", onClick = openDrawer) {
                    Icon(Icons.Default.Menu, contentDescription = null, modifier = Modifier.size(23.dp), tint = MaterialTheme.colorScheme.onSurface)
                }
            }""",
        "BrandHeader show Back arrow on sub-pages, Hamburger only on bottom-nav tabs",
    )

    # Wire route helper destinations in Profile & Settings
    replace_once(
        app_kt,
        """                                    onOpenDestination = { destination ->
                                        when (destination) {
                                            "developing", "editors-choice", "topics-trending", "trending", "headlines", "year" -> {
                                                collectionMode = destination
                                                tab = AppTab.COLLECTIONS
                                            }
                                            "daybook" -> tab = AppTab.DAYBOOK
                                            "library" -> tab = AppTab.LIBRARY
                                            "topics" -> tab = AppTab.TOPICS
                                            "appearance" -> tab = AppTab.APPEARANCE
                                            "widgets" -> tab = AppTab.WIDGETS
                                            "videos" -> tab = AppTab.VIDEOS
                                            "weather" -> tab = AppTab.WEATHER
                                            "education" -> tab = AppTab.EDUCATION
                                            "india" -> tab = AppTab.INDIA
                                            "alerts" -> tab = AppTab.ALERTS
                                            "help" -> tab = AppTab.HELP
                                            "about" -> tab = AppTab.ABOUT
                                            "bug", "report-bug" -> tab = AppTab.BUG_REPORT
                                            "ask" -> tab = AppTab.ASK
                                            "notifications" -> tab = AppTab.NOTIFICATIONS
                                            "authent" -> if (Build.VERSION.SDK_INT >= 35) tab = AppTab.AUTHENT else tab = AppTab.PROFILE
                                            else -> tab = AppTab.PROFILE
                                        }
                                    },""",
        """                                    onOpenDestination = { destination ->
                                        when (destination) {
                                            "settings" -> pushTab(AppTab.SETTINGS)
                                            "account-edit" -> pushTab(AppTab.ACCOUNT_EDIT)
                                            "developing", "editors-choice", "topics-trending", "trending", "headlines", "year" -> {
                                                collectionMode = destination
                                                pushTab(AppTab.COLLECTIONS)
                                            }
                                            "daybook" -> pushTab(AppTab.DAYBOOK)
                                            "library" -> pushTab(AppTab.LIBRARY)
                                            "topics" -> pushTab(AppTab.TOPICS)
                                            "appearance" -> pushTab(AppTab.APPEARANCE)
                                            "widgets" -> pushTab(AppTab.WIDGETS)
                                            "videos" -> pushTab(AppTab.VIDEOS)
                                            "weather" -> pushTab(AppTab.WEATHER)
                                            "education" -> pushTab(AppTab.EDUCATION)
                                            "india" -> pushTab(AppTab.INDIA)
                                            "alerts" -> pushTab(AppTab.ALERTS)
                                            "help" -> pushTab(AppTab.HELP)
                                            "about" -> pushTab(AppTab.ABOUT)
                                            "bug", "report-bug" -> pushTab(AppTab.BUG_REPORT)
                                            "ask" -> pushTab(AppTab.ASK)
                                            "notifications" -> pushTab(AppTab.NOTIFICATIONS)
                                            "authent" -> if (Build.VERSION.SDK_INT >= 35) pushTab(AppTab.AUTHENT)
                                            else -> pushTab(AppTab.PROFILE)
                                        }
                                    },""",
        "ProfileScreen route all sub-pages via pushTab back stack",
    )

    replace_once(
        app_kt,
        """                            AppTab.APPEARANCE -> NativeAppearanceScreen(
                                context = activity.applicationContext,
                                onBack = { tab = AppTab.PROFILE },
                                onThemeModeChange = onThemeModeChange,
                            )""",
        """                            AppTab.SETTINGS -> NativeSettingsScreen(
                                activity = activity,
                                languagePreference = languagePreference,
                                themeMode = themeMode,
                                onBack = { popBack() },
                                onLanguageChange = onLanguageChange,
                                onThemeModeChange = onThemeModeChange,
                                onAppLockChange = onAppLockChange,
                                onOpenAuth = { signUp -> authStartSignUp = signUp; pushTab(AppTab.AUTH) },
                                onOpenDestination = { dest ->
                                    when (dest) {
                                        "account-edit" -> pushTab(AppTab.ACCOUNT_EDIT)
                                        "appearance" -> pushTab(AppTab.APPEARANCE)
                                        "topics" -> pushTab(AppTab.TOPICS)
                                        "widgets" -> pushTab(AppTab.WIDGETS)
                                        "alerts" -> pushTab(AppTab.ALERTS)
                                        "notifications" -> pushTab(AppTab.NOTIFICATIONS)
                                        "help" -> pushTab(AppTab.HELP)
                                        "bug" -> pushTab(AppTab.BUG_REPORT)
                                        "about" -> pushTab(AppTab.ABOUT)
                                        "authent" -> if (Build.VERSION.SDK_INT >= 35) pushTab(AppTab.AUTHENT)
                                    }
                                },
                                onOpenWebPage = { url -> selectedWebPage = url; webPageOrigin = AppTab.SETTINGS; pushTab(AppTab.WEB_PAGE) },
                            )
                            AppTab.ACCOUNT_EDIT -> NativeAccountDetailsScreen(
                                activity = activity,
                                onBack = { popBack() },
                                onOpenAuth = { signUp -> authStartSignUp = signUp; pushTab(AppTab.AUTH) },
                            )
                            AppTab.APPEARANCE -> NativeAppearanceScreen(
                                context = activity.applicationContext,
                                onBack = { popBack() },
                                onThemeModeChange = onThemeModeChange,
                            )""",
        "Mount SETTINGS and ACCOUNT_EDIT routes in NewsTallyShell",
    )

    replace_once(
        app_kt,
        """                    if (tab != AppTab.ARTICLE && tab != AppTab.AUTH) {""",
        """                    if (tab != AppTab.ARTICLE && tab != AppTab.AUTH && tab != AppTab.SETTINGS && tab != AppTab.ACCOUNT_EDIT) {""",
        "Hide bottom nav on focused Settings and Account Edit pages",
    )
    replace_once(
        app_kt,
        """                            .padding(bottom = if (tab != AppTab.ARTICLE && tab != AppTab.AUTH) 74.dp else 12.dp),""",
        """                            .padding(bottom = if (tab != AppTab.ARTICLE && tab != AppTab.AUTH && tab != AppTab.SETTINGS && tab != AppTab.ACCOUNT_EDIT) 74.dp else 12.dp),""",
        "Adjust mini audio player padding on Settings/Account Edit pages",
    )

    # Profile Screen Header -> add Settings Gear Icon (⚙️) & make Identity Card clickable!
    replace_once(
        app_kt,
        """        BrandHeader(onSearch = {}, title = "Profile", showSearch = false, showNotifications = false)""",
        """        BrandHeader(
            onSearch = {},
            title = "Profile",
            showSearch = false,
            showNotifications = false,
            trailingAction = {
                NtmIconAction(description = "Settings", onClick = { onOpenDestination("settings") }) {
                    Icon(Icons.Default.Settings, contentDescription = "Settings", modifier = Modifier.size(22.dp), tint = MaterialTheme.colorScheme.onSurface)
                }
            },
        )""",
        "ProfileScreen add Settings gear icon in top header",
    )
    replace_once(
        app_kt,
        """                    // Reader identity header card
                    Card(
                        modifier = Modifier.fillMaxWidth(),
                        shape = RoundedCornerShape(20.dp),""",
        """                    // Reader identity header card (clickable -> Edit Profile & Account Details!)
                    Card(
                        onClick = { if (user != null) onOpenDestination("account-edit") else onOpenAuth(false) },
                        modifier = Modifier.fillMaxWidth(),
                        shape = RoundedCornerShape(20.dp),""",
        "ProfileScreen make identity card clickable to Edit Profile",
    )
    replace_once(
        app_kt,
        """                                            color = MaterialTheme.colorScheme.primary,
                                        )
                                    }
                                }
                            }
                            if (user != null) {""",
        """                                            color = MaterialTheme.colorScheme.primary,
                                        )
                                    }
                                }
                                if (user != null) {
                                    Surface(shape = CircleShape, color = MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.6f)) {
                                        NTText(
                                            "Edit ›",
                                            translate = false,
                                            fontSize = 11.sp,
                                            fontWeight = FontWeight.Bold,
                                            color = MaterialTheme.colorScheme.primary,
                                            modifier = Modifier.padding(horizontal = 10.dp, vertical = 5.dp),
                                        )
                                    }
                                }
                            }
                            if (user != null) {""",
        "ProfileScreen add sleek Edit pill on signed-in identity card",
    )

    # Remove inline Settings/Security/Updates/Privacy clutter from ProfileScreen (all now inside Settings ⚙️!)
    replace_once(
        app_kt,
        """                    NativeProfileHub(onOpen = onOpenDestination)
                    HorizontalDivider()
                    NTText("Security", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                    NTText("Protect NewsTally with fingerprint or screen lock.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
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
                    NTText("Breaking news alerts and important updates.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    NTText(
                        "NewsTally v${BuildConfig.VERSION_NAME} · Independent News · India",
                        translate = false,
                        modifier = Modifier.fillMaxWidth().padding(top = 6.dp),
                        style = MaterialTheme.typography.labelSmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )""",
        """                    NativeProfileHub(onOpen = onOpenDestination)
                    Card(
                        onClick = { onOpenDestination("settings") },
                        modifier = Modifier.fillMaxWidth(),
                        shape = RoundedCornerShape(18.dp),
                        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.75f)),
                        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                    ) {
                        Row(
                            Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 13.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(12.dp),
                        ) {
                            Icon(Icons.Default.Settings, contentDescription = null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(21.dp))
                            Column(Modifier.weight(1f)) {
                                NTText("Settings & Preferences", fontWeight = FontWeight.Bold, fontSize = 14.sp)
                                NTText("Language, theme, typography, lock, alerts & updates", fontSize = 11.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                            NTText("›", color = MaterialTheme.colorScheme.onSurfaceVariant, style = MaterialTheme.typography.titleMedium)
                        }
                    }""",
        "ProfileScreen replace inline settings dump with clean Settings entry card",
    )

    print("[v49] ALL Profile Edit, Settings Screen & Back-Stack navigation updates applied cleanly!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
