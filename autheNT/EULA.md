# autheNT — End User License Agreement

**Version 1.0 · 19 December 2026 · NewsTally Media**

By installing or using autheNT, you agree to this End User License Agreement ("Agreement") and the accompanying [autheNT Software License](LICENSE). If you do not agree, do not install or use the app.

## 1. What autheNT does

autheNT is a NewsTally password-vault and authenticator application for Android. Features vary by version. The 0.2.0 alpha preview includes a local encrypted vault, password entries, password generation, manual TOTP setup, Android Autofill save prompts where supported, fingerprint unlock, CSV import and System/Light/Dark appearance modes.

Features described as planned, including passkeys, QR-code TOTP setup, cloud backup and recovery/export, are not included unless a later release explicitly states otherwise.

## 2. Your credentials and device

The current preview is designed to keep vault contents on the device. It does not request Internet permission. The encrypted vault is stored in the app's private, no-backup storage area. The app does not provide account recovery or cloud synchronisation in this version.

You are responsible for:
- choosing and remembering a strong master password;
- protecting your Android lock screen and biometric credentials;
- keeping a secure independent backup of important credentials before importing or changing devices;
- checking the app and package name before installing updates; and
- reviewing Android's system confirmation before saving or filling a credential.

If you forget your master password, lose access to the device, or the Android Keystore biometric key becomes invalid, the current preview may not be recoverable. NewsTally cannot recover a master password that it does not possess.

## 3. CSV imports

CSV import reads the file selected by you through Android's document picker. The import is parsed in app memory and the selected credentials are saved into your encrypted local vault after you review and confirm the import. You are responsible for selecting a trusted file and securely deleting unneeded plaintext exports from your device and Downloads folder.

## 4. Android Autofill

Autofill is provided only through Android's Autofill framework. Save prompts and fill availability depend on the target app, website, browser, Android version and whether the form exposes compatible Autofill fields. No guarantee is made that every app or website will offer a prompt.

Native-app filling is restricted to the package and signing certificate recorded for the saved login. Website filling is withheld in this preview until domain ownership verification is implemented. If the vault is locked when a user accepts a save prompt, a short-lived in-memory hand-off requests local unlock before saving; if Android terminates the process, the pending credential is discarded and must be saved again.

## 5. Acceptable use

Use autheNT only for accounts and devices you own or are authorised to manage. Do not use it to collect, disclose, misuse or access another person's credentials without permission. You remain responsible for complying with laws, service terms and workplace policies applicable to your accounts.

## 6. Alpha status and changes

This preview is supplied for testing and feedback. Features, compatibility and security controls may change. The preview has not undergone an independent third-party security audit and must not be treated as a certified password manager for irreplaceable credentials.

## 7. Warranty and liability

To the maximum extent permitted by law, the app is provided "as is" and "as available", without any promise that it will be uninterrupted, error-free or suitable for a particular purpose. NewsTally is not liable for indirect or consequential loss, loss of data, lost access to third-party accounts or business interruption, except to the extent liability cannot lawfully be excluded.

Nothing in this Agreement limits rights that cannot be excluded under applicable consumer law.

## 8. Intellectual property and license

The app is licensed, not sold. The NewsTally autheNT Software License governs permitted installation and use. Third-party components remain subject to their own licenses.

## 9. Contact and governing law

This Agreement is governed by the laws of India, subject to mandatory consumer protections. For support, privacy questions or license requests, use:

- Official store: https://newstally.in/ntstore
- Contact: https://newstally.in/contact
- Privacy information: https://newstally.in/privacy

By selecting an installation or using autheNT, you acknowledge that you have read this Agreement.
