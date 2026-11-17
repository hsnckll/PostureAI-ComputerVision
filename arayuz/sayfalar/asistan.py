"""Sohbet isteğini backend'e iletir; yalnız gelen gerçek yanıtları gösterir."""

import math
from html import escape

from PyQt5.QtCore import QSignalBlocker, Qt, QTimer, QVariant, pyqtSignal, pyqtSlot
from PyQt5.QtGui import QDesktopServices, QTextOption
from PyQt5.QtWidgets import (
    QFrame, QGridLayout, QHBoxLayout, QLineEdit, QListWidget, QListWidgetItem,
    QMenu, QMessageBox, QProgressBar, QScrollArea, QSizePolicy, QTextBrowser, QVBoxLayout, QWidget,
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
    liste_istegi = pyqtSignal()
    tekrar_istegi = pyqtSignal()
    yeni_sohbet_istegi = pyqtSignal()
    sohbet_acma_istegi = pyqtSignal(int)
    temizleme_istegi = pyqtSignal()

    def __init__(self, veri_kaynagi, parent=None):
        super().__init__(parent)
        self.veri_kaynagi = veri_kaynagi
        self.oneri_sutun_sayisi = 0
        self._gosterilen_sohbet = None
        self._gosterilen_liste = None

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
        for soru in ("Son oturumumu özetle", "Bu hafta en çok hangi saatlerde saptım?", "Duruş için genel egzersiz bilgisi verir misin?"):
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
        self.sohbet_basligi = etiket("Yeni sohbet", "alt_baslik")
        sohbet_basligi.addWidget(self.sohbet_basligi, 1)
        self.dar_sohbet_dugmesi = dugme("Sohbetler")
        self.dar_sohbet_dugmesi.clicked.connect(self._sohbet_menusunu_ac)
        sohbet_basligi.addWidget(self.dar_sohbet_dugmesi)
        self.temizle_dugmesi = dugme("Sohbeti temizle")
        self.temizle_dugmesi.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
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
        self.mesaj_girisi.setPlaceholderText("İzleme kayıtların, duruş, boyun veya sırt hakkında sorunu yaz…")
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
        sohbet_karti.icerik.addWidget(etiket("Serbest sorular ve yanıt için kullanılan sorgu sonuçları Groq’a gönderilir.", "kucuk"))
        icerik = QHBoxLayout()
        icerik.setSpacing(14)
        icerik.addWidget(sohbet_karti, 1)
        self.sohbet_paneli = self._sohbet_panelini_kur()
        icerik.addWidget(self.sohbet_paneli)
        ana_duzen.addLayout(icerik, 1)
        self.veri_kaynagi.veri_degisti.connect(self.verileri_guncelle)
        self.verileri_guncelle()

    def _sohbet_panelini_kur(self):
        panel = Kart()
        panel.setFixedWidth(236)
        panel.icerik.setContentsMargins(14, 17, 14, 14)
        panel.icerik.addWidget(etiket("Sohbetler", "alt_baslik"))
        self.yeni_sohbet_dugmesi = dugme("+  Yeni sohbet", birincil=True)
        self.yeni_sohbet_dugmesi.clicked.connect(self._yeni_sohbet)
        panel.icerik.addWidget(self.yeni_sohbet_dugmesi)
        self.sohbet_listesi = QListWidget()
        self.sohbet_listesi.setAccessibleName("Kayıtlı sohbetler")
        self.sohbet_listesi.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.sohbet_listesi.setTextElideMode(Qt.ElideRight)
        self.sohbet_listesi.setStyleSheet("""
            QListWidget { background: white; border: 0; outline: none; }
            QListWidget::item { padding: 10px; margin: 1px 0; border: 1px solid transparent; border-radius: 8px; }
            QListWidget::item:hover { background: #F0F7F6; }
            QListWidget::item:selected { background: #E2F4F0; color: #126B62; border-color: #C4E3DC; }
            QListWidget::item:focus { border-color: #159D91; }
        """)
        self.sohbet_listesi.itemClicked.connect(self._listedeki_sohbeti_ac)
        self.sohbet_listesi.itemActivated.connect(self._listedeki_sohbeti_ac)
        self.sohbet_liste_durumu = etiket("", "kucuk")
        panel.icerik.addWidget(self.sohbet_liste_durumu)
        self.tekrar_dugmesi = dugme("Tekrar dene")
        self.tekrar_dugmesi.clicked.connect(self.tekrar_istegi.emit)
        panel.icerik.addWidget(self.tekrar_dugmesi)
        panel.icerik.addWidget(self.sohbet_listesi, 1)
        return panel

    def _listedeki_sohbeti_ac(self, oge):
        self.sohbet_acma_istegi.emit(oge.data(Qt.UserRole))

    def _yeni_sohbet(self):
        self.mesaj_girisi.clear()
        self.yeni_sohbet_istegi.emit()
        self.mesaj_girisi.setFocus()

    def _sohbet_menusunu_ac(self):
        menu = QMenu(self)
        menu.addAction("Yeni sohbet", self._yeni_sohbet)
        if self.veri_kaynagi.durum_al("sohbet_listesi")[0] == "hata":
            menu.addAction("Tekrar dene", self.tekrar_istegi.emit)
        sohbetler = self.veri_kaynagi.sohbetleri_al()
        if sohbetler:
            menu.addSeparator()
        for sohbet in sohbetler:
            eylem = menu.addAction(sohbet.baslik.replace("&", "&&"))
            eylem.setCheckable(True)
            eylem.setChecked(sohbet.id == self.veri_kaynagi.sohbet_id)
            eylem.triggered.connect(lambda _secildi=False, kimlik=sohbet.id: self.sohbet_acma_istegi.emit(kimlik))
        menu.exec_(self.dar_sohbet_dugmesi.mapToGlobal(self.dar_sohbet_dugmesi.rect().bottomLeft()))

    def _sohbet_listesini_goster(self):
        veri = self.veri_kaynagi
        sohbetler = veri.sohbetleri_al()
        gorunum = (tuple((sohbet.id, sohbet.baslik) for sohbet in sohbetler), veri.sohbet_id)
        if gorunum != self._gosterilen_liste:
            self._gosterilen_liste = gorunum
            with QSignalBlocker(self.sohbet_listesi):
                self.sohbet_listesi.clear()
                for sohbet in sohbetler:
                    oge = QListWidgetItem(sohbet.baslik)
                    oge.setData(Qt.UserRole, sohbet.id)
                    self.sohbet_listesi.addItem(oge)
                    if sohbet.id == veri.sohbet_id:
                        self.sohbet_listesi.setCurrentItem(oge)
        durum, aciklama = veri.durum_al("sohbet_listesi")
        if veri.sohbet_depo_isleniyor:
            etiket_metni = "Sohbetler yükleniyor…"
        elif durum == "hata":
            etiket_metni = aciklama
        else:
            etiket_metni = "" if sohbetler else "Henüz kayıtlı sohbet yok."
        self.sohbet_liste_durumu.setText(etiket_metni)
        self.sohbet_liste_durumu.setVisible(bool(etiket_metni))
        self.tekrar_dugmesi.setVisible(durum == "hata" and not veri.sohbet_depo_isleniyor)
        self.yeni_sohbet_dugmesi.setEnabled(not veri.sohbet_depo_isleniyor)
        self.dar_sohbet_dugmesi.setEnabled(not veri.sohbet_depo_isleniyor)
        self.sohbet_listesi.setEnabled(not veri.sohbet_depo_isleniyor)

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

    def _karsilama_ekle(self):
        self._mesaj_ekle("Merhaba! İzleme sürelerini, oturumlarını ve belli tarihlerdeki hatırlatmalarını sorabilirsin. "
                        "Duruş, boyun ve sırt hakkında genel bilgi de verebilirim.")

    def _oneriyi_gonder(self, soru):
        if self.gonder_dugmesi.isEnabled():
            self.mesaj_girisi.setText(soru)
            self._soru_gonder()

    def _soru_gonder(self):
        soru = self.mesaj_girisi.text().strip()
        if not soru or not self.gonder_dugmesi.isEnabled():
            return
        self.mesaj_girisi.clear()
        istek_no = self.veri_kaynagi.sohbet_istegini_baslat()
        self.soru_istegi.emit(istek_no, soru)

    def _gecmisi_temizle(self):
        if QMessageBox.question(self, "Sohbeti temizle", "Bu sohbetteki mesajlar silinsin mi?",
                                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes:
            self.temizleme_istegi.emit()

    @pyqtSlot(str)
    def verileri_guncelle(self, kanal="tum"):
        if kanal not in ("sohbet", "sohbet_listesi", "baglanti", "tum"):
            return
        # Ekranı merkezi mesaj listesiyle eşleştir; uydurma yanıt üretme.
        if kanal in ("sohbet", "sohbet_listesi", "tum"):
            self._mesajlari_goster()
        self._sohbet_listesini_goster()
        veri = self.veri_kaynagi
        self.sohbet_basligi.setText(veri.sohbet_basligi_al())
        bagli = veri.baglantilar["asistan"]
        bekliyor = veri.sohbet_bekleniyor
        depo_hazir = veri.durum_al("sohbet_listesi")[0] == "hazir"
        yazabilir = bagli and depo_hazir and not veri.sohbet_depo_isleniyor and not veri.sohbet_islem_suruyor and not bekliyor
        daha_once_yazabiliyordu = self.mesaj_girisi.isEnabled()
        self.gonder_dugmesi.setEnabled(yazabilir)
        self.mesaj_girisi.setEnabled(yazabilir)
        self.temizle_dugmesi.setEnabled(yazabilir and bool(veri.sohbet_id and veri.mesajlari_al()))
        self.baglanti_rozeti.setText("Yanıt hazırlanıyor" if bekliyor else "Asistan hazır" if bagli else "Bağlantı bekleniyor")
        self.yanit_ilerlemesi.setVisible(bekliyor)
        for oneri in self.oneri_dugmeleri:
            oneri.setEnabled(yazabilir)
        durum, aciklama = self.veri_kaynagi.durum_al("sohbet")
        if not bagli:
            metin = aciklama or "Yapay zekâ bağlantısı henüz kurulmadı."
        elif veri.sohbet_depo_isleniyor:
            metin = "Sohbet kayıtları yükleniyor…"
        elif not depo_hazir:
            metin = veri.durum_al("sohbet_listesi")[1] or "Sohbetler yükleniyor…"
        elif durum == "hata":
            metin = "Yanıt alınamadı: " + aciklama
        elif veri.sohbet_islem_suruyor and not bekliyor:
            metin = "Diğer sohbetin yanıtı hazırlanıyor."
        else:
            metin = "Sorun değerlendiriliyor; gerekirse kaynaklar okunuyor…" if bekliyor else "Sorunu yazabilirsin. Enter ile gönder."
        self.yanit_durumu_etiketi.setText(metin)
        if not daha_once_yazabiliyordu and self.mesaj_girisi.isEnabled() and self.isVisible():
            self.mesaj_girisi.setFocus()

    def _mesajlari_goster(self):
        veri = self.veri_kaynagi
        mesajlar = veri.mesajlari_al()
        gorunum = (veri.sohbet_id, mesajlar, veri.sohbet_bekleniyor, veri.sohbet_depo_isleniyor)
        if gorunum == self._gosterilen_sohbet:
            return
        if self._gosterilen_sohbet is not None and veri.sohbet_id != self._gosterilen_sohbet[0]:
            self.mesaj_girisi.clear()
        self._gosterilen_sohbet = gorunum
        while self.mesaj_duzeni.count() > 1:
            widget = self.mesaj_duzeni.takeAt(0).widget()
            widget.hide()
            widget.deleteLater()
        if mesajlar:
            for rol, metin in mesajlar:
                self._mesaj_ekle(metin, kullanici=rol == "kullanici")
        elif not veri.sohbet_depo_isleniyor:
            self._karsilama_ekle()
        if veri.sohbet_bekleniyor:
            self._mesaj_ekle("Yanıtını hazırlıyorum…")
        QTimer.singleShot(0, self._en_alta_kaydir)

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
        genis = self.width() >= 760
        self.sohbet_paneli.setVisible(genis)
        self.dar_sohbet_dugmesi.setVisible(not genis)
        self._onerileri_yerlestir(3 if self.width() >= 850 else 1)

    def showEvent(self, olay):
        super().showEvent(olay)
        self.liste_istegi.emit()
