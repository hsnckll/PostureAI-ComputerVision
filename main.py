"""PostureAI'ı başlatır. Çalıştırma: Python 3.12 ile `python main.py`."""

import sys

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import QApplication

from arayuz.ana_pencere import AnaPencere
from arayuz.tema import STIL


def main():
    # Windows'un %125 / %150 ekran ölçeklerini Qt'ye bırakıyoruz.
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)
    uygulama = QApplication(sys.argv)
    uygulama.setApplicationName("PostureAI")
    uygulama.setOrganizationName("PostureAI")
    uygulama.setStyle("Fusion")
    uygulama.setFont(QFont("Segoe UI", 10))
    uygulama.setStyleSheet(STIL)
    pencere = AnaPencere()
    pencere.show()
    sys.exit(uygulama.exec_())


if __name__ == "__main__":
    main()
