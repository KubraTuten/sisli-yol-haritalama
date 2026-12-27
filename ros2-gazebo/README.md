# Gazebo ve ROS 2 simülasyonu

Araba sisli pistte kendi kendine gider. Kamera sisten bir şey göremez, ses sensörleri ve jiroskop ise duvarları ölçüp haritayı çizer. Araba engelin önünde uyarı verip durur.

![Üstte Gazebo, altta harita ekranı](../test/gazebo_ekrani.png)

Linux'ta çalışır. Windows'tan geçmek için bilgisayarı yeniden başlatıp Linux'u seçin. Bu sayfayı telefondan açık tutun.

## 1. Sürüme bakın

Linux'ta terminali açın (Ctrl + Alt + T) ve yapıştırın (terminalde yapıştırma: Ctrl + Shift + V):

```bash
ls /opt/ros
source /opt/ros/*/setup.bash && gz sim --versions
```

`jazzy` ve `8.` ile başlayan bir sayı görüyorsanız devam edin. Başka bir şey çıkarsa [Sürüm farklıysa](#sürüm-farklıysa) bölümüne bakın.

## 2. Eksikleri kurun (bir kez, internet gerekir)

```bash
sudo apt update
sudo apt install -y git python3-colcon-common-extensions python3-numpy python3-pil fonts-dejavu-core ros-jazzy-ros-gz ros-jazzy-rviz2 ros-jazzy-teleop-twist-keyboard
```

## 3. Projeyi indirin (bir kez, internet gerekir)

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

İki pencere açılır: Gazebo (pist ve araba) ve RViz (harita, kamera, bilgi paneli). Araba 4 saniye kadar bekler, çünkü jiroskop ölçülür. Sonra yola çıkar ve yaklaşık 10 saniyede engele varır.

Kapatmak için terminalde **Ctrl + C**. Kapanırken görünen `process has died` satırları normaldir. Turu tekrarlamak için yeniden `./baslat.sh` yazın.

### Başka seçenekler

| Komut | Ne olur? |
|---|---|
| `./baslat.sh sis:=false` | Sissiz tur. Kamera yolu görür, harita yine aynı yöntemle çizilir. Karşılaştırma için. |
| `./baslat.sh gorus_mesafesi_cm:=60` | Daha hafif sis (hazır değer 25) |
| `./baslat.sh tohum:=2` | Ölçüm oynamaları değişir, tur biraz farklı olur |
| `./baslat.sh surucu:=false` | Arabayı siz sürersiniz. İkinci bir terminalde: `source /opt/ros/jazzy/setup.bash && ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -p speed:=0.15 -p turn:=0.6` |

### Harita ne kadar doğru?

Araba durunca harita `sonuclar/son_harita.csv` dosyasına yazılır. Gerçek pistle karşılaştırmak için:

```bash
python3 ../test/olcum_karsilastir.py sonuclar/son_harita.csv
```

## Ekranda ne var?

- **Kamera:** arabanın önündeki kamera. Siste neredeyse hiçbir şey seçilmez.
- **Gosterge:** güvenli hız, üç ses sensörünün mesafesi, engel uyarısı.
- **Harita:** turkuaz sağ duvar, sarı sol duvar, gri arabanın yolu, kırmızı engel. Bir kare 10 cm.
- **Renkli koniler:** ses sensörlerinin o an ölçtüğü mesafe.

## Nasıl çalışıyor?

| Arabadaki parça | Simülasyondaki karşılığı |
|---|---|
| 3 ses sensörü (HC-SR04): önde, sağda, solda | 16 derecelik dar koni, 2–400 cm, tek sayı verir. 40 dereceden eğik yüzeyi duymaz. |
| Kızılötesi sensör (KY-032): en önde | 20 cm içinde engel var / yok. Mesafe söylemez. |
| Jiroskop | Dönüş hızı, küçük kayma ve oynamayla |
| Kamera | Yalnızca sisin etkisini göstermek için. Harita kamerayı kullanmaz. |

| Program (`src/sisli_gazebo/dugumler`) | Görevi |
|---|---|
| `sensor_dugumu.py` | ESP32'nin yerine geçer, aynı biçimde paket yollar |
| `harita_dugumu.py` | Haritayı, uyarıyı ve güvenli hızı hesaplar. Hesap, gerçek araba için yazılan `python/cekirdek.py` dosyasıdır. |
| `surucu_dugumu.py`, `surus.py` | Şeridi izler, güvenli hızı aşmaz, engelden 15 cm önce durur |
| `sis_dugumu.py` | Kamera görüntüsüne uzaklığa göre sis ekler |

Harita, arabanın Gazebo'daki gerçek yerini hiç bilmez. Konumu verilen hız × süre ve jiroskop açısından hesaplar, bu yüzden gerçekten biraz sapar.

Pist gerçek boyundadır, büyütülmedi: 40 cm genişlik, 50 cm düz yol, 50 cm yarıçaplı 90 derece sola viraj, 90 cm düz yol, sonda engel. Ölçüler `python/benzetim.py` dosyasından gelir; değişirse `python3 pist_uret.py` çalıştırın.

## Jüri sorarsa: varsayımlar ve sınırlar

- **Sesin sisten etkilenmediği varsayımdır**, ölçmedik. Simülasyonda sis yalnızca kamerayı kapatır. Kızılötesi sensör de gerçekte sisten etkilenebilir, burada etkilenmiyor.
- Gazebo'nun hazır parçacık sisi denendi ve kullanılmadı: ön ses sensörünün ölçümünü 75 cm'den 41 cm'ye kadar düşürdü. Bu gerçek sesin davranışı değil, sensörün ışınlarla taklit edilmesinin sonucudur. Kameradaki sis, uzaklık arttıkça görüntüyü sis rengine karıştıran formülle eklenir.
- Ölçüm oynaması (0,3 cm) ve yanlış yankı oranı (%3) tahmindir.
- Ön ses sensörü bazı turlarda virajın dış duvarını kısa süre engel sanıp uyarı verir. Araba durmaz, uyarı kendiliğinden söner. Gerçek sensörde de beklenir.
- Buradaki başarı simülasyon sonucudur, gerçek arabanın test sonucu sayılmaz.

## Neyi denedik?

ROS 2 Jazzy ve Gazebo 8.10 (Harmonic) ile, ekran kartı olmayan bir bulut bilgisayarda:

- Son sis yöntemiyle 9 sisli tur atıldı. Hepsinde araba engelin önünde durdu ve 10 kontrol noktasının 9 ya da 10'u 5 cm içinde kaldı (hedef 8). 2 turda virajda kısa bir yanlış uyarı görüldü.
- Sisli ve sissiz durumda araba dururken ses ölçümleri aynı çıktı.
- **Denenmedi:** ekibin kendi bilgisayarı, `apt` ile kurulum (ROS başka bir paket kaynağından kurulmuştu), klavyeyle sürüş, uzun süreli çalışma.

Gazebo açmadan hesap testi: `python3 src/sisli_gazebo/test/test_surus.py`

## Sorun çıkarsa

| Belirti | Çözüm |
|---|---|
| Gazebo penceresi siyah ya da hemen kapanıyor | `LIBGL_ALWAYS_SOFTWARE=1 ./baslat.sh` (yavaş ama ekran kartı sürücüsüne bağlı değil) |
| Araba hiç kalkmıyor | Gazebo'nun sol altındaki oynat düğmesine basın. Düzelmezse Ctrl + C ve yeniden başlatın. |
| İkinci açılışta iki araba ya da garip ölçümler | Önceki tur kapanmamış: `pkill -f "gz sim"` yazıp yeniden başlatın |
| `Permission denied` | `chmod +x baslat.sh` |
| `Eksik paket` | 2. adımı yapın |
| Çok yavaş | `./baslat.sh pencere:=false` yalnızca harita penceresini açar |

### Sürüm farklıysa

Paket ROS 2 **Jazzy** ve Gazebo **Harmonic** içindir. `ls /opt/ros` çıktısı `humble` ise ya da `gz sim` yerine `gazebo --version` çalışıyorsa bu haliyle açılmayabilir. İki komutun çıktısını proje sohbetine yazın, paket o sürüme uyarlanır. Sürüme bağlı yerler: `launch/sisli_yol.launch.py` içindeki `GAZEBO_SURUMU`, `ayar/kopru.yaml` içindeki `gz.msgs` adları ve `dunya` ile `modeller` klasörlerindeki eklenti adları.
