"""تسجيل دخول حساب تلقرام من GitHub Actions على خطوتين، بدون لابتوب.

الخطوة 1 (بدون رمز): يرسل تلقرام رمز الدخول لحسابك.
الخطوة 2 (مع الرمز): يكمل الدخول ويحفظ الجلسة مشفرة.
"""
import os, sys

from telethon.errors import PhoneCodeExpiredError, PhoneCodeInvalidError, SessionPasswordNeededError
from telethon.sessions import StringSession
from telethon.sync import TelegramClient

import tgaccount as t

phone = os.environ.get("TG_PHONE", "").strip()
code = os.environ.get("CODE", "").strip().replace(" ", "")
for name in ("TG_API_ID", "TG_API_HASH", "TG_PHONE", "BOT_TOKEN"):
    if not os.environ.get(name):
        sys.exit(f"ناقص secret اسمه {name}")

if not code:
    c = TelegramClient(StringSession(), *t.api())
    c.connect()
    r = c.send_code_request(phone)
    t.write(t.LOGIN_FILE, {"session": c.session.save(), "hash": r.phone_code_hash})
    print("أرسلت لك رمز الدخول في تطبيق تلقرام. شغل الخطوة الثانية واكتب الرمز خلال دقائق.")
    sys.exit(0)

if not t.LOGIN_FILE.exists():
    sys.exit("شغل الخطوة الأولى (بدون رمز) قبل")
s = t.read(t.LOGIN_FILE)
c = TelegramClient(StringSession(s["session"]), *t.api())
c.connect()
try:
    c.sign_in(phone, code, phone_code_hash=s["hash"])
except SessionPasswordNeededError:
    pw = os.environ.get("TG_PASSWORD", "")
    if not pw:
        sys.exit("حسابك عليه تحقق بخطوتين: ضف secret اسمه TG_PASSWORD فيه كلمة السر، وعيد الخطوتين")
    c.sign_in(password=pw)
except (PhoneCodeInvalidError, PhoneCodeExpiredError):
    sys.exit("الرمز غلط أو انتهى: عيد الخطوة الأولى")
t.write(t.SESSION_FILE, {"session": c.session.save()})
t.LOGIN_FILE.unlink()
print("تم الدخول بحساب:", c.get_me().first_name)
