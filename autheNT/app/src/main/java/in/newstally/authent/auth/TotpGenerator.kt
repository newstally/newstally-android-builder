package com.newstally.authent.auth

import java.nio.ByteBuffer
import java.util.Locale
import javax.crypto.Mac
import javax.crypto.spec.SecretKeySpec

/** RFC 6238 TOTP generator using RFC 4648 Base32 secrets. */
object TotpGenerator {
    private const val BASE32_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"

    fun generate(base32Secret: String, epochSeconds: Long = System.currentTimeMillis() / 1000L, digits: Int = 6, periodSeconds: Int = 30): String {
        require(digits in 6..8) { "TOTP digits must be between 6 and 8." }
        require(periodSeconds > 0) { "TOTP period must be positive." }
        val key = decodeBase32(base32Secret)
        require(key.isNotEmpty()) { "The authenticator secret is empty." }
        val message = ByteBuffer.allocate(8).putLong(epochSeconds / periodSeconds).array()
        val mac = Mac.getInstance("HmacSHA1")
        mac.init(SecretKeySpec(key, "HmacSHA1"))
        val hash = mac.doFinal(message)
        val offset = hash[hash.lastIndex].toInt() and 0x0f
        val binary = ((hash[offset].toInt() and 0x7f) shl 24) or
            ((hash[offset + 1].toInt() and 0xff) shl 16) or
            ((hash[offset + 2].toInt() and 0xff) shl 8) or
            (hash[offset + 3].toInt() and 0xff)
        val modulus = (1..digits).fold(1L) { value, _ -> value * 10L }
        return String.format(Locale.US, "%0" + digits + "d", binary.toLong() % modulus)
    }

    fun isValidSecret(secret: String): Boolean = runCatching { decodeBase32(secret).size >= 10 }.getOrDefault(false)

    private fun decodeBase32(value: String): ByteArray {
        val normalized = value.uppercase(Locale.US).replace(" ", "").replace("-", "").trimEnd('=')
        require(normalized.isNotEmpty()) { "Enter a Base32 setup key." }
        val output = ArrayList<Byte>()
        var buffer = 0
        var bitsLeft = 0
        normalized.forEach { character ->
            val digit = BASE32_ALPHABET.indexOf(character)
            require(digit >= 0) { "The setup key contains an invalid Base32 character." }
            buffer = (buffer shl 5) or digit
            bitsLeft += 5
            if (bitsLeft >= 8) {
                bitsLeft -= 8
                output.add(((buffer shr bitsLeft) and 0xff).toByte())
            }
        }
        return output.toByteArray()
    }
}
