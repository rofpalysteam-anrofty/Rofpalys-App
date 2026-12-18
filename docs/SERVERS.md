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
rofpalys server 1 link ngrok|cloudflare|own ...    a FIXED public address (the same after off and on again)
rofpalys server 1 notify email YOU@gmail.com       the message "your account is now connected to this Gmail / phone number" (and: notify sms on)
rofpalys server 1 github USER/REPO                 where your apps are built (the download buttons of the web page)
rofpalys server 1 account list | add | reset | delete    the accounts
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

## Accounts

* Sign up / sign in with an **e-mail address (Gmail or any other) or a phone number** plus a password (8+ characters; the most common weak ones are refused). Passwords are stored as scrypt hashes, never as text.
  "Remember me" keeps the login on that device. **There is no access code** - only an account gets in.
* **The address / number is not verified.** "Sign up with Google" is not available.
* **Forgot password** is handled by the owner of the phone: `rofpalys server 1 account reset NAME [NEW-PASSWORD]` (a new password is made and shown when you leave it out); `account delete NAME` removes an account and its profile;
  `account list` shows them all; `account add NAME-or-E-MAIL-or-PHONE` makes one (also on a closed server).
* Wrong passwords slow the account down after 5 tries; one network address can make 6 new accounts per hour.
* **With free registration anybody who has your address can make an account and listen to your library.** Use `--signup closed` when that is not what you want (then you make the accounts with `account add`) and do not hand the address to strangers.

### The sign-up notice ("your account is now connected to this Gmail / phone number")

```sh
rofpalys server 1 notify email YOU@gmail.com      # asks for a Gmail "app password" (2-step verification on, myaccount.google.com/apppasswords)
rofpalys server 1 notify sms on                   # SMS through the SIM of this phone: pkg install termux-api + the Termux:API app
rofpalys server 1 notify test SOMEONE@gmail.com   # try it
```

It is only a **notice** - nothing has to be answered and the account works at once; the address / number is **not verified**. At most one notice per address per day, 20 e-mails an hour and 20 SMS a day
(every SMS is paid by your SIM). Without this setup nothing is sent and the page does not claim that it was.
