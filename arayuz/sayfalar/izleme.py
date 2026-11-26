"""Genel bakış ve referans ekranları; yeni veri geldikçe alanlarını günceller."""

from PyQt5.QtCore import QDate, QLocale, QPointF, QRectF, Qt, pyqtSignal, pyqtSlot
from PyQt5.QtGui import QColor, QFont, QPainter, QPen
from PyQt5.QtWidgets import QComboBox, QFrame, QHBoxLayout, QProgressBar, QSizePolicy, QVBoxLayout, QWidget
from arayuz.bilesenler import (EsnekSatir, Kart, Rozet, UyarlanirIzgara, dugme,
                              etiket, ikon, deger_yazisi, sure_yazisi, sayi_var)
from goruntu_isleme.biyomekanik_durus import HASSASIYET_PROFILLERI, VARSAYILAN_PROFIL
from goruntu_isleme.uyari_motoru import UYARI_SURELERI_DK, VARSAYILAN_UYARI_DK
from goruntu_isleme.yan_durus import FILTRE_ADLARI, ORTANCA_ONE_EURO


class GenelBakisSayfasi(QWidget):
    """Veri kaynağını gösterir; kamera veya ölçüm motoru çalıştırmaz."""
    sayfa_istegi = pyqtSignal(str)
    izleme_istegi = pyqtSignal(bool) # İçindeki bool, başlatma mı yoksa durdurma mı istendiğini taşıyor
    profil_istegi = pyqtSignal(str)
    uyari_suresi_istegi = pyqtSignal(int)
    bildirim_test_istegi = pyqtSignal()
    yenile_istegi = pyqtSignal()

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
        self.yenile_dugmesi = dugme("Yenile")
        self.yenile_dugmesi.setToolTip("Bugünün kayıtlarını veritabanından yeniden oku.")
        self.yenile_dugmesi.clicked.connect(self.yenile_istegi.emit)
        ust_satir.addWidget(self.yenile_dugmesi)
        self.hassasiyet_secimi = QComboBox()
        self.hassasiyet_secimi.setAccessibleName("Duruş hassasiyet profili")
        for anahtar, (ad, e) in HASSASIYET_PROFILLERI.items():
            self.hassasiyet_secimi.addItem(f"Hassasiyet: {ad}", anahtar)
        self.hassasiyet_secimi.setCurrentIndex(
            max(0, self.hassasiyet_secimi.findData(VARSAYILAN_PROFIL))
        )
        self.hassasiyet_secimi.setToolTip(
            "Yol A hassasiyet profili · Sıkı (6°/8°/12°/10°) · Dengeli (7°/10°/15°/12°) · Esnek (9°/12°/18°/18°)"
        )
        self.hassasiyet_secimi.currentIndexChanged.connect(
            lambda: self.profil_istegi.emit(self.hassasiyet_secimi.currentData())
        )
        ust_satir.addWidget(self.hassasiyet_secimi)
        self.izleme_dugmesi = dugme("İzlemeyi başlat", birincil=True)
        self.izleme_dugmesi.clicked.connect(self._izleme_iste)
        ust_satir.addWidget(self.izleme_dugmesi)
        sayfa_duzeni.addLayout(ust_satir)
        self.sql_durumu_etiketi = etiket("", "kucuk")
        self.sql_durumu_etiketi.hide()
        sayfa_duzeni.addWidget(self.sql_durumu_etiketi)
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
        self.ozet_aciklamalari = {}
        kart_bilgileri = [
            ("durus_skoru", "Duruş skoru", "/ 100 · Geçerli kayıtlarda referansa uyum", "logo"),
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
            self.ozet_aciklamalari[anahtar] = etiket(aciklama, "kucuk")
            kart.icerik.addWidget(self.ozet_aciklamalari[anahtar])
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
                        ("govde_yonu_sapmasi", "Gövde yönü sapması", 180)]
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
        kart.icerik.addWidget(UyarlanirIzgara(aci_kartlari, en_fazla_sutun=2, en_az_genislik=135), 1)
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
        self.uyari_dakika_etiketi = etiket(f"{VARSAYILAN_UYARI_DK:02d}", "deger")
        self.uyari_dakika_etiketi.setStyleSheet("color: #159D91; font-size: 34px; font-weight: 600;")
        satir.addWidget(self.uyari_dakika_etiketi)
        satir.addSpacing(12)
        aciklama = QVBoxLayout()
        aciklama.setSpacing(6)
        aciklama.addWidget(etiket("Küçük hareketlere alan, uzun sapmalara hatırlatma.", "alt_baslik"))
        self.uyari_kurali_aciklamasi = etiket(self._varsayilan_uyari_metni(VARSAYILAN_UYARI_DK), "ikincil")
        aciklama.addWidget(self.uyari_kurali_aciklamasi)
        self.uyari_ilerleme_cubugu = QProgressBar()
        self.uyari_ilerleme_cubugu.setRange(0, 100)
        self.uyari_ilerleme_cubugu.setValue(0)
        self.uyari_ilerleme_cubugu.setTextVisible(False)
        self.uyari_ilerleme_cubugu.setFixedHeight(6)
        self.uyari_ilerleme_cubugu.hide()
        aciklama.addWidget(self.uyari_ilerleme_cubugu)
        satir.addLayout(aciklama, 1)
        kontroller = QHBoxLayout()
        kontroller.setSpacing(8)
        self.uyari_suresi_secimi = QComboBox()
        self.uyari_suresi_secimi.setAccessibleName("Hatırlatma süresi")
        for dk in UYARI_SURELERI_DK:
            self.uyari_suresi_secimi.addItem(f"Uyarı: {dk} dk", dk)
        self.uyari_suresi_secimi.setCurrentIndex(
            max(0, self.uyari_suresi_secimi.findData(VARSAYILAN_UYARI_DK))
        )
        self.uyari_suresi_secimi.setToolTip(
            "Biriken kambur/sapma süresi bu eşiğe ulaşınca Windows bildirimi gönderilir (5 sn kısa toparlanma tamponu, 30 sn donma koruması)."
        )
        self.uyari_suresi_secimi.currentIndexChanged.connect(self._uyari_suresi_degisti)
        kontroller.addWidget(self.uyari_suresi_secimi)
        self.bildirim_test_dugmesi = dugme("Bildirimi dene")
        self.bildirim_test_dugmesi.setToolTip("Windows sağ-alt bildirimini ve sesini test et (veritabanına kayıt eklemez).")
        self.bildirim_test_dugmesi.clicked.connect(self.bildirim_test_istegi.emit)
        kontroller.addWidget(self.bildirim_test_dugmesi)
        satir.addLayout(kontroller)
        kart.icerik.addLayout(satir)
        return kart

    @staticmethod
    def _varsayilan_uyari_metni(dakika):
        return (
            f"Aktif kural: {dakika} dakika biriken sapmada Windows bildirimi gönderilir "
            "(5 sn kısa toparlanma tamponu, 30 sn kadraj donma koruması)."
        )

    def _uyari_suresi_degisti(self):
        dakika = int(self.uyari_suresi_secimi.currentData())
        self.uyari_dakika_etiketi.setText(f"{dakika:02d}")
        if not self.veri_kaynagi.ozet_al().get("uyari_durumu"):
            self.uyari_kurali_aciklamasi.setText(self._varsayilan_uyari_metni(dakika))
        self.uyari_suresi_istegi.emit(dakika)

    def _uyari_kartini_guncelle(self, uyari_durumu):
        secili_dk = int(self.uyari_suresi_secimi.currentData())
        if not uyari_durumu or uyari_durumu.get("durum") == "bekliyor":
            self.uyari_dakika_etiketi.setText(f"{secili_dk:02d}")
            self.uyari_kurali_aciklamasi.setText(self._varsayilan_uyari_metni(secili_dk))
            self.uyari_ilerleme_cubugu.setValue(0)
            self.uyari_ilerleme_cubugu.hide()
            return
        durum = uyari_durumu["durum"]
        kova_s = uyari_durumu["kova_s"]
        esik_s = uyari_durumu["esik_s"]
        yuzde = uyari_durumu["yuzde"]
        self.uyari_dakika_etiketi.setText(f"{int(uyari_durumu['dakika']):02d}")
        if durum == "birikiyor":
            metin = f"Sapma birikiyor: {kova_s:.0f} / {esik_s:.0f} sn · 5 sn+ dik duruşta temizlenmeye başlar."
        elif durum == "tampon":
            metin = (f"Kısa dik duruş ({uyari_durumu['normal_s']:.0f} / {uyari_durumu['normal_tampon_s']:.0f} sn) · "
                     f"sayaç {kova_s:.0f} / {esik_s:.0f} sn’de bekliyor.")
        elif durum == "toparlaniyor":
            metin = f"Toparlanıyor · sapma yükü temizleniyor ({kova_s:.0f} / {esik_s:.0f} sn)."
        elif durum == "donduruldu":
            kalan = max(0.0, uyari_durumu["donma_siniri_s"] - uyari_durumu["kesinti_s"])
            metin = f"Ölçüm kesildi · sayaç {kova_s:.0f} / {esik_s:.0f} sn’de donduruldu (kalan bekleme {kalan:.0f} sn)."
        elif durum == "soguma":
            metin = (f"Hatırlatma gönderildi · tekrar uyarı için soğuma {uyari_durumu['soguma_kalan_s']:.0f} sn "
                     "(dik durulunca sıfırlanır).")
        else:
            metin = self._varsayilan_uyari_metni(secili_dk)
        self.uyari_kurali_aciklamasi.setText(metin)
        self.uyari_ilerleme_cubugu.setValue(yuzde)
        self.uyari_ilerleme_cubugu.setVisible(yuzde > 0 or durum in ("donduruldu", "soguma"))

    def _izleme_iste(self):
        aktif = self.veri_kaynagi.ozet_al()["izleme_aktif"]
        self.izleme_istegi.emit(not aktif)

    @pyqtSlot(str)
    def verileri_guncelle(self, kanal="tum"):
        if kanal not in ("ozet", "gunluk", "baglanti", "tum"):
            return
        ozet = self.veri_kaynagi.ozet_al()
        durum, aciklama = self.veri_kaynagi.durum_al("ozet")
        hazir = durum == "hazir"
        gunluk_durum, gunluk_aciklama = self.veri_kaynagi.durum_al("gunluk")
        gunluk_hazir = gunluk_durum == "hazir" if gunluk_durum != "veri_yok" else hazir
        self.sql_durumu_etiketi.setText(gunluk_aciklama)
        self.sql_durumu_etiketi.setVisible(bool(gunluk_aciklama))
        self.yenile_dugmesi.setEnabled(gunluk_durum != "yukleniyor")
        self.yenile_dugmesi.setText("Yükleniyor…" if gunluk_durum == "yukleniyor" else "Yenile")
        gun = ozet["ozet_tarihi"]
        tarih = QDate(gun.year, gun.month, gun.day) if gun else QDate.currentDate()
        tarih = QLocale(QLocale.Turkish, QLocale.Turkey).toString(tarih, "d MMMM yyyy, dddd")
        self.tarih_etiketi.setText(tarih + "  /  Günlük özet")
        for anahtar in ("durus_skoru", "uyari_sayisi"):
            self.ozet_etiketleri[anahtar].setText(deger_yazisi(ozet[anahtar] if gunluk_hazir else None))
        self.izleme_suresi_etiketi.setText(sure_yazisi(ozet["izleme_suresi_saniye"] if gunluk_hazir else None))
        self.izleme_suresi_etiketi.setToolTip("Oturumların bugüne denk gelen süresi. Kapanmamış oturumlar son ölçüm kaydına kadar sayılır.")
        olcum_dbden = ozet["olcum_kaynagi"] == "veritabani"
        kamera_dbden = ozet["kamera_kaynagi"] == "veritabani"
        aktif_kamera = deger_yazisi(ozet["aktif_kamera"] if hazir else None)
        toplam_kamera = deger_yazisi(ozet["toplam_kamera"] if hazir else None)
        self.ozet_etiketleri["kamera"].setText(f"{aktif_kamera} / {toplam_kamera}")
        kamera_zamani = ozet["kamera_durumu_zamani"]
        if kamera_dbden:
            kamera_aciklamasi = ("Son kayıt · " + kamera_zamani.strftime("%d.%m %H:%M")
                                if kamera_zamani else "Henüz kamera durum kaydı yok.")
            self.ozet_aciklamalari["kamera"].setText(kamera_aciklamasi)
            self.ozet_etiketleri["kamera"].setToolTip("Son kayıtta aktif / tanımlı kamera kanalı. Ön, sol ve sağ için 3 kanal bulunur; cihazlar burada canlı sorgulanmaz.")
        else:
            self.ozet_aciklamalari["kamera"].setText("Aktif / toplam kamera")
            self.ozet_etiketleri["kamera"].setToolTip("")
        olcum_zamani = ozet["son_olcum_zamani"]
        for anahtar, deger_etiketi in self.aci_etiketleri.items():
            deger = ozet[anahtar] if hazir else None
            var = sayi_var(deger)
            deger_etiketi.setText(deger_yazisi(deger, "°", 1))
            self.aci_cubuklari[anahtar].setVisible(var)
            self.aci_cubuklari[anahtar].setValue(round(deger) if var else 0)
            aci_aciklamasi = "Gelen ölçüm" if var else "Henüz ölçüm alınmadı."
            if olcum_dbden:
                aci_aciklamasi = ("Son kayıt · " + olcum_zamani.strftime("%H:%M:%S")
                                 if var and olcum_zamani else "Geçerli kayıtlı değer yok.")
            self.aci_aciklamalari[anahtar].setText(aci_aciklamasi)
        oran = ozet["iyi_durus_orani"] if gunluk_hazir else None
        self.iyi_durus_orani_etiketi.setText(deger_yazisi(oran, "%", 1))
        sayi = ozet["gecerli_kayit_sayisi"]
        if sayi_var(oran):
            self.icgoru_aciklamasi.setText(f"Bugünkü {sayi} geçerli kaydın referans aralığında kalan yüzdesi."
                                         if sayi is not None else "Geçerli kayıtlarda referansa uyum oranı.")
        else:
            self.icgoru_aciklamasi.setText("Günlük özet için geçerli ölçüm kaydı yok."
                                         if gunluk_hazir else "Günlük özet henüz yüklenmedi.")
        metin = {"veri_yok": "Ölçüm bekleniyor", "yukleniyor": "Veriler yükleniyor…",
                 "hata": "Ölçüm verisi alınamadı", "hazir": ozet["durus_durumu"] or "Ölçüm bekleniyor"}
        durum_metni = metin[durum]
        self.olcum_durumu_etiketi.setText(durum_metni)
        ton = ("turkuaz" if durum_metni == "Referansa yakın" else
               "sari" if durum_metni == "Referanstan sapma" else "gri")
        if self.olcum_durumu_etiketi.property("rozet") != ton:
            self.olcum_durumu_etiketi.setProperty("rozet", ton)
            self.olcum_durumu_etiketi.style().unpolish(self.olcum_durumu_etiketi)
            self.olcum_durumu_etiketi.style().polish(self.olcum_durumu_etiketi)
        self.analiz_aciklamasi.setText(aciklama or ("Son gelen ölçümler gösteriliyor." if hazir else "Henüz ölçüm alınmadı."))
        if olcum_dbden and hazir:
            metin = ("Veritabanındaki son ölçüm · " + olcum_zamani.strftime("%d.%m.%Y %H:%M:%S")
                     if olcum_zamani else "Bugün veritabanına ölçüm kaydı gelmedi.")
            self.analiz_aciklamasi.setText(metin)
        self.izleme_dugmesi.setEnabled(not ozet["izleme_isleniyor"])
        if ozet["izleme_isleniyor"]:
            self.izleme_dugmesi.setText("Durduruluyor…" if ozet["izleme_aktif"] else "Başlatılıyor…")
        else:
            self.izleme_dugmesi.setText("İzlemeyi durdur" if ozet["izleme_aktif"] else "İzlemeyi başlat")
        self.izleme_dugmesi.setToolTip("Yol A (yönlü biyomekanik + 3 sırt noktası) ile canlı izleme ve SQL kaydı.")
        self._uyari_kartini_guncelle(ozet.get("uyari_durumu") if ozet["izleme_aktif"] else None)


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
        merkez = QPointF(genislik / 2, yukseklik * 0.48)
        konumlar = [(QPointF(genislik * 0.16, merkez.y()), "Sol kamera", self.kamera_durumlari.get("sol")),
                    (QPointF(genislik * 0.84, merkez.y()), "Sağ kamera", self.kamera_durumlari.get("sag"))]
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
        self.referans_karti_duzeni = kart.icerik
        kart.icerik.addWidget(Rozet("KİŞİSEL REFERANS"))
        kart.icerik.addWidget(etiket("Başlangıç noktanı belirle", "baslik"))
        kart.icerik.addWidget(etiket("Normal çalışma pozisyonunda rahat dik otur. Referans için 5 dakika geçerli ölçüm gerekir.", "ikincil"))
        self.referans_yontemi = QComboBox()
        self.referans_yontemi.setAccessibleName("Referans ölçüm yöntemi")
        for yontem, ad in FILTRE_ADLARI.items():
            self.referans_yontemi.addItem(f"2B · {ad}", yontem)
        self.referans_yontemi.addItem("Ortak 3B (deneysel)", "baslat")
        self.referans_yontemi.setCurrentIndex(
            max(0, self.referans_yontemi.findData(ORTANCA_ONE_EURO))
        )
        kart.icerik.addWidget(self.referans_yontemi)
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
        self.referans_baslat_dugmesi.clicked.connect(
            lambda: self.referans_istegi.emit(self.referans_yontemi.currentData()))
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
            kameralar = [kamera for kamera in kameralar if kamera.get("anahtar") in ("sol", "sag")]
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
                self.kamera_kartlari_duzeni.addWidget(UyarlanirIzgara(kartlar, en_fazla_sutun=2, en_az_genislik=205))
        durum, aciklama = self.veri_kaynagi.durum_al("referans")
        referans = self.veri_kaynagi.referans_al() if durum == "hazir" else None
        ilerleme = self.veri_kaynagi.referans_ilerlemesi_al()
        suruyor = durum == "yukleniyor"
        self.referans_acisi_etiketi.setText(deger_yazisi(referans.get("bas_govde_acisi") if referans else None, "°", 1))
        ayrinti = "Henüz referans bilgisi gelmedi."
        if referans:
            ayrinti = f"Referans süresi: {sure_yazisi(referans.get('sure_saniye'))}"
            yanlar = referans.get("yan_referanslar")
            if yanlar:
                for taraf, ad in (("sol", "Sol"), ("sag", "Sağ")):
                    bas = deger_yazisi(yanlar[taraf].get("bas_govde_acisi"), "°", 1)
                    govde = deger_yazisi(yanlar[taraf].get("govde_acisi"), "°", 1)
                    sirt = yanlar[taraf].get("sirt_ovallik_acisi")
                    sirt_ek = f" · sırt {deger_yazisi(sirt, '°', 1)}" if sayi_var(sirt) else ""
                    ayrinti += f"\n{ad} baş–gövde {bas} · gövde {govde}{sirt_ek}"
            if sayi_var(referans.get("aci_toleransi")):
                ayrinti += f"\nAçı toleransı: {deger_yazisi(referans['aci_toleransi'], '°', 1)}"
        self.referans_ayrintisi.setText(ayrinti)
        self.referans_ilerlemesi.setVisible(suruyor)
        hedef, gecen = ilerleme.get("hedef_saniye"), ilerleme.get("gecen_saniye")
        self.referans_ilerlemesi.setValue(0)
        if suruyor and sayi_var(hedef) and hedef > 0 and sayi_var(gecen):
            self.referans_ilerlemesi.setValue(max(0, min(100, round(100 * gecen / hedef))))
            sure = f"{sure_yazisi(gecen)} / {sure_yazisi(hedef)}"
            aciklama = f"{sure}\n{aciklama}" if aciklama else sure
        metin = {"veri_yok": "Henüz referans bilgisi gelmedi.", "yukleniyor": "Referans ölçümleri toplanıyor…",
                 "hata": "Referans bilgisi alınamadı.", "hazir": "Kayıtlı referans gösteriliyor." if referans else "Kayıtlı referans bulunamadı."}
        self.referans_durumu.setText(aciklama or metin[durum])
        bagli = self.veri_kaynagi.baglantilar["referans_motoru"]
        self.referans_yontemi.setEnabled(bagli and not suruyor)
        self.referans_baslat_dugmesi.setEnabled(bagli and not suruyor)
        self.referans_baslat_dugmesi.setToolTip("" if bagli else "Referans motoru bağlandığında kullanılabilir.")
        self.referans_iptal_dugmesi.setEnabled(bagli and suruyor)
