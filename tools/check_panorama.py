# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Проверка HTTP Referer в QGIS 4. Запрос к Яндексу блокируем до отправки."""
import socket
import sys
from pathlib import Path

from qgis.testing import start_app
from qgis.PyQt.QtCore import QEventLoop, QTimer
from qgis.PyQt.QtWidgets import QDialog, QMenu
from PyQt6.QtWebEngineCore import QWebEngineUrlRequestInterceptor

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
app = start_app()
from planetx.ui.globemenu import panorama_items  # noqa: E402
from planetx.i18n import set_language  # noqa: E402


def js(page, expression):
    result = []
    loop = QEventLoop()

    def done(value):
        result.append(value)
        loop.quit()

    page.runJavaScript(expression, done)
    QTimer.singleShot(4000, loop.quit)
    loop.exec()
    assert result, expression
    return result[0]


class Check(QWebEngineUrlRequestInterceptor):
    seen = None

    def interceptRequest(self, info):
        if info.requestUrl().host() == "api-maps.yandex.ru":
            info.block(True)
            headers = info.httpHeaders().items()
            self.seen = [bytes(v).decode() for k, v in headers
                         if bytes(k).lower() == b"referer"]


def check():
    window = QDialog()
    set_language("ru")
    menu = QMenu()
    panorama_items(window, menu, 55.76508, 37.60545).actions()[-1].trigger()
    dialog = window._panorama_dialog
    page = dialog.view.page()
    loop = QEventLoop()
    page.loadFinished.connect(loop.quit)
    QTimer.singleShot(6000, loop.quit)
    loop.exec()
    assert page.url().host() == "localhost"
    assert js(page, "document.querySelector('select').value") == "yandex"
    status = js(page, "document.querySelector('#status').textContent")
    assert "localhost" in status
    assert "55.765080" in js(page, "document.body.innerText")
    panorama_items(window, menu, 59.9359, 30.3259).actions()[-1].trigger()
    assert "59.935900" in js(page, "document.body.innerText")
    with socket.socket() as sock:
        assert sock.connect_ex(("127.0.0.1", page.url().port())) != 0
    test = Check()
    page.setUrlRequestInterceptor(test)
    js(page, "document.querySelector('input').value='invalid-test';"
             "document.forms[0].requestSubmit();true")
    loop = QEventLoop()
    QTimer.singleShot(1500, loop.quit)
    loop.exec()
    assert test.seen == [js(page, "location.origin") + "/"], test.seen
    print("Referer", test.seen)
    dialog.close()


if __name__ == "__main__":
    check()
