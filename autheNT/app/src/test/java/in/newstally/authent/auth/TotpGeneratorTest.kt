package com.newstally.authent.auth

import org.junit.Assert.assertEquals
import org.junit.Test

class TotpGeneratorTest {
    @Test
    fun rfc6238Sha1ReferenceVectorAt59Seconds() {
        val secret = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"
        assertEquals("94287082", TotpGenerator.generate(secret, epochSeconds = 59L, digits = 8))
    }

    @Test
    fun invalidBase32IsRejected() {
        assertEquals(false, TotpGenerator.isValidSecret("NOT-A-VALID-KEY!"))
    }
}
