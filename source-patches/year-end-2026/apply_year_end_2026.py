#!/usr/bin/env python3
from pathlib import Path
import shutil
import sys

root = Path(sys.argv[1]).resolve()

def replace_once(path, old, new, label):
    target = root / path
    source = target.read_text(encoding="utf-8")
    if source.count(old) != 1:
        raise SystemExit(f"{label}: expected one match in {path}, found {source.count(old)}")
    target.write_text(source.replace(old, new, 1), encoding="utf-8")

# Copy the reviewed native screen source from this public builder patch.
screen_src = Path(__file__).parent / "files" / "NativeYearEndEditionScreen.kt"
screen_dst = root / "native-android/app/src/main/java/in/newstally/app/ui/NativeYearEndEditionScreen.kt"
screen_dst.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(screen_src, screen_dst)

repo = "native-android/app/src/main/java/in/newstally/app/data/NewsTallyRepository.kt"
replace_once(repo,
'''    suspend fun archive(year: Int): List<NewsArticle> =
        getJson(mainApi, "/archive", mapOf("year" to year.toString(), "limit" to "100")).articleArray()

    suspend fun indiaMapNews(): List<NewsArticle> = withContext(Dispatchers.IO) {''',
'''    suspend fun archive(year: Int): List<NewsArticle> =
        getJson(mainApi, "/archive", mapOf("year" to year.toString(), "limit" to "100")).articleArray()

    suspend fun yearEndEdition2026(): List<NewsArticle> =
        getJson("https://updates.newstally.in", "/v1/edition/2026").articleArray()

    suspend fun indiaMapNews(): List<NewsArticle> = withContext(Dispatchers.IO) {''',
"repository archive API")

# Use the Worker update manifest first, preserving the old signed metadata URL as fallback.
updater = root / "native-android/app/src/main/java/in/newstally/app/update/NativeAppUpdater.kt"
source = updater.read_text(encoding="utf-8")
start = source.index("    suspend fun check(): NewsTallyUpdate? = withContext(Dispatchers.IO) {")
end = source.index("    suspend fun downloadAndInstall(update: NewsTallyUpdate)", start)
replacement = '''    suspend fun check(): NewsTallyUpdate? = withContext(Dispatchers.IO) {
        val metadataUrls = listOf(
            "https://updates.newstally.in/v1/app/latest",
            "https://newstally.in/apk/latest.json",
        )
        var lastFailure: Exception? = null
        for (metadataUrl in metadataUrls) {
            try {
                val request = Request.Builder()
                    .url(metadataUrl)
                    .header("Accept", "application/json")
                    .header("Cache-Control", "no-cache")
                    .build()
                val manifest = client.newCall(request).execute().use { response ->
                    if (!response.isSuccessful) throw IOException("Update check returned HTTP " + response.code + ".")
                    JSONObject(response.body?.string().orEmpty())
                }
                val versionCode = manifest.optLong("versionCode")
                val downloadUrl = manifest.optString("downloadUrl")
                val sha256 = manifest.optString("sha256").lowercase(Locale.US)
                val cert = manifest.optString("signingCertificateSha256").lowercase(Locale.US)
                if (manifest.optString("packageName") != "in.newstally.app" ||
                    versionCode <= 0 || !downloadUrl.startsWith("https://github.com/newstally/") ||
                    !sha256.matches(Regex("[a-f0-9]{64}")) || !cert.matches(Regex("[a-f0-9]{64}"))
                ) throw IOException("NewsTally update metadata failed validation.")
                return@withContext if (versionCode <= installedVersionCode()) null else NewsTallyUpdate(
                    version = manifest.optString("version"),
                    versionCode = versionCode,
                    downloadUrl = downloadUrl,
                    sha256 = sha256,
                    signingCertificateSha256 = cert,
                )
            } catch (cancelled: kotlinx.coroutines.CancellationException) {
                throw cancelled
            } catch (failure: Exception) {
                lastFailure = failure
            }
        }
        throw IOException("Could not reach a verified NewsTally update source.", lastFailure)
    }

'''
updater.write_text(source[:start] + replacement + source[end:], encoding="utf-8")

ui = "native-android/app/src/main/java/in/newstally/app/ui/NewsTallyApp.kt"
replace_once(ui,
'private enum class AppTab { HOME, LIVE, SEARCH, SHORTS, VIDEOS, WEATHER, EDUCATION, INDIA, ALERTS, INFO, HELP, ABOUT, BUG_REPORT, WEB_PAGE, COLLECTIONS, LIBRARY, TOPICS, WIDGETS, ASK, NOTIFICATIONS, PROFILE, AUTHENT, DAYBOOK, ARTICLE, AUTH, APPEARANCE, SETTINGS, ACCOUNT_EDIT }',
'private enum class AppTab { HOME, LIVE, SEARCH, SHORTS, VIDEOS, WEATHER, EDUCATION, INDIA, ALERTS, INFO, HELP, ABOUT, BUG_REPORT, WEB_PAGE, COLLECTIONS, LIBRARY, TOPICS, WIDGETS, ASK, NOTIFICATIONS, PROFILE, AUTHENT, DAYBOOK, YEAR_END, ARTICLE, AUTH, APPEARANCE, SETTINGS, ACCOUNT_EDIT }',
"app tab")
replace_once(ui,
'''                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 46.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("Daybook", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.DAYBOOK,
                        onClick = { navigateTo(AppTab.DAYBOOK) },
                        icon = { Icon(Icons.Outlined.MenuBook, contentDescription = null, modifier = Modifier.size(21.dp)) },
                    )
                    NavigationDrawerItem(''',
'''                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 46.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("Daybook", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.DAYBOOK,
                        onClick = { navigateTo(AppTab.DAYBOOK) },
                        icon = { Icon(Icons.Outlined.MenuBook, contentDescription = null, modifier = Modifier.size(21.dp)) },
                    )
                    NavigationDrawerItem(
                        modifier = Modifier.heightIn(min = 46.dp),
                        shape = CircleShape,
                        colors = drawerItemColors,
                        label = { NTText("2026 Year-End Edition", style = MaterialTheme.typography.bodyMedium) },
                        selected = tab == AppTab.YEAR_END,
                        onClick = { navigateTo(AppTab.YEAR_END) },
                        icon = { Icon(Icons.Outlined.AutoAwesome, contentDescription = null, modifier = Modifier.size(21.dp)) },
                    )
                    NavigationDrawerItem(''',
"drawer shortcut")
replace_once(ui,
'''                                    onOpenCollection = { mode -> collectionMode = mode; tab = AppTab.COLLECTIONS },
                                    onArticle = { item -> selectedArticle = item },''',
'''                                    onOpenCollection = { mode -> collectionMode = mode; tab = AppTab.COLLECTIONS },
                                    onOpenYearEnd = { pushTab(AppTab.YEAR_END) },
                                    onArticle = { item -> selectedArticle = item },''',
"expanded home callback")
replace_once(ui,
'''                                    onOpenCollection = { mode -> collectionMode = mode; tab = AppTab.COLLECTIONS },
                                    onArticle = { item ->
                                        selectedArticle = item''',
'''                                    onOpenCollection = { mode -> collectionMode = mode; tab = AppTab.COLLECTIONS },
                                    onOpenYearEnd = { pushTab(AppTab.YEAR_END) },
                                    onArticle = { item ->
                                        selectedArticle = item''',
"home callback")
replace_once(ui,
'''                            AppTab.ASK -> AskNewsTallyScreen(repository)
                            AppTab.COLLECTIONS -> NativeCollectionsScreen(''',
'''                            AppTab.YEAR_END -> NativeYearEndEditionScreen(repository) { item ->
                                selectedArticle = item
                                articleOrigin = AppTab.YEAR_END
                                tab = AppTab.ARTICLE
                            }
                            AppTab.ASK -> AskNewsTallyScreen(repository)
                            AppTab.COLLECTIONS -> NativeCollectionsScreen(''',
"year-end screen route")
replace_once(ui,
'''        tab == AppTab.ASK || tab == AppTab.NOTIFICATIONS || tab == AppTab.TOPICS || tab == AppTab.WIDGETS ||
        tab == AppTab.DAYBOOK || tab == AppTab.VIDEOS''',
'''        tab == AppTab.ASK || tab == AppTab.NOTIFICATIONS || tab == AppTab.TOPICS || tab == AppTab.WIDGETS ||
        tab == AppTab.DAYBOOK || tab == AppTab.YEAR_END || tab == AppTab.VIDEOS''',
"bottom-nav selected state")
replace_once(ui,
'''    onTopics: () -> Unit,
    onOpenCollection: (String) -> Unit,
    onArticle: (NewsArticle) -> Unit,''',
'''    onTopics: () -> Unit,
    onOpenCollection: (String) -> Unit,
    onOpenYearEnd: () -> Unit,
    onArticle: (NewsArticle) -> Unit,''',
"HomeScreen signature")
replace_once(ui,
'''            ) {
                item(key = "home-pulse-header") {
                    HomePulseHeader(''',
'''            ) {
                if (category == "All") {
                    item(key = "year-end-2026-promo") {
                        YearEndEditionPromoCard(
                            modifier = Modifier.padding(horizontal = 16.dp, vertical = 10.dp),
                            onClick = onOpenYearEnd,
                        )
                    }
                }
                item(key = "home-pulse-header") {
                    HomePulseHeader(''',
"Home promo entry")

# Extend the app's existing static locale dictionary with year-end copy.
translations = root / "native-android/app/src/main/java/in/newstally/app/ui/NativeStaticTranslations.kt"
ts = translations.read_text(encoding="utf-8")
marker = "    )\n\n    private data class DynamicTemplate("
entries = '''        "2026 Year-End Edition" to listOf(
            "২০২৬ বৰ্ষশেষৰ সংস্কৰণ", "২০২৬ বর্ষশেষ সংস্করণ", "२०२६ बोसोरनि जोबथा संस्करण", "२०२६ साल दा अंतिम संस्करण",
            "૨૦૨૬ વર્ષાંત આવૃત્તિ", "२०२६ वर्षांत संस्करण", "೨೦೨೬ ವರ್ಷಾಂತ್ಯದ ಆವೃತ್ತಿ", "۲۰۲۶ سالُک آخری ایڈیشن",
            "२०२६ वर्साच्या शेवटची आवृत्ती", "२०२६ वर्षांत संस्करण", "2026 വർഷാവസാന പതിപ്പ്", "२०२६ चहगी अरोइबा एडीशन",
            "२०२६ वर्षअखेर विशेषांक", "२०२६ वर्षान्त संस्करण", "୨୦୨୬ ବର୍ଷାନ୍ତ ସଂସ୍କରଣ", "२०२६ ਸਾਲ-ਅੰਤ ਐਡੀਸ਼ਨ",
            "२०२६ वर्षान्तसंस्करणम्", "᱒᱐᱒᱖ ᱥᱮᱨᱢᱟ ᱢᱩᱪᱟᱫ ᱮᱰᱤᱥᱚᱱ", "۲۰۲۶ سال جي پڄاڻي وارو ايڊيشن",
            "2026 ஆண்டு இறுதி பதிப்பு", "2026 సంవత్సరాంత ప్రత్యేక సంచిక", "۲۰۲۶ سال کے اختتام کا ایڈیشن",
        ),
        "Stories from the NewsTally 2026 archive" to listOf(
            "NewsTally ২০২৬ সংৰক্ষণৰ বাতৰিসমূহ", "NewsTally ২০২৬ আর্কাইভের খবর", "NewsTally २०२६ आर्काइभनि खबरफोर", "NewsTally २०२६ संग्रह च खबरां",
            "NewsTally ૨૦૨૬ આર્કાઇવની વાર્તાઓ", "NewsTally 2026 संग्रह की खबरें", "NewsTally 2026 ಸಂಗ್ರಹದ ಸುದ್ದಿಗಳು", "NewsTally ۲۰۲۶ آرکائیوٕک خبر",
            "NewsTally 2026 संग्रहांतल्यो खबर", "NewsTally २०२६ अभिलेखक समाचार", "NewsTally 2026 ആർക്കൈവിലെ വാർത്തകൾ", "NewsTally 2026 archive-gi news",
            "NewsTally २०२६ संग्रहातील बातम्या", "NewsTally २०२६ अभिलेखका समाचार", "NewsTally ୨୦୨୬ ଅଭିଲେଖର ଖବର", "NewsTally 2026 ਪੁਰਾਲੇਖ ਦੀਆਂ ਖ਼ਬਰਾਂ",
            "NewsTally २०२६ अभिलेखस्य वार्ताः", "NewsTally ᱒᱐᱒᱖ ᱟᱨᱠᱟᱭᱤᱵ ᱠᱷᱚᱵᱚᱨ", "NewsTally ۲۰۲۶ آرڪائيو جون خبرون",
            "NewsTally 2026 காப்பகச் செய்திகள்", "NewsTally 2026 ఆర్కైవ్ వార్తలు", "NewsTally 2026 آرکائیو کی خبریں",
        ),
        "Explore the 2026 archive" to listOf(
            "২০২৬ৰ সংৰক্ষণ চাওক", "২০২৬ সালের আর্কাইভ দেখুন", "२०२६ आर्काइभखौ नाय", "२०२६ संग्रह गी खोज करो",
            "૨૦૨૬ આર્કાઇવ જુઓ", "2026 का संग्रह देखें", "2026ರ ಸಂಗ್ರಹವನ್ನು ಅನ್ವೇಷಿಸಿ", "۲۰۲۶ آرکائیو وُچھِو",
            "2026 संग्रह पळयात", "२०२६ अभिलेख देखू", "2026 ആർക്കൈവ് കാണുക", "2026 archive yeng-u",
            "२०२६ संग्रह पहा", "२०२६ अभिलेख हेर्नुहोस्", "୨୦୨୬ ଅଭିଲେଖ ଦେଖନ୍ତୁ", "2026 ਪੁਰਾਲੇਖ ਵੇਖੋ",
            "२०२६ अभिलेखं पश्यतु", "᱒᱐᱒᱖ ᱟᱨᱠᱟᱭᱤᱵ ᱧᱮᱞ ᱢᱮ", "۲۰۲۶ آرڪائيو ڏسو",
            "2026 காப்பகத்தைப் பாருங்கள்", "2026 ఆర్కైవ్‌ను చూడండి", "۲۰۲۶ آرکائیو دیکھیں",
        ),
'''
if ts.count(marker) != 1:
    raise SystemExit("translation phrase-map insertion point was not unique")
ts = ts.replace(marker, entries + marker, 1)
hinglish_marker = "    private val hinglish = mapOf(\n"
if ts.count(hinglish_marker) != 1:
    raise SystemExit("Hinglish dictionary opening was not unique")
hinglish = '''        "2026 Year-End Edition" to "2026 Year-End Edition",
        "Stories from the NewsTally 2026 archive" to "NewsTally 2026 archive ki stories",
        "Explore the 2026 archive" to "2026 archive dekhein",
'''
ts = ts.replace(hinglish_marker, hinglish_marker + hinglish, 1)
translations.write_text(ts, encoding="utf-8")

# Assert critical native routes exist after patching.
patched_ui = (root / ui).read_text(encoding="utf-8")
if "NativeYearEndEditionScreen(repository)" not in patched_ui or "YearEndEditionPromoCard(" not in patched_ui:
    raise SystemExit("year-end route or Home promo is missing after patch")
print("Applied native 2026 edition, Home and drawer links, Worker archive/update clients, and app translations.")
