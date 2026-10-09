"""Demo ekranlarının tek veri kaynağı. Burada kamera, veritabanı veya API açılmaz.

İleride aynı metotları SQLite ve ölçüm motorundan besleyerek sayfaları koruyabiliriz.
Sayılar arayüzü denemek içindir; klinik eşik veya doğrulanmış ölçüm değildir.
"""

from datetime import date, timedelta
import math


class OrnekVeriKaynagi:
    referans_tarihi = date(2026, 10, 9)

    def ozet_al(self):
        return {
            "durus_skoru": 84, "boyun_acisi": 44, "govde_acisi": 12,
            "omuz_farki": 2, "uyari_sayisi": 3, "aktif_kamera": 2,
            "toplam_kamera": 3, "fps": 30, "izleme_suresi": "2 sa 24 dk",
            "iyi_durus_orani": 82,
        }

    def gecmis_al(self, tarih, olcum="boyun"):
        # Demo kaydı yalnızca son yedi örnek gün için bulunur.
        gun_farki = (self.referans_tarihi - tarih).days
        if not 0 <= gun_farki < 7:
            return []
        merkez = {"boyun": 44, "govde": 12, "omuz": 2}[olcum]
        genlik = {"boyun": 5, "govde": 3, "omuz": 1}[olcum]
        return [
            (f"{9 + adim // 4:02d}:{(adim % 4) * 15:02d}",
             round(merkez + genlik * math.sin(adim * 0.31 + gun_farki)
                   + genlik * 0.3 * math.cos(adim * 0.9), 1))
            for adim in range(33)
        ]

    def oturumlari_al(self, tarih):
        if not self.gecmis_al(tarih):
            return []
        return [
            {"saat": "09:00 – 10:24", "sure": "1 sa 24 dk", "oran": "%86", "uyari": 1},
            {"saat": "11:00 – 12:00", "sure": "1 sa", "oran": "%78", "uyari": 2},
        ]

    def rapor_al(self, donem="haftalik"):
        haftalik = donem == "haftalik"
        return {
            "baslik": "3 – 9 Ekim 2026" if haftalik else "Ekim 2026 · 1–9 Ekim",
            "oran": 82 if haftalik else 78,
            "degisim": 6 if haftalik else 4,
            "sure": "18 sa 40 dk" if haftalik else "24 sa 15 dk",
            "uyari": 18 if haftalik else 27,
            "etiketler": ["Cmt", "Paz", "Pzt", "Sal", "Çar", "Per", "Cum"] if haftalik
                         else ["1 Eki", "2 Eki", "3 Eki", "4 Eki", "5 Eki", "6 Eki", "7 Eki", "8 Eki", "9 Eki"],
            "uyarilar": [4, 2, 3, 1, 3, 2, 3] if haftalik else [4, 5, 4, 2, 3, 1, 3, 2, 3],
            "hedef": 85,
        }

    def kameralari_al(self):
        return [
            {"ad": "Sol kamera", "konum": "Sol profil", "durum": "Örnek bağlantı", "aktif": True},
            {"ad": "Sağ kamera", "konum": "Sağ profil", "durum": "Örnek bağlantı", "aktif": True},
            {"ad": "Ön kamera", "konum": "Ön görünüm", "durum": "Bağlı değil", "aktif": False},
        ]

    def sohbet_yaniti(self, soru):
        soru = soru.casefold()
        if any(kelime in soru for kelime in ["ağrı", "tedavi", "teşhis"]):
            return "Bu demo, ağrının nedenini veya bir tanıyı belirleyemez. Burada yalnızca örnek duruş kayıtlarını inceleyebiliriz."
        if any(kelime in soru for kelime in ["hafta", "rapor", "ilerle"]):
            return "Örnek haftalık raporda referans aralığında geçirilen süre %82. Önceki örnek haftaya göre 6 puan artış var. Toplam 18 uyarı kaydı bulunuyor. Ayrıntıları Raporlar sayfasında görebilirsin."
        if any(kelime in soru for kelime in ["uyarı", "dakika", "kural"]):
            return "Planlanan uyarı kuralı, kişisel referanstan sapmanın kesintisiz 5 dakika sürmesi. Bu arayüz demosunda gerçek duruş takibi ve uyarı motoru henüz çalışmıyor."
        if any(kelime in soru for kelime in ["kamera", "kalibrasyon"]):
            return "Kalibrasyon ekranında iki bağlı ve bir bağlantısız örnek kamera var. Kişisel referans akışını 10 saniyelik demo ile deneyebilirsin; bu işlem kamera ölçümü üretmez."
        return "Bugünün örnek kayıtlarında 2 saat 24 dakikalık izleme ve 3 uyarı var. Referans aralığında geçirilen örnek süre %82. Bu yanıtlar uygulamanın demo verilerinden hazırlanıyor; henüz bir yapay zekâ servisine bağlı değilim."
