package com.newstally.authent.importer

import com.newstally.authent.data.EntryKind
import com.newstally.authent.data.VaultItem

data class CsvImportResult(
    val items: List<VaultItem>,
    val skippedRows: Int
)

/**
 * Imports common password-manager CSV exports (including Google Password Manager).
 * Parsing is RFC-4180-compatible for quoted commas, newlines and escaped quotes.
 * The source CSV is never written to disk by this importer.
 */
object CsvCredentialImporter {
    private const val MAX_CSV_CHARS = 5 * 1024 * 1024
    private const val MAX_ROWS = 5_000

    fun parse(csv: String): CsvImportResult {
        require(csv.isNotBlank()) { "The selected CSV file is empty." }
        require(csv.length <= MAX_CSV_CHARS) { "CSV is too large. Choose a file under 5 MB." }
        val rows = parseRows(csv)
        require(rows.size >= 2) { "The CSV has no credential rows." }
        require(rows.size <= MAX_ROWS + 1) { "CSV contains more than $MAX_ROWS rows." }

        val headers = rows.first().map(::normalizeHeader)
        val passwordIndex = headers.indexOfFirst { it in PASSWORD_HEADERS }
        val usernameIndex = headers.indexOfFirst { it in USERNAME_HEADERS }
        val nameIndex = headers.indexOfFirst { it in NAME_HEADERS }
        val urlIndex = headers.indexOfFirst { it in URL_HEADERS }
        val notesIndex = headers.indexOfFirst { it in NOTES_HEADERS }
        require(passwordIndex >= 0) { "CSV must contain a password column." }
        require(usernameIndex >= 0) { "CSV must contain a username or email column." }

        var skipped = 0
        val imported = ArrayList<VaultItem>()
        rows.drop(1).forEach { row ->
            val password = row.getOrNull(passwordIndex).orEmpty().trim()
            val username = row.getOrNull(usernameIndex).orEmpty().trim()
            val website = row.getOrNull(urlIndex).orEmpty().trim()
            val providedName = row.getOrNull(nameIndex).orEmpty().trim()
            val notes = row.getOrNull(notesIndex).orEmpty().trim()
            if (password.isBlank() || (username.isBlank() && website.isBlank())) {
                skipped++
            } else {
                val title = providedName.ifBlank {
                    website.removePrefix("https://").removePrefix("http://").trimEnd('/').ifBlank { username }
                }.take(120)
                imported += VaultItem(
                    kind = EntryKind.LOGIN,
                    title = title,
                    username = username,
                    secret = password,
                    website = website,
                    notes = notes
                )
            }
        }
        require(imported.isNotEmpty()) { "No usable credentials were found in this CSV." }
        return CsvImportResult(imported, skipped)
    }

    private fun normalizeHeader(value: String): String =
        value.trim().removePrefix("\uFEFF").lowercase().filter(Char::isLetterOrDigit)

    private fun parseRows(input: String): List<List<String>> {
        val result = ArrayList<List<String>>()
        var row = ArrayList<String>()
        val field = StringBuilder()
        var quoted = false
        var index = 0
        while (index < input.length) {
            val char = input[index]
            when {
                quoted && char == '"' && index + 1 < input.length && input[index + 1] == '"' -> {
                    field.append('"')
                    index++
                }
                char == '"' -> quoted = !quoted
                !quoted && char == ',' -> {
                    row += field.toString()
                    field.setLength(0)
                }
                !quoted && (char == '\n' || char == '\r') -> {
                    row += field.toString()
                    field.setLength(0)
                    if (row.any(String::isNotBlank)) result += row
                    row = ArrayList()
                    if (char == '\r' && index + 1 < input.length && input[index + 1] == '\n') index++
                }
                else -> field.append(char)
            }
            index++
        }
        require(!quoted) { "CSV contains an unclosed quoted field." }
        row += field.toString()
        if (row.any(String::isNotBlank)) result += row
        return result
    }

    private val PASSWORD_HEADERS = setOf("password", "secret", "passwd", "loginpassword")
    private val USERNAME_HEADERS = setOf("username", "user", "login", "loginusername", "email", "emailaddress", "accountname")
    private val NAME_HEADERS = setOf("name", "title", "account", "servicename")
    private val URL_HEADERS = setOf("url", "website", "site", "hostname", "domain", "loginuri", "uri")
    private val NOTES_HEADERS = setOf("note", "notes", "description")
}
