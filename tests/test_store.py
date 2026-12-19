"""Unit tests for BunbunGo's persistent store and URL helpers."""
import json
import os
import shutil
import sys
import tempfile
import time
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "files"))

from bunbungo_store import (  # noqa: E402
    DEFAULT_QUICKLINKS,
    DEFAULTS,
    MAX_HISTORY,
    SEARCH_ENGINES,
    Store,
    normalize_url,
    _legacy_config_is_dark,
)


class StoreTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="bunbungo-store-", dir="/tmp")
        self.store = Store(os.path.join(self.tmp, "bunbungo"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    # ------------------------------------------------------------ defaults
    def test_defaults_and_persistence(self):
        s = self.store
        self.assertEqual(s.get("theme"), "light")
        self.assertEqual(s.get("search_engine"), "DuckDuckGo Lite")
        self.assertTrue(s.get("restore_session"))
        self.assertFalse(s.get("bookmarks_bar"))
        self.assertTrue(s.get("show_status_bar"))
        self.assertTrue(s.get("memory_saver"))
        self.assertEqual(s.get("discard_seconds"), 120)
        self.assertFalse(s.get("force_dark"))
        self.assertEqual(s.get("download_dir"), "~/Downloads")
        self.assertEqual(len(s.quicklinks), len(DEFAULT_QUICKLINKS))
        self.assertEqual(set(DEFAULTS), set(s._settings))

        s.set("theme", "dark")
        s.set("search_engine", "Google")
        s.set("bookmarks_bar", True)
        s.save_settings()
        s2 = Store(s.dir)
        self.assertEqual(s2.get("theme"), "dark")
        self.assertEqual(s2.get("search_engine"), "Google")
        self.assertTrue(s2.get("bookmarks_bar"))

    def test_invalid_settings_are_sanitized(self):
        path = os.path.join(self.store.dir, "settings.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "theme": "neon",
                    "search_engine": "Unknown",
                    "unknown_key": 123,
                    "bookmarks_bar": True,
                },
                f,
            )
        s = Store(self.store.dir)
        self.assertEqual(s.get("theme"), "light")
        self.assertEqual(s.get("search_engine"), "DuckDuckGo Lite")
        self.assertEqual(s.search_engine_name(), "DuckDuckGo Lite")
        self.assertTrue(s.get("bookmarks_bar"))
        self.assertNotIn("unknown_key", s._settings)

    def test_corrupt_json_falls_back_to_defaults(self):
        with open(self.store.settings_path, "w", encoding="utf-8") as f:
            f.write("{not valid json")
        with open(self.store.bookmarks_path, "w", encoding="utf-8") as f:
            f.write("[broken")
        s = Store(self.store.dir)
        self.assertEqual(s.get("theme"), "light")
        self.assertEqual(s.bookmarks, [])

    # ------------------------------------------------------------ URL helpers
    def test_to_url(self):
        s = self.store
        self.assertIsNone(s.to_url(""))
        self.assertIsNone(s.to_url("   "))
        direct = [
            "https://example.com/path?q=1#frag",
            "http://example.com/",
            "ftp://ftp.example.com/file",
            "file:///tmp/example.html",
            "about:blank",
            "view-source:https://example.com",
            "data:text/plain,hello",
        ]
        for raw in direct:
            self.assertEqual(s.to_url(raw).toString(), raw, raw)

        cases = {
            "example.com": "https://example.com",
            "sub.example.com/path?q=1": "https://sub.example.com/path?q=1",
            "localhost:3000/test": "http://localhost:3000/test",
            "localhost": "http://localhost",
            "127.0.0.1:8080": "http://127.0.0.1:8080",
            "0.0.0.0:9000/x": "http://0.0.0.0:9000/x",
            "8.8.8.8": "http://8.8.8.8",
            "192.168.1.10:8000/status": "http://192.168.1.10:8000/status",
        }
        for raw, expected in cases.items():
            self.assertEqual(s.to_url(raw).toString(), expected, raw)

        u = s.to_url("hello world")
        self.assertTrue(
            u.toString().startswith("https://lite.duckduckgo.com/lite/?q=hello+world"),
            u.toString(),
        )

    def test_to_url_internal_schemes_and_search(self):
        s = self.store
        self.assertEqual(s.to_url("bunbungo://").toString(), "bunbungo://newtab")
        self.assertEqual(s.to_url("bunbungo://newtab").toString(), "bunbungo://newtab")
        self.assertEqual(s.to_url("bunbungo://settings").toString(), "bunbungo://settings")
        self.assertEqual(s.to_url("bunbungo://history").toString(), "bunbungo://history")
        self.assertEqual(s.to_url("bunbungo://bookmarks").toString(), "bunbungo://bookmarks")
        self.assertEqual(s.to_url("bunbungo://downloads").toString(), "bunbungo://downloads")
        self.assertEqual(s.to_url("bunbungo://about").toString(), "bunbungo://about")

        # Legacy Feather internal URLs keep working.
        self.assertEqual(s.to_url("feather://settings").toString(), "bunbungo://settings")
        self.assertEqual(s.to_url("FEATHER://history/").toString(), "bunbungo://history")

        unknown = s.to_url("bunbungo://not-a-page").toString()
        self.assertIn("duckduckgo.com", unknown)
        self.assertIn("not-a-page", unknown)

    def test_search_engines(self):
        s = self.store
        self.assertEqual(len(SEARCH_ENGINES), 6)
        for name in SEARCH_ENGINES:
            s.set("search_engine", name)
            url = s.search_url("bunny browser")
            self.assertIn("bunny+browser", url, name)
            self.assertTrue(url.startswith("https://"), name)

    def test_pretty_url_and_normalize_url(self):
        pretty = Store.pretty_url
        self.assertEqual(pretty("https://example.com/"), "example.com")
        self.assertEqual(pretty("http://example.com"), "example.com")
        self.assertEqual(pretty("https://example.com/path/"), "example.com/path/")
        self.assertEqual(pretty("https://example.com/a?b=1"), "example.com/a?b=1")
        self.assertEqual(pretty("bunbungo://settings"), "bunbungo://settings")
        self.assertEqual(pretty("file:///tmp/x"), "file:///tmp/x")

        self.assertEqual(normalize_url(""), "")
        self.assertEqual(normalize_url("example.com"), "https://example.com")
        self.assertEqual(normalize_url("https://example.com"), "https://example.com")
        self.assertEqual(normalize_url("localhost:8000"), "http://localhost:8000")
        self.assertEqual(normalize_url("127.0.0.1:9000/x"), "http://127.0.0.1:9000/x")

    # ------------------------------------------------------------ bookmarks
    def test_bookmarks(self):
        s = self.store
        self.assertFalse(s.is_bookmarked("https://example.com"))
        s.add_bookmark("https://example.com", "  Example  ")
        self.assertTrue(s.is_bookmarked("https://example.com"))
        self.assertEqual(s.bookmarks[0]["title"], "Example")
        self.assertIn("added", s.bookmarks[0])

        # Duplicates and internal pages are ignored.
        s.add_bookmark("https://example.com", "Again")
        s.add_bookmark("bunbungo://newtab", "New tab")
        s.add_bookmark("feather://newtab", "New tab")
        self.assertEqual(len(s.bookmarks), 1)

        self.assertFalse(s.toggle_bookmark("https://example.com", "Example"))
        self.assertEqual(s.bookmarks, [])
        self.assertTrue(s.toggle_bookmark("https://example.com", "Example"))
        self.assertEqual(len(s.bookmarks), 1)

        s.update_bookmark("https://example.com", "https://example.org", "Updated")
        self.assertEqual(s.bookmarks[0]["url"], "https://example.org")
        self.assertEqual(s.bookmarks[0]["title"], "Updated")

        s2 = Store(s.dir)
        self.assertEqual(s2.bookmarks[0]["url"], "https://example.org")
        s2.remove_bookmark("https://example.org")
        self.assertEqual(s2.bookmarks, [])
        self.assertEqual(Store(s.dir).bookmarks, [])

    # ------------------------------------------------------------ history
    def test_history_recording_and_collapsing(self):
        s = self.store
        s.add_visit("file:///tmp/local.html", "Local")
        s.add_visit("bunbungo://settings", "Settings")
        self.assertEqual(s.history, [])

        s.add_visit("https://example.com", "Example")
        self.assertEqual(len(s.history), 1)
        self.assertEqual(s.history[0]["url"], "https://example.com")

        # Revisit within 180 seconds folds into the existing entry.
        s.history[0]["ts"] = int(time.time()) - 10
        s.add_visit("https://example.com", "Example Updated")
        self.assertEqual(len(s.history), 1)
        self.assertEqual(s.history[0]["title"], "Example Updated")

        # Revisit after 180 seconds replaces the previous entry (no duplicate).
        s.history[0]["ts"] = int(time.time()) - 500
        s.add_visit("https://example.com", "Example Again")
        self.assertEqual(len(s.history), 1)
        self.assertEqual(s.history[0]["title"], "Example Again")

        s.add_visit("https://second.example", "Second")
        self.assertEqual([h["url"] for h in s.history][:2], [
            "https://second.example",
            "https://example.com",
        ])

        s._flush_history()
        reloaded = Store(s.dir)
        self.assertEqual(len(reloaded.history), 2)

        s.clear_history()
        self.assertEqual(s.history, [])
        self.assertEqual(Store(s.dir).history, [])

    def test_history_max_size_and_remove(self):
        s = self.store
        s.history = [
            {"url": f"https://site{i}.example", "title": str(i), "ts": 1000 + i}
            for i in range(MAX_HISTORY)
        ]
        s.add_visit("https://new.example", "New")
        self.assertEqual(len(s.history), MAX_HISTORY)
        self.assertEqual(s.history[0]["url"], "https://new.example")
        self.assertNotIn("https://site2999.example", [h["url"] for h in s.history])

        s.remove_history("https://new.example", s.history[0]["ts"])
        self.assertEqual(len(s.history), MAX_HISTORY - 1)
        s.remove_history("https://site1.example")
        self.assertNotIn("https://site1.example", [h["url"] for h in s.history])

    # ------------------------------------------------------------ quick links
    def test_quicklinks(self):
        s = self.store
        initial = len(s.quicklinks)
        s.add_quicklink("Local", "localhost:8000")
        self.assertEqual(s.quicklinks[-1], {"title": "Local", "url": "http://localhost:8000"})
        s.add_quicklink("", "example.com")
        self.assertEqual(s.quicklinks[-1]["title"], "example.com")
        self.assertEqual(s.quicklinks[-1]["url"], "https://example.com")

        idx = len(s.quicklinks) - 1
        s.update_quicklink(idx, "Renamed", "example.org")
        self.assertEqual(s.quicklinks[idx], {"title": "Renamed", "url": "https://example.org"})
        s.update_quicklink(idx, "Renamed", "")
        self.assertEqual(s.quicklinks[idx]["url"], "https://example.org")

        s.remove_quicklink(idx)
        self.assertEqual(len(s.quicklinks), initial + 1)
        s.reset_quicklinks()
        self.assertEqual(s.quicklinks, DEFAULT_QUICKLINKS)
        self.assertEqual(Store(s.dir).quicklinks, DEFAULT_QUICKLINKS)

    # ------------------------------------------------------------ sessions
    def test_session(self):
        s = self.store
        s.save_session(
            [
                {"url": "https://example.com", "title": "Example"},
                {"url": "bunbungo://settings", "title": "Settings"},
            ],
            1,
        )
        sess = s.load_session()
        self.assertEqual(sess["active"], 1)
        self.assertEqual(len(sess["tabs"]), 2)
        self.assertEqual(sess["tabs"][0]["url"], "https://example.com")

    def test_session_validation(self):
        s = self.store
        s.save_session([], 0)
        self.assertIsNone(s.load_session())
        s.save_session([{"url": "https://a.example"}, {"url": "https://b.example"}], 99)
        self.assertEqual(s.load_session()["active"], 0)
        s.save_session([{"title": "no url"}, {"url": "https://ok.example"}], 0)
        self.assertEqual(len(s.load_session()["tabs"]), 1)


class MigrationTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="bunbungo-migrate-", dir="/tmp")
        self.base = os.path.join(self.tmp, "config")
        os.makedirs(self.base)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _store_with_env(self):
        env = {
            "XDG_CONFIG_HOME": self.base,
            "BUNBUNGO_CONFIG_DIR": "",
            "FEATHER_CONFIG_DIR": "",
        }
        with mock.patch.dict(os.environ, env, clear=False):
            os.environ.pop("BUNBUNGO_CONFIG_DIR", None)
            os.environ.pop("FEATHER_CONFIG_DIR", None)
            return Store()

    def test_legacy_feather_folder_is_copied(self):
        old = os.path.join(self.base, "feather")
        os.makedirs(old)
        with open(os.path.join(old, "settings.json"), "w", encoding="utf-8") as f:
            json.dump({"theme": "dark", "bookmarks_bar": True}, f)
        with open(os.path.join(old, "bookmarks.json"), "w", encoding="utf-8") as f:
            json.dump([{"url": "https://example.com", "title": "Example"}], f)

        s = self._store_with_env()
        self.assertEqual(s.dir, os.path.join(self.base, "bunbungo"))
        self.assertEqual(s.get("theme"), "dark")
        self.assertTrue(s.get("bookmarks_bar"))
        self.assertEqual(s.bookmarks[0]["url"], "https://example.com")
        # Original folder is left untouched.
        self.assertTrue(os.path.exists(os.path.join(old, "settings.json")))

    def test_existing_new_folder_is_not_overwritten(self):
        os.makedirs(os.path.join(self.base, "bunbungo"))
        with open(os.path.join(self.base, "bunbungo", "settings.json"), "w", encoding="utf-8") as f:
            json.dump({"theme": "light"}, f)
        old = os.path.join(self.base, "feather")
        os.makedirs(old)
        with open(os.path.join(old, "settings.json"), "w", encoding="utf-8") as f:
            json.dump({"theme": "dark"}, f)

        s = self._store_with_env()
        self.assertEqual(s.get("theme"), "light")

    def test_legacy_config_toml_dark_detection(self):
        old = os.path.join(self.base, "feather")
        os.makedirs(old)
        with open(os.path.join(old, "config.toml"), "w", encoding="utf-8") as f:
            f.write('[ui]\nbg = "#101010"\n')

        s = self._store_with_env()
        self.assertEqual(s.get("theme"), "dark")
        self.assertTrue(
            _legacy_config_is_dark(os.path.join(self.base, "bunbungo"))
        )

    def test_legacy_config_toml_light_detection(self):
        old = os.path.join(self.base, "feather")
        os.makedirs(old)
        with open(os.path.join(old, "config.toml"), "w", encoding="utf-8") as f:
            f.write('[ui]\nbg = "#fafaff"\n')
        s = self._store_with_env()
        self.assertEqual(s.get("theme"), "light")
        self.assertFalse(
            _legacy_config_is_dark(os.path.join(self.base, "bunbungo"))
        )

    def test_config_dir_env_override(self):
        custom = os.path.join(self.tmp, "custom")
        env = {"BUNBUNGO_CONFIG_DIR": custom}
        with mock.patch.dict(os.environ, env, clear=False):
            s = Store()
        self.assertEqual(s.dir, custom)
        self.assertTrue(os.path.isdir(custom))


if __name__ == "__main__":
    unittest.main()
