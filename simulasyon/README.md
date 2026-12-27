# Sis simülasyonu

Donanım gerekmez. Araç, yol ve bütün ölçümler sanaldır.

## Nasıl açılır?

1. Depo sayfasında yeşil **Code** düğmesine, sonra **Download ZIP** seçeneğine basın ve inen dosyayı klasöre çıkarın. (Depo bilgisayarınızdaysa güncel halini çekmeniz yeter.)
2. `simulasyon` klasöründeki `sis_simulasyonu.html` dosyasına çift tıklayın. Tarayıcıda açılır; kurulum ve internet gerekmez.

GitHub sayfasında dosyanın adına tıklamak simülasyonu açmaz, yalnızca kodunu gösterir.

## Ekranda ne var?

- **Solda** sürücünün gördüğü yol. Sis ayarı arttıkça kaybolur.
- **Sağda** sensör ölçümlerinden canlı çizilen kuş bakışı harita.
- **Ses sensörleri** önde, sağda ve solda; mesafeyi ölçer. **Kızılötesi sensör** önde; yalnızca "engel var" ya da "engel yok" der, kutusundan kapatılabilir.
- **Önüne engel koy** yolun ilerideki ilk düz bölümüne duran bir araç koyar. Aynı düğme engeli kaldırır, araç kendiliğinden devam eder.

## Jüriye 2–3 dakikada gösterim

Önceden: Sayfayı açın, F11 ile tam ekran yapın, bilgisayarın sesini açın. Yol olarak "Dağ yolu" seçin, sis %0 kalsın.

| Yapılacak | Söylenecek |
|---|---|
| Sayfayı gösterin. | "Bu bir simülasyon, veriler sanal. Solda sürücünün gördüğü yol, sağda sistemimizin çizdiği harita var." |
| **Başlat**'a basın. | "Araç sağındaki ve solundaki mesafeyi sesle ölçüyor, dönüşünü jiroskopla buluyor. Harita bu ölçümlerden çiziliyor." |
| Sis ayarını %100'e getirin. | "Artık sürücü yolu göremiyor. Harita çizilmeye devam ediyor." |
| **Önüne engel koy**'a basın, uyarıyı bekleyin. | "Sürücü engeli görmeden sistem uyardı ve araç durdu. Ses sensörü mesafeyi ölçüyor, kızılötesi ise 'engel yok' diyor. Kızılötesinin siste zayıflaması bizim varsayımımız, gerçek siste denemedik." |
| **Engeli kaldır**'a basın, yolun sonunu bekleyin. | "Güvenli hız, öndeki engelden önce durulabilecek en yüksek hızdır. Engele yaklaştıkça düşüyor." |
| **Gerçek yolu göster** kutusunu işaretleyin. | "Kesikli çizgi gerçek yol. Haritamız ondan yukarıda yazdığı kadar saptı. Sapma, ölçümlere eklediğimiz hatalardan geliyor." |

Dağ yolu durmadan yaklaşık 26 saniye sürer. Konuşmaya yetişmek için istediğiniz an **Durdur**'a basın, sonra **Başlat** ile sürdürün. Engel düğmesi yolun son bölümünde kapanır, engeli ondan önce koyun.

Yinelemek için **Baştan**'a basın. Ölçüm hataları her turda yeniden seçildiği için sapma da değişir.

## Jüri sorarsa

- **Gerçek araçta denendi mi?** Hayır. Bu simülasyondaki sonuçlar gerçek test sonucu değildir.
- **Harita hazır yoldan mı kopyalanıyor?** Hayır. Haritayı çizen bölüm yalnızca hatalı sanal ölçümleri alır.
- **Viraj içindeki engeli görür mü?** Geç görebilir, çünkü ön sensör dar bir açıya bakar. Bu yüzden düğme engeli düz bölüme koyar.
- **Neler varsayım?** Hata miktarları, sisin sensörlere etkisi, tepki süresi ve yavaşlama. Hepsi sayfanın altındaki "Ne hesaplanıyor, ne varsayım?" bölümünde yazar.
