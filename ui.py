"""Desmus desktop UI.

Sidebar of expressions, auto-generated parameter sliders with animation,
EN/RU translations, settings, PNG export and JSON workspaces.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QPointF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QIcon,
    QPainter,
    QPainterPath,
    QPalette,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from canvas import THEMES, GraphCanvas
from engine import (
    DEFAULT_COLORS,
    PRESETS,
    Expression,
    Parameter,
    collect_parameters,
)

LANG = "en"

TRANSLATIONS: dict[str, dict[str, str]] = {
    "en": {
        "app_title": "Desmus",
        "tagline": "Interactive 2D graphing & function explorer",
        "expressions": "Expressions",
        "parameters": "Parameters",
        "add_expr": "Add expression",
        "presets": "Presets",
        "export_png": "Export PNG",
        "save_ws": "Save",
        "load_ws": "Load",
        "settings": "Settings",
        "reset_view": "Reset view",
        "no_params": "Parameters appear here automatically when you use letters such as a, b or k.",
        "empty_expr": "y = f(x), (x, y) or y < f(x)",
        "visibility": "Show / hide",
        "color": "Color",
        "choose_color": "Choose a color",
        "derivative": "Plot derivative f′(x)",
        "style_solid": "Solid line",
        "style_dashed": "Dashed line",
        "delete": "Delete",
        "min": "min",
        "max": "max",
        "step": "step",
        "play": "Animate parameter",
        "pause": "Pause animation",
        "language": "Language",
        "output_dir": "Output folder",
        "browse": "Browse…",
        "show_grid": "Show grid",
        "show_labels": "Show axis labels",
        "theme": "Theme",
        "dark": "Dark",
        "light": "Light",
        "close": "Close",
        "settings_title": "Desmus settings",
        "png_saved": "PNG saved: {path}",
        "ws_saved": "Workspace saved: {path}",
        "ws_loaded": "Workspace loaded: {path}",
        "error_title": "Desmus error",
        "save_png_title": "Export graph as PNG",
        "save_ws_title": "Save workspace",
        "load_ws_title": "Open workspace",
        "png_filter": "PNG image (*.png)",
        "json_filter": "Desmus workspace (*.json)",
        "folder_title": "Choose output folder",
        "zoom": "zoom: {value} px/unit",
        "coords": "x: {x}   y: {y}",
        "root": "root",
        "extremum": "extremum",
        "intersection": "intersection",
        "y_intercept": "y-intercept",
        "preset_trig": "Trigonometric · sin(x)",
        "preset_poly": "Cubic polynomial",
        "preset_gauss": "Gaussian bell",
        "preset_wave": "Damped wave",
        "preset_rational": "Rational function",
        "preset_param": "Animated parameters",
        "preset_ineq": "Inequality shading",
        "preset_point": "Explicit point",
        "parameters_in_expr": "parameters: {names}",
        "invalid_workspace": "This file is not a valid Desmus workspace.",
        "output_failed": "Could not create the output folder:\n{path}",
        "save_failed": "Could not save the file:\n{path}",
        "load_failed": "Could not read the workspace:\n{error}",
        "empty_workspace": "The workspace contains no expressions.",
    },
    "ru": {
        "app_title": "Desmus",
        "tagline": "Интерактивный графический калькулятор 2D",
        "expressions": "Выражения",
        "parameters": "Параметры",
        "add_expr": "Добавить выражение",
        "presets": "Примеры",
        "export_png": "Экспорт PNG",
        "save_ws": "Сохранить",
        "load_ws": "Загрузить",
        "settings": "Настройки",
        "reset_view": "Сбросить вид",
        "no_params": "Параметры появятся здесь автоматически, если использовать буквы a, b или k.",
        "empty_expr": "y = f(x), (x, y) или y < f(x)",
        "visibility": "Показать / скрыть",
        "color": "Цвет",
        "choose_color": "Выбрать цвет",
        "derivative": "Показать производную f′(x)",
        "style_solid": "Сплошная линия",
        "style_dashed": "Пунктирная линия",
        "delete": "Удалить",
        "min": "мин",
        "max": "макс",
        "step": "шаг",
        "play": "Анимация параметра",
        "pause": "Пауза",
        "language": "Язык",
        "output_dir": "Папка сохранения",
        "browse": "Обзор…",
        "show_grid": "Показывать сетку",
        "show_labels": "Показывать подписи осей",
        "theme": "Тема",
        "dark": "Тёмная",
        "light": "Светлая",
        "close": "Закрыть",
        "settings_title": "Настройки Desmus",
        "png_saved": "PNG сохранён: {path}",
        "ws_saved": "Рабочая область сохранена: {path}",
        "ws_loaded": "Рабочая область загружена: {path}",
        "error_title": "Ошибка Desmus",
        "save_png_title": "Экспорт графика в PNG",
        "save_ws_title": "Сохранить рабочую область",
        "load_ws_title": "Открыть рабочую область",
        "png_filter": "Изображение PNG (*.png)",
        "json_filter": "Рабочая область Desmus (*.json)",
        "folder_title": "Выберите папку сохранения",
        "zoom": "масштаб: {value} px/ед.",
        "coords": "x: {x}   y: {y}",
        "root": "корень",
        "extremum": "экстремум",
        "intersection": "пересечение",
        "y_intercept": "пересечение с Oy",
        "preset_trig": "Тригонометрия · sin(x)",
        "preset_poly": "Кубический многочлен",
        "preset_gauss": "Гауссиана",
        "preset_wave": "Затухающая волна",
        "preset_rational": "Рациональная функция",
        "preset_param": "Анимированные параметры",
        "preset_ineq": "Закраска неравенства",
        "preset_point": "Точка",
        "parameters_in_expr": "параметры: {names}",
        "invalid_workspace": "Этот файл не является рабочей областью Desmus.",
        "output_failed": "Не удалось создать папку сохранения:\n{path}",
        "save_failed": "Не удалось сохранить файл:\n{path}",
        "load_failed": "Не удалось прочитать рабочую область:\n{error}",
        "empty_workspace": "В рабочей области нет выражений.",
    },
}


def t(key: str, **kwargs) -> str:
    table = TRANSLATIONS.get(LANG, TRANSLATIONS["en"])
    text = table.get(key, TRANSLATIONS["en"].get(key, key))
    if kwargs:
        try:
            return text.format(**kwargs)
        except (KeyError, ValueError):
            return text
    return text


def stylesheet(theme: str) -> str:
    c = THEMES.get(theme, THEMES["dark"])
    return f"""
    * {{ outline: none; }}
    QMainWindow, QWidget#root {{ background: {c['bg']}; color: {c['text']}; }}
    QFrame#header {{ background: {c['panel']}; border-bottom: 1px solid {c['border']}; }}
    QFrame#sidebar {{ background: {c['panel']}; border-right: 1px solid {c['border']}; }}
    QFrame#exprRow, QFrame#paramRow {{ background: {c['panel_alt']}; border: 1px solid {c['border']}; border-radius: 9px; }}
    QFrame#exprRow:hover, QFrame#paramRow:hover {{ border-color: {c['axis']}; }}
    QFrame#divider {{ background: {c['border']}; max-height: 1px; min-height: 1px; border: none; }}
    QLabel {{ background: transparent; }}
    QLabel#sectionTitle {{ color: {c['bright']}; font-size: 11pt; font-weight: 600; }}
    QLabel#dialogTitle {{ color: {c['bright']}; font-size: 15pt; font-weight: 700; }}
    QLabel#hint {{ color: {c['muted']}; font-size: 8.5pt; }}
    QLabel#error {{ color: {c['danger']}; font-size: 8.5pt; }}
    QLabel#paramName {{ color: {c['accent']}; font-size: 10.5pt; font-weight: 700; }}
    QLabel#brand {{ color: {c['bright']}; font-size: 17pt; font-weight: 700; letter-spacing: 1px; }}
    QLabel#tagline {{ color: {c['muted']}; font-size: 8.5pt; }}
    QLabel#status {{ color: {c['muted']}; font-size: 9pt; }}
    QLineEdit {{ background: {c['input']}; border: 1px solid {c['border']}; border-radius: 7px; padding: 6px 8px; color: {c['bright']}; selection-background-color: {c['accent_dim']}; font-size: 10.5pt; }}
    QLineEdit:focus {{ border-color: {c['accent']}; }}
    QComboBox, QDoubleSpinBox, QSpinBox {{ background: {c['input']}; border: 1px solid {c['border']}; border-radius: 6px; padding: 3px 6px; color: {c['bright']}; }}
    QComboBox:hover, QDoubleSpinBox:hover {{ border-color: {c['axis']}; }}
    QDoubleSpinBox::up-button, QDoubleSpinBox::down-button,
    QSpinBox::up-button, QSpinBox::down-button {{ width: 0px; height: 0px; border: none; background: transparent; }}
    QComboBox QAbstractItemView {{ background: {c['panel']}; color: {c['bright']}; selection-background-color: {c['accent_dim']}; border: 1px solid {c['border']}; }}
    QPushButton {{ background: {c['panel_alt']}; border: 1px solid {c['border']}; border-radius: 7px; padding: 6px 10px; color: {c['bright']}; }}
    QPushButton:hover {{ border-color: {c['axis']}; }}
    QPushButton:pressed {{ background: {c['border']}; }}
    QPushButton#primary {{ background: {c['accent_dim']}; border-color: {c['accent']}; color: {c['bright']}; font-weight: 600; }}
    QPushButton#primary:hover {{ background: {c['accent']}; color: #07130e; }}
    QToolButton {{ background: transparent; border: 1px solid transparent; border-radius: 6px; padding: 3px; color: {c['text']}; }}
    QToolButton:hover {{ background: {c['panel_alt']}; border-color: {c['border']}; color: {c['bright']}; }}
    QToolButton:checked {{ background: {c['accent_dim']}; color: {c['bright']}; border-color: {c['accent']}; }}
    QCheckBox {{ spacing: 8px; color: {c['text']}; }}
    QCheckBox::indicator {{ width: 15px; height: 15px; border-radius: 4px; border: 1px solid {c['axis']}; background: {c['input']}; }}
    QCheckBox::indicator:checked {{ background: {c['accent']}; border-color: {c['accent']}; }}
    QScrollArea {{ border: none; background: transparent; }}
    QScrollArea > QWidget > QWidget {{ background: transparent; }}
    QScrollBar:vertical {{ background: transparent; width: 9px; margin: 2px; }}
    QScrollBar::handle:vertical {{ background: {c['border']}; border-radius: 4px; min-height: 30px; }}
    QScrollBar::handle:vertical:hover {{ background: {c['axis']}; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
    QSplitter::handle {{ background: {c['border']}; width: 1px; }}
    QMenu {{ background: {c['panel']}; color: {c['bright']}; border: 1px solid {c['border']}; padding: 6px; }}
    QMenu::item {{ padding: 7px 22px 7px 12px; border-radius: 5px; }}
    QMenu::item:selected {{ background: {c['accent_dim']}; }}
    QDialog {{ background: {c['bg']}; }}
    QStatusBar {{ background: {c['panel']}; border-top: 1px solid {c['border']}; color: {c['muted']}; }}
    QStatusBar::item {{ border: none; }}
    """


def _eye_icon(visible: bool, color: QColor) -> QIcon:
    """A small hand-drawn eye icon so visibility does not depend on emoji fonts."""
    size = 48
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    pen = QPen(QColor(color), 3.2)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    path = QPainterPath()
    path.moveTo(5, 24)
    path.cubicTo(13, 9, 35, 9, 43, 24)
    path.cubicTo(35, 39, 13, 39, 5, 24)
    painter.drawPath(path)
    if visible:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)
        painter.drawEllipse(QPointF(24, 24), 5.4, 5.4)
    else:
        painter.drawLine(QPointF(9, 39), QPointF(39, 9))
    painter.end()
    return QIcon(pixmap)


def _clear_layout(layout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        if widget is not None:
            widget.deleteLater()


class ExpressionRow(QFrame):
    changed = Signal()
    deleteRequested = Signal(object)

    def __init__(self, expression: Expression, parent=None) -> None:
        super().__init__(parent)
        self.expression = expression
        self.setObjectName("exprRow")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(8, 6, 8, 6)
        outer.setSpacing(3)

        line = QHBoxLayout()
        line.setSpacing(4)

        self.color_btn = QToolButton()
        self.color_btn.setFixedSize(18, 18)
        self.color_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.color_btn.clicked.connect(self._pick_color)
        line.addWidget(self.color_btn)

        self.eye_btn = QToolButton()
        self.eye_btn.setCheckable(True)
        self.eye_btn.setFixedSize(23, 23)
        self.eye_btn.setIconSize(QSize(15, 15))
        self.eye_btn.toggled.connect(self._toggle_visible)
        line.addWidget(self.eye_btn)

        self.text_edit = QLineEdit(expression.raw)
        self.text_edit.setMinimumHeight(30)
        self.text_edit.setMinimumWidth(120)
        self.text_edit.editingFinished.connect(self._commit)
        line.addWidget(self.text_edit, 1)

        self.deriv_btn = QToolButton()
        self.deriv_btn.setText("f′")
        self.deriv_btn.setCheckable(True)
        self.deriv_btn.setFixedSize(25, 23)
        self.deriv_btn.toggled.connect(self._toggle_derivative)
        line.addWidget(self.deriv_btn)

        self.style_btn = QToolButton()
        self.style_btn.setFixedSize(25, 23)
        self.style_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.style_btn.clicked.connect(self._toggle_style)
        line.addWidget(self.style_btn)

        self.delete_btn = QToolButton()
        self.delete_btn.setText("✕")
        self.delete_btn.setFixedSize(23, 23)
        self.delete_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.delete_btn.clicked.connect(lambda: self.deleteRequested.emit(self.expression))
        line.addWidget(self.delete_btn)

        outer.addLayout(line)

        self.info = QLabel()
        self.info.setObjectName("hint")
        self.info.setWordWrap(True)
        outer.addWidget(self.info)

        self._refresh_ui()

    # ---------------------------------------------------------------- actions
    def _toggle_visible(self, checked: bool) -> None:
        self.expression.visible = checked
        self._refresh_ui()
        self.changed.emit()

    def _toggle_derivative(self, checked: bool) -> None:
        self.expression.show_deriv = checked
        self.changed.emit()

    def _toggle_style(self) -> None:
        self.expression.style = "dashed" if self.expression.style == "solid" else "solid"
        self._refresh_ui()
        self.changed.emit()

    def _pick_color(self) -> None:
        color = QColorDialog.getColor(
            QColor(self.expression.color), self, t("choose_color")
        )
        if color.isValid():
            self.expression.color = color.name()
            self._refresh_ui()
            self.changed.emit()

    def _commit(self) -> None:
        raw = self.text_edit.text().strip()
        if raw == self.expression.raw.strip():
            return
        self.expression.raw = raw
        self.expression.compile()
        self._refresh_ui()
        self.changed.emit()

    # --------------------------------------------------------------- display
    def _refresh_ui(self) -> None:
        expression = self.expression
        self.color_btn.setStyleSheet(
            f"QToolButton {{ background: {expression.color};"
            " border: 2px solid rgba(128,128,128,0.55);"
            " border-radius: 8px; padding: 0px; }"
            f"QToolButton:hover {{ border: 2px solid {expression.color}; }}"
        )
        self.eye_btn.blockSignals(True)
        self.eye_btn.setChecked(expression.visible)
        self.eye_btn.blockSignals(False)
        icon_color = self.palette().color(QPalette.ColorRole.ButtonText)
        if not self.eye_btn.isChecked():
            icon_color.setAlpha(170)
        self.eye_btn.setIcon(_eye_icon(expression.visible, icon_color))
        self.deriv_btn.blockSignals(True)
        self.deriv_btn.setChecked(expression.show_deriv)
        self.deriv_btn.blockSignals(False)
        self.style_btn.setText("—" if expression.style == "solid" else "┄")

        if expression.error:
            self.info.setObjectName("error")
            self.info.setText(expression.error)
            self.info.show()
        elif expression.params:
            self.info.setObjectName("hint")
            self.info.setText(t("parameters_in_expr", names=", ".join(expression.params)))
            self.info.show()
        else:
            self.info.hide()
        self.info.style().unpolish(self.info)
        self.info.style().polish(self.info)
        self.retranslate()

    def retranslate(self) -> None:
        self.text_edit.setPlaceholderText(t("empty_expr"))
        self.color_btn.setToolTip(t("color"))
        self.eye_btn.setToolTip(t("visibility"))
        self.deriv_btn.setToolTip(t("derivative"))
        self.style_btn.setToolTip(
            t("style_dashed") if self.expression.style == "solid" else t("style_solid")
        )
        self.delete_btn.setToolTip(t("delete"))
        if self.expression.params and not self.expression.error:
            self.info.setText(
                t("parameters_in_expr", names=", ".join(self.expression.params))
            )


class ParameterRow(QFrame):
    changed = Signal()
    playToggled = Signal()

    def __init__(self, parameter: Parameter, parent=None) -> None:
        super().__init__(parent)
        self.parameter = parameter
        self.setObjectName("paramRow")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(8, 6, 8, 7)
        outer.setSpacing(5)

        top = QHBoxLayout()
        top.setSpacing(6)
        self.name_label = QLabel(parameter.name)
        self.name_label.setObjectName("paramName")
        self.name_label.setMinimumWidth(22)
        top.addWidget(self.name_label)

        self.value_spin = QDoubleSpinBox()
        self.value_spin.setRange(parameter.min, parameter.max)
        self.value_spin.setDecimals(4)
        self.value_spin.setSingleStep(max(1e-4, parameter.step))
        self.value_spin.setValue(parameter.value)
        self.value_spin.setKeyboardTracking(False)
        self.value_spin.setMinimumHeight(26)
        self.value_spin.valueChanged.connect(self._value_changed)
        top.addWidget(self.value_spin, 1)

        self.play_btn = QToolButton()
        self.play_btn.setCheckable(True)
        self.play_btn.setChecked(parameter.playing)
        self.play_btn.setFixedSize(28, 26)
        self.play_btn.toggled.connect(self._play_toggled)
        top.addWidget(self.play_btn)
        outer.addLayout(top)

        bottom = QHBoxLayout()
        bottom.setSpacing(4)
        self.range_labels: list[tuple[QLabel, str]] = []
        for key, attr, minimum in (("min", "min", -1e9), ("max", "max", -1e9), ("step", "step", 1e-6)):
            label = QLabel()
            label.setObjectName("hint")
            self.range_labels.append((label, key))
            bottom.addWidget(label)
            spin = QDoubleSpinBox()
            spin.setRange(minimum, 1e9 if attr != "step" else 1e6)
            spin.setDecimals(4 if attr == "step" else 2)
            spin.setValue(getattr(parameter, attr))
            spin.setKeyboardTracking(False)
            spin.setFixedWidth(72)
            spin.setMinimumHeight(24)
            if attr == "min":
                spin.valueChanged.connect(self._min_changed)
                self.min_spin = spin
            elif attr == "max":
                spin.valueChanged.connect(self._max_changed)
                self.max_spin = spin
            else:
                spin.valueChanged.connect(self._step_changed)
                self.step_spin = spin
            bottom.addWidget(spin)
        bottom.addStretch(1)
        outer.addLayout(bottom)
        self.retranslate()

    # ---------------------------------------------------------------- actions
    def _value_changed(self, value: float) -> None:
        self.parameter.value = value
        self.changed.emit()

    def _min_changed(self, value: float) -> None:
        self.parameter.min = value
        if self.parameter.min > self.parameter.max:
            self.parameter.max = value
            self.max_spin.blockSignals(True)
            self.max_spin.setValue(value)
            self.max_spin.blockSignals(False)
        self.value_spin.setRange(self.parameter.min, self.parameter.max)
        self._clamp_value()
        self.changed.emit()

    def _max_changed(self, value: float) -> None:
        self.parameter.max = value
        if self.parameter.max < self.parameter.min:
            self.parameter.min = value
            self.min_spin.blockSignals(True)
            self.min_spin.setValue(value)
            self.min_spin.blockSignals(False)
        self.value_spin.setRange(self.parameter.min, self.parameter.max)
        self._clamp_value()
        self.changed.emit()

    def _step_changed(self, value: float) -> None:
        self.parameter.step = max(1e-6, abs(value))
        self.value_spin.setSingleStep(self.parameter.step)
        self.changed.emit()

    def _play_toggled(self, checked: bool) -> None:
        self.parameter.playing = checked
        self._refresh_play()
        self.playToggled.emit()

    def _clamp_value(self) -> None:
        self.parameter.clamp()
        self.value_spin.blockSignals(True)
        self.value_spin.setValue(self.parameter.value)
        self.value_spin.blockSignals(False)

    def _refresh_play(self) -> None:
        self.play_btn.setText("❚❚" if self.parameter.playing else "▶")
        self.play_btn.setToolTip(t("pause") if self.parameter.playing else t("play"))

    def sync(self) -> None:
        self.value_spin.blockSignals(True)
        self.value_spin.setValue(self.parameter.value)
        self.value_spin.blockSignals(False)
        self.play_btn.blockSignals(True)
        self.play_btn.setChecked(self.parameter.playing)
        self.play_btn.blockSignals(False)
        self._refresh_play()

    def retranslate(self) -> None:
        for label, key in self.range_labels:
            label.setText(t(key))
        self.value_spin.setToolTip(t("play") if not self.parameter.playing else t("pause"))
        self._refresh_play()


class SettingsDialog(QDialog):
    changed = Signal(str, object)

    def __init__(self, parent, settings: dict) -> None:
        super().__init__(parent)
        self.settings = settings
        self._labels: list[tuple[QLabel, str]] = []
        self.setModal(True)
        self.setMinimumWidth(560)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 14)
        layout.setSpacing(12)

        self.title_label = QLabel()
        self.title_label.setObjectName("dialogTitle")
        layout.addWidget(self.title_label)

        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        form.setHorizontalSpacing(18)
        form.setVerticalSpacing(10)

        self.lang_combo = QComboBox()
        self.lang_combo.addItem("English", "en")
        self.lang_combo.addItem("Русский", "ru")
        self.lang_combo.setCurrentIndex(
            max(0, self.lang_combo.findData(settings.get("lang", "en")))
        )
        self.lang_combo.currentIndexChanged.connect(self._language_changed)
        self._add_row(form, "language", self.lang_combo)

        folder = QWidget()
        folder_layout = QHBoxLayout(folder)
        folder_layout.setContentsMargins(0, 0, 0, 0)
        folder_layout.setSpacing(6)
        self.folder_edit = QLineEdit(str(settings.get("output_dir", "")))
        self.folder_edit.editingFinished.connect(self._folder_changed)
        folder_layout.addWidget(self.folder_edit, 1)
        self.browse_btn = QPushButton()
        self.browse_btn.clicked.connect(self._browse)
        folder_layout.addWidget(self.browse_btn)
        self._add_row(form, "output_dir", folder)

        self.grid_check = QCheckBox()
        self.grid_check.setChecked(bool(settings.get("grid", True)))
        self.grid_check.toggled.connect(lambda value: self.changed.emit("grid", bool(value)))
        form.addRow(self.grid_check)

        self.labels_check = QCheckBox()
        self.labels_check.setChecked(bool(settings.get("labels", True)))
        self.labels_check.toggled.connect(lambda value: self.changed.emit("labels", bool(value)))
        form.addRow(self.labels_check)

        self.theme_combo = QComboBox()
        self.theme_combo.addItem("", "dark")
        self.theme_combo.addItem("", "light")
        self.theme_combo.setCurrentIndex(
            max(0, self.theme_combo.findData(settings.get("theme", "dark")))
        )
        self.theme_combo.currentIndexChanged.connect(self._theme_changed)
        self._add_row(form, "theme", self.theme_combo)

        layout.addLayout(form)
        layout.addStretch(1)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        self.close_button = buttons.button(QDialogButtonBox.StandardButton.Close)
        if self.close_button is not None:
            self.close_button.setIcon(QIcon())
        layout.addWidget(buttons)

        self.retranslate()

    def _add_row(self, form: QFormLayout, key: str, widget: QWidget) -> None:
        label = QLabel()
        form.addRow(label, widget)
        self._labels.append((label, key))

    def _language_changed(self) -> None:
        value = self.lang_combo.currentData()
        if value:
            self.changed.emit("lang", value)
            self.retranslate()

    def _theme_changed(self) -> None:
        value = self.theme_combo.currentData()
        if value:
            self.changed.emit("theme", value)

    def _folder_changed(self) -> None:
        value = self.folder_edit.text().strip()
        if value and value != self.settings.get("output_dir"):
            self.changed.emit("output_dir", value)

    def _browse(self) -> None:
        folder = QFileDialog.getExistingDirectory(
            self, t("folder_title"), self.folder_edit.text()
        )
        if folder:
            self.folder_edit.setText(folder)
            self.changed.emit("output_dir", folder)

    def retranslate(self) -> None:
        self.setWindowTitle(t("settings_title"))
        self.title_label.setText(t("settings_title"))
        for label, key in self._labels:
            label.setText(t(key))
        self.browse_btn.setText(t("browse"))
        self.grid_check.setText(t("show_grid"))
        self.labels_check.setText(t("show_labels"))
        self.theme_combo.setItemText(0, t("dark"))
        self.theme_combo.setItemText(1, t("light"))
        if self.close_button is not None:
            self.close_button.setText(t("close"))


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.settings = {
            "lang": "en",
            "theme": "dark",
            "grid": True,
            "labels": True,
            "output_dir": str(Path(__file__).resolve().parent / "exports"),
        }
        try:
            Path(self.settings["output_dir"]).mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        self.expressions: list[Expression] = [
            Expression(raw="sin(x)", color=DEFAULT_COLORS[0]),
            Expression(raw="a*x^2 - 2", color=DEFAULT_COLORS[1]),
        ]
        for expression in self.expressions:
            expression.compile()
        self.params: dict[str, Parameter] = collect_parameters(self.expressions)
        self.rows: dict[str, ExpressionRow] = {}
        self.param_rows: dict[str, ParameterRow] = {}
        self.settings_dialog: SettingsDialog | None = None

        self.anim_timer = QTimer(self)
        self.anim_timer.setInterval(33)
        self.anim_timer.timeout.connect(self._animate)

        self._build_ui()
        self._rebuild_expr_rows()
        self._sync_params(rebuild=True)
        self.apply_theme()
        self.apply_language()
        self._update_zoom()

    # ------------------------------------------------------------------- ui
    def _build_ui(self) -> None:
        self.setWindowTitle("Desmus")
        self.resize(1440, 900)
        self.setMinimumSize(1000, 660)

        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        header = QFrame()
        header.setObjectName("header")
        header.setFixedHeight(66)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(18, 9, 14, 9)
        header_layout.setSpacing(8)

        brand = QVBoxLayout()
        brand.setSpacing(0)
        self.brand_label = QLabel("Desmus")
        self.brand_label.setObjectName("brand")
        self.tagline_label = QLabel()
        self.tagline_label.setObjectName("tagline")
        brand.addWidget(self.brand_label)
        brand.addWidget(self.tagline_label)
        header_layout.addLayout(brand)
        header_layout.addStretch(1)

        self.export_btn = self._button("", self._export_png)
        self.save_btn = self._button("", self._save_workspace)
        self.load_btn = self._button("", self._load_workspace)
        self.settings_btn = self._button("", self._open_settings)
        self.reset_btn = self._button("", self.canvas_reset)
        for button in (self.export_btn, self.save_btn, self.load_btn, self.settings_btn, self.reset_btn):
            header_layout.addWidget(button)
        outer.addWidget(header)

        body = QSplitter(Qt.Orientation.Horizontal)
        body.setChildrenCollapsible(False)
        body.setHandleWidth(1)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        self.sidebar = sidebar
        sidebar.setMinimumWidth(340)
        sidebar.setMaximumWidth(520)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(12, 12, 10, 8)
        sidebar_layout.setSpacing(10)

        section_row = QHBoxLayout()
        section_row.setSpacing(6)
        self.expr_title = QLabel()
        self.expr_title.setObjectName("sectionTitle")
        section_row.addWidget(self.expr_title)
        section_row.addStretch(1)
        self.add_btn = self._button("", lambda: self.add_expression(""), primary=True)
        self.add_btn.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
        self.presets_btn = QToolButton()
        self.presets_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.presets_btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.presets_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        section_row.addWidget(self.presets_btn)
        section_row.addWidget(self.add_btn)
        sidebar_layout.addLayout(section_row)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.sidebar_content = QWidget()
        self.content_layout = QVBoxLayout(self.sidebar_content)
        self.content_layout.setContentsMargins(0, 2, 2, 4)
        self.content_layout.setSpacing(10)

        self.expr_layout = QVBoxLayout()
        self.expr_layout.setSpacing(8)
        self.content_layout.addLayout(self.expr_layout)

        divider = QFrame()
        divider.setObjectName("divider")
        self.content_layout.addWidget(divider)

        self.params_title = QLabel()
        self.params_title.setObjectName("sectionTitle")
        self.content_layout.addWidget(self.params_title)

        self.params_layout = QVBoxLayout()
        self.params_layout.setSpacing(8)
        self.content_layout.addLayout(self.params_layout)
        self.content_layout.addStretch(1)

        self.scroll.setWidget(self.sidebar_content)
        sidebar_layout.addWidget(self.scroll, 1)

        self.canvas = GraphCanvas()
        self.canvas.expressions = self.expressions
        self.canvas.params = self.params
        self.canvas.hoverChanged.connect(self._on_hover)
        self.canvas.viewChanged.connect(self._update_zoom)
        self.canvas.setCursor(Qt.CursorShape.CrossCursor)

        body.addWidget(sidebar)
        body.addWidget(self.canvas)
        body.setStretchFactor(0, 0)
        body.setStretchFactor(1, 1)
        body.setSizes([390, 1050])
        outer.addWidget(body, 1)

        self.hover_label = QLabel("")
        self.hover_label.setObjectName("status")
        self.zoom_label = QLabel("")
        self.zoom_label.setObjectName("status")
        self.statusBar().addWidget(self.hover_label, 1)
        self.statusBar().addPermanentWidget(self.zoom_label)

    @staticmethod
    def _button(text: str, slot, primary: bool = False) -> QPushButton:
        button = QPushButton(text)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(slot)
        if primary:
            button.setObjectName("primary")
        return button

    # ------------------------------------------------------------ expressions
    def _insert_row(self, expression: Expression) -> None:
        row = ExpressionRow(expression)
        row.changed.connect(self._expression_changed)
        row.deleteRequested.connect(self._delete_expression)
        self.expr_layout.addWidget(row)
        self.rows[expression.id] = row

    def _rebuild_expr_rows(self) -> None:
        _clear_layout(self.expr_layout)
        self.rows = {}
        for expression in self.expressions:
            self._insert_row(expression)

    def add_expression(self, raw: str = "", color: str | None = None) -> None:
        if color is None:
            color = DEFAULT_COLORS[len(self.expressions) % len(DEFAULT_COLORS)]
        expression = Expression(raw=raw, color=color)
        if raw:
            expression.compile()
        self.expressions.append(expression)
        self._insert_row(expression)
        self._sync_params()
        self.canvas.refresh()
        if not raw:
            row = self.rows.get(expression.id)
            if row is not None:
                row.text_edit.setFocus()

    def _delete_expression(self, expression: Expression) -> None:
        self.expressions = [item for item in self.expressions if item.id != expression.id]
        row = self.rows.pop(expression.id, None)
        if row is not None:
            self.expr_layout.removeWidget(row)
            row.deleteLater()
        self._sync_params()
        self.canvas.refresh()

    def _expression_changed(self) -> None:
        self._sync_params()
        self.canvas.refresh()

    # ------------------------------------------------------------- parameters
    def _sync_params(self, loaded: dict[str, Parameter] | None = None, rebuild: bool = False) -> None:
        collected: dict[str, Parameter] = {}
        for expression in self.expressions:
            for name in expression.params:
                if name in collected:
                    continue
                if loaded is not None and name in loaded:
                    collected[name] = loaded[name]
                elif name in self.params:
                    collected[name] = self.params[name]
                else:
                    collected[name] = Parameter(name=name)
        changed = rebuild or set(collected) != set(self.params)
        self.params = collected
        self.canvas.params = collected
        if changed:
            self._rebuild_params()
        else:
            for row in self.param_rows.values():
                row.sync()
        self._ensure_animation()

    def _rebuild_params(self) -> None:
        _clear_layout(self.params_layout)
        self.param_rows = {}
        if not self.params:
            hint = QLabel(t("no_params"))
            hint.setObjectName("hint")
            hint.setWordWrap(True)
            self.params_layout.addWidget(hint)
        else:
            for name, parameter in self.params.items():
                row = ParameterRow(parameter)
                row.changed.connect(self._params_changed)
                row.playToggled.connect(self._ensure_animation)
                self.params_layout.addWidget(row)
                self.param_rows[name] = row
        self._ensure_animation()

    def _params_changed(self) -> None:
        self.canvas.refresh()

    def _ensure_animation(self) -> None:
        if any(parameter.playing for parameter in self.params.values()):
            if not self.anim_timer.isActive():
                self.anim_timer.start()
        else:
            self.anim_timer.stop()

    def _animate(self) -> None:
        active = 0
        for parameter in self.params.values():
            if not parameter.playing:
                continue
            active += 1
            nxt = parameter.value + parameter.step * parameter.direction
            if nxt > parameter.max:
                nxt = parameter.max
                parameter.direction = -1
            elif nxt < parameter.min:
                nxt = parameter.min
                parameter.direction = 1
            parameter.value = nxt
            row = self.param_rows.get(parameter.name)
            if row is not None:
                row.sync()
        if active:
            self.canvas.refresh()
        else:
            self.anim_timer.stop()

    # -------------------------------------------------------------- menu/actions
    def _build_presets_menu(self) -> None:
        old_menu = self.presets_btn.menu()
        menu = QMenu(self)
        for key, raw in PRESETS:
            action = menu.addAction(t(key))
            action.triggered.connect(lambda checked=False, text=raw: self.add_expression(text))
        self.presets_btn.setMenu(menu)
        self.presets_btn.setText(t("presets") + "  ▾")
        if old_menu is not None:
            old_menu.deleteLater()

    def canvas_reset(self) -> None:
        self.canvas.reset_view()

    def _on_hover(self, text: str) -> None:
        self.hover_label.setText(text)

    def _update_zoom(self) -> None:
        value = self.canvas.scale
        text = f"{value:.2e}" if value >= 1000 or value < 0.1 else f"{value:.1f}"
        self.zoom_label.setText(t("zoom", value=text))

    # --------------------------------------------------------------- settings
    def _open_settings(self) -> None:
        dialog = SettingsDialog(self, self.settings)
        dialog.changed.connect(self._apply_setting)
        self.settings_dialog = dialog
        dialog.finished.connect(self._settings_closed)
        dialog.exec()

    def _settings_closed(self, _result) -> None:
        self.settings_dialog = None

    def _apply_setting(self, key: str, value) -> None:
        if key == "lang":
            self.settings["lang"] = str(value)
            self.apply_language()
        elif key == "theme":
            self.settings["theme"] = str(value)
            self.apply_theme()
        elif key == "grid":
            self.settings["grid"] = bool(value)
            self.canvas.show_grid = bool(value)
            self.canvas.invalidate()
        elif key == "labels":
            self.settings["labels"] = bool(value)
            self.canvas.show_labels = bool(value)
            self.canvas.invalidate()
        elif key == "output_dir":
            path = Path(str(value)).expanduser()
            try:
                path.mkdir(parents=True, exist_ok=True)
            except OSError:
                QMessageBox.critical(self, t("error_title"), t("output_failed", path=str(path)))
                return
            self.settings["output_dir"] = str(path)

    def apply_theme(self) -> None:
        theme = self.settings.get("theme", "dark")
        application = QApplication.instance()
        if application is not None:
            palette = QPalette()
            colors = THEMES.get(theme, THEMES["dark"])
            palette.setColor(QPalette.ColorRole.Window, QColor(colors["bg"]))
            palette.setColor(QPalette.ColorRole.WindowText, QColor(colors["text"]))
            palette.setColor(QPalette.ColorRole.Base, QColor(colors["input"]))
            palette.setColor(QPalette.ColorRole.AlternateBase, QColor(colors["panel_alt"]))
            palette.setColor(QPalette.ColorRole.Text, QColor(colors["bright"]))
            palette.setColor(QPalette.ColorRole.Button, QColor(colors["panel_alt"]))
            palette.setColor(QPalette.ColorRole.ButtonText, QColor(colors["bright"]))
            palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(colors["panel"]))
            palette.setColor(QPalette.ColorRole.ToolTipText, QColor(colors["bright"]))
            palette.setColor(QPalette.ColorRole.Highlight, QColor(colors["accent_dim"]))
            palette.setColor(QPalette.ColorRole.HighlightedText, QColor(colors["bright"]))
            palette.setColor(QPalette.ColorRole.PlaceholderText, QColor(colors["muted"]))
            palette.setColor(QPalette.ColorRole.Link, QColor(colors["accent"]))
            for role in (
                QPalette.ColorRole.Text,
                QPalette.ColorRole.ButtonText,
                QPalette.ColorRole.WindowText,
            ):
                palette.setColor(QPalette.ColorGroup.Disabled, role, QColor(colors["muted"]))
            application.setPalette(palette)
            application.setStyleSheet(stylesheet(theme))
        for row in self.rows.values():
            row._refresh_ui()
        self.canvas.set_theme(theme)
        self.canvas.update()

    def apply_language(self) -> None:
        global LANG
        LANG = self.settings.get("lang", "en")
        self.setWindowTitle(t("app_title"))
        self.tagline_label.setText(t("tagline"))
        self.expr_title.setText(t("expressions"))
        self.params_title.setText(t("parameters"))
        self.add_btn.setText(t("add_expr"))
        self.export_btn.setText(t("export_png"))
        self.save_btn.setText(t("save_ws"))
        self.load_btn.setText(t("load_ws"))
        self.settings_btn.setText(t("settings"))
        self.reset_btn.setText(t("reset_view"))
        self._build_presets_menu()
        self._fit_sidebar_header()

        self.canvas.kp_labels = {
            "root": t("root"),
            "extremum": t("extremum"),
            "intersection": t("intersection"),
            "y_intercept": t("y_intercept"),
        }
        self.canvas.coords_format = t("coords")
        for row in self.rows.values():
            row.retranslate()
        self._rebuild_params()
        self._update_zoom()
        if self.settings_dialog is not None:
            self.settings_dialog.retranslate()

    def _fit_sidebar_header(self) -> None:
        """Keep the header row's buttons from clipping in longer languages."""
        if not hasattr(self, "sidebar"):
            return
        needed = (
            self.expr_title.sizeHint().width()
            + self.presets_btn.sizeHint().width()
            + self.add_btn.sizeHint().width()
            + 3 * 6
            + 22
        )
        self.sidebar.setMinimumWidth(max(340, min(self.sidebar.maximumWidth(), needed)))

    # ----------------------------------------------------------------- export
    def _output_dir(self) -> Path | None:
        path = Path(self.settings.get("output_dir", "exports")).expanduser()
        try:
            path.mkdir(parents=True, exist_ok=True)
        except OSError:
            QMessageBox.critical(self, t("error_title"), t("output_failed", path=str(path)))
            return None
        return path

    def _export_png(self) -> None:
        folder = self._output_dir()
        if folder is None:
            return
        path = folder / f"desmus_{datetime.now():%Y%m%d_%H%M%S}.png"
        image = self.canvas.render_image(2.0)
        if image.save(str(path), "PNG"):
            self.statusBar().showMessage(t("png_saved", path=str(path)), 6000)
        else:
            QMessageBox.critical(self, t("error_title"), t("save_failed", path=str(path)))

    def _workspace_data(self) -> dict:
        view = self.canvas.view_state()
        return {
            "app": "desmus",
            "version": 1,
            "expressions": [expression.to_dict() for expression in self.expressions],
            "parameters": {
                name: parameter.to_dict() for name, parameter in self.params.items()
            },
            "view": {
                "xmin": view["xmin"],
                "xmax": view["xmax"],
                "ymin": view["ymin"],
                "ymax": view["ymax"],
            },
            "settings": {
                "grid": self.settings["grid"],
                "labels": self.settings["labels"],
                "theme": self.settings["theme"],
                "lang": self.settings["lang"],
            },
        }

    def _save_workspace(self) -> None:
        folder = self._output_dir()
        if folder is None:
            return
        default = folder / "workspace.json"
        filename, _ = QFileDialog.getSaveFileName(
            self, t("save_ws_title"), str(default), t("json_filter")
        )
        if not filename:
            return
        if not filename.lower().endswith(".json"):
            filename += ".json"
        try:
            with open(filename, "w", encoding="utf-8") as handle:
                json.dump(self._workspace_data(), handle, ensure_ascii=False, indent=2)
        except OSError:
            QMessageBox.critical(self, t("error_title"), t("save_failed", path=filename))
            return
        self.statusBar().showMessage(t("ws_saved", path=filename), 6000)

    def _load_workspace(self) -> None:
        folder = self._output_dir()
        start = str(folder) if folder is not None else ""
        filename, _ = QFileDialog.getOpenFileName(
            self, t("load_ws_title"), start, t("json_filter")
        )
        if not filename:
            return
        try:
            with open(filename, encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, ValueError) as error:
            QMessageBox.critical(self, t("error_title"), t("load_failed", error=str(error)))
            return
        if not isinstance(data, dict) or data.get("app") != "desmus":
            QMessageBox.critical(self, t("error_title"), t("invalid_workspace"))
            return

        raw_expressions = data.get("expressions", [])
        if not isinstance(raw_expressions, list):
            QMessageBox.critical(self, t("error_title"), t("invalid_workspace"))
            return
        expressions = [
            Expression.from_dict(item) for item in raw_expressions if isinstance(item, dict)
        ]
        if not expressions:
            QMessageBox.critical(self, t("error_title"), t("empty_workspace"))
            return

        raw_settings = data.get("settings", {})
        if isinstance(raw_settings, dict):
            self.settings["grid"] = bool(raw_settings.get("grid", self.settings["grid"]))
            self.settings["labels"] = bool(raw_settings.get("labels", self.settings["labels"]))
            if raw_settings.get("theme") in THEMES:
                self.settings["theme"] = raw_settings["theme"]
            if raw_settings.get("lang") in ("en", "ru"):
                self.settings["lang"] = raw_settings["lang"]

        loaded_params: dict[str, Parameter] = {}
        raw_params = data.get("parameters", {})
        if isinstance(raw_params, dict):
            for name, payload in raw_params.items():
                if isinstance(payload, dict):
                    loaded_params[str(name)] = Parameter.from_dict(str(name), payload)

        self.expressions = expressions
        self.params = {}
        self._sync_params(loaded=loaded_params, rebuild=True)
        self._rebuild_expr_rows()
        self.canvas.expressions = self.expressions
        self.canvas.params = self.params

        view = data.get("view", {})
        if isinstance(view, dict):
            try:
                self.canvas.set_view(
                    float(view["xmin"]),
                    float(view["xmax"]),
                    float(view["ymin"]),
                    float(view["ymax"]),
                )
            except (KeyError, TypeError, ValueError):
                pass

        self.apply_theme()
        self.apply_language()
        self.canvas.refresh()
        self.statusBar().showMessage(t("ws_loaded", path=filename), 6000)
