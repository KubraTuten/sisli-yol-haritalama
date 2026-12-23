"""Hedef 1 testi: haritadaki duvar ile cetvelle ölçülen duvarı karşılaştırır.

1. kontrol_noktalari.csv dosyasına pistteki 10 noktanın cetvel ölçüsünü yazın.
   Başlangıç çizgisinin ortası (0, 0). y ileri, x sağa artar, solda x eksidir.
   Dosyadaki hazır sayılar benzetimdeki piste aittir, kendi pistinizle değiştirin.
2. Turdan sonra harita ekranında H tuşuna basın.
3. python olcum_karsilastir.py            (en son haritayı kullanır)
"""
import csv
import math
import sys
from pathlib import Path

KLASOR = Path(__file__).resolve().parent
ESIK_CM, GEREKEN = 5, 8


def parcaya_uzaklik(p, a, b):
    ex, ey = b[0] - a[0], b[1] - a[1]
    boy = ex * ex + ey * ey
    k = 0 if boy == 0 else max(0, min(1, ((p[0] - a[0]) * ex + (p[1] - a[1]) * ey) / boy))
    return math.hypot(p[0] - a[0] - k * ex, p[1] - a[1] - k * ey)


def duvara_uzaklik(p, duvarlar):
    """Noktanın haritadaki en yakın duvar çizgisine uzaklığı."""
    sonuc = math.inf
    for liste in duvarlar:
        if len(liste) == 1:
            sonuc = min(sonuc, math.dist(p, liste[0]))
        for a, b in zip(liste, liste[1:]):
            if math.dist(a, b) < 25:
                sonuc = min(sonuc, parcaya_uzaklik(p, a, b))
    return sonuc


def main():
    if len(sys.argv) > 1:
        harita = Path(sys.argv[1])
    else:
        haritalar = sorted((KLASOR.parent / "python" / "sonuclar").glob("harita_*.csv"))
        if not haritalar:
            raise SystemExit("Harita dosyası yok. Harita ekranında H tuşuna basın.")
        harita = haritalar[-1]
    duvarlar = {}
    with open(harita, encoding="utf-8") as d:
        for s in csv.DictReader(d):
            duvarlar.setdefault(s["taraf"], []).append((float(s["x_cm"]), float(s["y_cm"])))
    with open(KLASOR / "kontrol_noktalari.csv", encoding="utf-8-sig") as d:
        noktalar = [(s["no"], (float(s["x_cm"]), float(s["y_cm"]))) for s in csv.DictReader(d)]
    print(f"Harita: {harita.name}")
    tamam = 0
    for no, p in noktalar:
        fark = duvara_uzaklik(p, duvarlar.values())
        tamam += fark <= ESIK_CM
        print(f"Nokta {no}: sapma {fark:5.1f} cm  {'uygun' if fark <= ESIK_CM else 'UYGUN DEĞİL'}")
    print(f"Sonuç: {len(noktalar)} noktanın {tamam} tanesi {ESIK_CM} cm içinde. "
          f"Hedef (en az {GEREKEN}): {'TUTTU' if tamam >= GEREKEN else 'TUTMADI'}")


if __name__ == "__main__":
    main()
