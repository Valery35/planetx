# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Окно панорам. Ключи существуют только в документе до закрытия окна."""
from pathlib import Path

from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtWidgets import QDialog, QMessageBox, QVBoxLayout

from ..i18n import is_russian, tr
from ..qt_compat import enum


def show_panorama(window, lat, lon):
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return
    dialog = getattr(window, "_panorama_dialog", None)
    if dialog is not None:
        dialog.view.page().runJavaScript(
            f"window.movePanorama({lat:.8f},{lon:.8f})")
        dialog.showNormal()
        dialog.raise_()
        return
    try:
        try:
            from qgis.PyQt.QtWebEngineWidgets import QWebEngineView
        except ImportError:
            from PyQt6.QtWebEngineWidgets import QWebEngineView
        html = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    except (ImportError, OSError):
        QMessageBox.warning(window, tr("Панорамы"), tr(
            "Для просмотра нужен Qt WebEngine. Откройте панораму по ссылке."))
        return
    dialog = QDialog(window)
    dialog.setAttribute(enum(Qt, "WidgetAttribute", "WA_DeleteOnClose"))
    dialog.setWindowTitle(tr("Панорамы"))
    dialog.resize(720, 560)
    dialog.view = QWebEngineView(dialog)
    layout = QVBoxLayout(dialog)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.addWidget(dialog.view)
    dialog.view.setHtml(html.replace("__LANG__", "ru" if is_russian() else "en")
                        .replace("__LAT__", f"{lat:.8f}")
                        .replace("__LON__", f"{lon:.8f}"))
    window._panorama_dialog = dialog
    dialog.finished.connect(lambda *_: setattr(window, "_panorama_dialog", None))
    dialog.show()
