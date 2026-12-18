# Setup - your own GitHub, the signing key, new versions

[← back to the README](../README.md)

This repository builds the apps for you. These are the steps to run **your own copy** of it (replace `USER/REPO` by your repository).

## Put the project on your GitHub (once)

1. On github.com make a **new repository** (any name; public repositories build for free).
2. Put **everything of this project** into it - upload the files on the GitHub page, or:
   ```sh
   cd rofpalys_app
   git init -b main && git add . && git commit -m "Rofpalys apps"
   git remote add origin https://github.com/USER/REPO.git
   git push -u origin main
   ```
   The hidden folder **`.github/workflows/`** must be included (it is what builds the apps). When you upload on the web page, drag the folder `.github` too.
3. The push starts the workflow **Rofpalys apps** by itself (or: *Actions → Rofpalys apps → Run workflow*). After about 5 minutes the **Release** has
   `Rofpalys.apk`, `Rofpalys-Windows.zip` and `SHA256SUMS.txt`, with the notes of that version from [`CHANGELOG.md`](../CHANGELOG.md).
4. Tell your servers where it is (on each phone):
   ```sh
   rofpalys server 1 github USER/REPO      # phone B:  rofpalys server 2 github USER/REPO
   ```
   The download buttons of the web page then point to `https://github.com/USER/REPO/releases/latest/download/…`.

If *Actions* is disabled, open the **Actions** tab once and press *I understand my workflows, go ahead and enable them*. If the Release step fails with a permission error:
*Settings → Actions → General → Workflow permissions → Read and write permissions*.

## Make the project page look good (a few clicks on github.com)

* **About** (the gear next to *About* on the main page): a short description, a website (the address of your server, if it is fixed) and *Topics*, for example
  `music-player` `android` `termux` `self-hosted` `windows` `python`.
* **Settings → General → Social preview**: upload [`docs/social-preview.png`](social-preview.png) - it is the picture shown when the link is shared.
* **Settings → General**: if *Template repository* is ticked and you do not want that, untick it.
* The **Releases** box on the main page shows the newest version; every version has its own page with notes.

## Keep the app updatable: the signing key

Android installs a new APK **over** the old app only when both are signed with the **same key**. Without a key of yours, every build gets a throw-away key: the app installs fine,
but an update asks you to uninstall the old app first (your login stays on the server, nothing is lost).

```sh
python3 tools/make_keystore.py          # needs keytool (a JDK: Termux  pkg install openjdk-17)
```

It prints two values. Add them as repository secrets (*Settings → Secrets and variables → Actions*): `ROFPALYS_KEYSTORE_B64` and `ROFPALYS_KEYSTORE_PASSWORD`.
Keep `rofpalys-release.keystore` and `ROFPALYS-SECRETS.txt` safe and **never commit them** (`.gitignore` already excludes them). Never paste them in a chat or an issue.

## Making a new version

1. Change the number in [`VERSION`](../VERSION) (for example `5.20.0` - three numbers, `MAJOR.MINOR.PATCH`).
2. Add a section at the top of [`CHANGELOG.md`](../CHANGELOG.md), with exactly this kind of heading:
   ```
   ## [5.20.0] - 2026-12-31 - A short headline

   ### Added
   - ...
   ```
3. Push to `main`. The workflow builds the APK and the Windows zip, makes the Release **v5.20.0** with the notes from the changelog and the SHA-256 of the files, and marks it as *Latest*.
   The `…/releases/latest/download/…` links follow by themselves. Older versions that are in the changelog keep their own Release; their title and notes are tidied by the same run.

To see the notes before you push: `python3 tools/release_notes.py 5.20.0 --repo USER/REPO` (the title: `--title`; every version: `--list`).

A push without a new number builds the same version again and **replaces the files** of its Release - good for fixing a build, not for a new version.

## Build it without GitHub

| What | Needs | Command |
|------|-------|---------|
| Android (Gradle) | JDK 17, Android SDK (platform 34, build-tools 34) | `cd android && gradle -ProfVersion=$(cat ../VERSION) assembleRelease` (it copies `../shell` by itself) |
| Android (no Gradle) | JDK 17+, `aapt2`, `d8`, `apksigner`, an `android.jar` | `python3 android/build_apk.py` |
| Windows (from Linux / Termux / Windows) | Go 1.21+ and Python 3 | `python3 windows/build_windows.py --out dist` |

Details of the Android app: [android/README.md](../android/README.md).
