"""Yan menü, başlık ve sayfalar arasındaki geçişi yöneten ana pencere."""

from PyQt5.QtCore import QSize, Qt, pyqtSignal, pyqtSlot
from PyQt5.QtGui import QKeySequence
from PyQt5.QtWidgets import (QApplication, QButtonGroup, QFrame, QHBoxLayout,
                            QMainWindow, QMenu, QScrollArea, QShortcut,
                            QSizePolicy, QStackedWidget, QVBoxLayout, QWidget)

from arayuz.bilesenler import Rozet, dugme, etiket, ikon, sayi_var
from arayuz.sayfalar.asistan import YapayZekaSayfasi
from arayuz.sayfalar.izleme import GenelBakisSayfasi, KalibrasyonSayfasi
from arayuz.sayfalar.kayitlar import GecmisSayfasi, RaporlarSayfasi
from veriler.uygulama_verileri import UygulamaVerileri


class AnaPencere(QMainWindow):
    # İleride backend bu isteklere bağlanır; ekran işlem sonucunu veri kaynağından alır.
    izleme_istegi = pyqtSignal(bool)
    referans_istegi = pyqtSignal(str)
    yerlesim_istegi = pyqtSignal(str)
    sohbet_istegi = pyqtSignal(int, str)
    kayit_istegi = pyqtSignal(object, str)
    rapor_istegi = pyqtSignal(str)
    ozet_istegi = pyqtSignal()

    def __init__(self, veri_kaynagi=None):
        super().__init__()
        self.setWindowTitle("PostureAI — Duruş çalışma alanı")
        self.setWindowIcon(ikon("logo", "#159D91", 32))
        self.setMinimumSize(760, 420)
        self.veri_kaynagi = veri_kaynagi if veri_kaynagi is not None else UygulamaVerileri(self)
        self.sayfa_bilgileri = {
            "genel": ("Genel Bakış", "Duruşuna ayırdığın küçük bir an, gününe iyi bir başlangıç."),
            "gecmis": ("Geçmiş", "Gün içindeki değişimleri ve oturumlarını birlikte incele."),
            "kalibrasyon": ("Kalibrasyon", "Kamera düzenin ve sana özel başlangıç duruşun."),
            "yapay_zeka": ("Yapay Zeka", "Duruş ve genel egzersiz bilgilerini kaynaklarıyla keşfet."),
            "raporlar": ("Raporlar", "İlerlemeni gör, sonraki küçük hedefini belirle."),
        }
        self.menu_dugmeleri = {}
        self.sayfa_indeksleri = {}
        self.dar_menu = None
        self._arayuzu_kur()
        self.veri_kaynagi.veri_degisti.connect(self._veri_durumunu_guncelle)
        self._veri_durumunu_guncelle("tum")
        self.sayfa_ac("genel")
        kullanilabilir_alan = QApplication.primaryScreen().availableGeometry()
        self.resize(min(1440, int(kullanilabilir_alan.width() * 0.93)),
                    min(900, int(kullanilabilir_alan.height() * 0.9)))
        self.move(kullanilabilir_alan.center() - self.rect().center())

    def _arayuzu_kur(self):
        zemin = QWidget()
        zemin.setObjectName("uygulamaZemini")
        self.setCentralWidget(zemin)
        ana_duzen = QHBoxLayout(zemin)
        ana_duzen.setContentsMargins(16, 16, 22, 16)
        ana_duzen.setSpacing(26)
        ana_duzen.addWidget(self._yan_menu_olustur())
        sag_alan = QWidget()
        self.sag_duzen = QVBoxLayout(sag_alan)
        self.sag_duzen.setContentsMargins(0, 10, 0, 0)
        self.sag_duzen.setSpacing(22)

        ust_satir = QHBoxLayout()
        baslik_duzeni = QVBoxLayout()
        baslik_duzeni.setSpacing(5)
        self.sayfa_basligi = etiket("", "baslik")
        self.sayfa_aciklamasi = etiket("", "ikincil")
        baslik_duzeni.addWidget(self.sayfa_basligi)
        baslik_duzeni.addWidget(self.sayfa_aciklamasi)
        ust_satir.addLayout(baslik_duzeni, 1)
        self.veri_durumu_rozeti = Rozet("Veri bekleniyor", "sari")
        ust_satir.addWidget(self.veri_durumu_rozeti)
        self.bildirim_dugmesi = dugme("")
        self.bildirim_dugmesi.setObjectName("simgeDugmesi")
        self.bildirim_dugmesi.setIcon(ikon("bildirim"))
        self.bildirim_dugmesi.setToolTip("Uyarı kayıtlarını göster")
        self.bildirim_dugmesi.setAccessibleName("Bildirimler")
        self.bildirim_dugmesi.clicked.connect(self._bildirimleri_goster)
        ust_satir.addSpacing(6)
        ust_satir.addWidget(self.bildirim_dugmesi)
        self.sag_duzen.addLayout(ust_satir)

        self.sayfa_yigini = QStackedWidget()
        self.sayfalar = {
            "genel": GenelBakisSayfasi(self.veri_kaynagi),
            "gecmis": GecmisSayfasi(self.veri_kaynagi),
            "kalibrasyon": KalibrasyonSayfasi(self.veri_kaynagi),
            "yapay_zeka": YapayZekaSayfasi(self.veri_kaynagi),
            "raporlar": RaporlarSayfasi(self.veri_kaynagi),
        }
        for anahtar, sayfa in self.sayfalar.items():
            if anahtar == "yapay_zeka":
                gorunum = sayfa
            else:
                gorunum = QScrollArea()
                gorunum.setWidgetResizable(True)
                gorunum.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
                gorunum.setWidget(sayfa)
            self.sayfa_indeksleri[anahtar] = self.sayfa_yigini.addWidget(gorunum)
        self.sayfalar["genel"].sayfa_istegi.connect(self.sayfa_ac)
        self.sayfalar["genel"].izleme_istegi.connect(self.izleme_istegi.emit)
        self.sayfalar["genel"].yenile_istegi.connect(self.ozet_istegi.emit)
        self.sayfalar["kalibrasyon"].referans_istegi.connect(self.referans_istegi.emit)
        self.sayfalar["kalibrasyon"].yerlesim_istegi.connect(self.yerlesim_istegi.emit)
        self.sayfalar["yapay_zeka"].soru_istegi.connect(self.sohbet_istegi.emit)
        self.sayfalar["gecmis"].kayit_istegi.connect(self.kayit_istegi.emit)
        self.sayfalar["raporlar"].rapor_istegi.connect(self.rapor_istegi.emit)
        self.sag_duzen.addWidget(self.sayfa_yigini, 1)
        self.alt_bilgi = QWidget()
        alt_satir = QHBoxLayout(self.alt_bilgi)
        alt_satir.setContentsMargins(0, 0, 0, 0)
        alt_satir.addWidget(etiket("POSTUREAI  /  ÇALIŞMA ALANI", "kucuk", False))
        alt_satir.addStretch()
        alt_satir.addWidget(etiket("Daha farkında, daha dengeli.", "kucuk", False))
        self.sag_duzen.addWidget(self.alt_bilgi)
        ana_duzen.addWidget(sag_alan, 1)

    def _yan_menu_olustur(self):
        self.yan_menu = QFrame()
        self.yan_menu.setObjectName("yanMenu")
        self.menu_duzeni = QVBoxLayout(self.yan_menu)
        self.menu_duzeni.setContentsMargins(18, 26, 18, 20)
        self.menu_duzeni.setSpacing(8)
        marka_satiri = QHBoxLayout()
        marka_satiri.setSpacing(10)
        logo = etiket("")
        logo.setPixmap(ikon("logo", "#64D7C6", 34).pixmap(34, 34))
        logo.setFixedSize(36, 40)
        marka_satiri.addWidget(logo)
        self.marka_etiketi = etiket("PostureAI", "marka", False)
        marka_satiri.addWidget(self.marka_etiketi)
        self.menu_duzeni.addLayout(marka_satiri)
        self.menu_aciklamasi = etiket("DURUŞ ÇALIŞMA ALANI", "kucuk", False)
        self.menu_aciklamasi.setContentsMargins(2, 2, 0, 20)
        self.menu_duzeni.addWidget(self.menu_aciklamasi)
        self.menu_duzeni.addSpacing(22)
        self.menu_grubu = QButtonGroup(self)
        self.menu_grubu.setExclusive(True)
        for sira, (anahtar, (baslik, _)) in enumerate(self.sayfa_bilgileri.items()):
            buton = dugme(baslik)
            buton.setCheckable(True)
            buton.setIcon(ikon(anahtar, "#A7C8D0", 23))
            buton.setIconSize(QSize(23, 23))
            buton.setMinimumHeight(54)
            buton.setToolTip(f"{baslik} · Ctrl+{sira + 1}")
            buton.setAccessibleName(baslik)
            buton.clicked.connect(lambda secili=False, ad=anahtar: self.sayfa_ac(ad))
            self.menu_grubu.addButton(buton)
            self.menu_dugmeleri[anahtar] = buton
            self.menu_duzeni.addWidget(buton)
            kisayol = QShortcut(QKeySequence(f"Ctrl+{sira + 1}"), self)
            kisayol.activated.connect(lambda ad=anahtar: self.sayfa_ac(ad))
        self.menu_duzeni.addStretch(1)
        self.menu_alt_karti = QFrame()
        self.menu_alt_karti.setObjectName("menuAlt")
        alt_duzen = QVBoxLayout(self.menu_alt_karti)
        alt_duzen.setContentsMargins(14, 15, 14, 15)
        alt_duzen.setSpacing(8)
        alt_duzen.addWidget(etiket("Küçük adımlar.\nDaha iyi alışkanlıklar.", "menuAltBaslik"))
        alt_duzen.addWidget(etiket("Günün içindeki duruşunu birlikte keşfedelim.", "kucuk"))
        self.menu_duzeni.addWidget(self.menu_alt_karti)
        self.menu_duzeni.addSpacing(12)
        self.surum_etiketi = etiket("Masaüstü uygulaması  ·  v0.2", "kucuk", False)
        self.menu_duzeni.addWidget(self.surum_etiketi)
        return self.yan_menu

    def sayfa_ac(self, anahtar):
        if anahtar not in self.sayfa_indeksleri:
            return
        self.sayfa_yigini.setCurrentIndex(self.sayfa_indeksleri[anahtar])
        self.sayfa_basligi.setText(self.sayfa_bilgileri[anahtar][0])
        self.sayfa_aciklamasi.setText(self.sayfa_bilgileri[anahtar][1])
        self.menu_dugmeleri[anahtar].setChecked(True)
        self._veri_durumunu_guncelle("tum")

        if anahtar == "genel":
            self.ozet_istegi.emit()
        elif anahtar == "gecmis":
            sayfa = self.sayfalar["gecmis"]
            self.kayit_istegi.emit(sayfa.tarih_secimi.date().toPyDate(), sayfa.olcum_secimi.currentData())
        elif anahtar == "raporlar":
            self.rapor_istegi.emit(self.sayfalar["raporlar"].secilen_donem)

    def _bildirimleri_goster(self):
        menu = QMenu(self)
        menu.setStyleSheet("QMenu { background: white; border: 1px solid #DDE6E9; padding: 8px; } QMenu::item { padding: 10px 18px; } QMenu::item:selected { background: #E7F5F1; }")
        durum, _ = self.veri_kaynagi.durum_al("ozet")
        gunluk_durum, _ = self.veri_kaynagi.durum_al("gunluk")
        if gunluk_durum != "veri_yok":
            durum = gunluk_durum
        sayi = self.veri_kaynagi.ozet_al()["uyari_sayisi"]
        if durum == "hazir" and sayi_var(sayi):
            menu.addAction(f"Bugün {sayi:g} uyarı · Geçmişi aç", lambda: self.sayfa_ac("gecmis"))
        else:
            menu.addAction("Henüz uyarı bilgisi gelmedi").setEnabled(False)
        menu.addAction("Kamera düzenini incele", lambda: self.sayfa_ac("kalibrasyon"))
        menu.exec_(self.bildirim_dugmesi.mapToGlobal(self.bildirim_dugmesi.rect().bottomLeft()))

    @pyqtSlot(str)
    def _veri_durumunu_guncelle(self, kanal):
        if self.sayfa_yigini.currentWidget() is self.sayfalar["yapay_zeka"]:
            if kanal not in ("sohbet", "sohbet_listesi", "baglanti", "tum"):
                return
            durum, aciklama = self.veri_kaynagi.durum_al("sohbet")
            if not self.veri_kaynagi.baglantilar["asistan"]:
                metin = "Asistan ayarı eksik" if durum == "hata" else "Bağlantı bekleniyor"
            elif self.veri_kaynagi.sohbet_depo_isleniyor:
                metin = "Sohbetler yükleniyor"
            elif self.veri_kaynagi.durum_al("sohbet_listesi")[0] == "hata":
                metin = "Sohbetler okunamadı"
            elif self.veri_kaynagi.sohbet_bekleniyor:
                metin = "Yanıt hazırlanıyor"
            else:
                metin = "Yanıt alınamadı" if durum == "hata" else "Asistan hazır"
            self.veri_durumu_rozeti.setText(metin)
            self.veri_durumu_rozeti.setToolTip(aciklama)
            return
        if self.sayfa_yigini.currentIndex() == self.sayfa_indeksleri["gecmis"]:
            if kanal not in ("gecmis", "tum"):
                return
            sayfa = self.sayfalar["gecmis"]
            anahtar = (sayfa.tarih_secimi.date().toPyDate(), sayfa.olcum_secimi.currentData())
            durum, aciklama = self.veri_kaynagi.durum_al("gecmis", anahtar)
            self.veri_durumu_rozeti.setText({"veri_yok": "Veri bekleniyor", "yukleniyor": "Geçmiş yükleniyor",
                                          "hata": "Geçmiş okunamadı", "hazir": "Geçmiş güncel"}[durum])
            self.veri_durumu_rozeti.setToolTip(aciklama)
            return
        if self.sayfa_yigini.currentIndex() == self.sayfa_indeksleri["raporlar"]:
            if kanal not in ("rapor", "tum"):
                return
            donem = self.sayfalar["raporlar"].secilen_donem
            durum, aciklama = self.veri_kaynagi.durum_al("rapor", donem)
            self.veri_durumu_rozeti.setText({"veri_yok": "Veri bekleniyor", "yukleniyor": "Rapor yükleniyor",
                                          "hata": "Rapor okunamadı", "hazir": "Rapor güncel"}[durum])
            self.veri_durumu_rozeti.setToolTip(aciklama)
            return
        if kanal not in ("ozet", "gunluk", "tum"):
            return
        durum, aciklama = self.veri_kaynagi.durum_al("ozet")
        gunluk_durum, gunluk_aciklama = self.veri_kaynagi.durum_al("gunluk")
        if gunluk_durum != "veri_yok":
            durum, aciklama = gunluk_durum, gunluk_aciklama
        aktif = self.veri_kaynagi.ozet_al()["izleme_aktif"]
        metin = {"veri_yok": "Veri bekleniyor", "yukleniyor": "Veriler yükleniyor",
                 "hata": "Veri kaynağı hatası", "hazir": "İzleme aktif" if aktif else "Veriler güncel"}
        self.veri_durumu_rozeti.setText(metin[durum])
        self.veri_durumu_rozeti.setToolTip(aciklama)

    def resizeEvent(self, olay):
        super().resizeEvent(olay)
        if not hasattr(self, "yan_menu"):
            return
        # Kısa pencerelerde sayfa içeriğine, özellikle sohbet geçmişine alan aç.
        kisa = self.height() < 600
        self.alt_bilgi.setVisible(not kisa)
        self.sayfa_aciklamasi.setVisible(not kisa)
        self.sag_duzen.setSpacing(14 if kisa else 22)
        for buton in self.menu_dugmeleri.values():
            buton.setMinimumHeight(46 if kisa else 54)
        dar = self.width() < 1120
        if dar == self.dar_menu:
            return
        self.dar_menu = dar
        self.yan_menu.setFixedWidth(82 if dar else 252)
        self.menu_duzeni.setContentsMargins(10 if dar else 18, 26, 10 if dar else 18, 20)
        for anahtar, buton in self.menu_dugmeleri.items():
            buton.setText("" if dar else self.sayfa_bilgileri[anahtar][0])
        for widget in [self.marka_etiketi, self.menu_aciklamasi, self.menu_alt_karti, self.surum_etiketi]:
            widget.setVisible(not dar)

    def closeEvent(self, olay):
        beklenenler = []
        for ad, sayfa in (("asistan_baglantisi", "yapay_zeka"), ("genel_bakis_baglantisi", "genel"),
                          ("gecmis_baglantisi", "gecmis"), ("rapor_baglantisi", "raporlar"),
                          ("yerlesim_algilama", "kalibrasyon"), ("canli_baseline", "kalibrasyon"),
                          ("canli_izleme", "genel")):
            baglanti = getattr(self, ad, None)
            if baglanti is not None and not baglanti.kapat():
                beklenenler.append(sayfa)
        if beklenenler:
            # Devam eden işler biter; pencere donmaz ve thread'ler zorla yok edilmez.
            self.sayfa_ac(beklenenler[0])
            olay.ignore()
            return
        super().closeEvent(olay)
