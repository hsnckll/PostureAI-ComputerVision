"""Genel bakış ve kalibrasyon ekranları; yalnızca örnek veriler gösterir."""

from PyQt5.QtCore import QPointF, QRectF, Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QColor, QFont, QPainter, QPen
from PyQt5.QtWidgets import QFrame, QHBoxLayout, QProgressBar, QSizePolicy, QVBoxLayout, QWidget
from arayuz.bilesenler import EsnekSatir, Kart, Rozet, UyarlanirIzgara, dugme, etiket, ikon


class GenelBakisSayfasi(QWidget):
    """Veri kaynağını gösterir; kamera veya ölçüm motoru çalıştırmaz."""
    sayfa_istegi = pyqtSignal(str)

    def __init__(self, veri_kaynagi, parent=None):
        super().__init__(parent)
        self.veri_kaynagi = veri_kaynagi
        self.demo_aktif = True
        self.ozet = self.veri_kaynagi.ozet_al()
        self.aci_etiketleri, self.aci_cubuklari = {}, {}
        sayfa_duzeni = QVBoxLayout(self)
        sayfa_duzeni.setContentsMargins(0, 0, 0, 0)
        sayfa_duzeni.setSpacing(18)
        ust_satir = QHBoxLayout()
        ust_satir.addWidget(etiket("9 EKİM 2026, CUMA  /  GÜNLÜK ÖZET", "kucuk"), 1)
        self.demo_dugmesi = dugme("Demoyu duraklat", birincil=True)
        self.demo_dugmesi.setIcon(ikon("duraklat", "#FFFFFF", 16))
        self.demo_dugmesi.setToolTip("Demo gösteriminin durumunu değiştirir; kamera açmaz.")
        self.demo_dugmesi.clicked.connect(self._demo_durumunu_degistir)
        ust_satir.addWidget(self.demo_dugmesi)
        sayfa_duzeni.addLayout(ust_satir)
        sayfa_duzeni.addWidget(self._ozet_kartlari())
        # Artan pencere yüksekliğini boşluk yerine ana analiz alanı kullanır.
        sayfa_duzeni.addWidget(EsnekSatir(self._analiz_karti(), self._icgoru_karti(), esik=850, oranlar=(2, 1)), 1)
        sayfa_duzeni.addWidget(self._uyari_kurali_karti())

    def _ozet_kartlari(self):
        kart_bilgileri = [
            ("Duruş skoru", f"{self.ozet['durus_skoru']}", "/ 100 · Örnek günlük skor", "logo"),
            ("İzleme süresi", self.ozet["izleme_suresi"], "Bugünün örnek kaydı", "saat"),
            ("Hatırlatmalar", str(self.ozet["uyari_sayisi"]), "Örnek uyarı kaydı", "bildirim"),
            ("Kamera düzeni", f"{self.ozet['aktif_kamera']} / {self.ozet['toplam_kamera']}", "Demo bağlantı durumu", "kamera"),
        ]
        kartlar = []
        for baslik, deger, aciklama, simge in kart_bilgileri:
            kart = Kart()
            baslik_satiri = QHBoxLayout()
            baslik_satiri.addWidget(etiket(baslik, "ikincil"), 1)
            simge_etiketi = etiket("")
            simge_etiketi.setPixmap(ikon(simge, "#159D91", 19).pixmap(19, 19))
            baslik_satiri.addWidget(simge_etiketi)
            kart.icerik.addLayout(baslik_satiri)
            deger_etiketi = etiket(deger, "deger")
            if simge == "saat":
                deger_etiketi.setStyleSheet("font-size: 26px; font-weight: 700;")
            kart.icerik.addWidget(deger_etiketi)
            kart.icerik.addWidget(etiket(aciklama, "kucuk"))
            kartlar.append(kart)
        return UyarlanirIzgara(kartlar, en_fazla_sutun=4, en_az_genislik=175)

    def _analiz_karti(self):
        kart = Kart()
        baslik_satiri = QHBoxLayout()
        baslik_satiri.addWidget(etiket("Duruş göstergeleri", "alt_baslik"), 1)
        self.demo_durum_etiketi = Rozet("●  Demo açık")
        baslik_satiri.addWidget(self.demo_durum_etiketi)
        kart.icerik.addLayout(baslik_satiri)
        kart.icerik.addWidget(etiket("Üç farklı göstergeyle duruşuna yakından bak.", "ikincil"))
        aci_bilgileri = [("boyun_acisi", "Boyun açısı", 90), ("govde_acisi", "Gövde eğimi", 90), ("omuz_farki", "Omuz farkı", 30)]
        aci_kartlari = []
        for anahtar, baslik, ust_sinir in aci_bilgileri:
            alan = QFrame()
            alan.setObjectName("aciAlani")
            alan.setStyleSheet("QFrame#aciAlani {background: #F4F8F8; border-radius: 12px;}")
            duzen = QVBoxLayout(alan)
            duzen.setContentsMargins(14, 18, 14, 18)
            duzen.setSpacing(12)
            duzen.addWidget(etiket(baslik, "ikincil"))
            deger_etiketi = etiket(f"{self.ozet[anahtar]}°", "deger")
            deger_etiketi.setAccessibleName(baslik)
            duzen.addWidget(deger_etiketi)
            aci_cubugu = QProgressBar()
            aci_cubugu.setRange(0, ust_sinir)
            aci_cubugu.setValue(self.ozet[anahtar])
            aci_cubugu.setTextVisible(False)
            aci_cubugu.setAccessibleName(baslik)
            aci_cubugu.setToolTip("Örnek açı ölçeği; sağlık sınırı belirtmez.")
            duzen.addWidget(aci_cubugu)
            duzen.addWidget(etiket("Örnek ölçüm", "kucuk"))
            self.aci_etiketleri[anahtar] = deger_etiketi
            self.aci_cubuklari[anahtar] = aci_cubugu
            aci_kartlari.append(alan)
        kart.icerik.addWidget(UyarlanirIzgara(aci_kartlari, en_fazla_sutun=3, en_az_genislik=135), 1)
        self.analiz_aciklamasi = etiket("Değerler örnek veri kaynağından geliyor.", "kucuk")
        kart.icerik.addWidget(self.analiz_aciklamasi)
        kalibrasyon_dugmesi = dugme("Kamera düzenini incele  →")
        kalibrasyon_dugmesi.clicked.connect(lambda: self.sayfa_istegi.emit("kalibrasyon"))
        kart.icerik.addWidget(kalibrasyon_dugmesi, 0, Qt.AlignLeft)
        return kart

    def _icgoru_karti(self):
        kart = Kart()
        kart.setObjectName("icgoruKarti")
        kart.setStyleSheet(
            "QFrame#icgoruKarti {background: #193E49; border: none; border-radius: 16px;}"
            "QFrame#icgoruKarti QLabel {color: #F1F8F8; background: transparent;}"
            "QFrame#icgoruKarti QLabel#ikincil, QFrame#icgoruKarti QLabel#kucuk {color: #ABC6CC;}"
        )
        kart.icerik.addWidget(etiket("Günün küçük özeti", "alt_baslik"))
        kart.icerik.addWidget(etiket("ÖRNEK VERİDEN İÇGÖRÜ", "kucuk"))
        oran_etiketi = etiket(f"%{self.ozet['iyi_durus_orani']}", "deger")
        oran_etiketi.setStyleSheet("color: #72D9C5; font-size: 44px; font-weight: 700;")
        kart.icerik.addWidget(oran_etiketi)
        kart.icerik.addWidget(etiket("Bugünkü örnek kayıtlarda referans aralığında geçirilen süre."))
        kart.icerik.addWidget(etiket("Asistanla günün özetini ve hatırlatmalarını birlikte incele.", "ikincil"))
        kart.icerik.addStretch()
        asistan_dugmesi = dugme("Asistanla incele  →")
        asistan_dugmesi.setStyleSheet("QPushButton {background: #2B515B; color: white; border: 1px solid #54727A; border-radius: 10px; padding: 10px 14px;} QPushButton:hover {background: #386570;}")
        asistan_dugmesi.clicked.connect(lambda: self.sayfa_istegi.emit("yapay_zeka"))
        kart.icerik.addWidget(asistan_dugmesi)
        return kart

    def _uyari_kurali_karti(self):
        kart = Kart()
        satir = QHBoxLayout()
        sayi = etiket("05", "deger")
        sayi.setStyleSheet("color: #159D91; font-size: 34px; font-weight: 600;")
        satir.addWidget(sayi)
        satir.addSpacing(12)
        aciklama = QVBoxLayout()
        aciklama.addWidget(etiket("Küçük hareketlere alan, uzun sapmalara hatırlatma.", "alt_baslik"))
        aciklama.addWidget(etiket("Planlanan kural: kişisel referanstan sapma kesintisiz 5 dakika sürerse hatırlatma gösterilir. Bu demoda uyarı sayacı çalışmaz.", "ikincil"))
        satir.addLayout(aciklama, 1)
        kart.icerik.addLayout(satir)
        return kart

    def _demo_durumunu_degistir(self):
        self.demo_aktif = not self.demo_aktif
        self.demo_dugmesi.setText("Demoyu duraklat" if self.demo_aktif else "Demoya devam et")
        self.demo_dugmesi.setIcon(ikon("duraklat" if self.demo_aktif else "oynat", "#FFFFFF", 16))
        self.demo_durum_etiketi.setText("●  Demo açık" if self.demo_aktif else "Duraklatıldı")
        self.analiz_aciklamasi.setText("Örnek değerler gösteriliyor. Gerçek zamanlı ölçüm yapılmıyor." if self.demo_aktif else "Demo duraklatıldı. Son örnek değerler ekranda tutuluyor.")


class KameraDuzeniSemasi(QWidget):
    """Kamera kalibrasyonundan bağımsız, şematik üstten görünüm."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(270)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.setAccessibleName("Örnek kamera yerleşimi, üstten görünüm")

    def paintEvent(self, olay):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        genislik, yukseklik = self.width(), self.height()
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#F3F8F7"))
        p.drawRoundedRect(QRectF(self.rect()), 14, 14)
        merkez = QPointF(genislik / 2, yukseklik * 0.6)
        konumlar = [(QPointF(genislik * 0.16, merkez.y()), "Sol kamera", True),
                    (QPointF(genislik * 0.84, merkez.y()), "Sağ kamera", True),
                    (QPointF(genislik / 2, 49), "Ön kamera", False)]
        p.setPen(QPen(QColor("#C8DDDA"), 1, Qt.DashLine))
        for konum, _, _ in konumlar:
            p.drawLine(konum, merkez)
        p.setPen(QPen(QColor("#DFEBE8"), 1))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(merkez, 55, 55)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#159D91"))
        p.drawEllipse(merkez, 32, 32)
        p.setPen(QPen(QColor("#FFFFFF"), 2))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(QPointF(merkez.x(), merkez.y() - 8), 7, 7)
        p.drawArc(QRectF(merkez.x() - 14, merkez.y() + 3, 28, 20), 0, 180 * 16)
        for konum, ad, aktif in konumlar:
            p.setPen(QPen(QColor("#159D91" if aktif else "#B88B3B"), 1.7))
            p.setBrush(QColor("#FFFFFF"))
            p.drawRoundedRect(QRectF(konum.x() - 20, konum.y() - 14, 40, 28), 7, 7)
            p.drawEllipse(konum, 6, 6)
            p.setFont(QFont("Segoe UI", 9))
            p.setPen(QColor("#526B71"))
            p.drawText(QRectF(konum.x() - 58, konum.y() + 20, 116, 23), Qt.AlignCenter, ad)
        p.setPen(QColor("#70858A"))
        p.drawText(QRectF(8, yukseklik - 30, genislik - 16, 20), Qt.AlignCenter, "Üstten görünüm · şematik yerleşim")


class KalibrasyonSayfasi(QWidget):
    """Kişisel referans hazırlığının on saniyelik arayüz demosu."""
    def __init__(self, veri_kaynagi, parent=None):
        super().__init__(parent)
        self.veri_kaynagi = veri_kaynagi
        self.gecen_saniye = 0
        self.referans_zamanlayicisi = QTimer(self)
        self.referans_zamanlayicisi.setInterval(1000)
        self.referans_zamanlayicisi.timeout.connect(self._referans_adimi)
        sayfa_duzeni = QVBoxLayout(self)
        sayfa_duzeni.setContentsMargins(0, 0, 0, 0)
        sayfa_duzeni.setSpacing(18)
        sema_karti = Kart()
        sema_karti.icerik.addWidget(etiket("Birlikte çalışan bakış açıları", "alt_baslik"))
        sema_karti.icerik.addWidget(etiket("Kameraların planlanan konumlarını üstten görünümde incele.", "ikincil"))
        sema_karti.icerik.addWidget(KameraDuzeniSemasi(), 1)
        sema_karti.icerik.addWidget(etiket("Yerleşim örnektir; geometrik kalibrasyon henüz bağlı değil.", "kucuk"))
        sayfa_duzeni.addWidget(EsnekSatir(sema_karti, self._referans_karti(), esik=830, oranlar=(3, 2)), 1)
        kamera_kartlari = []
        for kamera in self.veri_kaynagi.kameralari_al():
            kart = Kart()
            kart.icerik.addWidget(etiket(kamera["ad"], "alt_baslik"))
            kart.icerik.addWidget(etiket(kamera["konum"], "ikincil"))
            kart.icerik.addWidget(Rozet(kamera["durum"], "turkuaz" if kamera["aktif"] else "sari"))
            kart.icerik.addWidget(etiket("Demo bağlantı bilgisi", "kucuk"))
            kamera_kartlari.append(kart)
        sayfa_duzeni.addWidget(UyarlanirIzgara(kamera_kartlari, en_fazla_sutun=3, en_az_genislik=205))

    def _referans_karti(self):
        kart = Kart()
        kart.icerik.addWidget(Rozet("KİŞİSEL REFERANS · DEMO"))
        kart.icerik.addWidget(etiket("Başlangıç noktanı belirle", "baslik"))
        kart.icerik.addWidget(etiket("İleride bu adımda kişisel referans duruşun alınacak. Şimdilik 10 saniyelik akışı deneyebilirsin.", "ikincil"))
        self.referans_sayaci = etiket("10 saniye", "deger")
        kart.icerik.addWidget(self.referans_sayaci)
        self.referans_ilerlemesi = QProgressBar()
        self.referans_ilerlemesi.setRange(0, 10)
        self.referans_ilerlemesi.setValue(0)
        self.referans_ilerlemesi.setTextVisible(False)
        self.referans_ilerlemesi.setAccessibleName("Referans demosu ilerlemesi")
        kart.icerik.addWidget(self.referans_ilerlemesi)
        self.referans_durumu = etiket("Başlamaya hazır. Ölçüm alınmayacak.", "ikincil")
        kart.icerik.addWidget(self.referans_durumu)
        kart.icerik.addStretch()
        self.referans_baslat_dugmesi = dugme("Referans demosunu başlat", birincil=True)
        self.referans_baslat_dugmesi.clicked.connect(self._referans_baslat)
        kart.icerik.addWidget(self.referans_baslat_dugmesi)
        self.referans_iptal_dugmesi = dugme("İptal et")
        self.referans_iptal_dugmesi.setEnabled(False)
        self.referans_iptal_dugmesi.clicked.connect(self._referans_iptal)
        kart.icerik.addWidget(self.referans_iptal_dugmesi)
        return kart

    def _referans_baslat(self):
        self.gecen_saniye = 0
        self.referans_ilerlemesi.setValue(0)
        self.referans_sayaci.setText("10 saniye")
        self.referans_durumu.setText("Demo akışı sürüyor…")
        self.referans_baslat_dugmesi.setEnabled(False)
        self.referans_iptal_dugmesi.setEnabled(True)
        self.referans_zamanlayicisi.start()

    def _referans_adimi(self):
        self.gecen_saniye += 1
        self.referans_ilerlemesi.setValue(self.gecen_saniye)
        self.referans_sayaci.setText(f"{10 - self.gecen_saniye} saniye")
        if self.gecen_saniye >= 10:
            self.referans_zamanlayicisi.stop()
            self.referans_sayaci.setText("Tamamlandı")
            self.referans_durumu.setText("Demo tamamlandı. Gerçek referans kaydı oluşturulmadı.")
            self.referans_baslat_dugmesi.setText("Demoyu yeniden başlat")
            self.referans_baslat_dugmesi.setEnabled(True)
            self.referans_iptal_dugmesi.setEnabled(False)

    def _referans_iptal(self):
        self.referans_zamanlayicisi.stop()
        self.gecen_saniye = 0
        self.referans_ilerlemesi.setValue(0)
        self.referans_sayaci.setText("10 saniye")
        self.referans_durumu.setText("Demo iptal edildi. Yeniden başlayabilirsin.")
        self.referans_baslat_dugmesi.setText("Demoyu yeniden başlat")
        self.referans_baslat_dugmesi.setEnabled(True)
        self.referans_iptal_dugmesi.setEnabled(False)
