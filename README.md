# Sisli havada yol haritalandırma

Siste sürücü yolu göremez, kamera da işe yaramaz. Bu projede araç yolu ses sensörleri ve jiroskopla ölçüyor, haritasını ekrana canlı çiziyor. Önüne engel çıkınca uyarı veriyor ve o anki güvenli hızı gösteriyor. İnternet ya da GPS kullanmıyor.

Şu an projeyi simülasyonla gösteriyoruz, gerçek araçta henüz denemedik.

![Sis simülasyonu](test/sis_simulasyonu_ekrani.png)

## Simülasyonlar

**Tarayıcıda:** Depoyu indirin ve `simulasyon/sis_simulasyonu.html` dosyasına çift tıklayın. Kullanımı ve jüriye anlatımı [simülasyon rehberinde](simulasyon/README.md).

**Gazebo ve ROS 2 ile:** Üç boyutlu, Linux'ta çalışıyor. Kurulum adımları [Gazebo rehberinde](ros2-gazebo/README.md).

**Python ile:** Gerçek araç için yazdığımız harita programını sanal araçla çalıştırır.

1. [python.org](https://www.python.org/downloads/) adresinden Python 3.9 veya daha yeni bir sürüm kurun. Kurulumda "Add python.exe to PATH" kutusunu işaretleyin.
2. `python` klasöründeki `1_benzetim.bat` dosyasına çift tıklayın. macOS ve Linux'ta aynı klasörde `python3 harita.py --benzetim` yazın.

## Kullanılan teknolojiler

| Teknoloji | Ne için kullandık? |
|---|---|
| HTML, CSS, JavaScript | Tarayıcı simülasyonu |
| Gazebo, ROS 2 | Üç boyutlu simülasyon |
| Python, Tkinter | Harita programı, kalibrasyon ve testler |
| Arduino C++ | ESP32 ve ESP8266 kart kodları |
| UDP, pySerial | Karttan bilgisayara kablosuz ve kablolu veri aktarımı |
| HC-SR04 | Sesle mesafe ölçümü |
| Kızılötesi sensör (KY-032 ya da 3 iğneli modül) | Engel algılama |
| MPU6050 | Jiroskop, aracın dönüşünü ölçer |

## Neredeyiz?

27 Aralık 2026 itibarıyla:

- Tarayıcı simülasyonu çalışıyor.
- Gazebo simülasyonu kendi bilgisayarımızda çalışıyor. 10 turun hepsinde araba engelin önünde durdu, harita hedefi tuttu.
- Python programı sanal araçla çalışıyor, gerçek sensör verisiyle denenmedi.
- Kart kodları derlendi ama karta yüklenip çalıştırılmadı.
- Donanım kısmına şimdilik ara verdik. Kod dört sensöre göre ayarlı: önde, sağda ve solda HC-SR04, önde bir de kızılötesi. Jiroskop da var. `python/ayarlar.ini` içindeki değerler tahmin, donanım kurulunca ölçülecek.

**Donanımı kurmak için: [baştan sona donanım planı](donanim/DONANIM_PLANI.md).** Malzemeden teste kadar adım adım anlatır, gerçek donanımda henüz denenmedi.

Yedek düzenler: [tek ses sensörüyle](donanim/KY032_REHBERI.md), [ESP-12 kartıyla](donanim/ESP12_REHBERI.md)
