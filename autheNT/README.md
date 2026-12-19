# autheNT Android

A standalone native Android app for NewsTally. This project is intentionally
separate from the NewsTally reader app.

- Android application ID: in.newstally.authent
- Current version: 0.1.0-alpha
- UI: Kotlin + Jetpack Compose
- Default language: English; Hindi resources and in-app language toggle included
- Minimum Android version: Android 8.0 (API 26)

## Included in this alpha foundation

- Local vault file stored in Android noBackupFilesDir.
- Argon2id (v1.3, 3 iterations, 64 MiB memory, one lane) derives a 256-bit key from the master password.
- AES-256-GCM authenticated encryption with a fresh random 96-bit nonce per vault write.
- Master password is not stored. Derived key is retained in process memory only while the vault is unlocked.
- Five-minute inactivity timeout for the in-memory vault session.
- Password/login entries and manually-added Base32 TOTP entries.
- RFC 6238 TOTP (HMAC-SHA1, six digits, 30 seconds by default).
- Android AutofillService for compatible native app username/password fields when the vault is unlocked and the installed app signing certificate matches the fingerprint saved with the login.
- Website autofill is disabled until Digital Asset Links domain-to-app verification is implemented.
- App screenshots protected using Android FLAG_SECURE.
- Android automatic backup is disabled for vault data.

## Not included yet — do not treat as released

- Android Credential Provider / passkey create, sign-in and credential sync.
- QR-code scanning for TOTP setup.
- Biometric and Android Keystore-backed vault-key wrapping.
- Encrypted Google Drive backup/restore and recovery-key export.
- Import/export, breach monitoring, password sharing or multi-device sync.
- Independent security audit and production hardening.
- Autofill while the vault is locked: the alpha only offers suggestions while the same app process has an unlocked vault session. It does not currently open an authentication handoff.
- Website autofill: disabled until trusted Digital Asset Links origin verification is implemented and tested.
- Autofill save prompts: the service intentionally does not capture or save credentials from other apps.

## Encryption and recovery caveat

The alpha derives its vault key from the master password and a random salt. The
salt is stored locally; the key and password are not. If the user forgets the
master password, the current alpha has no recovery flow. Do not put irreplaceable
credentials in this development build. Future Drive backup must use a separate
portable recovery mechanism and client-side encryption; a device-bound Android
Keystore key alone cannot decrypt a backup on a replacement phone.

This is an initial engineering build, not a claim of audited or production-grade
security. Security-sensitive features will remain disabled until implemented,
tested on real devices and reviewed.

## Build

The Build autheNT Alpha GitHub Actions workflow runs Gradle unit tests and
builds a debug APK. It uploads the APK as a short-lived workflow artifact for
internal testing only. Debug builds are not release-signed and must not be
distributed publicly. A separate persistent signing key, integrity verification,
privacy documentation and security review are required before any public release.

Build locally with Java 17 and Android SDK 35:

    gradle -p autheNT clean :app:testDebugUnitTest :app:assembleDebug

The debug APK is written to:

    autheNT/app/build/outputs/apk/debug/app-debug.apk


Latest alpha note: native-app Autofill is certificate-bound and fails closed. Web-origin filling remains disabled pending Digital Asset Links validation.
