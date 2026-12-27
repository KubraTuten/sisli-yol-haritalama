# ESP-12 (ESP8266) kartıyla kurulum

ESP32 yerine ESP-12'li bir kart kullanılacaksa bu sayfa geçerlidir. Sensörler, breadboard delikleri ve Python programı aynı kalır. Yalnızca kart tarafındaki kablo uçları ve yüklenen kod değişir.

Bu kartta yeterli pin olmadığı için **en fazla bir HC-SR04** takılır. Dört sensörlü [donanım planı](DONANIM_PLANI.md) ESP32 ister. ESP-12 kullanırken `python/ayarlar.ini` içinde `sensor_sayisi = 1` yazın.

> Kod NodeMCU ve Wemos D1 mini için hatasız derlendi. **Gerçek kartta henüz denenmedi.**

## 1. Kart uygun mu?

Metal kapağın üstündeki "ESP8266MOD" yazısı yalnızca çipi gösterir. Kartın kendisine bakın:

| Kart | Uygun mu | HC-SR04 için 5V ucu |
|---|---|---|
| NodeMCU: USB girişi, 30 bacak, D0-D8 yazıları | Evet | **VU** yazan uç varsa VU, yoksa **VIN** |
| Wemos D1 mini: USB girişi, 16 bacak | Evet | **5V** |
| Çıplak modül: USB girişi yok, yalnızca küçük metal kapaklı parça | Hayır, ESP32 ile devam edin | Yok |

## 2. Bağlantı

USB çıkıkken takın. Soldaki uçlar kartın üstünde yazan yazılardır.

| Kart ucu | Breadboard | Ne için |
|---|---|---|
| 5V ucu (yukarıdaki tablo) | kırmızı hat | HC-SR04 VCC |
| GND | mavi hat | Bütün GND uçları |
| 3V3 | a5 | Jiroskop ve kızılötesi VCC |
| D2 | a9 | Jiroskop SDA |
| D1 | a11 | Jiroskop SCL |
| D7 | a13 | Kızılötesi OUT |
| D5 | a31 | HC-SR04 TRIG |
| D6 | a38 | HC-SR04 ECHO, dirençlerden sonra |

- Sensör tarafı donanım planındaki [güç hatları](DONANIM_PLANI.md#5-breadboard-ve-güç-hatları), jiroskop, kızılötesi ve **sağ** ses sensörü adımlarıyla aynıdır. İki direnç (1 kΩ: c33-c38, 2 kΩ: d38-d43) bu kartta da **şart**.
- D0, D3, D4 ve D8 boş kalsın. D3, D4 ve D8'e takılan parça kartın açılmasını engelleyebilir.
- Kızılötesi ve jiroskop 3V3'e bağlanır, 5V'a değil.

## 3. Arduino IDE'yi hazırlama (bir kez, internet gerekir)

1. **Dosya > Tercihler > Ek kart yöneticisi URL'leri** kutusuna şunu ekleyin:
   `https://arduino.esp8266.com/stable/package_esp8266com_index.json`
2. **Araçlar > Kart > Kart Yöneticisi**'nde `esp8266` arayın, "esp8266 by ESP8266 Community" paketini kurun.
3. **Araçlar > Kart > esp8266** altından seçin:
   - NodeMCU için **NodeMCU 1.0 (ESP-12E Module)**
   - Wemos için **LOLIN(WEMOS) D1 R2 & mini**
4. Kartı USB ile takın, **Araçlar > Port** altından yeni çıkan COM numarasını seçin.

## 4. Yükleme

1. `gomulu-yazilim/baglanti_testi_esp12` kodunu yükleyin. Seri Port Ekranı'nı 115200 hızında açın. İlk satırdaki anlamsız harfler normaldir.
2. Üç şeyi görün: el yaklaşınca `ENGEL VAR`, HC-SR04'e el yaklaşınca `SAG` sayısı küçülüyor, jiroskop dönünce `donme` değişiyor.
3. Seri Port Ekranı'nı kapatın, `gomulu-yazilim/sisli_yol_esp12` kodunu yükleyin. 3 saniye dokunmayın. Mavi ışık sürekli yanınca hazırdır.
4. Laptopu `SisliYol` ağına bağlayın (şifre `sisliyol26`), `python/2_canli_harita.bat` dosyasını açın.

Kod yüklendikten sonra veri kablosu gerekmez: kart powerbank'ten beslenir, veriler kablosuz gelir. Gerisi [tek ses sensörlü rehberdeki](KY032_REHBERI.md) gibidir.

## 5. Port görünmüyorsa

1. Başka bir USB kablosu deneyin. Bazı kablolar yalnızca şarj eder: kartın ışığı yanar ama port çıkmaz. Telefonu bilgisayara bağlayınca dosyalarını gösteren kablo veri kablosudur.
2. Laptopun başka bir USB girişine doğrudan takın, çoklayıcı kullanmayın.
3. Aygıt Yöneticisi'nde sarı ünlemli bir aygıt varsa sürücü eksiktir. Kartın USB girişi yanındaki küçük çipte CH340 yazıyorsa CH340, CP2102 yazıyorsa CP210x sürücüsünü kurun.
4. Port var ama yükleme `Connecting...` yazısında kalıyorsa FLASH düğmesini basılı tutup yeniden yükleyin.
