package com.newstally.authent.security

import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import java.security.MessageDigest
import java.util.Locale

/**
 * Returns a stable SHA-256 fingerprint for the currently installed package
 * signer. Unknown packages and lookup failures fail closed (null).
 */
object AppSigningCertificate {
    @Suppress("DEPRECATION")
    fun sha256(context: Context, packageName: String): String? {
        if (packageName.isBlank()) return null
        return runCatching {
            val packageManager = context.packageManager
            val info = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
                packageManager.getPackageInfo(packageName, PackageManager.GET_SIGNING_CERTIFICATES)
            } else {
                packageManager.getPackageInfo(packageName, PackageManager.GET_SIGNATURES)
            }
            val signatures = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
                info.signingInfo?.apkContentsSigners
            } else {
                info.signatures
            } ?: return null

            if (signatures.isEmpty()) return null
            signatures.map { signature ->
                MessageDigest.getInstance("SHA-256").digest(signature.toByteArray())
                    .joinToString("") { byte -> String.format(Locale.ROOT, "%02x", byte.toInt() and 0xff) }
            }.sorted().joinToString(",")
        }.getOrNull()
    }
}
