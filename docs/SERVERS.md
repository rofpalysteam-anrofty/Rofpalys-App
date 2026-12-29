# The servers - phone A, phone B, links, accounts

[← back to the README](../README.md) · [Bahasa Indonesia: ringkasan di README.id.md](../README.id.md)

Rofpalys has **two servers** that run the same program: `rofpalys server 1` (phone A, the phone in use) and `rofpalys server 2` (phone B, the second / backup phone).
Both are started in Termux (or on any Linux) after the [install](../README.md#termux--linux-with-git).

* **Both on:** every listener sees the songs of **both** phones in one library (a song of the other phone streams through the server you opened).
* **Only one on:** only the songs of that phone.
* **Accounts and profiles** are copied between the two, so one login works on both. Chat is not copied (it stays on the server it was written on).

## Commands

```
rofpalys server 1 [--lan] [--tunnel] [--daemon]    start phone A  (phone B: rofpalys server 2 ...; "rofpalys web" = server 1)
rofpalys server 1 add ADDRESS-OF-B KEY-OF-B        two phones: tell this one where the other is (the key is in the banner of the other one, only the first time)
rofpalys server 1 link ngrok|cloudflare|own ...    a FIXED public address for the APPS (the same after off and on again)
rofpalys server 1 link web ngrok|cloudflare|own ...    a SEPARATE fixed address for the WEB PAGE (browsers); "link web off" removes it
rofpalys server 1 link web quick                   a SEPARATE QUICK address for the web page (a second Cloudflare tunnel, new at every start)
rofpalys server 1 publish [token|check|now|off]    write the NEW address of every start into server.json of your GitHub, so the apps find it again
rofpalys server 1 notify email [YOU@gmail.com]     the Gmail that sends the mails (notice, recovery code, "account deleted"); no address = rofpalysteam@gmail.com (and: notify sms on)
rofpalys server 1 github USER/REPO                 where your apps are built (the download buttons) and where "Update" loads the newest files from
rofpalys server 1 update [check]                   load the newest files of that GitHub into this server (the same as Settings > About > Update in the app)
rofpalys server 1 account list | add | reset | delete | admin    the accounts ("admin NAME" lets that account press Update)
rofpalys server 1 users setup | list | show | delete | passwords    the private register "User account", locked with 3 passwords
rofpalys server 1 servers | key | remove | status | stop | --help
```

The window version has the same switches: menu `...` → **Web Player and Remote (browser)**.

## Two servers, step by step

1. Phone A: `rofpalys server 1 --tunnel`. Phone B: `rofpalys server 2 --tunnel`. Each prints its address and its **link key**.
2. On phone A: `rofpalys server 1 add ADDRESS-OF-B KEY-OF-B`. (B learns A's address by itself.) From then on both show `There are now 2 rofpalys servers activated !`.
3. Server A off, then on again (it may get a new address): start it again and, if the address changed, type it into the other one: `rofpalys server 2 add NEW-ADDRESS-OF-A` -
   **no key** is needed for a server that is already known. (Even without that, the other server learns the new address by itself the moment A is back and calls it.)
4. `rofpalys server 1 remove` forgets the other server; adding it again needs its key again.

The two servers talk only with **signed calls** (HMAC-SHA256 with a secret made from the link key; the key itself is never sent).
Plain `http://` between two phones on the same Wi-Fi is not encrypted; an `https` tunnel address is.

The banner of a running server (phone A, both servers on):

```
Rofpalys Web and Rofpalys App
Open :        http://127.0.0.1:8780   https://something.trycloudflare.com
Web mode :    On
App mode :    On
Add server :  https://address-of-the-other-server
There are now 2 rofpalys servers activated !
```

## In the app

The first screen of the app asks for the address of your server - or **both** addresses (phone A and phone B) separated by a space. The app keeps them and uses the one that answers;
when one phone is off it switches to the other by itself. When no server answers it shows *"Sorry, the server is not connected."* and keeps trying.
The app stores only the address(es) and the language - the account, library, playlists, likes and chat stay on the servers.

## A fixed address

A quick tunnel (`--tunnel`) gets a **new address every time it starts**, and the apps have to be given the new one. A fixed address stays the same after the server was off and on again:

```sh
rofpalys server 1 link ngrok my-domain.ngrok-free.dev [AUTHTOKEN]   # the domain of dashboard.ngrok.com > Domains
rofpalys server 1 link cloudflare music.your-domain.com [TOKEN]     # a Cloudflare tunnel + a hostname of your own domain
rofpalys server 1 link own https://your-address                     # you run the tunnel yourself (Tailscale Funnel, a router ...)
rofpalys server 1 --tunnel                                           # now the address is always the same
```

* **ngrok (free plan):** 1 GB of data and 20,000 requests per month, **one** domain per ngrok account (phone A and phone B = two ngrok accounts), and a one-time "Visit Site" page for browsers
  (the apps and the web page skip it by themselves). Music uses 1 GB quickly; when it is used up the address stops answering until next month. Needs a recent ngrok (`--url`); older ones use `--domain`, which the server tries as a fallback.
* **Cloudflare:** a tunnel and a hostname on a domain of your own (a domain costs money; the quick tunnel `--tunnel` without a domain is free but changes every time).
* Each phone has its **own** fixed address (A and B: two addresses); the apps keep both. Without a fixed address the app still finds the new one by itself as long as the *other* phone is on.

## One address for the app, another for the web page

Since 5.20 the **apps** and the **web page** can have **two different fixed addresses** on the same server - so the app talks to its server directly and a browser gets the page:

```sh
rofpalys server 1 link ngrok app-name.ngrok-free.dev            # the SERVER address: for the Android / Windows app (built into them, see below)
rofpalys server 1 link web ngrok web-name.ngrok-free.dev        # the WEB address: for browsers  (a second ngrok account, see below)
rofpalys server 1 link web cloudflare web.your-domain.com [TOKEN]   # or a second hostname of a Cloudflare tunnel
rofpalys server 1 link web off                                  # back to one address
```

* The server tells the two apart **by the address that was typed** (the `Host` header). On the **web address** only the page and its API answer (the calls of the apps - `/app/ping` and `/peer/*` - are not there).
  On the **server address** the apps get their page at once; a *browser* that opens it sees a small page "This address is for the Rofpalys app" with a button to the web address. The apps are recognised by
  their user agent (`RofpalysApp/…`), by `?app=android|windows` or by a cookie. `localhost` and the Wi-Fi address work as before.
* This is a **tidy-up, not a lock**: anybody who knows both addresses can still use both, and accounts and the library stay protected by the login, not by the address.
* **ngrok free:** one domain per ngrok account, so a separate web address needs a **second ngrok account** (and the quota of 1 GB / 20,000 requests a month is per account - good: music goes through
  the server address, the page through the web address). `link web ngrok DOMAIN` asks for the authtoken of that second account (typed hidden on the phone, never in a chat or a file you share).
  **Cloudflare:** one named tunnel can carry several hostnames, so a second hostname costs nothing extra; without a token of its own the web hostname simply uses the same tunnel.
* With a phone A and a phone B you get up to four addresses (A: server + web, B: server + web).

### A new address at every start - and the apps still find it (`publish`)

A quick Cloudflare address is **new at every start**. So that nobody has to be told, the server writes its addresses into [`server.json`](../server.json) of **your GitHub repository** by itself, and the apps read that file:

```sh
pkg install cloudflared                                           # once
rofpalys server 1 link web quick                                  # a second quick address for the web page (the first one, `link quick`, is the default)
rofpalys server 1 github USER/REPO                                # which repository (also used by the download buttons and the in-app Update)
rofpalys server 1 publish token                                   # the GitHub token that may write to it - typed hidden on the phone, never in a chat
rofpalys server 1 --tunnel                                        # at every start:  GitHub: published in USER/REPO/server.json: https://....trycloudflare.com
rofpalys server 1 publish check                                   # look at the token (nothing is changed): whose is it, may it write there - and if not, why (GitHub's own words)
rofpalys server 1 publish                                         # what is set up, what was published last, what GitHub shows now
rofpalys server 1 publish now                                     # publish again (bad network at the start, or the token was set afterwards)
```

* **What is written:** `server_1` / `server_2` (the SERVER address of phone A / B), `servers` (both, in order), `web` (the WEB address), `updated_N` (UTC time), `repo`. A commit that changes nothing is not made (a fixed address).
  The commit message holds `[skip ci]` and the workflow ignores `server.json`, so **nothing is built again**: the apps are built once, they only know the **name of the repository**
  (`RofpalysDefaults.repo`, written by `tools/sync_shell.py` from `GITHUB_REPOSITORY`) and look the address up when they open.
* **The token** (GitHub > Settings > Developer settings > Fine-grained tokens): *only that repository*, **Contents = Read and write**, nothing else. It is kept in `~/.config/rofpalys/web/private/github_token` (readable by you only),
  sent only to `api.github.com` in the `Authorization` header, never printed, never on a command line. `publish off` deletes it. (`ROFPALYS_GITHUB_TOKEN` in the environment works too.)
* **In the app:** it reads `https://raw.githubusercontent.com/USER/REPO/HEAD/server.json` (with a changing `?t=` because GitHub keeps that file in a cache for about 5 minutes), and the GitHub API when raw does not answer.
  All known addresses are asked at the same time; GitHub's address is tried first. **No server answers → "Sorry, the server is not connected." with the button Update**: it asks GitHub again (raw *and* the API, the newer one wins);
  without a press the app asks again every few seconds. An app that is already open when the server goes away shows the same screen after a few seconds, and moves to the new address by itself.
  An address that the person **typed** is never replaced by GitHub ("Use the built-in server" gives it back). Only `https://` addresses of the file are used.
* **`publish check`:** shows the account the token belongs to, the repository, and whether the token may write. The write is tried with a request that GitHub must refuse in any case (a wrong file version number;
  GitHub checks the permission first): *conflict* means "you may write", *forbidden* means "you may not", and GitHub's own message is shown. Nothing in the repository is changed. A write that GitHub refuses
  for a missing permission (HTTP 403) is tried **once** and the log shows GitHub's words; only "too many requests" and network problems are tried again.
* **Trust:** `server.json` is public, and **whoever can write to the repository decides where the apps connect**. Use 2FA, give the token only Contents of this one repository.
* Each start is one commit on `main` made by the token's account. Before you `git push` from a computer run `git pull --rebase`.
* **Honest:** quick tunnels have no guarantee from Cloudflare (for trying out; 200 simultaneous requests, no server-sent events). Tested with a fake `cloudflared` and a fake GitHub API (the publish, the address roles, the restart, a wrong token) and with the app logic in a browser
  (the new address, the button Update, GitHub not answering, a typed address); **not** with the real Cloudflare, the real GitHub write, or a real phone.

### The address inside the apps (nobody types a server name)

The Android and the Windows app are built with the **server address(es) inside** - the first screen is skipped. Put the **server addresses** (not the web address) in [`server.json`](../server.json)
(phone A first, phone B second, at most 4):

```json
{"servers": ["https://app-name-a.ngrok-free.dev", "https://app-name-b.ngrok-free.dev"]}
```

or set the repository variable `ROFPALYS_SERVERS` (*Settings → Secrets and variables → Actions → Variables*, separated by spaces, it wins over the file). The next build puts them in both apps.
Leave the list empty and the apps read the newest address from GitHub (`"repo"` in `server.json`, see above); without a repository they ask for an address on their first screen, as before. An app that has no server yet or cannot reach one still says *"Sorry, the server is not connected."* and keeps trying.

> **Honest note:** the Android app still shows the Rofpalys page in a WebView (a native rewrite of the whole player would be a different project) and the Windows app opens the page in an app window of the system browser.
> What changed is that they now talk to a **server address of their own**, remember it, and need no browser and no typing.

## Accounts

* Sign up / sign in with an **e-mail address (Gmail or any other) or a phone number** plus a password (8+ characters; the most common weak ones are refused). Passwords are stored as scrypt hashes, never as text.
  "Remember me" keeps the login on that device. **There is no access code** - only an account gets in.
* **The address / number is not verified.** "Sign up with Google" is not available.
* **Forgot password** (since 5.20): on the sign-in page *Forgot password?* → type the e-mail address → Rofpalys **e-mails a 6-digit code** (works 10 minutes, 5 tries, the code can be used once) →
  type the code and choose a **new password** → all other devices are signed out and a "your password was changed" mail is sent. This needs the Gmail sender below; without it the page says so and
  the owner can still do it by hand: `rofpalys server 1 account reset NAME [NEW-PASSWORD]`. Phone-number accounts have no SMS recovery (the owner resets them).
* `account delete NAME` removes an account (profile, likes, playlists, chat) **and e-mails the person "your account was deleted"**; `account list` shows them all (with the ID code and `[admin]`);
  `account add NAME-or-E-MAIL-or-PHONE` makes one (also on a closed server).
* **ID code (Rofpalys Chat):** every account has a **9-digit ID code** (shown as `482 913 756` in *Chat → Add contact*, with Copy and *New code*). Contacts are added by typing the code - there is no list of
  members to browse any more. Wrong codes are slowed down (8 wrong tries in 10 minutes). Old accounts got a code by themselves; *New code* makes another one if the old one was passed around.
* **There is no Premium** - every feature is for every account.
* Wrong passwords slow the account down after 5 tries; one network address can make 6 new accounts per hour.
* **With free registration anybody who has your address can make an account and listen to your library.** Use `--signup closed` when that is not what you want (then you make the accounts with `account add`) and do not hand the address to strangers.

### The mails (Gmail is the sender)

```sh
rofpalys server 1 notify email                    # the sender is rofpalysteam@gmail.com for now; asks for its Gmail "app password" (typed hidden)
rofpalys server 1 notify email YOU@gmail.com      # or your own Gmail (2-step verification on, myaccount.google.com/apppasswords)
rofpalys server 1 notify sms on                   # SMS through the SIM of this phone: pkg install termux-api + the Termux:API app
rofpalys server 1 notify test SOMEONE@gmail.com   # try it
```

Rofpalys never asks for the Gmail password of the **sender** anywhere but on the phone that sends. Gmail only works with an **app password** (not the normal password), which you make yourself at
`myaccount.google.com/apppasswords`; it is kept in `~/.config/rofpalys/notify.json` (readable by the owner only) and never leaves the phone. **Never type it in a chat, an issue or a file of the repository.**

Three kinds of mail go out, all **in English**:

1. **After sign-up:** "your Rofpalys account is now connected to this e-mail address" - a **notice**, nothing has to be answered, the account works at once and the address is **not verified** at sign-up.
2. **Forgot password:** the 6-digit code, and afterwards "your password was changed".
3. **Account deleted:** "your account was deleted".

At most one notice per address per day, 20 e-mails an hour and 20 SMS a day (every SMS is paid by your SIM). Without this setup nothing is sent and the page does not claim that it was.

## "User account" - the private register (only on the server)

```sh
rofpalys server 1 users setup        # you choose THREE passwords (typed hidden, at least 10 characters, all different)
rofpalys server 1 users              # list (needs the three passwords)    | users show NAME | users delete NAME | users passwords (change them)
```

The register is one file on the phone, `~/.config/rofpalys/web/private/user_account.vault`: for every account the name, e-mail address or phone number, the **IP address**, the **time of sign-up**, the browser / app and what happened
later (password changed, account deleted). It is **never sent to the web page, the app or the other phone**.

* **Three layers:** the running server holds only a *public* key, so it can **add** records but cannot read one. The private key (`user_account.key`) is locked three times, one password inside the next;
  reading or deleting needs **all three**. (X25519 sealed boxes + scrypt, standard library only.) **Keep a copy of `user_account.key`** (it is locked, a copy is safe): without it the register cannot be read when the phone is lost.
* **The people's passwords are not in it.** The accounts file keeps only a salted scrypt hash; nobody - not even the owner - can read a password. (A "register of usernames and passwords in plain text" would be unsafe for everybody and was
  deliberately not built; a forgotten password is solved by the e-mailed code.)
* `users delete NAME` deletes the **Rofpalys account itself** and e-mails the person that it was deleted; the record is erased.
* **Choose the three passwords yourself, on the phone.** Never type them in a chat, a screenshot or an issue - if they were ever shown to somebody, make new ones with `users passwords`.

## Update from GitHub - no new APK, nobody signs out

The owner pushes new files to the GitHub of the project; then, in the app or on the web page: **Settings → About → Update** (or `rofpalys server 1 update` on the phone):

1. It reads the newest `VERSION` from `https://raw.githubusercontent.com/USER/REPO/HEAD/VERSION` (the repository you set with `rofpalys server N github USER/REPO`) and says *up to date* or *a new version*.
2. **Update now** (only for an **admin** account: `rofpalys server 1 account admin NAME`; everybody else sees *only the owner can update*) downloads the repository as a zip, takes **only** the files of the page and the server
   (`termux/player/rofpalys_web`, `rofpalys_server_1`, `rofpalys_server_2`; no `apps/`, no hidden files, no scripts), checks them (size, names, every Python file must compile and be complete), writes only the files that changed,
   **backs up** what it replaces (`.rofpalys-update-backup/`, the last 3 are kept) and **restarts the server** by itself. A failed write is rolled back.
3. The page reloads with the new look and features. The **login stays** (it does not depend on the files that were replaced). Songs, accounts, playlists and the register are not touched.

What it **cannot** do: change the **native part of the apps** (the Java of the Android app, the Go of the Windows app: notification, permissions). The Settings page says *"the app itself is newer - download it"* when a new
APK is needed. A running tunnel (ngrok / Cloudflare) is closed and opened again during the restart - a fixed address stays the same. Also note: **Update runs code from your GitHub repository on your phone** - only
point it at a repository you control and keep its login safe (2-factor).

## The library is scanned by itself

*Scan library* is gone. Whenever somebody **opens the app or the page** (and when they come back after more than 5 minutes), the server looks for new songs **quietly in the background** - no notification, no toast,
at most once every 2 minutes. New music on the phone simply shows up.

## The Android permissions

The APK declares a **wide list of permissions** like a big music app does - **Notifications** (the media notification; asked when music plays), **Music and audio**, **Photos and videos**, **Nearby devices** (Bluetooth speakers / headsets),
**Microphone** and **Camera** - and deliberately **not** Contacts, Location or Phone: Rofpalys has no use for them and asking would only worry people (say so if you want them anyway).
Microphone and Camera are listed so Android shows them in the app's permission page; **no feature uses them today**.
*Declared is not the same as asked:* Android shows a permission dialog only when a feature actually needs it (today: notifications). If a feature needs more later, an update of the app asks then.
The **Output media** panel of Samsung (and the media panel of other phones) lists an app while it has a **media session that is playing**, and on Android 13+ usually only when the **notification permission** is allowed.
Rofpalys now sets up its media session more completely and has a *Media controls* row in Settings (General) that shows whether notifications are allowed and opens the right Android page - but this was **not yet tried on a real Samsung A07**.
