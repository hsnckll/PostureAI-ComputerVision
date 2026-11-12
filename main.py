"""PostureAI'ı başlatır. Çalıştırma: Python 3.12 ile `python main.py`."""

import sys

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import QApplication
from numba.core.types import none

import veritabani
from arayuz.ana_pencere import AnaPencere
from arayuz.tema import STIL
from asistan.arayuz_baglantisi import AsistanBaglantisi
from deneyler.referans_toplama import ReferansDeneyi
from deneyler.canli_baseline import CanliBaselineBaglantisi
from veritabani.genel_bakis import GenelBakisBaglantisi
from veritabani.gecmis import GecmisBaglantisi
from veritabani.raporlar import RaporBaglantisi
from veritabani.session import oturum_baslat, oturumu_bitir

from PyQt5.QtCore import Qt, QTimer, QThread, pyqtSignal
from PyQt5.QtWidgets import QApplication, QMessageBox


class OturumIsParcasi(QThread):
    sonuc_hazir = pyqtSignal(object)
    hata_olustu = pyqtSignal(str)

    def __init__(self, baslat, kullanici_id, oturum_id=None):
        super().__init__()

        self.baslat = baslat
        self.kullanici_id = kullanici_id
        self.oturum_id = oturum_id

    def run(self):
        try:
            if self.baslat:
                yeni_oturum_id = oturum_baslat(
                    self.kullanici_id,
                    None
                )

                self.sonuc_hazir.emit(yeni_oturum_id)

            else:
                if self.oturum_id is None:
                    raise ValueError("Kapatılacak aktif oturum yok.")

                oturumu_bitir(self.oturum_id)

                self.sonuc_hazir.emit(None)

        except Exception as hata:
            self.hata_olustu.emit(str(hata))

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

    # Başlatılan oturumun kimliğini burada saklayacağız.
    pencere.aktif_oturum_id = None
    pencere.oturum_is_parcasi = None

    def oturum_sonucunu_al(oturum_id):
        pencere.aktif_oturum_id = oturum_id

        pencere.veri_kaynagi.ozeti_guncelle({
            "izleme_aktif": oturum_id is not None
        })

        print("Aktif oturum:", oturum_id)

        # Başlatma veya bitirme sonrası günlük bilgileri yeniden oku.
        pencere.genel_bakis_baglantisi.yenile()

    def oturum_hatasini_goster(mesaj):
        QMessageBox.warning(pencere, "Oturum işlemi başarısız", mesaj)

    def oturum_islemi_bitti():
        pencere.oturum_is_parcasi.deleteLater()
        pencere.oturum_is_parcasi = None

        pencere.sayfalar["genel"].verileri_guncelle()

    def izleme_istegini_isle(baslat):
        # Önceki işlem bitmeden ikinci işlem başlatma.
        if pencere.oturum_is_parcasi is not None:
            return

        if baslat and pencere.aktif_oturum_id is not None:
            return

        if not baslat and pencere.aktif_oturum_id is None:
            return

        is_parcasi = OturumIsParcasi(
            baslat=baslat,
            kullanici_id=2,
            oturum_id=pencere.aktif_oturum_id
        )

        pencere.oturum_is_parcasi = is_parcasi
        is_parcasi.setParent(pencere)

        is_parcasi.sonuc_hazir.connect(oturum_sonucunu_al)
        is_parcasi.hata_olustu.connect(oturum_hatasini_goster)
        is_parcasi.finished.connect(oturum_islemi_bitti)

        pencere.sayfalar["genel"].izleme_dugmesi.setEnabled(False)

        is_parcasi.start()

    pencere.izleme_istegi.connect(izleme_istegini_isle)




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
    pencere.referans_deneyi = ReferansDeneyi(pencere.sayfalar["kalibrasyon"])
    pencere.sayfalar["kalibrasyon"].referans_karti_duzeni.addWidget(pencere.referans_deneyi)
    pencere.referans_deneyi.kapatmaya_hazir.connect(pencere.close)
    pencere.canli_baseline = CanliBaselineBaglantisi(pencere.veri_kaynagi, pencere.referans_deneyi, pencere)
    pencere.referans_istegi.connect(pencere.canli_baseline.istek)
    pencere.canli_baseline.kapatmaya_hazir.connect(pencere.close)
    pencere.show()
    if "--kadraj-deneyi" in sys.argv or "--baseline-deneyi" in sys.argv:
        pencere.sayfa_ac("kalibrasyon")
    # Tek seferlik ilk yükleme; düzenli SQL sorgusu atan bir timer değildir.
    QTimer.singleShot(0, pencere.genel_bakis_baglantisi.yenile)
    sys.exit(uygulama.exec_())


if __name__ == "__main__":
    main()
