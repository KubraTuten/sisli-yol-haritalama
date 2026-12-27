"""Tur bitince haritayı gerçek pistle karşılaştırır. ROS'a bağlı değildir.

Gerçek pist, python/benzetim.py içindeki pist ölçüleridir. Arabanın Gazebo'daki yeri kullanılmaz.
Sonuç yalnızca ekrana yazılır, haritaya ve sürüşe geri verilmez.
Hesap test/olcum_karsilastir.py ile aynıdır: 10 kontrol noktasının haritadaki duvara uzaklığı.
"""
import math
from collections import namedtuple

from benzetim import DUZ1, VIRAJ_BOYU, kontrol_noktalari
from olcum_karsilastir import ESIK_CM, GEREKEN, duvara_uzaklik

TUR_BOYU_CM = DUZ1 + VIRAJ_BOYU + 50        # son kontrol noktasının yeri; buraya varmayan tur yarım sayılır
# noktalar: [((x, y), uygun mu)]
Ozet = namedtuple("Ozet", "tam uygun toplam ortalama en_cok tuttu noktalar")


def ozetle(sistem):
    yol = sum(math.dist(a, b) for a, b in zip(sistem.iz, sistem.iz[1:]))
    farklar = [(p, duvara_uzaklik(p, sistem.duvar.values())) for p in kontrol_noktalari()]
    noktalar = [(p, f <= ESIK_CM) for p, f in farklar]
    uygun = sum(iyi for _, iyi in noktalar)
    f = [d for _, d in farklar]
    return Ozet(yol >= TUR_BOYU_CM, uygun, len(f), sum(f) / len(f), max(f), uygun >= GEREKEN, noktalar)
