# Sis simülasyonu

## Açmak için

1. Depo sayfasında yeşil **Code** düğmesinden **Download ZIP** seçin, inen dosyayı klasöre çıkarın.
2. `simulasyon` klasöründeki `sis_simulasyonu.html` dosyasına çift tıklayın.

Tarayıcıda açılır, internet gerekmez. Dosyaya GitHub üzerinden tıklarsanız simülasyon yerine kodu görürsünüz.

## Ekranda ne var?

Solda sürücünün gördüğü yol, sağda sensörlerin çizdiği harita var. Sis ayarını artırdıkça soldaki yol kaybolur, harita çizilmeye devam eder.

Önde, sağda ve solda birer ses sensörü mesafeyi ölçer. Öndeki kızılötesi sensör yalnızca engel olup olmadığını söyler, isterseniz kapatabilirsiniz.

"Önüne engel koy" düğmesi ilerideki ilk düz yola duran bir araç koyar. Aynı düğmeyle engeli kaldırınca araç yoluna devam eder.

## Jüriye gösterim

2–3 dakika sürer. Başlamadan sayfayı F11 ile tam ekran yapın, sesi açın, "Dağ yolu"nu seçin ve sisi %0'da bırakın.

| Yapılacak | Söylenecek |
|---|---|
| Sayfayı gösterin. | "Bu bir simülasyon, veriler sanal. Solda sürücünün gördüğü yol, sağda sistemimizin çizdiği harita var." |
| Başlat'a basın. | "Araç sağındaki ve solundaki mesafeyi sesle ölçüyor, dönüşünü jiroskopla buluyor. Harita bu ölçümlerden çiziliyor." |
| Sisi %100 yapın. | "Artık sürücü yolu göremiyor ama harita çizilmeye devam ediyor." |
| Önüne engel koy'a basıp uyarıyı bekleyin. | "Sürücü engeli görmeden sistem uyardı ve araç durdu. Kızılötesi sensör ise engel yok diyor. Siste zayıflayacağını varsaydık, gerçek siste denemedik." |
| Engeli kaldırıp yolun sonunu bekleyin. | "Güvenli hız, öndeki engele çarpmadan durabileceğimiz en yüksek hız. Engele yaklaştıkça düşüyor." |
| Gerçek yolu göster kutusunu işaretleyin. | "Kesikli çizgi gerçek yol. Haritamızın ne kadar saptığı yukarıda yazıyor. Sapma, ölçümlere eklediğimiz hatalardan geliyor." |

Dağ yolu yaklaşık 26 saniye sürer. Konuşurken yetişmezse Durdur'a basın, sonra Başlat ile devam edin. Engeli yolun sonuna gelmeden koyun, son bölümde düğme kapanıyor.

Baştan'a basınca yeni tur başlar. Ölçüm hataları her turda değiştiği için sapma da değişir.

## Jüri sorarsa

**Gerçek araçta denediniz mi?**
Hayır, bunlar simülasyon sonuçları.

**Harita hazır yoldan mı kopyalanıyor?**
Hayır. Haritayı çizen bölüm gerçek yolu bilmiyor, yalnızca hatalı sanal ölçümleri alıyor.

**Virajdaki engeli görür mü?**
Geç görebilir, çünkü ön sensör dar bir açıya bakıyor. Bu yüzden simülasyonda engeli düz yola koyuyoruz.

**Neleri varsaydınız?**
Ölçüm hatalarının büyüklüğünü, sisin sensörlere etkisini, tepki süresini ve yavaşlamayı. Değerler sayfanın altındaki "Ne hesaplanıyor, ne varsayım?" bölümünde yazıyor.
