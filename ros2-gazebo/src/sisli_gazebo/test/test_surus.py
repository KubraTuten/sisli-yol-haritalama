"""Gazebo açmadan sürüş ve harita hesabını dener: python3 test_surus.py

Duvarlar çizgi parçası, araba kaymayan iki tekerlekli kabul edilir. Gazebo denemesinin yerine geçmez.
"""
import math
import random
import sys
import unittest
from pathlib import Path

PAKET = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(PAKET / "dugumler"), str(PAKET.parents[2] / "python")]
from ayar import Ayarlar  # noqa: E402
from benzetim import ENGEL_YERI, duvarlar, kontrol_noktalari, yana_kay  # noqa: E402
from cekirdek import ON, SAG, SOL, Sistem, paket_yaz  # noqa: E402
from ses_yankisi import gelis_acisi, yanki  # noqa: E402
from surus import Surus  # noqa: E402

ISIN, YARI, DT = 17, 0.14, 0.06
ADIM = 2 * YARI / (ISIN - 1)


def parcalar():
    d = [(a, b) for t in duvarlar().values() for a, b in zip(t, t[1:])]
    return d + [(yana_kay(ENGEL_YERI, 15), yana_kay(ENGEL_YERI, -15))]


def isin(parca, x, y, aci):
    """Santimetre, cekirdek.py eksenleri."""
    ux, uy, en = math.cos(aci), math.sin(aci), math.inf
    for (ax, ay), (bx, by) in parca:
        ex, ey = bx - ax, by - ay
        payda = ux * ey - uy * ex
        if abs(payda) < 1e-12:
            continue
        d = ((ax - x) * ey - (ay - y) * ex) / payda
        k = ((ax - x) * uy - (ay - y) * ux) / payda
        if d > 0 and -1e-9 <= k <= 1 + 1e-9:
            en = min(en, d)
    return en


def tur(tohum, sure=25):
    """Bir tur atar. (Sistem, viraj uyarısı sayısı, duvara en yakın mesafe, durma uzaklığı) döner."""
    r, ayar, parca = random.Random(tohum), Ayarlar(PAKET / "ayar/gazebo_ayarlari.ini"), parcalar()
    surus = Surus(ayar.hiz / 100, 0.15, ayar.pist_genislik / 100, ayar.yan_uzaklik / 100)
    s = Sistem(ayar)
    x, y, yon, v, w, aci = r.uniform(-1, 1), 0.0, math.pi / 2, 0.0, 0.0, 0.0
    mesafe, erken, en_yakin = [-1.0] * 3, 0, math.inf
    for no in range(1, int(sure / DT)):
        yer = (ON, SAG, ON, SOL)[no % 4]
        bakis = yon + {ON: 0, SAG: -math.pi / 2, SOL: math.pi / 2}[yer]
        uz = ayar.on_ileri if yer == ON else ayar.yan_uzaklik
        sx, sy = x + uz * math.cos(bakis), y + uz * math.sin(bakis)
        d = yanki([isin(parca, sx, sy, bakis - YARI + i * ADIM) / 100 for i in range(ISIN)], ADIM)
        cm = -1.0 if d is None else d * 100 + r.gauss(0, 0.3)
        if r.random() < 0.03:
            cm = r.choice([-1.0, r.uniform(5, 150)])
        mesafe[yer] = cm
        kizilotesi = int(isin(parca, x + 10 * math.cos(yon), y + 10 * math.sin(yon), yon) < 20)
        ayar.hiz = v * 100
        if (v > 0) != s.hareket:
            (s.basla if v > 0 else s.dur)(no * DT)
        s.satir_isle(paket_yaz(no, int(no * DT * 1000), yer, mesafe, aci, math.degrees(w), 1, kizilotesi), no * DT)
        olcum = math.inf if cm < 0 else cm / 100
        surus.on_olcum(olcum) if yer == ON else surus.yan_olcum("sag" if yer == SAG else "sol", olcum)
        v, w = surus.adim(DT, w + r.gauss(0, 0.003), s.guvenli_hiz, bool(kizilotesi))
        erken += s.uyari and x > -95        # ön sensörün engele 35 cm'den çok yolu varken uyarı
        for i in range(24):                 # duvara en yakın mesafe, gövde merkezinden
            en_yakin = min(en_yakin, isin(parca, x, y, i * math.pi / 12))
        x += v * DT * 100 * math.cos(yon + w * DT / 2)
        y += v * DT * 100 * math.sin(yon + w * DT / 2)
        yon += w * DT
        aci += math.degrees(w * DT) + r.uniform(-0.01, 0.01)
        if surus.durdu:
            break
    return s, erken, en_yakin, isin(parca, x + 10 * math.cos(yon), y + 10 * math.sin(yon), yon), (x, y)


def uygun_nokta(s):
    """Kontrol noktalarından kaçı haritadaki duvara 5 cm'den yakın."""
    sys.path.insert(0, str(PAKET.parents[2] / "test"))
    from olcum_karsilastir import duvara_uzaklik
    return sum(duvara_uzaklik(p, s.duvar.values()) <= 5 for p in kontrol_noktalari())


class Testler(unittest.TestCase):
    def test_gelis_acisi(self):
        dik = [0.2 / math.cos(i * ADIM) for i in range(2)]
        self.assertLess(gelis_acisi(*dik, ADIM), 3)
        self.assertAlmostEqual(gelis_acisi(1.0, math.sin(math.pi / 4) / math.sin(3 * math.pi / 4 - 0.01), 0.01), 45, delta=1)

    def test_yanki(self):
        self.assertIsNone(yanki([math.inf] * 5, 0.02))
        self.assertAlmostEqual(yanki([0.3 / math.cos((i - 2) * 0.02) for i in range(5)], 0.02), 0.3, places=3)

    def test_turlar(self):
        for tohum in range(1, 11):
            with self.subTest(tohum=tohum):
                s, erken, en_yakin, kalan, _ = tur(tohum)
                self.assertGreater(kalan, 5)
                self.assertLess(kalan, 25)          # engelin önünde durdu
                self.assertGreater(en_yakin, 9)     # gövde duvara değmedi
                self.assertTrue(s.uyari)
                self.assertEqual(erken, 0)          # virajda boş yere uyarı yok
                self.assertGreaterEqual(uygun_nokta(s), 8)


if __name__ == "__main__":
    unittest.main()
