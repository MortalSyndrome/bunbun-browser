"""Native pages for BunbunGo: new tab, history, bookmarks, downloads and settings."""
import datetime
import os
import subprocess

from PyQt6.QtCore import (
    PYQT_VERSION_STR,
    QT_VERSION_STR,
    QEasingCurve,
    QEvent,
    QPoint,
    QPointF,
    QRectF,
    QSize,
    Qt,
    QTimer,
    QUrl,
    QVariantAnimation,
    pyqtSignal,
)
from PyQt6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetrics,
    QLinearGradient,
    QPainter,
    QPen,
    QRadialGradient,
)
from PyQt6.QtWidgets import (
    QAbstractButton,
    QApplication,
    QFrame,
    QGraphicsDropShadowEffect,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from bunbungo_downloads import human_size, human_speed
from bunbungo_icons import asset_pixmap, make_icon, paint_icon
from bunbungo_store import SEARCH_ENGINES, normalize_url
from bunbungo_widgets import (
    ConfirmDialog,
    ElidedLabel,
    HoverFrame,
    IconBadge,
    IconButton,
    LetterAvatar,
    PromptDialog,
    SettingRow,
    SelectButton,
    ToggleSwitch,
    clear_layout,
    make_button,
    mix,
    repolish,
    theme,
)


def divider():
    line = QFrame()
    line.setObjectName("Divider")
    line.setFixedHeight(1)
    return line


def inset_divider():
    wrap = QWidget()
    lay = QHBoxLayout(wrap)
    lay.setContentsMargins(20, 0, 20, 0)
    lay.addWidget(divider())
    return wrap


def empty_state(icon_name, title, text, bg_role="accent_soft", fg_role="accent"):
    w = QWidget()
    lay = QVBoxLayout(w)
    lay.setContentsMargins(20, 70, 20, 70)
    lay.setSpacing(8)
    badge = IconBadge(icon_name, 58, 26, bg_role, fg_role, 18)
    lay.addWidget(badge, 0, Qt.AlignmentFlag.AlignHCenter)
    lay.addSpacing(6)
    t = QLabel(title)
    t.setObjectName("EmptyTitle")
    t.setAlignment(Qt.AlignmentFlag.AlignCenter)
    d = QLabel(text)
    d.setObjectName("EmptyText")
    d.setAlignment(Qt.AlignmentFlag.AlignCenter)
    d.setWordWrap(True)
    lay.addWidget(t)
    lay.addWidget(d)
    return w


# ============================================================== scroll page
class ScrollPage(QWidget):
    def __init__(self, browser, title, subtitle, icon_name, bg_role="accent_soft", fg_role="accent"):
        super().__init__()
        self.browser = browser
        self.store = browser.store
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header_row = QHBoxLayout()
        header_row.setContentsMargins(0, 0, 0, 0)
        header_row.setSpacing(0)
        self.header = QWidget()
        self.header.setMaximumWidth(940)
        hl = QHBoxLayout(self.header)
        hl.setContentsMargins(34, 26, 34, 14)
        hl.setSpacing(14)
        self.badge = IconBadge(icon_name, 46, 22, bg_role, fg_role, 14)
        hl.addWidget(self.badge, 0, Qt.AlignmentFlag.AlignVCenter)
        texts = QVBoxLayout()
        texts.setSpacing(1)
        self.title_label = QLabel(title)
        self.title_label.setObjectName("PageTitle")
        self.subtitle_label = QLabel(subtitle)
        self.subtitle_label.setObjectName("PageSubtitle")
        texts.addWidget(self.title_label)
        texts.addWidget(self.subtitle_label)
        hl.addLayout(texts)
        hl.addStretch(1)
        self.actions = QHBoxLayout()
        self.actions.setSpacing(8)
        hl.addLayout(self.actions)
        header_row.addStretch(1)
        header_row.addWidget(self.header, 90)
        header_row.addStretch(1)
        root.addLayout(header_row)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        self.scroll.viewport().setAutoFillBackground(False)
        self.content = QWidget()
        self.content.setObjectName("ScrollContent")
        content_outer = QVBoxLayout(self.content)
        content_outer.setContentsMargins(0, 0, 0, 28)
        content_outer.setSpacing(0)
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        self.column_holder = QWidget()
        self.column_holder.setMaximumWidth(940)
        self.column = QVBoxLayout(self.column_holder)
        self.column.setContentsMargins(32, 4, 32, 12)
        self.column.setSpacing(2)
        row.addStretch(1)
        row.addWidget(self.column_holder, 90)
        row.addStretch(1)
        content_outer.addLayout(row)
        content_outer.addStretch(1)
        self.scroll.setWidget(self.content)
        root.addWidget(self.scroll, 1)
        self.body = self.column

    def set_subtitle(self, text):
        self.subtitle_label.setText(text)

    def add_action(self, widget):
        self.actions.addWidget(widget, 0, Qt.AlignmentFlag.AlignVCenter)

    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), theme().color("bg"))
        p.end()

    def make_filter(self, placeholder):
        edit = QLineEdit()
        edit.setPlaceholderText(placeholder)
        edit.setFixedWidth(210)
        edit.setFixedHeight(34)
        edit.setClearButtonEnabled(False)
        return edit


# =================================================================== new tab
class BunnyHero(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(136, 136)
        self._pix = asset_pixmap("bunny.png", 116, dpr=2.0)
        theme().changed.connect(self.update)

    def paintEvent(self, event):
        t = theme()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = self.width(), self.height()
        cx, cy = w / 2.0, h / 2.0
        halo = QRadialGradient(cx, cy, 68)
        halo.setColorAt(0.0, t.color("hero_halo"))
        end = t.color("hero_halo")
        end.setAlpha(0)
        halo.setColorAt(1.0, end)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(halo))
        p.drawEllipse(QPointF(cx, cy), 68, 68)
        if not self._pix.isNull():
            p.drawPixmap(QPointF(cx - 58, cy - 58), self._pix)
        paint_icon(p, "sparkle", QRectF(w - 30, 12, 18, 18), t.color("pink"))
        paint_icon(p, "sparkle", QRectF(6, h - 42, 13, 13), t.color("accent"))
        p.end()


class QuickTile(QAbstractButton):
    contextRequested = pyqtSignal(int, QPoint)

    def __init__(self, title, url, index, edit_mode=False, is_add=False, parent=None):
        super().__init__(parent)
        self.title = title
        self.url = url
        self.index = index
        self.edit_mode = edit_mode
        self.is_add = is_add
        self._hover_p = 0.0
        self._hovering = False
        self._last_click = QPoint(0, 0)
        self.setFixedSize(94, 94)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        if is_add:
            self.setToolTip("Add a quick link")
        elif edit_mode:
            self.setToolTip("Click to edit · × to remove")
        else:
            self.setToolTip(f"{title}\n{url}")
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(130)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_anim)
        theme().changed.connect(self.update)

    def _on_anim(self, v):
        self._hover_p = float(v)
        self.update()

    def _animate(self, target):
        self._anim.stop()
        self._anim.setStartValue(self._hover_p)
        self._anim.setEndValue(float(target))
        self._anim.start()

    def enterEvent(self, event):
        self._animate(1.0)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._animate(0.0)
        super().leaveEvent(event)

    def mouseReleaseEvent(self, event):
        self._last_click = event.position().toPoint()
        super().mouseReleaseEvent(event)

    def hit_remove(self, pos):
        if not self.edit_mode or self.is_add:
            return False
        dx = pos.x() - (self.width() - 14)
        dy = pos.y() - 14
        return dx * dx + dy * dy <= 14 * 14

    def contextMenuEvent(self, event):
        if self.is_add or self.edit_mode:
            return
        self.contextRequested.emit(self.index, event.globalPos())

    def paintEvent(self, event):
        t = theme()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = self.width(), self.height()
        hp = self._hover_p
        lift = -2.0 * hp
        p.translate(0, lift)
        r = QRectF(1, 1, w - 2, h - 2)
        if self.is_add:
            p.setBrush(t.color("surface_alt"))
            border = mix(t.color("border_strong"), t.color("accent"), hp)
            pen = QPen(border, 1.3)
            pen.setStyle(Qt.PenStyle.DashLine)
            p.setPen(pen)
            p.drawRoundedRect(r, 16, 16)
            cx, cy = w / 2.0, 34.0
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(t.color("accent_soft"))
            p.drawEllipse(QPointF(cx, cy), 19, 19)
            paint_icon(p, "plus", QRectF(cx - 9, cy - 9, 18, 18), t.color("accent"), stroke=2.0)
            f = QFont(self.font())
            f.setPixelSize(12)
            f.setWeight(QFont.Weight.Medium)
            p.setFont(f)
            p.setPen(t.color("text_muted"))
            p.drawText(QRectF(4, 60, w - 8, 20), Qt.AlignmentFlag.AlignCenter, "Add link")
        else:
            bg = mix(t.color("surface"), t.color("card_hover"), hp)
            border = mix(t.color("border"), t.color("accent"), hp)
            p.setBrush(bg)
            p.setPen(QPen(border, 1.0))
            p.drawRoundedRect(r, 16, 16)
            a, b = LetterAvatar.PALETTES[abs(self.index) % len(LetterAvatar.PALETTES)]
            cx, cy = w / 2.0, 34.0
            grad = QLinearGradient(cx - 19, cy - 19, cx + 19, cy + 19)
            grad.setColorAt(0.0, QColor(a))
            grad.setColorAt(1.0, QColor(b))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(grad))
            p.drawEllipse(QPointF(cx, cy), 19, 19)
            f = QFont(self.font())
            f.setPixelSize(18)
            f.setWeight(QFont.Weight.DemiBold)
            p.setFont(f)
            p.setPen(QColor("#FFFFFF"))
            p.drawText(QRectF(cx - 19, cy - 19, 38, 38), Qt.AlignmentFlag.AlignCenter, (self.title or "?")[:1].upper())
            f2 = QFont(self.font())
            f2.setPixelSize(12)
            f2.setWeight(QFont.Weight.Medium)
            p.setFont(f2)
            p.setPen(t.color("text"))
            fm = QFontMetrics(f2)
            title = fm.elidedText(self.title or self.url, Qt.TextElideMode.ElideRight, w - 12)
            p.drawText(QRectF(6, 59, w - 12, 22), Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter, title)
            if self.edit_mode:
                bx, by = w - 14.0, 14.0
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(t.color("red"))
                p.drawEllipse(QPointF(bx, by), 9.5, 9.5)
                paint_icon(p, "close", QRectF(bx - 5, by - 5, 10, 10), QColor("#FFFFFF"), stroke=2.4)
        p.end()


class NewTabPage(QWidget):
    def __init__(self, browser, parent=None):
        super().__init__(parent)
        self.browser = browser
        self.store = browser.store
        self._edit_mode = False
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 10, 24, 12)
        root.setSpacing(0)
        root.addStretch(1)

        center = QWidget()
        center.setMaximumWidth(720)
        center.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        col = QVBoxLayout(center)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(0)

        self.hero = BunnyHero()
        col.addWidget(self.hero, 0, Qt.AlignmentFlag.AlignHCenter)
        col.addSpacing(2)
        self.greeting = QLabel("")
        self.greeting.setObjectName("NewTabGreeting")
        self.greeting.setAlignment(Qt.AlignmentFlag.AlignCenter)
        col.addWidget(self.greeting)
        self.date_label = QLabel("")
        self.date_label.setObjectName("NewTabDate")
        self.date_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        col.addSpacing(1)
        col.addWidget(self.date_label)
        col.addSpacing(20)

        self.search_field = QFrame()
        self.search_field.setObjectName("SearchField")
        self.search_field.setFixedHeight(56)
        self.search_field.setMaximumWidth(620)
        sf = QHBoxLayout(self.search_field)
        sf.setContentsMargins(18, 0, 8, 0)
        sf.setSpacing(10)
        self._search_icon = QLabel()
        self._search_icon.setFixedSize(20, 20)
        self._search_icon.setStyleSheet("background: transparent;")
        sf.addWidget(self._search_icon)
        self.search_input = QLineEdit()
        self.search_input.setObjectName("SearchInput")
        self.search_input.setPlaceholderText("Search the web or type a URL")
        sf.addWidget(self.search_input, 1)
        self.go_btn = IconButton("arrow_right", "Go", 38, 18, "accent", bubble_role="accent_soft")
        sf.addWidget(self.go_btn)
        self._shadow = QGraphicsDropShadowEffect(self.search_field)
        self._shadow.setBlurRadius(34)
        self._shadow.setOffset(0, 10)
        self._shadow.setColor(theme().color("shadow_tint"))
        self.search_field.setGraphicsEffect(self._shadow)
        swrap = QWidget()
        sl = QHBoxLayout(swrap)
        sl.setContentsMargins(0, 0, 0, 0)
        sl.addStretch(1)
        sl.addWidget(self.search_field, 20)
        sl.addStretch(1)
        col.addWidget(swrap)
        col.addSpacing(24)

        self.quick_header = QWidget()
        self.quick_header.setMaximumWidth(620)
        qh = QHBoxLayout(self.quick_header)
        qh.setContentsMargins(8, 0, 8, 0)
        qh.setSpacing(4)
        qlabel = QLabel("QUICK LINKS")
        qlabel.setObjectName("QuickLabel")
        self.edit_btn = QPushButton("Edit")
        self.edit_btn.setProperty("variant", "link")
        self.edit_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.edit_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.edit_btn.setToolTip("Customize your quick links")
        qh.addWidget(qlabel)
        qh.addStretch(1)
        qh.addWidget(self.edit_btn)
        hwrap = QWidget()
        hl = QHBoxLayout(hwrap)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.addStretch(1)
        hl.addWidget(self.quick_header, 20)
        hl.addStretch(1)
        col.addWidget(hwrap)
        col.addSpacing(4)

        self.grid_wrap = QWidget()
        gl = QHBoxLayout(self.grid_wrap)
        gl.setContentsMargins(0, 0, 0, 0)
        gl.addStretch(1)
        self.grid = QGridLayout()
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(8)
        gl.addLayout(self.grid)
        gl.addStretch(1)
        col.addWidget(self.grid_wrap)

        root.addWidget(center, 0, Qt.AlignmentFlag.AlignHCenter)
        root.addStretch(1)
        self.footer = QLabel("BunbunGo  ·  hop lightly across the web")
        self.footer.setObjectName("NewTabFooter")
        self.footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(self.footer)

        self.search_input.returnPressed.connect(self._submit_search)
        self.go_btn.clicked.connect(self._submit_search)
        self.search_input.installEventFilter(self)
        self.edit_btn.clicked.connect(self._toggle_edit)
        self.store.quicklinksChanged.connect(self._rebuild_quicklinks)
        theme().changed.connect(self._on_theme_changed)
        self._update_clock()
        self._clock_timer = QTimer(self)
        self._clock_timer.setInterval(60000)
        self._clock_timer.timeout.connect(self._update_clock)
        self._clock_timer.start()
        self._apply_theme_bits()
        self._rebuild_quicklinks()

    # ---- events
    def eventFilter(self, obj, event):
        if obj is self.search_input:
            if event.type() == QEvent.Type.FocusIn:
                self.search_field.setProperty("focused", "true")
                repolish(self.search_field)
            elif event.type() == QEvent.Type.FocusOut:
                self.search_field.setProperty("focused", "false")
                repolish(self.search_field)
        return super().eventFilter(obj, event)

    def _update_clock(self):
        now = datetime.datetime.now()
        h = now.hour
        if 5 <= h < 12:
            greet = "Good morning"
        elif 12 <= h < 18:
            greet = "Good afternoon"
        else:
            greet = "Good evening"
        self.greeting.setText(greet)
        self.date_label.setText(now.strftime("%A, %d %B"))

    def _on_theme_changed(self):
        self._apply_theme_bits()
        self.update()

    def _apply_theme_bits(self):
        t = theme()
        self._shadow.setColor(t.color("shadow_tint"))
        from bunbungo_icons import icon_pixmap
        self._search_icon.setPixmap(icon_pixmap("search", t.color("text_muted"), 18, dpr=2.0))

    def _submit_search(self):
        text = self.search_input.text().strip()
        if text:
            self.browser.navigate_text(text)

    def focus_search(self):
        self.search_input.setFocus(Qt.FocusReason.OtherFocusReason)

    # ---- quick links
    def _toggle_edit(self):
        self._edit_mode = not self._edit_mode
        self.edit_btn.setText("Done" if self._edit_mode else "Edit")
        self._rebuild_quicklinks()

    def _rebuild_quicklinks(self):
        clear_layout(self.grid)
        tiles = []
        for i, q in enumerate(self.store.quicklinks):
            title = q.get("title") or self.store._title_from_url(q["url"])
            tile = QuickTile(title, q["url"], i, edit_mode=self._edit_mode)
            tile.clicked.connect(lambda _checked=False, t=tile: self._tile_clicked(t))
            tile.contextRequested.connect(self._quick_context)
            tiles.append(tile)
        if self._edit_mode and len(self.store.quicklinks) < 10:
            add = QuickTile("Add link", "", len(self.store.quicklinks), edit_mode=True, is_add=True)
            add.clicked.connect(lambda _checked=False, t=add: self._tile_clicked(t))
            tiles.append(add)
        cols = 6 if len(tiles) <= 6 else 4
        for idx, tile in enumerate(tiles):
            self.grid.addWidget(tile, idx // cols, idx % cols, Qt.AlignmentFlag.AlignCenter)
        self.grid_wrap.setVisible(bool(tiles))

    def _tile_clicked(self, tile):
        if tile.is_add:
            self._add_quicklink()
            return
        if tile.edit_mode:
            if tile.hit_remove(tile._last_click):
                self.store.remove_quicklink(tile.index)
            else:
                self._edit_quicklink(tile.index)
            return
        self.browser.navigate_text(tile.url)

    def _add_quicklink(self):
        if len(self.store.quicklinks) >= 10:
            self.browser.toast("You can keep up to 10 quick links")
            return
        res = PromptDialog.get_values(self.window(), "Add quick link", "", "", "Add")
        if res:
            title, url = res
            self.store.add_quicklink(title, normalize_url(url))
            self.browser.toast("Quick link added")

    def _edit_quicklink(self, index):
        if not (0 <= index < len(self.store.quicklinks)):
            return
        q = self.store.quicklinks[index]
        res = PromptDialog.get_values(self.window(), "Edit quick link", q.get("title", ""), q.get("url", ""), "Save")
        if res:
            title, url = res
            self.store.update_quicklink(index, title, normalize_url(url))

    def _quick_context(self, index, global_pos):
        if not (0 <= index < len(self.store.quicklinks)):
            return
        t = theme()
        q = self.store.quicklinks[index]
        menu = QMenu(self)
        act_open = menu.addAction(make_icon("external", t.color("text_muted"), 15), "Open")
        act_open.triggered.connect(lambda: self.browser.navigate_text(q["url"]))
        act_edit = menu.addAction(make_icon("settings", t.color("text_muted"), 15), "Edit")
        act_edit.triggered.connect(lambda: self._edit_quicklink(index))
        menu.addSeparator()
        act_del = menu.addAction(make_icon("trash", t.color("red"), 15), "Remove")
        act_del.triggered.connect(lambda: self.store.remove_quicklink(index))
        menu.exec(global_pos)

    def paintEvent(self, event):
        t = theme()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = self.width(), self.height()
        grad = QLinearGradient(0, 0, w, h)
        grad.setColorAt(0.0, t.color("newtab_from"))
        grad.setColorAt(1.0, t.color("newtab_to"))
        p.fillRect(self.rect(), grad)
        m = float(max(w, h))
        self._blob(p, w * 0.86, h * 0.06, m * 0.42, t.color("blob1"))
        self._blob(p, w * 0.07, h * 0.95, m * 0.44, t.color("blob2"))
        self._blob(p, w * 0.82, h * 0.90, m * 0.30, t.color("blob3"))
        p.end()

    @staticmethod
    def _blob(p, cx, cy, r, col):
        g = QRadialGradient(cx, cy, r)
        g.setColorAt(0.0, col)
        end = QColor(col)
        end.setAlpha(0)
        g.setColorAt(1.0, end)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(g))
        p.drawEllipse(QPointF(cx, cy), r, r)


# =================================================================== history
class HistoryRow(HoverFrame):
    def __init__(self, entry, index, on_open, on_delete, parent=None):
        super().__init__(clickable=True, parent=parent)
        self.entry = entry
        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 7, 8, 7)
        lay.setSpacing(12)
        lay.addWidget(IconBadge("history", 34, 16, "surface_alt", "text_muted", 10), 0, Qt.AlignmentFlag.AlignVCenter)
        texts = QVBoxLayout()
        texts.setSpacing(0)
        texts.addWidget(ElidedLabel(entry.get("title") or entry["url"], "text", 13, QFont.Weight.Medium))
        texts.addWidget(ElidedLabel(self._pretty(entry["url"]), "text_muted", 11, QFont.Weight.Normal))
        lay.addLayout(texts, 1)
        ts = entry.get("ts")
        when = ""
        if ts:
            try:
                when = datetime.datetime.fromtimestamp(ts).strftime("%H:%M")
            except (OSError, ValueError, OverflowError):
                when = ""
        tl = QLabel(when)
        tl.setObjectName("StatusText")
        lay.addWidget(tl, 0, Qt.AlignmentFlag.AlignVCenter)
        self.del_btn = IconButton("close", "Remove from history", 28, 13, "text_muted", color_role_hover="red")
        self.del_btn.clicked.connect(lambda: on_delete(entry))
        lay.addWidget(self.del_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        self.clicked.connect(lambda: on_open(entry["url"]))

    @staticmethod
    def _pretty(url):
        return url.split("://", 1)[1] if "://" in url else url


class HistoryPage(ScrollPage):
    def __init__(self, browser, parent=None):
        super().__init__(browser, "History", "Pages you visit appear here, stored only on this device.", "history")
        self.filter_input = self.make_filter("Search history")
        self.add_action(self.filter_input)
        self.clear_btn = make_button("Clear history", "danger", "trash", "red")
        self.add_action(self.clear_btn)
        self.filter_input.textChanged.connect(self._refresh)
        self.clear_btn.clicked.connect(self._clear)
        self.store.historyChanged.connect(self._refresh)
        self._refresh()

    def _clear(self):
        if not self.store.history:
            return
        if ConfirmDialog.ask(
            self.window(),
            "Clear history?",
            "This removes every page from your history. Bookmarks and cookies are kept.",
            "Clear history",
            danger=True,
        ):
            self.store.clear_history()
            self.browser.toast("History cleared")

    def _refresh(self):
        clear_layout(self.body)
        query = self.filter_input.text().strip().lower()
        entries = self.store.history
        if query:
            entries = [h for h in entries if query in (h.get("title") or "").lower() or query in h["url"].lower()]
        total = len(self.store.history)
        self.set_subtitle(
            f"{total} page{'s' if total != 1 else ''} in your history · stored only on this device"
            if total
            else "Pages you visit appear here, stored only on this device."
        )
        if not entries:
            if total == 0:
                self.body.addWidget(empty_state("history", "No history yet", "Pages you visit will show up here so you can find your way back."))
            else:
                self.body.addWidget(empty_state("search", "No matches", "Try a different search term."))
            return
        last_group = None
        today = datetime.date.today()
        count = 0
        for h in entries:
            if count >= 300:
                break
            ts = h.get("ts") or 0
            try:
                d = datetime.datetime.fromtimestamp(ts).date()
            except (OSError, ValueError, OverflowError):
                d = today
            if d == today:
                label = "Today"
            elif d == today - datetime.timedelta(days=1):
                label = "Yesterday"
            else:
                label = d.strftime("%A, %d %B %Y")
            if label != last_group:
                if last_group is not None:
                    self.body.addSpacing(8)
                gl = QLabel(label.upper())
                gl.setObjectName("SectionLabel")
                wrap = QWidget()
                wl = QVBoxLayout(wrap)
                wl.setContentsMargins(8, 8, 8, 4)
                wl.addWidget(gl)
                self.body.addWidget(wrap)
                last_group = label
            row = HistoryRow(h, count, self._open, self._delete)
            self.body.addWidget(row)
            count += 1

    def _open(self, url):
        self.browser.navigate_text(url)

    def _delete(self, entry):
        self.store.remove_history(entry["url"], entry.get("ts"))


# ================================================================= bookmarks
class BookmarkRow(HoverFrame):
    def __init__(self, entry, index, on_open, on_delete, parent=None):
        super().__init__(clickable=True, parent=parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 7, 8, 7)
        lay.setSpacing(12)
        title = entry.get("title") or entry["url"]
        lay.addWidget(LetterAvatar(title, 34, seed=index), 0, Qt.AlignmentFlag.AlignVCenter)
        texts = QVBoxLayout()
        texts.setSpacing(0)
        texts.addWidget(ElidedLabel(title, "text", 13, QFont.Weight.Medium))
        pretty = entry["url"].split("://", 1)[1] if "://" in entry["url"] else entry["url"]
        texts.addWidget(ElidedLabel(pretty, "text_muted", 11, QFont.Weight.Normal))
        lay.addLayout(texts, 1)
        self.del_btn = IconButton("trash", "Remove bookmark", 28, 14, "text_muted", color_role_hover="red")
        self.del_btn.clicked.connect(lambda: on_delete(entry))
        lay.addWidget(self.del_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        self.clicked.connect(lambda: on_open(entry["url"]))


class BookmarksPage(ScrollPage):
    def __init__(self, browser, parent=None):
        super().__init__(browser, "Bookmarks", "Your saved pages.", "bookmark", "pink_soft", "pink")
        self.filter_input = self.make_filter("Search bookmarks")
        self.add_action(self.filter_input)
        self.filter_input.textChanged.connect(self._refresh)
        self.store.bookmarksChanged.connect(self._refresh)
        self._refresh()

    def _refresh(self):
        clear_layout(self.body)
        query = self.filter_input.text().strip().lower()
        entries = self.store.bookmarks
        if query:
            entries = [b for b in entries if query in (b.get("title") or "").lower() or query in b["url"].lower()]
        total = len(self.store.bookmarks)
        self.set_subtitle(
            f"{total} saved page{'s' if total != 1 else ''} · press Ctrl+D on any page to add one"
            if total
            else "Press Ctrl+D on any page to save it here."
        )
        if not entries:
            if total == 0:
                self.body.addWidget(empty_state("bookmark", "No bookmarks yet", "Press Ctrl+D on any page, or click the star in the address bar.", "pink_soft", "pink"))
            else:
                self.body.addWidget(empty_state("search", "No matches", "Try a different search term."))
            return
        for i, b in enumerate(entries):
            self.body.addWidget(BookmarkRow(b, i, self._open, self._delete))

    def _open(self, url):
        self.browser.navigate_text(url)

    def _delete(self, entry):
        self.store.remove_bookmark(entry["url"])


# ================================================================= downloads
class SlimProgress(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._value = 0.0
        self.setFixedHeight(5)
        self.setMinimumWidth(120)
        theme().changed.connect(self.update)

    def set_value(self, v):
        self._value = max(0.0, min(1.0, float(v)))
        self.update()

    def paintEvent(self, event):
        t = theme()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = self.width(), self.height()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(t.color("download_bar_bg"))
        p.drawRoundedRect(QRectF(0, 0, w, h), h / 2, h / 2)
        if self._value > 0.005:
            fw = max(h, w * self._value)
            grad = QLinearGradient(0, 0, fw, 0)
            grad.setColorAt(0.0, t.color("accent"))
            grad.setColorAt(1.0, t.color("pink"))
            p.setBrush(QBrush(grad))
            p.drawRoundedRect(QRectF(0, 0, fw, h), h / 2, h / 2)
        p.end()


class DownloadRow(QFrame):
    def __init__(self, item, manager, parent=None):
        super().__init__(parent)
        self.item = item
        self.manager = manager
        self.setObjectName("RowFrame")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(12)
        self.badge = IconBadge("download", 36, 18, "accent_soft", "accent", 11)
        lay.addWidget(self.badge, 0, Qt.AlignmentFlag.AlignVCenter)
        texts = QVBoxLayout()
        texts.setSpacing(2)
        self.name_label = ElidedLabel(item.name, "text", 13, QFont.Weight.Medium)
        self.status_label = ElidedLabel("", "text_muted", 11, QFont.Weight.Normal)
        self.progress = SlimProgress()
        texts.addWidget(self.name_label)
        texts.addWidget(self.status_label)
        texts.addSpacing(2)
        texts.addWidget(self.progress)
        lay.addLayout(texts, 1)
        self.open_btn = make_button("Open", "soft")
        self.open_btn.setFixedHeight(30)
        self.open_btn.clicked.connect(lambda: self.manager.open_file(self.item))
        self.folder_btn = IconButton("folder", "Show in folder", 30, 16, "text_muted")
        self.folder_btn.clicked.connect(lambda: self.manager.reveal(self.item))
        self.cancel_btn = IconButton("close", "Cancel download", 30, 14, "text_muted", color_role_hover="red")
        self.cancel_btn.clicked.connect(self._cancel_or_remove)
        lay.addWidget(self.open_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        lay.addWidget(self.folder_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        lay.addWidget(self.cancel_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        self.update_item(item)

    def _cancel_or_remove(self):
        if self.item.is_active:
            self.manager.cancel(self.item)
        else:
            self.manager.remove(self.item)

    def update_item(self, item):
        self.item = item
        if item.state == "downloading":
            parts = []
            if item.total and item.total > 0:
                parts.append(f"{human_size(item.received)} of {human_size(item.total)}")
                parts.append(f"{int(item.progress() * 100)}%")
            else:
                parts.append(f"{human_size(item.received)} downloaded")
            sp = human_speed(item.speed())
            if sp:
                parts.append(sp)
            self.status_label.setText("  ·  ".join(parts))
            self.progress.show()
            self.progress.set_value(item.progress())
            self.badge.set_icon("download")
            self.cancel_btn.set_icon_name("close", tip="Cancel download")
            self.open_btn.hide()
        elif item.state == "completed":
            self.status_label.setText(f"Completed  ·  {human_size(item.received)}")
            self.progress.hide()
            self.badge.set_icon("check")
            self.cancel_btn.set_icon_name("trash", tip="Remove from list")
            self.open_btn.setVisible(os.path.exists(item.path))
        elif item.state == "cancelled":
            self.status_label.setText("Cancelled")
            self.progress.hide()
            self.badge.set_icon("close")
            self.cancel_btn.set_icon_name("trash", tip="Remove from list")
            self.open_btn.hide()
        else:
            self.status_label.setText("Interrupted — the download could not be completed")
            self.progress.hide()
            self.badge.set_icon("warning")
            self.cancel_btn.set_icon_name("trash", tip="Remove from list")
            self.open_btn.hide()


class DownloadsPage(ScrollPage):
    def __init__(self, browser, parent=None):
        super().__init__(browser, "Downloads", "Files are saved to your Downloads folder.", "download")
        self.manager = browser.downloads
        self.clear_btn = make_button("Clear finished", "ghost", "trash", "text_muted")
        self.add_action(self.clear_btn)
        self.clear_btn.clicked.connect(self.manager.clear_finished)
        self._rows = {}
        self.manager.itemChanged.connect(self._on_item_changed)
        self.manager.listChanged.connect(self._refresh)
        self._refresh()

    def _refresh(self):
        clear_layout(self.body)
        self._rows = {}
        items = self.manager.items
        folder = self.store.get("download_dir") or "~/Downloads"
        self.set_subtitle(f"Files are saved to {os.path.expanduser(folder)}")
        active = sum(1 for i in items if i.is_active)
        self.clear_btn.setVisible(any(not i.is_active for i in items))
        if not items:
            self.body.addWidget(empty_state("download", "No downloads yet", "Files you download will appear here with their progress."))
            return
        for item in items:
            row = DownloadRow(item, self.manager)
            self._rows[item.id] = row
            self.body.addWidget(row)

    def _on_item_changed(self, item):
        row = self._rows.get(item.id)
        if row is not None:
            try:
                row.update_item(item)
            except RuntimeError:
                pass


# ================================================================== settings
class SettingsPage(ScrollPage):
    def __init__(self, browser, parent=None):
        super().__init__(browser, "Settings", "Make BunbunGo feel like yours.", "settings")
        self._sync = {}
        self.store.settingsChanged.connect(self._on_setting_changed)
        self._build()
        self._build_about()

    def _section(self, label, rows):
        head = QLabel(label.upper())
        head.setObjectName("SectionLabel")
        hwrap = QWidget()
        hl = QVBoxLayout(hwrap)
        hl.setContentsMargins(8, 0, 8, 6)
        hl.addWidget(head)
        self.body.addSpacing(4)
        self.body.addWidget(hwrap)
        card = QFrame()
        card.setObjectName("Card")
        cv = QVBoxLayout(card)
        cv.setContentsMargins(0, 4, 0, 4)
        cv.setSpacing(0)
        for i, row in enumerate(rows):
            if i > 0:
                cv.addWidget(inset_divider())
            cv.addWidget(row)
        self.body.addWidget(card)
        self.body.addSpacing(16)

    def _build(self):
        # ---- appearance
        theme_sel = SelectButton([("light", "Light"), ("dark", "Dark"), ("auto", "Auto")], self.store.get("theme"), min_width=160)
        theme_sel.valueChanged.connect(lambda v: self.store.set("theme", v))
        self._sync["theme"] = lambda v: theme_sel.set_value(v)
        row_theme = SettingRow("Theme", "Light is BunbunGo's pastel look; dark is easier on the eyes at night.", theme_sel)

        bbar = ToggleSwitch(bool(self.store.get("bookmarks_bar")))
        bbar.toggled.connect(lambda v: self.store.set("bookmarks_bar", bool(v)))
        self._sync["bookmarks_bar"] = lambda v: bbar.set_checked_silent(bool(v))
        row_bbar = SettingRow("Bookmarks bar", "Show your bookmarks right under the toolbar.", bbar)

        sbar = ToggleSwitch(bool(self.store.get("show_status_bar")))
        sbar.toggled.connect(lambda v: self.store.set("show_status_bar", bool(v)))
        self._sync["show_status_bar"] = lambda v: sbar.set_checked_silent(bool(v))
        row_sbar = SettingRow("Status bar", "Show link previews and the live memory meter at the bottom.", sbar)

        fdark = ToggleSwitch(bool(self.store.get("force_dark")))
        fdark.toggled.connect(lambda v: self.store.set("force_dark", bool(v)))
        self._sync["force_dark"] = lambda v: fdark.set_checked_silent(bool(v))
        row_fdark = SettingRow("Dark mode for websites", "Ask pages to render in dark tones. Some sites may look unusual.", fdark)

        self._section("Appearance", [row_theme, row_bbar, row_sbar, row_fdark])

        # ---- search & startup
        engine_sel = SelectButton([(k, k) for k in SEARCH_ENGINES], self.store.search_engine_name(), min_width=190)
        engine_sel.valueChanged.connect(lambda v: self.store.set("search_engine", v))
        self._sync["search_engine"] = lambda v: engine_sel.set_value(v)
        row_engine = SettingRow("Search engine", "Used when you search from the address bar or the new tab page.", engine_sel)

        restore = ToggleSwitch(bool(self.store.get("restore_session")))
        restore.toggled.connect(lambda v: self.store.set("restore_session", bool(v)))
        self._sync["restore_session"] = lambda v: restore.set_checked_silent(bool(v))
        row_restore = SettingRow("Restore previous session", "Reopen the tabs you had open when BunbunGo last closed.", restore)

        self._section("Search & startup", [row_engine, row_restore])

        # ---- performance
        msaver = ToggleSwitch(bool(self.store.get("memory_saver")))
        msaver.toggled.connect(lambda v: self.store.set("memory_saver", bool(v)))
        self._sync["memory_saver"] = lambda v: msaver.set_checked_silent(bool(v))
        row_msaver = SettingRow("Memory saver", "Freeze background tabs and release their memory when you are not using them.", msaver)

        discard_opts = [("60", "1 minute"), ("120", "2 minutes"), ("300", "5 minutes"), ("600", "10 minutes")]
        discard_sel = SelectButton(discard_opts, str(int(self.store.get("discard_seconds", 120))), min_width=140)
        discard_sel.valueChanged.connect(lambda v: self.store.set("discard_seconds", int(v)))
        self._sync["discard_seconds"] = lambda v: discard_sel.set_value(str(int(v)))
        row_discard = SettingRow("Release inactive tabs after", "A discarded tab reloads automatically when you return to it.", discard_sel)

        self._section("Performance", [row_msaver, row_discard])

        # ---- privacy
        clear_hist_btn = make_button("Clear history", "danger", "trash", "red")
        clear_hist_btn.clicked.connect(self._clear_history)
        row_clear_hist = SettingRow("Browsing history", "Remove every page from BunbunGo's local history.", clear_hist_btn)

        clear_cookies_btn = make_button("Clear cookies & cache", "danger", "trash", "red")
        clear_cookies_btn.clicked.connect(self._clear_cookies)
        row_clear_cookies = SettingRow("Cookies and cache", "Sign out of sites and remove cached files stored by the browser.", clear_cookies_btn)

        import_box = QWidget()
        il = QHBoxLayout(import_box)
        il.setContentsMargins(0, 0, 0, 0)
        il.setSpacing(8)
        brave_btn = make_button("From Brave", "soft")
        brave_btn.clicked.connect(lambda: self._import_cookies("brave", "Brave"))
        chromium_btn = make_button("From Chromium", "soft")
        chromium_btn.clicked.connect(lambda: self._import_cookies("chromium", "Chromium"))
        il.addWidget(brave_btn)
        il.addWidget(chromium_btn)
        row_import = SettingRow("Import logins", "Copy your existing cookies from Brave or Chromium on this device.", import_box)

        default_btn = make_button("Set as default", "soft", "check", "accent")
        default_btn.clicked.connect(self._set_default_browser)
        row_default = SettingRow("Default browser", "Open links from other apps in BunbunGo.", default_btn)

        self._section("Privacy & data", [row_clear_hist, row_clear_cookies, row_import, row_default])
        self.body.addStretch(1)

    def _build_about(self):
        card = QFrame()
        card.setObjectName("Card")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(24, 24, 24, 22)
        lay.setSpacing(6)
        icon = QLabel()
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setPixmap(asset_pixmap("icon.png", 84, dpr=2.0))
        icon.setStyleSheet("background: transparent;")
        lay.addWidget(icon, 0, Qt.AlignmentFlag.AlignHCenter)
        title = QLabel("BunbunGo 2.0")
        title.setObjectName("PageTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addSpacing(4)
        lay.addWidget(title)
        tag = QLabel("Hop lightly across the web. A calm, modern browser that stays gentle on your memory.")
        tag.setObjectName("PageSubtitle")
        tag.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tag.setWordWrap(True)
        lay.addWidget(tag)
        lay.addSpacing(8)
        chips = QHBoxLayout()
        chips.setSpacing(8)
        chips.addStretch(1)
        for text in ("Qt WebEngine", "Native UI", "Memory Saver"):
            chip = QLabel(text)
            chip.setObjectName("Pill")
            chips.addWidget(chip)
        chips.addStretch(1)
        lay.addLayout(chips)
        ver = QLabel(f"Version 2.0.1  ·  Qt {QT_VERSION_STR}  ·  PyQt {PYQT_VERSION_STR}")
        ver.setObjectName("StatusText")
        ver.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addSpacing(4)
        lay.addWidget(ver)
        self.body.addWidget(card)

    # ---- handlers
    def _on_setting_changed(self, key, value):
        fn = self._sync.get(key)
        if fn is not None:
            try:
                fn(value)
            except Exception:
                pass

    def _clear_history(self):
        if not self.store.history:
            self.browser.toast("History is already empty")
            return
        if ConfirmDialog.ask(self.window(), "Clear history?", "This removes every page from your history. Bookmarks and cookies are kept.", "Clear history", danger=True):
            self.store.clear_history()
            self.browser.toast("History cleared")

    def _clear_cookies(self):
        if ConfirmDialog.ask(self.window(), "Clear cookies and cache?", "You will be signed out of websites and cached files will be removed. History and bookmarks are kept.", "Clear data", danger=True):
            profile = self.browser.context.default_profile
            profile.cookieStore().deleteAllCookies()
            profile.clearHttpCache()
            try:
                profile.clearAllVisitedLinks()
            except Exception:
                pass
            self.browser.toast("Cookies and cache cleared")

    def _import_cookies(self, source, label):
        try:
            from bunbungo_import import import_cookies
            imported, skipped = import_cookies(source, "Default", self.browser.context.default_profile.cookieStore())
            msg = f"Imported {imported} cookies from {label}"
            if skipped:
                msg += f" ({skipped} skipped)"
            self.browser.toast(msg)
        except FileNotFoundError:
            self.browser.toast(f"No {label} profile was found on this device")
        except Exception as exc:
            self.browser.toast(f"Could not import from {label}: {type(exc).__name__}")

    def _set_default_browser(self):
        try:
            res = subprocess.run(
                ["xdg-settings", "set", "default-web-browser", "bunbungo.desktop"],
                capture_output=True,
                timeout=6,
            )
            if res.returncode == 0:
                self.browser.toast("BunbunGo is now your default browser")
            else:
                self.browser.toast("Could not set BunbunGo as the default browser")
        except Exception:
            self.browser.toast("Could not set BunbunGo as the default browser")


# ====================================================================== about
class AboutPage(ScrollPage):
    def __init__(self, browser, parent=None):
        try:
            from bunbungo import APP_VERSION
        except Exception:
            APP_VERSION = "2.0.1"
        super().__init__(browser, "About BunbunGo", f"Version {APP_VERSION}  ·  hop lightly across the web", "heart", "pink_soft", "pink")

        card = QFrame()
        card.setObjectName("Card")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(26, 28, 26, 24)
        lay.setSpacing(6)
        icon = QLabel()
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setPixmap(asset_pixmap("icon.png", 104, dpr=2.0))
        icon.setStyleSheet("background: transparent;")
        lay.addWidget(icon, 0, Qt.AlignmentFlag.AlignHCenter)
        lay.addSpacing(8)
        title = QLabel("BunbunGo")
        title.setObjectName("PageTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(title)
        tag = QLabel("Hop lightly across the web. A calm, modern browser that stays gentle on your memory.")
        tag.setObjectName("PageSubtitle")
        tag.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tag.setWordWrap(True)
        lay.addWidget(tag)
        lay.addSpacing(10)
        chips = QHBoxLayout()
        chips.setSpacing(8)
        chips.addStretch(1)
        for text in ("Qt WebEngine", "Native UI", "Memory Saver", "Private windows"):
            chip = QLabel(text)
            chip.setObjectName("Pill")
            chips.addWidget(chip)
        chips.addStretch(1)
        lay.addLayout(chips)
        lay.addSpacing(14)
        btns = QHBoxLayout()
        btns.setSpacing(8)
        btns.addStretch(1)
        new_btn = make_button("Open a new tab", "primary", "plus", "accent_text")
        new_btn.clicked.connect(lambda: browser.new_tab(None, focus=True))
        settings_btn = make_button("Settings", "soft", "settings", "accent")
        settings_btn.clicked.connect(lambda: browser.open_internal("settings"))
        btns.addWidget(new_btn)
        btns.addWidget(settings_btn)
        btns.addStretch(1)
        lay.addLayout(btns)
        self.body.addWidget(card)
        self.body.addSpacing(18)

        def feature_row(icon_name, heading, text):
            row = QWidget()
            rl = QHBoxLayout(row)
            rl.setContentsMargins(20, 12, 20, 12)
            rl.setSpacing(14)
            rl.addWidget(IconBadge(icon_name, 34, 17, "accent_soft", "accent", 10), 0, Qt.AlignmentFlag.AlignVCenter)
            texts = QVBoxLayout()
            texts.setSpacing(2)
            t = QLabel(heading)
            t.setObjectName("SettingTitle")
            d = QLabel(text)
            d.setObjectName("SettingDesc")
            d.setWordWrap(True)
            texts.addWidget(t)
            texts.addWidget(d)
            rl.addLayout(texts, 1)
            return row

        def info_row(label, value):
            row = QWidget()
            rl = QHBoxLayout(row)
            rl.setContentsMargins(20, 11, 20, 11)
            rl.setSpacing(14)
            l = QLabel(label)
            l.setObjectName("SettingTitle")
            v = QLabel(value)
            v.setObjectName("SettingDesc")
            v.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            v.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            v.setWordWrap(True)
            rl.addWidget(l, 0, Qt.AlignmentFlag.AlignTop)
            rl.addStretch(1)
            rl.addWidget(v, 0)
            return row

        def section(label, rows):
            head = QLabel(label.upper())
            head.setObjectName("SectionLabel")
            hwrap = QWidget()
            hl = QVBoxLayout(hwrap)
            hl.setContentsMargins(8, 0, 8, 6)
            hl.addWidget(head)
            self.body.addWidget(hwrap)
            c = QFrame()
            c.setObjectName("Card")
            cv = QVBoxLayout(c)
            cv.setContentsMargins(0, 4, 0, 4)
            cv.setSpacing(0)
            for i, r in enumerate(rows):
                if i > 0:
                    cv.addWidget(inset_divider())
                cv.addWidget(r)
            self.body.addWidget(c)
            self.body.addSpacing(16)

        section("Why BunbunGo", [
            feature_row("bunbungo", "Native, hand-crafted interface", "Every button, icon and page is painted natively by Qt — no web-based UI, no bloat."),
            feature_row("sparkle", "Gentle on memory", "Background tabs are frozen, then released. Empty new tabs use no renderer process at all."),
            feature_row("private", "Private by design", "History, bookmarks and settings live only in your home folder. Nothing is uploaded."),
            feature_row("shield", "Private windows", "Browse without leaving traces — cookies and cache stay in memory and vanish on close."),
        ])

        try:
            ua = browser.context.default_profile.httpUserAgent()
        except Exception:
            ua = ""
        chrome = ""
        for part in ua.split():
            if part.startswith("Chrome/"):
                chrome = part.split("/", 1)[1]
                break
        try:
            profile_dir = os.path.abspath(browser.context.default_profile.storagePath() or os.path.expanduser("~/.local/share/bunbungo/QtWebEngine/Default"))
        except Exception:
            profile_dir = os.path.expanduser("~/.local/share/bunbungo/QtWebEngine/Default")

        section("Details", [
            info_row("Version", f"BunbunGo {APP_VERSION}"),
            info_row("Engine", f"Chromium {chrome}" if chrome else "Qt WebEngine"),
            info_row("Interface", f"Qt {QT_VERSION_STR}  ·  PyQt {PYQT_VERSION_STR}"),
            info_row("Profile folder", profile_dir),
            info_row("Config folder", os.path.abspath(browser.store.dir)),
        ])
        self.body.addStretch(1)
