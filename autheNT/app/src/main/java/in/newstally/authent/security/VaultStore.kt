package com.newstally.authent.security

import android.content.Context
import com.newstally.authent.data.EntryKind
import com.newstally.authent.data.VaultItem
import org.bouncycastle.crypto.generators.Argon2BytesGenerator
import org.bouncycastle.crypto.params.Argon2Parameters
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.io.FileOutputStream
import java.nio.file.Files
import java.nio.file.StandardCopyOption
import java.security.SecureRandom
import java.util.Arrays
import javax.crypto.Cipher
import javax.crypto.spec.GCMParameterSpec
import javax.crypto.spec.SecretKeySpec

/** Device-local vault. No vault content or key is sent to a network service. */
class VaultStore(context: Context) {
    private val appContext = context.applicationContext
    private val preferences = appContext.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
    private val vaultFile = File(appContext.noBackupFilesDir, VAULT_FILE_NAME)

    fun hasVault(): Boolean = preferences.contains(SALT_KEY) && vaultFile.isFile

    @Synchronized
    fun create(masterPassword: CharArray) {
        require(masterPassword.size >= MIN_MASTER_PASSWORD_LENGTH) {
            "Use a master password with at least $MIN_MASTER_PASSWORD_LENGTH characters."
        }
        val salt = ByteArray(SALT_LENGTH).also { SecureRandom().nextBytes(it) }
        val key = deriveKey(masterPassword, salt)
        try {
            writeEncryptedVault(key, encodeItems(emptyList()))
            check(
                preferences.edit()
                    .putString(SALT_KEY, android.util.Base64.encodeToString(salt, android.util.Base64.NO_WRAP))
                    .commit()
            ) { "Could not save vault metadata." }
            VaultSession.activate(key)
        } finally {
            Arrays.fill(key, 0)
            Arrays.fill(masterPassword, '\u0000')
            Arrays.fill(salt, 0)
        }
    }

    @Synchronized
    fun unlock(masterPassword: CharArray): Boolean {
        val encodedSalt = preferences.getString(SALT_KEY, null) ?: return false
        if (!vaultFile.isFile) return false
        val salt = try {
            android.util.Base64.decode(encodedSalt, android.util.Base64.NO_WRAP)
        } catch (_: IllegalArgumentException) {
            return false
        }
        val key = deriveKey(masterPassword, salt)
        return try {
            val decoded = decryptFile(key, vaultFile.readBytes())
            decodeItems(decoded)
            VaultSession.activate(key)
            true
        } catch (_: Exception) {
            false
        } finally {
            Arrays.fill(key, 0)
            Arrays.fill(masterPassword, '\u0000')
            Arrays.fill(salt, 0)
        }
    }

    @Synchronized
    fun load(): List<VaultItem> {
        val key = VaultSession.copyKey() ?: return emptyList()
        return try {
            decodeItems(decryptFile(key, vaultFile.readBytes()))
        } finally {
            Arrays.fill(key, 0)
        }
    }

    @Synchronized
    fun save(items: List<VaultItem>) {
        val key = VaultSession.copyKey() ?: error("Unlock autheNT before changing your vault.")
        try {
            writeEncryptedVault(key, encodeItems(items))
        } finally {
            Arrays.fill(key, 0)
        }
    }

    fun lock() = VaultSession.clear()

    private fun deriveKey(password: CharArray, salt: ByteArray): ByteArray {
        val parameters = Argon2Parameters.Builder(Argon2Parameters.ARGON2_id)
            .withVersion(Argon2Parameters.ARGON2_VERSION_13)
            .withIterations(ARGON2_ITERATIONS)
            .withMemoryAsKB(ARGON2_MEMORY_KIB)
            .withParallelism(ARGON2_PARALLELISM)
            .withSalt(salt)
            .build()
        return try {
            ByteArray(KEY_LENGTH).also { output ->
                Argon2BytesGenerator().apply { init(parameters) }.generateBytes(password, output)
            }
        } finally {
            parameters.clear()
        }
    }

    private fun writeEncryptedVault(key: ByteArray, plaintext: ByteArray) {
        val nonce = ByteArray(GCM_NONCE_LENGTH).also { SecureRandom().nextBytes(it) }
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.ENCRYPT_MODE, SecretKeySpec(key, "AES"), GCMParameterSpec(GCM_TAG_BITS, nonce))
        cipher.updateAAD(FILE_MAGIC)
        val encrypted = cipher.doFinal(plaintext)
        val output = FILE_MAGIC + nonce + encrypted
        val temporary = File(vaultFile.parentFile, "$VAULT_FILE_NAME.tmp")
        try {
            FileOutputStream(temporary).use { stream ->
                stream.write(output)
                stream.fd.sync()
            }
            try {
                Files.move(temporary.toPath(), vaultFile.toPath(), StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE)
            } catch (_: Exception) {
                Files.move(temporary.toPath(), vaultFile.toPath(), StandardCopyOption.REPLACE_EXISTING)
            }
        } finally {
            temporary.delete()
            Arrays.fill(plaintext, 0)
            Arrays.fill(output, 0)
            Arrays.fill(encrypted, 0)
            Arrays.fill(nonce, 0)
        }
    }

    private fun decryptFile(key: ByteArray, contents: ByteArray): ByteArray {
        require(contents.size > FILE_MAGIC.size + GCM_NONCE_LENGTH + GCM_TAG_BITS / 8) { "Vault file is incomplete." }
        require(contents.copyOfRange(0, FILE_MAGIC.size).contentEquals(FILE_MAGIC)) { "Vault file format is not recognized." }
        val nonceStart = FILE_MAGIC.size
        val nonce = contents.copyOfRange(nonceStart, nonceStart + GCM_NONCE_LENGTH)
        val encrypted = contents.copyOfRange(nonceStart + GCM_NONCE_LENGTH, contents.size)
        return try {
            Cipher.getInstance("AES/GCM/NoPadding").run {
                init(Cipher.DECRYPT_MODE, SecretKeySpec(key, "AES"), GCMParameterSpec(GCM_TAG_BITS, nonce))
                updateAAD(FILE_MAGIC)
                doFinal(encrypted)
            }
        } finally {
            Arrays.fill(nonce, 0)
            Arrays.fill(encrypted, 0)
            Arrays.fill(contents, 0)
        }
    }

    private fun encodeItems(items: List<VaultItem>): ByteArray {
        val root = JSONObject().put("schemaVersion", 1).put("items", JSONArray().apply {
            items.forEach { item ->
                put(
                    JSONObject()
                        .put("id", item.id)
                        .put("kind", item.kind.name)
                        .put("title", item.title)
                        .put("username", item.username)
                        .put("secret", item.secret)
                        .put("website", item.website)
                        .put("appSigningCertSha256", item.appSigningCertSha256)
                        .put("notes", item.notes)
                        .put("updatedAt", item.updatedAt)
                )
            }
        })
        return root.toString().toByteArray(Charsets.UTF_8)
    }

    private fun decodeItems(bytes: ByteArray): List<VaultItem> {
        return try {
            val root = JSONObject(String(bytes, Charsets.UTF_8))
            require(root.optInt("schemaVersion") == 1) { "This vault version is not supported." }
            val array = root.getJSONArray("items")
            buildList(array.length()) {
                for (index in 0 until array.length()) {
                    val item = array.getJSONObject(index)
                    add(
                        VaultItem(
                            id = item.getString("id"),
                            kind = EntryKind.valueOf(item.getString("kind")),
                            title = item.getString("title"),
                            username = item.optString("username", ""),
                            secret = item.getString("secret"),
                            website = item.optString("website", ""),
                            appSigningCertSha256 = item.optString("appSigningCertSha256", ""),
                            notes = item.optString("notes", ""),
                            updatedAt = item.optLong("updatedAt", 0L)
                        )
                    )
                }
            }
        } finally {
            Arrays.fill(bytes, 0)
        }
    }

    companion object {
        const val MIN_MASTER_PASSWORD_LENGTH = 12
        private const val PREFS_NAME = "authent_vault_metadata"
        private const val SALT_KEY = "argon2_salt"
        private const val VAULT_FILE_NAME = "authent-vault.bin"
        private const val SALT_LENGTH = 16
        private const val KEY_LENGTH = 32
        private const val GCM_NONCE_LENGTH = 12
        private const val GCM_TAG_BITS = 128
        private const val ARGON2_ITERATIONS = 3
        private const val ARGON2_MEMORY_KIB = 65_536
        private const val ARGON2_PARALLELISM = 1
        private val FILE_MAGIC = byteArrayOf(0x41, 0x4e, 0x54, 0x01)
    }
}

/** Process-memory-only key session. The vault locks after five inactive minutes. */
object VaultSession {
    private const val SESSION_TIMEOUT_MS = 5 * 60 * 1000L
    @Volatile private var sessionKey: ByteArray? = null
    @Volatile private var lastUseAt: Long = 0L

    @Synchronized
    fun activate(key: ByteArray) {
        clear()
        sessionKey = key.copyOf()
        lastUseAt = System.currentTimeMillis()
    }

    @Synchronized
    fun copyKey(): ByteArray? {
        val current = sessionKey ?: return null
        if (System.currentTimeMillis() - lastUseAt > SESSION_TIMEOUT_MS) {
            clear()
            return null
        }
        lastUseAt = System.currentTimeMillis()
        return current.copyOf()
    }

    @Synchronized
    fun isUnlocked(): Boolean {
        if (sessionKey == null) return false
        if (System.currentTimeMillis() - lastUseAt > SESSION_TIMEOUT_MS) {
            clear()
            return false
        }
        return true
    }

    @Synchronized
    fun clear() {
        sessionKey?.let { Arrays.fill(it, 0) }
        sessionKey = null
        lastUseAt = 0L
    }
}
