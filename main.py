"""PostureAI'ı başlatır. Çalıştırma: Python 3.12 ile `python main.py`."""

import ctypes
import sys

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import QApplication
from arayuz.ana_pencere import AnaPencere
from arayuz.tema import STIL
from asistan.arayuz_baglantisi import AsistanBaglantisi
from deneyler.referans_toplama import ReferansDeneyi
from deneyler.canli_baseline import CanliBaselineBaglantisi
from deneyler.uygulama_izleme import CanliIzlemeBaglantisi
from veritabani.genel_bakis import GenelBakisBaglantisi
from veritabani.gecmis import GecmisBaglantisi
from veritabani.raporlar import RaporBaglantisi


def main():
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("PostureAI.Desktop")
        except Exception:
            pass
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
    sohbet_sayfasi = pencere.sayfalar["yapay_zeka"]
    sohbet_sayfasi.liste_istegi.connect(pencere.asistan_baglantisi.listeyi_ac)
    sohbet_sayfasi.tekrar_istegi.connect(pencere.asistan_baglantisi.tekrar_dene)
    sohbet_sayfasi.yeni_sohbet_istegi.connect(pencere.asistan_baglantisi.yeni_sohbet)
    sohbet_sayfasi.sohbet_acma_istegi.connect(pencere.asistan_baglantisi.sohbet_ac)
    sohbet_sayfasi.temizleme_istegi.connect(pencere.asistan_baglantisi.secili_sohbeti_temizle)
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
    pencere.referans_deneyi = ReferansDeneyi(pencere.sayfalar["kalibrasyon"], veri=pencere.veri_kaynagi)
    pencere.sayfalar["kalibrasyon"].referans_karti_duzeni.addWidget(pencere.referans_deneyi)
    pencere.referans_deneyi.kapatmaya_hazir.connect(pencere.close)
    pencere.canli_baseline = CanliBaselineBaglantisi(pencere.veri_kaynagi, pencere.referans_deneyi, pencere)
    pencere.referans_istegi.connect(pencere.canli_baseline.istek)
    pencere.canli_baseline.kapatmaya_hazir.connect(pencere.close)
    pencere.canli_izleme = CanliIzlemeBaglantisi(pencere)
    pencere.izleme_istegi.connect(pencere.canli_izleme.istek)
    pencere.sayfalar["genel"].profil_istegi.connect(pencere.canli_izleme.profili_ayarla)
    pencere.sayfalar["genel"].uyari_suresi_istegi.connect(pencere.canli_izleme.uyari_suresini_ayarla)
    pencere.sayfalar["genel"].bildirim_test_istegi.connect(pencere.canli_izleme.test_bildirimi_gonder)
    pencere.canli_izleme.kapatmaya_hazir.connect(pencere.close)
    pencere.show()
    if "--kadraj-deneyi" in sys.argv or "--baseline-deneyi" in sys.argv:
        pencere.sayfa_ac("kalibrasyon")
    # Tek seferlik ilk yükleme; düzenli SQL sorgusu atan bir timer değildir.
    QTimer.singleShot(0, pencere.genel_bakis_baglantisi.yenile)
    sys.exit(uygulama.exec_())


if __name__ == "__main__":
    main()
