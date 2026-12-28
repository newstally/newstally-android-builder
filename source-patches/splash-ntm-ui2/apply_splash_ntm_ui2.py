#!/usr/bin/env python3
"""Remove duplicate NewsTally bootstrap splash, keep system splash until ready, and add NTM UI 2.0 branding."""

from pathlib import Path
import shutil
import sys


def replace_exact(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{path}: expected 1 match for {label}, found {count}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_splash_ntm_ui2.py <private-repo-root>")

    repo = Path(sys.argv[1]).resolve()
    res = repo / "native-android" / "app" / "src" / "main" / "res"
    java_root = repo / "native-android" / "app" / "src" / "main" / "java" / "in" / "newstally" / "app"
    patch_dir = Path(__file__).resolve().parent

    # 1. Copy NTM UI 2.0 branding image (800x320 transparent RGBA -> 200dp x 80dp official Android 12+ spec)
    src_branding = patch_dir / "newstally_splash_branding.png"
    if not src_branding.is_file():
        raise SystemExit(f"Missing branding asset: {src_branding}")
    dst_branding = res / "drawable-nodpi" / "newstally_splash_branding.png"
    dst_branding.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src_branding, dst_branding)
    print(f"Copied {dst_branding.relative_to(repo)} ({dst_branding.stat().st_size} bytes)")

    # 2. Add values-v31/themes.xml and values-night-v31/themes.xml with android:windowSplashScreenBrandingImage
    v31_theme = """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="Theme.NewsTally.Splash" parent="Theme.SplashScreen">
        <item name="windowSplashScreenBackground">#FFFFFF</item>
        <item name="windowSplashScreenAnimatedIcon">@drawable/newstally_splash_logo</item>
        <item name="android:windowSplashScreenBrandingImage">@drawable/newstally_splash_branding</item>
        <item name="windowSplashScreenAnimationDuration">0</item>
        <item name="postSplashScreenTheme">@style/Theme.NewsTally</item>
    </style>
</resources>
"""
    for rel in ("values-v31/themes.xml", "values-night-v31/themes.xml"):
        target = res / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(v31_theme, encoding="utf-8")
        print(f"Wrote {target.relative_to(repo)}")

    # 3. Update MainActivity.kt to hold the system splash screen until settingsReady (with 3s safety cap)
    main_act = java_root / "MainActivity.kt"
    replace_exact(
        main_act,
        "import android.content.Intent\nimport android.os.Bundle\n",
        "import android.content.Intent\nimport android.os.Bundle\nimport android.os.Handler\nimport android.os.Looper\nimport java.util.concurrent.atomic.AtomicBoolean\n",
        "MainActivity imports",
    )
    replace_exact(
        main_act,
        """class MainActivity : AppCompatActivity() {
    private val destinationRequests = MutableStateFlow<String?>(null)
    private var destinationRequestId = 0L

    override fun onCreate(savedInstanceState: Bundle?) {
        installSplashScreen()
        super.onCreate(savedInstanceState)
        publishDestinationRequest(intent)
        runCatching { NativeWidgetRefreshWorker.schedule(applicationContext) }
        enableEdgeToEdge()
        setContent {
            NewsTallyApp(activity = this, destinationRequests = destinationRequests)
        }
    }""",
        """class MainActivity : AppCompatActivity() {
    private val destinationRequests = MutableStateFlow<String?>(null)
    private var destinationRequestId = 0L
    private val keepSplashOnScreen = AtomicBoolean(true)

    override fun onCreate(savedInstanceState: Bundle?) {
        val splashScreen = installSplashScreen()
        splashScreen.setKeepOnScreenCondition { keepSplashOnScreen.get() }
        super.onCreate(savedInstanceState)
        Handler(Looper.getMainLooper()).postDelayed({ keepSplashOnScreen.set(false) }, 3000L)
        publishDestinationRequest(intent)
        runCatching { NativeWidgetRefreshWorker.schedule(applicationContext) }
        enableEdgeToEdge()
        setContent {
            NewsTallyApp(
                activity = this,
                destinationRequests = destinationRequests,
                onSettingsReady = { keepSplashOnScreen.set(false) },
            )
        }
    }""",
        "MainActivity splash keep-on-screen wiring",
    )
    print(f"Updated {main_act.relative_to(repo)}")

    # 4. Update NewsTallyApp.kt to remove the duplicate NativeIconSplash screen and notify MainActivity
    app_kt = java_root / "ui" / "NewsTallyApp.kt"
    replace_exact(
        app_kt,
        """fun NewsTallyApp(
    activity: FragmentActivity,
    destinationRequests: StateFlow<String?>,
) {""",
        """fun NewsTallyApp(
    activity: FragmentActivity,
    destinationRequests: StateFlow<String?>,
    onSettingsReady: () -> Unit = {},
) {""",
        "NewsTallyApp signature",
    )
    replace_exact(
        app_kt,
        "        initialFeed = null\n        settingsReady = true\n    }",
        "        initialFeed = null\n        settingsReady = true\n        onSettingsReady()\n    }",
        "NewsTallyApp settingsReady callback",
    )
    replace_exact(
        app_kt,
        "                !settingsReady -> NativeIconSplash()\n",
        "                !settingsReady -> Box(modifier = Modifier.fillMaxSize().background(Color.White))\n",
        "NewsTallyApp remove duplicate NativeIconSplash call",
    )
    replace_exact(
        app_kt,
        """@Composable
private fun NativeIconSplash() {
    // Android's system splash already shows the official square NewsTally wordmark.
    // Keep this short settings bootstrap neutral; do not show the legacy red 3D N again.
    Box(
        modifier = Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background),
        contentAlignment = Alignment.Center,
    ) {
        // The system splash already shows the complete square NewsTally logo.
        // This tiny bootstrap state keeps the brand wordmark, never the old red N.
        NewsTallyWordmark(fontSize = 34.sp)
    }
}

""",
        "",
        "NewsTallyApp remove NativeIconSplash composable",
    )
    print(f"Updated {app_kt.relative_to(repo)}")
    print("Splash screen consolidation + NTM UI 2.0 branding patch applied cleanly.")


if __name__ == "__main__":
    main()
