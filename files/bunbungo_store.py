"""Persistent state for BunbunGo: settings, bookmarks, history, quick links, session."""
import json
import os
import re
import shutil
import time
from urllib.parse import quote_plus

from PyQt6.QtCore import QObject, QTimer, QUrl, pyqtSignal

SEARCH_ENGINES = {
    "DuckDuckGo Lite": "https://lite.duckduckgo.com/lite/?q={query}",
    "DuckDuckGo": "https://duckduckgo.com/?q={query}",
    "Google": "https://www.google.com/search?q={query}",
    "Brave Search": "https://search.brave.com/search?q={query}",
    "Startpage": "https://www.startpage.com/sp/search?query={query}",
    "Bing": "https://www.bing.com/search?q={query}",
}

INTERNAL_PAGES = ("newtab", "history", "bookmarks", "downloads", "settings", "about")

DEFAULT_QUICKLINKS = [
    {"title": "GitHub", "url": "https://github.com"},
    {"title": "YouTube", "url": "https://youtube.com"},
    {"title": "Reddit", "url": "https://reddit.com"},
    {"title": "Wikipedia", "url": "https://wikipedia.org"},
    {"title": "Gmail", "url": "https://mail.google.com"},
    {"title": "Void Linux", "url": "https://voidlinux.org"},
]

DEFAULTS = {
    "theme": "light",
    "search_engine": "DuckDuckGo Lite",
    "restore_session": True,
    "bookmarks_bar": False,
    "show_status_bar": True,
    "memory_saver": True,
    "discard_seconds": 120,
    "force_dark": False,
    "download_dir": "~/Downloads",
    "window_geometry": "",
    "was_maximized": False,
}

MAX_HISTORY = 3000


def _migrate_legacy_config(old_dir, new_dir):
    """One-time copy of the old Feather config folder into BunbunGo's folder."""
    if os.path.exists(new_dir) or not os.path.isdir(old_dir):
        return
    try:
        shutil.copytree(old_dir, new_dir)
    except OSError:
        pass


def _legacy_config_is_dark(config_dir):
    """Return True when the old config.toml had a dark [ui] background."""
    try:
        with open(os.path.join(config_dir, "config.toml"), "r", encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return False
    m = re.search(r'(?m)^\s*bg\s*=\s*["\']#([0-9a-fA-F]{6})["\']', text)
    if not m:
        return False
    hexv = m.group(1)
    r, g, b = int(hexv[0:2], 16), int(hexv[2:4], 16), int(hexv[4:6], 16)
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) < 110


def _read_json(path, fallback):
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, type(fallback)):
            return data
    except (OSError, ValueError, TypeError):
        pass
    return fallback


def _write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)
    except OSError:
        pass


class Store(QObject):
    settingsChanged = pyqtSignal(str, object)
    bookmarksChanged = pyqtSignal()
    historyChanged = pyqtSignal()
    quicklinksChanged = pyqtSignal()

    def __init__(self, config_dir=None, parent=None):
        super().__init__(parent)
        if config_dir is None:
            config_dir = os.environ.get("BUNBUNGO_CONFIG_DIR") or os.environ.get("FEATHER_CONFIG_DIR")
            if not config_dir:
                base = os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config"))
                config_dir = os.path.join(base, "bunbungo")
                _migrate_legacy_config(os.path.join(base, "feather"), config_dir)
        self.dir = config_dir
        os.makedirs(self.dir, exist_ok=True)
        self.settings_path = os.path.join(self.dir, "settings.json")
        self.bookmarks_path = os.path.join(self.dir, "bookmarks.json")
        self.history_path = os.path.join(self.dir, "history.json")
        self.quicklinks_path = os.path.join(self.dir, "quicklinks.json")
        self.session_path = os.path.join(self.dir, "session.json")

        self._settings = dict(DEFAULTS)
        had_settings = os.path.exists(self.settings_path)
        loaded = _read_json(self.settings_path, {})
        for k, v in loaded.items():
            if k in DEFAULTS:
                self._settings[k] = v
        if not had_settings and not loaded and _legacy_config_is_dark(self.dir):
            # Continuity with BunbunGo 1.x: a dark custom background carries over.
            self._settings["theme"] = "dark"
        if self._settings.get("theme") not in ("light", "dark", "auto"):
            self._settings["theme"] = "light"
        if self._settings.get("search_engine") not in SEARCH_ENGINES:
            self._settings["search_engine"] = "DuckDuckGo Lite"

        self.bookmarks = [
            b for b in _read_json(self.bookmarks_path, [])
            if isinstance(b, dict) and b.get("url")
        ]
        self.history = [
            h for h in _read_json(self.history_path, [])
            if isinstance(h, dict) and h.get("url")
        ][:MAX_HISTORY]
        ql = _read_json(self.quicklinks_path, None)
        self.quicklinks = ql if isinstance(ql, list) else list(DEFAULT_QUICKLINKS)
        self.quicklinks = [
            q for q in self.quicklinks if isinstance(q, dict) and q.get("url")
        ]

        self._history_timer = QTimer(self)
        self._history_timer.setSingleShot(True)
        self._history_timer.setInterval(600)
        self._history_timer.timeout.connect(self._flush_history)

    # ------------------------------------------------------------ settings
    def get(self, key, default=None):
        return self._settings.get(key, DEFAULTS.get(key, default))

    def set(self, key, value, save=True):
        if self._settings.get(key) == value:
            return
        self._settings[key] = value
        self.settingsChanged.emit(key, value)
        if save:
            _write_json(self.settings_path, self._settings)

    def set_silent(self, key, value):
        self._settings[key] = value

    def save_settings(self):
        _write_json(self.settings_path, self._settings)

    # ------------------------------------------------------------ bookmarks
    def is_bookmarked(self, url):
        return any(b["url"] == url for b in self.bookmarks)

    def add_bookmark(self, url, title=""):
        if not url or url.startswith(("bunbungo://newtab", "feather://newtab")) or self.is_bookmarked(url):
            return
        title = (title or "").strip() or self._title_from_url(url)
        self.bookmarks.insert(0, {"url": url, "title": title[:200], "added": int(time.time())})
        _write_json(self.bookmarks_path, self.bookmarks)
        self.bookmarksChanged.emit()

    def remove_bookmark(self, url):
        n = len(self.bookmarks)
        self.bookmarks = [b for b in self.bookmarks if b["url"] != url]
        if len(self.bookmarks) != n:
            _write_json(self.bookmarks_path, self.bookmarks)
            self.bookmarksChanged.emit()

    def toggle_bookmark(self, url, title=""):
        if self.is_bookmarked(url):
            self.remove_bookmark(url)
            return False
        self.add_bookmark(url, title)
        return True

    def update_bookmark(self, old_url, new_url, new_title):
        for b in self.bookmarks:
            if b["url"] == old_url:
                b["url"] = new_url
                b["title"] = new_title.strip() or self._title_from_url(new_url)
                _write_json(self.bookmarks_path, self.bookmarks)
                self.bookmarksChanged.emit()
                return

    # ------------------------------------------------------------ history
    def add_visit(self, url, title):
        if not url or not url.startswith(("http://", "https://")):
            return
        now = int(time.time())
        # collapse rapid revisits of the same page
        if self.history and self.history[0]["url"] == url and now - self.history[0].get("ts", 0) < 180:
            self.history[0]["title"] = (title or self.history[0].get("title") or url)[:300]
            self.history[0]["ts"] = now
        else:
            if self.history and self.history[0]["url"] == url:
                self.history.pop(0)
            self.history.insert(
                0, {"url": url, "title": (title or self._title_from_url(url))[:300], "ts": now}
            )
            del self.history[MAX_HISTORY:]
        self.historyChanged.emit()
        self._history_timer.start()

    def _flush_history(self):
        _write_json(self.history_path, self.history)

    def remove_history(self, url, ts=None):
        before = len(self.history)
        if ts is None:
            self.history = [h for h in self.history if h["url"] != url]
        else:
            self.history = [
                h for h in self.history if not (h["url"] == url and h.get("ts") == ts)
            ]
        if len(self.history) != before:
            _write_json(self.history_path, self.history)
            self.historyChanged.emit()

    def clear_history(self):
        self.history = []
        self._history_timer.stop()
        _write_json(self.history_path, self.history)
        self.historyChanged.emit()

    # ------------------------------------------------------------ quick links
    def add_quicklink(self, title, url):
        url = normalize_url(url)
        if not url:
            return
        self.quicklinks.append(
            {"title": (title or "").strip() or self._title_from_url(url), "url": url}
        )
        self._save_quicklinks()

    def update_quicklink(self, index, title, url):
        if 0 <= index < len(self.quicklinks):
            url = normalize_url(url) or self.quicklinks[index]["url"]
            self.quicklinks[index] = {
                "title": (title or "").strip() or self._title_from_url(url),
                "url": url,
            }
            self._save_quicklinks()

    def remove_quicklink(self, index):
        if 0 <= index < len(self.quicklinks):
            self.quicklinks.pop(index)
            self._save_quicklinks()

    def reset_quicklinks(self):
        self.quicklinks = list(DEFAULT_QUICKLINKS)
        self._save_quicklinks()

    def _save_quicklinks(self):
        _write_json(self.quicklinks_path, self.quicklinks)
        self.quicklinksChanged.emit()

    # ------------------------------------------------------------ session
    def save_session(self, tabs, active):
        _write_json(self.session_path, {"tabs": tabs, "active": active})

    def load_session(self):
        data = _read_json(self.session_path, {})
        tabs = data.get("tabs") if isinstance(data, dict) else None
        if not isinstance(tabs, list) or not tabs:
            return None
        clean = [t for t in tabs if isinstance(t, dict) and t.get("url")]
        if not clean:
            return None
        active = data.get("active", 0)
        if not isinstance(active, int) or not (0 <= active < len(clean)):
            active = 0
        return {"tabs": clean, "active": active}

    # ------------------------------------------------------------ helpers
    def search_engine_name(self):
        name = self.get("search_engine")
        return name if name in SEARCH_ENGINES else "DuckDuckGo Lite"

    def search_url(self, query):
        template = SEARCH_ENGINES[self.search_engine_name()]
        return template.format(query=quote_plus(query.strip()))

    def to_url(self, text):
        text = (text or "").strip()
        if not text:
            return None
        low = text.lower()
        for scheme in ("bunbungo://", "feather://"):
            if low.startswith(scheme):
                rest = low[len(scheme) :].strip("/")
                if rest in ("", "newtab"):
                    return QUrl("bunbungo://newtab")
                if rest in INTERNAL_PAGES:
                    return QUrl("bunbungo://" + rest)
                return QUrl(self.search_url(text))
        if re.match(r"^(https?|file|ftp|about|view-source|data):", text, re.I):
            return QUrl(text)
        if re.match(r"^(localhost|127\.\d+\.\d+\.\d+|0\.0\.0\.0)(:\d+)?([/?#].*)?$", text, re.I):
            return QUrl("http://" + text)
        if re.match(r"^\d{1,3}(\.\d{1,3}){3}(:\d+)?([/?#].*)?$", text):
            return QUrl("http://" + text)
        if " " not in text and "\n" not in text and "\t" not in text:
            host = re.split(r"[/?#]", text, maxsplit=1)[0]
            if "." in host and not host.startswith(".") and not host.endswith("."):
                return QUrl("https://" + text)
        return QUrl(self.search_url(text))

    @staticmethod
    def pretty_url(url):
        s = url.toString() if isinstance(url, QUrl) else str(url)
        if s.startswith(("http://", "https://")):
            rest = s.split("://", 1)[1]
            if rest.endswith("/") and rest.count("/") == 1:
                rest = rest[:-1]
            return rest
        return s

    @staticmethod
    def _title_from_url(url):
        try:
            u = QUrl(url)
            host = u.host() or url
            if host.startswith("www."):
                host = host[4:]
            return host
        except Exception:
            return url


def normalize_url(text):
    text = (text or "").strip()
    if not text:
        return ""
    if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", text):
        return text
    if re.match(r"^(localhost|127\.\d+\.\d+\.\d+)(:\d+)?", text, re.I):
        return "http://" + text
    return "https://" + text
