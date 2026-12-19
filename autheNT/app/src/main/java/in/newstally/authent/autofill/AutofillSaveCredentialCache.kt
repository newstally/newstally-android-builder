package com.newstally.authent.autofill

import com.newstally.authent.data.VaultItem
import java.util.UUID
import java.util.concurrent.ConcurrentHashMap

/**
 * Short-lived hand-off between the AutofillService and the in-app unlock
 * screen. Values remain only in app process memory, are never persisted, and
 * disappear if the process is killed.
 */
object AutofillSaveCredentialCache {
    private data class Pending(val item: VaultItem, val createdAt: Long)
    private const val EXPIRY_MS = 2 * 60 * 1000L
    private val pending = ConcurrentHashMap<String, Pending>()

    fun put(item: VaultItem): String {
        pruneExpired()
        val id = UUID.randomUUID().toString()
        pending[id] = Pending(item, System.currentTimeMillis())
        return id
    }

    fun take(id: String?): VaultItem? {
        if (id.isNullOrBlank()) return null
        pruneExpired()
        return pending.remove(id)?.item
    }

    private fun pruneExpired() {
        val cutoff = System.currentTimeMillis() - EXPIRY_MS
        pending.entries.removeIf { it.value.createdAt < cutoff }
    }
}
