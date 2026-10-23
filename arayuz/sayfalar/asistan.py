"""Sohbet isteğini backend'e iletir; yalnız gelen gerçek yanıtları gösterir."""

import math
from html import escape

from PyQt5.QtCore import Qt, QTimer, QVariant, pyqtSignal, pyqtSlot
from PyQt5.QtGui import QDesktopServices, QTextOption
from PyQt5.QtWidgets import (
    QFrame, QGridLayout, QHBoxLayout, QLineEdit, QProgressBar, QScrollArea,
    QSizePolicy, QTextBrowser, QVBoxLayout, QWidget,
)

from arayuz.bilesenler import Kart, Rozet, dugme, etiket
from asistan.saglik_asistani import kaynak_adresi_uygun


class BalonMetni(QTextBrowser):
    """Uzun sözcükleri de kaydırır; kendi kaydırma çubuğunu oluşturmaz."""

    def __init__(self, metin, parent=None, bicimli=False):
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
        self.document().setDefaultStyleSheet("a { color: #108C82; text-decoration: underline; }")
        self.setOpenLinks(False)
        self.setOpenExternalLinks(False)
        self.anchorClicked.connect(self._kaynagi_ac)
        if bicimli:
            # Modelin HTML üretmesine izin verme; başlık/liste/kalın yazıyı koru.
            self.setMarkdown(escape(metin, quote=False))
        else:
            self.setPlainText(metin)
        self.document().documentLayout().documentSizeChanged.connect(self._yuksekligi_ayarla)

    def _kaynagi_ac(self, adres):
        # Mesaj içindeki yerel dosya veya rastgele site bağlantısı açılmaz.
        if kaynak_adresi_uygun(adres.toString()):
            QDesktopServices.openUrl(adres)

    def loadResource(self, tur, adres):
        # Markdown içindeki resimler yerel dosya veya uzaktan içerik yüklemesin.
        return QVariant()

    def _yuksekligi_ayarla(self, _boyut=None):
        yukseklik = max(26, math.ceil(self.document().size().height()) + 6)
        if self.height() != yukseklik:
            self.setFixedHeight(yukseklik)

    def resizeEvent(self, olay):
        super().resizeEvent(olay)
        self.document().setTextWidth(max(1, self.viewport().width()))
        self._yuksekligi_ayarla()


class YapayZekaSayfasi(QWidget):
    soru_istegi = pyqtSignal(int, str)

    def __init__(self, veri_kaynagi, parent=None):
        super().__init__(parent)
        self.veri_kaynagi = veri_kaynagi
        self.oneri_sutun_sayisi = 0

        ana_duzen = QVBoxLayout(self)
        ana_duzen.setContentsMargins(0, 0, 0, 0)
        ana_duzen.setSpacing(12)
        self.tanitim_alani = QWidget()
        baslik_satiri = QHBoxLayout(self.tanitim_alani)
        baslik_satiri.setContentsMargins(0, 0, 0, 0)
        tanitim = QVBoxLayout()
        tanitim.setSpacing(5)
        tanitim.addWidget(etiket("Duruşunu konuşalım", "alt_baslik"))
        tanitim.addWidget(etiket("Sorularını sor, kaynaklı genel hareket ve egzersiz bilgilerini keşfet.", "ikincil"))
        baslik_satiri.addLayout(tanitim, 1)
        self.baglanti_rozeti = Rozet("Bağlantı bekleniyor", "gri")
        baslik_satiri.addWidget(self.baglanti_rozeti)
        ana_duzen.addWidget(self.tanitim_alani)

        self.oneri_alani = QWidget()
        self.oneri_duzeni = QGridLayout(self.oneri_alani)
        self.oneri_duzeni.setContentsMargins(0, 0, 0, 0)
        self.oneri_duzeni.setSpacing(8)
        self.oneri_dugmeleri = []
        for soru in ("Masa başında nasıl hareketli kalabilirim?", "Boyun tutulmasında nelere dikkat etmeliyim?", "Duruş için genel egzersiz bilgisi verir misin?"):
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
        # Yeni mesajın boyutu hesaplanınca da son mesaja kaydır.
        self.mesaj_kaydirma_alani.verticalScrollBar().rangeChanged.connect(
            lambda _alt, _ust: self._en_alta_kaydir())
        sohbet_karti.icerik.addWidget(self.mesaj_kaydirma_alani, 1)

        self.yanit_durumu_etiketi = etiket("Yapay zekâ bağlantısı henüz kurulmadı.", "kucuk")
        durum_satiri = QHBoxLayout()
        durum_satiri.addWidget(self.yanit_durumu_etiketi, 1)
        self.yanit_ilerlemesi = QProgressBar()
        self.yanit_ilerlemesi.setRange(0, 0)
        self.yanit_ilerlemesi.setTextVisible(False)
        self.yanit_ilerlemesi.setFixedSize(110, 5)
        self.yanit_ilerlemesi.hide()
        durum_satiri.addWidget(self.yanit_ilerlemesi)
        sohbet_karti.icerik.addLayout(durum_satiri)
        mesaj_yazma_satiri = QHBoxLayout()
        mesaj_yazma_satiri.setSpacing(10)
        self.mesaj_girisi = QLineEdit()
        self.mesaj_girisi.setPlaceholderText("Duruş, boyun veya sırt hakkında sorunu yaz…")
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
        sohbet_karti.icerik.addWidget(etiket("Genel bilgi sağlar; muayene ve kişisel tedavinin yerine geçmez. Mesajların yanıt için yapay zekâ hizmetine gönderilir.", "kucuk"))
        ana_duzen.addWidget(sohbet_karti, 1)
        self.veri_kaynagi.veri_degisti.connect(self.verileri_guncelle)
        self.verileri_guncelle()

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
        balon_duzeni.addWidget(etiket("SEN" if kullanici else "POSTUREAI", "kucuk"))
        balon_duzeni.addWidget(BalonMetni(metin, bicimli=not kullanici))
        if kullanici:
            satir_duzeni.addStretch(1)
        satir_duzeni.addWidget(balon, 9)
        if not kullanici:
            satir_duzeni.addStretch(1)
        self.mesaj_duzeni.insertWidget(self.mesaj_duzeni.count() - 1, satir)
        QTimer.singleShot(0, self._en_alta_kaydir)

    def _karsilama_ekle(self):
        self._mesaj_ekle("Merhaba! Duruş, boyun ve sırt konularında genel bilgi edinmene yardımcı olabilirim.\n\nSorunu anlatabilirsin. Gerekirse birkaç soru sorarım; kaynak kullandığımda bağlantılarını yanıtın altında gösteririm.")

    def _oneriyi_gonder(self, soru):
        if not self.veri_kaynagi.sohbet_bekleniyor and not self.veri_kaynagi.sohbet_islem_suruyor:
            self.mesaj_girisi.setText(soru)
            self._soru_gonder()

    def _soru_gonder(self):
        soru = self.mesaj_girisi.text().strip()
        if (not soru or self.veri_kaynagi.sohbet_bekleniyor
                or self.veri_kaynagi.sohbet_islem_suruyor
                or not self.veri_kaynagi.baglantilar["asistan"]):
            return
        self.mesaj_girisi.clear()
        istek_no = self.veri_kaynagi.sohbet_sorusunu_ekle(soru)
        self.soru_istegi.emit(istek_no, soru)

    def _gecmisi_temizle(self):
        self.veri_kaynagi.sohbeti_temizle()

    @pyqtSlot(str)
    def verileri_guncelle(self, kanal="tum"):
        if kanal not in ("sohbet", "baglanti", "tum"):
            return
        # Ekranı merkezi mesaj listesiyle eşleştir; uydurma yanıt üretme.
        if kanal in ("sohbet", "tum"):
            self._mesajlari_goster()
        bagli = self.veri_kaynagi.baglantilar["asistan"]
        bekliyor = self.veri_kaynagi.sohbet_bekleniyor or self.veri_kaynagi.sohbet_islem_suruyor
        daha_once_yazabiliyordu = self.mesaj_girisi.isEnabled()
        self.gonder_dugmesi.setEnabled(bagli and not bekliyor)
        self.mesaj_girisi.setEnabled(bagli and not bekliyor)
        self.baglanti_rozeti.setText("Yanıt hazırlanıyor" if bekliyor else "Asistan hazır" if bagli else "Bağlantı bekleniyor")
        self.yanit_ilerlemesi.setVisible(bekliyor)
        for oneri in self.oneri_dugmeleri:
            oneri.setEnabled(bagli and not bekliyor)
        durum, aciklama = self.veri_kaynagi.durum_al("sohbet")
        if not bagli:
            metin = aciklama or "Yapay zekâ bağlantısı henüz kurulmadı."
        elif durum == "hata":
            metin = "Yanıt alınamadı: " + aciklama
        elif self.veri_kaynagi.sohbet_islem_suruyor and not self.veri_kaynagi.sohbet_bekleniyor:
            metin = "Önceki işlem tamamlanıyor; ardından yeni mesaj gönderebilirsin."
        else:
            metin = "Sorun değerlendiriliyor; gerekirse kaynaklar okunuyor…" if bekliyor else "Sorunu yazabilirsin. Enter ile gönder."
        self.yanit_durumu_etiketi.setText(metin)
        if not daha_once_yazabiliyordu and self.mesaj_girisi.isEnabled() and self.isVisible():
            self.mesaj_girisi.setFocus()

    def _mesajlari_goster(self):
        while self.mesaj_duzeni.count() > 1:
            oge = self.mesaj_duzeni.takeAt(0)
            oge.widget().deleteLater()
        mesajlar = self.veri_kaynagi.mesajlari_al()
        if mesajlar:
            for rol, metin in mesajlar:
                self._mesaj_ekle(metin, kullanici=rol == "kullanici")
        else:
            self._karsilama_ekle()
        if self.veri_kaynagi.sohbet_bekleniyor:
            self._mesaj_ekle("Yanıtını hazırlıyorum…")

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
        self.oneri_alani.setVisible(self.height() >= 500 and self.width() >= 850)
        gereken_genislik = sum(oge.sizeHint().width() for oge in self.oneri_dugmeleri) + 16
        self._onerileri_yerlestir(3 if self.width() >= gereken_genislik else 1)
