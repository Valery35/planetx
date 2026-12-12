# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Окно панорам. Ключи существуют только в документе до закрытия окна."""
from pathlib import Path
from secrets import token_urlsafe

from qgis.PyQt.QtCore import Qt, QTimer, QUrl
from qgis.PyQt.QtNetwork import QHostAddress, QTcpServer
from qgis.PyQt.QtWidgets import QDialog, QMessageBox, QVBoxLayout

from ..i18n import is_russian, tr
from ..qt_compat import enum


def _serve_viewer(dialog, html):
    """Отдать один документ через localhost. Ключ в запрос не попадает."""
    server = QTcpServer(dialog)
    local = enum(QHostAddress, "SpecialAddress", "LocalHost")
    if not server.listen(QHostAddress(local), 0):
        return False
    host = f"localhost:{server.serverPort()}"
    path = "/" + token_urlsafe(24)
    body = html.encode("utf-8")
    response = (b"HTTP/1.1 200 OK\r\n"
                b"Content-Type: text/html; charset=utf-8\r\n"
                b"Cache-Control: no-store\r\nReferrer-Policy: origin\r\n"
                b"X-Frame-Options: DENY\r\nConnection: close\r\n"
                + f"Content-Length: {len(body)}\r\n\r\n".encode() + body)

    def serve(sock):
        request = bytes(sock.peek(16384))
        if b"\r\n\r\n" not in request:
            if len(request) >= 16384:
                sock.abort()
            return
        lines = request.split(b"\r\n")
        expected = f"host: {host}".encode()
        if (lines[0] == f"GET {path} HTTP/1.1".encode()
                and expected in request.lower().split(b"\r\n")):
            sock.write(response)
            server.close()
        else:
            sock.write(b"HTTP/1.1 404 Not Found\r\nConnection: close\r\n\r\n")
        sock.disconnectFromHost()

    def accept():
        while server.hasPendingConnections():
            sock = server.nextPendingConnection()
            sock.setReadBufferSize(16384)
            sock.disconnected.connect(sock.deleteLater)
            sock.readyRead.connect(lambda s=sock: serve(s))
            QTimer.singleShot(5000, sock.abort)
            if sock.bytesAvailable():
                serve(sock)

    server.newConnection.connect(accept)
    QTimer.singleShot(30000, server.close)
    dialog.view.load(QUrl(f"http://{host}{path}"))
    return True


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
    html = (html.replace("__LANG__", "ru" if is_russian() else "en")
            .replace("__LAT__", f"{lat:.8f}")
            .replace("__LON__", f"{lon:.8f}"))
    if not _serve_viewer(dialog, html):
        dialog.deleteLater()
        QMessageBox.warning(window, tr("Панорамы"), tr(
            "Не удалось открыть localhost. Откройте панораму по ссылке."))
        return
    window._panorama_dialog = dialog
    dialog.finished.connect(
        lambda *_: setattr(window, "_panorama_dialog", None))
    dialog.show()
