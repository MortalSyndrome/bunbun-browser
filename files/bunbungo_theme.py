"""BunBunGo theme system: pastel light and midnight dark palettes + QSS."""
from string import Template

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtGui import QColor, QFontDatabase, QPalette
from PyQt6.QtWidgets import QApplication

LIGHT = {
    "bg": "#F6F4FC",
    "titlebar": "#EFEBF9",
    "chrome": "#FBFAFF",
    "surface": "#FFFFFF",
    "surface_alt": "#F3EFFC",
    "surface_hover": "#EAE4F8",
    "border": "#E7E1F4",
    "border_strong": "#D6CDEC",
    "text": "#2A2542",
    "text_muted": "#817A9C",
    "text_faint": "#A8A1BF",
    "accent": "#7C63F5",
    "accent_hover": "#6A50EC",
    "accent_soft": "#EEE9FF",
    "accent_soft_hover": "#E2DAFF",
    "accent_text": "#FFFFFF",
    "pink": "#EF7FB8",
    "pink_soft": "#FCEAF4",
    "green": "#26B58A",
    "green_soft": "#E3F8F0",
    "red": "#EE5D77",
    "red_soft": "#FDEBEF",
    "yellow": "#E9A93C",
    "yellow_soft": "#FDF3E1",
    "newtab_from": "#F8F5FF",
    "newtab_to": "#FFF2F9",
    "blob1": "rgba(124, 99, 245, 34)",
    "blob2": "rgba(239, 127, 184, 34)",
    "blob3": "rgba(86, 160, 255, 24)",
    "scroll": "#D6CDEC",
    "scroll_hover": "#B4A8D6",
    "tooltip_bg": "#2A2542",
    "tooltip_text": "#FFFFFF",
    "input_bg": "#FFFFFF",
    "shadow_tint": "rgba(92, 70, 170, 46)",
    "hero_halo": "rgba(124, 99, 245, 42)",
    "card_hover": "#FFFFFF",
    "kbd_bg": "#F1EDFA",
    "download_bar_bg": "#E7E1F4",
}

DARK = {
    "bg": "#13111B",
    "titlebar": "#17141F",
    "chrome": "#1C1927",
    "surface": "#221E30",
    "surface_alt": "#2A2639",
    "surface_hover": "#342F46",
    "border": "#2E2940",
    "border_strong": "#423B5B",
    "text": "#F2EFFB",
    "text_muted": "#A39CC0",
    "text_faint": "#7A7396",
    "accent": "#9C87FF",
    "accent_hover": "#AE9CFF",
    "accent_soft": "#2C2547",
    "accent_soft_hover": "#382F5A",
    "accent_text": "#141021",
    "pink": "#F59BD0",
    "pink_soft": "#3A2334",
    "green": "#48D0A2",
    "green_soft": "#1E3A34",
    "red": "#FF7E94",
    "red_soft": "#3E2231",
    "yellow": "#F3BE62",
    "yellow_soft": "#3A3020",
    "newtab_from": "#15121F",
    "newtab_to": "#1B1526",
    "blob1": "rgba(156, 135, 255, 52)",
    "blob2": "rgba(245, 155, 208, 34)",
    "blob3": "rgba(86, 160, 255, 30)",
    "scroll": "#423B5B",
    "scroll_hover": "#5B527C",
    "tooltip_bg": "#F2EFFB",
    "tooltip_text": "#1C1927",
    "input_bg": "#1C1927",
    "shadow_tint": "rgba(0, 0, 0, 90)",
    "hero_halo": "rgba(156, 135, 255, 56)",
    "card_hover": "#282338",
    "kbd_bg": "#2A2639",
    "download_bar_bg": "#2E2940",
}

QSS = Template(
    """
* { outline: 0; }
QWidget { color: $text; font-family: "$font"; font-size: 13px; }
QMainWindow, #Root { background: $bg; }
#Root { border: 1px solid $border; }
#TitleBar { background: $titlebar; }
#Toolbar { background: $chrome; }
#BookmarkBar { background: $chrome; border-bottom: 1px solid $border; }
#FindBar { background: $chrome; border-bottom: 1px solid $border; }
#StatusBar { background: $chrome; border-top: 1px solid $border; }
#ContentArea { background: $bg; }
#TitleBar { border-bottom: 1px solid $border; }
#Toolbar { border-bottom: 1px solid $border; }

QToolTip {
    background-color: $tooltip_bg;
    color: $tooltip_text;
    border: none;
    padding: 5px 8px;
    font-size: 12px;
}

QMenu {
    background-color: $surface;
    color: $text;
    border: 1px solid $border_strong;
    border-radius: 10px;
    padding: 6px;
}
QMenu::item {
    padding: 7px 30px 7px 10px;
    border-radius: 7px;
    background: transparent;
}
QMenu::item:selected { background: $accent_soft; color: $text; }
QMenu::item:disabled { color: $text_faint; }
QMenu::separator { height: 1px; background: $border; margin: 5px 8px; }
QMenu::icon { padding-left: 8px; }

QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: $scroll; min-height: 30px; border-radius: 3px; }
QScrollBar::handle:vertical:hover { background: $scroll_hover; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 2px; }
QScrollBar::handle:horizontal { background: $scroll; min-width: 30px; border-radius: 3px; }
QScrollBar::handle:horizontal:hover { background: $scroll_hover; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background: transparent; }
QScrollArea { background: transparent; border: none; }

QLineEdit {
    background: $surface;
    border: 1px solid $border;
    border-radius: 9px;
    padding: 7px 10px;
    color: $text;
    selection-background-color: $accent;
    selection-color: $accent_text;
}
QLineEdit:focus { border: 1px solid $accent; }
#AddressInput { background: transparent; border: none; padding: 0; color: $text; font-size: 13px; }
#AddressInput:focus { border: none; }
#SearchInput { background: transparent; border: none; padding: 0; font-size: 15px; }
#FindInput { background: transparent; border: none; padding: 0; }

#AddressBar {
    background: $surface;
    border: 1px solid $border;
    border-radius: 13px;
}
#AddressBar[focused="true"] {
    border: 1px solid $accent;
    background: $surface;
}
#SearchField {
    background: $surface;
    border: 1px solid $border;
    border-radius: 18px;
}
#SearchField[focused="true"] { border: 1px solid $accent; }

QPushButton {
    background: $surface_alt;
    border: 1px solid $border;
    border-radius: 9px;
    padding: 7px 14px;
    color: $text;
    font-weight: 500;
}
QPushButton:hover { background: $surface_hover; }
QPushButton:pressed { background: $border_strong; }
QPushButton:disabled { color: $text_faint; }
QPushButton[variant="primary"] {
    background: $accent; border: 1px solid $accent; color: $accent_text;
}
QPushButton[variant="primary"]:hover { background: $accent_hover; border-color: $accent_hover; }
QPushButton[variant="ghost"] { background: transparent; border: 1px solid transparent; }
QPushButton[variant="ghost"]:hover { background: $surface_alt; }
QPushButton[variant="soft"] { background: $accent_soft; border: 1px solid transparent; color: $accent; }
QPushButton[variant="soft"]:hover { background: $accent_soft_hover; }
QPushButton[variant="danger"] { background: $red_soft; border: 1px solid transparent; color: $red; }
QPushButton[variant="danger"]:hover { background: $red; color: #FFFFFF; }
QPushButton[variant="link"] { background: transparent; border: none; color: $accent; padding: 4px 6px; }
QPushButton[variant="link"]:hover { color: $accent_hover; }

#Card { background: $surface; border: 1px solid $border; border-radius: 16px; }
#SubtleCard { background: $surface_alt; border: 1px solid transparent; border-radius: 14px; }
#RowFrame { background: transparent; border-radius: 10px; }
#RowFrame[hovered="true"] { background: $surface_alt; }
#RowIcon { background: $accent_soft; border-radius: 10px; }
#PageTitle { font-size: 23px; font-weight: 600; color: $text; }
#PageSubtitle { font-size: 13px; color: $text_muted; }
#SectionLabel { font-size: 11px; font-weight: 600; color: $text_muted; }
#RowTitle { font-size: 13px; font-weight: 500; color: $text; }
#RowSubtitle { font-size: 12px; color: $text_muted; }
#SettingTitle { font-size: 13px; font-weight: 500; color: $text; }
#SettingDesc { font-size: 12px; color: $text_muted; }
#Divider { background: $border; max-height: 1px; min-height: 1px; border: none; }
#PrivateBadge { background: $accent_soft; color: $accent; border-radius: 8px; padding: 2px 8px; font-size: 11px; font-weight: 600; }
#Pill { background: $surface_alt; color: $text_muted; border-radius: 8px; padding: 3px 8px; font-size: 11px; }
#StatusText { color: $text_muted; font-size: 11px; }
#ZoomChip { background: $accent_soft; color: $accent; border: none; border-radius: 7px; padding: 2px 7px; font-size: 11px; font-weight: 600; min-height: 0; }
#ZoomChip:hover { background: $accent_soft_hover; }

QTabBar { background: transparent; }
QTabBar::tab {
    background: transparent;
    color: $text_muted;
    border: 1px solid transparent;
    border-radius: 10px;
    padding: 0px 2px 2px 6px;
    margin: 4px 2px 3px 2px;
}
QTabBar::tab:hover:!selected { background: $surface_alt; color: $text; }
QTabBar::tab:selected { background: $surface; color: $text; border: 1px solid $border; }
QTabBar QToolButton {
    background: $surface_alt;
    border: none;
    border-radius: 7px;
    margin: 7px 1px;
    padding: 0;
    width: 20px;
}

QListWidget { background: transparent; border: none; outline: none; }
QListWidget::item { border: none; padding: 0; background: transparent; }
QListWidget::item:selected { background: transparent; }
#EmptyTitle { font-size: 16px; font-weight: 600; color: $text; }
#EmptyText { font-size: 13px; color: $text_muted; }
#NewTabGreeting { font-size: 27px; font-weight: 600; color: $text; }
#NewTabDate { font-size: 13px; color: $text_muted; }
#NewTabFooter { font-size: 11px; color: $text_faint; }
#QuickLabel { font-size: 11px; font-weight: 600; color: $text_muted; }
#DialogTitle { font-size: 16px; font-weight: 600; color: $text; }
#DialogText { font-size: 13px; color: $text_muted; }
#DialogCard { background: $surface; border: 1px solid $border_strong; border-radius: 16px; }
#ScrollContent { background: transparent; }
#MenuHeader { color: $text_muted; font-size: 11px; padding: 4px 10px; }
#SearchPopup { background: $surface; border: 1px solid $border_strong; border-radius: 12px; }
"""
)


class ThemeManager(QObject):
    changed = pyqtSignal()

    def __init__(self, app: QApplication, store):
        super().__init__()
        self.app = app
        self.store = store
        self.mode = store.get("theme", "light")
        self.resolved = "light"
        self.tokens = {}
        self.font_family = self._pick_font()
        self._apply()
        store.settingsChanged.connect(self._on_setting)

    @staticmethod
    def _pick_font():
        families = set(QFontDatabase.families())
        for name in ("Inter", "Cantarell", "Noto Sans", "DejaVu Sans"):
            if name in families:
                return name
        return QApplication.font().family()

    def _on_setting(self, key, value):
        if key == "theme":
            self.set_mode(value)

    def _resolve(self, mode):
        if mode == "auto":
            win = self.app.palette().color(QPalette.ColorRole.Window)
            return "dark" if win.lightness() < 120 else "light"
        return "dark" if mode == "dark" else "light"

    def set_mode(self, mode):
        if mode not in ("light", "dark", "auto"):
            mode = "light"
        self.mode = mode
        new = self._resolve(mode)
        if new == self.resolved and self.tokens:
            return
        self._apply()

    def _apply(self):
        self.resolved = self._resolve(self.mode)
        base = DARK if self.resolved == "dark" else LIGHT
        tokens = dict(base)
        tokens["font"] = self.font_family
        self.tokens = tokens
        self.app.setStyleSheet(QSS.substitute(tokens))
        self._apply_palette(base)
        self.changed.emit()

    def _apply_palette(self, t):
        pal = QPalette()
        pal.setColor(QPalette.ColorRole.Window, QColor(t["bg"]))
        pal.setColor(QPalette.ColorRole.WindowText, QColor(t["text"]))
        pal.setColor(QPalette.ColorRole.Base, QColor(t["surface"]))
        pal.setColor(QPalette.ColorRole.AlternateBase, QColor(t["surface_alt"]))
        pal.setColor(QPalette.ColorRole.Text, QColor(t["text"]))
        pal.setColor(QPalette.ColorRole.Button, QColor(t["surface"]))
        pal.setColor(QPalette.ColorRole.ButtonText, QColor(t["text"]))
        pal.setColor(QPalette.ColorRole.Highlight, QColor(t["accent"]))
        pal.setColor(QPalette.ColorRole.HighlightedText, QColor(t["accent_text"]))
        pal.setColor(QPalette.ColorRole.ToolTipBase, QColor(t["tooltip_bg"]))
        pal.setColor(QPalette.ColorRole.ToolTipText, QColor(t["tooltip_text"]))
        pal.setColor(QPalette.ColorRole.PlaceholderText, QColor(t["text_faint"]))
        self.app.setPalette(pal)

    def color(self, role, alpha=None):
        """Return a QColor for a theme token (handles #rrggbb and rgba())."""
        val = self.tokens.get(role, role)
        if isinstance(val, QColor):
            col = QColor(val)
        elif val.startswith("rgba"):
            inner = val[val.find("(") + 1 : val.rfind(")")]
            parts = [p.strip() for p in inner.split(",")]
            col = QColor(int(parts[0]), int(parts[1]), int(parts[2]), int(float(parts[3])))
        else:
            col = QColor(val)
        if alpha is not None:
            col.setAlpha(int(alpha))
        return col

    @property
    def is_dark(self):
        return self.resolved == "dark"
