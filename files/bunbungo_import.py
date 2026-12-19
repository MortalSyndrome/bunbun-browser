"""Import logged-in sessions (cookies) from Brave or Chromium into BunbunGo.

Runs locally only. Reads your own profile, never touches the network.
"""
import hashlib
import os
import shutil
import sqlite3
import subprocess
import tempfile
import time

from PyQt6.QtCore import QDateTime
from PyQt6.QtNetwork import QNetworkCookie

SOURCES = {
    "brave": ("~/.config/BraveSoftware/Brave-Browser", "brave"),
    "chromium": ("~/.config/chromium", "chromium"),
}
SAMESITE = {
    0: QNetworkCookie.SameSite.None_,
    1: QNetworkCookie.SameSite.Lax,
    2: QNetworkCookie.SameSite.Strict,
}


def _derive(password):
    return hashlib.pbkdf2_hmac("sha1", password, b"saltysalt", 1, 16)


def _keyring_secret(app):
    """Return the Safe Storage secret from the keyring, or None."""
    try:
        out = subprocess.run(
            ["secret-tool", "lookup", "application", app],
            capture_output=True, timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    secret = out.stdout.strip()
    return secret if out.returncode == 0 and secret else None


def _decrypt(blob, keys, host):
    from cryptography.hazmat.primitives import padding
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

    key = keys.get(bytes(blob[:3]))
    if key is None:
        return None
    decryptor = Cipher(algorithms.AES(key), modes.CBC(b" " * 16)).decryptor()
    raw = decryptor.update(bytes(blob[3:])) + decryptor.finalize()
    try:
        unpadder = padding.PKCS7(128).unpadder()
        raw = unpadder.update(raw) + unpadder.finalize()
    except ValueError:
        return None
    # Newer Chromium prepends SHA-256(host_key) to the plaintext.
    if raw.startswith(hashlib.sha256(host.encode()).digest()):
        raw = raw[32:]
    return raw


def import_cookies(source, profile, store, session_days=30):
    """Copy cookies into BunbunGo's cookie store. Returns (imported, skipped)."""
    base, app = SOURCES[source]
    base = os.path.expanduser(base)
    candidates = (f"{base}/{profile}/Network/Cookies", f"{base}/{profile}/Cookies")
    db = next((p for p in candidates if os.path.exists(p)), None)
    if db is None:
        raise FileNotFoundError(f"No cookie database found for {source} profile '{profile}'")

    keys = {b"v10": _derive(b"peanuts")}
    secret = _keyring_secret(app)
    if secret:
        keys[b"v11"] = _derive(secret)

    tmpdir = tempfile.mkdtemp(prefix="bunbungo-import-")
    try:
        copy = os.path.join(tmpdir, "Cookies")
        shutil.copy2(db, copy)
        con = sqlite3.connect(copy)
        cols = "host_key, name, value, encrypted_value, path, expires_utc, is_secure, is_httponly, samesite"
        try:
            rows = con.execute(f"SELECT {cols}, top_frame_site_key FROM cookies").fetchall()
        except sqlite3.OperationalError:
            rows = [r + ("",) for r in con.execute(f"SELECT {cols} FROM cookies").fetchall()]
        con.close()
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

    imported = skipped = 0
    now = time.time()
    for host, name, value, enc, path, expires, secure, httponly, samesite, partition in rows:
        if partition:  # partitioned cookies are not usable outside their site
            skipped += 1
            continue
        raw = value.encode() if value else _decrypt(enc, keys, host) if enc else b""
        if raw is None:
            skipped += 1
            continue
        cookie = QNetworkCookie(name.encode(), raw)
        if host.startswith("."):
            cookie.setDomain(host)
        cookie.setPath(path or "/")
        cookie.setSecure(bool(secure))
        cookie.setHttpOnly(bool(httponly))
        if samesite in SAMESITE:
            cookie.setSameSitePolicy(SAMESITE[samesite])
        unix = expires / 1e6 - 11644473600 if expires else now + session_days * 86400
        if unix <= now:
            skipped += 1
            continue
        cookie.setExpirationDate(QDateTime.fromSecsSinceEpoch(int(unix)))
        from PyQt6.QtCore import QUrl
        origin = QUrl(f"http{'s' if secure else ''}://{host.lstrip('.')}{path or '/'}")
        store.setCookie(cookie, origin)
        imported += 1
    return imported, skipped
