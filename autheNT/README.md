# autheNT Android

A standalone native Android password manager and authenticator from NewsTally.
It is kept separate from the NewsTally reader app.

- Android application ID: `in.newstally.authent`
- Current version: `0.2.0-alpha`
- UI: Kotlin + Jetpack Compose
- Minimum Android version: Android 8.0 (API 26)
- Languages: English and Hindi
- Appearance: System, Light and Dark modes

## Implemented in this preview

- Device-local vault file stored in Android `noBackupFilesDir`; the app requests no network permission and does not upload credentials.
- Argon2id (v1.3, 3 iterations, 64 MiB memory, one lane) derives a 256-bit key from the master password.
- AES-256-GCM authenticated encryption with a fresh random 96-bit nonce per vault write.
- Master password is not stored. The derived key is held in process memory only while unlocked.
- Five-minute inactivity timeout for the in-memory vault session.
- Optional strong-biometric unlock. A non-exportable Android Keystore AES key wraps the vault key; Android's biometric prompt authorizes each unwrap. The master password remains the recovery route on this device.
- Password/login entries, password generation and manually-added Base32 TOTP entries.
- RFC 6238 TOTP (HMAC-SHA1, six digits, 30 seconds by default).
- CSV password import through Android's file picker. Supports common exports with fields such as `name,title,url,website,username,email,password,secret,note,notes`, quoted commas and escaped quotes. Import is previewed and confirmed before merging.
- Android AutofillService returns save metadata for compatible login/signup fields. Android displays its system save confirmation; credentials are added only after that save action is accepted. If the vault is locked, a short-lived in-memory hand-off opens autheNT for local authentication before the credential is added.
- Autofill matching for native apps is bound to the installed app signing-certificate fingerprint captured at save time.
- Website credentials can be saved for the exact browser-provided host when a compatible browser exposes the web domain. Website credential filling is deliberately disabled until Digital Asset Links domain-to-app verification and the required per-dataset warning/confirmation flow are implemented.
- App screenshots protected using Android `FLAG_SECURE`.
- Android automatic backup is disabled for vault data.

## Autofill compatibility

autheNT does not inspect arbitrary screens or intercept arbitrary login forms. An app or browser must expose supported Android Autofill fields (for example username/email and password/new-password hints) and invoke the Android Autofill framework. When that framework offers a save confirmation and the user accepts it, Android calls this service to save the credential.

Native app credentials are matched by package plus signing-certificate fingerprint. Web credentials are matched against the web domain supplied by the browser; the browser and Android's domain trust checks may restrict filling on some sites. No password-manager can guarantee a save prompt on every app or site.

If Android kills the app process between the save prompt and the unlock hand-off, the short-lived in-memory credential is discarded and must be saved again. No pending credential is written as plaintext or persisted as a temporary file.

## Not included yet — do not treat this preview as a production release

- Credential Manager passkey provider: passkey creation, sign-in and sync.
- QR-code scanning for TOTP setup.
- Encrypted backup/restore, recovery-key export and secure credential export.
- Import formats beyond CSV.
- Credential breach monitoring, password sharing or multi-device sync.
- Independent third-party security audit and full production hardening.
- A persistent release-signing key and verified Play/App signing pipeline.

## Encryption and recovery caveat

The master password derives the vault key using a random salt. The salt is stored locally; the password and unwrapped vault key are not. The optional biometric key is non-exportable in Android Keystore and is tied to this device's biometric state. If the master password is forgotten and the biometric key is lost or invalidated, the current build has no recovery flow. Do not put irreplaceable credentials in this preview.

This is an engineering preview, not a claim of audited or production-grade security. A production release requires completion of passkey and recovery requirements, persistent release signing, device/OS compatibility testing, security review and a signed release build.

## Build

The GitHub Actions workflow runs Gradle unit tests and builds a debug APK for device testing. Debug APKs are not release-signed and must not be distributed as a production app.

Build with Java 17 and Android SDK 35:

    gradle -p autheNT clean :app:testDebugUnitTest :app:assembleDebug

The debug APK is written to:

    autheNT/app/build/outputs/apk/debug/app-debug.apk

The vault and credential values remain on-device. CSV import reads the selected document through Android's content provider, parses it in memory and writes only the imported records into the encrypted vault.


## License and distribution

- [NewsTally autheNT Software License](LICENSE)
- [End User License Agreement](EULA.md)
- [Third-party notices](THIRD_PARTY_NOTICES.md)
- [Android developer verification preparation](../ANDROID_DEVELOPER_VERIFICATION.md)

The free Android Developer Console Limited distribution account is intended for personal/closed testing and is limited to a maximum of 50 authorized devices. It is not the unrestricted public-store plan. See the verification guide before registering the package; the current CI debug APK is not signed with a stable release key.
