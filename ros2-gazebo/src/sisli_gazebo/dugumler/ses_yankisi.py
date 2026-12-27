"""Bir koni içindeki ışınlardan tek bir ses yankısı üretir (HC-SR04 gibi). ROS'a bağlı değildir.

HC-SR04 yön söylemez, yalnızca koninin içinden dönen ilk yankının uzaklığını verir. Çok eğik yüzeyde
ses geri dönmez, başka yöne seker. Işınların yüzeye geliş açısı komşu ışınlardan hesaplanır.
"""
import math

EN_AZ_M, EN_COK_M = 0.02, 4.00
EN_COK_GELIS_ACISI = 40.0       # derece; bundan eğik yüzey duyulmaz (varsayım, python/benzetim.py ile aynı)


def gelis_acisi(r1, r2, aci_farki):
    """Komşu iki ışının değdiği yüzeyin dikten sapması, derece."""
    x1, y1 = r1, 0.0
    x2, y2 = r2 * math.cos(aci_farki), r2 * math.sin(aci_farki)
    ex, ey = x2 - x1, y2 - y1
    boy = math.hypot(ex, ey)
    if boy == 0:
        return 0.0
    orta = aci_farki / 2                    # iki ışının orta yönü
    kosinus = abs(math.cos(orta) * ey - math.sin(orta) * ex) / boy
    return math.degrees(math.acos(min(1.0, kosinus)))


def yanki(uzakliklar, aci_adimi):
    """En yakın yankının uzaklığı (metre). Yankı yoksa None."""
    en_yakin = None
    for a, b in zip(uzakliklar, uzakliklar[1:]):
        if not (math.isfinite(a) and math.isfinite(b)):
            continue
        if gelis_acisi(a, b, aci_adimi) > EN_COK_GELIS_ACISI:
            continue
        d = min(a, b)
        if EN_AZ_M <= d <= EN_COK_M and (en_yakin is None or d < en_yakin):
            en_yakin = d
    return en_yakin
