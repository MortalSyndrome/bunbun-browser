"""Hand-drawn vector icons for BunBunGo (no SVG/image dependency).

Every icon is painted with QPainter in a 24x24 coordinate space, so icons stay
crisp at any size and can follow the active theme color.
"""
import math
import os

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (
    QBrush,
    QColor,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)

_ASSET_DIR = os.path.dirname(os.path.abspath(__file__))


def set_asset_dir(path):
    global _ASSET_DIR
    _ASSET_DIR = path


def asset_path(name):
    return os.path.join(_ASSET_DIR, "assets", name)


def _pen(color, width):
    pen = QPen(QColor(color))
    pen.setWidthF(width)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    return pen


def _line(p, x1, y1, x2, y2):
    p.drawLine(QPointF(x1, y1), QPointF(x2, y2))


def _poly(p, pts, close=False):
    path = QPainterPath()
    path.moveTo(*pts[0])
    for x, y in pts[1:]:
        path.lineTo(x, y)
    if close:
        path.closeSubpath()
    p.drawPath(path)


def _round_rect(p, x, y, w, h, r):
    p.drawRoundedRect(QRectF(x, y, w, h), r, r)


def _star_path(cx=12.0, cy=12.4, outer=8.8, inner=4.05):
    path = QPainterPath()
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rad = outer if i % 2 == 0 else inner
        pt = QPointF(cx + rad * math.cos(ang), cy + rad * math.sin(ang))
        if i == 0:
            path.moveTo(pt)
        else:
            path.lineTo(pt)
    path.closeSubpath()
    return path


def _sparkle_path(cx, cy, s):
    path = QPainterPath()
    path.moveTo(cx, cy - s)
    path.quadTo(cx + s * 0.18, cy - s * 0.18, cx + s, cy)
    path.quadTo(cx + s * 0.18, cy + s * 0.18, cx, cy + s)
    path.quadTo(cx - s * 0.18, cy + s * 0.18, cx - s, cy)
    path.quadTo(cx - s * 0.18, cy - s * 0.18, cx, cy - s)
    path.closeSubpath()
    return path


def paint_icon(p, name, rect, color, filled=False, stroke=1.8):
    """Paint icon `name` inside `rect` (in device-independent coordinates)."""
    c = QColor(color)
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.translate(rect.x(), rect.y())
    scale = min(rect.width(), rect.height()) / 24.0
    p.scale(scale, scale)
    pen = _pen(c, stroke)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)

    if name in ("back", "chevron_left"):
        _poly(p, [(14.5, 5.8), (8.3, 12), (14.5, 18.2)])
    elif name in ("forward", "chevron_right"):
        _poly(p, [(9.5, 5.8), (15.7, 12), (9.5, 18.2)])
    elif name == "chevron_down":
        _poly(p, [(6.2, 9.5), (12, 15.3), (17.8, 9.5)])
    elif name == "chevron_up":
        _poly(p, [(6.2, 14.5), (12, 8.7), (17.8, 14.5)])
    elif name in ("close", "stop"):
        _line(p, 6.4, 6.4, 17.6, 17.6)
        _line(p, 17.6, 6.4, 6.4, 17.6)
    elif name == "plus":
        _line(p, 12, 5.2, 12, 18.8)
        _line(p, 5.2, 12, 18.8, 12)
    elif name == "minus":
        _line(p, 5.2, 12, 18.8, 12)
    elif name == "reload":
        r = 7.6
        start = 82.0
        cx = cy = 12.0
        draw_rect = QRectF(cx - r, cy - r, 2 * r, 2 * r)
        path = QPainterPath()
        path.arcMoveTo(draw_rect, start)
        path.arcTo(draw_rect, start, -328.0)
        p.drawPath(path)
        # filled arrowhead at start, pointing clockwise
        ang = math.radians(start)
        tip = QPointF(cx + (r + 0.1) * math.cos(ang), cy - (r + 0.1) * math.sin(ang))
        tangent = QPointF(math.sin(ang), math.cos(ang))  # clockwise direction
        normal = QPointF(-tangent.y(), tangent.x())
        size = 3.5
        base = tip - tangent * (size * 1.05)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(c))
        tri = QPainterPath()
        tri.moveTo(tip)
        tri.lineTo(base + normal * (size * 0.68))
        tri.lineTo(base - normal * (size * 0.68))
        tri.closeSubpath()
        p.drawPath(tri)
    elif name == "search":
        p.drawEllipse(QPointF(10.7, 10.7), 6.5, 6.5)
        _line(p, 15.5, 15.5, 20.0, 20.0)
    elif name in ("star", "star_filled"):
        path = _star_path()
        if filled or name == "star_filled":
            p.setBrush(QBrush(c))
        p.drawPath(path)
    elif name == "lock":
        _round_rect(p, 5.0, 10.6, 14.0, 9.4, 2.3)
        path = QPainterPath()
        path.moveTo(8.0, 10.6)
        path.lineTo(8.0, 8.2)
        path.arcTo(QRectF(8.0, 4.0, 8.0, 8.4), 180, -180)
        path.lineTo(16.0, 10.6)
        p.drawPath(path)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(c))
        p.drawEllipse(QPointF(12, 15.0), 1.25, 1.25)
    elif name == "globe":
        p.drawEllipse(QPointF(12, 12), 8.6, 8.6)
        p.drawEllipse(QPointF(12, 12), 3.9, 8.6)
        _line(p, 3.4, 12, 20.6, 12)
        path = QPainterPath()
        path.moveTo(5.4, 8.1)
        path.quadTo(12, 10.8, 18.6, 8.1)
        p.drawPath(path)
        path = QPainterPath()
        path.moveTo(5.4, 15.9)
        path.quadTo(12, 13.2, 18.6, 15.9)
        p.drawPath(path)
    elif name == "download":
        _line(p, 12, 4.2, 12, 15.2)
        _poly(p, [(7.2, 10.6), (12, 15.4), (16.8, 10.6)])
        _poly(p, [(5.2, 19.6), (18.8, 19.6)])
    elif name == "history":
        p.drawEllipse(QPointF(12, 12), 8.6, 8.6)
        _poly(p, [(12, 7.2), (12, 12.2), (15.4, 14.2)])
    elif name in ("bookmark", "bookmark_filled"):
        path = QPainterPath()
        path.moveTo(7.0, 3.8)
        path.lineTo(17.0, 3.8)
        path.quadTo(18.6, 3.8, 18.6, 5.4)
        path.lineTo(18.6, 20.4)
        path.lineTo(12.0, 16.1)
        path.lineTo(5.4, 20.4)
        path.lineTo(5.4, 5.4)
        path.quadTo(5.4, 3.8, 7.0, 3.8)
        path.closeSubpath()
        if filled or name == "bookmark_filled":
            p.setBrush(QBrush(c))
        p.drawPath(path)
    elif name == "settings":
        _line(p, 21, 4.5, 10.5, 4.5)
        _line(p, 6.5, 4.5, 3, 4.5)
        _line(p, 21, 12, 13.5, 12)
        _line(p, 9.5, 12, 3, 12)
        _line(p, 21, 19.5, 16.5, 19.5)
        _line(p, 12.5, 19.5, 3, 19.5)
        _line(p, 14, 2.5, 14, 6.5)
        _line(p, 8, 10, 8, 14)
        _line(p, 16, 17.5, 16, 21.5)
    elif name == "trash":
        _line(p, 4.2, 6.8, 19.8, 6.8)
        _poly(p, [(9.2, 6.8), (9.2, 4.9), (14.8, 4.9), (14.8, 6.8)])
        path = QPainterPath()
        path.moveTo(6.2, 6.8)
        path.lineTo(7.1, 19.0)
        path.quadTo(7.2, 20.4, 8.6, 20.4)
        path.lineTo(15.4, 20.4)
        path.quadTo(16.8, 20.4, 16.9, 19.0)
        path.lineTo(17.8, 6.8)
        p.drawPath(path)
        _line(p, 10.1, 10.8, 10.1, 16.4)
        _line(p, 13.9, 10.8, 13.9, 16.4)
    elif name == "external":
        _poly(p, [(14, 4.2), (19.8, 4.2), (19.8, 10)])
        _line(p, 19.8, 4.2, 11.2, 12.8)
        path = QPainterPath()
        path.moveTo(18, 13.6)
        path.lineTo(18, 18.2)
        path.quadTo(18, 19.8, 16.4, 19.8)
        path.lineTo(5.8, 19.8)
        path.quadTo(4.2, 19.8, 4.2, 18.2)
        path.lineTo(4.2, 7.6)
        path.quadTo(4.2, 6, 5.8, 6)
        path.lineTo(10.4, 6)
        p.drawPath(path)
    elif name == "copy":
        _round_rect(p, 8.8, 8.8, 11.2, 11.2, 2.2)
        path = QPainterPath()
        path.moveTo(5.6, 15.2)
        path.lineTo(4.9, 15.2)
        path.quadTo(3.6, 15.2, 3.6, 13.9)
        path.lineTo(3.6, 4.9)
        path.quadTo(3.6, 3.6, 4.9, 3.6)
        path.lineTo(13.9, 3.6)
        path.quadTo(15.2, 3.6, 15.2, 4.9)
        path.lineTo(15.2, 5.6)
        p.drawPath(path)
    elif name == "home":
        _poly(p, [(3.2, 10.8), (12, 3.5), (20.8, 10.8)])
        _poly(p, [(5.5, 9.0), (5.5, 20.2), (18.5, 20.2), (18.5, 9.0)])
        _poly(p, [(10, 20.2), (10, 14.4), (14, 14.4), (14, 20.2)])
    elif name == "shield":
        path = QPainterPath()
        path.moveTo(12, 3.0)
        path.lineTo(19.4, 6.0)
        path.lineTo(19.4, 11.6)
        path.quadTo(19.4, 17.6, 12, 21.0)
        path.quadTo(4.6, 17.6, 4.6, 11.6)
        path.lineTo(4.6, 6.0)
        path.closeSubpath()
        p.drawPath(path)
        _poly(p, [(8.8, 11.8), (11.1, 14.1), (15.4, 9.6)])
    elif name == "check":
        _poly(p, [(5.0, 12.4), (9.9, 17.3), (19.0, 7.2)])
    elif name == "moon":
        path = QPainterPath()
        path.moveTo(20.4, 14.2)
        path.cubicTo(17.4, 15.5, 13.5, 14.6, 11.4, 11.9)
        path.cubicTo(9.5, 9.4, 9.6, 6.1, 11.5, 3.8)
        path.cubicTo(6.9, 4.4, 3.6, 8.4, 4.1, 12.9)
        path.cubicTo(4.6, 17.4, 8.7, 20.6, 13.2, 20.1)
        path.cubicTo(16.2, 19.8, 18.8, 17.6, 20.4, 14.2)
        path.closeSubpath()
        p.drawPath(path)
    elif name == "sun":
        p.drawEllipse(QPointF(12, 12), 4.1, 4.1)
        for i in range(8):
            ang = i * math.pi / 4
            _line(
                p,
                12 + 6.9 * math.cos(ang),
                12 + 6.9 * math.sin(ang),
                12 + 9.4 * math.cos(ang),
                12 + 9.4 * math.sin(ang),
            )
    elif name in ("zoom_in", "zoom_out"):
        p.drawEllipse(QPointF(10.6, 10.6), 6.3, 6.3)
        _line(p, 15.4, 15.4, 20.0, 20.0)
        _line(p, 7.8, 10.6, 13.4, 10.6)
        if name == "zoom_in":
            _line(p, 10.6, 7.8, 10.6, 13.4)
    elif name == "info":
        p.drawEllipse(QPointF(12, 12), 8.7, 8.7)
        _line(p, 12, 11.0, 12, 16.4)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(c))
        p.drawEllipse(QPointF(12, 7.8), 1.15, 1.15)
    elif name == "warning":
        path = QPainterPath()
        path.moveTo(12, 3.4)
        path.lineTo(21.2, 19.4)
        path.quadTo(21.7, 20.4, 20.5, 20.4)
        path.lineTo(3.5, 20.4)
        path.quadTo(2.3, 20.4, 2.8, 19.4)
        path.closeSubpath()
        p.drawPath(path)
        _line(p, 12, 9.4, 12, 14.2)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(c))
        p.drawEllipse(QPointF(12, 17.2), 1.05, 1.05)
    elif name == "folder":
        path = QPainterPath()
        path.moveTo(3.4, 7.0)
        path.quadTo(3.4, 5.0, 5.4, 5.0)
        path.lineTo(9.2, 5.0)
        path.lineTo(11.3, 7.2)
        path.lineTo(18.6, 7.2)
        path.quadTo(20.6, 7.2, 20.6, 9.2)
        path.lineTo(20.6, 17.2)
        path.quadTo(20.6, 19.2, 18.6, 19.2)
        path.lineTo(5.4, 19.2)
        path.quadTo(3.4, 19.2, 3.4, 17.2)
        path.closeSubpath()
        p.drawPath(path)
    elif name == "private":
        p.drawEllipse(QPointF(7.1, 14.6), 3.3, 3.3)
        p.drawEllipse(QPointF(16.9, 14.6), 3.3, 3.3)
        path = QPainterPath()
        path.moveTo(10.3, 13.9)
        path.quadTo(12, 11.6, 13.7, 13.9)
        p.drawPath(path)
        _line(p, 3.8, 14.3, 2.4, 11.6)
        _line(p, 20.2, 14.3, 21.6, 11.6)
    elif name == "bunbungo":
        # Bunny head with two long ears — the BunBunGo mascot.
        left_ear = QPainterPath()
        left_ear.moveTo(8.4, 10.1)
        left_ear.cubicTo(6.8, 8.4, 6.2, 3.6, 7.8, 2.6)
        left_ear.cubicTo(9.6, 1.7, 10.2, 5.8, 10.6, 9.0)
        p.drawPath(left_ear)
        right_ear = QPainterPath()
        right_ear.moveTo(15.6, 10.1)
        right_ear.cubicTo(17.2, 8.4, 17.8, 3.6, 16.2, 2.6)
        right_ear.cubicTo(14.4, 1.7, 13.8, 5.8, 13.4, 9.0)
        p.drawPath(right_ear)
        p.drawEllipse(QPointF(12.0, 14.6), 6.6, 5.6)
        p.save()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(c))
        p.drawEllipse(QPointF(9.5, 13.8), 0.95, 0.95)
        p.drawEllipse(QPointF(14.5, 13.8), 0.95, 0.95)
        nose = QPainterPath()
        nose.moveTo(12.0, 16.7)
        nose.lineTo(11.1, 15.7)
        nose.lineTo(12.9, 15.7)
        nose.closeSubpath()
        p.drawPath(nose)
        p.restore()
    elif name == "minimize":
        _line(p, 6, 12, 18, 12)
    elif name == "maximize":
        _round_rect(p, 5.6, 5.6, 12.8, 12.8, 2.0)
    elif name == "restore":
        path = QPainterPath()
        path.moveTo(8.0, 5.6)
        path.lineTo(16.2, 5.6)
        path.quadTo(18.4, 5.6, 18.4, 7.8)
        path.lineTo(18.4, 16.0)
        p.drawPath(path)
        _round_rect(p, 5.6, 8.0, 10.4, 10.4, 2.0)
    elif name == "menu":
        _line(p, 4.5, 7.0, 19.5, 7.0)
        _line(p, 4.5, 12.0, 19.5, 12.0)
        _line(p, 4.5, 17.0, 15.0, 17.0)
    elif name == "arrow_right":
        _line(p, 4.5, 12, 19, 12)
        _poly(p, [(13.5, 6.6), (19, 12), (13.5, 17.4)])
    elif name == "window":
        _round_rect(p, 3.4, 4.8, 17.2, 14.4, 2.4)
        _line(p, 3.4, 9.2, 20.6, 9.2)
        _line(p, 6.6, 7.0, 6.9, 7.0)
        _line(p, 9.0, 7.0, 9.3, 7.0)
    elif name == "heart":
        path = QPainterPath()
        path.moveTo(12, 20.4)
        path.cubicTo(5.0, 15.8, 2.6, 12.6, 3.2, 9.3)
        path.cubicTo(3.8, 6.3, 7.6, 3.6, 12, 8.2)
        path.cubicTo(16.4, 3.6, 20.2, 6.3, 20.8, 9.3)
        path.cubicTo(21.4, 12.6, 19.0, 15.8, 12, 20.4)
        path.closeSubpath()
        if filled:
            p.setBrush(QBrush(c))
        p.drawPath(path)
    elif name == "sparkle":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(c))
        p.drawPath(_sparkle_path(11, 13, 7.5))
        p.drawPath(_sparkle_path(18.6, 5.6, 3.4))
    elif name == "dot":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(c))
        p.drawEllipse(QPointF(12, 12), 2.6, 2.6)
    else:
        p.drawEllipse(QPointF(12, 12), 8.0, 8.0)
    p.restore()


def icon_pixmap(name, color, size=18, dpr=2.0, filled=False, stroke=1.8):
    w = max(1, int(round(size * dpr)))
    pm = QPixmap(w, w)
    pm.fill(Qt.GlobalColor.transparent)
    pm.setDevicePixelRatio(dpr)
    p = QPainter(pm)
    paint_icon(p, name, QRectF(0, 0, size, size), color, filled=filled, stroke=stroke)
    p.end()
    return pm


def make_icon(name, color, size=18, filled=False, stroke=1.8):
    ic = QIcon()
    ic.addPixmap(icon_pixmap(name, color, size, 1.0, filled, stroke))
    ic.addPixmap(icon_pixmap(name, color, size, 2.0, filled, stroke))
    return ic


def spinner_pixmap(angle, color, size=16, dpr=2.0):
    w = max(1, int(round(size * dpr)))
    pm = QPixmap(w, w)
    pm.fill(Qt.GlobalColor.transparent)
    pm.setDevicePixelRatio(dpr)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    pen = QPen(QColor(color))
    pen.setWidthF(max(1.6, size * 0.13))
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    m = size * 0.16
    r = QRectF(m, m, size - 2 * m, size - 2 * m)
    p.translate(size / 2, size / 2)
    p.rotate(angle)
    p.translate(-size / 2, -size / 2)
    p.drawArc(r, 0, 250 * 16)
    p.end()
    return pm


def spinner_icon(angle, color, size=16):
    ic = QIcon()
    ic.addPixmap(spinner_pixmap(angle, color, size, 1.0))
    ic.addPixmap(spinner_pixmap(angle, color, size, 2.0))
    return ic


def asset_pixmap(name, width, height=None, dpr=1.0):
    """Load an asset from the assets/ directory scaled smoothly."""
    pm = QPixmap(asset_path(name))
    if pm.isNull():
        return pm
    height = height or width
    pm = pm.scaled(
        int(width * dpr),
        int(height * dpr),
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )
    pm.setDevicePixelRatio(dpr)
    return pm


def avatar_pixmap(letter, color_a, color_b, size=36, dpr=2.0):
    w = max(1, int(round(size * dpr)))
    pm = QPixmap(w, w)
    pm.fill(Qt.GlobalColor.transparent)
    pm.setDevicePixelRatio(dpr)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    grad = QLinearGradient(0, 0, size, size)
    grad.setColorAt(0.0, QColor(color_a))
    grad.setColorAt(1.0, QColor(color_b))
    p.setBrush(QBrush(grad))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawEllipse(QRectF(0.5, 0.5, size - 1, size - 1))
    p.setPen(QPen(QColor("#FFFFFF")))
    f = p.font()
    f.setPixelSize(int(size * 0.46))
    f.setBold(True)
    p.setFont(f)
    p.drawText(QRectF(0, 0, size, size), Qt.AlignmentFlag.AlignCenter, (letter or "?").upper()[:1])
    p.end()
    return pm
