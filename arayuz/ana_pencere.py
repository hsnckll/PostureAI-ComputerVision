"""Yan menü, başlık ve sayfalar arasındaki geçişi yöneten ana pencere."""

from PyQt5.QtCore import QSize, Qt
from PyQt5.QtGui import QKeySequence
from PyQt5.QtWidgets import (QApplication, QButtonGroup, QFrame, QHBoxLayout,
                            QMainWindow, QMenu, QScrollArea, QShortcut,
                            QSizePolicy, QStackedWidget, QVBoxLayout, QWidget)

from arayuz.bilesenler import Rozet, dugme, etiket, ikon
from arayuz.sayfalar.asistan import YapayZekaSayfasi
from arayuz.sayfalar.izleme import GenelBakisSayfasi, KalibrasyonSayfasi
from arayuz.sayfalar.kayitlar import GecmisSayfasi, RaporlarSayfasi
from veriler.ornek_veriler import OrnekVeriKaynagi


class AnaPencere(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PostureAI — Duruş çalışma alanı")
        self.setWindowIcon(ikon("logo", "#159D91", 32))
        self.setMinimumSize(760, 420)
        self.veri_kaynagi = OrnekVeriKaynagi()
        self.sayfa_bilgileri = {
            "genel": ("Genel Bakış", "Duruşuna ayırdığın küçük bir an, gününe iyi bir başlangıç."),
            "gecmis": ("Geçmiş", "Gün içindeki değişimleri ve oturumlarını birlikte incele."),
            "kalibrasyon": ("Kalibrasyon", "Kamera düzenin ve sana özel başlangıç duruşun."),
            "yapay_zeka": ("Yapay Zeka", "Duruş kayıtlarını sorularla keşfet."),
            "raporlar": ("Raporlar", "İlerlemeni gör, sonraki küçük hedefini belirle."),
        }
        self.menu_dugmeleri = {}
        self.sayfa_indeksleri = {}
        self.dar_menu = None
        self._arayuzu_kur()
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
        ust_satir.addWidget(Rozet("●  Demo verileri", "sari"))
        self.bildirim_dugmesi = dugme("")
        self.bildirim_dugmesi.setObjectName("simgeDugmesi")
        self.bildirim_dugmesi.setIcon(ikon("bildirim"))
        self.bildirim_dugmesi.setToolTip("Örnek bildirimleri göster")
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
        self.surum_etiketi = etiket("Masaüstü demo  ·  v0.1", "kucuk", False)
        self.menu_duzeni.addWidget(self.surum_etiketi)
        return self.yan_menu

    def sayfa_ac(self, anahtar):
        if anahtar not in self.sayfa_indeksleri:
            return
        self.sayfa_yigini.setCurrentIndex(self.sayfa_indeksleri[anahtar])
        self.sayfa_basligi.setText(self.sayfa_bilgileri[anahtar][0])
        self.sayfa_aciklamasi.setText(self.sayfa_bilgileri[anahtar][1])
        self.menu_dugmeleri[anahtar].setChecked(True)

    def _bildirimleri_goster(self):
        menu = QMenu(self)
        menu.setStyleSheet("QMenu { background: white; border: 1px solid #DDE6E9; padding: 8px; } QMenu::item { padding: 10px 18px; } QMenu::item:selected { background: #E7F5F1; }")
        menu.addAction("Bugün 3 örnek uyarı kaydı · Geçmişi aç", lambda: self.sayfa_ac("gecmis"))
        menu.addAction("Kamera düzenini incele", lambda: self.sayfa_ac("kalibrasyon"))
        menu.exec_(self.bildirim_dugmesi.mapToGlobal(self.bildirim_dugmesi.rect().bottomLeft()))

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
