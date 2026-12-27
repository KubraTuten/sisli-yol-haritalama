# Tek ses sensörlü yedek düzen: iki tur, elle itme

> **Asıl plan dört sensörlüdür: [donanım planı](DONANIM_PLANI.md).** Bu sayfa yalnızca elinizde tek HC-SR04 varsa geçerlidir. Önce iki `.ino` dosyasında `SENSOR_SAYISI = 1`, `python/ayarlar.ini` içinde `sensor_sayisi = 1` yazın.

Montajdan birleşik haritaya kadar tek akış. Bir adım çalışmadan sonrakine geçmeyin.

- **KY-032** hep öndedir. Yalnızca "engel var" ya da "engel algılanmadı" der, mesafe ölçmez. Sesli uyarıyı verir.
- **HC-SR04** 1. turda sağda, 2. turda soldadır. Duvar mesafesini ölçer. İki tur sonra tek haritada birleşir.
- **MPU6050** dönüş açısını ölçer. Araba kendi gitmez, arkadan sabitlenmiş çubukla itilir.

## 1. Bağlantı

![İki sensörlü bağlantı şeması](baglanti_semasi_tek_sensor.png)

Kabloları güç kapalıyken takın.

| Parça | Uç | Nereye |
|---|---|---|
| HC-SR04 | VCC / GND | 5V (VIN) / GND |
| HC-SR04 | TRIG | GPIO 26 |
| HC-SR04 | ECHO | 1 kΩ dirençten sonra GPIO 35; GPIO 35'ten de 2 kΩ ile GND'ye |
| KY-032 | + | **3V3** (5V'a değil: çıkışı ESP32'ye zarar verebilir) |
| KY-032 | GND | GND |
| KY-032 | OUT (bazı kartlarda S) | GPIO 33, direnç gerekmez |
| KY-032 | EN | Boş, karttaki küçük atlama parçası takılı |
| MPU6050 | VCC / GND | 3V3 / GND |
| MPU6050 | SDA / SCL | GPIO 21 / GPIO 22 |

Breadboard'da 5V ve 3V3 için **ayrı** sıralar kullanın. HC-SR04'ün kablosu iki yana da yetecek kadar uzun olsun.

Güç vermeden önce:
- [ ] ECHO hattında iki direnç de var.
- [ ] KY-032 ve MPU6050 3V3'e bağlı, 5V'a değil.
- [ ] 5V, 3V3 ve GND birbirine değmiyor.

## 2. Araba

1. Powerbank altta ve ortada, üstünde breadboard ve ESP32. Hepsini bantlayın.
2. MPU6050 arabanın ortasında, yere paralel ve sıkıca yapışık.
3. KY-032 önde, tam karşıya bakıyor.
4. HC-SR04 için sağ ve sol yana birer yer hazırlayın. İki yer de orta çizgiden **aynı uzaklıkta** ve **aynı ileride** olsun, kalemle işaretleyin. Sensör yana dik baksın, yerden 5-10 cm yüksekte dursun.
5. Çubuğu (yaklaşık 60 cm) arabanın **arkasına**, 45 derece yukarı bakacak şekilde iki noktadan sabitleyin. Önden iple çekmeyin: ip ve el KY-032'nin önünde kalır, araba virajda savrulur.
6. Kablolar ve çubuk sensörlerin önünden geçmesin.

## 3. Pist

![Önerilen pist](../pist/onerilen_pist.png)

Duvar aralığı 40, ilk düz yol 50, viraj yarıçapı 50, ikinci düz yol 90 cm. Zemine başlangıç çizgisini, orta çizgiyi, 25 cm'de bir işaretleri ve başlangıçtan 193 cm sonraki **durma çizgisini** çizin.

## 4. Bağlantı testi

`baglanti_testi.ino` dosyasını yükleyin, Seri Port Ekranı'nı 115200 hızında açın.
- Elinizi KY-032'ye yaklaştırınca `ENGEL VAR`, çekince `yol acik` yazmalı.
- Elinizi HC-SR04'e yaklaştırınca `SAG` sayısı küçülmeli.
- Arabayı çevirince `donme` değişmeli.

**KY-032 ayarı:** Engel kartonunu 15-20 cm öne koyun. Karttaki vidaları yavaşça çevirin; bu uzaklıkta `ENGEL VAR`, karton kalkınca `yol acik` yazsın. Sonra arabayı virajda gezdirin. Karşı duvar uyarı veriyorsa mesafeyi vidayla kısaltın.

## 5. Ana kod ve ekran

1. `sisli_yol.ino` dosyasını yükleyin. Güç verdikten sonra arabaya 3 saniye dokunmayın.
2. Laptopu `SisliYol` ağına bağlayın (şifre `sisliyol26`), `2_canli_harita.bat` dosyasını açın. "veri geliyor" yazmalı.

## 6. Kalibrasyon

1. `ayarlar.ini` içine cetvelle ölçüp yazın: `genislik_cm`, `yan_sensor_uzakligi_cm`, `yan_sensor_ileri_cm`.
2. Harita ekranını kapatıp `4_kalibrasyon.bat` dosyasını açın.
3. Seçim 2: HC-SR04'ü cetvelle karşılaştırın (10, 20, 30 cm).
4. Seçim 3: arabayı sola tam 90 derece çevirin.
5. Hız için ölçüm şart değil. Her turun hızı 8. bölümde yol ve süreden bulunur.

## 7. İki tur

Metronom dakikada 60 vuruş, her vuruşta bir 25 cm işareti. Önce birkaç kez prova yapın.

1. **1. tur, sensör sağda:** Ekranda "HC-SR04 SAĞDA" yazmalı. Arabanın ortasını başlangıç çizgisine koyun, düz ileri baksın. **R** tuşuna basın.
2. Araba kalkarken **BOŞLUK**, ortası durma çizgisine gelince durun ve yine **BOŞLUK**.
3. **Sensörü sola takın**, kablosunu değiştirmeyin. **O** tuşuna bir kez basın: "HC-SR04 SOLDA" yazmalı.
4. **2. tur:** Arabayı **aynı çizgiye, aynı yöne** koyun, **R**. Kalkarken ve dururken **BOŞLUK**.

Tur sırasında bir duvarın yanında "(hesaplanan)" yazar. O turda ölçülmeyen duvar odur.

## 8. Birleştirme

1. Harita ekranını kapatıp `5_iki_turu_birlestir.bat` dosyasını açın.
2. En yeni turlar için Enter'a basın. Tur bozuksa listeden başka numara seçin.
3. Gidilen yolu yazın (durma çizgisi 193 cm ise 193).
4. Birleşik harita açılır ve `sonuclar` klasörüne kendiliğinden yazılır. Bu haritada iki duvar da ölçülmüştür.
5. 10 nokta testi: cetvel ölçülerini `test/kontrol_noktalari.csv` dosyasına yazın, `test` klasöründe `python olcum_karsilastir.py` çalıştırın.

## 9. Diğer testler

| Hedef | Nasıl |
|---|---|
| Uyarı | Araba dururken önüne 10 kez karton koyun, her uyarı en geç 0,5 saniyede gelsin |
| Viraj | Virajdan hemen önce ve sonra **I** tuşu, iki işaret arasındaki açıya bakın |
| Güvenli hız | Araba dururken HC-SR04'ü öne takın, "HC-SR04 ÖNDE" yazana kadar **O** tuşuna basın. Engeli 10, 20, 30 cm'ye koyun |

## Sis ve jüri

KY-032 ışıkla çalışır. Yoğun sis ışığı geri yansıtabilir ya da zayıflatabilir; sensör boş yere uyarabilir ya da engeli kaçırabilir. Göstermeden önce siste deneyin. Güneş ışığı da yanıltabilir.

Jüriye: "Tek mesafe sensörümüz olduğu için pisti iki kez geçiyoruz: birinde sağ, birinde sol duvarı ölçüyoruz, program ikisini birleştiriyor. Araba elle itiliyor, hız gidilen yol ve süreden hesaplanıyor. Öndeki engeli kızılötesi sensör algılıyor."

## Bir şey çalışmazsa

| Sorun | Bakılacak yer |
|---|---|
| Hep `yol acik` | + ucu 3V3'te mi, atlama parçası takılı mı, vidalar |
| Hep `ENGEL VAR` | Sensör yere ya da arabaya bakıyor olabilir, mesafeyi vidayla kısaltın |
| `SAG: yanki yok` | VCC 5V'ta mı, TRIG ile ECHO ters mi, dirençler doğru sırada mı |
| BOŞLUK turu başlatmıyor | Sensörün yeri değişti, önce **R** tuşuna basın |
| Birleştirme "tur bulunamadı" diyor | O tuşuyla yer seçilmeden tur atılmış. O turu yeniden atın |
| Birleşik haritada duvarlar kaymış | Araba iki turda aynı çizgiden ve aynı yönde başlamamış olabilir |
| "VERİ YOK" | Laptop SisliYol ağında mı? Olmazsa USB kablosu ve `3_canli_harita_kablo.bat` |
| HC-SR04 bozuldu | İki `.ino` dosyasında `SENSOR_SAYISI = 0`, `ayarlar.ini` içinde `sensor_sayisi = 0`. Yalnızca uyarı ve arabanın yolu kalır |
