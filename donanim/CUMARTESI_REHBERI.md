# Cumartesi rehberi: montaj, kalibrasyon, test

Yazılım hazır, ama gerçek donanımda hiç denenmedi. Bu yüzden adımları sırayla yapın ve bir adım çalışmadan sonrakine geçmeyin. Cumartesi normalde yalnızca `python/ayarlar.ini` içindeki sayılar değişir.

## Cumartesiden önce (evde, internet varken)

- [ ] **Laptop:** Python'u kurun, `1_benzetim.bat` ile harita ekranını görün ve sesi duyun. İkinci bir laptopa da kurun.
- [ ] **Arduino IDE:** Kurun. Dosya > Tercihler > "Ek kart yöneticisi adresleri" kutusuna şunu yazın:
  `https://espressif.github.io/arduino-esp32/package_esp32_index.json`
  Sonra Araçlar > Kart > Kart Yöneticisi içinde "esp32" arayıp **Espressif Systems** paketinin 3.x sürümünü kurun. İndirme büyüktür, cumartesiye bırakmayın.
- [ ] `sisli_yol.ino` dosyasını açın, kart olarak **ESP32 Dev Module** seçin, ✓ (Doğrula) düğmesine basın. Kart takılı olmadan derlenmelidir.
- [ ] Kablo yedeği için: `pip install pyserial`
- [ ] **Dirençleri sorun:** sensör başına bir 1 kΩ ve bir 2 kΩ (toplam 3 + 3). 2 kΩ yoksa toplam dokuz adet 1 kΩ yeter.
- [ ] Sensörleri sayın: 3 HC-SR04 var mı?
- [ ] Veri taşıyan bir USB kablosu bulun. Bazı kablolar yalnızca şarj eder.

## 1. Montaj

![Bağlantı şeması](baglanti_semasi.png)

| Parça | Uç | Nereye |
|---|---|---|
| Ön sensör | TRIG / ECHO | GPIO 25 / dirençlerden sonra GPIO 34 |
| Sağ sensör | TRIG / ECHO | GPIO 26 / dirençlerden sonra GPIO 35 |
| Sol sensör | TRIG / ECHO | GPIO 27 / dirençlerden sonra GPIO 32 |
| Üç sensör | VCC / GND | 5V (VIN) / GND |
| MPU6050 | VCC / GND | 3V3 / GND |
| MPU6050 | SDA / SCL | GPIO 21 / GPIO 22 |

**Neden direnç?** Sensörün ECHO ucu 5 volt verir, ESP32 girişi 3,3 volta dayanır. Dirençsiz bağlantı kartı bozabilir. ECHO → 1 kΩ → GPIO hattı kurulur, GPIO ucundan da 2 kΩ ile GND'ye inilir.

Yerleşim:
- Sensörler yere paralel ve tam karşıya baksın. Yan sensörler gidiş yönüne dik olsun.
- MPU6050 arabanın ortasında, **yere paralel** ve sıkıca yapışık olsun. Eğik kart açıyı yanlış ölçer.
- Kartları poşetle nemden koruyun, sensörlerin ağzı açık kalsın.

Güç vermeden önce kontrol edin:
- [ ] Üç ECHO hattının üçünde de iki direnç var.
- [ ] 5V ile GND birbirine değmiyor.
- [ ] MPU6050 3V3 pinine bağlı, 5V'a değil.

## 2. Bağlantı testi

1. ESP32'yi USB ile laptopa takın. `baglanti_testi.ino` dosyasını yükleyin. "Connecting..." yazısında takılırsa karttaki **BOOT** düğmesini basılı tutun.
2. Araçlar > Seri Port Ekranı'nı açın, hızı **115200** yapın.
3. Elinizi sırayla ön, sağ ve sol sensöre yaklaştırın. Yalnızca o sensörün sayısı değişmeli. Arabayı çevirince "donme" değişmeli.

| Gördüğünüz | Bakılacak yer |
|---|---|
| Bir sensör hep "yanki yok" | VCC gerçekten 5V'ta mı, TRIG ile ECHO ters mi |
| Yanlış sensör değişiyor | Kabloların yeri karışmış |
| JIROSKOP YOK | SDA ile SCL ters mi, 3V3 ve GND bağlı mı |

## 3. Ana kod ve kablosuz ağ

1. `sisli_yol.ino` dosyasını yükleyin, seri ekranı kapatın.
2. Arabayı düz yere koyup güç verin ve **3 saniye dokunmayın**. Mavi ışık sürekli yanınca jiroskop hazırdır (bazı kartlarda bu ışık yoktur).
3. Laptopu **SisliYol** ağına bağlayın. Şifre: `sisliyol26`. Windows "internet yok" der, bu normaldir. Diğer ağların "otomatik bağlan" seçeneğini kapatın, yoksa laptop onlara geri dönebilir.
4. `2_canli_harita.bat` dosyasını açın. "veri geliyor" yazmalı ve saniyede yaklaşık 16 paket görünmeli.

Kablosuz ağ çalışmazsa: USB kablosunu takıp `3_canli_harita_kablo.bat` dosyasını açın.

## 4. Kalibrasyon

Harita ekranını kapatıp `4_kalibrasyon.bat` dosyasını açın. Sonuçları `ayarlar.ini` dosyasına kendisi yazar.

1. **Cetvelle ölçüp elle yazın:** `genislik_cm`, `yan_sensor_uzakligi_cm`, `yan_sensor_ileri_cm`, `on_sensor_ileri_cm`.
2. **Seçim 2, mesafe:** Her sensör için kartonu 10, 20 ve 30 santimetreye koyun.
3. **Seçim 3, jiroskop:** Arabayı sola tam 90 derece çevirin.
4. **Seçim 4, hız:** Araba düz duvara doğru 5 kez gider, hız kendiliğinden hesaplanır. Olmazsa seçim 5 ile kronometre kullanın.

**En önemli ölçüm hızdır.** Benzetimde hız %3 yanlışken 30 turun hepsi "10 noktanın 8'i" hedefini tuttu. Hız %5 yanlışken turların üçte biri ile yarısı kaldı, %10 yanlışken hiçbiri tutmadı. Araba 25 cm/sn gidiyorsa %3 yalnızca 0,75 cm/sn demektir. Pil zayıfladıkça hız düşer, bu yüzden testten hemen önce yeniden ölçün. Hız turdan tura %5'ten fazla değişiyorsa arabayı iple sabit tempoda çekin.

## 5. Pist

![Önerilen pist](../pist/onerilen_pist.png)

Ölçüler öneridir, yazılım başka ölçülerle de çalışır. Üç kurala uyun:
- **Viraj geniş olsun** (orta çizgi yarıçapı en az 40). Dar virajda ön sensör karşı duvarı 30 santimetreden yakın görür ve engel yokken uyarı çalar.
- **İlk düz yol kısa olsun.** Hız hatası yol uzadıkça büyür ve virajdan sonraki duvarları kaydırır.
- Duvarlar düz ve sert karton olsun. Kumaş ve sünger sesi yutar.

## 6. Bir tur nasıl yapılır

1. Arabayı başlangıç çizgisinin ortasına, düz ileri bakacak şekilde koyun. **R** tuşuna basın.
2. Araba kalkarken **BOŞLUK** tuşuna basın. Program hareketi kendisi anlamaz, yarım saniyelik gecikme haritayı yaklaşık 12 santimetre kaydırır.
3. Araba durunca yine **BOŞLUK**.
4. **H** tuşu haritayı dosyaya yazar. Her tur ayrıca `python/kayitlar` klasörüne kaydolur.

Hızı sonradan düzelttiyseniz turu yeniden koşmadan bakabilirsiniz: `python harita.py --kayit kayitlar/DOSYA.csv --hiz 23`. Bu yalnızca hızı ayrıca ölçtüyseniz geçerlidir. Haritayı cetvele uydurmak için hız seçmek testi geçersiz kılar.

## 7. Testler

| Hedef | Nasıl | Başarı |
|---|---|---|
| Harita | 10 noktanın cetvel ölçüsünü `test/kontrol_noktalari.csv` dosyasına yazın. Turdan sonra H, ardından `test` klasöründe `python olcum_karsilastir.py` | 10 noktanın en az 8'i 5 cm içinde |
| Viraj | Virajdan hemen önce ve sonra **I** tuşu. Ekranda iki işaret arasındaki açı yazar. 10 tur | En az 9 turda doğru yön, hata en çok 15 derece |
| Uyarı | Araba dururken önüne 10 kez karton koyun, saniyede 30 kare video çekin | 10 uyarı, her biri en geç 0,5 saniye |
| Güvenli hız | Engeli 10, 20, 30 cm'ye koyun, ekrandaki değere bakın | Yaklaşık 0,20, 0,32 ve 0,42 m/sn |
| Sis | Örtü kapalı, nemlendirici 2 dakika. 5 tur | En az 4 tur kesintisiz, paket kaybı en çok %5 |

Uyarı testinde laptopun kendi hoparlörünü kullanın, Bluetooth hoparlör sesi geciktirir. Kamera görüntüsünü yan yana göstermek için Windows Kamera uygulamasını harita penceresinin yanına koyun. Programın içinde kamera yoktur.

Sonuç tablosuna yalnızca gerçek ölçümleri yazın. Benzetim sonuçları test sonucu sayılmaz.

## Bir şey çalışmazsa

| Sorun | Çözüm |
|---|---|
| Harita ters yöne dönüyor | `ayarlar.ini` içinde `yon` değerinin işaretini değiştirin |
| "VERİ YOK" | Laptop SisliYol ağında mı? Güvenlik duvarı izin sorarsa izin verin. Olmazsa kablo |
| Powerbank kendiliğinden kapanıyor | Uzun USB kablosuyla laptoptan besleyin |
| Yalnızca 2 sensör var | Ön ve sağ takın. `ayarlar.ini`: `sol_sensor_var = hayir`. `sisli_yol.ino`: `SENSOR_SAYISI = 2` |
| Harita bükülüyor | Arabayı durdurun, **K** tuşuna basın, 2 saniye oynatmayın |
| Virajda boş yere uyarı | Virajı genişletin. Olmazsa `esik_cm` değerini düşürün ve bunu jüriye söyleyin |
| Direnç bulunamadı | ECHO uçlarını doğrudan bağlamayın. Atölyeden isteyin |
| Zaman yetmiyor | Sıra: harita, sonra uyarı, sonra sis. En azından sissiz bir turun videosunu erken çekin |
