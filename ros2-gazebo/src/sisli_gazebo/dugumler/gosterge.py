"""RViz'de görünen bilgi panelini ve haritanın üstündeki büyük levhayı resim olarak çizer. ROS'a bağlı değildir."""
from PIL import Image, ImageDraw, ImageFont

EN, BOY = 640, 300
LEVHA_EN, LEVHA_BOY = 600, 165
OZET_EN, OZET_BOY = 440, 250
ZEMIN, YAZI, SOLUK = "#0f1c2e", "#eef4f8", "#9db2c4"
YESIL, KIRMIZI, SARI = "#2ec4b6", "#e5383b", "#ffb703"
LEVHA_YESIL, LEVHA_KIRMIZI, LEVHA_GRI = "#0b7a4b", "#d00000", "#44566a"


def _yazi(boy):
    for ad in ("DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(ad, boy)
        except OSError:
            pass
    return ImageFont.load_default()


BUYUK, ORTA, KUCUK = _yazi(56), _yazi(30), _yazi(21)
DEV, LEVHA_BUYUK, LEVHA_KUCUK = _yazi(66), _yazi(42), _yazi(23)


def ciz(sistem, hiz_cm, durum):
    """sistem: cekirdek.Sistem. durum: alt satırda görünen cümle."""
    r = Image.new("RGB", (EN, BOY), ZEMIN)
    c = ImageDraw.Draw(r)
    on = sistem.on_mesafe
    if sistem.uyari:
        c.rectangle((0, 0, EN, 62), fill=KIRMIZI)
        c.text((EN / 2, 31), "DİKKAT, ENGEL" + (f"  {on:.0f} cm" if on is not None else ""),
               fill="white", font=ORTA, anchor="mm")
    else:
        c.text((24, 31), "Yol açık", fill=YESIL, font=ORTA, anchor="lm")
    c.text((24, 84), "Güvenli hız", fill=SOLUK, font=KUCUK)
    c.text((24, 108), f"{sistem.guvenli_hiz:.2f} m/sn", fill=KIRMIZI if sistem.uyari else YESIL, font=BUYUK)
    c.text((400, 84), "Arabanın hızı", fill=SOLUK, font=KUCUK)
    c.text((400, 116), f"{hiz_cm / 100:.2f} m/sn", fill=YAZI, font=ORTA)

    def cm(d):
        return "yankı yok" if d is None or d < 0 else f"{d:.0f} cm"
    p = sistem.son_paket
    sol, sag = (p.mesafe[2], p.mesafe[1]) if p else (None, None)
    for x, ad, d in ((24, "Sol", sol), (232, "Ön", on), (440, "Sağ", sag)):
        c.text((x, 184), ad, fill=SOLUK, font=KUCUK)
        c.text((x, 208), cm(d), fill=YAZI, font=ORTA)
    c.text((24, 262), f"{durum}   Yön: {sistem.viraj}, {sistem.donus:+.0f}°", fill=SARI, font=KUCUK)
    return r


def levha_icerigi(sistem, hazir):
    """(durum, mesafe, güvenli hız, renk). Levha yalnızca bunlardan biri değişince yeniden çizilir."""
    hiz = f"{sistem.guvenli_hiz:.2f}"
    if not hazir:
        return "HAZIRLANIYOR", "", "", LEVHA_GRI
    if sistem.uyari:
        on = sistem.on_mesafe
        return "ENGEL", "" if on is None else f"{on:.0f} cm", hiz, LEVHA_KIRMIZI
    return "YOL AÇIK", "", hiz, LEVHA_YESIL


def levha(icerik):
    """Uzaktan okunan levha: üstte durum, altta güvenli hız."""
    durum, mesafe, hiz, renk = icerik
    r = Image.new("RGB", (LEVHA_EN, LEVHA_BOY), renk)
    c = ImageDraw.Draw(r)
    c.fontmode = "1"            # ara renk olmasın, dikdörtgen sayısı az kalsın
    if not hiz:
        c.text((LEVHA_EN / 2, LEVHA_BOY / 2), durum, fill="white", font=DEV, anchor="mm")
        return r
    c.text((LEVHA_EN / 2, 52), f"{durum}  {mesafe}".strip(), fill="white", font=DEV, anchor="mm")
    c.rectangle((0, 102, LEVHA_EN, LEVHA_BOY), fill=ZEMIN)
    c.text((20, 134), "Güvenli hız", fill=YAZI, font=LEVHA_KUCUK, anchor="lm")
    c.text((LEVHA_EN - 20, 134), f"{hiz} m/sn", fill="white", font=LEVHA_BUYUK, anchor="rm")
    return r


def ozet_resmi(o):
    """Tur sonunda çıkan kutu. o: ozet.Ozet."""
    r = Image.new("RGB", (OZET_EN, OZET_BOY), "#1d3148")
    c = ImageDraw.Draw(r)
    c.fontmode = "1"
    orta = OZET_EN / 2
    c.text((orta, 26), "HARİTA DOĞRULUĞU", fill="white", font=ORTA, anchor="mm")
    if not o.tam:
        c.text((orta, 110), "TUR YARIM KALDI", fill=SARI, font=ORTA, anchor="mm")
        c.text((orta, 160), "Doğruluk hesaplanmadı", fill="white", font=LEVHA_KUCUK, anchor="mm")
        return r
    c.text((orta, 84), f"{o.uygun} / {o.toplam}", fill="white", font=DEV, anchor="mm")
    c.text((orta, 134), "nokta 5 cm içinde", fill="white", font=LEVHA_KUCUK, anchor="mm")
    c.text((orta, 164), f"Ortalama sapma {o.ortalama:.1f} cm", fill="white", font=LEVHA_KUCUK, anchor="mm")
    c.text((orta, 190), "İnce beyaz çizgi: gerçek pist", fill="white", font=KUCUK, anchor="mm")
    c.rectangle((0, 206, OZET_EN, OZET_BOY), fill=LEVHA_YESIL if o.tuttu else LEVHA_KIRMIZI)
    c.text((orta, 228), "HEDEF TUTTU" if o.tuttu else "HEDEF TUTMADI", fill="white", font=ORTA, anchor="mm")
    return r


def dikdortgenler(resim):
    """Resmi tek renkli dikdörtgenlere böler: (x0, y0, x1, y1, renk). Üst üste binmezler, resmin tamamını kaplarlar."""
    biten, acik = [], {}
    p = resim.load()
    for y in range(resim.height + 1):
        satir, x = {}, 0
        while y < resim.height and x < resim.width:
            bas, renk = x, p[x, y]
            while x < resim.width and p[x, y] == renk:
                x += 1
            anahtar = (bas, x, renk)
            satir[anahtar] = acik.pop(anahtar, y)       # üst satırda aynısı varsa uzat
        biten += [(a, y0, b, y, renk) for (a, b, renk), y0 in acik.items()]
        acik = satir
    return biten
