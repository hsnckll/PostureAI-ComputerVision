"""Geçmiş ve rapor ekranları; bütün içerik verilen veri kaynağından okunur."""

from PyQt5.QtCore import QDate, QLocale, QPointF, Qt, pyqtSignal, pyqtSlot
from PyQt5.QtGui import QColor, QIcon, QPainter, QPen
from PyQt5.QtWidgets import (
    QAbstractItemView, QButtonGroup, QDateEdit, QFileDialog,
    QHBoxLayout, QHeaderView, QLineEdit, QMessageBox, QProgressBar, QTableWidget,
    QTableWidgetItem, QToolButton, QVBoxLayout, QWidget,
)

from arayuz.bilesenler import (
    CizgiGrafik, CubukGrafik, EsnekSatir, Kart, Rozet, SecimKutusu, UyarlanirIzgara,
    dugme, etiket, deger_yazisi, ikon, sure_yazisi, sayi_var,
)
from arayuz.rapor_pdf import rapor_pdf_olustur


def ozet_karti(baslik, aciklama):
    """Kartı ve sonradan güncellenecek değer etiketini birlikte döndürür."""
    kart = Kart()
    kart.icerik.addWidget(etiket(baslik, "ikincil"))
    deger_etiketi = etiket("—", "deger")
    kart.icerik.addWidget(deger_etiketi)
    kart.icerik.addWidget(etiket(aciklama, "kucuk"))
    return kart, deger_etiketi


class GecmisSecimOku:
    def paintEvent(self, olay):
        super().paintEvent(olay)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor("#327F78"), 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        x, y = self.width() - 16, self.height() / 2
        p.drawLine(QPointF(x - 3.5, y - 1.5), QPointF(x, y + 2))
        p.drawLine(QPointF(x, y + 2), QPointF(x + 3.5, y - 1.5))


class GecmisTarihSecimi(GecmisSecimOku, QDateEdit):
    pass


class GecmisSayfasi(QWidget):
    kayit_istegi = pyqtSignal(object, str)

    def __init__(self, veri_kaynagi, parent=None):
        super().__init__(parent)
        self.veri_kaynagi = veri_kaynagi
        duzen = QVBoxLayout(self)
        duzen.setContentsMargins(0, 0, 0, 0)
        duzen.setSpacing(20)

        secimler = Kart()
        secimler.setProperty("gecmisSecimleri", True)
        secimler.icerik.addWidget(etiket("Günün duruş kaydı", "alt_baslik"))
        secimler.icerik.addWidget(etiket(
            "Bir gün ve ölçüm seçerek kayıtları incele.", "ikincil"))
        self.veri_durumu_etiketi = etiket("Henüz kayıt gelmedi.", "kucuk")
        secimler.icerik.addWidget(self.veri_durumu_etiketi)
        secim_satiri = QHBoxLayout()
        secim_satiri.setSpacing(12)
        secim_satiri.setAlignment(Qt.AlignLeft | Qt.AlignBottom)
        self.tarih_secimi = GecmisTarihSecimi()
        self.tarih_secimi.setObjectName("gecmisTarih")
        self.tarih_secimi.setCalendarPopup(True)
        self.tarih_secimi.setLocale(QLocale(QLocale.Turkish, QLocale.Turkey))
        self.tarih_secimi.setDisplayFormat("dd MMMM yyyy")
        self.tarih_secimi.setAccessibleName("Kayıt tarihi")
        self.tarih_secimi.setToolTip("Kayıtlarını incelemek istediğin günü seç.")
        self.tarih_secimi.setDate(QDate.currentDate())
        self.tarih_secimi.setMinimumWidth(176)
        self.tarih_secimi.setMinimumHeight(42)
        self.tarih_secimi.lineEdit().addAction(ikon("takvim", "#147F77", 16), QLineEdit.LeadingPosition)
        takvim = self.tarih_secimi.calendarWidget()
        takvim.setObjectName("gecmisTakvim")
        takvim.setVerticalHeaderFormat(takvim.NoVerticalHeader)
        for ad, ok in (("qt_calendar_prevmonth", "‹"), ("qt_calendar_nextmonth", "›")):
            dugme_nesnesi = takvim.findChild(QToolButton, ad)
            if dugme_nesnesi is not None:
                dugme_nesnesi.setIcon(QIcon())
                dugme_nesnesi.setText(ok)
        self.olcum_secimi = SecimKutusu()
        self.olcum_secimi.setObjectName("gecmisOlcum")
        self.olcum_secimi.setMinimumWidth(196)
        self.olcum_secimi.setMinimumHeight(42)
        self.olcum_secimi.setAccessibleName("Grafikte gösterilecek ölçüm")
        for ad, anahtar in [("Baş–gövde açısı", "bas_govde_acisi"),
                            ("Gövde yönü sapması", "govde_yonu_sapmasi")]:
            self.olcum_secimi.addItem(ad, anahtar)
        for baslik, alan in (("TARİH", self.tarih_secimi), ("ÖLÇÜM", self.olcum_secimi)):
            grup = QVBoxLayout()
            grup.setSpacing(5)
            ad = etiket(baslik, "gecmisAlanAdi")
            ad.setBuddy(alan)
            grup.addWidget(ad)
            grup.addWidget(alan)
            secim_satiri.addLayout(grup)
        self.yenile_dugmesi = dugme("Yenile")
        self.yenile_dugmesi.setObjectName("gecmisYenile")
        self.yenile_dugmesi.setMinimumHeight(42)
        self.yenile_dugmesi.clicked.connect(self._secim_degisti)
        secim_satiri.addWidget(self.yenile_dugmesi, 0, Qt.AlignBottom)
        secim_satiri.addStretch()
        secimler.icerik.addLayout(secim_satiri)
        duzen.addWidget(secimler)

        ortalama_karti, self.ortalama_etiketi = ozet_karti(
            "Seçilen ölçümün ortalaması", "Seçilen günün ölçüm kayıtlarından")
        uyari_karti, self.uyari_etiketi = ozet_karti(
            "Uyarı kaydı", "Seçilen tarihte verilen toplam uyarı")
        oturum_karti, self.oturum_etiketi = ozet_karti(
            "Oturum sayısı", "Seçilen güne ait oturumlar")
        duzen.addWidget(UyarlanirIzgara(
            [ortalama_karti, uyari_karti, oturum_karti], en_fazla_sutun=3))

        grafik_karti = Kart()
        self.grafik_basligi = etiket("", "alt_baslik")
        grafik_karti.icerik.addWidget(self.grafik_basligi)
        grafik_karti.icerik.addWidget(etiket(
            "Seçilen güne ait ölçümlerin zaman içindeki değişimi.", "ikincil"))
        self.grafik_referansi = etiket("", "kucuk")
        grafik_karti.icerik.addWidget(self.grafik_referansi)
        self.cizgi_grafik = CizgiGrafik()
        grafik_karti.icerik.addWidget(self.cizgi_grafik, 1)
        self.bos_kayit_etiketi = etiket(
            "Bu tarih için ölçüm kaydı bulunamadı.",
            "ikincil")
        self.bos_kayit_etiketi.setAlignment(Qt.AlignCenter)
        self.bos_kayit_etiketi.setContentsMargins(12, 28, 12, 28)
        grafik_karti.icerik.addWidget(self.bos_kayit_etiketi)
        duzen.addWidget(grafik_karti, 1)

        oturumlar_karti = Kart()
        oturumlar_karti.icerik.addWidget(etiket("Oturumlar", "alt_baslik"))
        self.oturum_tablosu = QTableWidget(0, 5)
        self.oturum_tablosu.setHorizontalHeaderLabels(
            ["Saat aralığı", "İzleme süresi", "Referansa yakın (%)", "Ort. açı farkı", "Uyarı"])
        self.oturum_tablosu.horizontalHeaderItem(3).setToolTip("Geçerli ölçümler ile oturumun referansı arasındaki mutlak farkın ortalaması.")
        self.oturum_tablosu.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.oturum_tablosu.verticalHeader().hide()
        self.oturum_tablosu.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.oturum_tablosu.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.oturum_tablosu.setSelectionMode(QAbstractItemView.SingleSelection)
        self.oturum_tablosu.setAlternatingRowColors(True)
        self.oturum_tablosu.setShowGrid(False)
        self.oturum_tablosu.setMinimumHeight(150)
        self.oturum_tablosu.setMaximumHeight(180)
        self.oturum_tablosu.verticalHeader().setDefaultSectionSize(44)
        self.oturum_tablosu.setAccessibleName("Seçilen günün oturumları")
        oturumlar_karti.icerik.addWidget(self.oturum_tablosu)
        self.bos_oturum_etiketi = etiket("Bu tarihte gösterilecek oturum yok.", "ikincil")
        oturumlar_karti.icerik.addWidget(self.bos_oturum_etiketi)
        duzen.addWidget(oturumlar_karti)
        self.tarih_secimi.dateChanged.connect(self._secim_degisti)
        self.olcum_secimi.currentIndexChanged.connect(self._secim_degisti)
        self.veri_kaynagi.veri_degisti.connect(self._veri_degisti)
        self.kayitlari_guncelle()

    def _secim_degisti(self, *_):
        self.kayitlari_guncelle()
        self.kayit_istegi.emit(self.tarih_secimi.date().toPyDate(), self.olcum_secimi.currentData())

    @pyqtSlot(str)
    def _veri_degisti(self, kanal):
        if kanal in ("gecmis", "tum"):
            self.kayitlari_guncelle()

    def kayitlari_guncelle(self):
        tarih = self.tarih_secimi.date().toPyDate()
        durum, aciklama = self.veri_kaynagi.durum_al("gecmis", (tarih, self.olcum_secimi.currentData()))
        olcum = self.olcum_secimi.currentData()
        noktalar = self.veri_kaynagi.gecmis_al(tarih, olcum) if durum == "hazir" else []
        ozet = self.veri_kaynagi.gecmis_ozeti_al(tarih, olcum) if durum == "hazir" else {}
        oturumlar = self.veri_kaynagi.oturumlari_al(tarih) if durum == "hazir" else []
        mesaj = {"veri_yok": "Henüz kayıt gelmedi.", "yukleniyor": "Kayıtlar yükleniyor…",
                 "hata": "Kayıtlar alınamadı.", "hazir": "Seçilen günün kayıtları gösteriliyor." if noktalar or oturumlar else "Bu tarih için kayıt bulunamadı."}[durum]
        self.veri_durumu_etiketi.setText(aciklama or mesaj)
        self.bos_kayit_etiketi.setText((aciklama or mesaj) if durum != "hazir" else "Bu tarih için ölçüm kaydı bulunamadı.")
        self.grafik_basligi.setText(f"{self.olcum_secimi.currentText()} · dakikalık ortalamalar")
        seriler = ozet.get("grafik_serileri", [])
        referanslar = [s for s in seriler if sayi_var(s["referans"])]
        if len(referanslar) == 1:
            tek = referanslar[0]
            karsilastirma = f"Referans #{tek['baseline_id']} · {tek['referans']:.1f}°"
        else:
            karsilastirma = "Her ölçüm kendi oturumunun referansı ile karşılaştırılır."
        if olcum == "govde_yonu_sapmasi" and len(referanslar) == 1:
            karsilastirma += " (referanstan fark)"
        self.grafik_referansi.setText(karsilastirma + "   ·   Kesik çizgi: referans   ·   Turuncu: üstü   ·   Mavi: altı")
        self.grafik_referansi.setVisible(bool(referanslar))
        self.cizgi_grafik.veri_ayarla(noktalar, birim="°", seriler=seriler,
                                     sifirdan_baslat=olcum == "govde_yonu_sapmasi")
        self.cizgi_grafik.setVisible(bool(noktalar))
        self.bos_kayit_etiketi.setVisible(not noktalar)
        degerler = [deger for _, deger in noktalar if sayi_var(deger)]
        ortalama = ozet.get("ortalama") if ozet else (sum(degerler) / len(degerler) if degerler else None)
        self.ortalama_etiketi.setText(f"{ortalama:.1f}°" if ortalama is not None else "—")
        uyari_degerleri = [o.get("uyari") for o in oturumlar]
        uyari_toplami = sum(uyari_degerleri) if oturumlar and all(sayi_var(s) for s in uyari_degerleri) else None
        if "uyari_sayisi" in ozet:
            uyari_toplami = ozet["uyari_sayisi"]
        self.uyari_etiketi.setText(deger_yazisi(uyari_toplami))
        self.oturum_etiketi.setText(str(len(oturumlar)) if durum == "hazir" else "—")
        self.oturum_tablosu.setRowCount(len(oturumlar))
        for satir, oturum in enumerate(oturumlar):
            fark = deger_yazisi(oturum.get("ortalama_fark"), "°", 1)
            if oturum.get("en_yakin"):
                fark += " · En yakın"
            degerler = (oturum.get("saat"), oturum.get("sure"), oturum.get("oran"), fark, oturum.get("uyari"))
            for sutun, deger in enumerate(degerler):
                hucre = QTableWidgetItem(deger_yazisi(deger))
                hucre.setTextAlignment(Qt.AlignVCenter | Qt.AlignLeft)
                if sutun == 3 and oturum.get("en_yakin"):
                    hucre.setForeground(QColor("#08796C"))
                    yazi = hucre.font()
                    yazi.setBold(True)
                    hucre.setFont(yazi)
                self.oturum_tablosu.setItem(satir, sutun, hucre)
        self.oturum_tablosu.setVisible(bool(oturumlar))
        self.bos_oturum_etiketi.setVisible(not oturumlar)


class RaporlarSayfasi(QWidget):
    rapor_istegi = pyqtSignal(str)

    def __init__(self, veri_kaynagi, parent=None):
        super().__init__(parent)
        self.veri_kaynagi = veri_kaynagi
        self.secilen_donem = "haftalik"
        duzen = QVBoxLayout(self)
        duzen.setContentsMargins(0, 0, 0, 0)
        duzen.setSpacing(20)

        ust_satir = QHBoxLayout()
        self.donem_dugmeleri = QButtonGroup(self)
        self.donem_dugmeleri.setExclusive(True)
        for ad, anahtar in [("Haftalık", "haftalik"), ("Aylık", "aylik")]:
            donem_dugmesi = dugme(ad)
            donem_dugmesi.setObjectName("secenek")
            donem_dugmesi.setCheckable(True)
            donem_dugmesi.setProperty("donem", anahtar)
            donem_dugmesi.setChecked(anahtar == "haftalik")
            donem_dugmesi.clicked.connect(
                lambda _, donem=anahtar: self.donemi_degistir(donem))
            self.donem_dugmeleri.addButton(donem_dugmesi)
            ust_satir.addWidget(donem_dugmesi)
        ust_satir.addStretch()
        self.yenile_dugmesi = dugme("Yenile")
        self.yenile_dugmesi.clicked.connect(lambda: self.rapor_istegi.emit(self.secilen_donem))
        ust_satir.addWidget(self.yenile_dugmesi)
        self.pdf_dugmesi = dugme("PDF dışa aktar", birincil=True)
        self.pdf_dugmesi.clicked.connect(self.pdf_kaydet)
        ust_satir.addWidget(self.pdf_dugmesi)
        duzen.addLayout(ust_satir)
        self.donem_basligi = etiket("", "alt_baslik")
        duzen.addWidget(self.donem_basligi)
        self.veri_durumu_etiketi = etiket("Henüz rapor kaydı gelmedi.", "ikincil")
        duzen.addWidget(self.veri_durumu_etiketi)

        oran_karti, self.oran_etiketi = ozet_karti(
            "Referansa yakın ölçüm oranı", "Geçerli ve kararı belli ölçümler üzerinden")
        sure_karti, self.sure_etiketi = ozet_karti("Toplam izleme", "Seçilen dönemin kayıtları")
        uyari_karti, self.uyari_etiketi = ozet_karti("Toplam uyarı", "Günlük kayıtların toplamı")
        duzen.addWidget(UyarlanirIzgara(
            [oran_karti, sure_karti, uyari_karti], en_fazla_sutun=3))

        grafik_karti = Kart()
        grafik_karti.icerik.addWidget(etiket("Günlük uyarılar", "alt_baslik"))
        grafik_karti.icerik.addWidget(etiket(
            "Seçilen dönemdeki uyarı sayısının günlere dağılımı.", "ikincil"))
        self.uyari_grafigi = CubukGrafik()
        grafik_karti.icerik.addWidget(self.uyari_grafigi, 1)
        self.bos_grafik_etiketi = etiket("Bu dönem için uyarı kaydı bulunamadı.", "ikincil")
        self.bos_grafik_etiketi.setAlignment(Qt.AlignCenter)
        grafik_karti.icerik.addWidget(self.bos_grafik_etiketi, 1)

        hedef_karti = Kart()
        hedef_karti.icerik.addWidget(Rozet("DÖNEM ÖZETİ"), alignment=Qt.AlignLeft)
        hedef_karti.icerik.addWidget(etiket("Referansına göre durum", "alt_baslik"))
        self.hedef_aciklamasi = etiket("", "govde")
        hedef_karti.icerik.addWidget(self.hedef_aciklamasi)
        self.hedef_cubugu = QProgressBar()
        self.hedef_cubugu.setRange(0, 100)
        self.hedef_cubugu.setTextVisible(False)
        self.hedef_cubugu.setAccessibleName("Referansa yakın ölçüm oranı")
        hedef_karti.icerik.addWidget(self.hedef_cubugu)
        self.degisim_etiketi = etiket("", "ikincil")
        hedef_karti.icerik.addWidget(self.degisim_etiketi)
        self.karsilastirma_etiketi = etiket("", "kucuk")
        hedef_karti.icerik.addWidget(self.karsilastirma_etiketi)
        hedef_karti.icerik.addStretch()
        hedef_karti.icerik.addWidget(etiket("Öne çıkan sapma nedenleri", "alt_baslik"))
        self.sapma_nedenleri_etiketi = etiket("Yol A sapma kaydı bekleniyor.", "ikincil")
        hedef_karti.icerik.addWidget(self.sapma_nedenleri_etiketi)
        hedef_karti.icerik.addWidget(etiket("Dönem değerlendirmesi", "alt_baslik"))
        self.degerlendirme_etiketi = etiket("Henüz dönem kaydı yok.", "ikincil")
        hedef_karti.icerik.addWidget(self.degerlendirme_etiketi)
        duzen.addWidget(EsnekSatir(grafik_karti, hedef_karti, esik=900, oranlar=(2, 1)), 1)
        duzen.addWidget(etiket("Rapor alanları veri kaynağından gelen kayıtlarla güncellenir.", "kucuk"))
        self.veri_kaynagi.veri_degisti.connect(self._veri_degisti)
        self.raporu_guncelle()

    def donemi_degistir(self, donem):
        self.secilen_donem = donem
        for buton in self.donem_dugmeleri.buttons():
            buton.setChecked(buton.property("donem") == donem)
        self.raporu_guncelle()
        self.rapor_istegi.emit(donem)

    @pyqtSlot(str)
    def _veri_degisti(self, kanal):
        if kanal in ("rapor", "tum"):
            self.raporu_guncelle()

    def raporu_guncelle(self):
        durum, aciklama = self.veri_kaynagi.durum_al("rapor", self.secilen_donem)
        rapor = self.veri_kaynagi.rapor_al(self.secilen_donem) if durum == "hazir" else None
        degerler = rapor or {}
        self.donem_basligi.setText(degerler.get("baslik") or ("Haftalık rapor" if self.secilen_donem == "haftalik" else "Aylık rapor"))
        veri_var = bool(rapor) and degerler.get("veri_var", True)
        mesaj = {"veri_yok": "Henüz rapor kaydı gelmedi.", "yukleniyor": "Rapor yükleniyor…",
                 "hata": "Rapor alınamadı.", "hazir": "Dönem kayıtları gösteriliyor." if veri_var else "Bu dönemde henüz kayıt yok."}[durum]
        self.veri_durumu_etiketi.setText(aciklama or mesaj)
        oran = degerler.get("oran")
        self.oran_etiketi.setText(deger_yazisi(oran, "%", 1))
        self.sure_etiketi.setText(sure_yazisi(degerler.get("sure_saniye")))
        self.uyari_etiketi.setText(deger_yazisi(degerler.get("uyari")))
        gunler, uyarilar = degerler.get("etiketler") or [], degerler.get("uyarilar") or []
        self.uyari_grafigi.veri_ayarla(gunler, uyarilar)
        grafik_var = any(uyarilar)
        self.uyari_grafigi.setVisible(grafik_var)
        self.bos_grafik_etiketi.setVisible(not grafik_var)
        self.bos_grafik_etiketi.setText("Bu dönem için uyarı kaydı bulunamadı." if durum == "hazir" else aciklama or mesaj)
        oran_var = sayi_var(oran)
        self.hedef_aciklamasi.setText(f"Kararı belli geçerli ölçümlerin %{oran:.1f} kadarı referansına yakın."
                                    if oran_var else "Oran hesaplamak için geçerli ve kararı belli ölçüm yok.")
        self.hedef_cubugu.setVisible(oran_var)
        self.hedef_cubugu.setValue(max(0, min(100, round(oran))) if oran_var else 0)
        degisim = degerler.get("degisim")
        self.degisim_etiketi.setText(f"Önceki döneme göre {degisim:+.1f} yüzde puan değişim."
                                   if sayi_var(degisim) else "Önceki dönemle karşılaştırma için veri yok.")
        self.karsilastirma_etiketi.setText(degerler.get("karsilastirma_notu", ""))
        nedenler = degerler.get("sapma_nedenleri") or []
        if veri_var and nedenler:
            ozet_satirlar = [f"• {n['ad']} (%{n['oran']:.0f} · {n['adet']} kayıt)" for n in nedenler[:3]]
            self.sapma_nedenleri_etiketi.setText("\n".join(ozet_satirlar))
        else:
            self.sapma_nedenleri_etiketi.setText("Bu dönemde Yol A sapma kaydı yok." if durum == "hazir" else "Henüz veri yok.")
        self.degerlendirme_etiketi.setText(degerler.get("degerlendirme") if veri_var and degerler.get("degerlendirme") else "Henüz dönem kaydı yok.")
        self.pdf_dugmesi.setEnabled(veri_var)
        self.pdf_dugmesi.setToolTip("" if veri_var else "Rapor verisi geldiğinde kullanılabilir.")

    def pdf_kaydet(self):
        durum, _ = self.veri_kaynagi.durum_al("rapor", self.secilen_donem)
        rapor = self.veri_kaynagi.rapor_al(self.secilen_donem)
        if durum != "hazir" or not rapor or not rapor.get("veri_var", True):
            return
        # Diskte dosya yalnızca kullanıcının bu düğmeye basmasıyla oluşturulur.
        dosya_yolu, _ = QFileDialog.getSaveFileName(
            self, "Raporu PDF olarak kaydet",
            f"PostureAI_{self.secilen_donem}.pdf", "PDF dosyası (*.pdf)")
        if not dosya_yolu:
            return
        if not dosya_yolu.lower().endswith(".pdf"):
            dosya_yolu += ".pdf"
        try:
            rapor_pdf_olustur(rapor, dosya_yolu)
        except (OSError, RuntimeError) as hata:
            QMessageBox.warning(self, "Rapor kaydedilemedi",
                                f"PDF kaydedilirken bir sorun oluştu. Dosyanın başka bir "
                                f"programda açık olmadığını ve klasöre yazabildiğini kontrol et.\n\n{hata}")
            return
        QMessageBox.information(self, "Rapor hazır", f"Rapor kaydedildi:\n{dosya_yolu}")
