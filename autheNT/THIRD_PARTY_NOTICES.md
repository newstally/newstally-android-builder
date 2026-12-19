# Third-party component notices

autheNT uses third-party Android and Kotlin libraries. Those libraries are not relicensed by the NewsTally autheNT Software License. Their own copyright and license terms continue to apply.

The current Gradle dependency set includes:
- AndroidX / Jetpack libraries, including Compose, Activity, Lifecycle, Core and Biometric — Apache License 2.0.
- Bouncy Castle provider (bcprov-jdk18on) — Bouncy Castle License; see the upstream license text distributed with that artifact.
- Kotlin and Kotlin coroutines — Apache License 2.0.
- JUnit — Eclipse Public License 1.0.

The exact transitive dependency set may change between builds. A production release should generate and publish a complete machine-readable SBOM and the exact upstream license texts for all packaged dependencies. This summary is informational and is not a replacement for those upstream notices.
