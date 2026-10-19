"""Genel bakış ve referans ekranları; yeni veri geldikçe alanlarını günceller."""

from PyQt5.QtCore import QDate, QLocale, QPointF, QRectF, Qt, pyqtSignal, pyqtSlot
from PyQt5.QtGui import QColor, QFont, QPainter, QPen
from PyQt5.QtWidgets import QFrame, QHBoxLayout, QProgressBar, QSizePolicy, QVBoxLayout, QWidget
from arayuz.bilesenler import (EsnekSatir, Kart, Rozet, UyarlanirIzgara, dugme,
                              etiket, ikon, deger_yazisi, sure_yazisi, sayi_var)


class GenelBakisSayfasi(QWidget):
    """Veri kaynağını gösterir; kamera veya ölçüm motoru çalıştırmaz."""
    sayfa_istegi = pyqtSignal(str)
    izleme_istegi = pyqtSignal(bool)

    def __init__(self, veri_kaynagi, parent=None):
        super().__init__(parent)
        self.veri_kaynagi = veri_kaynagi
        self.ozet_etiketleri = {}
        self.aci_etiketleri, self.aci_cubuklari = {}, {}
        self.aci_aciklamalari = {}
        sayfa_duzeni = QVBoxLayout(self)
        sayfa_duzeni.setContentsMargins(0, 0, 0, 0)
        sayfa_duzeni.setSpacing(18)
        ust_satir = QHBoxLayout()
        self.tarih_etiketi = etiket("", "kucuk")
        ust_satir.addWidget(self.tarih_etiketi, 1)
        self.izleme_dugmesi = dugme("İzlemeyi başlat", birincil=True)
        self.izleme_dugmesi.clicked.connect(self._izleme_iste)
        ust_satir.addWidget(self.izleme_dugmesi)
        sayfa_duzeni.addLayout(ust_satir)
        sayfa_duzeni.addWidget(self._ozet_kartlari())
        # Artan pencere yüksekliğini boşluk yerine ana analiz alanı kullanır.
        sayfa_duzeni.addWidget(EsnekSatir(self._analiz_karti(), self._icgoru_karti(), esik=850, oranlar=(2, 1)), 1)
        sayfa_duzeni.addWidget(self._uyari_kurali_karti())
        # Designer'daki isim verilmiş etiketler gibi, bu alanlara doğrudan erişilebilir.
        self.durus_skoru_etiketi = self.ozet_etiketleri["durus_skoru"]
        self.izleme_suresi_etiketi = self.ozet_etiketleri["izleme_suresi_saniye"]
        self.uyari_sayisi_etiketi = self.ozet_etiketleri["uyari_sayisi"]
        self.bas_govde_acisi_etiketi = self.aci_etiketleri["bas_govde_acisi"]
        self.govde_yonu_sapmasi_etiketi = self.aci_etiketleri["govde_yonu_sapmasi"]
        self.veri_kaynagi.veri_degisti.connect(self.verileri_guncelle)
        self.verileri_guncelle()

    def _ozet_kartlari(self):
        kart_bilgileri = [
            ("durus_skoru", "Duruş skoru", "/ 100 · Veri geldiğinde hesaplanan skor", "logo"),
            ("izleme_suresi_saniye", "İzleme süresi", "Bugünün izleme süresi", "saat"),
            ("uyari_sayisi", "Hatırlatmalar", "Bugünün uyarı kayıtları", "bildirim"),
            ("kamera", "Kamera düzeni", "Aktif / toplam kamera", "kamera"),
        ]
        kartlar = []
        for anahtar, baslik, aciklama, simge in kart_bilgileri:
            kart = Kart()
            baslik_satiri = QHBoxLayout()
            baslik_satiri.addWidget(etiket(baslik, "ikincil"), 1)
            simge_etiketi = etiket("")
            simge_etiketi.setPixmap(ikon(simge, "#159D91", 19).pixmap(19, 19))
            baslik_satiri.addWidget(simge_etiketi)
            kart.icerik.addLayout(baslik_satiri)
            deger_etiketi = etiket("—", "deger")
            deger_etiketi.setAccessibleName(baslik)
            if simge == "saat":
                deger_etiketi.setStyleSheet("font-size: 26px; font-weight: 700;")
            kart.icerik.addWidget(deger_etiketi)
            kart.icerik.addWidget(etiket(aciklama, "kucuk"))
            self.ozet_etiketleri[anahtar] = deger_etiketi
            kartlar.append(kart)
        return UyarlanirIzgara(kartlar, en_fazla_sutun=4, en_az_genislik=175)

    def _analiz_karti(self):
        kart = Kart()
        baslik_satiri = QHBoxLayout()
        baslik_satiri.addWidget(etiket("Duruş göstergeleri", "alt_baslik"), 1)
        self.olcum_durumu_etiketi = Rozet("Ölçüm bekleniyor", "gri")
        baslik_satiri.addWidget(self.olcum_durumu_etiketi)
        kart.icerik.addLayout(baslik_satiri)
        kart.icerik.addWidget(etiket("Gelen ölçümler ve kişisel referansa göre değişimler.", "ikincil"))
        aci_bilgileri = [("bas_govde_acisi", "Baş–gövde açısı", 180),
                        ("govde_yonu_sapmasi", "Gövde yönü sapması", 180),
                        ("omuz_farki", "Omuz farkı", 90)]
        aci_kartlari = []
        for anahtar, baslik, ust_sinir in aci_bilgileri:
            alan = QFrame()
            alan.setObjectName("aciAlani")
            alan.setStyleSheet("QFrame#aciAlani {background: #F4F8F8; border-radius: 12px;}")
            duzen = QVBoxLayout(alan)
            duzen.setContentsMargins(14, 18, 14, 18)
            duzen.setSpacing(12)
            duzen.addWidget(etiket(baslik, "ikincil"))
            deger_etiketi = etiket("—", "deger")
            deger_etiketi.setAccessibleName(baslik)
            duzen.addWidget(deger_etiketi)
            aci_cubugu = QProgressBar()
            aci_cubugu.setRange(0, ust_sinir)
            aci_cubugu.setValue(0)
            aci_cubugu.setTextVisible(False)
            aci_cubugu.setAccessibleName(baslik)
            aci_cubugu.setToolTip("Ölçüm ölçeğidir; kabul sınırını göstermez.")
            duzen.addWidget(aci_cubugu)
            aciklama_etiketi = etiket("Henüz ölçüm alınmadı.", "kucuk")
            duzen.addWidget(aciklama_etiketi)
            self.aci_etiketleri[anahtar] = deger_etiketi
            self.aci_cubuklari[anahtar] = aci_cubugu
            self.aci_aciklamalari[anahtar] = aciklama_etiketi
            aci_kartlari.append(alan)
        kart.icerik.addWidget(UyarlanirIzgara(aci_kartlari, en_fazla_sutun=3, en_az_genislik=135), 1)
        self.analiz_aciklamasi = etiket("Henüz ölçüm alınmadı.", "kucuk")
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
        kart.icerik.addWidget(etiket("GÜNLÜK DURUŞ ÖZETİ", "kucuk"))
        self.iyi_durus_orani_etiketi = etiket("—", "deger")
        self.iyi_durus_orani_etiketi.setStyleSheet("color: #72D9C5; font-size: 44px; font-weight: 700;")
        kart.icerik.addWidget(self.iyi_durus_orani_etiketi)
        self.icgoru_aciklamasi = etiket("Günlük özet için henüz kayıt gelmedi.")
        kart.icerik.addWidget(self.icgoru_aciklamasi)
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
        aciklama.addWidget(etiket("Planlanan kural: kişisel referanstan sapma kesintisiz 5 dakika sürerse hatırlatma gösterilir. Uyarı motoru henüz bağlı değil.", "ikincil"))
        satir.addLayout(aciklama, 1)
        kart.icerik.addLayout(satir)
        return kart

    def _izleme_iste(self):
        if self.veri_kaynagi.baglantilar["olcum_motoru"]:
            aktif = self.veri_kaynagi.ozet_al()["izleme_aktif"]
            self.izleme_istegi.emit(not aktif)

    @pyqtSlot(str)
    def verileri_guncelle(self, kanal="tum"):
        if kanal not in ("ozet", "baglanti", "tum"):
            return
        ozet = self.veri_kaynagi.ozet_al()
        durum, aciklama = self.veri_kaynagi.durum_al("ozet")
        hazir = durum == "hazir"
        tarih = QLocale(QLocale.Turkish, QLocale.Turkey).toString(QDate.currentDate(), "d MMMM yyyy, dddd")
        self.tarih_etiketi.setText(tarih + "  /  Günlük özet")
        for anahtar in ("durus_skoru", "uyari_sayisi"):
            self.ozet_etiketleri[anahtar].setText(deger_yazisi(ozet[anahtar] if hazir else None))
        self.izleme_suresi_etiketi.setText(sure_yazisi(ozet["izleme_suresi_saniye"] if hazir else None))
        aktif_kamera = deger_yazisi(ozet["aktif_kamera"] if hazir else None)
        toplam_kamera = deger_yazisi(ozet["toplam_kamera"] if hazir else None)
        self.ozet_etiketleri["kamera"].setText(f"{aktif_kamera} / {toplam_kamera}")
        for anahtar, deger_etiketi in self.aci_etiketleri.items():
            deger = ozet[anahtar] if hazir else None
            var = sayi_var(deger)
            deger_etiketi.setText(deger_yazisi(deger, "°", 1))
            self.aci_cubuklari[anahtar].setVisible(var)
            self.aci_cubuklari[anahtar].setValue(round(deger) if var else 0)
            self.aci_aciklamalari[anahtar].setText("Gelen ölçüm" if var else "Henüz ölçüm alınmadı.")
        oran = ozet["iyi_durus_orani"] if hazir else None
        self.iyi_durus_orani_etiketi.setText(deger_yazisi(oran, "%", 1))
        self.icgoru_aciklamasi.setText("Bugünkü kayıtlarda referans aralığında geçirilen süre."
                                     if sayi_var(oran) else "Günlük özet için henüz kayıt gelmedi.")
        metin = {"veri_yok": "Ölçüm bekleniyor", "yukleniyor": "Veriler yükleniyor…",
                 "hata": "Ölçüm verisi alınamadı", "hazir": ozet["durus_durumu"] or "Ölçüm bekleniyor"}
        self.olcum_durumu_etiketi.setText(metin[durum])
        self.analiz_aciklamasi.setText(aciklama or ("Son gelen ölçümler gösteriliyor." if hazir else "Henüz ölçüm alınmadı."))
        bagli = self.veri_kaynagi.baglantilar["olcum_motoru"]
        self.izleme_dugmesi.setEnabled(bagli)
        self.izleme_dugmesi.setText("İzlemeyi durdur" if ozet["izleme_aktif"] else "İzlemeyi başlat")
        self.izleme_dugmesi.setToolTip("" if bagli else "Ölçüm motoru bağlandığında kullanılabilir.")


class KameraDuzeniSemasi(QWidget):
    """Kamera kalibrasyonundan bağımsız, şematik üstten görünüm."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.kamera_durumlari = {}
        self.setMinimumHeight(270)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.setAccessibleName("Planlanan kamera yerleşimi, üstten görünüm")

    def veri_ayarla(self, kameralar):
        self.kamera_durumlari = {k.get("anahtar"): k.get("aktif") for k in kameralar}
        self.update()

    def paintEvent(self, olay):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        genislik, yukseklik = self.width(), self.height()
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#F3F8F7"))
        p.drawRoundedRect(QRectF(self.rect()), 14, 14)
        merkez = QPointF(genislik / 2, yukseklik * 0.6)
        konumlar = [(QPointF(genislik * 0.16, merkez.y()), "Sol kamera", self.kamera_durumlari.get("sol")),
                    (QPointF(genislik * 0.84, merkez.y()), "Sağ kamera", self.kamera_durumlari.get("sag")),
                    (QPointF(genislik / 2, 49), "Ön kamera", self.kamera_durumlari.get("on"))]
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
            renk = "#159D91" if aktif is True else "#B88B3B" if aktif is False else "#748590"
            p.setPen(QPen(QColor(renk), 1.7))
            p.setBrush(QColor("#FFFFFF"))
            p.drawRoundedRect(QRectF(konum.x() - 20, konum.y() - 14, 40, 28), 7, 7)
            p.drawEllipse(konum, 6, 6)
            p.setFont(QFont("Segoe UI", 9))
            p.setPen(QColor("#526B71"))
            p.drawText(QRectF(konum.x() - 58, konum.y() + 20, 116, 23), Qt.AlignCenter, ad)
        p.setPen(QColor("#70858A"))
        p.drawText(QRectF(8, yukseklik - 30, genislik - 16, 20), Qt.AlignCenter, "Üstten görünüm · şematik yerleşim")


class KalibrasyonSayfasi(QWidget):
    """Gerçek referans kaydını ve backend'den gelen ilerlemeyi gösterir."""
    referans_istegi = pyqtSignal(str)

    def __init__(self, veri_kaynagi, parent=None):
        super().__init__(parent)
        self.veri_kaynagi = veri_kaynagi
        sayfa_duzeni = QVBoxLayout(self)
        sayfa_duzeni.setContentsMargins(0, 0, 0, 0)
        sayfa_duzeni.setSpacing(18)
        sema_karti = Kart()
        sema_karti.icerik.addWidget(etiket("Birlikte çalışan bakış açıları", "alt_baslik"))
        sema_karti.icerik.addWidget(etiket("Kameraların planlanan konumlarını üstten görünümde incele.", "ikincil"))
        self.kamera_semasi = KameraDuzeniSemasi()
        sema_karti.icerik.addWidget(self.kamera_semasi, 1)
        sema_karti.icerik.addWidget(etiket("Şema planlanan yerleşimi gösterir. Renkler, kamera bilgisi geldiğinde güncellenir.", "kucuk"))
        sayfa_duzeni.addWidget(EsnekSatir(sema_karti, self._referans_karti(), esik=830, oranlar=(3, 2)), 1)
        self.kamera_kartlari_duzeni = QVBoxLayout()
        sayfa_duzeni.addLayout(self.kamera_kartlari_duzeni)
        self.veri_kaynagi.veri_degisti.connect(self.verileri_guncelle)
        self.verileri_guncelle()

    def _referans_karti(self):
        kart = Kart()
        kart.icerik.addWidget(Rozet("KİŞİSEL REFERANS"))
        kart.icerik.addWidget(etiket("Başlangıç noktanı belirle", "baslik"))
        kart.icerik.addWidget(etiket("Referans bilgisi geldiğinde kişisel başlangıç değerlerin burada görünecek.", "ikincil"))
        self.referans_acisi_etiketi = etiket("—", "deger")
        kart.icerik.addWidget(self.referans_acisi_etiketi)
        self.referans_ayrintisi = etiket("Henüz referans bilgisi gelmedi.", "ikincil")
        kart.icerik.addWidget(self.referans_ayrintisi)
        self.referans_ilerlemesi = QProgressBar()
        self.referans_ilerlemesi.setRange(0, 100)
        self.referans_ilerlemesi.setValue(0)
        self.referans_ilerlemesi.setTextVisible(False)
        self.referans_ilerlemesi.setAccessibleName("Referans ölçümü ilerlemesi")
        kart.icerik.addWidget(self.referans_ilerlemesi)
        self.referans_durumu = etiket("Referans motoru henüz bağlı değil.", "ikincil")
        kart.icerik.addWidget(self.referans_durumu)
        kart.icerik.addStretch()
        self.referans_baslat_dugmesi = dugme("Referans almayı başlat", birincil=True)
        self.referans_baslat_dugmesi.clicked.connect(lambda: self.referans_istegi.emit("baslat"))
        kart.icerik.addWidget(self.referans_baslat_dugmesi)
        self.referans_iptal_dugmesi = dugme("İptal et")
        self.referans_iptal_dugmesi.setEnabled(False)
        self.referans_iptal_dugmesi.clicked.connect(lambda: self.referans_istegi.emit("iptal"))
        kart.icerik.addWidget(self.referans_iptal_dugmesi)
        return kart

    @pyqtSlot(str)
    def verileri_guncelle(self, kanal="tum"):
        if kanal not in ("kamera", "referans", "baglanti", "tum"):
            return
        if kanal in ("kamera", "tum"):
            while self.kamera_kartlari_duzeni.count():
                self.kamera_kartlari_duzeni.takeAt(0).widget().deleteLater()
            durum, aciklama = self.veri_kaynagi.durum_al("kamera")
            kameralar = self.veri_kaynagi.kameralari_al() if durum == "hazir" else []
            self.kamera_semasi.veri_ayarla(kameralar)
            if not kameralar:
                mesaj = {"veri_yok": "Henüz kamera bilgisi gelmedi.",
                         "yukleniyor": "Kamera bilgileri yükleniyor…",
                         "hata": "Kamera bilgileri alınamadı.", "hazir": "Bağlı kamera bulunamadı."}[durum]
                self.kamera_kartlari_duzeni.addWidget(etiket(aciklama or mesaj, "ikincil"))
            else:
                kartlar = []
                for kamera in kameralar:
                    kart = Kart()
                    kart.icerik.addWidget(etiket(kamera.get("ad", "Kamera"), "alt_baslik"))
                    kart.icerik.addWidget(etiket(kamera.get("konum", ""), "ikincil"))
                    aktif = kamera.get("aktif")
                    metin = kamera.get("durum") or ("Aktif" if aktif is True else "Bağlı değil" if aktif is False else "Durum bilinmiyor")
                    kart.icerik.addWidget(Rozet(metin, "turkuaz" if aktif is True else "gri"))
                    kartlar.append(kart)
                self.kamera_kartlari_duzeni.addWidget(UyarlanirIzgara(kartlar, en_fazla_sutun=3, en_az_genislik=205))
        durum, aciklama = self.veri_kaynagi.durum_al("referans")
        referans = self.veri_kaynagi.referans_al() if durum == "hazir" else None
        ilerleme = self.veri_kaynagi.referans_ilerlemesi_al()
        suruyor = durum == "yukleniyor"
        self.referans_acisi_etiketi.setText(deger_yazisi(referans.get("bas_govde_acisi") if referans else None, "°", 1))
        self.referans_ayrintisi.setText(
            f"Açı toleransı: {deger_yazisi(referans.get('aci_toleransi'), '°', 1)}\n"
            f"Referans süresi: {sure_yazisi(referans.get('sure_saniye'))}"
            if referans else "Henüz referans bilgisi gelmedi.")
        self.referans_ilerlemesi.setVisible(suruyor)
        hedef, gecen = ilerleme.get("hedef_saniye"), ilerleme.get("gecen_saniye")
        self.referans_ilerlemesi.setValue(0)
        if suruyor and sayi_var(hedef) and hedef > 0 and sayi_var(gecen):
            self.referans_ilerlemesi.setValue(max(0, min(100, round(100 * gecen / hedef))))
            aciklama = f"Referans alınıyor: {sure_yazisi(gecen)} / {sure_yazisi(hedef)}"
        metin = {"veri_yok": "Henüz referans bilgisi gelmedi.", "yukleniyor": "Referans ölçümleri toplanıyor…",
                 "hata": "Referans bilgisi alınamadı.", "hazir": "Kayıtlı referans gösteriliyor." if referans else "Kayıtlı referans bulunamadı."}
        self.referans_durumu.setText(aciklama or metin[durum])
        bagli = self.veri_kaynagi.baglantilar["referans_motoru"]
        self.referans_baslat_dugmesi.setEnabled(bagli and not suruyor)
        self.referans_baslat_dugmesi.setToolTip("" if bagli else "Referans motoru bağlandığında kullanılabilir.")
        self.referans_iptal_dugmesi.setEnabled(bagli and suruyor)
