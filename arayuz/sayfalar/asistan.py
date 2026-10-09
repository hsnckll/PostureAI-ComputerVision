"""Örnek kayıtlara dayanan sohbet ekranı; gerçek API bağlantısı içermez."""

import math

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QTextOption
from PyQt5.QtWidgets import (
    QFrame, QGridLayout, QHBoxLayout, QLineEdit, QScrollArea,
    QSizePolicy, QTextEdit, QVBoxLayout, QWidget,
)

from arayuz.bilesenler import Kart, Rozet, dugme, etiket


class BalonMetni(QTextEdit):
    """Uzun sözcükleri de kaydırır; kendi kaydırma çubuğunu oluşturmaz."""

    def __init__(self, metin, parent=None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setFrameShape(QFrame.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setWordWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setMinimumWidth(0)
        self.setStyleSheet("background: transparent; color: #172F3C; border: 0; font-size: 13px;")
        self.document().setDocumentMargin(0)
        self.setPlainText(metin)
        self.document().documentLayout().documentSizeChanged.connect(self._yuksekligi_ayarla)

    def _yuksekligi_ayarla(self, _boyut=None):
        yukseklik = max(26, math.ceil(self.document().size().height()) + 6)
        if self.height() != yukseklik:
            self.setFixedHeight(yukseklik)

    def resizeEvent(self, olay):
        super().resizeEvent(olay)
        self.document().setTextWidth(max(1, self.viewport().width()))
        self._yuksekligi_ayarla()


class YapayZekaSayfasi(QWidget):
    def __init__(self, veri_kaynagi, parent=None):
        super().__init__(parent)
        self.veri_kaynagi = veri_kaynagi
        self.bekleyen_soru = None
        self.oneri_sutun_sayisi = 0
        self.yanit_zamanlayicisi = QTimer(self)
        self.yanit_zamanlayicisi.setSingleShot(True)
        self.yanit_zamanlayicisi.timeout.connect(self._yaniti_goster)

        ana_duzen = QVBoxLayout(self)
        ana_duzen.setContentsMargins(0, 0, 0, 0)
        ana_duzen.setSpacing(12)
        self.tanitim_alani = QWidget()
        baslik_satiri = QHBoxLayout(self.tanitim_alani)
        baslik_satiri.setContentsMargins(0, 0, 0, 0)
        tanitim = QVBoxLayout()
        tanitim.setSpacing(5)
        tanitim.addWidget(etiket("Duruş günlüğünü birlikte inceleyelim", "alt_baslik"))
        tanitim.addWidget(etiket("Örnek kayıtlarını sor, değişimleri keşfet.", "ikincil"))
        baslik_satiri.addLayout(tanitim, 1)
        baslik_satiri.addWidget(Rozet("Demo asistan"))
        ana_duzen.addWidget(self.tanitim_alani)

        self.oneri_alani = QWidget()
        self.oneri_duzeni = QGridLayout(self.oneri_alani)
        self.oneri_duzeni.setContentsMargins(0, 0, 0, 0)
        self.oneri_duzeni.setSpacing(8)
        self.oneri_dugmeleri = []
        for soru in ("Bugünkü kayıtlarım nasıl?", "Haftalık raporumu özetle", "5 dakika kuralı nasıl çalışır?"):
            oneri_dugmesi = dugme(soru)
            oneri_dugmesi.setMinimumHeight(38)
            oneri_dugmesi.setMinimumWidth(0)
            oneri_dugmesi.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            oneri_dugmesi.clicked.connect(lambda _=False, metin=soru: self._oneriyi_gonder(metin))
            self.oneri_dugmeleri.append(oneri_dugmesi)
        ana_duzen.addWidget(self.oneri_alani)
        self._onerileri_yerlestir(1)

        sohbet_karti = Kart()
        sohbet_karti.icerik.setSpacing(12)
        sohbet_basligi = QHBoxLayout()
        sohbet_basligi.addWidget(etiket("Sohbet", "alt_baslik"))
        sohbet_basligi.addStretch()
        self.temizle_dugmesi = dugme("Geçmişi temizle")
        self.temizle_dugmesi.clicked.connect(self._gecmisi_temizle)
        sohbet_basligi.addWidget(self.temizle_dugmesi)
        sohbet_karti.icerik.addLayout(sohbet_basligi)

        self.mesaj_kaydirma_alani = QScrollArea()
        self.mesaj_kaydirma_alani.setWidgetResizable(True)
        self.mesaj_kaydirma_alani.setFrameShape(QFrame.NoFrame)
        self.mesaj_kaydirma_alani.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.mesaj_kaydirma_alani.setStyleSheet("QScrollArea { background: white; border: 0; }")
        mesaj_kapsayicisi = QWidget()
        mesaj_kapsayicisi.setObjectName("mesajKapsayicisi")
        mesaj_kapsayicisi.setStyleSheet("QWidget#mesajKapsayicisi { background: white; }")
        self.mesaj_duzeni = QVBoxLayout(mesaj_kapsayicisi)
        self.mesaj_duzeni.setContentsMargins(0, 10, 8, 10)
        self.mesaj_duzeni.setSpacing(14)
        self.mesaj_duzeni.addStretch()
        self.mesaj_kaydirma_alani.setWidget(mesaj_kapsayicisi)
        sohbet_karti.icerik.addWidget(self.mesaj_kaydirma_alani, 1)

        self.yanit_durumu_etiketi = etiket("Örnek veriler kullanılır · Yapay zekâ bağlantısı henüz etkin değil.", "kucuk")
        sohbet_karti.icerik.addWidget(self.yanit_durumu_etiketi)
        mesaj_yazma_satiri = QHBoxLayout()
        mesaj_yazma_satiri.setSpacing(10)
        self.mesaj_girisi = QLineEdit()
        self.mesaj_girisi.setPlaceholderText("Duruş kayıtların hakkında bir soru yaz…")
        self.mesaj_girisi.setAccessibleName("Asistana gönderilecek mesaj")
        self.mesaj_girisi.setMaxLength(2000)
        self.mesaj_girisi.setMinimumHeight(46)
        self.mesaj_girisi.returnPressed.connect(self._soru_gonder)
        self.gonder_dugmesi = dugme("Gönder", birincil=True)
        self.gonder_dugmesi.setMinimumHeight(46)
        self.gonder_dugmesi.clicked.connect(self._soru_gonder)
        mesaj_yazma_satiri.addWidget(self.mesaj_girisi, 1)
        mesaj_yazma_satiri.addWidget(self.gonder_dugmesi)
        sohbet_karti.icerik.addLayout(mesaj_yazma_satiri)
        ana_duzen.addWidget(sohbet_karti, 1)
        self._karsilama_ekle()

    def _mesaj_ekle(self, metin, kullanici=False):
        satir = QWidget()
        satir_duzeni = QHBoxLayout(satir)
        satir_duzeni.setContentsMargins(0, 0, 0, 0)
        balon = QFrame()
        balon.setObjectName("sohbetBalonu")
        balon.setMaximumWidth(780)
        renk = "#E2F4F0" if kullanici else "#F3F6F7"
        balon.setStyleSheet(f"QFrame#sohbetBalonu {{ background: {renk}; border-radius: 14px; }}")
        balon_duzeni = QVBoxLayout(balon)
        balon_duzeni.setContentsMargins(16, 12, 16, 12)
        balon_duzeni.setSpacing(6)
        balon_duzeni.addWidget(etiket("SEN" if kullanici else "POSTUREAI · DEMO", "kucuk"))
        balon_duzeni.addWidget(BalonMetni(metin))
        if kullanici:
            satir_duzeni.addStretch(1)
        satir_duzeni.addWidget(balon, 9)
        if not kullanici:
            satir_duzeni.addStretch(1)
        self.mesaj_duzeni.insertWidget(self.mesaj_duzeni.count() - 1, satir)
        QTimer.singleShot(0, self._en_alta_kaydir)

    def _karsilama_ekle(self):
        self._mesaj_ekle("Merhaba! Bugünün kayıtlarını, haftalık raporunu veya uyarı kuralını sorabilirsin. Şimdilik uygulamadaki örnek verilerle hazırlanmış yanıtlar gösteriyorum.")

    def _oneriyi_gonder(self, soru):
        if self.bekleyen_soru is None:
            self.mesaj_girisi.setText(soru)
            self._soru_gonder()

    def _soru_gonder(self):
        soru = self.mesaj_girisi.text().strip()
        if not soru or self.bekleyen_soru is not None:
            return
        self.bekleyen_soru = soru
        self._mesaj_ekle(soru, kullanici=True)
        self.mesaj_girisi.clear()
        self.gonder_dugmesi.setEnabled(False)
        self.yanit_durumu_etiketi.setText("Örnek kayıtlar inceleniyor…")
        self.yanit_zamanlayicisi.start(350)

    def _yaniti_goster(self):
        if self.bekleyen_soru is None:
            return
        self._mesaj_ekle(self.veri_kaynagi.sohbet_yaniti(self.bekleyen_soru))
        self.bekleyen_soru = None
        self.gonder_dugmesi.setEnabled(True)
        self.yanit_durumu_etiketi.setText("Örnek veriler kullanılır · Yapay zekâ bağlantısı henüz etkin değil.")
        self.mesaj_girisi.setFocus()

    def _gecmisi_temizle(self):
        # Bekleyen demo yanıtı temizlenmiş sohbete sonradan eklenmez.
        self.yanit_zamanlayicisi.stop()
        self.bekleyen_soru = None
        while self.mesaj_duzeni.count() > 1:
            oge = self.mesaj_duzeni.takeAt(0)
            oge.widget().deleteLater()
        self.gonder_dugmesi.setEnabled(True)
        self.mesaj_girisi.clear()
        self.yanit_durumu_etiketi.setText("Örnek veriler kullanılır · Yapay zekâ bağlantısı henüz etkin değil.")
        self._karsilama_ekle()

    def _en_alta_kaydir(self):
        kaydirma_cubugu = self.mesaj_kaydirma_alani.verticalScrollBar()
        kaydirma_cubugu.setValue(kaydirma_cubugu.maximum())

    def _onerileri_yerlestir(self, sutun_sayisi):
        if sutun_sayisi == self.oneri_sutun_sayisi:
            return
        self.oneri_sutun_sayisi = sutun_sayisi
        for dugme_ogesi in self.oneri_dugmeleri:
            self.oneri_duzeni.removeWidget(dugme_ogesi)
        for sira, dugme_ogesi in enumerate(self.oneri_dugmeleri):
            self.oneri_duzeni.addWidget(dugme_ogesi, sira // sutun_sayisi, sira % sutun_sayisi)

    def resizeEvent(self, olay):
        super().resizeEvent(olay)
        # Küçük ekranlarda yazma alanı ve okunabilir mesaj geçmişi önceliklidir.
        self.tanitim_alani.setVisible(self.height() >= 450)
        self.oneri_alani.setVisible(self.height() >= 390)
        gereken_genislik = sum(oge.sizeHint().width() for oge in self.oneri_dugmeleri) + 16
        self._onerileri_yerlestir(3 if self.width() >= gereken_genislik else 1)
