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
| Gazebo ve ROS 2 simülasyonu | ROS 2 Jazzy ve Gazebo Harmonic ile çalıştı. **Ekibin bilgisayarında henüz denenmedi.** |
| Sis simülasyonu | Tarayıcıda çalışıyor. Veriler sanal, sisin sensörlere etkisi varsayım. |
| Sensör | Kod, önde bir KY-032 (engel uyarısı) ve bir HC-SR04 (önce sağda, sonra solda iki tur) için ayarlı. Ayrıntı: [yapım rehberi](donanim/KY032_REHBERI.md) |
| ESP32 kodu | Yazıldı, hatasız derlendi. **Gerçek kartta çalıştırılmadı.** |
| Python harita programı | Sanal arabayla uçtan uca çalıştı. **Gerçek veriyle ve Windows'ta denenmedi.** |
| Bağlantı şeması ve yapım rehberi | Yazıldı, donanım çalışması başlayınca uygulanacak. |
| Kalibrasyon değerleri | `python/ayarlar.ini` içindeki sayılar tahmin, ölçülecek. |

## Python programını donanımsız deneme

1. [python.org](https://www.python.org/downloads/) adresinden Python kurun (3.9 ya da üstü). Kurulumda "Add python.exe to PATH" kutusunu işaretleyin.
2. `python` klasöründe `1_benzetim.bat` dosyasına çift tıklayın. macOS ve Linux'ta: `python3 harita.py --benzetim`

Sanal araba kendi kendine yola çıkar, virajı döner ve engelin önünde durur. Engelde bip sesi duymalısınız.

## Kullanılan teknolojiler

| Teknoloji | Nerede kullanılıyor? |
|---|---|
| HTML, CSS ve JavaScript (Canvas) | Tarayıcıda açılan [sis simülasyonu](simulasyon/README.md). Ek kütüphane yok. |
| Web Audio | Simülasyondaki uyarı sesi |
| Python 3 ve Tkinter | Canlı harita ekranı, sanal araba, kalibrasyon ve testler |
| pySerial | ESP32 kabloyla bağlıyken veri okuma |
| UDP (kablosuz ağ) | Ölçümlerin karttan bilgisayara gönderilmesi |
| Arduino C++ | ESP32 ve [ESP-12 (ESP8266)](donanim/ESP12_REHBERI.md) kart kodları |
| HC-SR04, KY-032, MPU6050 | Mesafe, engel ve dönüş ölçümü. Kurulum: [yapım rehberi](donanim/KY032_REHBERI.md) |
| Gazebo ve ROS 2 | Üç boyutlu simülasyon, Linux'ta tek komutla açılır: [kurulum ve çalıştırma](ros2-gazebo/README.md) |

Donanım bölümü şimdilik bekliyor, gerçek kartta denenmedi.
