"""Desmus — entry point.

Launch the interactive 2D graphing calculator:

    python main.py
"""
from __future__ import annotations

import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

from ui import MainWindow


def main() -> int:
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName("Desmus")
    app.setApplicationDisplayName("Desmus")
    app.setOrganizationName("Desmus")
    app.setDesktopFileName("desmus")

    font = QFont()
    font.setFamily("Inter")
    font.setPointSizeF(9.8)
    app.setFont(font)

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
