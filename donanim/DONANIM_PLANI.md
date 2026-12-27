# Donanım planı: sıfırdan çalışan arabaya

Daha önce donanımla uğraşmamış biri için yazıldı. 1. adımdan başlayın, sırayla gidin. **Bir adımın sonundaki "Görmeniz gereken" olmadan sonrakine geçmeyin.**

> **Bu plan gerçek donanımda henüz denenmedi.** Kod derlendi ve sanal arabayla çalıştı. Bağlantılar kodla karşılaştırıldı. Kartta ilk çalıştıran siz olacaksınız, bu yüzden her parça tek tek takılıp deneniyor.

## Ne yapıyoruz?

Arabada dört sensör ve bir jiroskop var. ESP32 kartı hepsini okur, ölçümleri kablosuz olarak laptopa yollar. Laptop haritayı çizer.

| Parça | Nerede | Neden var |
|---|---|---|
| HC-SR04 (ses sensörü) | Önde | Öndeki engelin kaç cm uzakta olduğunu ölçer. Uyarı ve güvenli hız bundan çıkar. |
| HC-SR04 | Sağda | Sağ duvarı ölçer, haritanın sağ çizgisini verir. |
| HC-SR04 | Solda | Sol duvarı ölçer, haritanın sol çizgisini verir. |
| Kızılötesi sensör | Önde | Yalnızca "engel var / yok" der. Ses sensörü engeli kaçırırsa ikinci uyarıdır. |
| MPU6050 (jiroskop) | Arabanın üstünde, düz | Arabanın kaç derece döndüğünü bulur. Viraj bununla çizilir. |
| ESP32 | Breadboard'un yanında | Hepsini okuyan ve laptopa yollayan küçük bilgisayar. |

İki duvar aynı anda ölçüldüğü için harita **tek turda** çıkar. Araba kendi gitmez, arkasındaki çubukla itilir.

Adımlar: [1 Malzeme](#1-malzemeyi-alın-ve-tanıyın) · [2 Laptop](#2-laptopu-hazırlayın) · [3 Kart denemesi](#3-kartı-tek-başına-deneyin) · [4 Lehim](#4-lehim) · [5 Breadboard](#5-breadboard-ve-güç-hatları) · [6 Sensörler](#6-sensörleri-tek-tek-takın) · [7 Son kontrol](#7-son-kontrol) · [8 Ana kod](#8-ana-kod-ve-harita-ekranı) · [9 Araba ve pist](#9-araba-ve-pist) · [10 Kalibrasyon](#10-kalibrasyon) · [11 Tur](#11-tur-atma) · [12 Sis](#12-sis) · [13 Testler](#13-testler) · [Sorun giderme](#bir-şey-çalışmazsa)

## Kartı yakmamak için 6 kural

1. Kablo takarken ve sökerken **USB ve powerbank takılı olmasın**.
2. **3V3 ile 5V (VIN) farklıdır.** Kızılötesi sensör ve jiroskop yalnızca 3V3'e bağlanır.
3. **ECHO ucu ESP32'ye dirençsiz bağlanmaz.** ECHO 5 volt verir, ESP32 girişi 3,3 volta dayanır.
4. İğnenin sırasına değil, kartın üstündeki **yazıya** bakın. Sıra karttan karta değişir.
5. Kartı metal masaya koymayın, altındaki iğneler birbirine değer.
6. Isınma, koku ya da laptopta USB uyarısı olursa **önce USB'yi çekin**, sonra düşünün.

---

## 1. Malzemeyi alın ve tanıyın

### Alınacaklar

**Elektronik**

| Parça | Adet | Alırken dikkat |
|---|---|---|
| ESP32 geliştirme kartı | 1 | "ESP32 DevKit V1", 30 iğneli, **iğneleri lehimli**. ESP32-S2, S3 ve C3 **olmaz**, bu kodun pinleri onlarda farklıdır. |
| HC-SR04 | 3 | 4 iğneli: VCC, TRIG, ECHO, GND |
| Kızılötesi engel sensörü | 1 | 3 iğneli: VCC, GND, OUT. KY-032 de olur. |
| MPU6050 kartı (GY-521) | 1 | **İğneleri lehimli** |
| 1 kΩ direnç | 3 | Fazladan 3 tane daha alın |
| 2 kΩ direnç | 3 | Bulamazsanız her biri yerine 2 tane 1 kΩ uç uca bağlanır |
| Breadboard, 830 delikli | 1 | 63 sıralı büyük boy. 400 delikli olanda sıralar yetmez. |
| Erkek-dişi jumper kablo, 20-30 cm | 40 | 31 tanesi kullanılacak |
| Erkek-erkek jumper kablo | 10 | 5 tanesi kullanılacak |
| USB kablosu, **veri aktaran** | 1 | Ucu karta uymalı (micro USB ya da USB-C) |
| Powerbank, küçük ve hafif | 1 | |
| Multimetre | 1 | Şart değil ama en ucuz model bile hatayı kart yanmadan gösterir |

İğneleri lehimsiz kart alırsanız havya, lehim teli ve [4. adım](#4-lehim) da gerekir.

**Araba:** üstü düz oyuncak araba (20-25 cm uzun, en az 10-12 cm geniş, tekerleri serbest dönen; kurmalı olmaz), 60 cm sert çubuk, çift taraflı köpük bant, plastik kelepçe, kartları nemden koruyacak ince poşet.

**Pist:** zemin için yaklaşık 160 × 140 cm düz karton, duvarlar için 15 cm yüksekliğinde toplam yaklaşık 5 metre karton şerit, engel için 30 × 15 cm karton, makas, cetvel, şerit metre, açıölçer, koli bandı, kalem.

**Gösterim:** hoparlörlü laptop, kameralı telefon ve onu sabit tutacak ayak, metronom uygulaması. Sis malzemesi [12. adımda](#12-sis).

### Parçaları tanıyın

Sepetteki ada değil, elinizdeki parçaya bakın. Birbirine en çok karışanlar:

| Gördüğünüz | Bu ne? | Kullanılır mı |
|---|---|---|
| Yan yana iki büyük yuvarlak metal "göz", 4 iğne, üstünde HC-SR04 yazısı | Ses sensörü | **Evet**, 3 tane |
| Önünde biri saydam, biri koyu iki küçük ampul, 3 iğne (VCC, GND, OUT) | Kızılötesi engel sensörü | **Evet** |
| Tek bir küçük yuvarlak metal kutu, ucu delikli ya da keçeli | Mikrofon modülü | Hayır, HC-SR04 değildir |
| Yalnızca bir koyu ampul | Alev sensörü olabilir | Hayır |
| Küçük kart, 8 iğne: VCC, GND, SCL, SDA, XDA, XCL, AD0, INT | MPU6050 | **Evet** |
| Metal kapaklı, USB girişli, iki yanında 15'er iğne | ESP32 | **Evet** |
| Metal kapakta "ESP8266MOD" yazıyor | ESP-12 kartı | Bu plan için hayır, [nedeni burada](#esp-12-kartı-neden-olmuyor) |

**Direnç renkleri.** Dirençlerin üstünde çoğunlukla 4 ya da 5 renk çizgi olur:

| Direnç | 4 çizgili | 5 çizgili |
|---|---|---|
| 1 kΩ | kahverengi, siyah, **kırmızı**, altın | kahverengi, siyah, siyah, **kahverengi**, kahverengi |
| 2 kΩ | **kırmızı**, siyah, kırmızı, altın | **kırmızı**, siyah, siyah, kahverengi, kahverengi |

Renkten emin değilseniz multimetreyi Ω konumuna alıp ölçün: yaklaşık 1000 ya da 2000 okumalısınız.

✅ **Görmeniz gereken:** Listedeki her parça masada ve tablodaki tarife uyuyor.  
❌ **Uymuyorsa:** O parçayı kullanmayın, üstündeki yazıyla internette aratın.

---

## 2. Laptopu hazırlayın

Neden önce bu? İndirmeler büyüktür ve internet ister. Bunları montaj gününe bırakmayın.

1. **Projeyi indirin.** GitHub sayfasında yeşil **Code** düğmesi > **Download ZIP**. Zip'i masaüstüne çıkarın.
2. **Python'u kurun:** [python.org/downloads](https://www.python.org/downloads/). Kurulumda **"Add python.exe to PATH"** kutusunu işaretleyin.
3. `python/1_benzetim.bat` dosyasına çift tıklayın.  
   ✅ Sanal araba pisti dolaşır, sonunda bip sesi gelir.  
   ❌ "Python bulunamadı" diyorsa Python'u kutuyu işaretleyerek yeniden kurun.
4. Komut satırına `pip install pyserial` yazın. Kablosuz ağ çalışmazsa kabloyla devam etmek için gerekir.
5. **Arduino IDE'yi kurun:** [arduino.cc/en/software](https://www.arduino.cc/en/software). Karta kod yükleyen program budur.
6. Arduino IDE'de **Dosya > Tercihler > Ek kart yöneticisi URL'leri** kutusuna şunu yapıştırın, Tamam deyin:
   `https://espressif.github.io/arduino-esp32/package_esp32_index.json`
7. **Araçlar > Kart > Kart Yöneticisi**'nde `esp32` arayın. **"esp32 by Espressif Systems"** paketinde sürüm olarak **3.3.13** seçip kurun. (Kod 4.0.0 ile de derlendi, ama 3.3.13 daha oturmuş sürümdür.)
8. `gomulu-yazilim/baglanti_testi/baglanti_testi.ino` dosyasını açın. **Araçlar > Kart > esp32 > ESP32 Dev Module** seçin. Sol üstteki **✓ (Doğrula)** düğmesine basın.

✅ **Görmeniz gereken:** Altta "Derleme tamamlandı" ya da benzeri bir yazı, kırmızı hata yok. Kart takılı olmasa da derlenir.  
❌ **Görmüyorsanız:** Kart olarak ESP32 Dev Module seçili mi, 7. maddedeki paket kuruldu mu, bakın.

---

## 3. Kartı tek başına deneyin

**Hiçbir şey bağlamadan** yapılır. Neden? Kart, kablo ya da sürücü sorunluysa bunu 31 kablo taktıktan sonra değil, şimdi öğrenirsiniz. Lehimsiz kart da bu adımda denenebilir.

### 3.1 USB kablosu veri aktarıyor mu?

Bazı kablolar yalnızca şarj eder: kartın ışığı yanar ama laptop kartı görmez. Kartın girişi telefonunuzla aynıysa kabloyla telefonu laptopa bağlayın. Telefonda "dosya aktarımı" seçeneği çıkıyor ve laptop dosyaları görüyorsa kablo veri kablosudur. Çalıştığını gördüğünüz kabloya bant yapıştırıp işaretleyin.

### 3.2 Laptop kartı görüyor mu?

1. Kartı laptopa **doğrudan** takın, USB çoklayıcı kullanmayın. Kartın ışığı yanmalı.
2. Windows'ta Başlat'a sağ tıklayın > **Aygıt Yöneticisi** > **Bağlantı Noktaları (COM ve LPT)**.

✅ **Görmeniz gereken:** Kartı takınca çıkan, çekince kaybolan bir satır. Örneğin `USB-SERIAL CH340 (COM5)` ya da `Silicon Labs CP210x (COM5)`. COM numarasını not edin.

❌ **Görmüyorsanız sırayla:**

| Ne görüyorsunuz | Ne yapılır |
|---|---|
| Işık yanmıyor | Başka kablo ve başka USB girişi deneyin |
| Işık yanıyor, listede hiçbir değişiklik yok | Büyük olasılıkla şarj kablosu. Başka kablo deneyin |
| Sarı ünlemli aygıt var | Sürücü eksik. USB girişinin yanındaki küçük çipin yazısını okuyun, aşağıdan kurun |
| Üç farklı kabloda da olmuyor | Başka laptop deneyin. Orada da olmazsa kart arızalı olabilir |

- Çipte **CH340** yazıyorsa: [WCH sürücü sayfası](https://www.wch-ic.com/downloads/CH341SER_ZIP.html)
- Çipte **CP2102** ya da CP210x yazıyorsa: [Silicon Labs sürücü sayfası](https://www.silabs.com/developers/usb-to-uart-bridge-vcp-drivers)

Kurduktan sonra kartı çekip yeniden takın.

### 3.3 Kod yükleniyor mu?

1. Arduino IDE'de `baglanti_testi.ino` açıkken **Araçlar > Port** altından COM numaranızı seçin.
2. **→ (Yükle)** düğmesine basın. Altta `Connecting...` yazısında takılırsa karttaki **BOOT** düğmesini basılı tutun, yüzdeler başlayınca bırakın.
3. Yükleme bitince **Araçlar > Seri Port Ekranı**'nı açın, sağ alttan (ya da sağ üstten) hızı **115200** yapın. Karttaki **EN** düğmesine bir kez basın.

✅ **Görmeniz gereken:** `Baglanti testi basladi`, ardından art arda gelen ve sonunda **`JIROSKOP YOK`** yazan satırlar. Şu an doğrusu budur, çünkü jiroskop takılı değil. Diğer sensörlerin sayıları anlamsızdır, bakmayın.  
❌ Anlamsız harfler geliyorsa hız 115200 değildir.

### 3.4 Kablosuz ağ çalışıyor mu?

1. Seri Port Ekranı'nı kapatın. `gomulu-yazilim/sisli_yol/sisli_yol.ino` dosyasını açıp yükleyin.
2. Laptopun kablosuz ağ listesinde **SisliYol** ağını arayın.

✅ **Görmeniz gereken:** SisliYol ağı listede. Kart, kablo, sürücü ve yükleme sağlam demektir.  
❌ Yoksa karttaki EN düğmesine basın, 10 saniye bekleyin.

Sonra `baglanti_testi.ino` dosyasını **yeniden yükleyin**, 6. adımda o kullanılacak. USB'yi çekin.

---

## 4. Lehim

ESP32 ve MPU6050'nin siyah plastikli iğneleri kartta sallanmıyorsa ve diplerinde parlak metal varsa kart lehimlidir, **bu adımı atlayın.** İğneler deliklerde gevşekse lehim şarttır: lehimsiz iğne bazen değer bazen değmez, saatlerce hata aratır.

Hiç lehim yapmadıysanız atölyeden bilen birinden isteyin ya da lehimli kart alın.

1. USB takılı olmasın. Havalandırılan bir yerde çalışın. Havya ucu 300 derecenin üstündedir, yalnızca sapından tutun.
2. İğne şeritlerinin **uzun** ucunu breadboard'a batırın, kartı kısa uçların üstüne oturtun. Böylece iğneler dik durur.
3. Havyayı ayarlıysa 320-350 dereceye getirin. Ucu hem iğneye hem karttaki yuvarlak metale değdirin, 2 saniye bekleyin.
4. Lehim telini havyaya değil, **iğnenin dibine** değdirin. Erimiş lehim iğnenin çevresine yayılınca önce teli, sonra havyayı çekin.
5. Önce iki uçtaki iğneleri yapın, kart düz mü bakın, sonra kalanları yapın. Bitince ellerinizi yıkayın.

✅ **Görmeniz gereken:** Her iğnenin dibinde küçük, parlak bir koni. Yan yana iki iğnenin lehimi birbirine değmiyor.  
❌ Mat bir top gibi duruyorsa yeniden ısıtın. İki iğne birleştiyse havyayı aralarından geçirip fazlayı alın.

Lehimden sonra ESP32 için [3.3](#33-kod-yükleniyor-mu)'ü bir kez daha yapın.

---

## 5. Breadboard ve güç hatları

### Breadboard nasıl çalışır?

Breadboard, lehim yapmadan kabloları birleştiren delikli tahtadır.

- Aynı sıradaki **a, b, c, d, e** delikleri içeriden birbirine bağlıdır. `a5` ile `c5` aynı yerdir. Farklı sıralar (5 ile 6) bağlı değildir.
- Kenardaki **kırmızı (+)** ve **mavi (−)** çizgili sütunlar boydan boya bağlıdır. Bunlara "hat" diyoruz: kırmızı hat 5 volt, mavi hat GND.
- Bazı büyük breadboard'larda bu hatlar **ortada kesiktir**. Bu yüzden iki köprü kablosu takıyoruz. Kesik değilse köprünün zararı olmaz.
- Hatların delikleri sıra numaralarıyla tam hizalı olmayabilir. Hatta hangi deliğe taktığınız fark etmez, **yalnızca doğru renkte ve kesiğin doğru yanında** olsun.

**ESP32 breadboard'a takılmaz, yanında durur.** Kart geniştir, takınca kabloya yer kalmaz. Erkek-dişi kablonun dişi ucu ESP32'nin iğnesine, iğneli ucu deliğe girer.

### Güç kablolarını takın

USB takılı **değilken**:

![Güç kabloları](resimler/1_guc.png)

| Kablo | Nereden | Nereye |
|---|---|---|
| Erkek-dişi | ESP32 **VIN** (bazı kartlarda 5V) | kırmızı hat |
| Erkek-dişi | ESP32 **GND** | mavi hat |
| Erkek-dişi | ESP32 **3V3** | a5 |
| Erkek-erkek | kırmızı hat, 28 | kırmızı hat, 34 |
| Erkek-erkek | mavi hat, 30 | mavi hat, 34 |

**USB'yi takmadan önce bakın:** Kırmızı hattan mavi hatta giden kablo yok. 3V3 kırmızı hatta değil.

Şimdi USB'yi takın.

✅ **Görmeniz gereken:** Kartın ışığı yanıyor, hiçbir şey ısınmıyor. Multimetre varsa DC volt konumunda, siyah uç mavi hatta: kırmızı hat yaklaşık **4,5-5,2 V**, 5. sıra yaklaşık **3,3 V**. Kırmızı hattın **alt yarısı** da (40. sıra civarı) aynı değeri göstermeli.  
❌ **Işık yanmıyorsa:** USB'yi hemen çekin, 5V ile GND birbirine değiyor olabilir. Kabloları resimle karşılaştırın.  
❌ **Alt yarıda voltaj yoksa:** Köprüler kesiğin iki yanında değil, yerlerini kontrol edin.

USB'yi çekin.

---

## 6. Sensörleri tek tek takın

Her sensörde aynı üç iş yapılır: **USB'yi çek ve kabloları tak → resimle karşılaştır → USB'yi tak ve Seri Port Ekranı'na bak.** Neden tek tek? Bir şey bozulursa son taktığınızdan kaynaklandığını bilirsiniz.

Kartta `baglanti_testi` kodu yüklü olmalı. Henüz takmadığınız sensörlerin satırı anlamsızdır, yalnızca **şu an taktığınıza** bakın.

Bütün bağlantı tek şemada:

![Bağlantı şeması](baglanti_semasi.png)

### 6.1 Jiroskop (MPU6050)

![Jiroskop](resimler/2_jiroskop.png)

| MPU6050 ucu | Breadboard | ESP32'den aynı sıraya |
|---|---|---|
| VCC | b5 | (3V3 zaten a5'te) |
| GND | mavi hat | |
| SDA | b9 | **D21** → a9 |
| SCL | b11 | **D22** → a11 |

XDA, XCL, AD0 ve INT boş kalır. SDA ile XDA'yı karıştırmayın.

✅ **Görmeniz gereken:** `JIROSKOP YOK` gider, yerine `donme:` ve bir sayı gelir. Kart dururken sayı sıfıra yakındır, kartı masada çevirince büyür.  
❌ **Hâlâ JIROSKOP YOK:** SDA ile SCL ters olabilir, VCC 5. sırada olmayabilir ya da iğneler lehimsizdir.

### 6.2 Kızılötesi sensör

![Kızılötesi](resimler/3_kizilotesi.png)

| Sensör ucu | Breadboard | ESP32'den aynı sıraya |
|---|---|---|
| VCC (KY-032'de +) | c5 | |
| GND | mavi hat | |
| OUT (bazılarında S) | b13 | **D33** → a13 |

VCC **kırmızı hatta takılmaz**: 5 voltla beslenirse OUT ucu ESP32'ye 5 volt verebilir. KY-032 kullanıyorsanız EN ucu boş kalır, üstündeki küçük atlama parçası takılı durur.

✅ **Görmeniz gereken:** Elinizi sensörün önüne yaklaştırınca `ENGEL VAR`, çekince `yol acik`.  
❌ **Hep `yol acik`:** Kartın üstündeki vidayı tornavidayla yavaşça çevirin.  
❌ **Hep `ENGEL VAR`:** Vidayı ters yöne çevirin. Sensör masaya bakıyor da olabilir, boşluğa tutun.  
❌ **Tam tersini yazıyorsa** (el yokken ENGEL VAR): Sizin modülünüz ters çalışan türdendir. `baglanti_testi.ino` ve `sisli_yol.ino` içinde `digitalRead(KIZILOTESI_PINI) == LOW` yazan yerde `LOW` yerine `HIGH` yazıp yeniden yükleyin.

### 6.3 Ön ses sensörü

Üç ses sensörü de aynı biçimde takılır. Her birinde fazladan **iki direnç** vardır.

**Neden direnç?** ECHO ucu 5 volt verir. 1 kΩ ve 2 kΩ direnç bu voltajı bölüp yaklaşık 3,3 volta indirir. Buna gerilim bölücü denir. Dirençlerin yönü fark etmez ama **yerleri fark eder.**

![Ön sensör](resimler/4_on.png)

1. 1 kΩ direnci **c18** ile **c23** arasına takın.
2. 2 kΩ direnci **d23** ile **d28** arasına takın.
3. Erkek-erkek kabloyu **a28** ile mavi hat arasına takın.
4. Multimetre varsa (USB takılı değilken, Ω konumu): 18. sıra ile 23. sıra arası yaklaşık **1000**, 23. sıra ile mavi hat arası yaklaşık **2000** okumalı.
5. Sonra kabloları takın:

| Sensör ucu | Breadboard | ESP32'den |
|---|---|---|
| VCC | kırmızı hat | |
| GND | mavi hat | |
| TRIG | b16 | **D25** → a16 |
| ECHO | a18 | **D34** → **a23** (aynı sıra değil, dirençten sonra) |

✅ **Görmeniz gereken:** Sensörün 20 cm önüne düz bir karton tutunca `ON:` yaklaşık 20 cm yazar, yaklaştırınca küçülür.  
❌ **`ON: yanki yok`:** VCC kırmızı hatta mı, TRIG ile ECHO ters mi, ESP32'nin D34 kablosu a23'te mi, a28 mavi hatta gidiyor mu, bakın.

### 6.4 Sağ ses sensörü

Ön sensörün aynısı, **15 sıra aşağıda**.

![Sağ sensör](resimler/5_sag.png)

| Ne | Nereye | ESP32'den |
|---|---|---|
| 1 kΩ direnç | c33 – c38 | |
| 2 kΩ direnç | d38 – d43 | |
| Erkek-erkek kablo | a43 – mavi hat | |
| VCC / GND | kırmızı hat / mavi hat | |
| TRIG | b31 | **D26** → a31 |
| ECHO | a33 | **D35** → a38 |

✅ Bu sensörün önüne el koyunca yalnızca **`SAG:`** sayısı değişir.  
❌ Başka bir sayı değişiyorsa ESP32 kabloları karışmıştır.

### 6.5 Sol ses sensörü

Bir 15 sıra daha aşağıda.

![Sol sensör](resimler/6_sol.png)

| Ne | Nereye | ESP32'den |
|---|---|---|
| 1 kΩ direnç | c48 – c53 | |
| 2 kΩ direnç | d53 – d58 | |
| Erkek-erkek kablo | a58 – mavi hat | |
| VCC / GND | kırmızı hat / mavi hat | |
| TRIG | b46 | **D27** → a46 |
| ECHO | a48 | **D32** → a53 |

✅ Bu sensörün önüne el koyunca yalnızca **`SOL:`** sayısı değişir.

---

## 7. Son kontrol

USB'yi çekin. Biri listeyi okusun, biri parmağıyla göstersin.

![Delik kontrolü](resimler/7_kontrol.png)

- [ ] Kırmızı hatta yalnızca ESP32 VIN, üç HC-SR04 VCC ve köprü var.
- [ ] Kızılötesi ve MPU6050'nin VCC uçları 5. sırada.
- [ ] Dört sensörün ve jiroskopun GND ucu mavi hatta.
- [ ] Üç ECHO'nun üçü de önce 1 kΩ dirence giriyor (18, 33, 48. sıra).
- [ ] ESP32'nin D34, D35 ve D32 kabloları dirençten sonra (23, 38, 53. sıra).
- [ ] Dirençlerin çıplak telleri birbirine değmiyor.
- [ ] Hafifçe çekince çıkan kablo yok.

Bütün kablolar, kodla karşılaştırılmış hali:

| Sensör | Uç | ESP32 pini | Kodda |
|---|---|---|---|
| Ön HC-SR04 | TRIG / ECHO | 25 / 34 | `TETIK_PINI[0]`, `YANKI_PINI[0]` |
| Sağ HC-SR04 | TRIG / ECHO | 26 / 35 | `TETIK_PINI[1]`, `YANKI_PINI[1]` |
| Sol HC-SR04 | TRIG / ECHO | 27 / 32 | `TETIK_PINI[2]`, `YANKI_PINI[2]` |
| Kızılötesi | OUT | 33 | `KIZILOTESI_PINI` |
| MPU6050 | SDA / SCL | 21 / 22 | `SDA_PINI`, `SCL_PINI` |

USB'yi takın, Seri Port Ekranı'nda beşini birlikte deneyin.

✅ **Görmeniz gereken:** Tek satırda KIZILOTESI, ON, SAG, SOL ve donme. Hepsi kendi sensörüne tepki veriyor. **Şimdi fotoğraf çekin**, bir kablo çıkarsa buna bakarsınız.

---

## 8. Ana kod ve harita ekranı

1. Seri Port Ekranı'nı kapatın. `sisli_yol.ino` dosyasını yükleyin.
2. Kartı düz bir yere koyun, EN düğmesine basın ve **3 saniye dokunmayın**. Jiroskop bu sürede sıfırını ölçer.  
   ✅ Mavi ışık önce yanıp söner, sonra sürekli yanar (bazı kartlarda bu ışık yoktur).
3. Laptopu **SisliYol** ağına bağlayın. Şifre: `sisliyol26`. Windows "internet yok" der, normaldir. Laptop başka ağa kaçmasın diye diğer ağların "otomatik bağlan" seçeneğini kapatın.
4. `python/2_canli_harita.bat` dosyasını açın.

✅ **Görmeniz gereken:** "veri geliyor", "Jiroskop: hazır", saniyede yaklaşık 16 paket. Elinizi öne koyunca kırmızı "DİKKAT, ENGEL" şeridi ve bip sesi. **S** tuşu sesi dener.  
❌ **"VERİ YOK":** Laptop SisliYol ağında mı? Güvenlik duvarı sorarsa izin verin. Olmazsa USB kablosunu takıp `3_canli_harita_kablo.bat` dosyasını açın.

**Kodda ayar:** Kod dört sensöre göre ayarlıdır, bir şey değiştirmeniz gerekmez. Sensör sayısı üç dosyada aynı olmalı: `sisli_yol.ino` ve `baglanti_testi.ino` içinde `SENSOR_SAYISI = 3`, `python/ayarlar.ini` içinde `sensor_sayisi = 3`. Kızılötesi bu sayıya katılmaz.

Artık USB kablosunu laptoptan çekip powerbank'e takabilirsiniz, veriler kablosuz gelir. **İkisini birlikte bağlamayın.** Powerbank kendiliğinden kapanıyorsa az akım çekildiği içindir; başka powerbank deneyin ya da uzun kabloyla laptoptan besleyin.

---

## 9. Araba ve pist

### Araba

![Araba yerleşimi](resimler/araba_yerlesimi.png)

1. Powerbank altta ve ortada, breadboard onun üstünde. Ağır parça alçakta olunca araba devrilmez.
2. ESP32'yi breadboard'un yanına köpük bantla yapıştırın. İğneler metale değmesin, USB ucu ulaşılır kalsın.
3. MPU6050 **yere paralel** ve sıkıca yapışık olsun. Eğik ya da sallanan kart açıyı yanlış ölçer.
4. Ön HC-SR04 ve kızılötesi sensör yan yana, tam karşıya baksın.
5. Sağ ve sol HC-SR04 yana **dik** baksın. İkisi de orta çizgiden aynı uzaklıkta ve arabanın boyunun ortasında olsun.
6. Bütün sensörler yerden 5-10 cm yukarıda, duvarın üst kenarından aşağıda dursun.
7. Çubuğu arabanın **arkasına**, 45 derece yukarı bakacak biçimde iki noktadan sabitleyin. Önden iple çekmeyin, el ve ip sensörün önüne girer.
8. Kablolar ve çubuk hiçbir sensörün önünden geçmesin.

✅ **Görmeniz gereken:** Araba dururken, önünde bir şey yokken uyarı çalmıyor. Yanına karton koyunca yalnızca o yandaki sayı değişiyor.

### Pist

![Pist](../pist/onerilen_pist.png)

- Duvar aralığı 40, ilk düz yol 50, viraj yarıçapı 50, ikinci düz yol 90 cm. Duvarlar düz ve sert karton olsun. Kumaş ve sünger sesi yutar.
- Virajı daraltmayın. Dar virajda ön sensör karşı duvarı engel sanar.
- Zemine çizin: başlangıç çizgisi, orta çizgi, orta çizgi boyunca 25 cm'de bir işaret, başlangıçtan **193 cm** sonra **durma çizgisi**.

---

## 10. Kalibrasyon

Neden? Sensörler birkaç santimetre, jiroskop birkaç derece şaşabilir. Bir kez ölçülür, program sonra kendisi düzeltir.

1. `python/ayarlar.ini` dosyasını Not Defteri ile açın, cetvelle ölçüp yazın. Ondalık ayırıcı nokta olsun (`5.5`).

| Ad | Neyi ölçersiniz |
|---|---|
| `genislik_cm` | İki duvar arası |
| `yan_sensor_uzakligi_cm` | Yan sensörün yüzü, arabanın orta çizgisinden kaç cm dışarıda |
| `yan_sensor_ileri_cm` | Yan sensör, arabanın ortasından kaç cm önde (tam ortadaysa 0) |
| `on_sensor_ileri_cm` | Ön sensörün yüzü, arabanın ortasından kaç cm önde |

2. Harita ekranını kapatın, `4_kalibrasyon.bat` dosyasını açın. Sonuçları `ayarlar.ini` dosyasına kendisi yazar.
3. **Seçim 2, mesafe:** Ön, sağ ve sol için ayrı ayrı yapın. Kartonu 10, 20 ve 30 cm'ye koyun.
4. **Seçim 3, jiroskop:** Arabayı sola tam 90 derece çevirin.
5. **Seçim 4, hız:** Arabayı duvara doğru, gösterimdeki tempoyla 5 kez itin.
6. **Kızılötesi:** Kartonu 15-20 cm öne koyun, vidayı bu uzaklıkta uyarı verecek biçimde ayarlayın. Sonra arabayı virajda gezdirin. Karşı duvarda uyarı veriyorsa mesafeyi kısaltın.

✅ **Görmeniz gereken:** Ekrandaki mesafeler cetvelden en çok 1-2 cm farklı. Araba 90 derece dönünce ekranda da yaklaşık 90 derece.  
❌ 90 dereceden çok uzaksa jiroskop düz yapışmamıştır.

---

## 11. Tur atma

Üç kişi yeter: iten, tuşa basan, çeken.

1. Metronomu dakikada **60 vuruşa** ayarlayın. Her vuruşta araba bir 25 cm işaretine gelsin. En az 10 kez prova yapın.
2. `2_canli_harita.bat` açık olsun. Arabanın **ortasını** başlangıç çizgisine koyun, düz ileri baksın. **R** tuşuna basın.
3. "3, 2, 1, kalk" deyin. Araba kalkarken **BOŞLUK** tuşuna basın. Program hareketi kendisi anlamaz.
4. Arabanın ortası durma çizgisine gelince durun ve yine **BOŞLUK** tuşuna basın. Tam tempoda yaklaşık 7,7 saniye sürer.
5. **H** tuşu haritayı `python/sonuclar` klasörüne yazar.

✅ **Görmeniz gereken:** İki duvar çizgisi, sola viraj, sonda engel uyarısı. Hiçbir duvarın yanında "(hesaplanan)" yazmaz, ikisi de ölçülmüştür.

**Hız düzeltmesi.** Elle itince hız her turda değişir ve haritayı en çok bu bozar. Gidilen yol bilindiği için gerçek hız süreden bulunur. `python` klasöründe komut satırını açın, `kayitlar` klasöründeki en yeni dosyanın adını yazın:

```
python harita.py --kayit kayitlar/DOSYA.csv --yol 193
```

Tur doğru hızla yeniden çizilir. Bitince **H** ile kaydedin.

❌ **Harita ters yöne dönüyorsa:** `ayarlar.ini` içinde `yon` değerini `-1` yapın.  
❌ **Harita bükülüyorsa:** Arabayı durdurup **K** tuşuna basın, 2 saniye oynatmayın, turu yeniden atın.

---

## 12. Sis

Önce **sissiz** bir turu tamamlayıp videosunu çekin. Sis bundan sonra gelir. Kamera arabada değildir: telefon pistin başında sabit durur, jüri kameranın göremediğini ve haritanın yine de çizildiğini yan yana görür.

| | 1. Soğuk buhar | 2. Kuru buz | 3. Buzlu naylon |
|---|---|---|---|
| Sis nerede | Pistin içinde | Kamera ile pist arasında | Yok, kameranın önü kapanır |
| Sensörler siste denenir mi | **Evet** | Hayır | Hayır |
| Ne zaman | İlk tercih | Nemlendirici yoksa | Her durumda yedek |

**1. Soğuk buhar.** Malzeme: ultrasonik nemlendirici ya da difüzör, yaklaşık 2 × 2 m şeffaf naylon, çıta, kuru bez.

1. Yalnızca su koyun. Sıcak buhar veren cihaz kullanmayın, kartlarda su yoğunlaşır.
2. Pistin üstüne çıtayla naylon gerin, duvarlardan en az 10 cm yukarıda olsun. Çubuk için orta çizgi boyunca yarık açın.
3. Kartları ve powerbank'i poşete alın, sensörlerin ağzı açık kalsın. Buhar doğrudan sensöre gelmesin.
4. Araba dururken yan mesafeyi sissiz ve sisli yazın. Fark 1-2 cm'yi geçiyorsa sisi azaltın.
5. Yaklaşık 2 dakika sis verin, telefon pisti göremeyince turu yapın. Turlar arasında sensörleri silin.

Kızılötesi sensör ışıkla çalışır. Yoğun sis onu yanıltabilir: boş yere uyarabilir ya da engeli kaçırabilir. Güneş ışığı da yanıltabilir.

**2. Kuru buz.** Malzeme: 1-2 kg kuru buz, strafor kutu, kalın yalıtımlı eldiven, maşa, büyük şeffaf kutu, ılık su.

1. **Pistin içine koymayın.** Çıkan karbondioksitte ses yavaşlar, sensör yanlış ölçer. Kutu, telefon ile pist arasında, pistten alçakta ve en az yarım metre uzakta dursun.
2. Etkinlik yerinden izin alın. Çıplak elle dokunmayın, yaklaşık −78 derecedir.
3. **Ağzı kapalı kaba koymayın, patlayabilir.** Oda ve araba havalandırılsın. Baş ağrısı ya da nefes darlığı olursa hemen dışarı çıkın. Kalanı lavaboya dökmeyin, açık havada bitmesini bekleyin.

**3. Buzlu naylon.** Yarı saydam naylonu karton çerçeveye gerin, telefon kamerasının 5-10 cm önüne koyun.

**Jüriye:** 1. yöntemde sisli turlar gerçekten başarılıysa "sensörlerimiz sisin içinde çalıştı" deyin. 2. ve 3. yöntemde "sis yalnızca kameranın görüşünü kapatıyor, sensörleri siste denemedik" deyin.

---

## 13. Testler

| Hedef | Nasıl | Başarı |
|---|---|---|
| Harita | 10 noktanın cetvel ölçüsünü `test/kontrol_noktalari.csv` dosyasına yazın. Hız düzeltmesini yapıp **H**, sonra `test` klasöründe `python olcum_karsilastir.py` | En az 8 nokta 5 cm içinde |
| Viraj | Virajdan hemen önce ve sonra **I** tuşu, 10 tur | En az 9 turda doğru yön, hata en çok 15 derece |
| Uyarı | Araba dururken önüne 10 kez karton koyun, video çekin | 10 uyarı, her biri en geç 0,5 saniyede |
| Güvenli hız | Engeli 10, 20 ve 30 cm'ye koyun | Yaklaşık 0,20, 0,32 ve 0,42 m/sn |
| Sis altında, yalnızca 1. yöntem | 2 dakika sis, 5 tur | En az 4 tur kesintisiz, paket kaybı en çok %5 |

Uyarı testinde laptopun kendi hoparlörünü kullanın, Bluetooth sesi geciktirir. Sonuç tablosuna yalnızca gerçek ölçümleri yazın, benzetim sonucu test sonucu sayılmaz.

---

## Bir şey çalışmazsa

Önce **son taktığınız** şeye bakın. Bulamazsanız `baglanti_testi` kodunu yükleyip 6. adımdaki "Görmeniz gereken"leri sırayla deneyin.

| Sorun | Bakılacak yer |
|---|---|
| Port görünmüyor | [3.2](#32-laptop-kartı-görüyor-mu) |
| Yükleme `Connecting...` yazısında kalıyor | **BOOT** düğmesini basılı tutun |
| Port açılamıyor, "meşgul" diyor | Seri Port Ekranı ya da harita programı açık, kapatın |
| Üç ses sensörü birden "yanki yok" | Kırmızı hatta 5V var mı, ESP32 VIN kablosu yerinde mi |
| Ön çalışıyor, sol (bazen sağ da) çalışmıyor | Köprü kablolarından biri çıkmış ya da kesiğin iki yanında değil |
| Bir ses sensörü "yanki yok" | TRIG ile ECHO ters mi, dirençler doğru sırada mı |
| Jiroskop ve kızılötesi birden gitti | 3V3 → a5 kablosu çıkmış |
| Kart sürekli yeniden başlıyor | Kablo ya da powerbank zayıf, kısa ve sağlam kablo deneyin |
| Engel yokken uyarı | Kızılötesi vidası çok uzağa ayarlı, sensör yere bakıyor ya da viraj dar |
| Virajdan sonraki duvar kaymış | Hız yanlış, 11. adımdaki hız düzeltmesini yapın |

### Yeterli ses sensörü yoksa

Tek HC-SR04 ile de olur: sensör 1. turda sağda, 2. turda solda durur, program iki turu birleştirir. Yalnızca **sağ sensörü** takın (6.4), ön ve sol sensörü takmayın. İki `.ino` dosyasında `SENSOR_SAYISI = 1`, `ayarlar.ini` içinde `sensor_sayisi = 1` yazın. Tur ve birleştirme adımları: [tek ses sensörlü rehber](KY032_REHBERI.md).

### ESP-12 kartı neden olmuyor?

Dört sensör ve jiroskop 9 pin ister. ESP-12 (ESP8266) kartında bu iş için rahat kullanılabilen 5 pin var: D1, D2, D5, D6, D7. Kalanların çoğu kartın açılışını ya da kod yüklemeyi etkiler. Bu yüzden ESP-12 yalnızca tek ses sensörüyle çalışır: [ESP-12 rehberi](ESP12_REHBERI.md).
