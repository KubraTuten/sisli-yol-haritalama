# Cumartesi rehberi: montaj, kalibrasyon, test

> **Güncel düzen için [yapım rehberine](KY032_REHBERI.md) bakın:** önde KY-032, yanda bir HC-SR04, iki tur. Kod o düzene ayarlıdır. Bu dosyadaki bağlantı ve kalibrasyon bölümleri üç HC-SR04 içindir.

Yazılım hazır, ama gerçek donanımda hiç denenmedi. Bu yüzden adımları sırayla yapın ve bir adım çalışmadan sonrakine geçmeyin. Cumartesi normalde yalnızca `python/ayarlar.ini` içindeki sayılar değişir.

Sıra: malzeme → montaj → bağlantı testi → ana kod → pist → itme provası → kalibrasyon → sissiz tur ve video → sis → testler.

## Malzeme listesi

**Elektronik**
- ESP32 geliştirme kartı, 1 adet (ESP32 Dev Module / DevKit V1 türü)
- HC-SR04 mesafe sensörü, 3 adet
- MPU6050 jiroskop kartı, 1 adet, **pinleri lehimli**
- 1 kΩ direnç, 3 adet
- 2 kΩ direnç, 3 adet
- Yarım boy breadboard (400 delikli), 1 adet
- Erkek-dişi jumper kablo, 40 adet, 20 cm (en az 27 tanesi kullanılacak)
- Erkek-erkek jumper kablo, 10 adet
- Küçük ve hafif powerbank, 1 adet
- Veri aktaran USB kablosu, 1 adet, ucu ESP32'ye uygun (micro USB ya da USB-C)

**Araba**
- Üstü düz oyuncak araba, 1 adet: 20-25 cm uzun, 10-12 cm geniş, yaklaşık 300 g taşımalı. Tekerleri serbest dönmeli. **Çek-bırak (kurmalı) araba olmaz.**
- Sert ve düz çubuk, 1 adet, yaklaşık 60 cm (ince ahşap çıta)
- Çift taraflı köpük bant ve plastik kelepçe
- Kartları nemden korumak için ince şeffaf poşet

**Pist**
- Düz sert karton: zemin için yaklaşık 160 × 140 cm, duvarlar için 15 cm yüksekliğinde şeritlerden toplam yaklaşık 5 metre
- Engel için 30 × 15 cm karton, 1 adet
- Makas, maket bıçağı, cetvel, şerit metre, kalem, koli bandı, açıölçer

**Gösterim**
- Hoparlörlü laptop, 1 adet (varsa ikinci laptop yedek)
- Kameralı telefon, 1 adet ve telefonu sabit tutacak ayak
- İkinci telefon: metronom uygulaması ve test videosu için

**Sis, seçtiğiniz yönteme göre**
- Yöntem 1: mini ultrasonik nemlendirici ya da difüzör (soğuk buhar), su, pisti örtecek şeffaf naylon (yaklaşık 2 × 2 m), naylonu taşıyacak çıta ya da tel, kuru bez
- Yöntem 2: 1-2 kg kuru buz, strafor taşıma kutusu, kalın yalıtımlı eldiven, maşa, yüksek kenarlı büyük şeffaf kutu, ılık su kabı, alçak sehpa
- Yöntem 3: buzlu (yarı saydam) naylon ya da dosya poşeti, bant, küçük karton çerçeve

## Cumartesiden önce (evde, internet varken)

- [ ] **Laptop:** Python'u kurun, `1_benzetim.bat` ile harita ekranını görün ve sesi duyun. İkinci bir laptopa da kurun.
- [ ] **Arduino IDE:** Kurun. Dosya > Tercihler > "Ek kart yöneticisi adresleri" kutusuna şunu yazın:
  `https://espressif.github.io/arduino-esp32/package_esp32_index.json`
  Sonra Araçlar > Kart > Kart Yöneticisi içinde "esp32" arayıp **Espressif Systems** paketinin 3.x sürümünü kurun. İndirme büyüktür, cumartesiye bırakmayın.
- [ ] `sisli_yol.ino` dosyasını açın, kart olarak **ESP32 Dev Module** seçin, ✓ (Doğrula) düğmesine basın. Kart takılı olmadan derlenmelidir.
- [ ] Kablo yedeği için: `pip install pyserial`
- [ ] Listedeki malzemeleri bir araya getirin. 2 kΩ direnç bulunmazsa 1 kΩ dirençten toplam dokuz adet yeter.
- [ ] USB kablosunun veri aktardığını deneyin. Bazı kablolar yalnızca şarj eder.
- [ ] Sis yöntemini seçin (bölüm 7) ve 3. yöntemi her durumda yedek olarak hazırlayın.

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

**Breadboard:** ESP32'yi breadboard'a takmayın, çoğu ESP32 kartı yarım boy breadboard'da kablo için yer bırakmaz. ESP32'yi yanına bantlayın.
- ESP32 pinlerinden breadboard'a erkek-dişi kablo gider. Dirençler breadboard'da durur.
- ESP32'nin 5V pini kırmızı (+) hatta, GND pini mavi (−) hatta gider. Üç sensörün VCC ucu kırmızı hattan, GND uçları mavi hattan beslenir.
- MPU6050'nin VCC ucu kırmızı hatta **bağlanmaz**. ESP32'nin 3V3 pini boş bir sıraya gider, MPU6050 oradan beslenir.

**Araba üstü:** Altta powerbank, üstünde breadboard ve ESP32. Ağır olan powerbank ortada ve alçakta dursun. ESP32'nin USB ucu ulaşılır kalsın.

Yerleşim:
- Sensörler yere paralel ve tam karşıya baksın. Yan sensörler gidiş yönüne dik olsun.
- Sensörler duvarın üst kenarından alçakta kalsın. Duvar 15 cm ise sensörler 5-10 cm yükseklikte olsun.
- Kablolar ve çubuk sensörlerin önünden geçmesin.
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
4. **Seçim 4, hız:** Arabayı düz duvara doğru 5 kez, gösterimdeki tempoyla itin (kumandalıysa kendisi gider). Hız kendiliğinden hesaplanır. Olmazsa seçim 5 ile kronometre kullanın.

**En önemli ölçüm hızdır.** Benzetimde hız %3 yanlışken 30 turun hepsi "10 noktanın 8'i" hedefini tuttu. Hız %5 yanlışken turların yaklaşık yarısı kaldı, %10 yanlışken hiçbiri tutmadı. Araba 25 cm/sn gidiyorsa %3 yalnızca 0,75 cm/sn demektir. Elle itmede bunu her turda tutturmak zordur, çözümü bölüm 6'daki tur süresi düzeltmesidir.

## 5. Pist

![Önerilen pist](../pist/onerilen_pist.png)

Ölçüler öneridir, yazılım başka ölçülerle de çalışır. Üç kurala uyun:
- **Viraj geniş olsun** (orta çizgi yarıçapı 50). Dar virajda ön sensör karşı duvarı 30 santimetreden yakın görür ve engel yokken uyarı çalar.
- **İlk düz yol kısa olsun.** Hız hatası yol uzadıkça büyür ve virajdan sonraki duvarları kaydırır.
- Duvarlar düz ve sert karton olsun. Kumaş ve sünger sesi yutar.

Zemine çizin:
- Başlangıç çizgisi ve orta çizgi.
- Orta çizgi boyunca her 25 santimetrede bir işaret (virajda şerit metreyi çizgi üzerinde bükün).
- **Durma çizgisi:** başlangıçtan orta çizgi boyunca 193 cm. Araba burada durunca engele yaklaşık 15 cm kalır.

## 6. Araba nasıl itilir, bir tur nasıl yapılır

Uzaktan kumanda gerekmez. Üç kişi yeter: iten, laptopta tuşa basan, telefonla çeken.

**Çubuk:** Çubuğu arabanın **arkasına sabitleyin**, yalnızca dayamayın. Yaklaşık 45 derece yukarı ve geriye baksın, iki noktadan bantlansın ya da kelepçelensin. Dayalı çubuk virajda arabayı savurur, sabit çubukla araba hem itilir hem döndürülür. El her zaman arabanın arkasında ve duvarların üstünde kalmalı.

**Tempo:** Metronomu dakikada 60 vuruşa ayarlayın. Her vuruşta arabanın ortası bir sonraki 25 cm işaretine gelsin. Bu saniyede 25 santimetredir. Durup kalkmadan, akıcı itin. Gösterimden önce en az 10 kez prova yapın.

**Tur:**
1. Arabanın ortasını (jiroskopun olduğu yer) başlangıç çizgisine koyun, araba düz ileri baksın. **R** tuşuna basın.
2. "3, 2, 1, kalk" diye sayın. Araba kalkarken **BOŞLUK** tuşuna basın. Program hareketi kendisi anlamaz, yarım saniyelik gecikme haritayı yaklaşık 12 santimetre kaydırır.
3. Arabanın ortası durma çizgisine gelince durun ve yine **BOŞLUK** tuşuna basın. Sağda hareket süresi görünür. Tam tempoda 193 cm yaklaşık 7,7 saniye sürer.
4. **H** tuşu haritayı dosyaya yazar. Her tur ayrıca `python/kayitlar` klasörüne kaydolur.

**Tur süresi düzeltmesi:** Elle itince hız her turda biraz değişir. Gidilen yol bilindiği için gerçek hız süreden bulunur. `python` klasöründe komut satırını açıp yazın:

`python harita.py --kayit kayitlar/DOSYA.csv --yol 193`

Program hızı hesaplar (193 cm ÷ süre), turu yeniden oynatır, bitince **H** ile kaydedersiniz. 10 nokta testinde bu haritayı kullanın.

Benzetimde (viraj yarıçapı 45 cm iken) elle itmeyi de denedik: hız tur içinde %10 oynarken düzeltmesiz 30 turun 25'i, düzeltmeyle 30'u hedefi tuttu. %20 oynarken düzeltmesiz 12'si, düzeltmeyle 28'i tuttu. Bunlar sanal sonuçtur.

Jüriye açıkça söyleyin: "Araba elle, sabit tempoda itiliyor. Test tablosundaki haritalarda hız, gidilen yol ve süreden hesaplandı." Haritayı cetvele uydurmak için rastgele hız seçmek ise testi geçersiz kılar.

## 7. Sis: üç yöntem

**Kamera her yöntemde aynı:** Kamera arabada değildir. Telefon pistin başında ayakta sabit durur, ilk düz yolu ve virajı görür. Telefonun ekranı laptopun yanında durur. Jüri solda kameranın göremediğini, sağda haritanın çizildiğini görür.

Önce **sissiz** bir turu tamamlayıp videosunu çekin. Sis bundan sonra gelir.

| | 1. Soğuk buhar | 2. Kuru buz | 3. Buzlu naylon |
|---|---|---|---|
| Sis nerede | Pistin içinde | Kamera ile pist arasında | Yok, kameranın önü kapanır |
| Sensörler siste denenir mi | **Evet** | Hayır | Hayır |
| Ne zaman | İlk tercih | Nemlendirici bulunmazsa | Yedek |

### Yöntem 1: soğuk buhar (nemlendirici ya da difüzör)

1. Yalnızca su koyun, koku ya da yağ eklemeyin. Sıcak buhar veren cihaz ve su ısıtıcısı kullanmayın, kartlarda yoğuşma yapar.
2. Çıtalardan pistin üstüne çerçeve kurup naylonu gerin. Naylon duvarların en az 10 cm üstünde kalsın, sensörlerin önüne sarkmasın.
3. Çubuk için naylonda orta çizgi boyunca yarık açın. Sis kaçmasın diye yarığın iki kenarını üst üste bindirin. Yarık virajı da izlemeli.
4. Nemlendiriciyi virajın dış tarafına, naylonun kenarından içeri üfleyecek şekilde koyun. Buhar doğrudan arabaya ya da sensöre gelmesin.
5. ESP32, breadboard ve powerbank poşette, sensörlerin ağzı açık olsun.
6. **Önce sensörü deneyin:** Araba dururken yan duvar mesafesini ekrandan yazın. Sis verin, aynı mesafeyi yeniden yazın. Fark 1-2 santimetreyi geçiyor ya da "yankı yok" sıklaşıyorsa sisi azaltın.
7. Nemlendiriciyi yaklaşık 2 dakika çalıştırın. Telefon pisti göremeyince turu yapın.
8. Turlar arasında naylonu açın, sensörleri kuru bezle silin. Sensörün içine su damlası girerse güç kesip kurutun.

### Yöntem 2: kuru buz

**Kuru buzu pistin içine koymayın.** Kuru buz karbondioksit gazı verir. Ses bu gazda daha yavaş gider (saf gazda sensör mesafeyi yaklaşık %28 uzun okur), harita bozulur ve engel uyarısı geç çalar. Bu yüzden sis pist ile telefon arasında durur.

1. Etkinlik yerinden önceden izin alın.
2. Pist masanın üstünde olsun. Yüksek kenarlı şeffaf kutuyu pist ile telefon arasına, **pistten alçak** ayrı bir sehpaya koyun. Telefon kutunun içinden bakarak pisti görsün.
3. Gaz havadan ağırdır, taşınca aşağı akar. Kutu pistten en az yarım metre uzakta olsun ve taşan sis piste gelmesin.
4. Ilık su kabını kutuya koyun. Gösterimden hemen önce maşa ve eldivenle birkaç küçük parça atın. Sis kutuyu doldurunca telefon pisti göremez. Sis azalınca yeni parça ekleyin.
5. Kutu dolarken ön ve yan mesafelere bakın. Sayılar değişiyorsa gaz piste ulaşıyordur, kutuyu uzaklaştırın.

Güvenlik:
- Çıplak elle dokunmayın, yaklaşık −78 derecedir ve yakar.
- **Ağzı kapalı kaba koymayın**, basınçla patlar. Taşıma kutusunun kapağı hava kaçırmalı.
- Oda havalandırılsın, kapı ya da pencere açık olsun. Arabayla taşırken cam açık olsun. Kutunun içine eğilip solumayın. Baş ağrısı, baş dönmesi ya da nefes darlığı olursa hemen dışarı çıkın.
- Kalanı lavaboya dökmeyin, açık havada kendi kendine bitmesini bekleyin.

### Yöntem 3: buzlu naylon

1. Naylonu karton çerçeveye gerin.
2. Çerçeveyi telefon kamerasının 5-10 cm önüne koyun. Görüntü beyazlaşmalı, pist seçilmemeli. Az kapatıyorsa ikinci kat ekleyin.
3. Gösterimde önce naylonsuz görüntüyü gösterin, sonra naylonu indirip turu yapın.

### Jüriye ne söylenmeli

- **Yöntem 1:** "Sensörlerimiz sisin içinde çalıştı." Bunu yalnızca sisli turlar gerçekten başarılıysa söyleyin.
- **Yöntem 2:** "Sis kamera ile pist arasında. Kameranın görüşü kapanınca haritanın çizilmeye devam ettiğini gösteriyoruz. Sensörleri sisin içinde denemedik."
- **Yöntem 3:** "Sisi buzlu naylonla temsil ediyoruz. Kamera göremezken haritanın çizildiğini gösteriyoruz. Sensörleri sisin içinde denemedik."

## 8. Testler

| Hedef | Nasıl | Başarı |
|---|---|---|
| Harita | 10 noktanın cetvel ölçüsünü `test/kontrol_noktalari.csv` dosyasına yazın. Tur süresi düzeltmesini yapıp H, ardından `test` klasöründe `python olcum_karsilastir.py` | 10 noktanın en az 8'i 5 cm içinde |
| Viraj | Virajdan hemen önce ve sonra **I** tuşu. Ekranda iki işaret arasındaki açı yazar. 10 tur | En az 9 turda doğru yön, hata en çok 15 derece |
| Uyarı | Araba dururken önüne 10 kez karton koyun, saniyede 30 kare video çekin | 10 uyarı, her biri en geç 0,5 saniye |
| Güvenli hız | Engeli 10, 20, 30 cm'ye koyun, ekrandaki değere bakın | Yaklaşık 0,20, 0,32 ve 0,42 m/sn |
| Sis altında süreklilik, **yalnızca yöntem 1** | Örtü kapalı, nemlendirici 2 dakika. 5 tur | En az 4 tur kesintisiz, paket kaybı en çok %5 |
| Kamera kapalıyken harita, yöntem 2 ve 3 | Kameranın görüşü kapalı. 5 tur | En az 4 tur kesintisiz, paket kaybı en çok %5 |

Uyarı testinde laptopun kendi hoparlörünü kullanın, Bluetooth hoparlör sesi geciktirir.

**Yöntem 2 ya da 3 kullandıysanız** plandaki "sis altında süreklilik" hedefinin karşısına "sensörler sis içinde test edilmedi" yazın. Tutmuş saymayın. Yerine yukarıdaki ikinci satırın sonucunu ayrı yazın.

Sonuç tablosuna yalnızca gerçek ölçümleri yazın. Benzetim sonuçları test sonucu sayılmaz.

## Bir şey çalışmazsa

| Sorun | Çözüm |
|---|---|
| Harita ters yöne dönüyor | `ayarlar.ini` içinde `yon` değerinin işaretini değiştirin |
| "VERİ YOK" | Laptop SisliYol ağında mı? Güvenlik duvarı izin sorarsa izin verin. Olmazsa kablo |
| Powerbank kendiliğinden kapanıyor | Uzun USB kablosuyla laptoptan besleyin |
| 2 ya da 3 HC-SR04 var, KY-032 yok | `sisli_yol.ino`: `KIZILOTESI_VAR = false` ve `SENSOR_SAYISI` 2 (ön ve sağ) ya da 3. `ayarlar.ini`: `sensor_sayisi` aynı sayı. `baglanti_testi.ino` içinde de aynısını yapın |
| Virajdan sonraki duvar kaymış | Hız yanlış. Tur süresi düzeltmesini yapın (bölüm 6) |
| Sisli turda mesafeler oynuyor | Sisi azaltın, sensörleri silin. Olmazsa yöntem 3'e geçin |
| Harita bükülüyor | Arabayı durdurun, **K** tuşuna basın, 2 saniye oynatmayın |
| Virajda boş yere uyarı | Virajı genişletin. Olmazsa `esik_cm` değerini düşürün ve bunu jüriye söyleyin |
| Direnç bulunamadı | ECHO uçlarını doğrudan bağlamayın. Atölyeden isteyin |
| Zaman yetmiyor | Sıra: harita, sonra uyarı, sonra sis. Sis için yöntem 3 en hızlısıdır. En azından sissiz bir turun videosunu erken çekin |
