"""RViz'de görünen bilgi panelini resim olarak çizer. ROS'a bağlı değildir."""
from PIL import Image, ImageDraw, ImageFont

EN, BOY = 640, 300
ZEMIN, YAZI, SOLUK = "#0f1c2e", "#eef4f8", "#9db2c4"
YESIL, KIRMIZI, SARI = "#2ec4b6", "#e5383b", "#ffb703"


def _yazi(boy):
    for ad in ("DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(ad, boy)
        except OSError:
            pass
    return ImageFont.load_default()


BUYUK, ORTA, KUCUK = _yazi(56), _yazi(30), _yazi(21)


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
