# PostureAI — Proje rehberi

Python 3.12 ve PyQt5 ile geliştirilen duruş analizi projesidir.
Masaüstü arayüzü ile gerçek videolardan ölçüm yapan deney şu an ayrı çalışır.
Ana klasörde yalnızca bu iki başlangıç dosyası bulunur:

| Çalıştırılacak dosya | Açtığı program |
| --- | --- |
| `main.py` | Beş sayfalı masaüstü arayüzü. Veri gelene kadar boş durum gösterir; gelen veriyle güncellenir. |
| `durus_deneyi.py` | İki gerçek video, ortak 3B iskelet ve iki dik bölümden alınan kişisel referansla karşılaştırma. Şu an geliştirdiğimiz deney budur. |

## Güncel deney nasıl çalışıyor?

`durus_deneyi.py` dosyasına PyCharm'da sağ tıklayıp **Run** de.

1. Videoların 132–137 ve 150–155. saniyeleri referans olarak alınır.
2. Kulak, omuz ve kalça noktaları iki görüntüden ortak 3B uzaya taşınır.
3. Kişinin sağ ve sol vücut noktalarından baş, omuz ve kalça merkezleri hesaplanır.
4. Referanslar sabitlenir; tahtasız 85–172. saniyeler karşılaştırılır.
5. İki dik referanstan herhangi birine yakın ölçüm "Referansa yakın" sayılır.

Video deneyinden otomatik veritabanı kaydı kaldırıldı. `durus_deneyi.py`
yalnızca görüntü işleme ve karşılaştırma deneyini çalıştırır.

Videolar fiziksel olarak kırpılmaz veya yeniden yazılmaz. Yalnızca seçilen zamanlar okunur.
Referansa katılan kareler test sayacına eklenmez. Değişken referans uyarısı bu deneyde
bilerek gösterilir; mevcut kalibrasyon ve ölçümler henüz kesin duruş doğruluğu sağlamaz.

Programı anlamak için şu dosyaları sırayla oku:

- `durus_deneyi.py`: video bölümleri ve deney ayarları.
- `goruntu_isleme/uc_boyutlu_hesap.py`: MediaPipe noktaları, üçgenleme ve üç merkez.
- `goruntu_isleme/durus_referansi.py`: açı, kişisel referans ve sapma karşılaştırması.

`deneyler/durus_penceresi.py` bu sonuçları gösterir ve oynatma düğmelerini yönetir.

## Çalıştırma

PyCharm'da proje yorumlayıcısını **Python 3.12** seç; `main.py` veya
`durus_deneyi.py` dosyasına sağ tıklayıp **Run** de. `.bat` dosyası kullanılmaz.

PowerShell ile başlatmak için:

```powershell
Set-Location 'C:\Users\petti\PostureAI-ComputerVision'
& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" main.py
```

Bu bilgisayarda Python 3.12 ve PyQt5 kuruludur. Video deneyi ayrıca OpenCV,
NumPy, MediaPipe ve Matplotlib kullanır. Mevcut `requirements.txt` dosyası
PyQt5, OpenCV, NumPy ve MSSQL bağlantısı için pyodbc bağımlılıklarını listeler:

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -m pip install -r requirements.txt
```

**PyCharm:** Proje yorumlayıcısı olarak Python 3.12'yi seç. Mevcut `.venv`
klasörü hâlâ Python 3.11'e bağlıdır; arayüz çalışması sırasında değiştirilmedi.
Çalıştırırken Python 3.12 yorumlayıcısını kullan.

## Sayfalar ve çalışan etkileşimler

| Sayfa | Denenebilen işlemler |
| --- | --- |
| Genel Bakış | Ortak veri kaynağından gelen özet ve açıların güncellenmesi; kamera ve asistan sayfalarına geçiş |
| Geçmiş | Tarih ve ölçüm seçimi; seçilen güne ait gelen kayıtların grafik ve tabloda gösterilmesi |
| Kalibrasyon | Planlanan kamera yerleşimi; gelen kamera durumları, referans sonucu ve ölçüm ilerlemesi |
| Yapay Zeka | Backend bağlıysa soru isteği gönderme; dönen yanıtları gösterme ve sohbeti temizleme |
| Raporlar | Haftalık/aylık dönem seçimi; gelen raporun özeti ve grafiği; rapor varsa PDF dışa aktarma |

Yan menüyle veya **Ctrl+1…Ctrl+5** kısayollarıyla sayfa değiştirilebilir.
Bildirim düğmesi, veri geldiyse günün uyarı sayısını gösterir; gelmediyse bunu belirtir.
Pencere daralınca menü simgelere dönüşür, kartlar yeniden sıralanır ve içerik gerektiğinde kaydırılır.

Örnek sayılar ve kayıtlar kaldırıldı. Eksik değer **—**, gerçek sıfır **0** olarak görünür.
Veri yok, yükleniyor ve bağlantı hatası ayrı mesajlarla gösterilir.
Ölçüm, referans ve asistan backend'leri henüz bağlı olmadığı için ilgili işlem düğmeleri
başlangıçta kapalıdır. Referans sayacı kendi kendine ilerlemez; sohbet uydurma yanıt üretmez.

## Dosyaların görevleri

```text
PostureAI-ComputerVision/
├── main.py                    # Uygulamayı ve Qt olay döngüsünü başlatır
├── durus_deneyi.py            # Güncel iki referanslı video deneyini başlatır
├── appsettings.json          # Yerel MSSQL bağlantı bilgileri
├── requirements.txt           # Python bağımlılığı
├── arayuz/
│   ├── ana_pencere.py          # Ana pencere, menü ve sayfa geçişleri
│   ├── tema.py                 # Renkler, yazı boyutları ve ortak stiller
│   ├── bilesenler.py           # Kartlar, rozetler, grafikler ve esnek yerleşimler
│   └── sayfalar/
│       ├── izleme.py           # Genel Bakış ve Kalibrasyon
│       ├── kayitlar.py         # Geçmiş, Raporlar ve PDF çıktısı
│       └── asistan.py          # Sohbet arayüzü
├── veriler/
│   ├── uygulama_verileri.py    # Backend'den gelen veriyi tutar, değişiklik sinyali gönderir
│   └── README.md              # Alan adları ve backend bağlantısı için kısa rehber
├── goruntu_isleme/
│   ├── uc_boyutlu_hesap.py     # 2B noktalar → 3B noktalar → üç merkez
│   └── durus_referansi.py      # Referans ve duruş karşılaştırması
├── deneyler/
│   ├── durus_penceresi.py      # Video ve 3B grafik penceresi
│   └── onceki_adimlar/         # Önceki dört deney; güncel çalışma burada değil
├── ogrenme/                   # Jupyter defterleri ve kare seçme araçları
├── veritabani/                # MSSQL bağlantısı, şema ve değişiklikler
│   └── database.py            # JSON ayarlarını okur ve MSSQL bağlantısını kontrol eder
├── Videolar/                  # Kaynak video dosyaları
├── modeller/                  # MediaPipe model dosyası
└── kalibrasyon_sonuclari/      # Kamera kalibrasyonu çıktıları
```

Klasör düzenlenirken hesaplama kuralları ve referans saniyeleri değiştirilmedi.
Jupyter defterleri, kaynak videolar ve kalibrasyon dosyaları yerlerinde kaldı.
Eski düzenin kopyası `ogrenme/yedekler/20261012_205247_klasor_duzeni` içindedir.

| Önceki dosya | Yeni yeri |
| --- | --- |
| `iki_dik_referans_deneyi.py` | `durus_deneyi.py` — artık güncel başlangıç dosyası |
| `canli_3b_demo.py` içindeki hesaplar | `goruntu_isleme/uc_boyutlu_hesap.py` |
| `durus_referansi.py` | `goruntu_isleme/durus_referansi.py` |
| `canli_3b_pencere.py` | `deneyler/durus_penceresi.py` |
| Referanssız 3B deney, tek referans deneyi, senkronizasyon ve tahta kontrolü | `deneyler/onceki_adimlar/` |

Önceki deneyler gerektiğinde proje ana klasöründen `python -m` ile açılır:

```text
python -m deneyler.onceki_adimlar.canli_3b_demo
python -m deneyler.onceki_adimlar.referans_durus_deneyi
```

## Veritabanının durumu

Yerel SQL Server'daki `PostureAI` veritabanının kolonları ve ilişkileri güncellendi.
Uygulanan SQL, `veritabani/001_postureai_guncelle.sql` dosyasındadır;
açıklaması `veritabani/uygulanan_degisim.md` içindedir.
13 Ekim 2026'da kullanıcı isteğiyle otomatik referans kaydı geri alındı.
Şu an yalnızca bağlantı yapısı vardır:

- `appsettings.json`: `ConnectionStrings.PostureAI` altında bağlantı metni.
- `veritabani/database.py`: ayarları okur ve MSSQL'e Windows hesabıyla bağlanır.

PyCharm'da `veritabani/database.py` dosyasını Run ile çalıştırmak bağlantıyı
kontrol eder ve sunucu/veritabanı adını yazdırır. Kayıt eklemez, değiştirmez veya
silmez. Ana arayüz ve video deneyi bu bağlantı dosyasını çağırmaz.

Bağlantı ayar JSON'u, duruş ayrıntıları için kullanılan `ReferenceDataJSON`
alanından farklıdır. Önceki adımda kaydedilmiş gerçek baseline kaydı DB'de
kalır; kodun geri alınması bu kaydı silmez. Veri girişini şimdilik elle yapacağız.

## Masaüstü arayüzünün çalışma mantığı

`main.py` ile açılan arayüzü anlamak için şu sırayla okunabilir:

1. `main.py`, `QApplication` oluşturur ve ortak temayı uygular.
2. `AnaPencere`, bir `UygulamaVerileri` oluşturur ve aynı nesneyi beş sayfaya verir.
3. Backend, hesapladığı veya MSSQL'den okuduğu veriyi bu nesnenin güncelleme metoduna gönderir.
4. Veri nesnesi `veri_degisti` sinyalini gönderir; ilgili sayfa kartlarını ve grafiklerini yeniden doldurur.
5. Düğme veya seçim değişikliği de ters yönde bir istek sinyali üretir; backend buna bağlanabilir.

Adlar görevlerini anlatır: `veri_kaynagi`, `tarih_secimi`, `bas_govde_acisi_etiketi`,
`izleme_suresi_etiketi`, `raporu_guncelle` gibi. Türkçe adlar klavye uyumluluğu için
ASCII harfleriyle yazılmış, açıklamalar Türkçe tutulmuştur.

## Dinamik arayüz ve sonraki entegrasyon

`main.py` şu an kamera açmaz, MSSQL sorgusu çalıştırmaz veya yapay zekâ API'si çağırmaz.
Veriyi ekrana taşıyan ortak yapı hazırdır; gerçek kaynakları bu yapıya bağlayan kod sonraki adımdır.
Sayfalar yeni veri geldiğinde pencereyi kapatıp açmadan güncellenir.

Örneğin motorun hesapladığı `olculen_aci`,
`veri_kaynagi.ozeti_guncelle({"bas_govde_acisi": olculen_aci})` ile gönderilince
Genel Bakış'taki `bas_govde_acisi_etiketi` otomatik değişir.
Bu işlem yalnız arayüzün verisini günceller; veritabanına kayıt eklemez.
Alanlar ve diğer güncelleme metotları `veriler/README.md` içinde açıklanmıştır.

Ekrandaki baş–gövde açısı mevcut deneydeki ölçüme göre adlandırıldı; klinik kifoz
veya CVA olarak sunulmaz. Omuz farkı ve duruş skoru için hesap uydurulmaz;
backend değer göndermedikçe boş kalırlar. Beş dakika uyarı motoru henüz uygulanmamıştır.
MSSQL sorguları, gerçek görüntü işleme işçisi ve asistan bağlantısı ayrı adımlardır.
Uzun süren işlemler `QThread` üzerinde çalışmalı; sonucu Qt sinyaliyle arayüzün
ana iş parçacığındaki veri nesnesine göndermelidir. Kamera/SQL işlemi sayfa çiziminde yapılmaz.

## İlk görüntü işleme deneyi: elle zaman hizalama

Önceki bu araç `deneyler/onceki_adimlar/video_senkronizasyon.py` dosyasındadır.
Proje ana klasöründen `python -m deneyler.onceki_adimlar.video_senkronizasyon`
komutuyla Python 3.12'de çalıştırılabilir.
İki videoyu yan yana açar; henüz ses eşleştirme, kalibrasyon veya MediaPipe içermez.
Pencereye tıklayıp klavyedeki şu tuşları kullan:

| Tuş | İşlem |
| --- | --- |
| A / D | İki görüntüde birlikte bir kare geri / ileri |
| Z / C | İki görüntüde birlikte yaklaşık bir saniye geri / ileri |
| J / L | Yalnız sağ görüntüyü bir kare geri / ileri kaydır |
| R | Sağ görüntünün zaman kaydırmasını sıfırla |
| K | Seçilen kaydırmayı `senkronizasyon_ayar.json` dosyasına kaydet |
| Q / Esc | Deney penceresini kapat |

Pozitif kaydırma, sağ kaydın daha ileriki bir zamanından görüntü seçmek demektir.
Başlangıçta fark sıfırdır; kayıtlı ayarlar bu ilk sürümde otomatik yüklenmez.
60 FPS için bir adım yaklaşık 16,7 ms'dir. Kareler arasında yeni görüntü üretilmez.
Kare seçimi dosyanın bildirdiği FPS üzerinden yapılır; ekranda okunan karenin
dosyadaki zaman bilgisi de gösterilir. Değişken FPS varsa bu yaklaşım ayrıca
doğrulanmalıdır. Dosya zaman bilgisi gerçek donanım pozlama zamanını kanıtlamaz.

Kodun temel sırası: soldaki kareyi seç → soldaki hedef zamanı hesapla →
sağ hedef zamana kaydırmayı ekle → sağ kareyi seç → iki görüntüyü göster.
Videolar yeniden yazılmaz veya kırpılmaz. Yalnız K tuşuyla ayar dosyası oluşturulur.

## İkinci deney: satranç tahtasının köşelerini kontrol etme

Önceki bu araç `deneyler/onceki_adimlar/tahta_kose_kontrolu.py` dosyasındadır.
Proje ana klasöründen `python -m deneyler.onceki_adimlar.tahta_kose_kontrolu`
komutuyla Python 3.12'de çalıştırılabilir.
Başlangıç örneği videoların 3. saniyesidir. Kaydedilmiş senkronizasyon ayarı
varsa kullanılır; yoksa konsola bilgi yazılarak 0 ms kabul edilir.

Bu tahtada 10 × 7 kare, 9 × 6 iç köşe vardır: toplam 54 nokta.
`koseleri_bul` önce görüntüyü griye çevirir, sonra
`cv2.findChessboardCornersSB` ile köşelerin orijinal piksel koordinatlarını bulur.
`isaretli_goruntu` bu köşeleri bir görüntü kopyasında işaretler.
Yakınlaştırma yalnızca gösterimi değiştirir; ölçüm koordinatlarını değiştirmez.

- A/D: kare kare, Z/C: yaklaşık bir saniye geri/ileri.
- T: tahtaya yakın görünüm / tüm görüntü.
- Q veya Esc: kapat.

İlk ve son köşe 0 ve 53 etiketleriyle gösterilir. İki görüntüde aynı numara
aynı fiziksel noktaya denk gelmelidir. İlk kontrol örneğinde sıra ters çıkıyor;
hesaplamadan önce bu eşleşme düzeltilecek. Algılayıcının başarılı sonuç
vermesi tek başına doğru eşleşme veya iyi kalibrasyon anlamına gelmez.
Bu dosya henüz kamera matrisi, lens bozulması, stereo konum veya 3B nokta hesaplamaz.
