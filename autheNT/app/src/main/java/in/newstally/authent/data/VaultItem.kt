package com.newstally.authent.data

import java.util.UUID

enum class EntryKind {
    LOGIN,
    TOTP
}

data class VaultItem(
    val id: String = UUID.randomUUID().toString(),
    val kind: EntryKind,
    val title: String,
    val username: String = "",
    val secret: String,
    val website: String = "",
    val appSigningCertSha256: String = "",
    val notes: String = "",
    val updatedAt: Long = System.currentTimeMillis()
)
