# Sisli havada yol haritalandırma

Ses dalgalı mesafe sensörleri ve jiroskop taşıyan oyuncak araba, pistin kuş bakışı haritasını laptop ekranında canlı çizer. Öndeki engelde sesli uyarı verir ve güvenli hızı gösterir. İnternet ve uydudan konum gerekmez.

![Ekran görüntüsü, sanal verilerle](test/benzetim_ekrani.png)

## Simülasyon (donanım gerekmez)

Proje şimdilik yalnızca simülasyonla gösteriliyor. `simulasyon/sis_simulasyonu.html` dosyasını indirip çift tıklayın, tarayıcıda açılır. Açılış adımları ve jüriye anlatım: [simülasyon rehberi](simulasyon/README.md)

![Sis simülasyonu, sanal verilerle](test/sis_simulasyonu_ekrani.png)

## Şu anki durum (27 Aralık 2026)

Donanım çalışması şimdilik bekliyor, kodlar ve rehberler duruyor.

| Parça | Durum |
|---|---|
| Sis simülasyonu | Tarayıcıda çalışıyor. Veriler sanal, sisin sensörlere etkisi varsayım. |
| Sensör | Kod, önde bir KY-032 (engel uyarısı) ve bir HC-SR04 (önce sağda, sonra solda iki tur) için ayarlı. Ayrıntı: [yapım rehberi](donanim/KY032_REHBERI.md) |
| ESP32 kodu | Yazıldı, hatasız derlendi. **Gerçek kartta çalıştırılmadı.** |
| Python harita programı | Sanal arabayla uçtan uca çalıştı. **Gerçek veriyle ve Windows'ta denenmedi.** |
| Bağlantı şeması, montaj ve test rehberi | Yazıldı, cumartesi uygulanacak. |
| Kalibrasyon değerleri | `python/ayarlar.ini` içindeki sayılar tahmin, ölçülecek. |

## Python programını donanımsız deneme

1. [python.org](https://www.python.org/downloads/) adresinden Python kurun (3.9 ya da üstü). Kurulumda "Add python.exe to PATH" kutusunu işaretleyin.
2. `python` klasöründe `1_benzetim.bat` dosyasına çift tıklayın. macOS ve Linux'ta: `python3 harita.py --benzetim`

Sanal araba kendi kendine yola çıkar, virajı döner ve engelin önünde durur. Engelde bip sesi duymalısınız.

## Klasörler

- `simulasyon` tarayıcıda açılan sis simülasyonu ve [jüri anlatımı](simulasyon/README.md)
- `plan` proje planı
- `donanim` bağlantı şeması ve [cumartesi rehberi](donanim/CUMARTESI_REHBERI.md)
- `gomulu-yazilim` ESP32 kodları: önce `baglanti_testi`, sonra `sisli_yol`
  - ESP-12 (ESP8266) kartı için: `baglanti_testi_esp12`, sonra `sisli_yol_esp12` ([kurulum](donanim/ESP12_REHBERI.md)). Derlendi, gerçek kartta denenmedi.
- `python` harita ekranı, benzetim, kalibrasyon ve `ayarlar.ini`
- `pist` önerilen pist çizimi
- `test` 10 nokta karşılaştırması ve yazılım testleri (`python test_yazilim.py`)
