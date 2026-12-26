# -*- coding: utf-8 -*-
# Rofpalys Web - the notice "your account is now connected to this Gmail / phone number"
# Copyright (C) 2026 rofpalys-nagiryu
# License: GPL-3.0-or-later  (see: rofpalys --license)
"""Mails and messages of Rofpalys, all sent by a background thread (signing up / asking for a code never waits for the mail server):

  * after sign-up:      ONE short NOTICE "your Rofpalys account is now connected to this e-mail address / phone number" (nobody has to answer it; the account works at once; the address is not verified)
  * forgot password:    the recovery code (6 digits, 10 minutes, 5 tries) and later "your password was changed"
  * account deleted:    "your account was deleted"
  * e-mail: through an SMTP account of the owner (for Gmail: smtp.gmail.com, the Gmail address and an "app password"). The owner sets it once, on the phone:
            rofpalys server 1 notify email [ME@gmail.com]          (asks for the app password, hidden; no address = DEFAULT_SENDER; every e-mail is in English)
  * SMS:    through the SIM of THIS phone with Termux:API (pkg install termux-api + the Termux:API app + the SMS permission):
            rofpalys server 1 notify sms on                        (every SMS is paid by the SIM of this phone: at most 20 a day)
Nothing is sent when nothing is set up (the page then does not claim that a message was sent). The settings live in ~/.config/rofpalys/notify.json (readable by the owner only).
Safety: no message ever holds a password; one notice per address / number and day, at most 20 e-mails an hour and 20 SMS a day. Standard library only (smtplib)."""
import json
import os
import re
import shutil
import smtplib
import ssl
import subprocess
import threading
import time
from email.message import EmailMessage
from email.utils import formatdate, make_msgid

import rofpalys_web_config as CF

FILE = os.path.join(CF.CONFIG_DIR, "notify.json")
DEFAULT = {"email": {"host": "", "port": 587, "user": "", "password": "", "from": "", "security": "starttls"}, "sms": {"on": False}}
LANGS = ("en", "id", "de", "ja", "ru", "zh")
DEFAULT_SENDER = "rofpalysteam@gmail.com"                    # the Gmail of the Rofpalys team sends the mails for now (`notify email` without an address uses it)
PER_ADDRESS = 24 * 3600                                      # one message per address / number and day
EMAIL_PER_HOUR, SMS_PER_DAY = 20, 20
CODE_MINUTES = 10                                            # how long a recovery code works (rofpalys_web_accounts.CODE_TTL)

# subject, e-mail body, SMS. {name} {ident} {url}
TEXT = {
    "en": ("Your Rofpalys account is connected",
           "Hello {name},\n\nYour Rofpalys account is now connected to this e-mail address ({ident}).\n{where}\nIf this was not you, just ignore this message: nobody can sign in without the password, and the owner of the server can remove the account.\n\nRofpalys",
           "Rofpalys: your account is now connected to this phone number.{where} Not you? Ignore this message."),
    "id": ("Akun Rofpalys kamu sudah terhubung",
           "Halo {name},\n\nAkun Rofpalys kamu sekarang sudah terhubung ke alamat e-mail ini ({ident}).\n{where}\nKalau ini bukan kamu, abaikan saja pesan ini: tidak ada yang bisa masuk tanpa kata sandi, dan pemilik server bisa menghapus akunnya.\n\nRofpalys",
           "Rofpalys: akunmu sudah terhubung ke nomor HP ini.{where} Bukan kamu? Abaikan pesan ini."),
    "de": ("Dein Rofpalys-Konto ist verbunden",
           "Hallo {name},\n\nDein Rofpalys-Konto ist jetzt mit dieser E-Mail-Adresse ({ident}) verbunden.\n{where}\nWenn du das nicht warst, ignoriere diese Nachricht einfach: Ohne Passwort kann sich niemand anmelden, und der Besitzer des Servers kann das Konto entfernen.\n\nRofpalys",
           "Rofpalys: Dein Konto ist jetzt mit dieser Telefonnummer verbunden.{where} Nicht du? Ignoriere diese Nachricht."),
    "ja": ("Rofpalys アカウントが接続されました",
           "{name} さん\n\nあなたの Rofpalys アカウントがこのメールアドレス（{ident}）に接続されました。\n{where}\n心当たりがない場合は、このメッセージを無視してください。パスワードがなければ誰もログインできず、サーバーの所有者はアカウントを削除できます。\n\nRofpalys",
           "Rofpalys: アカウントがこの電話番号に接続されました。{where} 心当たりがなければ無視してください。"),
    "ru": ("Ваш аккаунт Rofpalys подключён",
           "Здравствуйте, {name}!\n\nВаш аккаунт Rofpalys теперь подключён к этому адресу e-mail ({ident}).\n{where}\nЕсли это были не вы, просто проигнорируйте письмо: без пароля никто не войдёт, а владелец сервера может удалить аккаунт.\n\nRofpalys",
           "Rofpalys: ваш аккаунт подключён к этому номеру телефона.{where} Не вы? Игнорируйте это сообщение."),
    "zh": ("你的 Rofpalys 账号已连接",
           "你好 {name}，\n\n你的 Rofpalys 账号已连接到此电子邮箱（{ident}）。\n{where}\n如果不是你本人操作，请忽略这封邮件：没有密码任何人都无法登录，服务器所有者也可以删除该账号。\n\nRofpalys",
           "Rofpalys：你的账号已连接到此手机号。{where} 不是你？请忽略此消息。"),
}
WHERE = {"en": "Server: ", "id": "Server: ", "de": "Server: ", "ja": "サーバー: ", "ru": "Сервер: ", "zh": "服务器："}


def compose(kind, lang, name, ident, url=""):
    """-> (subject, body) for an e-mail, or ("", text) for an SMS."""
    lang = "en" if kind == "email" else lang                  # every e-mail is in English (the SMS follows the language of the person)
    lang = lang if lang in TEXT else "en"
    subj, mail, sms = TEXT[lang]
    where = (WHERE[lang] + url) if url else ""
    nm = re.sub(r"[\r\n]+", " ", str(name or ""))[:40]
    if kind == "email":
        return subj, mail.format(name=nm, ident=ident, where=where + "\n" if where else "")
    return "", sms.format(name=nm, ident=ident, where=(" " + where) if where else "")


def compose_code(kind, name, code, minutes):
    """-> (subject, body): the recovery code of "Forgot password" (English). SMS: ("", text)."""
    nm = re.sub(r"[\r\n]+", " ", str(name or ""))[:40] or "there"
    if kind == "email":
        return ("Your Rofpalys code: %s" % code,
                "Hello %s,\n\nUse this code to choose a new password for your Rofpalys account:\n\n    %s\n\nIt works for %d minutes. If you did not ask for it, ignore this message: "
                "your password has not been changed and nobody can use this code without this e-mail.\n\nRofpalys" % (nm, code, minutes))
    return "", "Rofpalys code: %s (works %d minutes). Not you? Ignore this message." % (code, minutes)


def compose_changed(kind, name):
    """-> (subject, body): "your password was changed" (English)."""
    nm = re.sub(r"[\r\n]+", " ", str(name or ""))[:40] or "there"
    if kind == "email":
        return ("Your Rofpalys password was changed",
                "Hello %s,\n\nThe password of your Rofpalys account was just changed with a code that was sent to this e-mail. All other devices have been signed out.\n"
                "If this was not you, use \"Forgot password?\" on the sign-in page again and tell the owner of the server.\n\nRofpalys" % nm)
    return "", "Rofpalys: your password was just changed. Not you? Use Forgot password again."


def _clean(d):
    out = {"email": dict(DEFAULT["email"]), "sms": dict(DEFAULT["sms"])}
    if isinstance(d, dict):
        e = d.get("email")
        if isinstance(e, dict):
            for k in ("host", "user", "password", "from"):
                if isinstance(e.get(k), str):
                    out["email"][k] = e[k][:200]
            if isinstance(e.get("port"), int) and 1 <= e["port"] <= 65535:
                out["email"]["port"] = e["port"]
            if e.get("security") in ("starttls", "ssl", "none"):
                out["email"]["security"] = e["security"]
        s = d.get("sms")
        if isinstance(s, dict):
            out["sms"]["on"] = bool(s.get("on"))
    return out


def load():
    try:
        with open(FILE, "r", encoding="utf-8") as f:
            return _clean(json.load(f))
    except (OSError, ValueError):
        return _clean(None)


def save(d):
    try:
        os.makedirs(os.path.dirname(FILE), exist_ok=True)
        tmp = FILE + ".tmp"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(_clean(d), f, indent=1)
        os.chmod(tmp, 0o600)
        os.replace(tmp, FILE)
        return True
    except OSError:
        return False


def compose_deleted(kind, name, by="owner"):
    """-> (subject, body): "your account was deleted" (English). by = "you" (in the app) | "owner" (the owner of the server). SMS: ("", text)."""
    nm = re.sub(r"[\r\n]+", " ", str(name or ""))[:40] or "there"
    who = "at your request" if by == "you" else "by the owner of the server"
    if kind == "email":
        return ("Your Rofpalys account was deleted",
                "Hello %s,\n\nYour Rofpalys account was deleted %s. Its favourites, playlists, history, settings and chat messages on that server were removed, and every device was signed out.\n"
                "If you did not expect this, please contact the owner of the server. You can make a new account there at any time.\n\nRofpalys" % (nm, who))
    return "", "Rofpalys: your account was deleted %s. Not expected? Contact the owner of the server." % who


def email_ready(c):
    e = c["email"]
    return bool(e["host"] and e["user"] and e["password"])


def sms_ready(c):
    return bool(c["sms"]["on"])


def status():
    """What is set up (for the banner and `notify`): {"email": address or "", "sms": bool, "sms_tool": bool}."""
    c = load()
    return {"email": c["email"]["user"] if email_ready(c) else "", "host": c["email"]["host"], "port": c["email"]["port"], "sms": sms_ready(c), "sms_tool": bool(shutil.which("termux-sms-send"))}


def send_email(c, to, subject, body, timeout=25):
    """-> (True, "") or (False, reason without secrets)."""
    e = c["email"]
    if not email_ready(c):
        return False, "e-mail is not set up"
    msg = EmailMessage()
    msg["From"] = e["from"] or e["user"]
    msg["To"] = to
    msg["Subject"] = subject
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain=(e["user"].split("@", 1)[1] if "@" in e["user"] else "rofpalys.local"))
    msg["Auto-Submitted"] = "auto-generated"
    msg.set_content(body)
    try:
        ctx = ssl.create_default_context()
        if e["security"] == "ssl":
            srv = smtplib.SMTP_SSL(e["host"], e["port"], timeout=timeout, context=ctx)
        else:
            srv = smtplib.SMTP(e["host"], e["port"], timeout=timeout)
        with srv:
            srv.ehlo()
            if e["security"] == "starttls":
                srv.starttls(context=ctx)
                srv.ehlo()
            srv.login(e["user"], e["password"])
            srv.send_message(msg)
        return True, ""
    except smtplib.SMTPAuthenticationError:
        return False, "the mail server refused the login (for Gmail use an app password)"
    except (smtplib.SMTPException, OSError, ssl.SSLError) as ex:
        return False, type(ex).__name__ + ": " + str(ex)[:120].replace(e["password"], "***")


def check_login(c, timeout=20):
    """Connect + log in, send nothing. -> (True, "") or (False, reason)."""
    e = c["email"]
    if not email_ready(c):
        return False, "e-mail is not set up"
    try:
        ctx = ssl.create_default_context()
        srv = smtplib.SMTP_SSL(e["host"], e["port"], timeout=timeout, context=ctx) if e["security"] == "ssl" else smtplib.SMTP(e["host"], e["port"], timeout=timeout)
        with srv:
            srv.ehlo()
            if e["security"] == "starttls":
                srv.starttls(context=ctx)
                srv.ehlo()
            srv.login(e["user"], e["password"])
        return True, ""
    except smtplib.SMTPAuthenticationError:
        return False, "the mail server refused the login (for Gmail use an app password, not the Gmail password)"
    except (smtplib.SMTPException, OSError, ssl.SSLError) as ex:
        return False, type(ex).__name__ + ": " + str(ex)[:120].replace(e["password"], "***")


def send_sms(number, text, timeout=30):
    """Through Termux:API: the SIM of this phone."""
    tool = shutil.which("termux-sms-send")
    if not tool:
        return False, "termux-sms-send is missing (pkg install termux-api, and install the Termux:API app)"
    if not re.fullmatch(r"\+?\d{6,17}", str(number)):
        return False, "bad number"
    try:
        r = subprocess.run([tool, "-n", str(number), text], capture_output=True, timeout=timeout, text=True)
        if r.returncode != 0:
            return False, ("termux-sms-send failed: " + (r.stderr or r.stdout or "").strip()[:120])
        return True, ""
    except (OSError, subprocess.SubprocessError) as ex:
        return False, type(ex).__name__


def notice_now(kind, ident, subject, body):
    """Send one message right now (for the commands of the owner, which have no background thread). -> ("email" | "sms" | "", ok, reason)."""
    c = load()
    if kind == "email" and email_ready(c):
        ok, why = send_email(c, ident, subject, body)
        return "email", ok, why
    if kind == "phone" and sms_ready(c):
        ok, why = send_sms(ident, body)
        return "sms", ok, why
    return "", False, "e-mail / SMS is not set up (notify)"


class Notifier:
    def __init__(self, log=lambda *a: None):
        self.log = log
        self.lock = threading.Lock()
        self.last = {}                                       # recipient -> time of the last message
        self.hour = []                                       # times of e-mails
        self.day = []                                        # times of SMS
        self.q = []
        self.cv = threading.Condition(self.lock)
        threading.Thread(target=self._worker, name="notify", daemon=True).start()

    def plan(self, kind):
        """"email" | "sms" | "" : what would be used for an account of this kind right now."""
        c = load()
        if kind == "email" and email_ready(c):
            return "email"
        if kind == "phone" and sms_ready(c):
            return "sms"
        return ""

    def connected(self, kind, ident, name, lang="en", url=""):
        """Queue the notice. -> "email" | "sms" | "" (nothing set up) | "limit" (too many / already sent today). Never blocks, never raises."""
        try:
            how = self.plan(kind)
            if not how:
                return ""
            now = time.time()
            with self.lock:
                self.hour = [t for t in self.hour if now - t < 3600]
                self.day = [t for t in self.day if now - t < 86400]
                if now - self.last.get(ident, 0) < PER_ADDRESS or (how == "email" and len(self.hour) >= EMAIL_PER_HOUR) or (how == "sms" and len(self.day) >= SMS_PER_DAY):
                    return "limit"
                self.last[ident] = now
                (self.hour if how == "email" else self.day).append(now)
                if len(self.last) > 2000:
                    for k in sorted(self.last, key=self.last.get)[:1000]:
                        self.last.pop(k, None)
                self.q.append((how, ident, name, lang, url, "", ""))
                self.cv.notify()
            return how
        except Exception as ex:                              # a notice must never break a sign-up
            self.log("notify: %r" % (ex,))
            return ""

    def code(self, kind, ident, name, code, minutes=10):
        """Queue the recovery code. -> "email" | "sms" | "" (nothing set up) | "limit". The same hourly / daily caps as the notices; no once-a-day rule (the account module has its own gap)."""
        return self._later("code", kind, ident, name, code)

    def changed(self, kind, ident, name):
        """Queue "your password was changed"."""
        return self._later("changed", kind, ident, name, "")

    def deleted(self, kind, ident, name, by="you"):
        """Queue "your account was deleted"."""
        return self._later("deleted", kind, ident, name, by)

    def _later(self, mode, kind, ident, name, code):
        try:
            how = self.plan(kind)
            if not how:
                return ""
            now = time.time()
            with self.lock:
                self.hour = [t for t in self.hour if now - t < 3600]
                self.day = [t for t in self.day if now - t < 86400]
                if (how == "email" and len(self.hour) >= EMAIL_PER_HOUR) or (how == "sms" and len(self.day) >= SMS_PER_DAY):
                    return "limit"
                (self.hour if how == "email" else self.day).append(now)
                self.q.append((how, ident, name, "en", "", mode, code))
                self.cv.notify()
            return how
        except Exception as ex:
            self.log("notify: %r" % (ex,))
            return ""

    def _worker(self):
        while True:
            with self.lock:
                while not self.q:
                    self.cv.wait()
                how, ident, name, lang, url, mode, code = self.q.pop(0)
            try:
                c = load()
                kind = "email" if how == "email" else "phone"
                if mode == "code":
                    subj, body = compose_code(kind, name, code, CODE_MINUTES)
                elif mode == "changed":
                    subj, body = compose_changed(kind, name)
                elif mode == "deleted":
                    subj, body = compose_deleted(kind, name, code)
                else:
                    subj, body = compose(kind, lang, name, ident, url)
                ok, why = send_email(c, ident, subj, body) if how == "email" else send_sms(ident, body)
                self.log("notify: %s%s to %s %s" % (mode + " " if mode else "", how, mask(ident), "sent" if ok else "FAILED (%s)" % why))
            except Exception as ex:
                self.log("notify: worker %r" % (ex,))


def mask(ident):
    if "@" in ident:
        a, b = ident.rsplit("@", 1)
        return a[:1] + "***@" + b
    return ident[:3] + "***" + ident[-3:]

# END-OF-FILE rofpalys_web_notify.py
