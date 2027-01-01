# Every version as one zip

[Back to the README](../README.md) · [Bab 5 of the book: the story of every series (Bahasa Indonesia)](../docs/buku/05-seri-dan-zip.md)

Each file is a **full zip**: the whole Rofpalys of that version - the player, the web page, both servers and the code of the apps (`rofpalys_app/`) - in the layout that `sh rofpalys install` expects. 
Unzip it (it always starts with the folder `anrofty_rofpalys/`), go into that folder and run `sh rofpalys install` ([install guide](../docs/buku/04-pasang-dan-jalankan.md#42-memasang-rofpalys)).

| Version | Date | What it is | Files | Size | Download | SHA-256 |
|---|---|---|---:|---:|---|---|
| **5.21.0** | 2027-01-01 | Laut, steadier app, every version as a zip, the book | 232 | 2.19 MB | [rofpalys_5.21.0_full.zip](https://github.com/rofpalysteam-anrofty/Rofpalys-App/raw/main/zips/rofpalys_5.21.0_full.zip) | `4ed38f4605868915...` |
| **5.20.4** | 2026-12-29 | `publish check`: why GitHub says no | 218 | 2.13 MB | [rofpalys_5.20.4_full.zip](https://github.com/rofpalysteam-anrofty/Rofpalys-App/raw/main/zips/rofpalys_5.20.4_full.zip) | `6eceebebfab8ca90...` |
| **5.20.3** | 2026-12-28 | Cloudflare address at every start, written to GitHub | 218 | 2.12 MB | [rofpalys_5.20.3_full.zip](https://github.com/rofpalysteam-anrofty/Rofpalys-App/raw/main/zips/rofpalys_5.20.3_full.zip) | `ed96b2e9526b91f2...` |
| **5.20.2** | 2026-12-27 | server address really inside the APK | 216 | 2.10 MB | [rofpalys_5.20.2_full.zip](https://github.com/rofpalysteam-anrofty/Rofpalys-App/raw/main/zips/rofpalys_5.20.2_full.zip) | `40cd86e93297cbfb...` |
| **5.20.1** | 2026-12-27 | server address built into the apps | 216 | 2.10 MB | [rofpalys_5.20.1_full.zip](https://github.com/rofpalysteam-anrofty/Rofpalys-App/raw/main/zips/rofpalys_5.20.1_full.zip) | `2bed90969d9f76c5...` |
| **5.20.0** | 2026-12-27 | Aurora, two addresses, Gmail mails, Update | 214 | 2.10 MB | [rofpalys_5.20.0_full.zip](https://github.com/rofpalysteam-anrofty/Rofpalys-App/raw/main/zips/rofpalys_5.20.0_full.zip) | `091d8ab756f9e69f...` |
| **5.19.0** | 2026-12-18 | media notification, background playback | 190 | 1.39 MB | [rofpalys_5.19.0_full.zip](https://github.com/rofpalysteam-anrofty/Rofpalys-App/raw/main/zips/rofpalys_5.19.0_full.zip) | `619f7f7249b5e5c6...` |
| **5.18.0** | 2026-12-16 | first release: apps, two servers, accounts | 185 | 1.37 MB | [rofpalys_5.18.0_full.zip](https://github.com/rofpalysteam-anrofty/Rofpalys-App/raw/main/zips/rofpalys_5.18.0_full.zip) | `ef806430b420de0d...` |

The complete SHA-256 of every file is in [`SHA256SUMS.txt`](SHA256SUMS.txt). Check a download with:

```sh
sha256sum rofpalys_5.21.0_full.zip      # compare with SHA256SUMS.txt
unzip -t rofpalys_5.21.0_full.zip         # every file must say OK
```

## Where are 5.9 - 5.17?

Not here, and that is deliberate. This repository was created in mid-December 2026, when 5.18.0 was released. The code of the series **5.9 to 5.17.0** was never committed to it, so there is no tag to rebuild from, and a zip made now and named "5.9" would be untrue. Their story (what each series did and how) is in [chapter 5 of the book](../docs/buku/05-seri-dan-zip.md). If the developer still has the old zips, they can be added under `zips/arsip/` with a note "archive, not rebuilt".

## How these zips were made

* **5.18.0 - 5.20.4** were **rebuilt from the code of their Git tags** (`python3 tools/build_full_zip.py --ref vX.Y.Z`). The content is exactly the code of that tag in the usual layout. They are *not* the very same bytes as the zips once sent in a chat (the files are the same; the order and timestamps of the entries can differ).
* **5.21.0** was built from the working tree that became the commit of 5.21.0. The Release of 5.21.0 also carries a full zip built by the workflow from the same commit: the **files inside are identical**, the bytes of the zip may differ (timestamps), so compare the contents, not the file hash, between the two.
* Zips are **deterministic**: the timestamps come from the commit and the order is fixed, so building the same code twice gives the same file.
* Build one yourself: `python3 tools/build_full_zip.py` (the current folder), `--ref TAG` (a tag) or `--all-tags`. It also updates `SHA256SUMS.txt`.
* This folder is ignored by the build workflow (`paths-ignore`), so adding a zip here never builds the apps again.

## Which one should I use?

* **Installing Rofpalys now:** the newest (5.21.0).
* **Going back** because something changed: the version before it; but an old server cannot read the settings of a newer page, and **Update** from GitHub always moves to what the repository holds.
* **Studying** how a series looked: pick that version and read [`CHANGELOG.md`](../CHANGELOG.md) next to it.
