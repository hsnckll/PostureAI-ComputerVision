"""Geçmiş ve rapor ekranları; bütün içerik verilen veri kaynağından okunur."""

from html import escape
from pathlib import Path

from PyQt5.QtCore import QDate, QLocale, Qt
from PyQt5.QtGui import QFont, QTextDocument
from PyQt5.QtPrintSupport import QPrinter
from PyQt5.QtWidgets import (
    QAbstractItemView, QButtonGroup, QComboBox, QDateEdit, QFileDialog,
    QHBoxLayout, QHeaderView, QMessageBox, QProgressBar, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget,
)

from arayuz.bilesenler import (
    CizgiGrafik, CubukGrafik, EsnekSatir, Kart, Rozet, UyarlanirIzgara,
    dugme, etiket,
)


def ozet_karti(baslik, aciklama):
    """Kartı ve sonradan güncellenecek değer etiketini birlikte döndürür."""
    kart = Kart()
    kart.icerik.addWidget(etiket(baslik, "ikincil"))
    deger_etiketi = etiket("—", "deger")
    kart.icerik.addWidget(deger_etiketi)
    kart.icerik.addWidget(etiket(aciklama, "kucuk"))
    return kart, deger_etiketi


class GecmisSayfasi(QWidget):
    def __init__(self, veri_kaynagi, parent=None):
        super().__init__(parent)
        self.veri_kaynagi = veri_kaynagi
        duzen = QVBoxLayout(self)
        duzen.setContentsMargins(0, 0, 0, 0)
        duzen.setSpacing(20)

        secimler = Kart()
        secimler.icerik.addWidget(etiket("Günün duruş kaydı", "alt_baslik"))
        secimler.icerik.addWidget(etiket(
            "Bir gün ve ölçüm seçerek örnek kayıtları incele.", "ikincil"))
        secim_satiri = QHBoxLayout()
        self.tarih_secimi = QDateEdit()
        self.tarih_secimi.setCalendarPopup(True)
        self.tarih_secimi.setLocale(QLocale(QLocale.Turkish, QLocale.Turkey))
        self.tarih_secimi.setDisplayFormat("dd MMMM yyyy")
        self.tarih_secimi.setAccessibleName("Kayıt tarihi")
        self.tarih_secimi.setToolTip("Örnek kayıtlar 3–9 Ekim 2026 tarihleri arasındadır.")
        referans = veri_kaynagi.referans_tarihi
        self.tarih_secimi.setDate(QDate(referans.year, referans.month, referans.day))
        self.olcum_secimi = QComboBox()
        self.olcum_secimi.setAccessibleName("Grafikte gösterilecek ölçüm")
        for ad, anahtar in [("Boyun açısı", "boyun"),
                            ("Gövde eğimi", "govde"), ("Omuz farkı", "omuz")]:
            self.olcum_secimi.addItem(ad, anahtar)
        secim_satiri.addWidget(self.tarih_secimi)
        secim_satiri.addWidget(self.olcum_secimi)
        secim_satiri.addStretch()
        secimler.icerik.addLayout(secim_satiri)
        duzen.addWidget(secimler)

        ortalama_karti, self.ortalama_etiketi = ozet_karti(
            "Seçilen ölçümün ortalaması", "Grafikteki örnek noktaların ortalaması")
        uyari_karti, self.uyari_etiketi = ozet_karti(
            "Uyarı kaydı", "Seçilen günün oturumlarındaki toplam")
        oturum_karti, self.oturum_etiketi = ozet_karti(
            "Oturum sayısı", "Seçilen güne ait örnek oturumlar")
        duzen.addWidget(UyarlanirIzgara(
            [ortalama_karti, uyari_karti, oturum_karti], en_fazla_sutun=3))

        grafik_karti = Kart()
        self.grafik_basligi = etiket("", "alt_baslik")
        grafik_karti.icerik.addWidget(self.grafik_basligi)
        grafik_karti.icerik.addWidget(etiket(
            "15 dakika aralıklarla oluşturulmuş örnek ölçüm serisi.", "ikincil"))
        self.cizgi_grafik = CizgiGrafik()
        grafik_karti.icerik.addWidget(self.cizgi_grafik, 1)
        self.bos_kayit_etiketi = etiket(
            "Bu tarih için kayıt bulunamadı. 3–9 Ekim 2026 arasındaki bir günü seçebilirsin.",
            "ikincil")
        self.bos_kayit_etiketi.setAlignment(Qt.AlignCenter)
        self.bos_kayit_etiketi.setContentsMargins(12, 28, 12, 28)
        grafik_karti.icerik.addWidget(self.bos_kayit_etiketi)
        duzen.addWidget(grafik_karti, 1)

        oturumlar_karti = Kart()
        oturumlar_karti.icerik.addWidget(etiket("Oturumlar", "alt_baslik"))
        self.oturum_tablosu = QTableWidget(0, 4)
        self.oturum_tablosu.setHorizontalHeaderLabels(
            ["Saat aralığı", "İzleme süresi", "Referans aralığında", "Uyarı"])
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
        self.tarih_secimi.dateChanged.connect(self.kayitlari_guncelle)
        self.olcum_secimi.currentIndexChanged.connect(self.kayitlari_guncelle)
        self.kayitlari_guncelle()

    def kayitlari_guncelle(self, *_):
        tarih = self.tarih_secimi.date().toPyDate()
        noktalar = self.veri_kaynagi.gecmis_al(tarih, self.olcum_secimi.currentData())
        oturumlar = self.veri_kaynagi.oturumlari_al(tarih)
        self.grafik_basligi.setText(f"{self.olcum_secimi.currentText()} · gün içindeki değişim")
        self.cizgi_grafik.veri_ayarla(noktalar, birim="°")
        self.cizgi_grafik.setVisible(bool(noktalar))
        self.bos_kayit_etiketi.setVisible(not noktalar)
        ortalama = sum(deger for _, deger in noktalar) / len(noktalar) if noktalar else None
        self.ortalama_etiketi.setText(f"{ortalama:.1f}°" if ortalama is not None else "—")
        self.uyari_etiketi.setText(str(sum(o["uyari"] for o in oturumlar)) if oturumlar else "—")
        self.oturum_etiketi.setText(str(len(oturumlar)) if oturumlar else "—")
        self.oturum_tablosu.setRowCount(len(oturumlar))
        for satir, oturum in enumerate(oturumlar):
            for sutun, anahtar in enumerate(["saat", "sure", "oran", "uyari"]):
                hucre = QTableWidgetItem(str(oturum[anahtar]))
                hucre.setTextAlignment(Qt.AlignVCenter | Qt.AlignLeft)
                self.oturum_tablosu.setItem(satir, sutun, hucre)
        self.oturum_tablosu.setVisible(bool(oturumlar))
        self.bos_oturum_etiketi.setVisible(not oturumlar)


class RaporlarSayfasi(QWidget):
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
            donem_dugmesi.setChecked(anahtar == "haftalik")
            donem_dugmesi.clicked.connect(
                lambda _, donem=anahtar: self.donemi_degistir(donem))
            self.donem_dugmeleri.addButton(donem_dugmesi)
            ust_satir.addWidget(donem_dugmesi)
        ust_satir.addStretch()
        self.pdf_dugmesi = dugme("PDF dışa aktar", birincil=True)
        self.pdf_dugmesi.clicked.connect(self.pdf_kaydet)
        ust_satir.addWidget(self.pdf_dugmesi)
        duzen.addLayout(ust_satir)
        self.donem_basligi = etiket("", "alt_baslik")
        duzen.addWidget(self.donem_basligi)

        oran_karti, self.oran_etiketi = ozet_karti(
            "Referans aralığında süre", "Kişisel referansa göre örnek oran")
        sure_karti, self.sure_etiketi = ozet_karti("Toplam izleme", "Seçilen dönemin örnek kayıtları")
        uyari_karti, self.uyari_etiketi = ozet_karti("Toplam uyarı", "Günlük kayıtların toplamı")
        duzen.addWidget(UyarlanirIzgara(
            [oran_karti, sure_karti, uyari_karti], en_fazla_sutun=3))

        grafik_karti = Kart()
        grafik_karti.icerik.addWidget(etiket("Günlük uyarılar", "alt_baslik"))
        grafik_karti.icerik.addWidget(etiket(
            "Seçilen dönemdeki uyarı sayısının günlere dağılımı.", "ikincil"))
        self.uyari_grafigi = CubukGrafik()
        grafik_karti.icerik.addWidget(self.uyari_grafigi, 1)

        hedef_karti = Kart()
        hedef_karti.icerik.addWidget(Rozet("KİŞİSEL HEDEF"), alignment=Qt.AlignLeft)
        hedef_karti.icerik.addWidget(etiket("Adım adım ilerleme", "alt_baslik"))
        self.hedef_aciklamasi = etiket("", "govde")
        hedef_karti.icerik.addWidget(self.hedef_aciklamasi)
        self.hedef_cubugu = QProgressBar()
        self.hedef_cubugu.setRange(0, 100)
        self.hedef_cubugu.setTextVisible(False)
        self.hedef_cubugu.setAccessibleName("Örnek hedefe ilerleme")
        hedef_karti.icerik.addWidget(self.hedef_cubugu)
        self.degisim_etiketi = etiket("", "ikincil")
        hedef_karti.icerik.addWidget(self.degisim_etiketi)
        hedef_karti.icerik.addStretch()
        hedef_karti.icerik.addWidget(etiket("Örnek değerlendirme", "alt_baslik"))
        hedef_karti.icerik.addWidget(etiket(
            "Uyarıların günlere dağılımını inceleyerek hangi günlerin daha fazla dikkat "
            "gerektirdiğini görebilirsin. Gerçek kayıtlar bağlandığında bu alan güncellenecek.",
            "ikincil"))
        duzen.addWidget(EsnekSatir(grafik_karti, hedef_karti, esik=900, oranlar=(2, 1)), 1)
        duzen.addWidget(etiket(
            "Bu rapordaki sayılar tasarımı göstermek için oluşturulmuş demo verileridir.", "kucuk"))
        self.raporu_guncelle()

    def donemi_degistir(self, donem):
        self.secilen_donem = donem
        self.raporu_guncelle()

    def raporu_guncelle(self):
        rapor = self.veri_kaynagi.rapor_al(self.secilen_donem)
        self.donem_basligi.setText(rapor["baslik"])
        self.oran_etiketi.setText(f'%{rapor["oran"]}')
        self.sure_etiketi.setText(rapor["sure"])
        self.uyari_etiketi.setText(str(rapor["uyari"]))
        self.uyari_grafigi.veri_ayarla(rapor["etiketler"], rapor["uyarilar"])
        self.hedef_aciklamasi.setText(
            f'Örnek hedef: sürenin %{rapor["hedef"]} kadarı referans aralığında. '
            f'Bu dönemde %{rapor["oran"]} seviyesindesin.')
        ilerleme = round(100 * rapor["oran"] / rapor["hedef"]) if rapor["hedef"] else 0
        self.hedef_cubugu.setValue(min(100, ilerleme))
        self.degisim_etiketi.setText(
            f'Önceki örnek döneme göre {rapor["degisim"]} puan artış.')

    def pdf_kaydet(self):
        # Diskte dosya yalnızca kullanıcının bu düğmeye basmasıyla oluşturulur.
        dosya_yolu, _ = QFileDialog.getSaveFileName(
            self, "Örnek raporu PDF olarak kaydet",
            f"PostureAI_{self.secilen_donem}_demo.pdf", "PDF dosyası (*.pdf)")
        if not dosya_yolu:
            return
        if not dosya_yolu.lower().endswith(".pdf"):
            dosya_yolu += ".pdf"
        rapor = self.veri_kaynagi.rapor_al(self.secilen_donem)
        satirlar = "".join(
            f'<tr><td>{escape(str(gun))}</td><td>{int(sayi)}</td></tr>'
            for gun, sayi in zip(rapor["etiketler"], rapor["uyarilar"]))
        try:
            belge = QTextDocument()
            belge.setDefaultFont(QFont("Segoe UI", 10))
            belge.setHtml(f"""
                <style>body {{ color:#172F3C; }} h1 {{ color:#159D91; }}
                td, th {{ padding:7px; }} th {{ background:#EDF5F4; }}</style>
                <h1>PostureAI · Duruş raporu</h1>
                <h2>{escape(rapor['baslik'])}</h2>
                <p><b>DEMO VERİLERİ</b> — Bu belge örnek sayılardan oluşturulmuştur.
                Gerçek kamera ölçümü veya klinik değerlendirme içermez.</p>
                <p>Referans aralığında süre: <b>%{rapor['oran']}</b><br>
                Toplam izleme: <b>{escape(rapor['sure'])}</b><br>
                Toplam uyarı: <b>{rapor['uyari']}</b></p>
                <h3>Günlük uyarılar</h3>
                <table width="100%" cellspacing="0" border="1">
                <tr><th>Gün</th><th>Uyarı sayısı</th></tr>{satirlar}</table>
                <h3>Hedefe ilerleme</h3>
                <p>Örnek hedef %{rapor['hedef']}, bu dönem %{rapor['oran']}.
                Önceki örnek döneme göre {rapor['degisim']} puan artış.</p>
            """)
            yazici = QPrinter(QPrinter.HighResolution)
            yazici.setOutputFormat(QPrinter.PdfFormat)
            yazici.setOutputFileName(dosya_yolu)
            yazici.setPageSize(QPrinter.A4)
            yazici.setPageMargins(16, 16, 16, 16, QPrinter.Millimeter)
            belge.print_(yazici)
            kayit = Path(dosya_yolu)
            if yazici.printerState() == QPrinter.Error or not kayit.exists() or kayit.stat().st_size == 0:
                raise OSError("PDF dosyası oluşturulamadı.")
        except (OSError, RuntimeError) as hata:
            QMessageBox.warning(self, "Rapor kaydedilemedi",
                                f"PDF kaydedilirken bir sorun oluştu. Dosyanın başka bir "
                                f"programda açık olmadığını ve klasöre yazabildiğini kontrol et.\n\n{hata}")
            return
        QMessageBox.information(self, "Rapor hazır", f"Örnek rapor kaydedildi:\n{dosya_yolu}")
