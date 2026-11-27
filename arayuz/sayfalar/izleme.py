"""Genel bakış ve referans ekranları; yeni veri geldikçe alanlarını günceller."""

import math

from PyQt5.QtCore import QDate, QLocale, QPointF, QRectF, Qt, pyqtSignal, pyqtSlot
from PyQt5.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen, QPolygonF
from PyQt5.QtWidgets import QFrame, QHBoxLayout, QProgressBar, QSizePolicy, QVBoxLayout, QWidget
from arayuz.bilesenler import (EsnekSatir, Kart, Rozet, SecimKutusu, UyarlanirIzgara, dugme,
                              etiket, ikon, deger_yazisi, sure_yazisi, sayi_var)
from arayuz.kalibrasyon_rehberi import KalibrasyonRehberiPenceresi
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
        self.hassasiyet_secimi = SecimKutusu()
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
        self.uyari_suresi_secimi = SecimKutusu()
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
    """Üstten görünüm kamera yerleşimi: tahmini 3B konum varsa onu, yoksa varsayılan şemayı çizer."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.kamera_durumlari = {}
        self.yerlesim = None
        self.setMinimumHeight(310)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.setAccessibleName("Kamera yerleşimi, üstten görünüm")

    def veri_ayarla(self, kameralar, yerlesim=None):
        self.kamera_durumlari = {k.get("anahtar"): k.get("aktif") for k in kameralar}
        self.yerlesim = yerlesim
        self.update()

    @staticmethod
    def _taraf_rengi(aktif):
        return "#159D91" if aktif is True else "#B88B3B" if aktif is False else "#5E747E"

    @staticmethod
    def _yazi_tipi(punto, kalin=False):
        font = QFont("Segoe UI")
        font.setPointSizeF(float(punto))
        if kalin:
            font.setWeight(QFont.DemiBold)
        return font

    def _etiket_kapsulu_ciz(self, p, merkez, metin, *, arka="#FFFFFF", kenar="#C8DDDA", yazi="#234149", punto=8.5, kalin=True):
        font = self._yazi_tipi(punto, kalin)
        p.setFont(font)
        fm = QFontMetricsF(font)
        tw = fm.horizontalAdvance(metin)
        th = fm.height()
        w = tw + 14.0
        h = th + 6.0
        x = max(8.0, min(self.width() - w - 8.0, merkez.x() - w / 2.0))
        y = max(28.0, min(self.height() - h - 32.0, merkez.y() - h / 2.0))
        kutu = QRectF(x, y, w, h)
        p.setPen(QPen(QColor(kenar), 1.0))
        p.setBrush(QColor(arka))
        p.drawRoundedRect(kutu, h / 2.0, h / 2.0)
        p.setPen(QColor(yazi))
        p.drawText(kutu, Qt.AlignCenter, metin)
        return kutu

    def _kullanici_ciz(self, p, merkez, *, ok_goster=True):
        # Dış halka ve kişi simgesi
        p.setPen(QPen(QColor("#D6E8E4"), 1.2))
        p.setBrush(QColor(21, 157, 145, 18))
        p.drawEllipse(merkez, 33.0, 33.0)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#159D91"))
        p.drawEllipse(merkez, 22.0, 22.0)
        p.setPen(QPen(QColor("#FFFFFF"), 1.9))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(QPointF(merkez.x(), merkez.y() - 5.5), 5.2, 5.2)
        p.drawArc(QRectF(merkez.x() - 10.0, merkez.y() + 2.0, 20.0, 14.5), 0, 180 * 16)
        if ok_goster:
            # Kullanıcının baktığı ön yönü (monitör tarafı) gösteren küçük ok
            ok = QPolygonF([
                QPointF(merkez.x(), merkez.y() - 40.0),
                QPointF(merkez.x() - 5.5, merkez.y() - 32.5),
                QPointF(merkez.x() + 5.5, merkez.y() - 32.5),
            ])
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#159D91"))
            p.drawPolygon(ok)

    def _kamera_ikonu_ciz(self, p, konum, bakis_x, bakis_y, renk):
        """Kamerayı gerçek bakış yönüne (ekranda +X sağ, +Y aşağı) döndürerek çizer."""
        aci_deg = math.degrees(math.atan2(-bakis_y, bakis_x))
        p.save()
        p.translate(konum)
        p.rotate(aci_deg)
        # Lens konisi (ön yüz)
        lens = QPolygonF([
            QPointF(9.0, -5.5),
            QPointF(16.5, -8.5),
            QPointF(16.5, 8.5),
            QPointF(9.0, 5.5),
        ])
        p.setPen(QPen(QColor(renk), 1.5))
        p.setBrush(QColor("#EBF7F5"))
        p.drawPolygon(lens)
        # Kamera gövdesi
        p.setPen(QPen(QColor(renk), 1.8))
        p.setBrush(QColor("#FFFFFF"))
        p.drawRoundedRect(QRectF(-13.0, -10.5, 22.0, 21.0), 5.5, 5.5)
        # Durum noktası
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(renk))
        p.drawEllipse(QPointF(-2.0, 0.0), 3.6, 3.6)
        p.restore()

    def _gorus_konisi_ciz(self, p, konum, bakis_x, bakis_y, fov_deg, uzunluk_px, aktif):
        merkez_aci = math.atan2(-bakis_y, bakis_x)
        yari_fov = math.radians(max(28.0, min(95.0, float(fov_deg))) * 0.5)
        noktalar = [konum]
        adim = 14
        for i in range(adim + 1):
            a = merkez_aci - yari_fov + (2.0 * yari_fov * i / adim)
            noktalar.append(QPointF(konum.x() + math.cos(a) * uzunluk_px, konum.y() + math.sin(a) * uzunluk_px))
        dolgu = QColor(21, 157, 145, 24) if aktif is not False else QColor(184, 139, 59, 20)
        kenar = QColor(21, 157, 145, 72) if aktif is not False else QColor(184, 139, 59, 68)
        p.setPen(Qt.NoPen)
        p.setBrush(dolgu)
        p.drawPolygon(QPolygonF(noktalar))
        # İki yan görüş sınırı
        p.setPen(QPen(kenar, 1.0, Qt.DashLine))
        p.drawLine(konum, noktalar[1])
        p.drawLine(konum, noktalar[-1])
        # Optik eksen (ince merkez çizgisi)
        eksen_son = QPointF(konum.x() + math.cos(merkez_aci) * (uzunluk_px * 0.88),
                            konum.y() + math.sin(merkez_aci) * (uzunluk_px * 0.88))
        p.setPen(QPen(QColor(21, 157, 145, 55), 1.0, Qt.DotLine))
        p.drawLine(konum, eksen_son)

    def _varsayilan_ciz(self, p, genislik, yukseklik):
        merkez = QPointF(genislik / 2.0, yukseklik * 0.50)
        konumlar = [
            (QPointF(genislik * 0.18, merkez.y()), "Sol kamera", self.kamera_durumlari.get("sol"), 1.0, 0.0),
            (QPointF(genislik * 0.82, merkez.y()), "Sağ kamera", self.kamera_durumlari.get("sag"), -1.0, 0.0),
        ]
        # Hafif referans halkası
        p.setPen(QPen(QColor("#E3EEEC"), 1.0, Qt.DashLine))
        p.setBrush(Qt.NoBrush)
        for r in (62.0, 110.0):
            if r * 2.1 < min(genislik, yukseklik):
                p.drawEllipse(merkez, r, r)
        p.setPen(QPen(QColor("#C8DDDA"), 1.1, Qt.DashLine))
        for konum, _, _, _, _ in konumlar:
            p.drawLine(konum, merkez)
        self._kullanici_ciz(p, merkez, ok_goster=True)
        for konum, ad, aktif, bx, by in konumlar:
            renk = self._taraf_rengi(aktif)
            self._kamera_ikonu_ciz(p, konum, bx, by, renk)
            p.setFont(self._yazi_tipi(9.0))
            p.setPen(QColor("#49636A"))
            p.drawText(QRectF(konum.x() - 60, konum.y() + 18, 120, 22), Qt.AlignCenter, ad)
        p.setFont(self._yazi_tipi(8.5))
        p.setPen(QColor("#7D9499"))
        p.drawText(QRectF(8, 10, genislik - 16, 18), Qt.AlignCenter, "▲ Kullanıcının önü")
        p.setPen(QColor("#6E8388"))
        p.drawText(
            QRectF(8, yukseklik - 28, genislik - 16, 20),
            Qt.AlignCenter,
            "Üstten görünüm · varsayılan şematik yerleşim (algılama henüz yapılmadı)",
        )

    def _tahmini_yerlesim_ciz(self, p, genislik, yukseklik, y):
        sol, sag = y["sol"], y["sag"]
        xs = [0.0, float(sol["x_cm"]), float(sag["x_cm"])]
        ys = [0.0, float(sol["y_cm"]), float(sag["y_cm"])]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        yayilim = max(max_x - min_x, max_y - min_y, 120.0)
        kenar_cm = max(38.0, yayilim * 0.24)
        bx0, bx1 = min_x - kenar_cm, max_x + kenar_cm
        by0, by1 = min_y - kenar_cm, max_y + kenar_cm

        ust_pad, alt_pad, yan_pad = 36.0, 38.0, 62.0
        alan_w = max(80.0, genislik - 2.0 * yan_pad)
        alan_h = max(80.0, yukseklik - ust_pad - alt_pad)
        olcek = min(alan_w / max(1.0, bx1 - bx0), alan_h / max(1.0, by1 - by0))
        dunya_cx = 0.5 * (bx0 + bx1)
        dunya_cy = 0.5 * (by0 + by1)
        ekran_cx = yan_pad + 0.5 * alan_w
        ekran_cy = ust_pad + 0.5 * alan_h

        def nokta(x_cm, y_cm):
            return QPointF(ekran_cx + (x_cm - dunya_cx) * olcek, ekran_cy - (y_cm - dunya_cy) * olcek)

        kisi_pt = nokta(0.0, 0.0)
        sol_pt = nokta(float(sol["x_cm"]), float(sol["y_cm"]))
        sag_pt = nokta(float(sag["x_cm"]), float(sag["y_cm"]))

        # 1. Ölçekli mesafe halkaları (50 cm, 100 cm, 150 cm, 200 cm…)
        p.setFont(self._yazi_tipi(7.8))
        en_uzak_cm = max(float(sol["mesafe_cm"]), float(sag["mesafe_cm"]), 100.0)
        adim_cm = 50.0 if en_uzak_cm <= 220.0 else 100.0
        halka = adim_cm
        while halka <= en_uzak_cm + adim_cm:
            r_px = halka * olcek
            if r_px >= 38.0 and r_px <= max(genislik, yukseklik):
                p.setPen(QPen(QColor("#E0ECE9"), 1.0, Qt.DashLine))
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(kisi_pt, r_px, r_px)
                etiket_m = f"{halka / 100.0:g} m"
                ey = kisi_pt.y() + r_px * 0.68
                ex = kisi_pt.x() + r_px * 0.68
                if 32.0 < ey < yukseklik - 42.0 and 24.0 < ex < genislik - 24.0:
                    p.setPen(QColor("#8DA3A8"))
                    p.drawText(
                        QRectF(ex - 18, ey - 8, 36, 14),
                        Qt.AlignCenter,
                        etiket_m,
                    )
            halka += adim_cm

        # 2. Yarı saydam görüş alanı konileri (FOV)
        for taraf_key, pt, veri in (("sol", sol_pt, sol), ("sag", sag_pt, sag)):
            koni_cm = min(max(float(veri["mesafe_cm"]) * 1.15, 130.0), 300.0)
            self._gorus_konisi_ciz(
                p,
                pt,
                float(veri["bakis_x"]),
                float(veri["bakis_y"]),
                float(veri.get("fov_deg", 57.0)),
                koni_cm * olcek,
                self.kamera_durumlari.get(taraf_key),
            )

        # 3. Kullanıcı -> kamera kesikli çizgileri
        p.setPen(QPen(QColor("#B7D0CE"), 1.1, Qt.DotLine))
        p.drawLine(kisi_pt, sol_pt)
        p.drawLine(kisi_pt, sag_pt)

        # 4. İki kamera arası ölçü çizgisi ve mesafe/açı kapsülü
        p.setPen(QPen(QColor("#699E9A"), 1.4, Qt.DashLine))
        p.drawLine(sol_pt, sag_pt)
        ara_orta = QPointF(0.5 * (sol_pt.x() + sag_pt.x()), 0.5 * (sol_pt.y() + sag_pt.y()))
        dx_k = sag_pt.x() - sol_pt.x()
        dy_k = sag_pt.y() - sol_pt.y()
        uz_k = math.hypot(dx_k, dy_k)
        iki_kamera_yakin = uz_k < 76.0
        # Çizgi kişi simgesinin üstünden geçiyorsa veya iki kamera çok yakınsa kapsülü temiz alana ötele
        if iki_kamera_yakin:
            ux = ara_orta.x() - kisi_pt.x()
            uy = ara_orta.y() - kisi_pt.y()
            un = math.hypot(ux, uy) or 1.0
            ara_orta = QPointF(ara_orta.x() + (ux / un) * 64.0, ara_orta.y() + (uy / un) * 44.0)
        elif math.hypot(ara_orta.x() - kisi_pt.x(), ara_orta.y() - kisi_pt.y()) < 54.0 and uz_k > 1.0:
            nx, ny = -dy_k / uz_k, dx_k / uz_k
            if ny > 0:
                nx, ny = -nx, -ny
            ara_orta = QPointF(ara_orta.x() + nx * 56.0, ara_orta.y() + ny * 56.0)
        ara_cm = float(y["kameralar_arasi_cm"])
        ara_aci = float(y["kameralar_arasi_aci_deg"])
        ara_kutu = self._etiket_kapsulu_ciz(
            p,
            ara_orta,
            f"~{ara_cm:.0f} cm · {ara_aci:.0f}°",
            arka="#FFFFFF",
            kenar="#B6D7D3",
            yazi="#164E54",
            punto=8.5,
            kalin=True,
        )

        # Kullanıcıya mesafe etiketleri (çakışmayacak kadar yer varsa)
        cizilen_kutular = [ara_kutu]
        for pt, veri in ((sol_pt, sol), (sag_pt, sag)):
            dist_px = math.hypot(pt.x() - kisi_pt.x(), pt.y() - kisi_pt.y())
            if dist_px >= 82.0:
                ort = QPointF(kisi_pt.x() + (pt.x() - kisi_pt.x()) * 0.52,
                              kisi_pt.y() + (pt.y() - kisi_pt.y()) * 0.52)
                if not any(k.adjusted(-26, -16, 26, 16).contains(ort) for k in cizilen_kutular):
                    kutu = self._etiket_kapsulu_ciz(
                        p,
                        ort,
                        f"~{float(veri['mesafe_cm']):.0f} cm",
                        arka="#F7FBFA",
                        kenar="#D3E4E2",
                        yazi="#456168",
                        punto=7.8,
                        kalin=False,
                    )
                    cizilen_kutular.append(kutu)

        # 5. Kullanıcı ve döndürülmüş kamera simgeleri
        self._kullanici_ciz(p, kisi_pt, ok_goster=True)
        for idx, (taraf_key, ad, pt, veri) in enumerate((
            ("sol", "Sol kamera", sol_pt, sol),
            ("sag", "Sağ kamera", sag_pt, sag),
        )):
            renk = self._taraf_rengi(self.kamera_durumlari.get(taraf_key))
            self._kamera_ikonu_ciz(p, pt, float(veri["bakis_x"]), float(veri["bakis_y"]), renk)
            # Etiketi kamera simgesinden güvenli boşlukla dışarı yerleştir
            vx = pt.x() - kisi_pt.x()
            vy = pt.y() - kisi_pt.y()
            vn = math.hypot(vx, vy) or 1.0
            if iki_kamera_yakin:
                ek_x = -68.0 if idx == 0 else 66.0
                ek_y = -24.0 if idx == 0 else 28.0
            else:
                ek_x = (vx / vn) * 20.0
                ek_y = 30.0 if vy >= -15.0 else -38.0
            lx = max(64.0, min(genislik - 64.0, pt.x() + ek_x))
            ly = max(42.0, min(yukseklik - 46.0, pt.y() + ek_y))
            p.setFont(self._yazi_tipi(8.8, kalin=True))
            p.setPen(QColor("#24424A"))
            p.drawText(QRectF(lx - 60, ly - 10, 120, 16), Qt.AlignCenter, ad)
            p.setFont(self._yazi_tipi(7.8))
            p.setPen(QColor("#5C757C"))
            az = float(veri["azimut_deg"])
            p.drawText(
                QRectF(lx - 60, ly + 5, 120, 14),
                Qt.AlignCenter,
                f"~{float(veri['mesafe_cm']):.0f} cm · {az:+.0f}°",
            )

        # 6. Üst yön ve alt kaynak etiketi
        p.setFont(self._yazi_tipi(8.4))
        p.setPen(QColor("#6E888E"))
        p.drawText(QRectF(8, 10, genislik - 16, 18), Qt.AlignCenter, "▲ Kullanıcının önü")
        zaman = y.get("zaman_etiketi", "")
        ornek = y.get("ornek_sayisi")
        ek = f" ({zaman} · {ornek} kare)" if zaman and ornek else (f" ({zaman})" if zaman else "")
        p.setPen(QColor("#60787E"))
        p.drawText(
            QRectF(10, yukseklik - 28, genislik - 20, 20),
            Qt.AlignCenter,
            f"Üstten görünüm · görüntü tabanlı tahmini yerleşim{ek}",
        )

    def paintEvent(self, olay):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        genislik, yukseklik = float(self.width()), float(self.height())
        zemin = QRectF(self.rect())
        yol = QPainterPath()
        yol.addRoundedRect(zemin, 14.0, 14.0)
        p.setClipPath(yol)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#F3F8F7"))
        p.drawRoundedRect(zemin, 14.0, 14.0)

        if self.yerlesim is not None:
            self._tahmini_yerlesim_ciz(p, genislik, yukseklik, self.yerlesim)
        else:
            self._varsayilan_ciz(p, genislik, yukseklik)


class KalibrasyonSayfasi(QWidget):
    """Gerçek referans kaydını, tahmini kamera yerleşimini ve ilerlemeyi gösterir."""
    referans_istegi = pyqtSignal(str)
    yerlesim_istegi = pyqtSignal(str)

    def __init__(self, veri_kaynagi, parent=None):
        super().__init__(parent)
        self.veri_kaynagi = veri_kaynagi
        sayfa_duzeni = QVBoxLayout(self)
        sayfa_duzeni.setContentsMargins(0, 0, 0, 0)
        sayfa_duzeni.setSpacing(18)
        sema_karti = Kart()
        sema_ust = QHBoxLayout()
        sema_baslik_kutusu = QVBoxLayout()
        sema_baslik_kutusu.setSpacing(3)
        sema_baslik_kutusu.addWidget(etiket("Birlikte çalışan bakış açıları", "alt_baslik"))
        sema_baslik_kutusu.addWidget(etiket("Kameraların tahmini konumlarını ve sana göre açılarını üstten görünümde incele.", "ikincil"))
        sema_ust.addLayout(sema_baslik_kutusu, 1)
        self.yerlesim_algila_dugmesi = dugme("Yerleşimi algıla")
        self.yerlesim_algila_dugmesi.setToolTip(
            "Kâğıt gerekmeden, sabit otururken 2–3 saniyede kameraların tahmini konumunu ve açısını algıla "
            "(modelin 3B vücut ölçeği ve yatay kamera varsayımına dayalı tahmindir)."
        )
        self.yerlesim_algila_dugmesi.clicked.connect(self._yerlesim_dugmesine_basildi)
        sema_ust.addWidget(self.yerlesim_algila_dugmesi, 0, Qt.AlignTop)
        self.yerlesim_sifirla_dugmesi = dugme("Sıfırla")
        self.yerlesim_sifirla_dugmesi.setToolTip("Kayıtlı tahmini yerleşimi silip varsayılan şemaya dön.")
        self.yerlesim_sifirla_dugmesi.clicked.connect(lambda: self.yerlesim_istegi.emit("sifirla"))
        self.yerlesim_sifirla_dugmesi.hide()
        sema_ust.addWidget(self.yerlesim_sifirla_dugmesi, 0, Qt.AlignTop)
        sema_karti.icerik.addLayout(sema_ust)
        self.kamera_semasi = KameraDuzeniSemasi()
        sema_karti.icerik.addWidget(self.kamera_semasi, 1)
        self.yerlesim_bilgisi = etiket(
            "Şema başlangıçta varsayılan yerleşimi gösterir. Normal otururken 'Yerleşimi algıla'ya bas veya canlı izleme başlat.",
            "kucuk",
        )
        sema_karti.icerik.addWidget(self.yerlesim_bilgisi)
        sayfa_duzeni.addWidget(EsnekSatir(sema_karti, self._referans_karti(), esik=830, oranlar=(3, 2)), 1)
        self.kamera_kartlari_duzeni = QVBoxLayout()
        sayfa_duzeni.addLayout(self.kamera_kartlari_duzeni)
        self.veri_kaynagi.veri_degisti.connect(self.verileri_guncelle)
        self.verileri_guncelle()

    def _yerlesim_dugmesine_basildi(self):
        durum, _ = self.veri_kaynagi.durum_al("yerlesim")
        self.yerlesim_istegi.emit("iptal" if durum == "yukleniyor" else "algila")

    def _referans_karti(self):
        kart = Kart()
        kart.icerik.addWidget(Rozet("KİŞİSEL REFERANS"))
        kart.icerik.addWidget(etiket("Başlangıç noktanı belirle", "baslik"))
        kart.icerik.addWidget(etiket("Normal çalışma pozisyonunda rahat dik otur. Referans için 5 dakika geçerli ölçüm gerekir.", "ikincil"))
        self.referans_yontemi = SecimKutusu()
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
        self.rehber_dugmesi = dugme("Doğru duruş rehberini incele")
        self.rehber_dugmesi.setToolTip("Baseline öncesi bilimsel 5 adım ve yan-profil karşılaştırma rehberini aç.")
        self.rehber_dugmesi.clicked.connect(self._rehberi_ac)
        kart.icerik.addWidget(self.rehber_dugmesi)
        self.referans_baslat_dugmesi = dugme("Referans almayı başlat", birincil=True)
        self.referans_baslat_dugmesi.clicked.connect(
            lambda: self.referans_istegi.emit(self.referans_yontemi.currentData()))
        kart.icerik.addWidget(self.referans_baslat_dugmesi)
        self.referans_iptal_dugmesi = dugme("İptal et")
        self.referans_iptal_dugmesi.setEnabled(False)
        self.referans_iptal_dugmesi.clicked.connect(lambda: self.referans_istegi.emit("iptal"))
        kart.icerik.addWidget(self.referans_iptal_dugmesi)
        return kart

    def _rehberi_ac(self):
        KalibrasyonRehberiPenceresi(self.window(), onay_zorunlu=False).exec_()

    @pyqtSlot(str)
    def verileri_guncelle(self, kanal="tum"):
        if kanal not in ("kamera", "yerlesim", "referans", "baglanti", "tum"):
            return
        yerlesim = self.veri_kaynagi.kamera_yerlesimi_al()
        if kanal in ("kamera", "yerlesim", "tum"):
            durum, aciklama = self.veri_kaynagi.durum_al("kamera")
            kameralar = self.veri_kaynagi.kameralari_al() if durum == "hazir" else []
            kameralar = [kamera for kamera in kameralar if kamera.get("anahtar") in ("sol", "sag")]
            self.kamera_semasi.veri_ayarla(kameralar, yerlesim)
            if kanal in ("kamera", "tum"):
                while self.kamera_kartlari_duzeni.count():
                    eski = self.kamera_kartlari_duzeni.takeAt(0).widget()
                    if eski is not None:
                        eski.hide()
                        eski.setParent(None)
                        eski.deleteLater()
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
        if kanal in ("yerlesim", "tum"):
            y_durum, y_aciklama = self.veri_kaynagi.durum_al("yerlesim")
            algilaniyor = y_durum == "yukleniyor"
            self.yerlesim_algila_dugmesi.setText("İptal et" if algilaniyor else "Yerleşimi algıla")
            self.yerlesim_sifirla_dugmesi.setVisible(yerlesim is not None and not algilaniyor)
            if algilaniyor:
                self.yerlesim_bilgisi.setText(y_aciklama or "Kamera konumları tahmin ediliyor…")
            elif y_durum == "hata" and y_aciklama:
                self.yerlesim_bilgisi.setText(y_aciklama)
            elif yerlesim is not None:
                sol, sag = yerlesim["sol"], yerlesim["sag"]
                ozet_metni = (
                    f"Tahmini (vücut ölçeğine dayalı) · Kameralar arası: ~{yerlesim['kameralar_arasi_cm']:.0f} cm "
                    f"({yerlesim['kameralar_arasi_aci_deg']:.0f}°) · "
                    f"Sol: ~{sol['mesafe_cm']:.0f} cm ({sol['azimut_deg']:+.0f}°) · "
                    f"Sağ: ~{sag['mesafe_cm']:.0f} cm ({sag['azimut_deg']:+.0f}°)"
                )
                if y_aciklama and ("otomatik" in y_aciklama or "arka planda" in y_aciklama):
                    ozet_metni = f"{ozet_metni}\n{y_aciklama}"
                self.yerlesim_bilgisi.setText(ozet_metni)
            else:
                self.yerlesim_bilgisi.setText(
                    y_aciklama
                    or "Şema başlangıçta varsayılan yerleşimi gösterir. Normal otururken 'Yerleşimi algıla'ya bas veya canlı izleme başlat."
                )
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
