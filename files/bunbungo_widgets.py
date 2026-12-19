"""Custom widgets for BunbunGo's modern UI."""
import math

from PyQt6.QtCore import (
    QEasingCurve,
    QEvent,
    QPoint,
    QPointF,
    QRect,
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
    QCursor,
    QFont,
    QFontMetrics,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRegion,
)
from PyQt6.QtWidgets import (
    QAbstractButton,
    QApplication,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QPushButton,
    QSizePolicy,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTabBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from bunbungo_icons import asset_pixmap, icon_pixmap, make_icon, paint_icon, spinner_icon

_THEME = None


def bind_theme(theme):
    global _THEME
    _THEME = theme


def theme():
    return _THEME


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return QColor(
        int(a.red() + (b.red() - a.red()) * t),
        int(a.green() + (b.green() - a.green()) * t),
        int(a.blue() + (b.blue() - a.blue()) * t),
        int(a.alpha() + (b.alpha() - a.alpha()) * t),
    )


def repolish(widget):
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()


def rounded_mask(w, h, r):
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, w, h), r, r)
    return QRegion(path.toFillPolygon().toPolygon())


def elide(text, font, width):
    return QFontMetrics(font).elidedText(text, Qt.TextElideMode.ElideRight, max(0, int(width)))


def clear_layout(layout):
    """Remove and delete every widget / nested layout in a layout."""
    while layout.count():
        item = layout.takeAt(0)
        w = item.widget()
        if w is not None:
            w.setParent(None)
            w.deleteLater()
        else:
            sub = item.layout()
            if sub is not None:
                clear_layout(sub)
                sub.deleteLater()


# --------------------------------------------------------------- icon button
class IconButton(QAbstractButton):
    """Flat icon button with an animated hover bubble."""

    def __init__(
        self,
        icon_name,
        tip="",
        size=34,
        icon_size=18,
        color_role="text",
        parent=None,
        color_role_hover=None,
        bubble_role="surface_hover",
        stroke=1.8,
    ):
        super().__init__(parent)
        self._icon_name = icon_name
        self._icon_size = icon_size
        self._color_role = color_role
        self._color_role_hover = color_role_hover
        self._bubble_role = bubble_role
        self._stroke = stroke
        self._hover_p = 0.0
        self._hovering = False
        self._filled = False
        self._bubble = True
        self.setFixedSize(size, size)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        if tip:
            self.setToolTip(tip)
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(130)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_anim)
        theme().changed.connect(self.update)

    def _on_anim(self, value):
        self._hover_p = float(value)
        self.update()

    def set_icon_name(self, name, filled=None, color_role=None, tip=None):
        if name != self._icon_name or (color_role and color_role != self._color_role):
            self._icon_name = name
            if color_role:
                self._color_role = color_role
        if filled is not None:
            self._filled = bool(filled)
        if tip is not None:
            self.setToolTip(tip)
        self.update()

    def set_color_role(self, role):
        self._color_role = role
        self.update()

    def set_filled(self, value):
        self._filled = bool(value)
        self.update()

    def set_bubble(self, value):
        self._bubble = bool(value)
        self.update()

    def _animate(self, target):
        self._anim.stop()
        self._anim.setStartValue(self._hover_p)
        self._anim.setEndValue(float(target))
        self._anim.start()

    def enterEvent(self, event):
        if self.isEnabled():
            self._hovering = True
            self._animate(1.0)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovering = False
        self._animate(0.0)
        super().leaveEvent(event)

    def paintEvent(self, event):
        t = theme()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        pressed = self.isDown()
        hover_p = self._hover_p
        if not self.isEnabled():
            hover_p = 0.0
        if self._bubble and hover_p > 0.005:
            is_close = self._color_role == "close"
            bubble = t.color("red" if is_close else self._bubble_role)
            bubble.setAlphaF(min(1.0, (1.0 if pressed else 0.9) * hover_p))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(bubble)
            p.drawRoundedRect(r, min(r.width(), r.height()) * 0.30, min(r.width(), r.height()) * 0.30)
        if not self.isEnabled():
            col = t.color("text_faint", 110)
        elif self._color_role == "close" and hover_p > 0.005:
            col = mix(t.color("text_muted"), QColor("#FFFFFF"), hover_p)
        else:
            col = t.color(self._color_role)
            if self._color_role_hover is not None and hover_p > 0.005:
                col = mix(col, t.color(self._color_role_hover), hover_p)
        size = self._icon_size
        if pressed:
            size -= 0.6
        x = (self.width() - size) / 2.0
        y = (self.height() - size) / 2.0
        paint_icon(
            p,
            self._icon_name,
            QRectF(x, y, size, size),
            col,
            filled=self._filled,
            stroke=self._stroke,
        )
        p.end()


class LogoButton(QAbstractButton):
    """The BunbunGo bunny icon in the tab strip."""

    def __init__(self, size=28, icon_size=22, parent=None):
        super().__init__(parent)
        self._icon_size = icon_size
        self._hover_p = 0.0
        self._hovering = False
        self._pix = asset_pixmap("icon.png", icon_size)
        self.setFixedSize(size, size)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(130)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(lambda v: (setattr(self, "_hover_p", float(v)), self.update()))
        theme().changed.connect(self.update)

    def _animate(self, target):
        self._anim.stop()
        self._anim.setStartValue(self._hover_p)
        self._anim.setEndValue(float(target))
        self._anim.start()

    def enterEvent(self, e):
        self._hovering = True
        self._animate(1.0)
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hovering = False
        self._animate(0.0)
        super().leaveEvent(e)

    def paintEvent(self, e):
        t = theme()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        r = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)
        if self._hover_p > 0.005:
            bg = t.color("surface_hover")
            bg.setAlphaF(0.9 * self._hover_p)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(bg)
            p.drawRoundedRect(r, 8, 8)
        if not self._pix.isNull():
            s = self._icon_size
            p.drawPixmap(QPointF((self.width() - s) / 2, (self.height() - s) / 2), self._pix)
        p.end()


# ------------------------------------------------------------- toggle switch
class ToggleSwitch(QAbstractButton):
    def __init__(self, checked=False, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setChecked(bool(checked))
        self._pos = 1.0 if checked else 0.0
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(150)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_anim)
        self.setFixedSize(42, 24)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.toggled.connect(self._animate)
        theme().changed.connect(self.update)

    def _on_anim(self, v):
        self._pos = float(v)
        self.update()

    def _animate(self, on):
        self._anim.stop()
        self._anim.setStartValue(self._pos)
        self._anim.setEndValue(1.0 if on else 0.0)
        self._anim.start()

    def set_checked_silent(self, value):
        self.blockSignals(True)
        self.setChecked(bool(value))
        self.blockSignals(False)
        self._anim.stop()
        self._pos = 1.0 if value else 0.0
        self.update()

    def paintEvent(self, e):
        t = theme()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = self.width(), self.height()
        track = QRectF(1, 3, w - 2, h - 6)
        off = t.color("surface_hover")
        on = t.color("accent")
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(mix(off, on, self._pos))
        p.drawRoundedRect(track, track.height() / 2, track.height() / 2)
        # knob
        knob_d = track.height() - 4
        x = track.left() + 2 + self._pos * (track.width() - knob_d - 4)
        knob = QRectF(x, track.top() + 2, knob_d, knob_d)
        shadow = QColor(20, 10, 50, 45)
        p.setBrush(shadow)
        p.drawEllipse(knob.translated(0, 1))
        p.setBrush(QColor("#FFFFFF"))
        p.drawEllipse(knob)
        p.end()


# ------------------------------------------------------------- select button
class SelectButton(QAbstractButton):
    valueChanged = pyqtSignal(str)

    def __init__(self, options, value=None, min_width=150, parent=None):
        super().__init__(parent)
        self._options = list(options)
        self._value = value if value is not None else (self._options[0][0] if self._options else "")
        self._hover = False
        self._open = False
        self.setFixedHeight(34)
        self.setMinimumWidth(min_width)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.clicked.connect(self._open_menu)
        theme().changed.connect(self.update)

    def value(self):
        return self._value

    def set_value(self, value, emit=False):
        if any(v == value for v, _ in self._options):
            changed = value != self._value
            self._value = value
            self.updateGeometry()
            self.update()
            if changed and emit:
                self.valueChanged.emit(value)

    def set_options(self, options, value=None):
        self._options = list(options)
        if value is not None:
            self._value = value
        self.updateGeometry()
        self.update()

    def _label(self):
        for v, label in self._options:
            if v == self._value:
                return label
        return str(self._value)

    def sizeHint(self):
        fm = QFontMetrics(self.font())
        w = fm.horizontalAdvance(self._label()) + 58
        for _, label in self._options:
            w = max(w, QFontMetrics(self.font()).horizontalAdvance(label) + 58)
        return QSize(max(self.minimumWidth(), w), 36)

    def enterEvent(self, e):
        self._hover = True
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hover = False
        self.update()
        super().leaveEvent(e)

    def _open_menu(self):
        t = theme()
        menu = QMenu(self)
        menu.setMinimumWidth(max(180, self.width()))
        for val, label in self._options:
            act = menu.addAction(label)
            if val == self._value:
                act.setIcon(make_icon("check", t.color("accent"), 15))
            act.triggered.connect(lambda checked=False, v=val: self._choose(v))
        self._open = True
        self.update()
        menu.exec(self.mapToGlobal(QPoint(0, self.height() + 5)))
        self._open = False
        self.update()

    def _choose(self, value):
        if value != self._value:
            self._value = value
            self.updateGeometry()
            self.update()
            self.valueChanged.emit(value)

    def paintEvent(self, e):
        t = theme()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        r = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)
        p.setBrush(t.color("surface"))
        pen_col = t.color("accent" if self._open else ("border_strong" if self._hover else "border"))
        p.setPen(QPen(pen_col, 1.0))
        p.drawRoundedRect(r, 9, 9)
        f = QFont(self.font())
        f.setPixelSize(13)
        f.setWeight(QFont.Weight.Medium)
        p.setFont(f)
        p.setPen(t.color("text"))
        p.drawText(QRectF(12, 0, self.width() - 42, self.height()), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, elide(self._label(), f, self.width() - 46))
        paint_icon(p, "chevron_down", QRectF(self.width() - 30, (self.height() - 14) / 2, 14, 14), t.color("text_muted"), stroke=1.9)
        p.end()


# ------------------------------------------------------------- bookmark chip
class BookmarkChip(QAbstractButton):
    activated = pyqtSignal(str)
    removeRequested = pyqtSignal(str)

    def __init__(self, bookmark, parent=None):
        super().__init__(parent)
        self.bookmark = bookmark
        self._hover = False
        self.setFixedHeight(28)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setToolTip(f"{bookmark.get('title', '')}\n{bookmark.get('url', '')}")
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.clicked.connect(lambda: self.activated.emit(self.bookmark["url"]))
        self.customContextMenuRequested.connect(self._context_menu)
        theme().changed.connect(self.updateGeometry)
        theme().changed.connect(self.update)

    def _fm(self):
        f = QFont(self.font())
        f.setPixelSize(12)
        f.setWeight(QFont.Weight.Medium)
        return QFontMetrics(f)

    def sizeHint(self):
        text = self.bookmark.get("title") or self.bookmark["url"]
        w = min(176, self._fm().horizontalAdvance(text) + 36)
        return QSize(max(64, w), 28)

    def enterEvent(self, e):
        self._hover = True
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hover = False
        self.update()
        super().leaveEvent(e)

    def _context_menu(self, pos):
        t = theme()
        menu = QMenu(self)
        act_open = menu.addAction("Open")
        act_open.triggered.connect(lambda: self.activated.emit(self.bookmark["url"]))
        act_copy = menu.addAction(make_icon("copy", t.color("text_muted"), 15), "Copy link")
        act_copy.triggered.connect(lambda: QApplication.clipboard().setText(self.bookmark["url"]))
        menu.addSeparator()
        act_del = menu.addAction(make_icon("trash", t.color("red"), 15), "Remove bookmark")
        act_del.triggered.connect(lambda: self.removeRequested.emit(self.bookmark["url"]))
        menu.exec(self.mapToGlobal(pos))

    def paintEvent(self, e):
        t = theme()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        r = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)
        if self._hover:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(t.color("surface_alt"))
            p.drawRoundedRect(r, 8, 8)
        paint_icon(p, "star_filled", QRectF(8, (self.height() - 13) / 2, 13, 13), t.color("pink"), filled=True)
        f = QFont(self.font())
        f.setPixelSize(12)
        f.setWeight(QFont.Weight.Medium)
        p.setFont(f)
        p.setPen(t.color("text"))
        text = self.bookmark.get("title") or self.bookmark["url"]
        p.drawText(QRectF(26, 0, self.width() - 34, self.height()), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, elide(text, f, self.width() - 34))
        p.end()


# -------------------------------------------------------------------- tab bar
class BunbunGoTabBar(QTabBar):
    tabContextMenu = pyqtSignal(int, QPoint)
    newTabRequested = pyqtSignal()
    stepRequested = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setDocumentMode(True)
        self.setMovable(True)
        self.setExpanding(False)
        self.setElideMode(Qt.TextElideMode.ElideRight)
        self.setUsesScrollButtons(True)
        self.setDrawBase(False)
        self.setIconSize(QSize(16, 16))
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setFixedHeight(40)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._width_budget = 0
        self._refresh_scroll_buttons()
        theme().changed.connect(self._refresh_scroll_buttons)

    def set_width_budget(self, budget):
        budget = int(budget)
        if budget == self._width_budget:
            return
        self._width_budget = budget
        self.relayout_tabs()

    def relayout_tabs(self):
        # QTabBar caches tab rectangles; re-applying the icon size forces a relayout.
        self.updateGeometry()
        self.setIconSize(QSize(16, 16))
        self.resize(self.sizeHint())
        self._refresh_scroll_buttons()
        self._update_tab_close_buttons()
        self.update()

    def _update_tab_close_buttons(self):
        for i in range(self.count()):
            btn = self.tabButton(i, QTabBar.ButtonPosition.RightSide)
            if btn is None:
                continue
            want = self.tabRect(i).width() >= 100
            if btn.isVisible() != want:
                btn.setVisible(want)
                if want:
                    w, h = btn.property("fullSize") or (22, 22)
                    btn.setFixedSize(int(w), int(h))
                else:
                    w, h = btn.width(), btn.height()
                    if not btn.property("fullSize") and w > 0 and h > 0:
                        btn.setProperty("fullSize", (w, h))
                    btn.setFixedSize(0, 0)

    def showEvent(self, event):
        super().showEvent(event)
        self._refresh_scroll_buttons()
        self._update_tab_close_buttons()

    def _natural_width(self, text):
        fm = self.fontMetrics()
        return max(128, min(220, fm.horizontalAdvance(text) + 68))

    def tabSizeHint(self, index):
        text = self.tabText(index)
        natural = self._natural_width(text)
        n = self.count()
        budget = self._width_budget
        if budget > 0 and n > 1:
            fm = self.fontMetrics()
            total = 0
            for i in range(n):
                total += self._natural_width(self.tabText(i))
            if total > budget:
                fit = max(76, (budget - 3) // n - 5)
                return QSize(min(natural, fit), 32)
        return QSize(natural, 32)

    def _refresh_scroll_buttons(self):
        t = theme()
        if t is None:
            return
        for btn in self.findChildren(QToolButton):
            arrow = btn.arrowType()
            if arrow == Qt.ArrowType.LeftArrow:
                btn.setProperty("bunbungoArrow", "left")
            elif arrow == Qt.ArrowType.RightArrow:
                btn.setProperty("bunbungoArrow", "right")
            side = btn.property("bunbungoArrow")
            if not side:
                continue
            btn.setArrowType(Qt.ArrowType.NoArrow)
            name = "chevron_left" if side == "left" else "chevron_right"
            btn.setIcon(make_icon(name, t.color("text_muted"), 12))
            btn.setIconSize(QSize(12, 12))
            btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
            btn.setAutoRaise(True)

    def mousePressEvent(self, event):
        idx = self.tabAt(event.position().toPoint())
        if idx < 0:
            if event.button() == Qt.MouseButton.LeftButton:
                win = self.window()
                if win.windowHandle() is not None:
                    win.windowHandle().startSystemMove()
            return
        if event.button() == Qt.MouseButton.MiddleButton:
            self.tabCloseRequested.emit(idx)
            return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        if self.tabAt(event.position().toPoint()) < 0:
            self.newTabRequested.emit()
            return
        super().mouseDoubleClickEvent(event)

    def wheelEvent(self, event):
        delta = event.angleDelta().y() or event.angleDelta().x()
        if delta:
            self.stepRequested.emit(-1 if delta > 0 else 1)
            event.accept()

    def contextMenuEvent(self, event):
        idx = self.tabAt(event.pos())
        if idx >= 0:
            self.tabContextMenu.emit(idx, event.globalPos())


# ------------------------------------------------------------------ drag area
class DragArea(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            win = self.window()
            if win.windowHandle() is not None:
                win.windowHandle().startSystemMove()
            event.accept()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            win = self.window()
            if hasattr(win, "toggle_maximize"):
                win.toggle_maximize()
            event.accept()


class TitleBar(QFrame):
    """Top strip: doubles as drag handle when clicking empty background."""

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            win = self.window()
            if win.windowHandle() is not None:
                win.windowHandle().startSystemMove()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            win = self.window()
            if hasattr(win, "toggle_maximize"):
                win.toggle_maximize()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)


# ---------------------------------------------------------------- progress
class ProgressLine(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(3)
        self._value = 0.0
        self._shown = 0.0
        self._active = False
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(180)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_anim)
        self._fade_timer = QTimer(self)
        self._fade_timer.setSingleShot(True)
        self._fade_timer.timeout.connect(self._fade_out)
        theme().changed.connect(self.update)

    def _on_anim(self, v):
        self._shown = float(v)
        self.update()

    def _animate_to(self, value, duration=180):
        self._anim.stop()
        self._anim.setDuration(duration)
        self._anim.setStartValue(self._shown)
        self._anim.setEndValue(float(value))
        self._anim.start()

    def start(self):
        self._fade_timer.stop()
        self._active = True
        self._animate_to(0.12, 160)

    def set_progress(self, percent):
        if not self._active:
            return
        target = max(0.12, min(0.94, percent / 100.0))
        if target > self._shown:
            self._animate_to(target, 180)

    def finish(self):
        if not self._active:
            return
        self._active = False
        self._animate_to(1.0, 200)
        self._fade_timer.start(240)

    def abort(self):
        self._active = False
        self._fade_timer.stop()
        self._animate_to(0.0, 220)

    def _fade_out(self):
        self._animate_to(0.0, 260)

    def paintEvent(self, e):
        if self._shown <= 0.002:
            return
        t = theme()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w = self.width() * self._shown
        r = QRectF(0, 0, w, self.height())
        grad = QLinearGradient(0, 0, max(w, 1), 0)
        grad.setColorAt(0.0, t.color("accent"))
        grad.setColorAt(0.65, t.color("accent"))
        grad.setColorAt(1.0, t.color("pink"))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(grad))
        p.drawRoundedRect(r, 1.5, 1.5)
        p.end()


# --------------------------------------------------------------- suggestion popup
class SuggestionDelegate(QStyledItemDelegate):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._view = parent
        theme().changed.connect(self._refresh)

    def _refresh(self):
        try:
            if self._view is not None:
                self._view.viewport().update()
        except RuntimeError:
            pass

    def sizeHint(self, option, index):
        return QSize(200, 48)

    def paint(self, painter, option, index):
        t = theme()
        data = index.data(Qt.ItemDataRole.UserRole) or {}
        p = painter
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = option.rect
        hovered = bool(option.state & (QStyle.StateFlag.State_Selected | QStyle.StateFlag.State_MouseOver))
        if hovered:
            bg = t.color("accent_soft")
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(bg)
            p.drawRoundedRect(QRectF(rect.adjusted(5, 2, -5, -2)), 9, 9)
        kind = data.get("kind", "search")
        if kind == "search":
            icon_name, icon_col = "search", t.color("accent")
        elif kind == "bookmark":
            icon_name, icon_col = "bookmark_filled", t.color("pink")
        else:
            icon_name, icon_col = "history", t.color("text_muted")
        paint_icon(p, icon_name, QRectF(rect.left() + 14, rect.top() + 15, 17, 17), icon_col, filled=(kind == "bookmark"))
        title = data.get("title", "")
        subtitle = data.get("subtitle", "")
        x = rect.left() + 42
        w = rect.width() - 56
        f1 = QFont(option.font)
        f1.setPixelSize(13)
        f1.setWeight(QFont.Weight.Medium)
        p.setFont(f1)
        p.setPen(t.color("text"))
        p.drawText(QRectF(x, rect.top() + 5, w, 20), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, elide(title, f1, w))
        if subtitle:
            f2 = QFont(option.font)
            f2.setPixelSize(11)
            p.setFont(f2)
            p.setPen(t.color("text_muted"))
            p.drawText(QRectF(x, rect.top() + 23, w, 18), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, elide(subtitle, f2, w))
        p.restore()


class SuggestionPopup(QFrame):
    activated = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint)
        self.setObjectName("SearchPopup")
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setFixedWidth(420)
        self._key_handler = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(0)
        self.list = QListWidget(self)
        self.list.setFrameShape(QFrame.Shape.NoFrame)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.list.setMouseTracking(True)
        self.list.viewport().setMouseTracking(True)
        self.list.setItemDelegate(SuggestionDelegate(self.list))
        self.list.itemClicked.connect(self._clicked)
        self.list.itemEntered.connect(lambda item: self.list.setCurrentItem(item))
        self.list.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        layout.addWidget(self.list)

    def set_key_handler(self, fn):
        self._key_handler = fn

    def keyPressEvent(self, event):
        if self._key_handler is not None:
            if self._key_handler(event):
                return
        super().keyPressEvent(event)

    def _clicked(self, item):
        data = item.data(Qt.ItemDataRole.UserRole)
        if data:
            self.hide_popup()
            self.activated.emit(data)

    def show_items(self, items, global_rect):
        self.list.clear()
        for data in items:
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, data)
            item.setSizeHint(QSize(200, 48))
            self.list.addItem(item)
        if not items:
            self.hide_popup()
            return
        width = max(320, global_rect.width())
        rows = min(len(items), 7)
        height = rows * 48 + 14
        self.setFixedWidth(width)
        self.setFixedHeight(height)
        self.setMask(rounded_mask(width, height, 12))
        self.move(global_rect.x(), global_rect.y())
        self.list.setCurrentRow(0)
        self.show()
        self.raise_()

    def hide_popup(self):
        if self.isVisible():
            self.hide()

    def move_selection(self, delta):
        count = self.list.count()
        if count <= 0:
            return
        row = self.list.currentRow()
        if row < 0:
            row = 0
        else:
            row = max(0, min(count - 1, row + delta))
        self.list.setCurrentRow(row)
        self.list.scrollToItem(self.list.item(row))

    def current_data(self):
        item = self.list.currentItem()
        if item is None and self.list.count() > 0:
            item = self.list.item(0)
        return item.data(Qt.ItemDataRole.UserRole) if item is not None else None


# ----------------------------------------------------------------- address bar
class AddressInput(QLineEdit):
    focusIn = pyqtSignal()
    focusOut = pyqtSignal()

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self.focusIn.emit()

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        self.focusOut.emit()


class AddressBar(QFrame):
    submitted = pyqtSignal(str)
    bookmarkToggled = pyqtSignal(str)
    zoomResetRequested = pyqtSignal()
    escaped = pyqtSignal()
    securityClicked = pyqtSignal()

    def __init__(self, store, parent=None):
        super().__init__(parent)
        self.store = store
        self.setObjectName("AddressBar")
        self.setFixedHeight(38)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 0, 5, 0)
        layout.setSpacing(3)

        self.security = IconButton("lock", "Connection", size=26, icon_size=15, color_role="muted")
        self.security.clicked.connect(self.securityClicked.emit)
        self.input = AddressInput()
        self.input.setObjectName("AddressInput")
        self.input.setPlaceholderText("Search or enter address")
        self.input.setClearButtonEnabled(False)
        self.input.setMaxLength(20000)
        self.zoom_chip = QPushButton("100%")
        self.zoom_chip.setObjectName("ZoomChip")
        self.zoom_chip.setCursor(Qt.CursorShape.PointingHandCursor)
        self.zoom_chip.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.zoom_chip.setToolTip("Reset zoom")
        self.zoom_chip.clicked.connect(self.zoomResetRequested.emit)
        self.zoom_chip.hide()
        self.star = IconButton("star", "Bookmark this page (Ctrl+D)", size=28, icon_size=17, color_role="muted", color_role_hover="pink")
        self.star.clicked.connect(lambda: self.bookmarkToggled.emit(self._full_url))

        layout.addWidget(self.security)
        layout.addWidget(self.input, 1)
        layout.addWidget(self.zoom_chip)
        layout.addWidget(self.star)

        self._full_url = ""
        self._editing = False
        self._popup = SuggestionPopup(self)
        self._popup.activated.connect(self._activate_item)
        self._popup.set_key_handler(self._popup_key)
        self._security_mode = "newtab"

        self.input.textEdited.connect(self._on_text_edited)
        self.input.returnPressed.connect(self._submit)
        self.input.focusIn.connect(self._begin_edit)
        self.input.focusOut.connect(self._on_focus_out)
        self.input.installEventFilter(self)
        theme().changed.connect(self._refresh_style)

    def _refresh_style(self):
        repolish(self)

    def _set_focused_prop(self, focused):
        self.setProperty("focused", "true" if focused else "false")
        repolish(self)

    def eventFilter(self, obj, event):
        if obj is self.input and event.type() == QEvent.Type.KeyPress:
            if self._popup.isVisible():
                key = event.key()
                if key == Qt.Key.Key_Down:
                    self._popup.move_selection(1)
                    return True
                if key == Qt.Key.Key_Up:
                    self._popup.move_selection(-1)
                    return True
                if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                    data = self._popup.current_data()
                    if data:
                        self._popup.hide_popup()
                        self._activate_item(data)
                        return True
                if key == Qt.Key.Key_Escape:
                    self._popup.hide_popup()
                    self.input.selectAll()
                    return True
                if key == Qt.Key.Key_Tab:
                    self._popup.hide_popup()
                    return False
            if event.key() == Qt.Key.Key_Escape:
                self._popup.hide_popup()
                self.input.setText(self.store.pretty_url(self._full_url))
                self._set_focused_prop(False)
                self.escaped.emit()
                return True
        return super().eventFilter(obj, event)

    def _popup_key(self, event):
        key = event.key()
        if key == Qt.Key.Key_Down:
            self._popup.move_selection(1)
            return True
        if key == Qt.Key.Key_Up:
            self._popup.move_selection(-1)
            return True
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            data = self._popup.current_data()
            self._popup.hide_popup()
            if data:
                self._activate_item(data)
            else:
                self._submit()
            return True
        if key == Qt.Key.Key_Escape:
            self._popup.hide_popup()
            self.input.setFocus()
            return True
        if key in (Qt.Key.Key_Backspace, Qt.Key.Key_Delete, Qt.Key.Key_Left, Qt.Key.Key_Right,
                   Qt.Key.Key_Home, Qt.Key.Key_End) or event.text():
            QApplication.sendEvent(self.input, event)
            return True
        return False

    def _begin_edit(self):
        if self._editing:
            return
        self._editing = True
        self._set_focused_prop(True)
        self.input.setText(self._full_url)
        QTimer.singleShot(0, self.input.selectAll)

    def _on_focus_out(self):
        # Delay so clicks inside the popup can still be handled.
        QTimer.singleShot(160, self._finish_edit_if_needed)

    def _finish_edit_if_needed(self):
        if self.input.hasFocus():
            return
        try:
            if self._popup.isVisible() and self._popup.frameGeometry().contains(QCursor.pos()):
                return
        except RuntimeError:
            return
        self._editing = False
        self._set_focused_prop(False)
        self._popup.hide_popup()
        self.input.setText(self.store.pretty_url(self._full_url))

    def _on_text_edited(self, text):
        if not self._editing:
            self._editing = True
            self._set_focused_prop(True)
        self._show_suggestions(text)

    def _build_suggestions(self, text):
        text = text.strip()
        if not text:
            return []
        engine = self.store.search_engine_name()
        items = [{
            "kind": "search",
            "query": text,
            "title": f'Search for “{text}”',
            "subtitle": f'Search with {engine}',
        }]
        low = text.lower()
        seen = set()
        # bookmarks first, then history
        for b in self.store.bookmarks:
            if len(items) >= 8:
                break
            if low in b.get("title", "").lower() or low in b["url"].lower():
                if b["url"] in seen:
                    continue
                seen.add(b["url"])
                items.append({
                    "kind": "bookmark",
                    "url": b["url"],
                    "title": b.get("title") or b["url"],
                    "subtitle": self.store.pretty_url(b["url"]),
                })
        for h in self.store.history:
            if len(items) >= 8:
                break
            if h["url"] in seen:
                continue
            if low in h.get("title", "").lower() or low in h["url"].lower():
                seen.add(h["url"])
                items.append({
                    "kind": "history",
                    "url": h["url"],
                    "title": h.get("title") or h["url"],
                    "subtitle": self.store.pretty_url(h["url"]),
                })
        return items

    def _show_suggestions(self, text):
        items = self._build_suggestions(text)
        if not items:
            self._popup.hide_popup()
            return
        g = self.mapToGlobal(QPoint(0, self.height() + 6))
        self._popup.show_items(items, QRect(g.x(), g.y(), self.width(), 0))

    def _activate_item(self, data):
        kind = data.get("kind")
        if kind == "search":
            query = data.get("query", "")
            self.submitted.emit(query)
        else:
            self.submitted.emit(data.get("url", ""))
        self._editing = False
        self._set_focused_prop(False)
        self.input.clearFocus()

    def _submit(self):
        text = self.input.text().strip()
        if not text:
            self.input.setText(self.store.pretty_url(self._full_url))
            return
        self._popup.hide_popup()
        self._editing = False
        self._set_focused_prop(False)
        self.submitted.emit(text)

    def focus_url(self):
        self.input.setFocus(Qt.FocusReason.ShortcutFocusReason)
        self._begin_edit()

    def hide_popup(self):
        self._popup.hide_popup()

    def has_popup(self):
        return self._popup.isVisible()

    def set_url(self, url, force=False):
        if isinstance(url, QUrl):
            s = url.toString()
            if s == "bunbungo://newtab":
                s = ""
        else:
            s = str(url or "")
        self._full_url = s
        if self._editing and not force:
            return
        self._editing = False
        self.input.setText(self.store.pretty_url(s))
        self._update_security(url)

    def set_current_text(self, s):
        """Show a URL immediately while a navigation is starting."""
        self._full_url = s
        self._editing = False
        self._set_focused_prop(False)
        self.input.setText(self.store.pretty_url(s))

    def _update_security(self, url):
        t = theme()
        scheme = url.scheme() if isinstance(url, QUrl) else ""
        if not url or (isinstance(url, QUrl) and url.toString() == "bunbungo://newtab"):
            self._security_mode = "newtab"
            self.security.set_icon_name("bunbungo", color_role="accent")
            self.security.setToolTip("BunbunGo — new tab")
        elif scheme == "https":
            self._security_mode = "secure"
            self.security.set_icon_name("lock", color_role="green")
            self.security.setToolTip("Connection is secure")
        elif scheme == "http":
            self._security_mode = "insecure"
            self.security.set_icon_name("info", color_role="yellow")
            self.security.setToolTip("Not secure — this site uses plain HTTP")
        elif scheme == "bunbungo":
            self._security_mode = "internal"
            self.security.set_icon_name("bunbungo", color_role="accent")
            self.security.setToolTip("BunbunGo page")
        else:
            self._security_mode = "other"
            self.security.set_icon_name("globe", color_role="muted")
            self.security.setToolTip("Page info")
        self.star.setEnabled(not (isinstance(url, QUrl) and url.toString() == "bunbungo://newtab"))

    def set_bookmarked(self, value):
        self.star.set_filled(bool(value))
        self.star.set_color_role("pink" if value else "muted")
        self.star.setToolTip("Remove bookmark (Ctrl+D)" if value else "Bookmark this page (Ctrl+D)")

    def set_zoom(self, percent):
        if percent == 100:
            self.zoom_chip.hide()
        else:
            self.zoom_chip.setText(f"{percent}%")
            self.zoom_chip.show()

    def security_info(self):
        return self._security_mode, self._full_url


# -------------------------------------------------------------------- find bar
class EscLineEdit(QLineEdit):
    escapePressed = pyqtSignal()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.escapePressed.emit()
            event.accept()
            return
        super().keyPressEvent(event)


class FindBar(QFrame):
    searchChanged = pyqtSignal(str, bool)
    nextRequested = pyqtSignal(bool)
    closed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("FindBar")
        self.setFixedHeight(44)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 6, 8, 6)
        layout.setSpacing(6)
        icon = QLabel()
        icon.setFixedSize(18, 18)
        icon.setStyleSheet("background: transparent;")
        self._icon_label = icon
        layout.addWidget(icon)
        self.input = EscLineEdit()
        self.input.setObjectName("FindInput")
        self.input.setPlaceholderText("Find in page")
        self.input.setMinimumWidth(220)
        layout.addWidget(self.input, 1)
        self.result_label = QLabel("")
        self.result_label.setObjectName("StatusText")
        self.result_label.setMinimumWidth(64)
        self.result_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self.result_label)
        self.prev_btn = IconButton("chevron_up", "Previous match (Shift+Enter)", 28, 15, "text_muted")
        self.next_btn = IconButton("chevron_down", "Next match (Enter)", 28, 15, "text_muted")
        self.close_btn = IconButton("close", "Close (Esc)", 28, 14, "text_muted")
        layout.addWidget(self.prev_btn)
        layout.addWidget(self.next_btn)
        layout.addWidget(self.close_btn)

        self.input.textChanged.connect(self._on_text_changed)
        self.input.returnPressed.connect(self._on_return)
        self.input.escapePressed.connect(self.closed.emit)
        self.prev_btn.clicked.connect(lambda: self.nextRequested.emit(True))
        self.next_btn.clicked.connect(lambda: self.nextRequested.emit(False))
        self.close_btn.clicked.connect(self.closed.emit)
        theme().changed.connect(self._refresh_icon)

    def _refresh_icon(self):
        self._icon_label.setPixmap(icon_pixmap("search", theme().color("text_muted"), 16))

    def showEvent(self, event):
        super().showEvent(event)
        self._refresh_icon()

    def _on_text_changed(self, text):
        self.searchChanged.emit(text, False)

    def _on_return(self):
        backward = bool(QApplication.keyboardModifiers() & Qt.KeyboardModifier.ShiftModifier)
        self.nextRequested.emit(backward)

    def set_result(self, active, total, has_text):
        if not has_text:
            self.result_label.setText("")
        elif total <= 0:
            self.result_label.setText("No results")
        else:
            self.result_label.setText(f"{max(active, 1)}/{total}")

    def open(self, initial=""):
        if initial:
            self.input.setText(initial)
        self.show()
        self.input.setFocus()
        self.input.selectAll()

    def close_bar(self):
        self.input.blockSignals(True)
        self.input.setText("")
        self.input.blockSignals(False)
        self.result_label.setText("")
        self.hide()


# ---------------------------------------------------------------------- toast
class Toast(QWidget):
    def __init__(self):
        super().__init__(
            None,
            Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowTransparentForInput
            | Qt.WindowType.WindowDoesNotAcceptFocus,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self._text = ""
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)
        theme().changed.connect(self.update)

    def show_message(self, text, window, duration=1900):
        self._text = text
        f = QFont(self.font())
        f.setPixelSize(13)
        f.setWeight(QFont.Weight.Medium)
        fm = QFontMetrics(f)
        w = min(560, fm.horizontalAdvance(text) + 44)
        h = 38
        self.setFixedSize(w, h)
        self.setMask(rounded_mask(w, h, 12))
        if window is not None:
            gx = window.mapToGlobal(QPoint(0, 0)).x() + (window.width() - w) // 2
            gy = window.mapToGlobal(QPoint(0, 0)).y() + window.height() - h - 48
            self.move(gx, gy)
        self.show()
        self.raise_()
        self.update()
        self._timer.start(duration)

    def paintEvent(self, e):
        t = theme()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(t.color("tooltip_bg"))
        p.drawRoundedRect(QRectF(0, 0, self.width(), self.height()), 12, 12)
        f = QFont(self.font())
        f.setPixelSize(13)
        f.setWeight(QFont.Weight.Medium)
        p.setFont(f)
        p.setPen(t.color("tooltip_text"))
        fm = QFontMetrics(f)
        p.drawText(QRectF(0, 0, self.width(), self.height()), Qt.AlignmentFlag.AlignCenter, fm.elidedText(self._text, Qt.TextElideMode.ElideRight, self.width() - 28))
        p.end()


# -------------------------------------------------------------------- dialogs
class ConfirmDialog(QDialog):
    def __init__(self, parent, title, message, confirm_text="Confirm", cancel_text="Cancel", danger=False):
        super().__init__(parent, Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setModal(True)
        self._drag = None
        self.setStyleSheet("QDialog { background: transparent; }")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        card = QFrame()
        card.setObjectName("DialogCard")
        card.setFixedWidth(400)
        outer.addWidget(card)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 22, 24, 18)
        layout.setSpacing(10)
        self.title_label = QLabel(title)
        self.title_label.setObjectName("DialogTitle")
        self.msg_label = QLabel(message)
        self.msg_label.setObjectName("DialogText")
        self.msg_label.setWordWrap(True)
        layout.addWidget(self.title_label)
        layout.addWidget(self.msg_label)
        layout.addSpacing(10)
        btns = QHBoxLayout()
        btns.setSpacing(8)
        btns.addStretch(1)
        cancel = QPushButton(cancel_text)
        cancel.setProperty("variant", "ghost")
        cancel.setAutoDefault(False)
        cancel.clicked.connect(self.reject)
        confirm = QPushButton(confirm_text)
        confirm.setProperty("variant", "danger" if danger else "primary")
        confirm.setDefault(True)
        confirm.setAutoDefault(True)
        confirm.clicked.connect(self.accept)
        btns.addWidget(cancel)
        btns.addWidget(confirm)
        layout.addLayout(btns)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._drag = None
        super().mouseReleaseEvent(event)

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, lambda: self.setMask(rounded_mask(self.width(), self.height(), 16)))

    @staticmethod
    def center_on(dialog, parent):
        dialog.adjustSize()
        if parent is not None:
            g = parent.mapToGlobal(QPoint(0, 0))
            dialog.move(g.x() + (parent.width() - dialog.width()) // 2, g.y() + max(30, (parent.height() - dialog.height()) // 2 - 20))

    @staticmethod
    def ask(parent, title, message, confirm_text="Confirm", danger=False):
        dlg = ConfirmDialog(parent, title, message, confirm_text=confirm_text, danger=danger)
        ConfirmDialog.center_on(dlg, parent)
        return dlg.exec() == QDialog.DialogCode.Accepted


class PromptDialog(QDialog):
    def __init__(self, parent, title, title_val="", url_val="", save_text="Save"):
        super().__init__(parent, Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setModal(True)
        self._drag = None
        self.setStyleSheet("QDialog { background: transparent; }")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        card = QFrame()
        card.setObjectName("DialogCard")
        card.setFixedWidth(420)
        outer.addWidget(card)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 22, 24, 18)
        layout.setSpacing(8)
        heading = QLabel(title)
        heading.setObjectName("DialogTitle")
        layout.addWidget(heading)
        layout.addSpacing(4)
        lbl1 = QLabel("Name")
        lbl1.setObjectName("SettingDesc")
        layout.addWidget(lbl1)
        self.title_input = QLineEdit(title_val)
        self.title_input.setPlaceholderText("e.g. GitHub")
        layout.addWidget(self.title_input)
        lbl2 = QLabel("URL")
        lbl2.setObjectName("SettingDesc")
        layout.addWidget(lbl2)
        self.url_input = QLineEdit(url_val)
        self.url_input.setPlaceholderText("example.com")
        layout.addWidget(self.url_input)
        layout.addSpacing(8)
        btns = QHBoxLayout()
        btns.setSpacing(8)
        btns.addStretch(1)
        cancel = QPushButton("Cancel")
        cancel.setProperty("variant", "ghost")
        cancel.setAutoDefault(False)
        cancel.clicked.connect(self.reject)
        save = QPushButton(save_text)
        save.setProperty("variant", "primary")
        save.setDefault(True)
        save.clicked.connect(self._accept)
        btns.addWidget(cancel)
        btns.addWidget(save)
        layout.addLayout(btns)
        self.url_input.returnPressed.connect(self._accept)
        self.title_input.returnPressed.connect(lambda: self.url_input.setFocus())

    def _accept(self):
        if self.url_input.text().strip():
            self.accept()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._drag = None
        super().mouseReleaseEvent(event)

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, lambda: self.setMask(rounded_mask(self.width(), self.height(), 16)))

    @staticmethod
    def get_values(parent, title, title_val="", url_val="", save_text="Save"):
        dlg = PromptDialog(parent, title, title_val, url_val, save_text)
        dlg.adjustSize()
        if parent is not None:
            g = parent.mapToGlobal(QPoint(0, 0))
            dlg.move(g.x() + (parent.width() - dlg.width()) // 2, g.y() + max(30, (parent.height() - dlg.height()) // 2 - 20))
        if dlg.exec() == QDialog.DialogCode.Accepted:
            return dlg.title_input.text().strip(), dlg.url_input.text().strip()
        return None


# --------------------------------------------------------------- small helpers
class ElidedLabel(QWidget):
    def __init__(self, text="", role="text", pixel_size=13, weight=QFont.Weight.Normal, parent=None):
        super().__init__(parent)
        self._text = text
        self._role = role
        self._px = pixel_size
        self._weight = weight
        self._font = QFont(self.font())
        self._font.setPixelSize(pixel_size)
        self._font.setWeight(weight)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMinimumWidth(10)
        self.setFixedHeight(QFontMetrics(self._font).height() + 3)
        theme().changed.connect(self.update)

    def setText(self, text):
        self._text = text or ""
        self.update()

    def text(self):
        return self._text

    def sizeHint(self):
        return QSize(80, QFontMetrics(self._font).height() + 3)

    def paintEvent(self, event):
        t = theme()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        p.setFont(self._font)
        p.setPen(t.color(self._role))
        fm = QFontMetrics(self._font)
        p.drawText(QRectF(0, 0, self.width(), self.height()), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, fm.elidedText(self._text, Qt.TextElideMode.ElideRight, max(0, self.width())))
        p.end()


class IconBadge(QWidget):
    def __init__(self, icon_name, size=36, icon_size=18, bg_role="accent_soft", fg_role="accent", radius=11, parent=None):
        super().__init__(parent)
        self._icon = icon_name
        self._icon_size = icon_size
        self._bg = bg_role
        self._fg = fg_role
        self._radius = radius
        self.setFixedSize(size, size)
        theme().changed.connect(self.update)

    def set_icon(self, name):
        self._icon = name
        self.update()

    def paintEvent(self, event):
        t = theme()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        r = QRectF(0, 0, self.width(), self.height())
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(t.color(self._bg))
        p.drawRoundedRect(r, self._radius, self._radius)
        s = self._icon_size
        paint_icon(p, self._icon, QRectF((self.width() - s) / 2, (self.height() - s) / 2, s, s), t.color(self._fg), stroke=1.8)
        p.end()


class LetterAvatar(QWidget):
    PALETTES = [
        ("#7C63F5", "#A48BFF"),
        ("#EF7FB8", "#F9A8D4"),
        ("#3FA9F5", "#7CC7FF"),
        ("#26B58A", "#6ADFB8"),
        ("#F0A03C", "#FBCB7A"),
        ("#8E6CEF", "#D18BFF"),
        ("#EC6A8A", "#FFA3B8"),
        ("#2FA8A0", "#75D8D0"),
    ]

    def __init__(self, text, size=34, seed=0, parent=None):
        super().__init__(parent)
        self._text = text
        self._size = size
        self._seed = seed
        self.setFixedSize(size, size)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        a, b = self.PALETTES[abs(self._seed) % len(self.PALETTES)]
        s = self._size
        grad = QLinearGradient(0, 0, s, s)
        grad.setColorAt(0.0, QColor(a))
        grad.setColorAt(1.0, QColor(b))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(grad))
        p.drawEllipse(QRectF(0, 0, s, s))
        f = QFont(self.font())
        f.setPixelSize(int(s * 0.42))
        f.setWeight(QFont.Weight.DemiBold)
        p.setFont(f)
        p.setPen(QColor("#FFFFFF"))
        p.drawText(QRectF(0, 0, s, s), Qt.AlignmentFlag.AlignCenter, (self._text or "?")[:1].upper())
        p.end()


class HoverFrame(QFrame):
    clicked = pyqtSignal()

    def __init__(self, clickable=True, parent=None):
        super().__init__(parent)
        self.setObjectName("RowFrame")
        self._hover = False
        self._clickable = clickable
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        if clickable:
            self.setCursor(Qt.CursorShape.PointingHandCursor)

    def _set_hover(self, value):
        if self._hover != value:
            self._hover = value
            self.setProperty("hovered", "true" if value else "false")
            repolish(self)

    def enterEvent(self, event):
        if self._clickable:
            self._set_hover(True)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._set_hover(False)
        super().leaveEvent(event)

    def mouseReleaseEvent(self, event):
        if self._clickable and event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.clicked.emit()
        super().mouseReleaseEvent(event)


class SettingRow(QWidget):
    def __init__(self, title, desc, control, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 14, 20, 14)
        layout.setSpacing(20)
        texts = QVBoxLayout()
        texts.setSpacing(2)
        t = QLabel(title)
        t.setObjectName("SettingTitle")
        d = QLabel(desc)
        d.setObjectName("SettingDesc")
        d.setWordWrap(True)
        texts.addWidget(t)
        texts.addWidget(d)
        layout.addLayout(texts, 1)
        control.setSizePolicy(control.sizePolicy().horizontalPolicy(), control.sizePolicy().verticalPolicy())
        layout.addWidget(control, 0, Qt.AlignmentFlag.AlignVCenter)
        self.control = control


def make_button(text, variant=None, icon_name=None, icon_color_role="text"):
    btn = QPushButton(text)
    if variant:
        btn.setProperty("variant", variant)
    if icon_name:
        btn.setIcon(make_icon(icon_name, theme().color(icon_color_role), 15))
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    return btn
