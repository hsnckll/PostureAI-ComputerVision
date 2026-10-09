# PostureAI — Masaüstü arayüz demosu

Python 3.12 ve PyQt5 ile hazırlanmış, Türkçe bir duruş izleme arayüzüdür.
Bu aşamada amaç sayfaları, yerleşimleri ve kullanıcı etkileşimlerini çalışır hale getirmektir.
Kartlar ve grafikler `veriler/ornek_veriler.py` dosyasındaki örnek verileri gösterir.

## Çalıştırma

En kolay yol: proje klasöründeki **BASLAT.bat** dosyasına çift tıkla.
Bu dosya bilgisayardaki Python 3.12 yorumlayıcısını açıkça seçer.

PowerShell ile başlatmak için:

```powershell
Set-Location 'C:\Users\petti\PostureAI-ComputerVision'
& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" main.py
```

Bu bilgisayarda Python 3.12 ve PyQt5 kuruludur. Başka bir kurulumda gereken tek
doğrudan bağımlılık `requirements.txt` içindeki `PyQt5==5.15.11` paketidir:

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -m pip install -r requirements.txt
```

**PyCharm:** Proje yorumlayıcısı olarak Python 3.12'yi seç. Mevcut `.venv`
klasörü hâlâ Python 3.11'e bağlıdır; arayüz çalışması sırasında değiştirilmedi.
`BASLAT.bat`, bu eski sanal ortamı kullanmaz.

## Sayfalar ve çalışan etkileşimler

| Sayfa | Denenebilen işlemler |
| --- | --- |
| Genel Bakış | Özet kartları, açı değerleri, demo durumunu duraklatma/devam ettirme; Kalibrasyon ve Yapay Zeka sayfalarına geçiş |
| Geçmiş | Tarih ve ölçüm seçimi; kartların, çizgi grafiğinin ve oturum tablosunun güncellenmesi; grafik üzerinde değer gösterimi |
| Kalibrasyon | Örnek kamera yerleşimi ve durumları; 10 saniyelik referans demosunu başlatma, iptal etme ve yeniden başlatma |
| Yapay Zeka | Önerilen sorular, mesaj gönderme, Enter ile gönderme ve sohbeti temizleme; yerel örnek yanıtlar |
| Raporlar | Haftalık/aylık dönem seçimi; uyarı grafiği ve hedef ilerlemesi; seçilen konuma gerçek PDF dosyası kaydetme |

Yan menüyle veya **Ctrl+1…Ctrl+5** kısayollarıyla sayfa değiştirilebilir.
Bildirim düğmesi, örnek bildirimlerden ilgili sayfalara geçiş sağlar.
Pencere daralınca menü simgelere dönüşür, kartlar yeniden sıralanır ve içerik gerektiğinde kaydırılır.

Geçmiş için örnek kayıtlar **3–9 Ekim 2026** tarihleri arasındadır.
Başka bir tarih seçilince boş kayıt durumu gösterilir.
Aylık rapor, **1–9 Ekim 2026** arasındaki örnek dönemi kapsar.

## Dosyaların görevleri

```text
PostureAI-ComputerVision/
├── main.py                    # Uygulamayı ve Qt olay döngüsünü başlatır
├── BASLAT.bat                 # Windows'ta Python 3.12 ile açar
├── requirements.txt           # Python bağımlılığı
├── arayuz/
│   ├── ana_pencere.py          # Ana pencere, menü ve sayfa geçişleri
│   ├── tema.py                 # Renkler, yazı boyutları ve ortak stiller
│   ├── bilesenler.py           # Kartlar, rozetler, grafikler ve esnek yerleşimler
│   └── sayfalar/
│       ├── izleme.py           # Genel Bakış ve Kalibrasyon
│       ├── kayitlar.py         # Geçmiş, Raporlar ve PDF çıktısı
│       └── asistan.py          # Sohbet arayüzü
└── veriler/
    └── ornek_veriler.py        # Sayfalardan ayrı tutulan örnek veri kaynağı
```

Programı anlamak için şu sırayla okunabilir:

1. `main.py`, `QApplication` oluşturur ve ortak temayı uygular.
2. `AnaPencere`, bir `OrnekVeriKaynagi` oluşturur ve aynı nesneyi beş sayfaya verir.
3. Her sayfa, veri kaynağının ilgili metodunu çağırıp kartları ve grafikleri doldurur.
4. Kullanıcının tıklaması veya seçim değiştirmesi bir Qt sinyali üretir; bağlı metot çalışır.
5. İlgili etiket, grafik veya sayfa güncellenir; Qt olay döngüsü arayüzü yeniden çizer.

Adlar görevlerini anlatır: `veri_kaynagi`, `tarih_secimi`, `boyun_acisi`,
`referans_sayaci`, `raporu_guncelle` gibi. Türkçe adlar klavye uyumluluğu için
ASCII harfleriyle yazılmış, açıklamalar Türkçe tutulmuştur.

## Demo sınırı ve sonraki entegrasyon

Bu sürüm gerçek kamera açmaz, veritabanına bağlanmaz ve bir yapay zekâ API'si çağırmaz.
Sohbet yanıtları yerel örnek metinlerdir. Referans demosu gerçek kalibrasyon kaydı üretmez.
Genel Bakış'taki duraklatma düğmesi demo durumunu değiştirir; gerçek ölçüm akışı yoktur.
Beş dakika uyarı motoru henüz uygulanmamıştır. PDF çıktısında da demo verisi olduğu belirtilir.
Açıların klinik tanımları ve duruş skoru formülü henüz doğrulanmamıştır;
gösterilen değerler arayüz örnekleridir.

İleride SQLite ve gerçek görüntü işleme motoru bağlanırken `ozet_al`, `gecmis_al`,
`oturumlari_al`, `rapor_al`, `kameralari_al` ve `sohbet_yaniti` veri sağlayıcı
metotlarının arayüzü korunacak. Böylece ekranların veri alma biçimini baştan yazmak gerekmeyecek.
Kamera işlemleri için `QThread`, ölçüm kalitesi kontrolleri ve zamana dayalı uyarı motoru
ayrı bir sonraki geliştirme adımıdır. Mevcut `QTimer`, yalnızca kısa arayüz demo akışlarında kullanılır.
