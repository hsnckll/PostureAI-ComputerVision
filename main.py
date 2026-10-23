"""PostureAI'ı başlatır. Çalıştırma: Python 3.12 ile `python main.py`."""

import sys

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import QApplication

from arayuz.ana_pencere import AnaPencere
from arayuz.tema import STIL
from asistan.arayuz_baglantisi import AsistanBaglantisi
from veritabani.genel_bakis import GenelBakisBaglantisi
from veritabani.gecmis import GecmisBaglantisi
from veritabani.raporlar import RaporBaglantisi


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
    # Ekrandaki soru -> arka plandaki asistan -> ortak veri nesnesi -> ekran.
    pencere.asistan_baglantisi = AsistanBaglantisi(pencere.veri_kaynagi, pencere)
    pencere.sohbet_istegi.connect(pencere.asistan_baglantisi.soru_gonder)
    pencere.asistan_baglantisi.kapatmaya_hazir.connect(pencere.close)
    pencere.genel_bakis_baglantisi = GenelBakisBaglantisi(pencere.veri_kaynagi, pencere)
    pencere.ozet_istegi.connect(pencere.genel_bakis_baglantisi.yenile)
    pencere.genel_bakis_baglantisi.kapatmaya_hazir.connect(pencere.close)
    pencere.gecmis_baglantisi = GecmisBaglantisi(pencere.veri_kaynagi, pencere)
    pencere.kayit_istegi.connect(pencere.gecmis_baglantisi.yenile)
    pencere.gecmis_baglantisi.kapatmaya_hazir.connect(pencere.close)
    pencere.rapor_baglantisi = RaporBaglantisi(pencere.veri_kaynagi, pencere)
    pencere.rapor_istegi.connect(pencere.rapor_baglantisi.yenile)
    pencere.rapor_baglantisi.kapatmaya_hazir.connect(pencere.close)
    pencere.show()
    # Tek seferlik ilk yükleme; düzenli SQL sorgusu atan bir timer değildir.
    QTimer.singleShot(0, pencere.genel_bakis_baglantisi.yenile)
    sys.exit(uygulama.exec_())


if __name__ == "__main__":
    main()
