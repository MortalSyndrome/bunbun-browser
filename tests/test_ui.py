"""Headless smoke tests for the Qt UI, CLI parser and app wiring.

Run with:
    QT_QPA_PLATFORM=offscreen BUNBUNGO_NO_SANDBOX=1 python3 -m unittest discover -s tests -v
"""
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "files"))

# Isolate every Qt/WebEngine and BunbunGo path before importing the app.
_TMP = tempfile.mkdtemp(prefix="bunbungo-ui-", dir="/tmp")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["BUNBUNGO_NO_SANDBOX"] = "1"
os.environ.setdefault("QTWEBENGINE_DISABLE_SANDBOX", "1")
os.environ["XDG_CONFIG_HOME"] = os.path.join(_TMP, "config")
os.environ["XDG_CACHE_HOME"] = os.path.join(_TMP, "cache")
os.environ["XDG_DATA_HOME"] = os.path.join(_TMP, "data")
os.environ["BUNBUNGO_CONFIG_DIR"] = os.path.join(_TMP, "config", "bunbungo")

from PyQt6.QtCore import QEventLoop, QTimer, QUrl  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

import bunbungo  # noqa: E402
from bunbungo import (  # noqa: E402
    APP_NAME,
    APP_VERSION,
    AppContext,
    BrowserWindow,
    instance_key,
    parse_cli,
    show_window,
)
from bunbungo_pages import NewTabPage  # noqa: E402
from bunbungo_store import Store  # noqa: E402
from bunbungo_theme import DARK, LIGHT, ThemeManager  # noqa: E402
from bunbungo_widgets import bind_theme  # noqa: E402


def pump(ms=250):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


class CliTests(unittest.TestCase):
    def test_parse_cli(self):
        opts, urls = parse_cli(["-p", "https://example.com", "example.org"])
        self.assertTrue(opts["private"])
        self.assertFalse(opts["new_window"])
        self.assertEqual(urls, ["https://example.com", "example.org"])

        opts, urls = parse_cli(["--new-window", "-v", "file:///tmp/a.html"])
        self.assertTrue(opts["new_window"])
        self.assertTrue(opts["version"])
        self.assertEqual(urls, ["file:///tmp/a.html"])

        opts, urls = parse_cli(["--private-window", "--incognito", "-n"])
        self.assertTrue(opts["private"])
        self.assertTrue(opts["new_window"])
        self.assertEqual(urls, [])

        opts, urls = parse_cli(["--unknown-switch", "--", "--private", "-v"])
        self.assertFalse(opts["private"])
        self.assertFalse(opts["version"])
        self.assertEqual(urls, ["--private", "-v"])

        opts, urls = parse_cli(["-h", "--help"])
        self.assertTrue(opts["help"])

    def test_metadata_and_instance_key(self):
        self.assertEqual(APP_NAME, "BunbunGo")
        self.assertEqual(APP_VERSION, "2.0.1")
        store = Store(os.path.join(_TMP, "instance-key"))
        key = instance_key(store)
        self.assertTrue(key.startswith("bunbungo-browser-"))
        self.assertEqual(key, instance_key(store))
        self.assertEqual(len(key.split("-")[-1]), 12)


class UiSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.makedirs(os.environ["BUNBUNGO_CONFIG_DIR"], exist_ok=True)
        cls.app = QApplication.instance() or QApplication(["bunbungo"])
        cls.store = Store(os.environ["BUNBUNGO_CONFIG_DIR"])
        cls.store.set("theme", "light")
        cls.store.set("restore_session", False)
        cls.theme = ThemeManager(cls.app, cls.store)
        bind_theme(cls.theme)
        cls.ctx = AppContext(cls.app, cls.store, cls.theme)

    @classmethod
    def tearDownClass(cls):
        for win in list(cls.ctx.windows):
            win.close()
        pump(200)
        shutil.rmtree(_TMP, ignore_errors=True)

    def tearDown(self):
        for win in list(self.ctx.windows):
            win.close()
        pump(150)

    def _window(self, private=False):
        win = BrowserWindow(self.ctx, private=private)
        win.resize(1180, 780)
        show_window(win)
        pump(250)
        return win

    def test_theme_manager(self):
        self.theme.set_mode("light")
        self.assertEqual(self.theme.tokens["bg"], LIGHT["bg"])
        self.assertTrue(self.app.styleSheet())

        self.theme.set_mode("dark")
        self.assertEqual(self.theme.tokens["bg"], DARK["bg"])

        self.theme.set_mode("light")
        self.assertEqual(self.theme.tokens["bg"], LIGHT["bg"])

    def test_home_tab_is_native_and_internal_navigation(self):
        win = self._window()
        self.assertEqual(len(win.tab_widgets), 1)
        self.assertEqual(win.windowTitle(), "BunbunGo")
        tab = win.current_tab()
        self.assertEqual(tab.url.toString(), "bunbungo://newtab")
        self.assertIsNone(tab.view)
        self.assertIsInstance(tab.native, NewTabPage)

        tab.navigate(QUrl("bunbungo://settings"))
        pump(300)
        self.assertEqual(tab.url.toString(), "bunbungo://settings")
        self.assertIsNone(tab.view)
        self.assertEqual(tab.internal_name, "settings")
        self.assertEqual(win.windowTitle(), "Settings \u2014 BunbunGo")

        tab.navigate(QUrl("bunbungo://about"))
        pump(300)
        self.assertEqual(tab.internal_name, "about")
        self.assertIsNone(tab.view)

        win.close()
        pump(150)
        self.assertEqual(self.ctx.windows, [])

    def test_new_and_close_tab(self):
        win = self._window()
        win.new_tab(QUrl("bunbungo://bookmarks"), activate=True)
        pump(250)
        self.assertEqual(len(win.tab_widgets), 2)
        self.assertEqual(win.current_tab().internal_name, "bookmarks")
        win.close_tab(win.current_index())
        pump(200)
        self.assertEqual(len(win.tab_widgets), 1)
        self.assertEqual(win.current_tab().url.toString(), "bunbungo://newtab")

    def test_private_window_title_and_no_session(self):
        session_path = self.store.session_path
        before = None
        if os.path.exists(session_path):
            with open(session_path, "rb") as f:
                before = f.read()
        win = self._window(private=True)
        self.assertTrue(win.is_private)
        self.assertEqual(win.windowTitle(), "BunbunGo Private")
        win.current_tab().navigate(QUrl("bunbungo://settings"))
        pump(250)
        self.assertEqual(win.windowTitle(), "Settings \u2014 BunbunGo Private")
        win.close()
        pump(200)
        after = None
        if os.path.exists(session_path):
            with open(session_path, "rb") as f:
                after = f.read()
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
