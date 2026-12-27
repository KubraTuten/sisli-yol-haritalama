# Gazebo ve ROS 2 simülasyonu

Araba sisli pistte kendi kendine gider. Kamera sisten bir şey göremez, harita ses sensörleri ve jiroskopla çizilir. Araba engelin önünde uyarı verip durur, haritanın ne kadar doğru olduğu ekrana yazılır.

![Üstte Gazebo, altta harita ekranı](../test/gazebo_ekrani.png)

Linux'ta çalışır. Bilgisayarda Windows açıksa yeniden başlatıp Linux'u seçin, bu sayfayı da telefondan açın.

## 1. Sürüme bakın

Ctrl + Alt + T ile terminali açın. Aşağıdaki komutları kopyalayıp Ctrl + Shift + V ile yapıştırın:

```bash
ls /opt/ros
source /opt/ros/*/setup.bash && gz sim --versions
```

`jazzy` ve `8.` ile başlayan bir sayı görüyorsanız devam edin. Başka bir şey çıkarsa [Sürüm farklıysa](#sürüm-farklıysa) bölümüne bakın.

## 2. Eksikleri kurun

Bu adım ve sonraki adım bir kez yapılır, internet gerekir.

```bash
sudo apt update
sudo apt install -y git python3-colcon-common-extensions python3-numpy python3-pil fonts-dejavu-core ros-jazzy-ros-gz ros-jazzy-rviz2 ros-jazzy-teleop-twist-keyboard
```

## 3. Projeyi indirin

```bash
cd ~
git clone https://github.com/KubraTuten/sisli-yol-haritalama.git
```

Daha önce indirdiyseniz güncellemek için: `cd ~/sisli-yol-haritalama && git pull`

## 4. Çalıştırın

```bash
cd ~/sisli-yol-haritalama/ros2-gazebo
./baslat.sh
```

İki pencere açılır. Gazebo'da pist ve araba, RViz'de büyük levha, harita, kamera ve bilgi paneli görünür. Araba jiroskop ayarı için 4 saniye kadar bekler, sonra yola çıkar ve yaklaşık 10 saniyede engele varır.

Kapatmak için terminalde Ctrl + C'ye basın. Kapanırken görünen `process has died` satırları normaldir. Turu tekrarlamak için yeniden `./baslat.sh` yazın.

### Başka seçenekler

| Komut | Ne olur? |
|---|---|
| `./baslat.sh sis:=false` | Sissiz tur. Kamera yolu görür, harita yine aynı yöntemle çizilir. |
| `./baslat.sh gorus_mesafesi_cm:=60` | Daha hafif sis. Normalde 25'tir. |
| `./baslat.sh tohum:=2` | Ölçüm oynamaları değişir, tur biraz farklı olur |
| `./baslat.sh surucu:=false` | Arabayı siz sürersiniz. İkinci bir terminalde: `source /opt/ros/jazzy/setup.bash && ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -p speed:=0.15 -p turn:=0.6` |

### Harita ne kadar doğru?

Araba durunca sonuç ekranda çıkar. Harita `sonuclar/son_harita.csv` dosyasına da yazılır. Her noktanın sapmasını tek tek görmek için:

```bash
python3 ../test/olcum_karsilastir.py sonuclar/son_harita.csv
```

## Ekranda ne var?

- Büyük levha: Haritanın üstünde durur. Yol açıksa yeşil, engel varsa kırmızı olur, altında güvenli hız yazar.
- Kamera: Arabanın önünü gösterir. Siste neredeyse hiçbir şey seçilmez.
- Gosterge: Güvenli hız, üç ses sensörünün mesafesi ve engel uyarısı.
- Harita: Sağ duvar turkuaz, sol duvar sarı, arabanın yolu gri, engel kırmızı. Bir kare 10 cm.
- Doğruluk kutusu: Araba durunca çıkar. Pistteki 10 noktadan kaçının haritada 5 cm'den az saptığını yazar, gerçek pisti ince beyaz çizgiyle gösterir. Yeşil noktalar tutan, kırmızılar tutmayan yerlerdir. Karşılaştırma tur bitince yapılır, haritayı değiştirmez.
- Renkli koniler: Ses sensörlerinin o an ölçtüğü mesafe.

## Nasıl çalışıyor?

| Arabadaki parça | Simülasyondaki karşılığı |
|---|---|
| Önde, sağda ve solda HC-SR04 ses sensörü | 16 derecelik dar koni, 2–400 cm, tek sayı verir. 40 dereceden eğik yüzeyi duymaz. |
| En önde KY-032 kızılötesi sensör | 20 cm içinde engel var mı yok mu söyler, mesafe vermez. |
| Jiroskop | Dönüş hızını küçük bir kayma ve oynamayla verir. |
| Kamera | Sisin etkisini gösterir. Harita kamerayı kullanmaz. |

Programlar `src/sisli_gazebo/dugumler` klasöründe:

| Program | Görevi |
|---|---|
| `sensor_dugumu.py` | ESP32'nin yerine geçer, aynı biçimde paket yollar |
| `harita_dugumu.py` | Gerçek araba için yazılan `python/cekirdek.py` ile haritayı, uyarıyı ve güvenli hızı hesaplar |
| `ozet.py` | Tur bitince haritayı pistin bilinen ölçüleriyle karşılaştırır |
| `surucu_dugumu.py`, `surus.py` | Şeridi izler, güvenli hızı aşmaz, engelden 15 cm önce durur |
| `sis_dugumu.py` | Kamera görüntüsüne uzaklığa göre sis ekler |

Harita programı arabanın Gazebo'daki gerçek yerini bilmez. Konumu hız, süre ve jiroskop açısından hesapladığı için harita gerçekten biraz sapar.

Pist masa üstü modelle aynı boyda ve 40 cm genişliğinde. 50 cm düz yol, 50 cm yarıçaplı 90 derece sola viraj ve 90 cm düz yoldan oluşur, sonunda engel var. Ölçüler `python/benzetim.py` dosyasından gelir. Değiştirirseniz `python3 pist_uret.py` çalıştırın.

## Jüri sorarsa

**Sis ses sensörünü etkilemiyor mu?**
Etkilemediğini varsaydık, ölçmedik. Simülasyonda sis yalnızca kamerayı kapatıyor. Kızılötesi sensör gerçekte sisten etkilenebilir, burada etkilenmiyor.

**Neden Gazebo'nun kendi sisini kullanmadınız?**
Ön ses sensörünün ölçümünü 75 cm'den 41 cm'ye kadar düşürdü. Bu gerçek sesin davranışı değil, Gazebo'nun sensörü ışınlarla taklit etmesinden kaynaklanıyor. Biz sisi kamera görüntüsüne uzaklığa göre ekledik.

**Gerçek pisti biliyorsanız haritayı neden çiziyorsunuz?**
Araba pisti bilmiyor, haritayı yalnızca sensörleriyle çiziyor. Gerçek ölçüleri tur bitince, haritanın doğruluğunu denetlemek için kullanıyoruz.

**Ölçüm hataları gerçek mi?**
Hayır, tahmin. Ölçüm oynaması 0,3 cm, yanlış yankı oranı %3.

**Virajda neden kısa bir uyarı çıkıyor?**
Ön sensör bazı turlarda virajın dış duvarını engel sanıyor. Araba durmuyor, uyarı kendiliğinden sönüyor. Gerçek sensörde de olmasını bekliyoruz.

**Gerçek arabada denediniz mi?**
Hayır, bunlar simülasyon sonuçları.

## Neler denendi?

| Nerede | Tur | Sonuç |
|---|---|---|
| Kendi bilgisayarımız (dizüstü, Intel Iris Xe) | 10, en az 7'si sisli. İlk 3'ü sürüş hesabının önceki haliyle | Hepsinde araba engelin önünde durdu, 10 kontrol noktasının 9'u ya da 10'u 5 cm içinde kaldı |
| Ekran kartı olmayan bulut bilgisayar, sürüş hesabının önceki hali | 9, hepsi sisli | Aynı sonuç, 2 turda virajda kısa bir yanlış uyarı çıktı |

Hedef, en az 8 noktanın 5 cm içinde kalmasıydı. Bulut bilgisayarda, araba dururken ses ölçümleri sisli ve sissiz ortamda aynı çıktı.

**Bilinen sınır:** Arka arkaya birkaç ölçüm bozulursa araba virajda yoldan çıkabilir. Gazebo'suz hızlı testte 400 turun 1'inde oldu. Olursa turu yeniden başlatın.

Klavyeyle sürmek ve uzun süre çalıştırmak henüz denenmedi.

Hesapları Gazebo açmadan test etmek için: `python3 src/sisli_gazebo/test/test_surus.py`

## Sorun çıkarsa

| Belirti | Çözüm |
|---|---|
| Gazebo penceresi siyah ya da hemen kapanıyor | `LIBGL_ALWAYS_SOFTWARE=1 ./baslat.sh` yazın. Yavaş çalışır ama ekran kartı sürücüsüne bağlı değildir. |
| Araba hiç kalkmıyor | Gazebo'nun sol altındaki oynat düğmesine basın. Düzelmezse Ctrl + C ve yeniden başlatın. |
| İkinci açılışta iki araba ya da garip ölçümler | Önceki tur kapanmamış: `pkill -f "gz sim"` yazıp yeniden başlatın |
| `Permission denied` | `chmod +x baslat.sh` |
| `Eksik paket` | 2. adımı yapın |
| Çok yavaş | `./baslat.sh pencere:=false` yalnızca harita penceresini açar |

### Sürüm farklıysa

Paket ROS 2 Jazzy ve Gazebo Harmonic içindir. `ls /opt/ros` çıktısı `humble` ise ya da `gz sim` yerine `gazebo --version` çalışıyorsa bu haliyle açılmayabilir. Önce iki komutun çıktısını ekiple paylaşın, paketin o sürüme uyarlanması gerekir. Değişecek yerler: `launch/sisli_yol.launch.py` içindeki `GAZEBO_SURUMU`, `ayar/kopru.yaml` içindeki `gz.msgs` adları ve `dunya` ile `modeller` klasörlerindeki eklenti adları.
