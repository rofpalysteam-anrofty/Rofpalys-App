# rofpalys_server_2 - the server of phone B

Phone B is the phone you keep: the **2nd / backup server**.

This folder is the **server program** (Python, standard library only, 3.8+). It serves the web page of the folder `../rofpalys_web/static`, streams the songs of this phone, keeps the accounts,
and - when the other server is added - shows the songs of **both** phones together. `rofpalys_server_1` and `rofpalys_server_2` are the same program: only
`rofpalys_web_role.py` (the number, the name "phone A" / "phone B") differs.

## Start

```sh
rofpalys server 2                 this phone only (http://127.0.0.1:8780)
rofpalys server 2 --lan           also the same Wi-Fi / hotspot
rofpalys server 2 --tunnel        a public https address (cloudflared quick tunnel, or the fixed one set with  link )
rofpalys server 2 --tunnel --daemon    in the background (log: ~/.cache/rofpalys/web.log)
rofpalys server 2 status | stop
```

Without the launcher: `python3 rofpalys_web_server.py start --tunnel` inside this folder (needs the Rofpalys modules next to it or in `~/.local/share/rofpalys`).

## The banner (what you see after the start)

```
Rofpalys Web and Rofpalys App
Open :        http://127.0.0.1:8780        https://....   (public)
Web mode :    On
App mode :    On
Add server :  _                              (the address of the other server, once it is added)
This server has been designated as a 2nd server, or backup server.   (a single server says: Only this server is activated.)
```

## Two servers

```sh
rofpalys server 2 add ADDRESS-OF-A KEY-OF-A      the key is in the banner of the other server (only the first time)
rofpalys server 2 key [new]                           the key of THIS server (the other phone needs it once)
rofpalys server 2 servers | remove                    who is added, online or not / forget the other one
```

Both on: the songs of both phones are one library; accounts and profiles are copied. One on: only its own songs. When this server was off and on again with a new address, tell the other one:
`rofpalys server 1 add NEW-ADDRESS-OF-B` (no key needed for a known server; the other server also learns the new address by itself when this one calls it).

## The rest

```sh
rofpalys server 2 account list | add NAME [PASSWORD] | reset NAME [PASSWORD] | delete NAME      the accounts (there is NO access code: only accounts get in)
rofpalys server 2 --signup open|closed                free sign-up (default) / only accounts you make
rofpalys server 2 notify email YOU@gmail.com          "your account is now connected to this Gmail"  (Gmail app password)   |   notify sms on   (SIM of this phone, Termux:API)
rofpalys server 2 link ngrok|cloudflare|own ...       a FIXED public address
rofpalys server 2 github USER/REPO                    the download buttons of the web page go to this GitHub (the apps are built there)
rofpalys server 2 --help                              everything
```

Settings and data are in `~/.config/rofpalys/` (not in this folder): `web.json`, `peers.json` (the link key + the other server), `notify.json`, accounts, profiles, chat.
Update the program with `rofpalys install` - your accounts and settings are never touched.
