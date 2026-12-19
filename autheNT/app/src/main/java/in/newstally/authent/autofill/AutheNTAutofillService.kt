package com.newstally.authent.autofill

import android.app.assist.AssistStructure
import android.service.autofill.AutofillService
import android.service.autofill.Dataset
import android.service.autofill.FillCallback
import android.service.autofill.FillRequest
import android.service.autofill.FillResponse
import android.service.autofill.SaveCallback
import android.service.autofill.SaveRequest
import android.view.View
import android.view.autofill.AutofillId
import android.view.autofill.AutofillValue
import android.widget.RemoteViews
import com.newstally.authent.data.EntryKind
import com.newstally.authent.security.AppSigningCertificate
import com.newstally.authent.security.VaultSession
import com.newstally.authent.security.VaultStore
import java.security.MessageDigest
import java.util.Locale

/**
 * Alpha Autofill is deliberately fail-closed:
 * - only installed native apps are eligible;
 * - the current installed app signing certificate must match the fingerprint
 *   captured when the credential was added;
 * - web-origin autofill is disabled until Digital Asset Links verification is
 *   implemented and tested.
 */
class AutheNTAutofillService : AutofillService() {
    private data class LoginFields(
        var usernameId: AutofillId? = null,
        var passwordId: AutofillId? = null
    )

    override fun onFillRequest(
        request: FillRequest,
        cancellationSignal: android.os.CancellationSignal,
        callback: FillCallback
    ) {
        if (!VaultSession.isUnlocked()) {
            callback.onSuccess(null)
            return
        }
        val structure = request.fillContexts.lastOrNull()?.structure
        if (structure == null) {
            callback.onSuccess(null)
            return
        }

        val fields = LoginFields()
        for (index in 0 until structure.windowNodeCount) {
            collectFields(structure.getWindowNodeAt(index).rootViewNode, fields)
        }
        if (fields.usernameId == null && fields.passwordId == null) {
            callback.onSuccess(null)
            return
        }

        val packageName = structure.activityComponent?.packageName
        if (packageName.isNullOrBlank()) {
            callback.onSuccess(null)
            return
        }
        val installedSigner = AppSigningCertificate.sha256(this, packageName)
        if (installedSigner.isNullOrBlank()) {
            callback.onSuccess(null)
            return
        }

        val candidates = runCatching { VaultStore(this).load() }.getOrDefault(emptyList())
            .filter { item ->
                item.kind == EntryKind.LOGIN &&
                    item.secret.isNotBlank() &&
                    item.website.equals(packageName, ignoreCase = true) &&
                    item.appSigningCertSha256.isNotBlank() &&
                    MessageDigest.isEqual(
                        item.appSigningCertSha256.lowercase(Locale.ROOT).toByteArray(Charsets.UTF_8),
                        installedSigner.lowercase(Locale.ROOT).toByteArray(Charsets.UTF_8)
                    )
            }

        if (candidates.isEmpty()) {
            callback.onSuccess(null)
            return
        }

        val response = FillResponse.Builder()
        candidates.take(5).forEach { item ->
            val label = if (item.username.isBlank()) item.title else item.title + " · " + item.username
            val presentation = RemoteViews(applicationContext.packageName, android.R.layout.simple_list_item_1).apply {
                setTextViewText(android.R.id.text1, label.take(90))
            }
            val dataset = Dataset.Builder(presentation).apply {
                fields.usernameId?.let { setValue(it, AutofillValue.forText(item.username)) }
                fields.passwordId?.let { setValue(it, AutofillValue.forText(item.secret)) }
            }.build()
            response.addDataset(dataset)
        }
        callback.onSuccess(response.build())
    }

    override fun onSaveRequest(request: SaveRequest, callback: SaveCallback) {
        // Capturing or saving credentials from other apps is intentionally disabled in this alpha.
        callback.onSuccess()
    }

    private fun collectFields(node: AssistStructure.ViewNode, fields: LoginFields) {
        val hints = node.autofillHints?.toSet().orEmpty()
        val id = node.autofillId
        if (id != null) {
            if (hints.any { it == View.AUTOFILL_HINT_USERNAME || it == View.AUTOFILL_HINT_EMAIL_ADDRESS }) {
                if (fields.usernameId == null) fields.usernameId = id
            }
            if (hints.contains(View.AUTOFILL_HINT_PASSWORD) && fields.passwordId == null) {
                fields.passwordId = id
            }
        }
        for (index in 0 until node.childCount) {
            collectFields(node.getChildAt(index), fields)
        }
    }
}
