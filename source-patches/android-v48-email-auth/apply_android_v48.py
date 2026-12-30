#!/usr/bin/env python3
"""
NewsTally Android 3.00.48 (versionCode 99):
  - Option 3: Make Email Verification mandatory (100% FREE on Firebase Spark!)
    and Mobile / Contact Number completely OPTIONAL (removes the broken
    Firebase SMS OTP flow that required Blaze billing + SMS region allowlist).
  - Keeps @username reservation (350+ handles + anti-spoofing), PBKDF2 password
    login, State/City/DOB, Profile Connect banner (clears once email verified!),
    and Sign Out / Delete Account cleanup 100% intact.
"""
from __future__ import annotations

import pathlib
import sys


def replace_once(path: pathlib.Path, old: str, new: str, label: str) -> None:
    src = path.read_text(encoding="utf-8")
    if new in src and old not in src:
        print(f"[v48] skip (already patched): {label}")
        return
    c = src.count(old)
    if c != 1:
        raise RuntimeError(f"[v48] {label}: expected 1 anchor in {path.name}, found {c}")
    path.write_text(src.replace(old, new, 1), encoding="utf-8")
    print(f"[v48] patched: {label}")


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: apply_android_v48.py <newstallyv1_dir>", file=sys.stderr)
        return 2
    root = pathlib.Path(sys.argv[1]).resolve()
    java = root / "native-android/app/src/main/java/in/newstally/app"

    # 1) NewsTallyIdentityClient.kt: only email_verified drives needsConnect
    client = java / "auth/NewsTallyIdentityClient.kt"
    c_src = client.read_text(encoding="utf-8")
    old_block = """            val missing = buildList {
                if (!account.emailVerified) add("email_verified")
                if (!account.phoneVerified) add("phone_verified")
            }"""
    new_block = """            val missing = buildList {
                if (!account.emailVerified) add("email_verified")
            }"""
    if old_block in c_src:
        client.write_text(c_src.replace(old_block, new_block), encoding="utf-8")
        print(f"[v48] patched: NewsTallyIdentityClient optional phone in {c_src.count(old_block)} places")
    else:
        print("[v48] skip: NewsTallyIdentityClient already updated")

    # 2) NewsTallyIdentityScreen.kt: clean Email Verification + Optional Mobile UI
    ui = java / "ui/NewsTallyIdentityScreen.kt"
    replace_once(
        ui,
        """            if (initialMode == NewsTallyIdentityMode.CONNECT && existingAccount != null && (!existingAccount.emailVerified || !existingAccount.phoneVerified)) 2""",
        """            if (initialMode == NewsTallyIdentityMode.CONNECT && existingAccount != null && !existingAccount.emailVerified) 2""",
        "IdentityScreen start at step 2 only when email unverified",
    )
    replace_once(
        ui,
        """    var phone by remember {
        val raw = existingAccount?.phone?.ifBlank { null } ?: existingUser?.phoneNumber.orEmpty()
        mutableStateOf(raw.ifBlank { "+91" })
    }""",
        """    var phone by remember {
        val raw = existingAccount?.phone?.ifBlank { null } ?: existingUser?.phoneNumber.orEmpty()
        mutableStateOf(raw)
    }""",
        "IdentityScreen default phone empty (optional)",
    )
    replace_once(
        ui,
        """        val cleanPhone = normalizedPhone(phone)
        when {
            cleanName.length < 2 -> { showStatus("Enter your full name.", true); return }
            cleanUser.length < 3 -> { showStatus("Choose a unique @username (3-24 characters).", true); return }
            usernameCheck != null && !usernameCheck!!.available -> { showStatus(usernameCheck!!.reason, true); return }
            cleanEmail.length < 5 || !Patterns.EMAIL_ADDRESS.matcher(cleanEmail).matches() -> { showStatus("Enter a valid email address.", true); return }
            cleanPhone.length < 11 -> { showStatus("Enter a valid contact mobile number (e.g. +919876543210).", true); return }""",
        """        val rawPhone = phone.trim()
        val cleanPhone = if (rawPhone.isNotBlank() && rawPhone != "+91") normalizedPhone(rawPhone) else ""
        when {
            cleanName.length < 2 -> { showStatus("Enter your full name.", true); return }
            cleanUser.length < 3 -> { showStatus("Choose a unique @username (3-24 characters).", true); return }
            usernameCheck != null && !usernameCheck!!.available -> { showStatus(usernameCheck!!.reason, true); return }
            cleanEmail.length < 5 || !Patterns.EMAIL_ADDRESS.matcher(cleanEmail).matches() -> { showStatus("Enter a valid email address.", true); return }
            rawPhone.isNotBlank() && rawPhone != "+91" && cleanPhone.length < 11 -> { showStatus("Enter a valid mobile number (or leave it blank).", true); return }""",
        "IdentityScreen optional phone validation",
    )
    replace_once(
        ui,
        """                showStatus("Username @${account.username} reserved! Now verify your email & mobile.")""",
        """                showStatus("Username @${account.username} reserved! Now verify your email to finish.")""",
        "IdentityScreen step 1 success message",
    )
    replace_once(
        ui,
        """                            step == 2 -> "Verify Email & Mobile Number\"""",
        """                            step == 2 -> "Verify your Email Address\"""",
        "IdentityScreen step 2 header title",
    )
    replace_once(
        ui,
        """                    label = { NTText("Mobile / Contact Number *") },""",
        """                    label = { NTText("Mobile / Contact Number (optional)") },""",
        "IdentityScreen optional mobile label",
    )
    replace_once(
        ui,
        """                Card(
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
                }""",
        """                Card(
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(16.dp),
                    colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.background),
                    border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
                ) {
                    Row(
                        Modifier.padding(14.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(10.dp),
                    ) {
                        Icon(Icons.Default.Phone, contentDescription = null, tint = MaterialTheme.colorScheme.onSurfaceVariant)
                        Column(Modifier.weight(1f)) {
                            NTText("Mobile Number (Optional)", fontWeight = FontWeight.Bold, fontSize = 13.sp)
                            NTText(
                                phone.trim().ifBlank { "No mobile added — email verification is enough." },
                                translate = phone.isBlank(),
                                fontSize = 11.sp,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                            )
                        }
                        Surface(shape = CircleShape, color = MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.5f)) {
                            NTText(
                                if (phoneVerified) "Verified" else "Optional",
                                fontSize = 10.sp,
                                fontWeight = FontWeight.Bold,
                                color = if (phoneVerified) Color(0xFF16A34A) else MaterialTheme.colorScheme.primary,
                                modifier = Modifier.padding(horizontal = 8.dp, vertical = 3.dp),
                            )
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
                    NTText(if (emailVerified) "Finish Setup" else "Continue to NewsTally ID", fontWeight = FontWeight.Bold)
                }""",
        "IdentityScreen replace Firebase SMS OTP card with clean optional mobile card",
    )
    replace_once(
        ui,
        """                            NTText(
                                "Email: ${if (emailVerified) "Verified ✓" else "Pending"}  ·  Mobile: ${if (phoneVerified) "Verified ✓" else "Pending"}",
                                fontSize = 11.sp,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                textAlign = TextAlign.Center,
                            )""",
        """                            NTText(
                                "Email: ${if (emailVerified) "Verified ✓" else "Pending"}" +
                                    if (acc.phone.isNotBlank()) "  ·  Mobile: ${acc.phone}" else "",
                                translate = false,
                                fontSize = 11.sp,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                textAlign = TextAlign.Center,
                            )""",
        "IdentityScreen clean ID card verification summary",
    )

    # 3) NewsTallyApp.kt: Profile banner only requires email verification (phone optional!)
    app_kt = java / "ui/NewsTallyApp.kt"
    replace_once(
        app_kt,
        """                                            "Claim your unique @username, verify email & mobile, and use one NewsTally ID everywhere.",""",
        """                                            "Claim your unique @username & verify your email to use one NewsTally ID everywhere.",""",
        "ProfileScreen update Connect banner copy (email only)",
    )
    replace_once(
        app_kt,
        """                                    needsConnect = !acc.emailVerified || !acc.phoneVerified,
                                    missingFields = buildList {
                                        if (!acc.emailVerified) add("email_verified")
                                        if (!acc.phoneVerified) add("phone_verified")
                                    },""",
        """                                    needsConnect = !acc.emailVerified,
                                    missingFields = buildList {
                                        if (!acc.emailVerified) add("email_verified")
                                    },""",
        "ProfileScreen dismiss Connect banner once email is verified",
    )

    print("[v48] Optional phone + free Email verification applied cleanly!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
