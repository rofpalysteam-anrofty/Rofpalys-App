# Rofpalys for Android

A small Java app (about 25 KB of code): a WebView that shows **Rofpalys Web of your own server** (the phone that runs
`rofpalys server 1 --tunnel`), a "now playing" notification like a music app (Rofpalys logo, cover, a progress bar you can drag, previous / play-pause / next - also on the lock screen and for headsets; the music stops when the app is swiped away from the recent apps), and a
first screen (`../shell`, shared with the Windows app) where the server address is typed and where
"Sorry, the server is not connected." is shown when the server is off.

* Login, library, playlists and likes stay on the server: sign in with Gmail or phone number + password, the same account works on every device. There is **no access code**.
* With two phones you can type **both** addresses (phone A and phone B, separated by a space). The app keeps them and switches to the other one when one does not answer.
* The app has **no download place**: the apps are downloaded only from the web page of your server (the buttons there go to the Releases of your GitHub).
* The app keeps only the server address(es) and the language. Nothing is sent anywhere else.
* `minSdk 24` (Android 7.0), `targetSdk 34`. Needs no special permission except the notification (Android 13+).

## How the APK gets built (it is not built in the repository you downloaded)

| Way | What you need | Command |
|-----|---------------|---------|
| **GitHub Actions** (easiest, no tools) | your GitHub repository made from the folder `rofpalys_app` | push it; the workflow `.github/workflows/rofpalys-apps.yml` builds `Rofpalys.apk` into the **Release** (see the top README) |
| **Gradle / Android Studio** | Android SDK (platform 34, build-tools 34), JDK 17 | `cd android && gradle -ProfVersion=$(cat ../VERSION) assembleRelease` (copies `../shell` into the assets by itself) |
| **build_apk.py** (PC or Termux, no Gradle) | JDK 17+, `aapt2`, `d8`, `apksigner`, an `android.jar` (platform 26+) | `python3 android/build_apk.py` |

The Gradle build and the workflow are what GitHub runs for every Release (the APK of every version is built that way). The Java code was written without an Android SDK at hand,
so the build on GitHub is its real compiler: if a build fails, the log of the failed step says why.

The APK is signed with your own key when you add the two secrets described in [docs/SETUP.md](../docs/SETUP.md#keep-the-app-updatable-the-signing-key) (`python3 tools/make_keystore.py`). **Keep that key**:
Android only installs a new APK over the old one when the key is the same. Without it every build gets a throw-away key (the app still installs; an update asks you to remove the old app first).

## Install on the phone
Open the web page of your server → *App Rofpalys* → **Download APK** → open the file → allow "install unknown apps" for the browser once → Install.
(Android always asks for that one tap; no app can install itself silently.)
First start: type the address of the server (or open `rofpalys://connect?u=<address>`, which the web page offers as *Open in the app*).

## Files
```
app/src/main/AndroidManifest.xml      permissions, activity (+ rofpalys:// link), foreground media service
app/src/main/java/org/rofpalys/app/   MainActivity.java (WebView, bridge, navigation rules) · PlaybackService.java (notification, media session)
app/src/main/assets/shell/            first screen: a COPY of ../shell made at build time (not kept in git)
app/src/main/res/                     icons, theme, strings
build_apk.py                          SDK-tools build, no Gradle
build.gradle · settings.gradle · app/build.gradle   Gradle build
```

## Safety notes
* The WebView only shows the first screen and **your server address**; every other link opens in the normal browser.
* The JavaScript bridge (`RofpalysApp`) answers only to those two: the shell may save the addresses, the server page may send "now playing" and "change server".
* Cleartext (http) is allowed because a home Wi-Fi server has no certificate. A public tunnel address is always https.
