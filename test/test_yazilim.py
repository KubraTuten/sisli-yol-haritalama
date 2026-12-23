"""Donanımsız yazılım testleri: python test_yazilim.py"""
import math
import sys
import tempfile
import time
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(KOK / "python"), str(KOK / "test")]

from ayar import Ayarlar, VARSAYILAN_YOL, deger_yaz
from baglanti import KablosuzKaynak, KayitKaynagi, kayit_suresi
from benzetim import BenzetimSunucusu, SanalAraba, kontrol_noktalari
from cekirdek import ON, SAG, SOL, Sistem, guvenli_hiz, paket_oku, paket_yaz
from kalibrasyon import hiz_hesapla
from olcum_karsilastir import duvara_uzaklik


def ayarlar():
    """Testler, cumartesi değişecek ayarlardan etkilenmesin diye değerler sabitlenir."""
    a = Ayarlar()
    a.hiz, a.yan_uzaklik, a.yan_ileri, a.on_ileri = 25, 5, 0, 10
    a.jiro_yon, a.jiro_olcek, a.duzeltme = 1, 1.0, [0, 0, 0]
    a.pist_genislik, a.sol_var, a.yan_en_fazla, a.uyari_esik = 40, True, 60, 30
    a.tepki, a.yavaslama, a.en_uzun_algilama = 0.3, 0.5, 100
    return a


def tur(ayar, **secenek):
    """Sanal bir turu bekletmeden sonuna kadar oynatır."""
    araba, sistem = SanalAraba(ayar, **secenek), Sistem(ayar)
    for i in range(2000):
        if i == 30:
            araba.komut("BASLA")
            sistem.basla(araba.t)
        satir, bilgi = araba.sonraki()
        if satir:
            sistem.satir_isle(satir, araba.t)
        if bilgi:
            sistem.dur(araba.t)
            return sistem
    raise AssertionError("tur bitmedi")


def uygun_nokta(sistem):
    return sum(duvara_uzaklik(p, sistem.duvar.values()) <= 5 for p in kontrol_noktalari())


class Testler(unittest.TestCase):
    def test_paket(self):
        satir = paket_yaz(7, 1234, SAG, [12.3, -1, 45.6], 89.5, -3.2, 1)
        p = paket_oku(satir + "\r\n")
        self.assertEqual((p.no, p.ms, p.yeni, p.mesafe, p.aci), (7, 1234, SAG, (12.3, -1, 45.6), 89.5))
        self.assertIsNone(paket_oku(satir.replace("12.3", "12.4")))
        for bozuk in ("", "SIS,", "SIS,*", "ets Jul 29 2019", satir[:20]):
            self.assertIsNone(paket_oku(bozuk))

    def test_guvenli_hiz_plandaki_ornekler(self):
        self.assertAlmostEqual(guvenli_hiz(3000, 2.5, 3.4), 8.1, delta=0.05)
        self.assertAlmostEqual(guvenli_hiz(30, 0.3, 0.5), 0.42, delta=0.005)

    def test_kayip_ve_yeniden_acilma(self):
        s = Sistem(ayarlar())
        for no in (1, 2, 5, 4, 5):
            s.satir_isle(paket_yaz(no, no * 60, ON, [90, -1, -1], 0, 0, 1), no)
        self.assertEqual((s.alinan, s.kayip), (3, 2))
        s.satir_isle(paket_yaz(6, 100000, ON, [90, -1, -1], 40, 0, 1), 6)
        s.satir_isle(paket_yaz(1, 900, ON, [90, -1, -1], 0, 0, 2), 7)
        self.assertAlmostEqual(s.donus, 40)      # ESP32 yeniden açılınca yön korunur
        self.assertEqual(s.kayip, 2)

    def test_uyari(self):
        """Engel her an girebilir: 10 denemede uyarı, en geç 0,5 saniye. Tek yanlış yankıda uyarı yok."""
        s = Sistem(ayarlar())
        s.satir_isle(paket_yaz(1, 60, ON, [90, -1, -1], 0, 0, 1), 0)
        s.satir_isle(paket_yaz(2, 120, ON, [10, -1, -1], 0, 0, 1), 0)
        s.satir_isle(paket_yaz(3, 180, ON, [90, -1, -1], 0, 0, 1), 0)
        self.assertFalse(s.uyari)
        gecikmeler = []
        for deneme in range(10):
            a = ayarlar()
            araba, s = SanalAraba(a, tohum=deneme, yanlis_orani=0), Sistem(a)
            for i in range(200):
                if i == 40 + deneme:
                    self.assertFalse(s.uyari)
                    araba.engel_konumu, giris = a.on_ileri + 20, araba.t
                satir, _ = araba.sonraki()
                if satir:
                    s.satir_isle(satir, araba.t)
                if s.uyari:
                    gecikmeler.append(araba.t - giris)
                    break
        print(f"\nUyarı: 10 denemede {len(gecikmeler)}, en geç {max(gecikmeler):.2f} saniye "
              "(ekran ve hoparlör gecikmesi hariç)")
        self.assertEqual(len(gecikmeler), 10)
        self.assertLessEqual(max(gecikmeler), 0.45)

    def test_harita_ve_viraj(self):
        print()
        for hata in (0.0, 0.03, 0.05, 0.10):
            sonuc = [tur(ayarlar(), tohum=t, hiz_hatasi=hata) for t in range(10)]
            nokta = [uygun_nokta(s) for s in sonuc]
            aci = max(abs(s.donus - 90) for s in sonuc)
            print(f"Hız hatası %{100 * hata:.0f}: 10 turda uygun nokta en az {min(nokta)}/10, "
                  f"en büyük açı hatası {aci:.1f} derece")
            if hata <= 0.03:
                self.assertGreaterEqual(min(nokta), 8)
            self.assertLessEqual(aci, 15)

    def test_iki_sensor(self):
        a = ayarlar()
        a.sol_var = False
        s = tur(a)
        self.assertGreater(len(s.duvar[SOL]), 10)
        self.assertGreaterEqual(uygun_nokta(s), 8)

    def test_virajda_uyari_calmaz(self):
        """Önerilen pistte uyarı yalnızca sondaki engelde çalmalı."""
        self.assertEqual([tur(ayarlar(), tohum=t).engel_sayisi for t in range(10)], [1] * 10)

    def test_kablosuz_yol(self):
        a = ayarlar()
        sunucu = BenzetimSunucusu(a)
        kaynak, s = KablosuzKaynak(sunucu.adres, sunucu.kapi), Sistem(a)
        time.sleep(3)
        for an, satir in kaynak.oku():
            s.satir_isle(satir, an)
        kaynak.kapat()
        sunucu.kapat()
        self.assertGreater(s.alinan / 3, 5)
        self.assertLess(s.kayip_yuzde, 15)

    def test_kayit_yeniden_oynar(self):
        """Tur dosyaya yazılıp yeniden oynatılınca aynı noktalar çıkmalı."""
        with tempfile.TemporaryDirectory() as k:
            yol = Path(k) / "tur.csv"
            araba = SanalAraba(ayarlar())
            araba.t = 5000                       # bilgisayar saatinin büyük değerle başladığı durum
            with open(yol, "w", encoding="utf-8") as dosya:
                ilk = Sistem(ayarlar(), dosya)
                araba.komut("BASLA")
                ilk.basla(araba.t)
                for _ in range(50):
                    satir, _ = araba.sonraki()
                    if satir:
                        ilk.satir_isle(satir, araba.t)
            kaynak, ikinci = KayitKaynagi(yol), Sistem(ayarlar())
            time.sleep(3.5)
            for an, satir in kaynak.oku():
                if satir == "OLAY,BASLA":
                    ikinci.basla(an)
                else:
                    ikinci.satir_isle(satir, an)
            self.assertGreater(len(ilk.duvar[SAG]), 3)
            self.assertEqual(ikinci.duvar, ilk.duvar)

    def test_kayit_suresi(self):
        """Yalnızca son turun hareketli süresi sayılır."""
        with tempfile.TemporaryDirectory() as k:
            yol = Path(k) / "tur.csv"
            yol.write_text("10;OLAY;BASLA\n13;OLAY;DUR\n14;OLAY;SIFIRLA\n20;OLAY;BASLA\n"
                           "24;PAKET;x\n28;OLAY;DUR\n40;PAKET;x\n", encoding="utf-8")
            self.assertAlmostEqual(kayit_suresi(yol), 8)

    def test_elle_itme(self):
        """Hız tur içinde %10 oynasa da tur süresiyle düzeltince 10 noktanın 8'i tutmalı."""
        for tohum in range(10):
            a = ayarlar()
            araba, satirlar, kalkis = SanalAraba(a, tohum=tohum, hiz_hatasi=0), [], None
            for i in range(2000):
                if i == 30:
                    araba.komut("BASLA")
                    kalkis = araba.t
                araba.gercek_hiz = 23 * (1 + 0.1 * math.sin(tohum + araba.t * 1.5))
                satir, bilgi = araba.sonraki()
                satirlar.append((satir, araba.t))
                if bilgi:
                    break
            a.hiz = araba.s / (araba.t - kalkis)
            s = Sistem(a)
            for i, (satir, an) in enumerate(satirlar):
                if i == 30:
                    s.basla(an)
                if satir:
                    s.satir_isle(satir, an)
            self.assertGreaterEqual(uygun_nokta(s), 8)

    def test_hiz_kalibrasyonu(self):
        olcum = [(i * 0.12, 150.0) for i in range(10)]
        olcum += [(1.2 + i * 0.12, 150 - 24 * i * 0.12) for i in range(45)]
        olcum[30] = (olcum[30][0], 300.0)
        self.assertAlmostEqual(hiz_hesapla(olcum), 24, delta=0.3)
        self.assertIsNone(hiz_hesapla([(i, 100) for i in range(20)]))

    def test_ayar_yazma(self):
        with tempfile.TemporaryDirectory() as k:
            yol = Path(k) / "ayarlar.ini"
            yol.write_text(VARSAYILAN_YOL.read_text(encoding="utf-8"), encoding="utf-8")
            deger_yaz("hiz_cm_s", 31.5, yol)
            deger_yaz("yon", -1, yol)
            a = Ayarlar(yol)
            self.assertEqual((a.hiz, a.jiro_yon), (31.5, -1))
            self.assertIn("# Arabanın sabit hızı", yol.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
