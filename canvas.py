"""Desmus interactive OXY canvas.

A single QPainter-based widget: infinite pan, cursor-centred zoom, adaptive
antialiased sampling, inequalities, derivatives, key points and live hover.
"""
from __future__ import annotations

import math

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetricsF,
    QImage,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
    QTransform,
)
from PySide6.QtWidgets import QWidget

from engine import Expression, Parameter

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg": "#0a0e13",
        "panel": "#0f141b",
        "panel_alt": "#131a23",
        "input": "#0b1017",
        "border": "#222e3c",
        "text": "#93a6ba",
        "bright": "#e6f0fa",
        "muted": "#5d7187",
        "accent": "#3ddc97",
        "accent_dim": "#1e6b53",
        "grid": "#1c2733",
        "minor": "#141d27",
        "axis": "#5f7488",
        "cross": "#7c93a8",
        "hover_bg": "#101922",
        "hover_border": "#2f4256",
        "danger": "#ff6b6b",
    },
    "light": {
        "bg": "#fbfcfe",
        "panel": "#f3f6fa",
        "panel_alt": "#ffffff",
        "input": "#ffffff",
        "border": "#dbe3ec",
        "text": "#5c6d80",
        "bright": "#16202b",
        "muted": "#8798a9",
        "accent": "#0f9d6b",
        "accent_dim": "#bfe9d9",
        "grid": "#dfe6ef",
        "minor": "#eef2f7",
        "axis": "#9aa8b8",
        "cross": "#7a8b9c",
        "hover_bg": "#ffffff",
        "hover_border": "#cfdae6",
        "danger": "#d64545",
    },
}

_DERIVATIVE_DASH = [3.0, 3.0]


def _format_tick(value: float, step: float) -> str:
    if not math.isfinite(value):
        return ""
    if abs(value) < step * 1e-6:
        return "0"
    text = f"{value:.6g}"
    if text in ("-0", "-0.0"):
        return "0"
    return text


def _format_value(value: float) -> str:
    if not math.isfinite(value):
        return "—"
    if value == 0:
        return "0"
    if abs(value) >= 1e6 or abs(value) < 1e-4:
        return f"{value:.4e}"
    text = f"{value:.4f}".rstrip("0").rstrip(".")
    return text or "0"


class GraphCanvas(QWidget):
    hoverChanged = Signal(str)
    viewChanged = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setMinimumSize(520, 400)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self.expressions: list[Expression] = []
        self.params: dict[str, Parameter] = {}
        self.theme_name = "dark"
        self.show_grid = True
        self.show_labels = True
        self.show_keypoints = True

        self.cx = 0.0
        self.cy = 0.0
        self.scale = 72.0
        self._render_scale = 1.0

        self._drag: tuple[QPointF, float, float] | None = None
        self._mouse: QPointF | None = None
        self._snap: dict | None = None
        self._keypoints: list[tuple[float, float, str, str]] = []
        self._cache: QPixmap | None = None
        self._cache_view: tuple[float, float, float] | None = None
        self._scene_dirty = True
        self._fast = False

        self.kp_labels = {
            "root": "root",
            "extremum": "extremum",
            "intersection": "intersection",
            "y_intercept": "y-intercept",
        }
        self.coords_format = "x: {x}   y: {y}"

        self._tick_font = QFont()
        self._tick_font.setPointSizeF(8.5)
        self._value_font = QFont()
        self._value_font.setPointSizeF(9.0)

        self._kp_timer = QTimer(self)
        self._kp_timer.setSingleShot(True)
        self._kp_timer.setInterval(130)
        self._kp_timer.timeout.connect(self._rebuild_keypoints)

        self._quality_timer = QTimer(self)
        self._quality_timer.setSingleShot(True)
        self._quality_timer.setInterval(150)
        self._quality_timer.timeout.connect(self._finish_fast)

        self._refresh_timer = QTimer(self)
        self._refresh_timer.setInterval(110)
        self._refresh_timer.timeout.connect(self._refresh_while_fast)

    # --------------------------------------------------------------- state
    def param_values(self) -> dict[str, float]:
        return {name: param.value for name, param in self.params.items()}

    def bounds(self) -> tuple[float, float, float, float]:
        half_w = self.width() / (2.0 * self.scale)
        half_h = self.height() / (2.0 * self.scale)
        return self.cx - half_w, self.cx + half_w, self.cy - half_h, self.cy + half_h

    def view_state(self) -> dict[str, float]:
        xmin, xmax, ymin, ymax = self.bounds()
        return {"xmin": xmin, "xmax": xmax, "ymin": ymin, "ymax": ymax, "scale": self.scale}

    def set_view(self, xmin: float, xmax: float, ymin: float, ymax: float) -> None:
        if not (xmax > xmin and ymax > ymin):
            return
        self.cx = (xmin + xmax) / 2.0
        self.cy = (ymin + ymax) / 2.0
        self.scale = max(1e-6, min(5e6, self.width() / max(1e-9, xmax - xmin)))
        self._fast = False
        self._quality_timer.stop()
        self._refresh_hover()
        self._schedule_keypoints()
        self.invalidate()
        self.viewChanged.emit()

    def reset_view(self) -> None:
        self.cx = 0.0
        self.cy = 0.0
        self.scale = 72.0
        self._fast = False
        self._quality_timer.stop()
        self._refresh_hover()
        self._schedule_keypoints()
        self.invalidate()
        self.viewChanged.emit()

    def refresh(self, keypoints: bool = True) -> None:
        if keypoints:
            self._schedule_keypoints()
        self._fast = True
        self._quality_timer.start()
        self._scene_dirty = True
        self.update()

    def set_theme(self, name: str) -> None:
        self.theme_name = name if name in THEMES else "dark"
        self.invalidate()

    def invalidate(self) -> None:
        self._scene_dirty = True
        self.update()

    def _touch(self) -> None:
        """Start fast interaction mode.

        The cached scene is reused and transformed while panning/zooming, so
        each frame is a single pixmap blit. A full-quality scene is rebuilt a
        moment after interaction stops.
        """
        self._fast = True
        self._quality_timer.start()
        if not self._refresh_timer.isActive():
            self._refresh_timer.start()
        self.update()

    def _refresh_while_fast(self) -> None:
        """Rebuild the cached scene occasionally so panning/zooming never
        exposes large empty margins around the transformed stale pixmap."""
        if not self._fast:
            self._refresh_timer.stop()
            return
        if self._cache_view is None:
            self._scene_dirty = True
            self.update()
            return
        ccx, ccy, cscale = self._cache_view
        drift = max(abs(self.cx - ccx), abs(self.cy - ccy)) * self.scale
        zoom_ratio = self.scale / max(1e-12, cscale)
        if drift > 60.0 or not 0.75 <= zoom_ratio <= 1.34:
            self._scene_dirty = True
            self.update()

    def _finish_fast(self) -> None:
        self._fast = False
        self._refresh_timer.stop()
        self._scene_dirty = True
        self.update()

    def _schedule_keypoints(self) -> None:
        if self.show_keypoints:
            self._kp_timer.start()
        else:
            self._keypoints = []

    # ---------------------------------------------------------- coordinates
    def to_screen(self, x: float, y: float) -> QPointF:
        return QPointF(
            (x - self.cx) * self.scale + self.width() / 2.0,
            self.height() / 2.0 - (y - self.cy) * self.scale,
        )

    def to_world(self, point: QPointF) -> tuple[float, float]:
        return (
            self.cx + (point.x() - self.width() / 2.0) / self.scale,
            self.cy + (self.height() / 2.0 - point.y()) / self.scale,
        )

    def _pixel_y(self, ys) -> np.ndarray:
        ys = np.asarray(ys, dtype=float)
        return self.height() / 2.0 - (ys - self.cy) * self.scale

    # ----------------------------------------------------------- key points
    def _rebuild_keypoints(self) -> None:
        points: list[tuple[float, float, str, str]] = []
        if not self.show_keypoints:
            self._keypoints = []
            return
        xmin, xmax, _, _ = self.bounds()
        values = self.param_values()
        expressions = [
            ex for ex in self.expressions if ex.visible and ex.valid and ex.kind != "point"
        ]
        for expression in expressions:
            if len(points) > 140:
                break
            try:
                roots = expression.roots(values, xmin, xmax, 700)
            except Exception:
                roots = []
            for root in roots[:40]:
                points.append((root, 0.0, "root", expression.color))
            if xmin <= 0.0 <= xmax:
                y0 = expression.value_at(0.0, values)
                if y0 is not None:
                    points.append((0.0, y0, "y_intercept", expression.color))
            if expression.dfunc is not None:
                try:
                    extrema = expression.extrema(values, xmin, xmax, 700)
                except Exception:
                    extrema = []
                for ex_x, ex_y in extrema[:24]:
                    points.append((ex_x, ex_y, "extremum", expression.color))

        functions = [ex for ex in expressions if ex.kind == "function"]
        for index, first in enumerate(functions):
            for second in functions[index + 1:]:
                if len(points) > 220:
                    break
                try:
                    hits = first.intersections(second, values, xmin, xmax, 600)
                except Exception:
                    hits = []
                for hit_x, hit_y in hits[:20]:
                    points.append((hit_x, hit_y, "intersection", first.color))

        self._keypoints = points
        self.invalidate()

    # ------------------------------------------------------------- painting
    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        self._ensure_cache()
        theme = THEMES[self.theme_name]
        painter.fillRect(self.rect(), QColor(theme["bg"]))
        if self._cache is not None:
            if self._fast and not self._scene_dirty:
                painter.setTransform(self._cache_transform())
            painter.drawPixmap(0, 0, self._cache)
            painter.resetTransform()
        if self._mouse is not None:
            self._draw_hover(painter, theme)
        painter.end()

    def _cache_transform(self) -> QTransform:
        """Map the cached scene rendered at an older viewport onto the current one."""
        if self._cache_view is None:
            return QTransform()
        ccx, ccy, cscale = self._cache_view
        factor = self.scale / max(1e-12, cscale)
        tx = self.width() / 2.0 * (1.0 - factor) + (ccx - self.cx) * self.scale
        ty = self.height() / 2.0 * (1.0 - factor) + (self.cy - ccy) * self.scale
        return QTransform(factor, 0.0, 0.0, factor, tx, ty)

    def _ensure_cache(self) -> None:
        ratio = max(1.0, self.devicePixelRatioF())
        width = max(1, int(self.width() * ratio))
        height = max(1, int(self.height() * ratio))
        if (
            self._cache is None
            or self._cache.width() != width
            or self._cache.height() != height
            or abs(self._cache.devicePixelRatio() - ratio) > 1e-3
        ):
            self._cache = QPixmap(width, height)
            self._cache.setDevicePixelRatio(ratio)
            self._scene_dirty = True
        if not self._scene_dirty:
            return
        self._cache.fill(QColor(THEMES[self.theme_name]["bg"]))
        painter = QPainter(self._cache)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        self._draw_scene(painter)
        painter.end()
        self._scene_dirty = False
        self._cache_view = (self.cx, self.cy, self.scale)

    def _draw_scene(self, painter: QPainter) -> None:
        theme = THEMES[self.theme_name]
        painter.fillRect(self.rect(), QColor(theme["bg"]))
        if self.show_grid:
            self._draw_grid(painter, theme)
        self._draw_axes(painter, theme)

        painter.save()
        painter.setClipRect(self.rect())
        values = self.param_values()
        for expression in self.expressions:
            if not expression.visible or not expression.valid:
                continue
            try:
                if expression.kind == "point":
                    self._draw_point(painter, expression, values, theme)
                elif expression.kind == "ineq":
                    self._draw_inequality(painter, expression, values)
                else:
                    self._draw_function(painter, expression, values)
            except Exception:
                continue
        painter.restore()

        if self.show_keypoints:
            self._draw_keypoints(painter, theme)

    def _paint(self, painter: QPainter, exporting: bool) -> None:
        self._draw_scene(painter)
        if not exporting and self._mouse is not None:
            self._draw_hover(painter, THEMES[self.theme_name])

    def _nice_step(self, target_px: float) -> float:
        raw = max(1e-12, target_px / self.scale)
        magnitude = 10.0 ** math.floor(math.log10(raw))
        normalized = raw / magnitude
        if normalized < 1.5:
            step = 1.0
        elif normalized < 3.5:
            step = 2.0
        elif normalized < 7.5:
            step = 5.0
        else:
            step = 10.0
        return magnitude * step

    def _grid_path(self, step: float, xmin, xmax, ymin, ymax, rect: QRectF) -> QPainterPath:
        path = QPainterPath()
        start = math.ceil(xmin / step)
        end = math.floor(xmax / step)
        if 0 <= end - start <= 4000:
            for i in range(start, end + 1):
                value = i * step
                if abs(value) < step * 1e-9:
                    continue
                px = (value - xmin) / (xmax - xmin) * rect.width()
                path.moveTo(px, 0.0)
                path.lineTo(px, rect.height())
        start = math.ceil(ymin / step)
        end = math.floor(ymax / step)
        if 0 <= end - start <= 4000:
            for i in range(start, end + 1):
                value = i * step
                if abs(value) < step * 1e-9:
                    continue
                py = (ymax - value) / (ymax - ymin) * rect.height()
                path.moveTo(0.0, py)
                path.lineTo(rect.width(), py)
        return path

    def _draw_grid(self, painter: QPainter, theme: dict[str, str]) -> None:
        xmin, xmax, ymin, ymax = self.bounds()
        major = self._nice_step(92.0)
        minor = major / 5.0
        rect = self.rect()

        if minor * self.scale >= 7.0:
            painter.setPen(QPen(QColor(theme["minor"]), 1.0))
            painter.drawPath(self._grid_path(minor, xmin, xmax, ymin, ymax, rect))
        painter.setPen(QPen(QColor(theme["grid"]), 1.0))
        painter.drawPath(self._grid_path(major, xmin, xmax, ymin, ymax, rect))

    def _draw_axes(self, painter: QPainter, theme: dict[str, str]) -> None:
        xmin, xmax, ymin, ymax = self.bounds()
        rect = self.rect()
        major = self._nice_step(92.0)
        axis_color = QColor(theme["axis"])
        painter.setFont(self._tick_font)

        x_axis_visible = ymin <= 0.0 <= ymax
        y_axis_visible = xmin <= 0.0 <= xmax
        axis_y_px = (ymax - 0.0) / (ymax - ymin) * rect.height()
        axis_x_px = (0.0 - xmin) / (xmax - xmin) * rect.width()

        if x_axis_visible:
            painter.setPen(QPen(axis_color, 1.35))
            painter.drawLine(QPointF(0, axis_y_px), QPointF(rect.width(), axis_y_px))
        if y_axis_visible:
            painter.setPen(QPen(axis_color, 1.35))
            painter.drawLine(QPointF(axis_x_px, 0), QPointF(axis_x_px, rect.height()))

        if not self.show_labels:
            return

        label_color = QColor(theme["text"])
        painter.setPen(QPen(label_color, 1.0))

        # X tick labels
        start = math.ceil(xmin / major)
        end = math.floor(xmax / major)
        if 0 <= end - start <= 300:
            for i in range(start, end + 1):
                value = i * major
                if abs(value) < major * 1e-9:
                    continue
                px = (value - xmin) / (xmax - xmin) * rect.width()
                if x_axis_visible:
                    ly = axis_y_px + 4
                    if ly + 14 > rect.height():
                        ly = axis_y_px - 18
                    painter.drawLine(
                        QPointF(px, axis_y_px - 3), QPointF(px, axis_y_px + 3)
                    )
                    painter.drawText(
                        QRectF(px - 45, ly, 90, 14),
                        Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
                        _format_tick(value, major),
                    )
                else:
                    ly = rect.height() - 17
                    painter.drawText(
                        QRectF(px - 45, ly, 90, 14),
                        Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
                        _format_tick(value, major),
                    )

        # Y tick labels
        start = math.ceil(ymin / major)
        end = math.floor(ymax / major)
        if 0 <= end - start <= 300:
            for i in range(start, end + 1):
                value = i * major
                if abs(value) < major * 1e-9:
                    continue
                py = (ymax - value) / (ymax - ymin) * rect.height()
                if y_axis_visible:
                    lx = axis_x_px - 8
                    align = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                    if lx < 60:
                        lx = axis_x_px + 8
                        align = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
                    painter.drawLine(
                        QPointF(axis_x_px - 3, py), QPointF(axis_x_px + 3, py)
                    )
                else:
                    lx = 8
                    align = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
                painter.drawText(
                    QRectF(lx - 90, py - 8, 90, 16), align, _format_tick(value, major)
                )

        painter.setFont(self._value_font)
        painter.setPen(QPen(QColor(theme["muted"]), 1.0))
        if x_axis_visible:
            painter.drawText(QPointF(rect.width() - 16, axis_y_px - 8), "x")
        if y_axis_visible:
            painter.drawText(QPointF(axis_x_px + 7, 16), "y")

    # -------------------------------------------------------------- sampling
    def _sample(self, expression: Expression, values, derivative: bool = False):
        xmin, xmax, _, _ = self.bounds()
        fast = self._fast
        density = 0.38 if fast else 1.0
        base = int(self.width() * density * self._render_scale)
        count = max(280, min(3200, base))
        xs = np.linspace(xmin, xmax, count)
        if derivative:
            ys = expression.eval_derivative(xs, values)
        else:
            ys = expression.eval_array(xs, values)
        if fast:
            return xs, ys

        for _ in range(2):
            if len(xs) >= 4600:
                break
            mids = (xs[:-1] + xs[1:]) * 0.5
            if derivative:
                y_mid = expression.eval_derivative(mids, values)
            else:
                y_mid = expression.eval_array(mids, values)
            p0 = self._pixel_y(ys[:-1])
            p1 = self._pixel_y(ys[1:])
            pm = self._pixel_y(y_mid)
            valid = np.isfinite(p0) & np.isfinite(p1) & np.isfinite(pm)
            if not valid.any():
                break
            deviation = np.where(valid, np.abs(pm - (p0 + p1) * 0.5), -1.0)
            refine = valid & (deviation > 1.0)
            if not refine.any():
                break
            merged_x = np.empty(len(xs) + len(mids))
            merged_x[0::2] = xs
            merged_x[1::2] = mids
            merged_y = np.empty(len(xs) + len(mids))
            merged_y[0::2] = ys
            merged_y[1::2] = y_mid
            keep = np.ones(len(merged_x), dtype=bool)
            keep[1::2] = refine
            xs, ys = merged_x[keep], merged_y[keep]
        return xs, ys

    def _segments(self, xs, ys):
        width = self.width()
        height = max(1, self.height())
        xmin, xmax, _, _ = self.bounds()
        px = (np.asarray(xs, dtype=float) - xmin) / max(1e-12, xmax - xmin) * width
        py = self._pixel_y(ys)
        finite = np.isfinite(py)
        limit = 4.0 * height
        segments: list[list[int]] = []
        current: list[int] = []
        for index in range(len(px)):
            if not finite[index]:
                if current:
                    segments.append(current)
                    current = []
                continue
            if current and abs(py[index] - py[current[-1]]) > limit:
                segments.append(current)
                current = []
            current.append(index)
        if current:
            segments.append(current)
        py = np.clip(py, -limit, limit * 1.3)
        return px, py, segments

    @staticmethod
    def _polylines(px, py, segments) -> list[QPolygonF]:
        polylines: list[QPolygonF] = []
        for segment in segments:
            if len(segment) < 2:
                continue
            points = [QPointF(float(px[i]), float(py[i])) for i in segment]
            polylines.append(QPolygonF(points))
        return polylines

    def _clipped_polylines(self, px, py, segments) -> list[QPolygonF]:
        """Clip polylines to a small margin around the viewport.

        Curves often shoot far off-screen. Drawing those huge off-screen
        strokes (and especially dashing them) dominates paint time, so each
        segment is clipped with Liang-Barsky before it reaches QPainter.
        """
        margin = 24.0
        left, right = -margin, self.width() + margin
        top, bottom = -margin, self.height() + margin
        polylines: list[QPolygonF] = []
        for segment in segments:
            if len(segment) < 2:
                continue
            xs = px[segment].astype(float)
            ys = py[segment].astype(float)
            x0, y0 = xs[:-1], ys[:-1]
            dx, dy = xs[1:] - x0, ys[1:] - y0
            t0 = np.zeros(len(xs) - 1)
            t1 = np.ones(len(xs) - 1)
            valid = np.ones(len(xs) - 1, dtype=bool)
            for p, q in (
                (-dx, x0 - left),
                (dx, right - x0),
                (-dy, y0 - top),
                (dy, bottom - y0),
            ):
                parallel = np.abs(p) < 1e-12
                valid &= ~(parallel & (q < 0.0))
                with np.errstate(divide="ignore", invalid="ignore"):
                    t = q / p
                valid &= ~(np.abs(p) >= 1e-12) | np.isfinite(t)
                t0 = np.where((~parallel) & (p < 0.0), np.maximum(t0, t), t0)
                t1 = np.where((~parallel) & (p > 0.0), np.minimum(t1, t), t1)
            valid &= t0 <= t1
            ax, ay = x0 + t0 * dx, y0 + t0 * dy
            bx, by = x0 + t1 * dx, y0 + t1 * dy

            current: list[QPointF] = []
            for index in range(len(valid)):
                if not valid[index]:
                    if len(current) > 1:
                        polylines.append(QPolygonF(current))
                    current = []
                    continue
                start = QPointF(float(ax[index]), float(ay[index]))
                end = QPointF(float(bx[index]), float(by[index]))
                if current and abs(current[-1].x() - start.x()) < 1e-6 and abs(
                    current[-1].y() - start.y()
                ) < 1e-6:
                    current.append(end)
                else:
                    if len(current) > 1:
                        polylines.append(QPolygonF(current))
                    current = [start, end]
            if len(current) > 1:
                polylines.append(QPolygonF(current))
        return polylines

    def _pen(self, color: str, width: float, alpha: int = 255, dashed: bool = False) -> QPen:
        qcolor = QColor(color)
        qcolor.setAlpha(alpha)
        pen = QPen(qcolor, width)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        if dashed:
            pen.setStyle(Qt.PenStyle.DashLine)
            pen.setDashPattern([5.0, 4.0])
        return pen

    # --------------------------------------------------------------- curves
    def _draw_function(self, painter: QPainter, expression: Expression, values) -> None:
        xs, ys = self._sample(expression, values)
        px, py, segments = self._segments(xs, ys)
        polylines = self._clipped_polylines(px, py, segments)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(
            self._pen(
                expression.color,
                2.15,
                dashed=expression.style == "dashed",
            )
        )
        for polyline in polylines:
            painter.drawPolyline(polyline)

        if expression.show_deriv and expression.dfunc is not None:
            xs_d, ys_d = self._sample(expression, values, derivative=True)
            px_d, py_d, segments_d = self._segments(xs_d, ys_d)
            pen = self._pen(expression.color, 1.35, alpha=165, dashed=True)
            pen.setDashPattern(_DERIVATIVE_DASH)
            painter.setPen(pen)
            for polyline in self._clipped_polylines(px_d, py_d, segments_d):
                painter.drawPolyline(polyline)

    def _draw_inequality(self, painter: QPainter, expression: Expression, values) -> None:
        xs, ys = self._sample(expression, values)
        px, py, segments = self._segments(xs, ys)
        height = self.height()
        below = expression.relation in ("<", "<=")
        edge = height + 2.0 if below else -2.0

        fill = QPainterPath()
        for segment in segments:
            if len(segment) < 2:
                continue
            fill.moveTo(px[segment[0]], edge)
            for index in segment:
                fill.lineTo(px[index], py[index])
            fill.lineTo(px[segment[-1]], edge)
            fill.closeSubpath()

        shade = QColor(expression.color)
        shade.setAlpha(44)
        painter.fillPath(fill, shade)

        painter.setBrush(Qt.BrushStyle.NoBrush)
        pen = self._pen(expression.color, 1.7, alpha=225, dashed=expression.style == "dashed")
        painter.setPen(pen)
        for polyline in self._clipped_polylines(px, py, segments):
            painter.drawPolyline(polyline)

    def _draw_point(self, painter: QPainter, expression: Expression, values, theme) -> None:
        point = expression.point_xy(values)
        if point is None:
            return
        x, y = point
        pos = self.to_screen(x, y)
        if not (-40 <= pos.x() <= self.width() + 40 and -40 <= pos.y() <= self.height() + 40):
            return
        painter.setPen(QPen(QColor(theme["bg"]), 2.0))
        painter.setBrush(QColor(expression.color))
        painter.drawEllipse(pos, 5.2, 5.2)
        painter.setFont(self._value_font)
        painter.setPen(QPen(QColor(theme["bright"]), 1.0))
        text = f"({_format_value(x)}, {_format_value(y)})"
        painter.drawText(QPointF(pos.x() + 9, pos.y() - 8), text)

    def _draw_keypoints(self, painter: QPainter, theme: dict[str, str]) -> None:
        xmin, xmax, ymin, ymax = self.bounds()
        seen: set[tuple[int, int]] = set()
        painter.setBrush(QColor(theme["bg"]))
        count = 0
        for x, y, kind, color in self._keypoints:
            if not (xmin <= x <= xmax and ymin <= y <= ymax):
                continue
            pos = self.to_screen(x, y)
            key = (round(pos.x()), round(pos.y()))
            if key in seen:
                continue
            seen.add(key)
            painter.setPen(QPen(QColor(color), 1.5))
            painter.drawEllipse(pos, 2.8, 2.8)
            count += 1
            if count >= 120:
                break

    # ---------------------------------------------------------------- hover
    def _refresh_hover(self) -> None:
        if self._mouse is None:
            return
        self._update_hover(self._mouse)

    def _update_hover(self, point: QPointF) -> None:
        self._mouse = point
        if self._drag is not None:
            self._snap = None
            wx, wy = self.to_world(point)
            self.hoverChanged.emit(
                self.coords_format.format(x=_format_value(wx), y=_format_value(wy))
            )
            self.update()
            return

        wx, wy = self.to_world(point)
        best_distance = 18.0
        best: dict | None = None

        for x, y, kind, color in self._keypoints:
            pos = self.to_screen(x, y)
            distance = math.hypot(pos.x() - point.x(), pos.y() - point.y())
            if distance < min(13.0, best_distance):
                best_distance = distance
                best = {"x": x, "y": y, "kind": kind, "color": color}

        keypoint_priority = best is not None and best_distance < 10.0
        if not keypoint_priority:
            values = self.param_values()
            for expression in self.expressions:
                if not expression.visible or not expression.valid:
                    continue
                if expression.kind == "point":
                    xy = expression.point_xy(values)
                    if xy is None:
                        continue
                    pos = self.to_screen(*xy)
                    distance = math.hypot(pos.x() - point.x(), pos.y() - point.y())
                    if distance < best_distance:
                        best_distance = distance
                        best = {
                            "x": xy[0],
                            "y": xy[1],
                            "kind": "curve",
                            "color": expression.color,
                        }
                    continue
                y = expression.value_at(wx, values)
                if y is None:
                    continue
                py = self._pixel_y(np.array([y]))[0]
                distance = abs(py - point.y())
                if distance < best_distance and math.isfinite(distance):
                    best_distance = distance
                    best = {"x": wx, "y": y, "kind": "curve", "color": expression.color}

        self._snap = best
        if best is None:
            text = self.coords_format.format(x=_format_value(wx), y=_format_value(wy))
        else:
            text = self.coords_format.format(
                x=_format_value(best["x"]), y=_format_value(best["y"])
            )
            if best["kind"] in self.kp_labels:
                text += "   ·   " + self.kp_labels[best["kind"]]
        self.hoverChanged.emit(text)
        self.update()

    def _draw_hover(self, painter: QPainter, theme: dict[str, str]) -> None:
        point = self._mouse
        if point is None:
            return
        if self._snap is not None:
            focus = self.to_screen(self._snap["x"], self._snap["y"])
        else:
            focus = point

        cross_color = QColor(theme["cross"])
        cross_color.setAlpha(150)
        cross_pen = QPen(cross_color)
        cross_pen.setStyle(Qt.PenStyle.DashLine)
        cross_pen.setDashPattern([3.0, 4.0])
        painter.setPen(cross_pen)
        painter.drawLine(QPointF(focus.x(), 0), QPointF(focus.x(), self.height()))
        painter.drawLine(QPointF(0, focus.y()), QPointF(self.width(), focus.y()))

        if self._snap is not None:
            ring = QColor(self._snap["color"])
            ring.setAlpha(230)
            painter.setPen(QPen(ring, 1.7))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(focus, 6.5, 6.5)

        wx, wy = self.to_world(focus)
        text = f"{_format_value(wx)}, {_format_value(wy)}"
        if self._snap is not None and self._snap["kind"] in self.kp_labels:
            text += f"  ·  {self.kp_labels[self._snap['kind']]}"

        painter.setFont(self._value_font)
        metrics = QFontMetricsF(self._value_font)
        pad = 7.0
        width = metrics.horizontalAdvance(text) + pad * 2
        height = metrics.height() + pad * 1.4
        left = focus.x() + 14
        top = focus.y() - height - 14
        if left + width > self.width() - 4:
            left = focus.x() - width - 14
        if top < 4:
            top = focus.y() + 14
        left = max(4.0, min(left, self.width() - width - 4))
        top = max(4.0, min(top, self.height() - height - 4))
        box = QRectF(left, top, width, height)
        painter.setPen(QPen(QColor(theme["hover_border"]), 1.0))
        painter.setBrush(QColor(theme["hover_bg"]))
        painter.drawRoundedRect(box, 7, 7)
        painter.setPen(QPen(QColor(theme["bright"]), 1.0))
        painter.drawText(box.adjusted(pad, 2, -pad, 0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, text)

    # --------------------------------------------------------------- events
    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._refresh_hover()
        self._schedule_keypoints()
        self.invalidate()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag = (event.position(), self.cx, self.cy)
            self._snap = None
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            self._touch()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        position = event.position()
        if self._drag is not None:
            start, start_cx, start_cy = self._drag
            self.cx = start_cx - (position.x() - start.x()) / self.scale
            self.cy = start_cy + (position.y() - start.y()) / self.scale
            self._mouse = position
            self._snap = None
            wx, wy = self.to_world(position)
            self.hoverChanged.emit(
                self.coords_format.format(x=_format_value(wx), y=_format_value(wy))
            )
            self._schedule_keypoints()
            self.viewChanged.emit()
            self._touch()
            return
        self._update_hover(position)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._drag is not None:
            self._drag = None
            self.setCursor(Qt.CursorShape.CrossCursor)
            self._refresh_hover()
            self._finish_fast()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def leaveEvent(self, event) -> None:
        self._mouse = None
        self._snap = None
        self.hoverChanged.emit("")
        self.update()
        super().leaveEvent(event)

    def wheelEvent(self, event) -> None:
        point = event.position()
        wx, wy = self.to_world(point)
        delta = event.angleDelta().y()
        if delta == 0:
            delta = event.pixelDelta().y() * 3.0
        if delta == 0:
            return
        factor = math.exp(delta * 0.0016)
        new_scale = min(5e6, max(1e-4, self.scale * factor))
        if abs(new_scale - self.scale) < 1e-9:
            return
        self.scale = new_scale
        self.cx = wx - (point.x() - self.width() / 2.0) / self.scale
        self.cy = wy - (self.height() / 2.0 - point.y()) / self.scale
        self._refresh_hover()
        self._schedule_keypoints()
        self.viewChanged.emit()
        self._touch()
        event.accept()

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_R and not (event.modifiers() & Qt.KeyboardModifier.ControlModifier):
            self.reset_view()
            event.accept()
            return
        super().keyPressEvent(event)

    # --------------------------------------------------------------- export
    def render_image(self, factor: float = 2.0) -> QImage:
        factor = max(1.0, min(4.0, factor))
        width = max(1, int(self.width() * factor))
        height = max(1, int(self.height() * factor))
        image = QImage(width, height, QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(QColor(THEMES[self.theme_name]["bg"]))
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        painter.scale(factor, factor)
        previous = self._render_scale
        previous_fast = self._fast
        self._render_scale = factor
        self._fast = False
        try:
            self._paint(painter, exporting=True)
        finally:
            self._render_scale = previous
            self._fast = previous_fast
            painter.end()
        return image
