#!/usr/bin/env python3
"""BunbunGo 2.0 — a calm, modern, ultra-light browser built on Qt WebEngine.

Design goals:
  * Native, pastel, silky-smooth UI (custom-painted icons and widgets, no web UI)
  * The new tab page is a native widget, so empty tabs cost no renderer process
  * Background tabs are frozen, then discarded (their memory is released)
  * Software rendering + capped JS heap + small disk cache
  * Real browser features: tabs, suggestions, bookmarks, history, downloads,
    find in page, zoom, private windows, session restore, single instance
"""
import base64
import hashlib
import json
import os
import sys
import time

# ---------------------------------------------------------------- flags ----
CHROMIUM_FLAGS = [
    "--enable-low-end-device-mode",
    "--renderer-process-limit=3",
    "--in-process-gpu",
    "--aggressive-cache-discard",
    "--disable-background-networking",
    "--disable-sync",
    "--disable-breakpad",
    "--disable-extensions",
    "--disable-component-update",
    "--disable-features=TranslateUI,MediaRouter,OptimizationHints",
    "--js-flags=--max-old-space-size=96",
    "--disk-cache-size=52428800",
]
if not (os.environ.get("BUNBUNGO_GPU") or os.environ.get("FEATHER_GPU")):
    # Software rendering: slower on heavy pages, but saves a lot of RAM.
    CHROMIUM_FLAGS.append("--disable-gpu")
if os.environ.get("BUNBUNGO_NO_SANDBOX") or os.environ.get("FEATHER_NO_SANDBOX"):
    # Needed only in environments without user namespaces / sandboxing (tests).
    CHROMIUM_FLAGS.append("--no-sandbox")

_existing_flags = os.environ.get("QTWEBENGINE_CHROMIUM_FLAGS", "")
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = (_existing_flags + " " + " ".join(CHROMIUM_FLAGS)).strip()

from PyQt6.QtCore import (  # noqa: E402
    QByteArray,
    QEvent,
    QPoint,
    QPointF,
    QRect,
    QRectF,
    QSize,
    Qt,
    QTimer,
    QUrl,
)
from PyQt6.QtGui import (  # noqa: E402
    QAction,
    QColor,
    QCursor,
    QDesktopServices,
    QFont,
    QIcon,
    QKeySequence,
    QPainter,
)  # noqa: E402
from PyQt6.QtNetwork import QLocalServer, QLocalSocket  # noqa: E402
from PyQt6.QtWebEngineCore import (  # noqa: E402
    QWebEngineContextMenuRequest,
    QWebEnginePage,
    QWebEngineProfile,
    QWebEngineSettings,
)
from PyQt6.QtWebEngineWidgets import QWebEngineView  # noqa: E402
from PyQt6.QtWidgets import (  # noqa: E402
    QApplication,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenu,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTabBar,
    QStackedLayout,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

import bunbungo_icons as icons_mod  # noqa: E402
from bunbungo_downloads import DownloadManager  # noqa: E402
from bunbungo_icons import asset_path, icon_pixmap, make_icon  # noqa: E402
from bunbungo_pages import (  # noqa: E402
    AboutPage,
    BookmarksPage,
    DownloadsPage,
    HistoryPage,
    NewTabPage,
    SettingsPage,
)
from bunbungo_store import INTERNAL_PAGES, Store  # noqa: E402
from bunbungo_theme import ThemeManager  # noqa: E402
from bunbungo_widgets import (  # noqa: E402
    AddressBar,
    BookmarkChip,
    ConfirmDialog,
    DragArea,
    BunbunGoTabBar,
    FindBar,
    IconButton,
    LogoButton,
    ProgressLine,
    TitleBar,
    Toast,
    bind_theme,
    clear_layout,
    elide,
    theme,
)

APP_NAME = "BunbunGo"
APP_VERSION = "2.0.1"
LifecycleState = QWebEnginePage.LifecycleState
FREEZE_AFTER = 20  # seconds hidden before a tab is frozen

HOME_URL = QUrl("bunbungo://newtab")
INTERNAL_TITLES = {
    "newtab": "New tab",
    "history": "History",
    "bookmarks": "Bookmarks",
    "downloads": "Downloads",
    "settings": "Settings",
    "about": "About BunbunGo",
}
INTERNAL_ICONS = {
    "newtab": "bunbungo",
    "history": "history",
    "bookmarks": "bookmark",
    "downloads": "download",
    "settings": "settings",
    "about": "heart",
}
INTERNAL_COLORS = {
    "newtab": "accent",
    "history": "accent",
    "bookmarks": "pink",
    "downloads": "accent",
    "settings": "accent",
    "about": "pink",
}


# ------------------------------------------------------- memory helpers ----
def read_pss_mb(pid):
    """Proportional set size of a process in MB (0 if unreadable)."""
    try:
        with open(f"/proc/{pid}/smaps_rollup", "r", encoding="ascii", errors="ignore") as f:
            for line in f:
                if line.startswith("Pss:"):
                    return int(line.split()[1]) / 1024.0
    except (OSError, ValueError, IndexError):
        pass
    return 0.0


def descendant_pids(root):
    """All descendant PIDs of root, read from /proc."""
    children = {}
    for name in os.listdir("/proc"):
        if not name.isdigit():
            continue
        try:
            with open(f"/proc/{name}/stat", "r", encoding="ascii", errors="ignore") as f:
                data = f.read()
            ppid = int(data.rsplit(")", 1)[1].split()[1])
        except (OSError, IndexError, ValueError):
            continue
        children.setdefault(ppid, []).append(int(name))
    result, stack = [], [root]
    while stack:
        for child in children.get(stack.pop(), []):
            result.append(child)
            stack.append(child)
    return result


# ------------------------------------------------------------------ CLI ----
def parse_cli(argv):
    """Parse command line arguments into (options, urls)."""
    opts = {"private": False, "new_window": False, "version": False, "help": False}
    urls = []
    no_more_opts = False
    for arg in argv:
        if not no_more_opts and arg == "--":
            no_more_opts = True
            continue
        if not no_more_opts and arg.startswith("-") and arg != "-":
            if arg in ("-p", "--private", "--private-window", "--incognito"):
                opts["private"] = True
            elif arg in ("-n", "--new-window"):
                opts["new_window"] = True
            elif arg in ("-v", "--version"):
                opts["version"] = True
            elif arg in ("-h", "--help"):
                opts["help"] = True
            # unknown switches (e.g. --no-sandbox) are ignored
            continue
        if arg:
            urls.append(arg)
    return opts, urls


USAGE = f"""{APP_NAME} {APP_VERSION} — a calm, ultra-light web browser

Usage: bunbungo [options] [url ...]

Options:
  -p, --private        Open a private window (nothing is saved)
  -n, --new-window     Open links in a new window
  -v, --version        Show version information
  -h, --help           Show this help

Shortcuts:
  Ctrl+T new tab      Ctrl+W close tab     Ctrl+Shift+T reopen tab
  Ctrl+L address bar  Ctrl+F find in page  Ctrl+J downloads
  Ctrl+H history      Ctrl+D bookmark      Ctrl+Shift+O bookmarks
  Ctrl+R reload       F11 full screen      Ctrl+Q quit
"""


def instance_key(store):
    digest = hashlib.sha1(os.path.abspath(store.dir).encode("utf-8")).hexdigest()[:12]
    return f"bunbungo-browser-{digest}"


# -------------------------------------------------------------- app context
class AppContext:
    """Shared state for the whole application (profiles, theme, downloads…)."""

    def __init__(self, app, store, theme):
        self.app = app
        self.store = store
        self.theme = theme
        self.windows = []
        self._private_profile = None
        self._downloads = {}
        self._dl_announced = {}
        self._closed_tabs = []
        self._toast = None
        self.default_profile = QWebEngineProfile.defaultProfile()
        self._configure_profile(self.default_profile, persistent=True)
        self.downloads = self.downloads_for(self.default_profile)
        store.settingsChanged.connect(self._on_setting_changed)
        app.aboutToQuit.connect(self._on_about_to_quit)

    # ---- profiles
    def _configure_profile(self, profile, persistent):
        if persistent:
            profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.DiskHttpCache)
            profile.setHttpCacheMaximumSize(50 * 1024 * 1024)
        else:
            profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.MemoryHttpCache)
            profile.setHttpCacheMaximumSize(16 * 1024 * 1024)
        try:
            profile.setSpellCheckEnabled(False)
        except Exception:
            pass
        s = profile.settings()
        attr = QWebEngineSettings.WebAttribute
        settings = [
            (attr.WebGLEnabled, False),
            (attr.Accelerated2dCanvasEnabled, False),
            (attr.PluginsEnabled, False),
            (attr.PdfViewerEnabled, False),
            (attr.ScrollAnimatorEnabled, False),
            (attr.DnsPrefetchEnabled, False),
            (attr.HyperlinkAuditingEnabled, False),
            (attr.FullScreenSupportEnabled, True),
            (attr.JavascriptCanOpenWindows, True),
            (attr.PlaybackRequiresUserGesture, True),
            (attr.ForceDarkMode, bool(self.store.get("force_dark"))),
        ]
        for a, value in settings:
            try:
                s.setAttribute(a, value)
            except Exception:
                pass

    def private_profile(self):
        if self._private_profile is None:
            p = QWebEngineProfile(self.app)
            self._configure_profile(p, persistent=False)
            self._private_profile = p
            self.downloads_for(p)
        return self._private_profile

    def downloads_for(self, profile):
        key = id(profile)
        mgr = self._downloads.get(key)
        if mgr is None:
            mgr = DownloadManager(profile, self.store)
            mgr.itemChanged.connect(self._on_download_item)
            mgr.listChanged.connect(self._on_downloads_list)
            self._downloads[key] = mgr
        return mgr

    def _on_setting_changed(self, key, value):
        if key == "force_dark":
            profiles = [self.default_profile]
            if self._private_profile is not None:
                profiles.append(self._private_profile)
            attr = QWebEngineSettings.WebAttribute.ForceDarkMode
            for p in profiles:
                try:
                    p.settings().setAttribute(attr, bool(value))
                except Exception:
                    pass

    # ---- windows
    def register_window(self, win):
        if win not in self.windows:
            self.windows.append(win)

    def unregister_window(self, win):
        if win in self.windows:
            self.windows.remove(win)

    def active_window(self):
        w = self.app.activeWindow()
        if isinstance(w, BrowserWindow):
            return w
        visible = [x for x in self.windows if x.isVisible()]
        if visible:
            return visible[-1]
        return self.windows[-1] if self.windows else None

    def main_window(self):
        for w in reversed(self.windows):
            if not w.is_private:
                return w
        return self.active_window()

    def open_private_window(self, urls=None):
        win = BrowserWindow(self, private=True, initial_urls=urls or [])
        show_window(win)
        return win

    # ---- downloads notifications
    def _on_download_item(self, item):
        key = id(item)
        last = self._dl_announced.get(key)
        if last == item.state:
            return
        self._dl_announced[key] = item.state
        if item.state == "downloading" and last is None:
            self.toast(f"Downloading {item.name}")
        elif item.state == "completed":
            self.toast(f"Downloaded {item.name}")
        elif item.state == "interrupted":
            self.toast(f"Download failed: {item.name}")

    def _on_downloads_list(self):
        for w in list(self.windows):
            try:
                w.refresh_downloads_button()
            except RuntimeError:
                pass

    # ---- recently closed tabs
    def push_closed_tab(self, url, title):
        self._closed_tabs.insert(0, {"url": url, "title": title or url})
        del self._closed_tabs[12:]

    def pop_closed_tab(self):
        return self._closed_tabs.pop(0) if self._closed_tabs else None

    # ---- toast
    def toast(self, text):
        if self._toast is None:
            self._toast = Toast()
        self._toast.show_message(text, self.active_window())

    def _on_about_to_quit(self):
        try:
            self.store._flush_history()
        except Exception:
            pass
        try:
            self.store.save_settings()
        except Exception:
            pass


# ---------------------------------------------------------------- WebView --
class WebPage(QWebEnginePage):
    def javaScriptConsoleMessage(self, level, message, line_number, source_id):
        # Keep the terminal quiet; pages log plenty on their own.
        return


class WebView(QWebEngineView):
    def __init__(self, tab):
        super().__init__(tab)
        self.tab = tab
        self.browser = tab.browser
        page = WebPage(tab.browser.profile, self)
        self.setPage(page)
        page.fullScreenRequested.connect(self.browser.handle_fullscreen_request)
        page.linkHovered.connect(self._on_link_hovered)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.DefaultContextMenu)

    def createWindow(self, window_type):
        tab = self.browser.new_tab(None, activate=True, focus=False)
        view = tab.ensure_view()
        return view

    def _on_link_hovered(self, url):
        if self.tab.browser.current_tab() is self.tab:
            self.browser.set_hover_url(url)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            if self.browser.handle_escape():
                event.accept()
                return
        super().keyPressEvent(event)

    def contextMenuEvent(self, event):
        self.browser.show_page_context_menu(self, event.globalPos())


# ------------------------------------------------------------- TabContent --
class TabContent(QWidget):
    """One browser tab: either a native page or a lazily-created web view."""

    def __init__(self, browser):
        super().__init__()
        self.browser = browser
        self.stack = QStackedLayout(self)
        self.stack.setContentsMargins(0, 0, 0, 0)
        self.view = None
        self.native = None
        self.internal_name = None
        self.url = HOME_URL
        self.title = "New tab"
        self.favicon = None
        self.loading = False
        self.last_progress = 0
        self.hidden_since = None
        self.zoom = 1.0
        self._create_native("newtab")
        self.setAutoFillBackground(False)

    # ---- native pages
    def _create_native(self, name):
        page = self.browser.create_native_page(name)
        if page is None:
            page = NewTabPage(self.browser)
            name = "newtab"
        self.native = page
        self.stack.addWidget(page)
        self.stack.setCurrentWidget(page)
        self.internal_name = name
        self.url = QUrl("bunbungo://" + name)
        self.title = INTERNAL_TITLES.get(name, "New tab")
        self.favicon = None
        self.loading = False
        self.last_progress = 0

    def _clear_native(self):
        page = self.native
        self.native = None
        if page is not None:
            try:
                self.stack.removeWidget(page)
            except Exception:
                pass
            page.hide()
            page.setParent(None)
            page.deleteLater()

    def _show_internal(self, name):
        self._destroy_view()
        self._clear_native()
        self._create_native(name)
        self.browser.on_tab_internal(self)

    # ---- web view
    def ensure_view(self):
        if self.view is not None:
            return self.view
        self._clear_native()
        self.internal_name = None
        view = WebView(self)
        self.view = view
        self.stack.addWidget(view)
        self.stack.setCurrentWidget(view)
        view.urlChanged.connect(lambda u, t=self: t.browser.on_tab_url(t, u))
        view.titleChanged.connect(lambda title, t=self: t.browser.on_tab_title(t, title))
        view.iconChanged.connect(lambda icon, t=self: t.browser.on_tab_icon(t, icon))
        view.loadStarted.connect(lambda t=self: t.browser.on_tab_load_started(t))
        view.loadProgress.connect(lambda p, t=self: t.browser.on_tab_load_progress(t, p))
        view.loadFinished.connect(lambda ok, t=self: t.browser.on_tab_load_finished(t, ok))
        view.page().findTextFinished.connect(lambda res, t=self: t.browser.on_find_finished(t, res))
        try:
            view.setZoomFactor(self.zoom)
        except Exception:
            pass
        return view

    def _destroy_view(self):
        view = self.view
        self.view = None
        if view is not None:
            try:
                self.stack.removeWidget(view)
            except Exception:
                pass
            view.hide()
            view.setParent(None)
            page = view.page()
            if page is not None:
                page.deleteLater()
            view.deleteLater()

    # ---- navigation
    def navigate(self, url):
        if isinstance(url, str):
            url = self.browser.store.to_url(url)
        if not isinstance(url, QUrl) or not url.isValid() or url.isEmpty():
            return
        if url.scheme().lower() in ("bunbungo", "feather"):
            name = (url.host() or url.path().strip("/") or "newtab").lower()
            if name not in INTERNAL_PAGES:
                name = "newtab"
            self._show_internal(name)
            return
        self._clear_native()
        view = self.ensure_view()
        view.setUrl(url)

    def is_newtab(self):
        return self.native is not None and self.internal_name == "newtab" and self.view is None

    # ---- lifecycle
    def activate(self):
        self.hidden_since = None
        view = self.view
        if view is None:
            return
        try:
            page = view.page()
            if page is not None and page.lifecycleState() != LifecycleState.Active:
                page.setLifecycleState(LifecycleState.Active)
        except RuntimeError:
            pass

    def deactivate(self, now):
        if self.hidden_since is None:
            self.hidden_since = now
        if self.native is not None and self.internal_name == "newtab":
            pass

    def page_state(self):
        if self.view is None:
            return None
        try:
            page = self.view.page()
            return page.lifecycleState() if page is not None else None
        except RuntimeError:
            return None

    def set_page_state(self, state):
        if self.view is None:
            return
        try:
            page = self.view.page()
            if page is not None and page.lifecycleState() != state:
                page.setLifecycleState(state)
        except RuntimeError:
            pass

    # ---- misc
    def focus_default(self):
        if self.native is not None:
            if isinstance(self.native, NewTabPage):
                self.native.focus_search()
            else:
                self.native.setFocus()
        elif self.view is not None:
            self.view.setFocus()

    def set_zoom_factor(self, factor):
        self.zoom = max(0.25, min(5.0, float(factor)))
        if self.view is not None:
            try:
                self.view.setZoomFactor(self.zoom)
            except RuntimeError:
                pass

    def zoom_percent(self):
        return int(round(self.zoom * 100))

    def page_url_string(self):
        if self.view is not None:
            try:
                s = self.view.url().toString()
                if s and s != "about:blank":
                    return s
            except RuntimeError:
                pass
        return self.url.toString()

    def tooltip_text(self):
        url = self.page_url_string()
        if url.startswith("bunbungo://newtab"):
            return "New tab"
        if url.startswith("bunbungo://"):
            return self.title
        title = (self.title or url).strip()
        return f"{title}\n{url}" if url else title

    def dispose(self):
        self._destroy_view()
        self._clear_native()


# ----------------------------------------------------------- BrowserWindow
ZOOM_LEVELS = [25, 33, 50, 67, 75, 80, 90, 100, 110, 125, 150, 175, 200, 250, 300, 400, 500]


class BrowserWindow(QMainWindow):
    def __init__(self, context, private=False, initial_urls=None):
        super().__init__()
        self.context = context
        self.store = context.store
        self.theme = context.theme
        self.is_private = bool(private)
        self.profile = context.private_profile() if private else context.default_profile
        self.downloads = context.downloads_for(self.profile)
        self.tab_widgets = []
        self._action_icons = []
        self._fs_restore_max = False
        self._page_fullscreen = False
        self._hover_url = ""
        self._status_text = "Ready"
        self._find_open = False
        self._resize_cursor_widget = None
        self._resize_orig_cursor = None
        self._closed = False

        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint)
        self.setWindowTitle("BunbunGo Private" if self.is_private else "BunbunGo")
        self.setWindowIcon(QIcon(asset_path("icon.png")))
        self.setMinimumSize(760, 500)
        self.setAcceptDrops(True)

        self._build_ui()
        self._build_actions()
        self._connect_store()

        # window geometry
        restored = False
        geo = self.store.get("window_geometry")
        if geo:
            try:
                restored = self.restoreGeometry(QByteArray.fromBase64(geo.encode("ascii")))
            except Exception:
                restored = False
        if not restored:
            self.resize(1180, 780)
            self._center_on_screen()
        self._start_maximized = bool(
            restored and not self.is_private and self.store.get("was_maximized")
        )

        # timers
        self.sweep_timer = QTimer(self)
        self.sweep_timer.setInterval(10_000)
        self.sweep_timer.timeout.connect(self.sweep_tabs)
        self.ram_timer = QTimer(self)
        self.ram_timer.setInterval(4_000)
        self.ram_timer.timeout.connect(self.update_ram)
        self.ram_timer.start()

        # initial tabs & chrome state
        self._open_initial_tabs(initial_urls or [])
        self._apply_initial_settings()
        self.refresh_bookmark_bar()
        self.refresh_downloads_button()
        self._sync_max_button()
        self.update_ram()
        self.theme.changed.connect(self._on_theme_changed)
        self.context.register_window(self)
        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self)

    # ================================================================ UI
    def _center_on_screen(self):
        scr = QApplication.primaryScreen()
        if scr is not None:
            g = scr.availableGeometry()
            x = g.x() + max(0, (g.width() - self.width()) // 2)
            y = g.y() + max(0, (g.height() - self.height()) // 2 - 20)
            self.move(x, y)

    def _build_ui(self):
        root = QWidget()
        root.setObjectName("Root")
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(1, 1, 1, 1)
        outer.setSpacing(0)
        self._root = root

        # ---- title bar
        self.titlebar = TitleBar()
        self.titlebar.setObjectName("TitleBar")
        self.titlebar.setFixedHeight(40)
        tl = QHBoxLayout(self.titlebar)
        tl.setContentsMargins(6, 0, 0, 0)
        tl.setSpacing(2)

        self.logo_btn = LogoButton(30, 24)
        self.logo_btn.setToolTip("BunbunGo menu")
        self.logo_btn.clicked.connect(lambda: self.show_main_menu(self.logo_btn))
        tl.addWidget(self.logo_btn, 0, Qt.AlignmentFlag.AlignVCenter)

        self.tabs = BunbunGoTabBar()
        self.tabs.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        self.tabs.currentChanged.connect(self._on_current_tab_changed)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.tabMoved.connect(self._on_tab_moved)
        self.tabs.tabContextMenu.connect(self.show_tab_context_menu)
        self.tabs.newTabRequested.connect(lambda: self.new_tab(None, focus=True))
        self.tabs.stepRequested.connect(self.cycle_tab)
        tl.addWidget(self.tabs, 0, Qt.AlignmentFlag.AlignVCenter)

        self.new_tab_btn = IconButton("plus", "New tab (Ctrl+T)", 30, 16, "text_muted")
        self.new_tab_btn.clicked.connect(lambda: self.new_tab(None, focus=True))
        tl.addWidget(self.new_tab_btn, 0, Qt.AlignmentFlag.AlignVCenter)

        self.drag_area = DragArea()
        self.drag_area.setMinimumWidth(24)
        tl.addWidget(self.drag_area, 1)

        self.private_badge = QLabel("Private")
        self.private_badge.setObjectName("PrivateBadge")
        self.private_badge.setVisible(self.is_private)
        tl.addWidget(self.private_badge, 0, Qt.AlignmentFlag.AlignVCenter)
        tl.addSpacing(6)

        self.min_btn = IconButton("minimize", "Minimize", 38, 15, "text_muted")
        self.min_btn.clicked.connect(self.showMinimized)
        self.max_btn = IconButton("maximize", "Maximize", 38, 14, "text_muted")
        self.max_btn.clicked.connect(self.toggle_maximize)
        self.close_btn = IconButton("close", "Close", 38, 14, color_role="close")
        self.close_btn.clicked.connect(self.close)
        tl.addWidget(self.min_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        tl.addWidget(self.max_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        tl.addWidget(self.close_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        outer.addWidget(self.titlebar)

        # ---- toolbar
        self.toolbar = QFrame()
        self.toolbar.setObjectName("Toolbar")
        self.toolbar.setFixedHeight(48)
        bl = QHBoxLayout(self.toolbar)
        bl.setContentsMargins(8, 5, 8, 5)
        bl.setSpacing(2)

        self.back_btn = IconButton("back", "Back (Alt+Left)", 34, 18)
        self.back_btn.clicked.connect(self.go_back)
        self.fwd_btn = IconButton("forward", "Forward (Alt+Right)", 34, 18)
        self.fwd_btn.clicked.connect(self.go_forward)
        self.reload_btn = IconButton("reload", "Reload (Ctrl+R)", 34, 17)
        self.reload_btn.clicked.connect(self.reload_or_stop)
        self.home_btn = IconButton("home", "New tab (Home)", 34, 18)
        self.home_btn.clicked.connect(self.go_home)
        bl.addWidget(self.back_btn)
        bl.addWidget(self.fwd_btn)
        bl.addWidget(self.reload_btn)
        bl.addWidget(self.home_btn)

        self.address = AddressBar(self.store)
        self.address.submitted.connect(self.navigate_text)
        self.address.bookmarkToggled.connect(self._toggle_bookmark)
        self.address.zoomResetRequested.connect(self.zoom_reset)
        self.address.escaped.connect(self.focus_current_content)
        self.address.securityClicked.connect(self._show_security_info)
        addr_wrap = QHBoxLayout()
        addr_wrap.setContentsMargins(4, 0, 4, 0)
        addr_wrap.addWidget(self.address)
        bl.addLayout(addr_wrap, 1)

        self.downloads_btn = IconButton("download", "Downloads (Ctrl+J)", 34, 18)
        self.downloads_btn.clicked.connect(lambda: self.open_internal("downloads"))
        self.menu_btn = IconButton("menu", "Menu", 34, 18)
        self.menu_btn.clicked.connect(lambda: self.show_main_menu(self.menu_btn))
        bl.addWidget(self.downloads_btn)
        bl.addWidget(self.menu_btn)
        outer.addWidget(self.toolbar)

        # ---- progress line
        self.progress = ProgressLine()
        outer.addWidget(self.progress)

        # ---- bookmarks bar
        self.bookmark_bar = QFrame()
        self.bookmark_bar.setObjectName("BookmarkBar")
        self.bookmark_bar.setFixedHeight(36)
        bbl = QHBoxLayout(self.bookmark_bar)
        bbl.setContentsMargins(8, 2, 8, 2)
        bbl.setSpacing(0)
        self.bookmark_scroll = QScrollArea()
        self.bookmark_scroll.setWidgetResizable(True)
        self.bookmark_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.bookmark_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.bookmark_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.bookmark_scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        self.bookmark_scroll.viewport().setAutoFillBackground(False)
        self.bookmark_scroll.setFixedHeight(31)
        self.bookmark_chips_host = QWidget()
        self.bookmark_chips_host.setStyleSheet("background: transparent;")
        self.bookmark_chips = QHBoxLayout(self.bookmark_chips_host)
        self.bookmark_chips.setContentsMargins(2, 0, 2, 0)
        self.bookmark_chips.setSpacing(2)
        self.bookmark_scroll.setWidget(self.bookmark_chips_host)
        bbl.addWidget(self.bookmark_scroll)
        outer.addWidget(self.bookmark_bar)

        # ---- find bar
        self.find_bar = FindBar()
        self.find_bar.searchChanged.connect(self._on_find_text_changed)
        self.find_bar.nextRequested.connect(self.find_next)
        self.find_bar.closed.connect(self.close_find)
        self.find_bar.hide()
        outer.addWidget(self.find_bar)

        # ---- content
        self.stack = QStackedWidget()
        self.stack.setObjectName("ContentArea")
        outer.addWidget(self.stack, 1)

        # ---- status bar
        self.status_bar = QFrame()
        self.status_bar.setObjectName("StatusBar")
        self.status_bar.setFixedHeight(24)
        sl = QHBoxLayout(self.status_bar)
        sl.setContentsMargins(10, 0, 10, 0)
        sl.setSpacing(10)
        self.status_left = QLabel("Ready")
        self.status_left.setObjectName("StatusText")
        self.status_left.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.ram_label = QLabel("")
        self.ram_label.setObjectName("StatusText")
        self.ram_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        sl.addWidget(self.status_left, 1)
        sl.addWidget(self.ram_label, 0)
        outer.addWidget(self.status_bar)

    def _build_actions(self):
        self.act_new_tab = self._make_action("New tab", "Ctrl+T", lambda: self.new_tab(None, focus=True), "plus")
        self.act_new_window = self._make_action("New window", "Ctrl+N", self.open_new_window, "window")
        self.act_private = self._make_action("New private window", "Ctrl+Shift+N", lambda: self.context.open_private_window(), "private", "accent", checkable=False)
        self.act_reopen = self._make_action("Reopen closed tab", "Ctrl+Shift+T", self.reopen_closed_tab, "history")
        self.act_close_tab = self._make_action("Close tab", "Ctrl+W", lambda: self.close_tab(self.current_index()), "close")
        self.act_focus_url = self._make_action("Open address bar", "Ctrl+L", self.focus_address, "search")
        self.act_back = self._make_action("Back", "Alt+Left", self.go_back, "back")
        self.act_forward = self._make_action("Forward", "Alt+Right", self.go_forward, "forward")
        self.act_reload = self._make_action("Reload", ["Ctrl+R", "F5"], self.reload_or_stop, "reload")
        self.act_hard_reload = self._make_action("Reload and bypass cache", "Ctrl+Shift+R", self.hard_reload)
        self.act_home = self._make_action("New tab / Home", "Alt+Home", self.go_home, "home")
        self.act_history = self._make_action("History", "Ctrl+H", lambda: self.open_internal("history"), "history")
        self.act_bookmarks = self._make_action("Bookmarks", "Ctrl+Shift+O", lambda: self.open_internal("bookmarks"), "bookmark", "pink")
        self.act_bbar = self._make_action("Show bookmarks bar", "Ctrl+Shift+B", self.toggle_bookmarks_bar, "bookmark")
        self.act_downloads = self._make_action("Downloads", "Ctrl+J", lambda: self.open_internal("downloads"), "download")
        self.act_find = self._make_action("Find in page", "Ctrl+F", self.show_find, "search")
        self.act_find_next = self._make_action("Find next", "F3", lambda: self.find_next(False))
        self.act_find_prev = self._make_action("Find previous", "Shift+F3", lambda: self.find_next(True))
        self.act_zoom_in = self._make_action("Zoom in", ["Ctrl+Plus", "Ctrl+="], lambda: self.zoom_step(1), "zoom_in")
        self.act_zoom_out = self._make_action("Zoom out", "Ctrl+Minus", lambda: self.zoom_step(-1), "zoom_out")
        self.act_zoom_reset = self._make_action("Reset zoom", "Ctrl+0", self.zoom_reset)
        self.act_print = self._make_action("Print / Save as PDF…", "Ctrl+P", self.save_pdf, "external")
        self.act_save = self._make_action("Save page as…", "Ctrl+S", self.save_page, "download")
        self.act_source = self._make_action("View page source", "Ctrl+U", self.view_source, "window")
        self.act_fullscreen = self._make_action("Full screen", "F11", self.toggle_fullscreen, "maximize")
        self.act_settings = self._make_action("Settings", None, lambda: self.open_internal("settings"), "settings")
        self.act_about = self._make_action("About BunbunGo", None, lambda: self.open_internal("about"), "heart", "pink")
        self.act_quit = self._make_action("Quit BunbunGo", "Ctrl+Q", self.quit_app, "close", "red")
        self.act_next_tab = self._make_action("Next tab", ["Ctrl+Tab", "Ctrl+PageDown"], lambda: self.cycle_tab(1))
        self.act_prev_tab = self._make_action("Previous tab", ["Ctrl+Shift+Tab", "Ctrl+PageUp"], lambda: self.cycle_tab(-1))
        self._tab_number_actions = []
        for i in range(9):
            act = self._make_action(f"Tab {i + 1}", f"Ctrl+{i + 1}", lambda idx=i: self.select_tab_number(idx))
            self._tab_number_actions.append(act)
        # Initially disabled until a web view exists.
        self.act_back.setEnabled(False)
        self.act_forward.setEnabled(False)

    def _make_action(self, text, shortcuts, slot, icon_name=None, role="text", checkable=False):
        act = QAction(text, self)
        if shortcuts:
            if isinstance(shortcuts, str):
                shortcuts = [shortcuts]
            act.setShortcuts([QKeySequence(s) for s in shortcuts])
        if icon_name:
            act.setIcon(make_icon(icon_name, self.theme.color(role), 16))
            self._action_icons.append((act, icon_name, role))
        act.setCheckable(checkable)
        act.triggered.connect(lambda checked=False: slot())
        self.addAction(act)
        return act

    def _connect_store(self):
        self.store.settingsChanged.connect(self._on_setting_changed)
        self.store.bookmarksChanged.connect(self._on_bookmarks_changed)

    def _apply_initial_settings(self):
        self.bookmark_bar.setVisible(bool(self.store.get("bookmarks_bar")))
        self.status_bar.setVisible(bool(self.store.get("show_status_bar")))


    # ============================================================ tab helpers
    def current_index(self):
        idx = self.tabs.currentIndex()
        return idx if 0 <= idx < len(self.tab_widgets) else -1

    def current_tab(self):
        idx = self.current_index()
        return self.tab_widgets[idx] if idx >= 0 else None

    def tab_index(self, tab):
        try:
            return self.tab_widgets.index(tab)
        except ValueError:
            return -1

    def create_native_page(self, name):
        if name == "history":
            return HistoryPage(self)
        if name == "bookmarks":
            return BookmarksPage(self)
        if name == "downloads":
            return DownloadsPage(self)
        if name == "settings":
            return SettingsPage(self)
        if name == "about":
            return AboutPage(self)
        return NewTabPage(self)

    def _tab_label(self, tab):
        title = " ".join((tab.title or "").split())
        if not title:
            url = tab.page_url_string()
            if url.startswith("bunbungo://"):
                return INTERNAL_TITLES.get(tab.internal_name or "", "New tab")
            title = self.store.pretty_url(url) or "New tab"
        if len(title) > 80:
            title = title[:79] + "…"
        return title

    def _tab_icon(self, tab):
        if tab.view is None and tab.internal_name:
            role = INTERNAL_COLORS.get(tab.internal_name, "accent")
            name = INTERNAL_ICONS.get(tab.internal_name, "bunbungo")
            return make_icon(name, self.theme.color(role), 16, filled=(name == "bookmark"))
        if tab.favicon is not None:
            try:
                if not tab.favicon.isNull():
                    return tab.favicon
            except Exception:
                pass
        return make_icon("globe", self.theme.color("text_muted"), 16)

    def _refresh_tab(self, index):
        if not (0 <= index < len(self.tab_widgets)):
            return
        tab = self.tab_widgets[index]
        self.tabs.setTabText(index, self._tab_label(tab))
        self.tabs.setTabIcon(index, self._tab_icon(tab))
        self.tabs.setTabToolTip(index, tab.tooltip_text())

    def _arg_to_url(self, raw):
        raw = (raw or "").strip()
        if not raw:
            return None
        if os.path.exists(raw):
            return QUrl.fromLocalFile(os.path.abspath(raw))
        return self.store.to_url(raw)

    def _open_initial_tabs(self, urls):
        session = None
        if not self.is_private and self.store.get("restore_session"):
            session = self.store.load_session()
        restored = False
        if session:
            for entry in session.get("tabs", []):
                u = self.store.to_url(entry.get("url") or "")
                if u is None:
                    continue
                self.new_tab(u, activate=False)
                restored = True
            if restored:
                idx = max(0, min(session.get("active", 0), len(self.tab_widgets) - 1))
                self.tabs.blockSignals(True)
                self.tabs.setCurrentIndex(idx)
                self.tabs.blockSignals(False)
                self._on_current_tab_changed(idx)
        urls = [u for u in urls if u]
        if urls:
            start = 0
            if not self.tab_widgets:
                u = self._arg_to_url(urls[0])
                if u is not None:
                    self.new_tab(u, activate=True)
                    start = 1
            for raw in urls[start:]:
                u = self._arg_to_url(raw)
                if u is not None:
                    self.new_tab(u, activate=True)
        if not self.tab_widgets:
            self.new_tab(None, activate=True)

    def new_tab(self, url=None, activate=True, focus=False, index=None):
        tab = TabContent(self)
        pos = len(self.tab_widgets) if index is None else max(0, min(index, len(self.tab_widgets)))
        self.tab_widgets.insert(pos, tab)
        self.tabs.blockSignals(True)
        self.tabs.insertTab(pos, self._tab_icon(tab), self._tab_label(tab))
        self.tabs.setTabToolTip(pos, tab.tooltip_text())
        self._install_tab_close_button(pos, tab)
        self.tabs.blockSignals(False)
        self.tabs.relayout_tabs()
        self._update_tabs_budget()
        self.stack.addWidget(tab)
        self._refresh_tab(pos)
        target = self.store.to_url(url) if isinstance(url, str) else url
        if target is not None and target.toString() != "bunbungo://newtab":
            tab.navigate(target)
            idx = self.tab_index(tab)
            if idx >= 0:
                self._refresh_tab(idx)
        if activate or self.tabs.count() == 1:
            if self.tabs.currentIndex() != pos:
                self.tabs.blockSignals(True)
                self.tabs.setCurrentIndex(pos)
                self.tabs.blockSignals(False)
            self._on_current_tab_changed(pos)
        if focus and activate:
            QTimer.singleShot(0, self.focus_current_content)
        return tab

    def _install_tab_close_button(self, index, tab):
        btn = IconButton("close", "Close tab", 22, 11, "text_faint", color_role_hover="red")
        btn.clicked.connect(lambda: self.close_tab(self.tab_index(tab)))
        self.tabs.setTabButton(index, QTabBar.ButtonPosition.RightSide, btn)

    def close_tab(self, index):
        if not (0 <= index < len(self.tab_widgets)):
            return
        if len(self.tab_widgets) <= 1:
            self.close()
            return
        was_current = index == self.current_index()
        tab = self.tab_widgets[index]
        if not self.is_private:
            url_str = tab.page_url_string()
            if url_str.startswith(("http://", "https://")):
                self.context.push_closed_tab(url_str, tab.title)
        self.tab_widgets.pop(index)
        self.tabs.blockSignals(True)
        self.tabs.removeTab(index)
        new_idx = self.tabs.currentIndex()
        self.tabs.blockSignals(False)
        self.tabs.relayout_tabs()
        self._update_tabs_budget()
        self.stack.removeWidget(tab)
        tab.dispose()
        tab.hide()
        tab.setParent(None)
        tab.deleteLater()
        if was_current and 0 <= new_idx < len(self.tab_widgets):
            self._on_current_tab_changed(new_idx)

    def _on_tab_moved(self, from_index, to_index):
        if 0 <= from_index < len(self.tab_widgets) and 0 <= to_index < len(self.tab_widgets):
            tab = self.tab_widgets.pop(from_index)
            self.tab_widgets.insert(to_index, tab)

    def select_tab(self, index):
        if 0 <= index < len(self.tab_widgets) and index != self.tabs.currentIndex():
            self.tabs.setCurrentIndex(index)

    def select_tab_number(self, i):
        n = len(self.tab_widgets)
        if n <= 0:
            return
        if i >= 8:
            self.select_tab(n - 1)
        else:
            self.select_tab(min(i, n - 1))

    def cycle_tab(self, delta):
        n = len(self.tab_widgets)
        if n <= 1:
            return
        self.select_tab((self.current_index() + delta) % n)

    def reopen_closed_tab(self):
        entry = self.context.pop_closed_tab()
        if entry is None:
            self.toast("No recently closed tabs")
            return
        self.new_tab(entry["url"], activate=True, focus=True)

    def _on_current_tab_changed(self, index):
        if not (0 <= index < len(self.tab_widgets)):
            return
        if self._closed:
            return
        tab = self.tab_widgets[index]
        self.stack.setCurrentWidget(tab)
        tab.activate()
        now = time.monotonic()
        for i, other in enumerate(self.tab_widgets):
            if other is not tab:
                other.deactivate(now)
        # close find bar when switching pages
        if self._find_open:
            self.close_find()
        # chrome state
        if tab.view is not None:
            self.address.set_url(tab.url)
        else:
            self.address.set_url(tab.url)
        self._update_bookmark_state()
        self._update_nav_buttons()
        self._update_zoom_ui()
        self._hover_url = ""
        if tab.loading and tab.view is not None:
            self.progress.start()
            self.progress.set_progress(max(tab.last_progress, 12))
            self.reload_btn.set_icon_name("close", tip="Stop loading (Esc)")
            self._set_status("Loading…")
        else:
            self.progress.abort()
            self.reload_btn.set_icon_name("reload", tip="Reload (Ctrl+R)")
            self._set_status("Ready")
        self._update_window_title()
        QTimer.singleShot(0, lambda t=tab: self._focus_if_current(t))

    def _focus_if_current(self, tab):
        if self._closed:
            return
        if self.current_tab() is tab and not self.address.input.hasFocus():
            tab.focus_default()

    def open_internal(self, name):
        url = QUrl("bunbungo://" + name)
        tab = self.current_tab()
        if tab is not None and tab.is_newtab():
            tab.navigate(url)
            self.focus_current_content()
        else:
            self.new_tab(url, activate=True, focus=True)

    def open_new_window(self):
        win = BrowserWindow(self.context)
        show_window(win)
        return win

    def focus_address(self):
        self.address.focus_url()

    def focus_current_content(self):
        tab = self.current_tab()
        if tab is not None:
            tab.focus_default()

    # ====================================================== tab signal slots
    def on_tab_internal(self, tab):
        idx = self.tab_index(tab)
        if idx < 0:
            return
        self._refresh_tab(idx)
        if tab is self.current_tab():
            self.address.set_url(tab.url, force=True)
            self._update_bookmark_state()
            self._update_nav_buttons()
            self._update_zoom_ui()
            self.progress.abort()
            self.reload_btn.set_icon_name("reload", tip="Reload (Ctrl+R)")
            self._hover_url = ""
            self._set_status("Ready")
            self._update_window_title()

    def on_tab_url(self, tab, url):
        tab.url = url
        idx = self.tab_index(tab)
        if idx < 0:
            return
        self._refresh_tab(idx)
        if tab is self.current_tab():
            self.address.set_url(url, force=not self.address.input.hasFocus())
            self._update_bookmark_state()
            self._update_nav_buttons()
            self._update_window_title()

    def on_tab_title(self, tab, title):
        tab.title = (title or "").strip() or self.store._title_from_url(tab.page_url_string())
        idx = self.tab_index(tab)
        if idx < 0:
            return
        self._refresh_tab(idx)
        if tab is self.current_tab():
            self._update_window_title()

    def on_tab_icon(self, tab, icon):
        tab.favicon = icon if (icon is not None and not icon.isNull()) else None
        idx = self.tab_index(tab)
        if idx >= 0:
            self._refresh_tab(idx)

    def on_tab_load_started(self, tab):
        if self.tab_index(tab) < 0:
            return
        tab.loading = True
        tab.last_progress = 0
        if tab is self.current_tab():
            self.progress.start()
            self.reload_btn.set_icon_name("close", tip="Stop loading (Esc)")
            self._hover_url = ""
            self._set_status("Loading…")
            self._update_nav_buttons()

    def on_tab_load_progress(self, tab, p):
        tab.last_progress = p
        if tab is self.current_tab():
            self.progress.set_progress(p)

    def on_tab_load_finished(self, tab, ok):
        tab.loading = False
        idx = self.tab_index(tab)
        if idx < 0:
            return
        if tab is self.current_tab():
            self.progress.finish()
            self.reload_btn.set_icon_name("reload", tip="Reload (Ctrl+R)")
            self._set_status("Ready")
            self._update_nav_buttons()
            self._update_zoom_ui()
        if not self.is_private and tab.view is not None:
            url = tab.page_url_string()
            if ok and url.startswith(("http://", "https://")):
                self.store.add_visit(url, tab.title)

    # ============================================================== navigation
    def navigate_text(self, text):
        url = self.store.to_url(text)
        if url is None:
            return
        tab = self.current_tab()
        if tab is None:
            self.new_tab(url, activate=True, focus=True)
            return
        tab.navigate(url)
        QTimer.singleShot(0, self.focus_current_content)

    def go_back(self):
        tab = self.current_tab()
        if tab is not None and tab.view is not None:
            tab.view.back()

    def go_forward(self):
        tab = self.current_tab()
        if tab is not None and tab.view is not None:
            tab.view.forward()

    def reload_or_stop(self):
        tab = self.current_tab()
        if tab is None:
            return
        if tab.view is None:
            if tab.internal_name == "newtab":
                tab.focus_default()
            return
        if tab.loading:
            tab.view.stop()
        else:
            tab.view.reload()

    def hard_reload(self):
        tab = self.current_tab()
        if tab is not None and tab.view is not None:
            tab.view.page().triggerAction(QWebEnginePage.WebAction.ReloadAndBypassCache)

    def go_home(self):
        tab = self.current_tab()
        if tab is None:
            self.new_tab(None, activate=True, focus=True)
            return
        if tab.view is None and tab.internal_name == "newtab":
            tab.focus_default()
            return
        tab.navigate(HOME_URL)
        QTimer.singleShot(0, self.focus_current_content)

    # ============================================================== chrome state
    def _update_window_title(self):
        tab = self.current_tab()
        base = "BunbunGo Private" if self.is_private else "BunbunGo"
        if tab is None or (tab.view is None and tab.internal_name in ("newtab", None)):
            self.setWindowTitle(base)
            return
        title = " ".join((tab.title or "").split())
        if len(title) > 60:
            title = title[:57] + "…"
        if title:
            self.setWindowTitle(f"{title} — {base}")
        else:
            self.setWindowTitle(base)

    def _update_nav_buttons(self):
        tab = self.current_tab()
        can_back = can_fwd = False
        has_view = tab is not None and tab.view is not None
        if has_view:
            try:
                h = tab.view.history()
                can_back = h.canGoBack()
                can_fwd = h.canGoForward()
            except Exception:
                can_back = can_fwd = False
        self.back_btn.setEnabled(can_back)
        self.fwd_btn.setEnabled(can_fwd)
        self.act_back.setEnabled(can_back)
        self.act_forward.setEnabled(can_fwd)
        self.reload_btn.setEnabled(has_view)
        self.act_reload.setEnabled(has_view)
        self.act_hard_reload.setEnabled(has_view)
        self.act_print.setEnabled(has_view)
        self.act_save.setEnabled(has_view)
        self.act_source.setEnabled(has_view)
        self.act_zoom_in.setEnabled(has_view)
        self.act_zoom_out.setEnabled(has_view)
        self.act_zoom_reset.setEnabled(has_view)

    def _update_bookmark_state(self):
        tab = self.current_tab()
        if tab is not None and tab.view is not None:
            url = tab.page_url_string()
            self.address.set_bookmarked(self.store.is_bookmarked(url) if url.startswith(("http://", "https://")) else False)
        else:
            self.address.set_bookmarked(False)

    def _update_zoom_ui(self):
        tab = self.current_tab()
        pct = tab.zoom_percent() if (tab is not None and tab.view is not None) else 100
        self.address.set_zoom(pct)

    def _toggle_bookmark(self, url):
        tab = self.current_tab()
        if tab is None or tab.view is None:
            self.toast("Bookmarks work on web pages")
            return
        current = tab.page_url_string()
        if not current.startswith(("http://", "https://")):
            self.toast("Bookmarks work on web pages")
            return
        if self.store.is_bookmarked(current):
            self.store.remove_bookmark(current)
            self.toast("Bookmark removed")
        else:
            self.store.add_bookmark(current, tab.title)
            self.toast("Bookmark added")
        self._update_bookmark_state()

    def _remove_bookmark(self, url):
        self.store.remove_bookmark(url)
        self.toast("Bookmark removed")

    def _on_bookmarks_changed(self):
        self.refresh_bookmark_bar()
        self._update_bookmark_state()

    def refresh_bookmark_bar(self):
        clear_layout(self.bookmark_chips)
        if not self.store.bookmarks:
            lbl = QLabel("Bookmarks you add appear here — press Ctrl+D on any page")
            lbl.setObjectName("StatusText")
            lbl.setStyleSheet("background: transparent; padding-left: 6px;")
            self.bookmark_chips.addWidget(lbl)
        else:
            for b in self.store.bookmarks[:30]:
                chip = BookmarkChip(b)
                chip.activated.connect(self.navigate_text)
                chip.removeRequested.connect(self._remove_bookmark)
                self.bookmark_chips.addWidget(chip)
        self.bookmark_chips.addStretch(1)

    def refresh_downloads_button(self):
        try:
            active = sum(1 for i in self.downloads.items if i.is_active)
        except RuntimeError:
            return
        if active:
            self.downloads_btn.setToolTip(f"Downloads — {active} active (Ctrl+J)")
        else:
            self.downloads_btn.setToolTip("Downloads (Ctrl+J)")

    def toggle_bookmarks_bar(self):
        self.store.set("bookmarks_bar", not bool(self.store.get("bookmarks_bar")))

    # ============================================================== zoom
    def zoom_step(self, direction):
        tab = self.current_tab()
        if tab is None or tab.view is None:
            return
        pct = tab.zoom_percent()
        if direction > 0:
            nxt = next((l for l in ZOOM_LEVELS if l > pct + 1), ZOOM_LEVELS[-1])
        else:
            nxt = next((l for l in reversed(ZOOM_LEVELS) if l < pct - 1), ZOOM_LEVELS[0])
        if nxt == pct:
            return
        tab.set_zoom_factor(nxt / 100.0)
        self._update_zoom_ui()
        self.toast(f"Zoom {nxt}%")

    def zoom_reset(self):
        tab = self.current_tab()
        if tab is None or tab.view is None:
            return
        if tab.zoom_percent() == 100:
            return
        tab.set_zoom_factor(1.0)
        self._update_zoom_ui()
        self.toast("Zoom reset to 100%")

    def _show_security_info(self):
        mode, url = self.address.security_info()
        if mode == "secure":
            self.toast("Secure connection — this page uses HTTPS")
        elif mode == "insecure":
            self.toast("Not secure — this page uses plain HTTP")
        elif mode == "internal":
            self.toast("BunbunGo page — stored on this device")
        elif mode == "newtab":
            self.toast("BunbunGo — hop lightly across the web")
        else:
            self.toast(url or "Page info")

    # ============================================================== status bar
    def _set_status(self, text):
        self._status_text = text or "Ready"
        self._apply_status()

    def set_hover_url(self, url):
        self._hover_url = (url or "").strip()
        self._apply_status()

    def _apply_status(self):
        text = self._hover_url or self._status_text or "Ready"
        width = self.status_left.width() - 4
        if width > 20:
            text = elide(text, self.status_left.font(), width)
        if self.status_left.text() != text:
            self.status_left.setText(text)

    def _update_tabs_budget(self):
        try:
            fixed = (
                self.logo_btn.width()
                + self.new_tab_btn.width()
                + self.min_btn.width()
                + self.max_btn.width()
                + self.close_btn.width()
            )
            if not self.private_badge.isHidden():
                fixed += self.private_badge.width() + 6
            budget = max(120, self.width() - 2 - fixed - 16 - 24)
            self.tabs.set_width_budget(budget)
        except RuntimeError:
            pass

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, self._update_tabs_budget)
        QTimer.singleShot(0, self.tabs.relayout_tabs)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._apply_status()
        self._update_tabs_budget()

    def toast(self, text):
        self.context.toast(text)


    # ============================================================== menus
    def _exec_menu_clamped(self, menu, pos):
        menu.adjustSize()
        screen = QApplication.screenAt(pos) or QApplication.primaryScreen()
        if screen is not None:
            g = screen.availableGeometry()
            x = max(g.left() + 4, min(pos.x(), g.right() - menu.width() - 4))
            y = pos.y()
            if y + menu.height() > g.bottom() - 4:
                y = max(g.top() + 4, g.bottom() - menu.height() - 4)
            pos = QPoint(x, y)
        menu.exec(pos)

    def _populate_main_menu(self, menu):
        menu.addAction(self.act_new_tab)
        menu.addAction(self.act_new_window)
        menu.addAction(self.act_private)
        menu.addAction(self.act_reopen)
        menu.addSeparator()
        menu.addAction(self.act_history)
        menu.addAction(self.act_bookmarks)
        menu.addAction(self.act_downloads)
        menu.addSeparator()
        menu.addAction(self.act_find)
        zoom_menu = menu.addMenu(make_icon("zoom_in", self.theme.color("text_muted"), 16), "Zoom")
        zoom_menu.addAction(self.act_zoom_in)
        zoom_menu.addAction(self.act_zoom_out)
        zoom_menu.addAction(self.act_zoom_reset)
        menu.addAction(self.act_fullscreen)
        menu.addSeparator()
        menu.addAction(self.act_bbar)
        menu.addAction(self.act_settings)
        menu.addAction(self.act_about)
        menu.addSeparator()
        menu.addAction(self.act_quit)

    def show_main_menu(self, anchor):
        menu = QMenu(self)
        self._populate_main_menu(menu)
        menu.adjustSize()
        if anchor is self.menu_btn:
            pos = anchor.mapToGlobal(QPoint(anchor.width() - menu.width(), anchor.height() + 4))
        else:
            pos = anchor.mapToGlobal(QPoint(0, anchor.height() + 4))
        self._exec_menu_clamped(menu, pos)

    def show_tab_context_menu(self, index, global_pos):
        if not (0 <= index < len(self.tab_widgets)):
            return
        tab = self.tab_widgets[index]
        t = self.theme
        muted = t.color("text_muted")
        menu = QMenu(self)

        def add(text, icon_name, slot, enabled=True, role=None):
            act = menu.addAction(make_icon(icon_name, t.color(role) if role else muted, 15), text)
            act.setEnabled(enabled)
            act.triggered.connect(lambda checked=False: slot())
            return act

        add("New tab to the right", "plus", lambda: self.new_tab(None, activate=True, index=index + 1, focus=True))
        if tab.view is not None:
            add("Reload", "reload", lambda: tab.view.reload())
        add("Duplicate", "copy", lambda: self.new_tab(tab.page_url_string(), activate=True, index=index + 1, focus=True))
        url_str = tab.page_url_string()
        add(
            "Copy page address",
            "copy",
            lambda: QApplication.clipboard().setText(url_str),
            enabled=bool(url_str and not url_str.startswith("bunbungo://")),
        )
        menu.addSeparator()
        add("Close tab", "close", lambda: self.close_tab(index))
        add(
            "Close other tabs",
            "trash",
            lambda: self._close_other_tabs(index),
            enabled=len(self.tab_widgets) > 1,
            role="red",
        )
        self._exec_menu_clamped(menu, global_pos)

    def _close_other_tabs(self, keep_index):
        if not (0 <= keep_index < len(self.tab_widgets)):
            return
        keep = self.tab_widgets[keep_index]
        for i in range(len(self.tab_widgets) - 1, -1, -1):
            if self.tab_widgets[i] is not keep:
                self.close_tab(i)
        self.select_tab(self.tab_index(keep))

    def show_page_context_menu(self, view, global_pos):
        page = view.page()
        try:
            req = view.lastContextMenuRequest()
        except Exception:
            req = None
        t = self.theme
        muted = t.color("text_muted")
        WA = QWebEnginePage.WebAction
        menu = QMenu(self)

        def add(text, icon_name, slot, enabled=True, role=None):
            act = menu.addAction(make_icon(icon_name, t.color(role) if role else muted, 15), text)
            act.setEnabled(enabled)
            act.triggered.connect(lambda checked=False: slot())
            return act

        def add_action(text, icon_name, action, enabled=True):
            return add(text, icon_name, lambda: page.triggerAction(action), enabled=enabled)

        link_url = ""
        if req is not None:
            try:
                u = req.linkUrl()
                if u.isValid() and not u.isEmpty() and not u.toString().startswith("javascript:"):
                    link_url = u.toString()
            except Exception:
                link_url = ""
        if link_url:
            add("Open link in new tab", "external", lambda: self.new_tab(QUrl(link_url), activate=False), role="accent")
            add("Open link in new private window", "private", lambda: self.context.open_private_window([link_url]))
            add("Copy link address", "copy", lambda: QApplication.clipboard().setText(link_url))
            menu.addSeparator()

        media_url = ""
        if req is not None:
            try:
                if req.mediaType() == QWebEngineContextMenuRequest.MediaType.MediaTypeImage:
                    mu = req.mediaUrl()
                    if mu.isValid() and not mu.isEmpty():
                        media_url = mu.toString()
            except Exception:
                media_url = ""
        if media_url:
            add("Open image in new tab", "external", lambda: self.new_tab(QUrl(media_url), activate=False))
            add("Copy image address", "copy", lambda: QApplication.clipboard().setText(media_url))
            menu.addSeparator()

        editable = False
        if req is not None:
            try:
                editable = bool(req.isContentEditable())
            except Exception:
                editable = False
        if editable:
            add_action("Cut", "copy", WA.Cut)
            add_action("Copy", "copy", WA.Copy)
            add_action("Paste", "copy", WA.Paste)
            add_action("Select all", "copy", WA.SelectAll)
            menu.addSeparator()
        else:
            try:
                h = view.history()
                can_back = h.canGoBack()
                can_fwd = h.canGoForward()
            except Exception:
                can_back = can_fwd = False
            add_action("Back", "back", WA.Back, can_back)
            add_action("Forward", "forward", WA.Forward, can_fwd)
            add_action("Reload", "reload", WA.Reload)
            menu.addSeparator()
            add_action("Save page as…", "download", WA.SavePage)
            add("Print / Save as PDF…", "external", self.save_pdf)
            add_action("View page source", "window", WA.ViewSource)
            menu.addSeparator()
        web_url = view.url().toString()
        if web_url.startswith(("http://", "https://")):
            bookmarked = self.store.is_bookmarked(web_url)
            add(
                "Remove bookmark" if bookmarked else "Bookmark this page",
                "star_filled" if bookmarked else "star",
                lambda: self._toggle_bookmark(web_url),
                role="pink",
            )
            add("Copy page address", "copy", lambda: QApplication.clipboard().setText(web_url))
            menu.addSeparator()
        add_action("Inspect element", "settings", WA.InspectElement)
        self._exec_menu_clamped(menu, global_pos)

    # ============================================================== find bar
    def show_find(self):
        tab = self.current_tab()
        if tab is None or tab.view is None:
            self.toast("Find works on web pages")
            return
        self._find_open = True
        self.find_bar.show()
        text = self.find_bar.input.text()
        self.find_bar.open(text or "")
        if self.find_bar.input.text():
            self._run_find(self.find_bar.input.text(), False)

    def close_find(self):
        was_open = self._find_open or self.find_bar.isVisible()
        self._find_open = False
        self.find_bar.close_bar()
        self.find_bar.hide()
        if was_open:
            tab = self.current_tab()
            if tab is not None and tab.view is not None:
                try:
                    tab.view.findText("")
                except Exception:
                    pass
            self.focus_current_content()

    def _on_find_text_changed(self, text, backward):
        if self._find_open:
            self._run_find(text, backward)

    @staticmethod
    def _find_flags(backward):
        flag = getattr(QWebEnginePage, "FindFlag", None)
        if flag is not None:
            return flag.FindBackward if backward else flag(0)
        return 0

    def _run_find(self, text, backward):
        tab = self.current_tab()
        if tab is None or tab.view is None:
            return
        if not text:
            try:
                tab.view.findText("")
            except Exception:
                pass
            self.find_bar.set_result(0, 0, False)
            return
        try:
            tab.view.findText(text, self._find_flags(backward))
        except Exception:
            pass

    def find_next(self, backward):
        tab = self.current_tab()
        if tab is None or tab.view is None:
            return
        if not self._find_open:
            self.show_find()
            return
        text = self.find_bar.input.text()
        if text:
            self._run_find(text, backward)

    def on_find_finished(self, tab, result):
        if tab is not self.current_tab() or not self._find_open:
            return
        text = self.find_bar.input.text()
        try:
            total = result.numberOfMatches()
            active = result.activeMatch()
        except Exception:
            total, active = 0, 0
        self.find_bar.set_result(active + 1, total, bool(text))

    # ============================================================== print/save
    @staticmethod
    def _safe_title(title):
        keep = []
        for ch in (title or ""):
            if ch.isalnum() or ch in " -_.":
                keep.append(ch)
            elif ch in "/\\:*?\"<>|":
                keep.append("_")
        out = "".join(keep).strip(" .")
        return out[:60] or "page"

    def save_pdf(self):
        tab = self.current_tab()
        if tab is None or tab.view is None:
            self.toast("Not available on BunbunGo pages")
            return
        downloads = os.path.abspath(os.path.expanduser(self.store.get("download_dir") or "~/Downloads"))
        try:
            os.makedirs(downloads, exist_ok=True)
        except OSError:
            pass
        suggested = os.path.join(downloads, self._safe_title(tab.title) + ".pdf")
        path, _ = QFileDialog.getSaveFileName(self, "Save as PDF", suggested, "PDF files (*.pdf)")
        if not path:
            self.focus_current_content()
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        page = tab.view.page()

        def finished(file_path, ok):
            try:
                page.pdfPrintingFinished.disconnect(finished)
            except Exception:
                pass
            if ok:
                self.toast(f"Saved PDF to {os.path.basename(file_path)}")
            else:
                self.toast("Could not save PDF")

        page.pdfPrintingFinished.connect(finished)
        try:
            page.printToPdf(path)
        except Exception:
            try:
                page.pdfPrintingFinished.disconnect(finished)
            except Exception:
                pass
            self.toast("Could not save PDF")
        self.focus_current_content()

    def save_page(self):
        tab = self.current_tab()
        if tab is None or tab.view is None:
            self.toast("Not available on BunbunGo pages")
            return
        tab.view.page().triggerAction(QWebEnginePage.WebAction.SavePage)

    def view_source(self):
        tab = self.current_tab()
        if tab is None or tab.view is None:
            self.toast("Not available on BunbunGo pages")
            return
        tab.view.page().triggerAction(QWebEnginePage.WebAction.ViewSource)

    # ============================================================== window state
    def toggle_maximize(self):
        if self.isFullScreen():
            self._exit_fullscreen()
        elif self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()
        self._sync_max_button()

    def _sync_max_button(self):
        if not hasattr(self, "max_btn"):
            return
        if self.isFullScreen() or self.isMaximized():
            self.max_btn.set_icon_name("restore", tip="Restore")
        else:
            self.max_btn.set_icon_name("maximize", tip="Maximize")

    def changeEvent(self, event):
        if event.type() == QEvent.Type.WindowStateChange and hasattr(self, "max_btn"):
            self._sync_max_button()
        super().changeEvent(event)

    def _enter_fullscreen(self):
        if self.isFullScreen():
            return
        self._fs_restore_max = self.isMaximized()
        self.showFullScreen()

    def _exit_fullscreen(self):
        if not self.isFullScreen():
            return
        if self._fs_restore_max:
            self.showMaximized()
        else:
            self.showNormal()
        self._sync_max_button()

    def toggle_fullscreen(self):
        if self.isFullScreen():
            self._exit_fullscreen()
        else:
            self._enter_fullscreen()
        self._sync_max_button()

    def handle_fullscreen_request(self, request):
        try:
            request.accept()
            on = bool(request.toggleOn())
        except Exception:
            return
        self._page_fullscreen = on
        if on:
            self.raise_()
            self.activateWindow()
            self._enter_fullscreen()
        else:
            self._exit_fullscreen()
        self._sync_max_button()

    def handle_escape(self):
        if self._find_open:
            self.close_find()
            return True
        if self._page_fullscreen:
            tab = self.current_tab()
            if tab is not None and tab.view is not None:
                try:
                    tab.view.page().triggerAction(QWebEnginePage.WebAction.ExitFullScreen)
                except Exception:
                    self._page_fullscreen = False
                    self._exit_fullscreen()
                return True
        if self.isFullScreen():
            self._exit_fullscreen()
            return True
        tab = self.current_tab()
        if tab is not None and tab.view is not None and tab.loading:
            tab.view.stop()
            return True
        return False

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape and self.handle_escape():
            event.accept()
            return
        super().keyPressEvent(event)

    def quit_app(self):
        for w in list(self.context.windows):
            try:
                w.close()
            except RuntimeError:
                pass

    # ============================================================== settings/theme
    def _on_setting_changed(self, key, value):
        if key == "bookmarks_bar":
            self.bookmark_bar.setVisible(bool(value))
        elif key == "show_status_bar":
            self.status_bar.setVisible(bool(value))
        elif key == "memory_saver" and not value:
            self._unfreeze_all()

    def _unfreeze_all(self):
        for tab in self.tab_widgets:
            if tab.page_state() == LifecycleState.Frozen:
                tab.set_page_state(LifecycleState.Active)

    def _on_theme_changed(self):
        for act, icon_name, role in self._action_icons:
            try:
                act.setIcon(make_icon(icon_name, self.theme.color(role), 16))
            except RuntimeError:
                pass
        for i in range(len(self.tab_widgets)):
            self._refresh_tab(i)
        self._apply_status()
        self.update()

    # ============================================================== memory saver
    def sweep_tabs(self):
        if self._closed or not self.store.get("memory_saver", True):
            return
        try:
            discard_after = float(self.store.get("discard_seconds", 120))
        except (TypeError, ValueError):
            discard_after = 120.0
        now = time.monotonic()
        current = self.current_index()
        for i, tab in enumerate(self.tab_widgets):
            if i == current or tab.view is None or tab.hidden_since is None:
                continue
            page = tab.view.page()
            if page is None:
                continue
            try:
                if page.recentlyAudible():
                    continue
                idle = now - tab.hidden_since
                state = page.lifecycleState()
                if idle > discard_after and state != LifecycleState.Discarded:
                    page.setLifecycleState(LifecycleState.Discarded)
                elif idle > FREEZE_AFTER and state == LifecycleState.Active:
                    page.setLifecycleState(LifecycleState.Frozen)
            except RuntimeError:
                continue

    def update_ram(self):
        if self._closed:
            return
        pids = [os.getpid()] + descendant_pids(os.getpid())
        total = sum(read_pss_mb(pid) for pid in pids)
        tabs = max(len(self.tab_widgets), 1)
        prefix = "Private  ·  " if self.is_private else ""
        self.ram_label.setText(
            f"{prefix}RAM {total:.0f} MB  ·  {tabs} tab{'s' if tabs != 1 else ''}  ·  ~{total / tabs:.0f} MB/tab"
        )

    # ============================================================== drag & drop
    def dragEnterEvent(self, event):
        md = event.mimeData()
        if md.hasUrls() or md.hasText():
            event.acceptProposedAction()

    def dragMoveEvent(self, event):
        md = event.mimeData()
        if md.hasUrls() or md.hasText():
            event.acceptProposedAction()

    def dropEvent(self, event):
        md = event.mimeData()
        urls = []
        if md.hasUrls():
            for u in md.urls():
                if u.isValid() and not u.isEmpty():
                    urls.append(u)
        if not urls and md.hasText():
            u = self.store.to_url(md.text().strip())
            if u is not None:
                urls.append(u)
        if not urls:
            return
        event.acceptProposedAction()
        tab = self.current_tab()
        if tab is not None and tab.is_newtab():
            tab.navigate(urls[0])
            for u in urls[1:]:
                self.new_tab(u, activate=False)
            self.focus_current_content()
        else:
            for u in urls:
                self.new_tab(u, activate=True, focus=True)

    # ============================================================== edge resize
    def _edges_at(self, gp):
        r = self.frameGeometry()
        m = 6
        x, y = gp.x(), gp.y()
        if not (r.left() <= x <= r.right() and r.top() <= y <= r.bottom()):
            return None
        edges = None

        def add(edge):
            nonlocal edges
            edges = edge if edges is None else (edges | edge)

        if x < r.left() + m:
            add(Qt.Edge.LeftEdge)
        elif x > r.right() - m:
            add(Qt.Edge.RightEdge)
        if y < r.top() + m:
            add(Qt.Edge.TopEdge)
        elif y > r.bottom() - m:
            add(Qt.Edge.BottomEdge)
        return edges

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.MouseButtonPress:
            if isinstance(obj, QWidget) and obj.window() is self and event.button() == Qt.MouseButton.LeftButton:
                if not (self.isFullScreen() or self.isMaximized() or self._closed):
                    edges = self._edges_at(event.globalPosition().toPoint())
                    if edges is not None:
                        wh = self.windowHandle()
                        if wh is not None:
                            try:
                                if wh.startSystemResize(edges):
                                    return True
                            except Exception:
                                pass
        return False

    # ============================================================== session/close
    def _save_state(self):
        if self.is_private:
            return
        try:
            tabs = []
            for tab in self.tab_widgets:
                url = tab.page_url_string() or "bunbungo://newtab"
                tabs.append({"url": url, "title": tab.title})
            active = max(0, self.current_index())
            if self.store.get("restore_session"):
                self.store.save_session(tabs, active)
            else:
                self.store.save_session([], 0)
            geo = bytes(self.saveGeometry().toBase64()).decode("ascii")
            self.store.set_silent("window_geometry", geo)
            maximized = self.isMaximized() or (self.isFullScreen() and self._fs_restore_max)
            self.store.set_silent("was_maximized", bool(maximized))
            self.store.save_settings()
        except Exception:
            pass

    def closeEvent(self, event):
        if self._closed:
            event.accept()
            return
        self._save_state()
        self._closed = True
        self.sweep_timer.stop()
        self.ram_timer.stop()
        try:
            self.address.hide_popup()
        except Exception:
            pass
        app = QApplication.instance()
        if app is not None:
            app.removeEventFilter(self)
        for tab in list(self.tab_widgets):
            try:
                tab.dispose()
            except Exception:
                pass
        self.context.unregister_window(self)
        super().closeEvent(event)
        QTimer.singleShot(0, self._quit_if_no_windows)

    def _quit_if_no_windows(self):
        if self.context.windows:
            return
        toast = self.context._toast
        if toast is not None:
            try:
                toast.hide()
            except RuntimeError:
                pass
        QApplication.quit()


# ---------------------------------------------------------------- windows --
def show_window(win):
    if getattr(win, "_start_maximized", False):
        win.showMaximized()
    else:
        win.show()
    win.raise_()
    win.activateWindow()
    if win.current_tab() is not None:
        QTimer.singleShot(0, win.focus_current_content)


def resolve_payload_urls(context, payload):
    cwd = payload.get("cwd") or os.getcwd()
    raw_args = payload.get("args") or []
    opts, urls = parse_cli(raw_args)
    resolved = []
    for raw in urls:
        if os.path.exists(raw):
            resolved.append(QUrl.fromLocalFile(os.path.abspath(raw)).toString())
        elif not os.path.isabs(raw):
            candidate = os.path.abspath(os.path.join(cwd, raw))
            if os.path.exists(candidate):
                resolved.append(QUrl.fromLocalFile(candidate).toString())
            else:
                resolved.append(raw)
        else:
            resolved.append(raw)
    return opts, resolved


def handle_payload(context, payload):
    """Handle a request forwarded from a second BunbunGo process."""
    opts, urls = resolve_payload_urls(context, payload)
    if opts.get("private"):
        context.open_private_window(urls)
        return
    if opts.get("new_window") or not context.windows:
        win = BrowserWindow(context, initial_urls=urls)
        show_window(win)
        return
    win = context.active_window() or context.main_window()
    if win is None:
        win = BrowserWindow(context, initial_urls=urls)
        show_window(win)
        return
    if win.isMinimized():
        win.showNormal()
    win.raise_()
    win.activateWindow()
    if not urls:
        win.focus_current_content()
        return
    cur = win.current_tab()
    if cur is not None and cur.is_newtab() and len(win.tab_widgets) == 1:
        u = win.store.to_url(urls[0])
        if u is not None:
            cur.navigate(u)
            urls = urls[1:]
    for raw in urls:
        u = win.store.to_url(raw)
        if u is not None:
            win.new_tab(u, activate=True, focus=True)
    if win.current_tab() is cur and cur is not None:
        QTimer.singleShot(0, win.focus_current_content)


def main(argv=None):
    argv = list(sys.argv if argv is None else argv)
    opts, urls = parse_cli(argv[1:])
    if opts["version"]:
        print(f"{APP_NAME} {APP_VERSION}")
        return 0
    if opts["help"]:
        print(USAGE)
        return 0

    app = QApplication(argv)
    app.setApplicationName("bunbungo")
    app.setDesktopFileName("bunbungo")
    app.setWindowIcon(QIcon(asset_path("icon.png")))
    app.setQuitOnLastWindowClosed(False)

    store = Store()
    server_name = instance_key(store)

    # Single instance: forward arguments to the running browser and exit.
    sock = QLocalSocket()
    sock.connectToServer(server_name)
    if sock.waitForConnected(180):
        payload = {"args": argv[1:], "cwd": os.getcwd()}
        sock.write((json.dumps(payload) + "\n").encode("utf-8"))
        sock.flush()
        sock.waitForBytesWritten(500)
        sock.disconnectFromServer()
        return 0

    theme = ThemeManager(app, store)
    bind_theme(theme)
    context = AppContext(app, store, theme)

    server = QLocalServer()
    server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    QLocalServer.removeServer(server_name)
    started = server.listen(server_name)

    def on_new_connection():
        while server.hasPendingConnections():
            conn = server.nextPendingConnection()
            state = {"data": b"", "done": False}

            def read_conn(c=conn, st=state):
                if st["done"]:
                    return
                try:
                    st["data"] += bytes(c.readAll())
                except RuntimeError:
                    return
                if b"\n" in st["data"]:
                    st["done"] = True
                    line = st["data"].split(b"\n", 1)[0]
                    try:
                        c.disconnectFromServer()
                    except RuntimeError:
                        pass
                    try:
                        payload = json.loads(line.decode("utf-8"))
                        handle_payload(context, payload)
                    except Exception as exc:
                        print(f"bunbungo: could not handle request: {exc}", file=sys.stderr)
                    c.deleteLater()

            conn.readyRead.connect(read_conn)
            conn.disconnected.connect(conn.deleteLater)

    if started:
        server.newConnection.connect(on_new_connection)
    context.server = server

    if opts["private"]:
        win = BrowserWindow(context, private=True, initial_urls=urls)
    else:
        win = BrowserWindow(context, private=False, initial_urls=urls)
    show_window(win)
    rc = app.exec()
    if started:
        try:
            server.close()
        except Exception:
            pass
    return rc


if __name__ == "__main__":
    sys.exit(main())

