package com.newstally.authent.importer

import com.newstally.authent.data.EntryKind
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class CsvCredentialImporterTest {
    @Test
    fun importsGooglePasswordManagerCsv() {
        val result = CsvCredentialImporter.parse(
            "name,url,username,password,note\n" +
                "\"Work, mail\",https://mail.example,person@example.com,\"p,ass\\\"word\",primary\n"
        )

        assertEquals(1, result.items.size)
        assertEquals(EntryKind.LOGIN, result.items.single().kind)
        assertEquals("Work, mail", result.items.single().title)
        assertEquals("person@example.com", result.items.single().username)
        assertEquals("p,ass\"word", result.items.single().secret)
        assertEquals("https://mail.example", result.items.single().website)
    }

    @Test
    fun skipsIncompleteRowsWithoutLosingValidRows() {
        val result = CsvCredentialImporter.parse(
            "title,username,password,url\n" +
                "First,user1,secret1,https://one.example\n" +
                "Second,user2,,https://two.example\n" +
                "Third,,secret3,\n"
        )

        assertEquals(1, result.items.size)
        assertEquals(2, result.skippedRows)
        assertTrue(result.items.single().secret == "secret1")
    }

    @Test(expected = IllegalArgumentException::class)
    fun requiresPasswordColumn() {
        CsvCredentialImporter.parse("name,username,url\nMail,user,https://mail.example\n")
    }
}
