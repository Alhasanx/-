"""قراءة القناة المصدر بحساب تلقرام: الصور بجودتها الأصلية.

الجلسة تنحفظ مشفرة في tg_session.enc بمفتاح مأخوذ من BOT_TOKEN،
فما يقدر أحد يستخدمها من المستودع العام.
"""
import base64, hashlib, json, os
from pathlib import Path

from cryptography.fernet import Fernet

HERE = Path(__file__).resolve().parent
SESSION_FILE = HERE / "tg_session.enc"
LOGIN_FILE = HERE / "tg_login.enc"


def _fernet():
    token = os.environ.get("BOT_TOKEN", "")
    if not token:
        raise RuntimeError("BOT_TOKEN ناقص")
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(b"tg-session:" + token.encode()).digest()))


def write(path, data):
    path.write_bytes(_fernet().encrypt(json.dumps(data).encode()))


def read(path):
    return json.loads(_fernet().decrypt(path.read_bytes()))


def api():
    return int(os.environ["TG_API_ID"]), os.environ["TG_API_HASH"]


def available():
    return SESSION_FILE.exists() and bool(os.environ.get("TG_API_ID")) and bool(os.environ.get("TG_API_HASH"))


_client = None


def client():
    global _client
    if _client is None:
        from telethon.sync import TelegramClient
        from telethon.sessions import StringSession
        _client = TelegramClient(StringSession(read(SESSION_FILE)["session"]), *api())
        _client.connect()
        if not _client.is_user_authorized():
            _client = None
            raise RuntimeError("جلسة تلقرام انتهت: سجل الدخول من جديد")
    return _client


def group(messages):
    """يجمع رسائل الألبوم الوحدة في منشور واحد. messages مرتبة تصاعديا."""
    posts, albums = [], {}
    for m in messages:
        if getattr(m, "action", None):
            continue
        g = getattr(m, "grouped_id", None)
        if g and g in albums:
            p = albums[g]
            p["id"] = max(p["id"], m.id)
            p["text"] = p["text"] or (m.message or "").strip()
            p["media"].append(m)
            continue
        p = {"id": m.id, "text": (m.message or "").strip(), "media": [m], "date": m.date}
        posts.append(p)
        if g:
            albums[g] = p
    return posts


def media_bytes(m):
    c = client()
    if getattr(m, "photo", None):
        return c.download_media(m, file=bytes)
    if getattr(m, "video", None) or getattr(m, "document", None):
        thumbs = getattr(getattr(m, "document", None), "thumbs", None)
        if thumbs:   # الفيديو: صورته المصغرة الأكبر، مثل قبل
            return c.download_media(m, file=bytes, thumb=-1)
    return None


def fetch(channel, last):
    c = client()
    if last is None:
        msgs = c.get_messages(channel, limit=30)
    else:
        msgs = c.get_messages(channel, min_id=last, limit=100)
    msgs = sorted(msgs, key=lambda m: m.id)
    posts = group(msgs)
    for p in posts:
        p["images"] = [m for m in p.pop("media") if getattr(m, "photo", None) or getattr(m, "video", None)][:10]
    return posts
