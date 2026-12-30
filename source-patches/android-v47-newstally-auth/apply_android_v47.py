#!/usr/bin/env python3
"""
NewsTally Android 3.00.47 (versionCode 98):
  - First-party "Sign in with NewsTally" Identity Service (backed by live
    https://auth-api.newstally.in Cloudflare Worker + dedicated D1 newstally_identity_db).
  - Full account creation & verification:
      * Full Name
      * Unique @username (live server availability check + 350+ reserved handles
        protecting owner shivank/shivankpatel, official NewsTally handles, govt &
        verified companies + anti-spoofing normalization!)
      * Email (verified via real Firebase Email Verification link)
      * Mobile / Contact Number (verified via real Firebase Phone Auth SMS OTP)
      * Password (PBKDF2-SHA256 100k iterations hashed server-side)
      * Optional State / City & DOB
  - Login with @username, Email, OR Mobile Number + Password ("Continue with NewsTally"
    button placed alongside "Continue with Google" on NativeAuthScreen).
  - Automatic Profile Notification Banner for existing Google / legacy Email users:
    "Connect with NewsTally Account" showing exact missing items (@username, Email,
    Mobile, Password) and 1-tap connect/verify flow.
  - Shows @username & Verified badge directly in Profile header once connected.
  - Full Sign Out & Play Store Account Deletion cleanup.
"""
from __future__ import annotations

import pathlib
import sys


IDENTITY_CLIENT_KT = r'''package `in`.newstally.app.auth

import android.content.Context
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONArray
import org.json.JSONObject
import java.net.URLEncoder
import java.util.concurrent.TimeUnit

data class NewsTallyAccountProfile(
    val id: String,
    val username: String,
    val fullName: String,
    val email: String,
    val emailVerified: Boolean,
    val phone: String,
    val phoneVerified: Boolean,
    val state: String,
    val city: String,
    val dob: String,
    val verifiedBadge: Boolean,
    val providers: List<String>,
)

data class UsernameCheckResult(
    val available: Boolean,
    val status: String, // available | reserved | taken | invalid
    val reason: String,
    val suggestions: List<String> = emptyList(),
)

data class IdentityStatusResult(
    val linked: Boolean,
    val needsConnect: Boolean,
    val missingFields: List<String>,
    val account: NewsTallyAccountProfile?,
)

object NewsTallyIdentityClient {
    const val BASE_URL = "https://auth-api.newstally.in"
    private const val PREFS = "newstally_identity_prefs"
    private const val KEY_TOKEN = "nt_session_token"
    private const val KEY_ACCOUNT = "nt_account_json"
    private val JSON_TYPE = "application/json; charset=utf-8".toMediaType()

    private val http = OkHttpClient.Builder()
        .connectTimeout(12, TimeUnit.SECONDS)
        .readTimeout(15, TimeUnit.SECONDS)
        .writeTimeout(15, TimeUnit.SECONDS)
        .build()

    private val _currentAccount = MutableStateFlow<NewsTallyAccountProfile?>(null)
    val currentAccount: StateFlow<NewsTallyAccountProfile?> = _currentAccount.asStateFlow()

    private val _status = MutableStateFlow<IdentityStatusResult?>(null)
    val status: StateFlow<IdentityStatusResult?> = _status.asStateFlow()

    fun loadCached(context: Context): NewsTallyAccountProfile? {
        val raw = context.applicationContext
            .getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .getString(KEY_ACCOUNT, null)
            ?: return null
        return runCatching { parseAccount(JSONObject(raw)) }.getOrNull()?.also {
            _currentAccount.value = it
        }
    }

    private fun saveSession(context: Context, token: String?, account: NewsTallyAccountProfile?) {
        val edit = context.applicationContext
            .getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .edit()
        if (!token.isNullOrBlank()) edit.putString(KEY_TOKEN, token)
        if (account != null) {
            val obj = JSONObject()
                .put("id", account.id)
                .put("username", account.username)
                .put("fullName", account.fullName)
                .put("email", account.email)
                .put("emailVerified", account.emailVerified)
                .put("phone", account.phone)
                .put("phoneVerified", account.phoneVerified)
                .put("state", account.state)
                .put("city", account.city)
                .put("dob", account.dob)
                .put("verifiedBadge", account.verifiedBadge)
                .put("providers", JSONArray(account.providers))
            edit.putString(KEY_ACCOUNT, obj.toString())
            _currentAccount.value = account
        }
        edit.apply()
    }

    fun clearLocal(context: Context) {
        val prefs = context.applicationContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val token = prefs.getString(KEY_TOKEN, null)
        prefs.edit().remove(KEY_TOKEN).remove(KEY_ACCOUNT).apply()
        _currentAccount.value = null
        _status.value = null
        if (!token.isNullOrBlank()) {
            runCatching {
                http.newCall(
                    Request.Builder()
                        .url("$BASE_URL/v1/auth/logout")
                        .addHeader("Authorization", "Bearer $token")
                        .post("{}".toRequestBody(JSON_TYPE))
                        .build()
                ).enqueue(object : okhttp3.Callback {
                    override fun onFailure(call: okhttp3.Call, e: java.io.IOException) {}
                    override fun onResponse(call: okhttp3.Call, response: okhttp3.Response) { response.close() }
                })
            }
        }
    }

    private fun parseAccount(obj: JSONObject): NewsTallyAccountProfile {
        val arr = obj.optJSONArray("providers") ?: JSONArray()
        val providers = (0 until arr.length()).mapNotNull { arr.optString(it).takeIf { s -> s.isNotBlank() } }
        return NewsTallyAccountProfile(
            id = obj.optString("id"),
            username = obj.optString("username"),
            fullName = obj.optString("fullName"),
            email = obj.optString("email"),
            emailVerified = obj.optBoolean("emailVerified", false),
            phone = obj.optString("phone"),
            phoneVerified = obj.optBoolean("phoneVerified", false),
            state = obj.optString("state"),
            city = obj.optString("city"),
            dob = obj.optString("dob"),
            verifiedBadge = obj.optBoolean("verifiedBadge", false),
            providers = providers,
        )
    }

    suspend fun checkUsername(username: String, firebaseIdToken: String? = null): UsernameCheckResult =
        withContext(Dispatchers.IO) {
            val encoded = URLEncoder.encode(username.trim(), "UTF-8")
            val builder = Request.Builder()
                .url("$BASE_URL/v1/username/check?u=$encoded")
                .addHeader("X-NT-Client", "android")
                .get()
            if (!firebaseIdToken.isNullOrBlank()) {
                builder.addHeader("Authorization", "Bearer $firebaseIdToken")
            }
            http.newCall(builder.build()).execute().use { res ->
                val json = JSONObject(res.body?.string().orEmpty().ifBlank { "{}" })
                val sugArr = json.optJSONArray("suggestions") ?: JSONArray()
                val suggestions = (0 until sugArr.length()).mapNotNull { sugArr.optString(it).takeIf { s -> s.isNotBlank() } }
                UsernameCheckResult(
                    available = json.optBoolean("available", false),
                    status = json.optString("status", if (res.isSuccessful) "invalid" else "error"),
                    reason = json.optString("reason", json.optString("error", "Could not verify username.")),
                    suggestions = suggestions,
                )
            }
        }

    suspend fun fetchStatus(context: Context, firebaseIdToken: String): IdentityStatusResult =
        withContext(Dispatchers.IO) {
            val req = Request.Builder()
                .url("$BASE_URL/v1/account/status")
                .addHeader("Authorization", "Bearer $firebaseIdToken")
                .addHeader("X-NT-Client", "android")
                .post("{}".toRequestBody(JSON_TYPE))
                .build()
            http.newCall(req).execute().use { res ->
                val bodyStr = res.body?.string().orEmpty().ifBlank { "{}" }
                val json = JSONObject(bodyStr)
                if (!res.isSuccessful) error(json.optString("error", "Unable to check NewsTally account status."))
                val accObj = json.optJSONObject("account")
                val account = accObj?.let(::parseAccount)
                val missArr = json.optJSONArray("missingFields") ?: JSONArray()
                val missing = (0 until missArr.length()).mapNotNull { missArr.optString(it).takeIf { s -> s.isNotBlank() } }
                val result = IdentityStatusResult(
                    linked = json.optBoolean("linked", false),
                    needsConnect = json.optBoolean("needsConnect", true),
                    missingFields = missing,
                    account = account,
                )
                _status.value = result
                if (account != null) saveSession(context, null, account)
                result
            }
        }

    suspend fun registerOrLink(
        context: Context,
        firebaseIdToken: String,
        username: String,
        fullName: String,
        email: String,
        phone: String,
        password: String,
        state: String = "",
        city: String = "",
        dob: String = "",
    ): NewsTallyAccountProfile = withContext(Dispatchers.IO) {
        val payload = JSONObject()
            .put("username", username.trim().lowercase().removePrefix("@"))
            .put("fullName", fullName.trim())
            .put("email", email.trim().lowercase())
            .put("phone", phone.trim())
            .put("password", password)
            .put("state", state.trim())
            .put("city", city.trim())
            .put("dob", dob.trim())
            .toString()
        val req = Request.Builder()
            .url("$BASE_URL/v1/account/register")
            .addHeader("Authorization", "Bearer $firebaseIdToken")
            .addHeader("X-NT-Client", "android")
            .post(payload.toRequestBody(JSON_TYPE))
            .build()
        http.newCall(req).execute().use { res ->
            val json = JSONObject(res.body?.string().orEmpty().ifBlank { "{}" })
            if (!res.isSuccessful) error(json.optString("error", "Could not create NewsTally account."))
            val account = parseAccount(json.getJSONObject("account"))
            val token = json.optJSONObject("session")?.optString("token")
            saveSession(context, token, account)
            val missing = buildList {
                if (!account.emailVerified) add("email_verified")
                if (!account.phoneVerified) add("phone_verified")
            }
            _status.value = IdentityStatusResult(
                linked = true,
                needsConnect = missing.isNotEmpty(),
                missingFields = missing,
                account = account,
            )
            account
        }
    }

    suspend fun verifySync(context: Context, firebaseIdToken: String): NewsTallyAccountProfile =
        withContext(Dispatchers.IO) {
            val req = Request.Builder()
                .url("$BASE_URL/v1/account/verify-sync")
                .addHeader("Authorization", "Bearer $firebaseIdToken")
                .addHeader("X-NT-Client", "android")
                .post("{}".toRequestBody(JSON_TYPE))
                .build()
            http.newCall(req).execute().use { res ->
                val json = JSONObject(res.body?.string().orEmpty().ifBlank { "{}" })
                if (!res.isSuccessful) error(json.optString("error", "Verification sync failed."))
                val account = parseAccount(json.getJSONObject("account"))
                saveSession(context, null, account)
                val missing = buildList {
                    if (!account.emailVerified) add("email_verified")
                    if (!account.phoneVerified) add("phone_verified")
                }
                _status.value = IdentityStatusResult(
                    linked = true,
                    needsConnect = missing.isNotEmpty(),
                    missingFields = missing,
                    account = account,
                )
                account
            }
        }

    suspend fun loginWithPassword(
        context: Context,
        identifier: String,
        password: String,
    ): NewsTallyAccountProfile = withContext(Dispatchers.IO) {
        val payload = JSONObject()
            .put("identifier", identifier.trim())
            .put("password", password)
            .put("clientApp", "android")
            .toString()
        val req = Request.Builder()
            .url("$BASE_URL/v1/auth/login")
            .addHeader("X-NT-Client", "android")
            .post(payload.toRequestBody(JSON_TYPE))
            .build()
        http.newCall(req).execute().use { res ->
            val json = JSONObject(res.body?.string().orEmpty().ifBlank { "{}" })
            if (!res.isSuccessful) error(json.optString("error", "Invalid NewsTally ID or password."))
            val account = parseAccount(json.getJSONObject("account"))
            val token = json.optJSONObject("session")?.optString("token")
            saveSession(context, token, account)
            val missing = buildList {
                if (!account.emailVerified) add("email_verified")
                if (!account.phoneVerified) add("phone_verified")
            }
            _status.value = IdentityStatusResult(
                linked = true,
                needsConnect = missing.isNotEmpty(),
                missingFields = missing,
                account = account,
            )
            account
        }
    }

    suspend fun deleteAccount(context: Context, firebaseIdToken: String) = withContext(Dispatchers.IO) {
        runCatching {
            val req = Request.Builder()
                .url("$BASE_URL/v1/account")
                .addHeader("Authorization", "Bearer $firebaseIdToken")
                .delete()
                .build()
            http.newCall(req).execute().close()
        }
        clearLocal(context)
    }
}
'''


IDENTITY_UI_KT = r'''package `in`.newstally.app.ui

import android.util.Patterns
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.AlternateEmail
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Email
import androidx.compose.material.icons.filled.ErrorOutline
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.Person
import androidx.compose.material.icons.filled.Phone
import androidx.compose.material.icons.filled.Verified
import androidx.compose.material.icons.filled.Visibility
import androidx.compose.material.icons.filled.VisibilityOff
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Checkbox
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.TextButton
import androidx.compose.material3.rememberModalBottomSheetState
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
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.fragment.app.FragmentActivity
import com.google.firebase.FirebaseException
import com.google.firebase.auth.EmailAuthProvider
import com.google.firebase.auth.FirebaseAuth
import com.google.firebase.auth.FirebaseUser
import com.google.firebase.auth.PhoneAuthCredential
import com.google.firebase.auth.PhoneAuthOptions
import com.google.firebase.auth.PhoneAuthProvider
import com.google.firebase.auth.UserProfileChangeRequest
import `in`.newstally.app.NewsTallyApplication
import `in`.newstally.app.auth.NewsTallyAccountProfile
import `in`.newstally.app.auth.NewsTallyIdentityClient
import `in`.newstally.app.auth.UsernameCheckResult
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.tasks.await
import java.util.concurrent.TimeUnit

enum class NewsTallyIdentityMode { SIGN_IN, CREATE, CONNECT }

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun NewsTallyIdentitySheet(
    activity: FragmentActivity,
    initialMode: NewsTallyIdentityMode,
    existingUser: FirebaseUser? = null,
    existingAccount: NewsTallyAccountProfile? = null,
    onDismiss: () -> Unit,
    onSuccess: (NewsTallyAccountProfile, FirebaseUser?) -> Unit,
) {
    val context = activity.applicationContext
    val scope = rememberCoroutineScope()
    val auth = remember {
        NewsTallyApplication.initializeAccountServices(context)?.let { FirebaseAuth.getInstance(it) }
    }

    var mode by remember(initialMode) { mutableStateOf(initialMode) }
    var step by remember(initialMode) {
        mutableStateOf(
            if (initialMode == NewsTallyIdentityMode.CONNECT && existingAccount != null && (!existingAccount.emailVerified || !existingAccount.phoneVerified)) 2
            else 1
        )
    }

    // Sign-in state
    var loginIdentifier by remember { mutableStateOf("") }
    var loginPassword by remember { mutableStateOf("") }
    var showLoginPassword by remember { mutableStateOf(false) }

    // Create / Connect state
    var fullName by remember { mutableStateOf(existingAccount?.fullName?.ifBlank { null } ?: existingUser?.displayName.orEmpty()) }
    var username by remember { mutableStateOf(existingAccount?.username.orEmpty()) }
    var usernameCheck by remember { mutableStateOf<UsernameCheckResult?>(null) }
    var checkingUsername by remember { mutableStateOf(false) }
    var email by remember { mutableStateOf(existingAccount?.email?.ifBlank { null } ?: existingUser?.email.orEmpty()) }
    var phone by remember {
        val raw = existingAccount?.phone?.ifBlank { null } ?: existingUser?.phoneNumber.orEmpty()
        mutableStateOf(raw.ifBlank { "+91" })
    }
    var password by remember { mutableStateOf("") }
    var confirmPassword by remember { mutableStateOf("") }
    var showPassword by remember { mutableStateOf(false) }
    var stateField by remember { mutableStateOf(existingAccount?.state.orEmpty()) }
    var cityField by remember { mutableStateOf(existingAccount?.city.orEmpty()) }
    var dobField by remember { mutableStateOf(existingAccount?.dob.orEmpty()) }
    var acceptTerms by remember { mutableStateOf(existingAccount != null || mode == NewsTallyIdentityMode.CONNECT) }

    // Verification state
    var linkedAccount by remember { mutableStateOf(existingAccount) }
    var emailVerified by remember { mutableStateOf(existingUser?.isEmailVerified == true || existingAccount?.emailVerified == true) }
    var phoneVerified by remember { mutableStateOf(!existingUser?.phoneNumber.isNullOrBlank() || existingAccount?.phoneVerified == true) }
    var verificationId by remember { mutableStateOf<String?>(null) }
    var otpCode by remember { mutableStateOf("") }
    var otpSent by remember { mutableStateOf(false) }

    var busy by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf("") }
    var isError by remember { mutableStateOf(false) }

    // Live debounced @username availability + reserved handle check
    LaunchedEffect(username, mode, step) {
        if (mode == NewsTallyIdentityMode.SIGN_IN || step != 1) return@LaunchedEffect
        val clean = username.trim().lowercase().removePrefix("@")
        if (clean.length < 3) {
            usernameCheck = null
            return@LaunchedEffect
        }
        if (existingAccount != null && clean == existingAccount.username.lowercase()) {
            usernameCheck = UsernameCheckResult(true, "available", "Your current @username")
            return@LaunchedEffect
        }
        checkingUsername = true
        delay(380L)
        val idToken = runCatching { auth?.currentUser?.getIdToken(false)?.await()?.token }.getOrNull()
        usernameCheck = runCatching { NewsTallyIdentityClient.checkUsername(clean, idToken) }.getOrNull()
        checkingUsername = false
    }

    fun showStatus(text: String, error: Boolean = false) {
        message = text
        isError = error
    }

    fun normalizedPhone(raw: String): String {
        val digits = raw.replace(Regex("[^0-9+]"), "")
        return when {
            digits.startsWith("+") -> digits
            digits.length == 10 -> "+91$digits"
            digits.length == 12 && digits.startsWith("91") -> "+$digits"
            else -> digits
        }
    }

    fun submitSignIn() {
        if (busy || auth == null) return
        val id = loginIdentifier.trim()
        if (id.isBlank() || loginPassword.isBlank()) {
            showStatus("Enter your @username, email, or mobile number and password.", true)
            return
        }
        scope.launch {
            busy = true
            showStatus("")
            try {
                val account = NewsTallyIdentityClient.loginWithPassword(context, id, loginPassword)
                // Also sync Firebase session seamlessly so Firestore library & push alerts stay live
                runCatching {
                    auth.signInWithEmailAndPassword(account.email, loginPassword).await()
                }
                showStatus("Signed in as @${account.username}!")
                onSuccess(account, auth.currentUser)
            } catch (e: Exception) {
                showStatus(e.message ?: "Sign in failed. Check your credentials.", true)
            } finally {
                busy = false
            }
        }
    }

    fun submitCreateOrConnect() {
        if (busy || auth == null) return
        val cleanName = fullName.trim()
        val cleanUser = username.trim().lowercase().removePrefix("@")
        val cleanEmail = email.trim().lowercase()
        val cleanPhone = normalizedPhone(phone)
        when {
            cleanName.length < 2 -> { showStatus("Enter your full name.", true); return }
            cleanUser.length < 3 -> { showStatus("Choose a unique @username (3-24 characters).", true); return }
            usernameCheck != null && !usernameCheck!!.available -> { showStatus(usernameCheck!!.reason, true); return }
            cleanEmail.length < 5 || !Patterns.EMAIL_ADDRESS.matcher(cleanEmail).matches() -> { showStatus("Enter a valid email address.", true); return }
            cleanPhone.length < 11 -> { showStatus("Enter a valid contact mobile number (e.g. +919876543210).", true); return }
            password.length < 8 -> { showStatus("Password must be at least 8 characters.", true); return }
            password != confirmPassword -> { showStatus("Passwords do not match.", true); return }
            !acceptTerms -> { showStatus("Please accept NewsTally Terms & Privacy Policy.", true); return }
        }
        scope.launch {
            busy = true
            showStatus("")
            try {
                // Ensure Firebase user exists (fresh signup creates it; Google/legacy user links it!)
                var fbUser = auth.currentUser
                if (fbUser == null) {
                    fbUser = auth.createUserWithEmailAndPassword(cleanEmail, password).await().user
                        ?: error("Could not create account session.")
                    runCatching {
                        fbUser.updateProfile(UserProfileChangeRequest.Builder().setDisplayName(cleanName).build()).await()
                    }
                    runCatching { fbUser.sendEmailVerification().await() }
                } else {
                    // Attach Email/Password credential if user only had Google Sign-In
                    val hasPassword = fbUser.providerData.any { it.providerId == EmailAuthProvider.PROVIDER_ID }
                    if (!hasPassword && !fbUser.email.isNullOrBlank()) {
                        runCatching {
                            val cred = EmailAuthProvider.getCredential(fbUser.email!!, password)
                            fbUser.linkWithCredential(cred).await()
                        }
                    }
                    if (fbUser.displayName.isNullOrBlank()) {
                        runCatching {
                            fbUser.updateProfile(UserProfileChangeRequest.Builder().setDisplayName(cleanName).build()).await()
                        }
                    }
                }
                val idToken = fbUser.getIdToken(true).await()?.token
                    ?: error("Could not obtain security token.")
                val account = NewsTallyIdentityClient.registerOrLink(
                    context = context,
                    firebaseIdToken = idToken,
                    username = cleanUser,
                    fullName = cleanName,
                    email = cleanEmail,
                    phone = cleanPhone,
                    password = password,
                    state = stateField,
                    city = cityField,
                    dob = dobField,
                )
                linkedAccount = account
                emailVerified = account.emailVerified || fbUser.isEmailVerified
                phoneVerified = account.phoneVerified || !fbUser.phoneNumber.isNullOrBlank()
                step = 2
                showStatus("Username @${account.username} reserved! Now verify your email & mobile.")
            } catch (e: Exception) {
                showStatus(e.message ?: "Could not save NewsTally account.", true)
            } finally {
                busy = false
            }
        }
    }

    fun sendEmailVerify() {
        val fbUser = auth?.currentUser ?: return
        scope.launch {
            busy = true
            try {
                fbUser.sendEmailVerification().await()
                showStatus("Verification email sent to ${fbUser.email}. Open the link, then tap Check Status.")
            } catch (e: Exception) {
                showStatus(e.message ?: "Could not send verification email.", true)
            } finally {
                busy = false
            }
        }
    }

    fun checkEmailVerify() {
        val fbUser = auth?.currentUser ?: return
        scope.launch {
            busy = true
            try {
                fbUser.reload().await()
                val fresh = auth.currentUser ?: return@launch
                emailVerified = fresh.isEmailVerified
                val token = fresh.getIdToken(true).await()?.token
                if (!token.isNullOrBlank()) {
                    val synced = NewsTallyIdentityClient.verifySync(context, token)
                    linkedAccount = synced
                    emailVerified = synced.emailVerified
                    phoneVerified = synced.phoneVerified
                }
                if (emailVerified) showStatus("Email verified!") else showStatus("Not verified yet. Open the link in your inbox and retry.", true)
            } catch (e: Exception) {
                showStatus(e.message ?: "Could not check verification.", true)
            } finally {
                busy = false
            }
        }
    }

    fun sendPhoneOtp() {
        val currentAuth = auth ?: return
        val cleanPhone = normalizedPhone(phone)
        if (cleanPhone.length < 11) {
            showStatus("Enter a valid mobile number with country code (e.g. +919876543210).", true)
            return
        }
        busy = true
        showStatus("Sending OTP to $cleanPhone...")
        val callbacks = object : PhoneAuthProvider.OnVerificationStateChangedCallbacks() {
            override fun onVerificationCompleted(credential: PhoneAuthCredential) {
                scope.launch {
                    try {
                        val fbUser = currentAuth.currentUser
                        if (fbUser != null) {
                            runCatching { fbUser.linkWithCredential(credential).await() }
                                .onFailure { runCatching { fbUser.updatePhoneNumber(credential).await() } }
                            fbUser.reload().await()
                            val token = currentAuth.currentUser?.getIdToken(true)?.await()?.token
                            if (!token.isNullOrBlank()) {
                                val synced = NewsTallyIdentityClient.verifySync(context, token)
                                linkedAccount = synced
                                phoneVerified = synced.phoneVerified
                            } else {
                                phoneVerified = true
                            }
                        }
                        otpSent = false
                        showStatus("Mobile number verified!")
                    } catch (e: Exception) {
                        showStatus(e.message ?: "Mobile verification failed.", true)
                    } finally {
                        busy = false
                    }
                }
            }

            override fun onVerificationFailed(e: FirebaseException) {
                busy = false
                showStatus(e.localizedMessage ?: "SMS OTP unavailable right now. Ensure Phone Auth is enabled in Firebase.", true)
            }

            override fun onCodeSent(verId: String, token: PhoneAuthProvider.ForceResendingToken) {
                busy = false
                verificationId = verId
                otpSent = true
                showStatus("6-digit OTP sent to $cleanPhone.")
            }
        }
        runCatching {
            val options = PhoneAuthOptions.newBuilder(currentAuth)
                .setPhoneNumber(cleanPhone)
                .setTimeout(60L, TimeUnit.SECONDS)
                .setActivity(activity)
                .setCallbacks(callbacks)
                .build()
            PhoneAuthProvider.verifyPhoneNumber(options)
        }.onFailure {
            busy = false
            showStatus(it.message ?: "Could not start SMS OTP.", true)
        }
    }

    fun verifyOtpCode() {
        val verId = verificationId ?: return
        val currentAuth = auth ?: return
        if (otpCode.trim().length < 6) {
            showStatus("Enter the 6-digit OTP code.", true)
            return
        }
        scope.launch {
            busy = true
            try {
                val cred = PhoneAuthProvider.getCredential(verId, otpCode.trim())
                val fbUser = currentAuth.currentUser ?: error("Session missing.")
                runCatching { fbUser.linkWithCredential(cred).await() }
                    .onFailure { fbUser.updatePhoneNumber(cred).await() }
                fbUser.reload().await()
                val token = currentAuth.currentUser?.getIdToken(true)?.await()?.token
                if (!token.isNullOrBlank()) {
                    val synced = NewsTallyIdentityClient.verifySync(context, token)
                    linkedAccount = synced
                    phoneVerified = synced.phoneVerified
                    emailVerified = synced.emailVerified
                } else {
                    phoneVerified = true
                }
                otpSent = false
                showStatus("Mobile number verified successfully!")
            } catch (e: Exception) {
                showStatus(e.message ?: "Invalid or expired OTP code.", true)
            } finally {
                busy = false
            }
        }
    }

    ModalBottomSheet(
        onDismissRequest = { if (!busy) onDismiss() },
        sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true),
        containerColor = MaterialTheme.colorScheme.surface,
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .navigationBarsPadding()
                .imePadding()
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 20.dp)
                .padding(bottom = 24.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            // Branded Header
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        NewsTallyWordmark(fontSize = 20.sp)
                        Surface(shape = CircleShape, color = MaterialTheme.colorScheme.primary.copy(alpha = 0.14f)) {
                            NTText(
                                "ID",
                                translate = false,
                                color = MaterialTheme.colorScheme.primary,
                                fontSize = 10.sp,
                                fontWeight = FontWeight.ExtraBold,
                                modifier = Modifier.padding(horizontal = 7.dp, vertical = 2.dp),
                            )
                        }
                    }
                    NTText(
                        when {
                            mode == NewsTallyIdentityMode.SIGN_IN -> "Sign in with your NewsTally Account"
                            step == 2 -> "Verify Email & Mobile Number"
                            step == 3 -> "Your NewsTally Account is ready!"
                            mode == NewsTallyIdentityMode.CONNECT -> "Connect with NewsTally Account"
                            else -> "Create your official NewsTally Account"
                        },
                        fontSize = 13.sp,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                }
                IconButton(enabled = !busy, onClick = onDismiss) {
                    Icon(Icons.Default.Close, contentDescription = "Close")
                }
            }

            if (existingUser == null && step == 1) {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .clip(CircleShape)
                        .background(MaterialTheme.colorScheme.background)
                        .padding(4.dp),
                ) {
                    listOf(NewsTallyIdentityMode.SIGN_IN to "Sign in", NewsTallyIdentityMode.CREATE to "Create Account").forEach { (m, label) ->
                        val active = mode == m
                        Surface(
                            onClick = { mode = m; showStatus("") },
                            modifier = Modifier.weight(1f).height(38.dp),
                            shape = CircleShape,
                            color = if (active) MaterialTheme.colorScheme.primary else Color.Transparent,
                        ) {
                            Box(contentAlignment = Alignment.Center) {
                                NTText(
                                    label,
                                    fontSize = 12.sp,
                                    fontWeight = FontWeight.Bold,
                                    color = if (active) MaterialTheme.colorScheme.onPrimary else MaterialTheme.colorScheme.onSurfaceVariant,
                                )
                            }
                        }
                    }
                }
            }

            if (message.isNotBlank()) {
                Surface(
                    shape = RoundedCornerShape(12.dp),
                    color = if (isError) MaterialTheme.colorScheme.error.copy(alpha = 0.12f) else Color(0xFF16A34A).copy(alpha = 0.12f),
                    border = BorderStroke(1.dp, if (isError) MaterialTheme.colorScheme.error.copy(alpha = 0.4f) else Color(0xFF16A34A).copy(alpha = 0.4f)),
                ) {
                    NTText(
                        message,
                        translate = false,
                        fontSize = 12.sp,
                        color = if (isError) MaterialTheme.colorScheme.error else Color(0xFF16A34A),
                        modifier = Modifier.fillMaxWidth().padding(10.dp),
                    )
                }
            }

            // === SIGN IN WITH NEWTALLY ===
            if (mode == NewsTallyIdentityMode.SIGN_IN) {
                OutlinedTextField(
                    value = loginIdentifier,
                    onValueChange = { loginIdentifier = it },
                    label = { NTText("@username, Email, or Mobile") },
                    leadingIcon = { Icon(Icons.Default.Person, contentDescription = null) },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(14.dp),
                )
                OutlinedTextField(
                    value = loginPassword,
                    onValueChange = { loginPassword = it },
                    label = { NTText("Password") },
                    leadingIcon = { Icon(Icons.Default.Lock, contentDescription = null) },
                    trailingIcon = {
                        IconButton(onClick = { showLoginPassword = !showLoginPassword }) {
                            Icon(if (showLoginPassword) Icons.Default.VisibilityOff else Icons.Default.Visibility, contentDescription = null)
                        }
                    },
                    visualTransformation = if (showLoginPassword) VisualTransformation.None else PasswordVisualTransformation(),
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password),
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(14.dp),
                )
                Button(
                    enabled = !busy,
                    onClick = { submitSignIn() },
                    modifier = Modifier.fillMaxWidth().height(48.dp),
                    shape = CircleShape,
                ) {
                    if (busy) CircularProgressIndicator(Modifier.size(18.dp), strokeWidth = 2.dp, color = MaterialTheme.colorScheme.onPrimary)
                    else NTText("Sign in with NewsTally", fontWeight = FontWeight.Bold)
                }
            } else if (step == 1) {
                // === STEP 1: FULL DETAILS + LIVE @USERNAME CHECK ===
                OutlinedTextField(
                    value = fullName,
                    onValueChange = { fullName = it },
                    label = { NTText("Full Name *") },
                    leadingIcon = { Icon(Icons.Default.Person, contentDescription = null) },
                    keyboardOptions = KeyboardOptions(capitalization = KeyboardCapitalization.Words),
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(14.dp),
                )
                OutlinedTextField(
                    value = username,
                    onValueChange = { username = it.lowercase().replace(" ", "").take(24) },
                    label = { NTText("Username *") },
                    prefix = { NTText("@", translate = false, fontWeight = FontWeight.Bold) },
                    leadingIcon = { Icon(Icons.Default.AlternateEmail, contentDescription = null) },
                    trailingIcon = {
                        when {
                            checkingUsername -> CircularProgressIndicator(Modifier.size(16.dp), strokeWidth = 2.dp)
                            usernameCheck?.available == true -> Icon(Icons.Default.CheckCircle, contentDescription = "Available", tint = Color(0xFF16A34A))
                            usernameCheck != null && !usernameCheck!!.available -> Icon(Icons.Default.ErrorOutline, contentDescription = "Unavailable", tint = MaterialTheme.colorScheme.error)
                        }
                    },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(14.dp),
                )
                usernameCheck?.let { check ->
                    NTText(
                        check.reason,
                        translate = false,
                        fontSize = 11.sp,
                        fontWeight = FontWeight.SemiBold,
                        color = if (check.available) Color(0xFF16A34A) else MaterialTheme.colorScheme.error,
                    )
                    if (check.suggestions.isNotEmpty()) {
                        Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                            check.suggestions.forEach { sug ->
                                Surface(
                                    onClick = { username = sug },
                                    shape = CircleShape,
                                    color = MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.5f),
                                ) {
                                    NTText("@$sug", translate = false, fontSize = 11.sp, color = MaterialTheme.colorScheme.primary, modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp))
                                }
                            }
                        }
                    }
                }
                OutlinedTextField(
                    value = email,
                    onValueChange = { email = it },
                    enabled = existingUser?.email.isNullOrBlank(),
                    label = { NTText("Email Address *") },
                    leadingIcon = { Icon(Icons.Default.Email, contentDescription = null) },
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Email),
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(14.dp),
                )
                OutlinedTextField(
                    value = phone,
                    onValueChange = { phone = it },
                    label = { NTText("Mobile / Contact Number *") },
                    leadingIcon = { Icon(Icons.Default.Phone, contentDescription = null) },
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Phone),
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(14.dp),
                )
                OutlinedTextField(
                    value = password,
                    onValueChange = { password = it },
                    label = { NTText("Create NewsTally Password * (8+ chars)") },
                    leadingIcon = { Icon(Icons.Default.Lock, contentDescription = null) },
                    trailingIcon = {
                        IconButton(onClick = { showPassword = !showPassword }) {
                            Icon(if (showPassword) Icons.Default.VisibilityOff else Icons.Default.Visibility, contentDescription = null)
                        }
                    },
                    visualTransformation = if (showPassword) VisualTransformation.None else PasswordVisualTransformation(),
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password),
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(14.dp),
                )
                OutlinedTextField(
                    value = confirmPassword,
                    onValueChange = { confirmPassword = it },
                    label = { NTText("Confirm Password *") },
                    leadingIcon = { Icon(Icons.Default.Lock, contentDescription = null) },
                    visualTransformation = if (showPassword) VisualTransformation.None else PasswordVisualTransformation(),
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password),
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
                    label = { NTText("Date of Birth (optional, YYYY-MM-DD)") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(14.dp),
                )
                Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.clickable { acceptTerms = !acceptTerms }) {
                    Checkbox(checked = acceptTerms, onCheckedChange = { acceptTerms = it })
                    NTText("I agree to NewsTally Terms & Privacy Policy.", fontSize = 12.sp)
                }
                Button(
                    enabled = !busy,
                    onClick = { submitCreateOrConnect() },
                    modifier = Modifier.fillMaxWidth().height(48.dp),
                    shape = CircleShape,
                ) {
                    if (busy) CircularProgressIndicator(Modifier.size(18.dp), strokeWidth = 2.dp, color = MaterialTheme.colorScheme.onPrimary)
                    else NTText(if (mode == NewsTallyIdentityMode.CONNECT) "Save & Continue to Verification" else "Create NewsTally Account", fontWeight = FontWeight.Bold)
                }
            } else if (step == 2) {
                // === STEP 2: REAL EMAIL & MOBILE OTP VERIFICATION ===
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(16.dp),
                    colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.background),
                    border = BorderStroke(1.dp, if (emailVerified) Color(0xFF16A34A) else MaterialTheme.colorScheme.outlineVariant),
                ) {
                    Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            Icon(Icons.Default.Email, contentDescription = null, tint = if (emailVerified) Color(0xFF16A34A) else MaterialTheme.colorScheme.primary)
                            Column(Modifier.weight(1f)) {
                                NTText("Email Verification", fontWeight = FontWeight.Bold, fontSize = 13.sp)
                                NTText(email, translate = false, fontSize = 11.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                            if (emailVerified) Icon(Icons.Default.CheckCircle, contentDescription = "Verified", tint = Color(0xFF16A34A))
                        }
                        if (!emailVerified) {
                            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                Button(enabled = !busy, onClick = { sendEmailVerify() }, modifier = Modifier.weight(1f)) { NTText("Send Link", fontSize = 12.sp) }
                                OutlinedButton(enabled = !busy, onClick = { checkEmailVerify() }, modifier = Modifier.weight(1f)) { NTText("Check Status", fontSize = 12.sp) }
                            }
                        }
                    }
                }

                Card(
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(16.dp),
                    colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.background),
                    border = BorderStroke(1.dp, if (phoneVerified) Color(0xFF16A34A) else MaterialTheme.colorScheme.outlineVariant),
                ) {
                    Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            Icon(Icons.Default.Phone, contentDescription = null, tint = if (phoneVerified) Color(0xFF16A34A) else MaterialTheme.colorScheme.primary)
                            Column(Modifier.weight(1f)) {
                                NTText("Mobile OTP Verification", fontWeight = FontWeight.Bold, fontSize = 13.sp)
                                NTText(normalizedPhone(phone), translate = false, fontSize = 11.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                            if (phoneVerified) Icon(Icons.Default.CheckCircle, contentDescription = "Verified", tint = Color(0xFF16A34A))
                        }
                        if (!phoneVerified) {
                            if (otpSent) {
                                OutlinedTextField(
                                    value = otpCode,
                                    onValueChange = { otpCode = it.filter(Char::isDigit).take(6) },
                                    label = { NTText("Enter 6-digit OTP") },
                                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                                    singleLine = true,
                                    modifier = Modifier.fillMaxWidth(),
                                    shape = RoundedCornerShape(12.dp),
                                )
                                Button(enabled = !busy, onClick = { verifyOtpCode() }, modifier = Modifier.fillMaxWidth()) {
                                    NTText("Verify OTP", fontWeight = FontWeight.Bold)
                                }
                            } else {
                                Button(enabled = !busy, onClick = { sendPhoneOtp() }, modifier = Modifier.fillMaxWidth()) {
                                    NTText("Send SMS OTP", fontWeight = FontWeight.Bold)
                                }
                            }
                        }
                    }
                }

                Button(
                    enabled = !busy,
                    onClick = {
                        step = 3
                        showStatus("")
                    },
                    modifier = Modifier.fillMaxWidth().height(46.dp),
                    shape = CircleShape,
                ) {
                    NTText(if (emailVerified && phoneVerified) "Finish Setup" else "Continue to NewsTally ID", fontWeight = FontWeight.Bold)
                }
            } else {
                // === STEP 3: OFFICIAL NEWTALLY ID CARD ===
                val acc = linkedAccount
                if (acc != null) {
                    Card(
                        modifier = Modifier.fillMaxWidth(),
                        shape = RoundedCornerShape(20.dp),
                        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.45f)),
                        border = BorderStroke(1.dp, MaterialTheme.colorScheme.primary.copy(alpha = 0.35f)),
                    ) {
                        Column(Modifier.fillMaxWidth().padding(18.dp), horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(8.dp)) {
                            Icon(Icons.Default.Verified, contentDescription = null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(40.dp))
                            NTText(acc.fullName, translate = false, fontWeight = FontWeight.ExtraBold, fontSize = 18.sp)
                            NTText("@${acc.username}", translate = false, color = MaterialTheme.colorScheme.primary, fontWeight = FontWeight.Bold, fontSize = 15.sp)
                            NTText(
                                "Email: ${if (emailVerified) "Verified ✓" else "Pending"}  ·  Mobile: ${if (phoneVerified) "Verified ✓" else "Pending"}",
                                fontSize = 11.sp,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                textAlign = TextAlign.Center,
                            )
                            NTText(
                                "Your NewsTally Account is active across NewsTally apps and website.",
                                fontSize = 11.sp,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                textAlign = TextAlign.Center,
                            )
                        }
                    }
                    Button(
                        onClick = { onSuccess(acc, auth?.currentUser) },
                        modifier = Modifier.fillMaxWidth().height(48.dp),
                        shape = CircleShape,
                    ) { NTText("Done", fontWeight = FontWeight.Bold) }
                }
            }
        }
    }
}
'''


def replace_once(path: pathlib.Path, old: str, new: str, label: str) -> None:
    src = path.read_text(encoding="utf-8")
    if new in src and old not in src:
        print(f"[v47] skip (already patched): {label}")
        return
    c = src.count(old)
    if c != 1:
        raise RuntimeError(f"[v47] {label}: expected 1 anchor in {path.name}, found {c}")
    path.write_text(src.replace(old, new, 1), encoding="utf-8")
    print(f"[v47] patched: {label}")


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: apply_android_v47.py <newstallyv1_dir>", file=sys.stderr)
        return 2
    root = pathlib.Path(sys.argv[1]).resolve()
    java = root / "native-android/app/src/main/java/in/newstally/app"

    # 1) Create auth/NewsTallyIdentityClient.kt & ui/NewsTallyIdentityScreen.kt
    (java / "auth/NewsTallyIdentityClient.kt").write_text(IDENTITY_CLIENT_KT, encoding="utf-8")
    print("[v47] created auth/NewsTallyIdentityClient.kt")
    (java / "ui/NewsTallyIdentityScreen.kt").write_text(IDENTITY_UI_KT, encoding="utf-8")
    print("[v47] created ui/NewsTallyIdentityScreen.kt")

    # 2) NativeAuthScreen.kt: add prominent branded "Continue with NewsTally" button above Google
    auth_kt = java / "ui/NativeAuthScreen.kt"
    replace_once(
        auth_kt,
        """    var showForgotDialog by remember { mutableStateOf(false) }""",
        """    var showForgotDialog by remember { mutableStateOf(false) }
    var showNewsTallyIdSheet by remember { mutableStateOf(false) }
    var ntSheetMode by remember { mutableStateOf(NewsTallyIdentityMode.CREATE) }""",
        "NativeAuthScreen add NewsTally ID sheet state",
    )
    replace_once(
        auth_kt,
        """            // Google One-Tap / Credential Manager button""",
        """            // First-party Sign in with NewsTally button (like Google / Microsoft Sign-In)
            Button(
                enabled = !busy && auth != null,
                onClick = {
                    ntSheetMode = if (createAccount) NewsTallyIdentityMode.CREATE else NewsTallyIdentityMode.SIGN_IN
                    showNewsTallyIdSheet = true
                },
                modifier = Modifier.fillMaxWidth().height(50.dp),
                shape = CircleShape,
                colors = ButtonDefaults.buttonColors(
                    containerColor = Color(0xFF1769E0),
                    contentColor = Color.White,
                ),
            ) {
                Surface(
                    modifier = Modifier.size(24.dp),
                    shape = CircleShape,
                    color = Color.White,
                ) {
                    Box(contentAlignment = Alignment.Center) {
                        NTText("NT", translate = false, fontWeight = FontWeight.ExtraBold, fontSize = 10.sp, color = Color(0xFF1769E0))
                    }
                }
                Spacer(Modifier.width(10.dp))
                NTText(
                    if (createAccount) "Sign up with NewsTally" else "Sign in with NewsTally",
                    fontWeight = FontWeight.Bold,
                    style = MaterialTheme.typography.bodyMedium,
                )
            }

            // Google One-Tap / Credential Manager button""",
        "NativeAuthScreen add branded Sign in with NewsTally button",
    )
    replace_once(
        auth_kt,
        """    if (showForgotDialog) {""",
        """    if (showNewsTallyIdSheet) {
        NewsTallyIdentitySheet(
            activity = activity,
            initialMode = ntSheetMode,
            existingUser = auth?.currentUser,
            onDismiss = { showNewsTallyIdSheet = false },
            onSuccess = { _, fbUser ->
                showNewsTallyIdSheet = false
                val targetUser = fbUser ?: auth?.currentUser
                if (targetUser != null) {
                    onAuthenticated(targetUser, ntSheetMode == NewsTallyIdentityMode.CREATE)
                } else {
                    statusIsError = false
                    statusMessage = "Signed in with NewsTally!"
                }
            },
        )
    }

    if (showForgotDialog) {""",
        "NativeAuthScreen mount NewsTallyIdentitySheet",
    )

    # 3) NewsTallyApp.kt: Profile Screen @username badge, "Connect with NewsTally Account"
    #    notification banner for Google/legacy users, Sign Out & Delete cleanup!
    app_kt = java / "ui/NewsTallyApp.kt"
    replace_once(
        app_kt,
        """import `in`.newstally.app.auth.NativeAuthRepository""",
        """import `in`.newstally.app.auth.NativeAuthRepository
import `in`.newstally.app.auth.NewsTallyIdentityClient
import `in`.newstally.app.auth.NewsTallyAccountProfile
import `in`.newstally.app.auth.IdentityStatusResult
import kotlinx.coroutines.tasks.await""",
        "NewsTallyApp import NewsTallyIdentityClient",
    )
    replace_once(
        app_kt,
        """    var availableUpdate by remember { mutableStateOf<NewsTallyUpdate?>(null) }""",
        """    var availableUpdate by remember { mutableStateOf<NewsTallyUpdate?>(null) }
    var ntAccount by remember(context) { mutableStateOf<NewsTallyAccountProfile?>(NewsTallyIdentityClient.loadCached(context)) }
    var ntStatus by remember { mutableStateOf<IdentityStatusResult?>(null) }
    var showConnectNtSheet by remember { mutableStateOf(false) }""",
        "ProfileScreen add NewsTally Identity state",
    )
    replace_once(
        app_kt,
        """            NativeLibrarySync.start(context, uid)
            NativePushManager.register(context, uid)
        }""",
        """            NativeLibrarySync.start(context, uid)
            NativePushManager.register(context, uid)
            val currentFbUser = user
            if (currentFbUser != null) {
                runCatching {
                    val token = currentFbUser.getIdToken(false).await()?.token
                    if (!token.isNullOrBlank()) {
                        val st = NewsTallyIdentityClient.fetchStatus(context, token)
                        ntStatus = st
                        ntAccount = st.account
                    }
                }
            }
        }""",
        "ProfileScreen auto-check NewsTally Identity link status",
    )
    replace_once(
        app_kt,
        """                                nativeAuth.deleteAccount()
                                NativeSettingsStore.clearAccountData(context)""",
        """                                runCatching {
                                    val delToken = user?.getIdToken(false)?.await()?.token
                                    if (!delToken.isNullOrBlank()) NewsTallyIdentityClient.deleteAccount(context, delToken)
                                }
                                nativeAuth.deleteAccount()
                                NativeSettingsStore.clearAccountData(context)""",
        "ProfileScreen delete NewsTally Identity on account deletion",
    )
    replace_once(
        app_kt,
        """                                    NTText(
                                        user?.email ?: "Sign in to sync saved stories & topics",
                                        translate = user == null,
                                        style = MaterialTheme.typography.labelSmall,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                                        maxLines = 1,
                                    )""",
        """                                    ntAccount?.username?.takeIf { user != null && it.isNotBlank() }?.let { handle ->
                                        NTText(
                                            "@$handle" + if (ntAccount?.verifiedBadge == true) "  ✓" else "",
                                            translate = false,
                                            style = MaterialTheme.typography.labelSmall,
                                            fontWeight = FontWeight.Bold,
                                            color = MaterialTheme.colorScheme.primary,
                                            maxLines = 1,
                                        )
                                    }
                                    NTText(
                                        user?.email ?: "Sign in to sync saved stories & topics",
                                        translate = user == null,
                                        style = MaterialTheme.typography.labelSmall,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                                        maxLines = 1,
                                    )""",
        "ProfileScreen show @username handle in profile header",
    )
    replace_once(
        app_kt,
        """                                        nativeAuth.signOut()
                                        NativeLibrarySync.stop()
                                        user = null""",
        """                                        NewsTallyIdentityClient.clearLocal(context)
                                        ntAccount = null
                                        ntStatus = null
                                        nativeAuth.signOut()
                                        NativeLibrarySync.stop()
                                        user = null""",
        "ProfileScreen clear NewsTally Identity session on sign out",
    )
    replace_once(
        app_kt,
        """                    if (languagePickerOpen) {""",
        """                    // Notify existing Google / legacy users to connect their official NewsTally Account!
                    val activeNtStatus = ntStatus
                    if (user != null && (activeNtStatus == null || activeNtStatus.needsConnect)) {
                        Card(
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(18.dp),
                            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.55f)),
                            border = BorderStroke(1.dp, MaterialTheme.colorScheme.primary.copy(alpha = 0.4f)),
                        ) {
                            Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                                    Surface(shape = CircleShape, color = Color(0xFF1769E0), modifier = Modifier.size(34.dp)) {
                                        Box(contentAlignment = Alignment.Center) {
                                            NTText("NT", translate = false, color = Color.White, fontWeight = FontWeight.ExtraBold, fontSize = 11.sp)
                                        }
                                    }
                                    Column(Modifier.weight(1f)) {
                                        NTText(
                                            if (activeNtStatus?.linked == true) "Verify your NewsTally Account" else "Connect with NewsTally Account",
                                            fontWeight = FontWeight.ExtraBold,
                                            fontSize = 14.sp,
                                        )
                                        NTText(
                                            "Claim your unique @username, verify email & mobile, and use one NewsTally ID everywhere.",
                                            fontSize = 11.sp,
                                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                                        )
                                    }
                                }
                                Button(
                                    onClick = { showConnectNtSheet = true },
                                    modifier = Modifier.fillMaxWidth().height(40.dp),
                                    shape = CircleShape,
                                ) {
                                    NTText(
                                        if (activeNtStatus?.linked == true) "Complete Verification" else "Connect Now",
                                        fontWeight = FontWeight.Bold,
                                        fontSize = 12.sp,
                                    )
                                }
                            }
                        }
                    }

                    if (showConnectNtSheet && user != null) {
                        NewsTallyIdentitySheet(
                            activity = activity,
                            initialMode = NewsTallyIdentityMode.CONNECT,
                            existingUser = user,
                            existingAccount = ntAccount,
                            onDismiss = { showConnectNtSheet = false },
                            onSuccess = { acc, fb ->
                                ntAccount = acc
                                if (fb != null) user = fb
                                ntStatus = IdentityStatusResult(
                                    linked = true,
                                    needsConnect = !acc.emailVerified || !acc.phoneVerified,
                                    missingFields = buildList {
                                        if (!acc.emailVerified) add("email_verified")
                                        if (!acc.phoneVerified) add("phone_verified")
                                    },
                                    account = acc,
                                )
                                showConnectNtSheet = false
                                messageIsError = false
                                message = "Connected as @${acc.username}!"
                            },
                        )
                    }

                    if (languagePickerOpen) {""",
        "ProfileScreen Connect with NewsTally Account notification banner & sheet",
    )

    # 4) Proguard rules for NewsTally Identity client & data classes
    pg = root / "native-android/app/proguard-rules.pro"
    pg_src = pg.read_text(encoding="utf-8")
    if "NewsTallyIdentityClient" not in pg_src:
        pg.write_text(
            pg_src + "\n-keep class in.newstally.app.auth.** { *; }\n",
            encoding="utf-8",
        )
        print("[v47] updated proguard-rules.pro for auth package")

    print("[v47] ALL Sign in with NewsTally updates applied cleanly!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
