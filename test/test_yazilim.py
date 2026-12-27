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
from birlestir import birlestir, hizi_duzelt, turlari_oku
from cekirdek import ON, SAG, SOL, YER_OLAYI, Sistem, denetim, guvenli_hiz, paket_oku, paket_yaz
from kalibrasyon import hiz_hesapla
from olcum_karsilastir import duvara_uzaklik


def ayarlar():
    """Testler, cumartesi değişecek ayarlardan etkilenmesin diye değerler sabitlenir."""
    a = Ayarlar()
    a.hiz, a.yan_uzaklik, a.yan_ileri, a.on_ileri = 25, 5, 0, 10
    a.jiro_yon, a.jiro_olcek, a.duzeltme = 1, 1.0, [0, 0, 0]
    a.pist_genislik, a.sensor_sayisi, a.yan_en_fazla, a.uyari_esik = 40, 3, 60, 30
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
        self.assertEqual(p.kizilotesi, -1)
        eski = "SIS,1,60,0,90.0,-1.0,-1.0,0.00,0.00,1"      # KY-032'den önceki kayıtlar da okunur
        self.assertEqual(paket_oku(f"{eski}*{denetim(eski):02X}").kizilotesi, -1)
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
        a.sensor_sayisi = 2
        s = tur(a)
        self.assertGreater(len(s.duvar[SOL]), 10)
        self.assertGreaterEqual(uygun_nokta(s), 8)

    def test_tek_sensor_harita(self):
        """Sensör sağdayken iki duvar da çizilir, ön için hiçbir şey söylenmez."""
        for tohum in range(10):
            a = ayarlar()
            a.sensor_sayisi = 1
            s = tur(a, tohum=tohum)
            self.assertGreaterEqual(uygun_nokta(s), 8)
            self.assertEqual(s.engel_sayisi, 1)      # yalnızca sondaki engelde, KY-032'den
            self.assertFalse(s.on_olculuyor)

    def test_tek_sensor_uyari(self):
        """Sensör öne taşınınca engel uyarısı çalar, duvar eklenmez; yana dönünce susar."""
        a = ayarlar()
        a.sensor_sayisi = 1
        araba, s = SanalAraba(a, yanlis_orani=0, kayip_orani=0), Sistem(a)
        araba.komut("ONDE")
        s.sensor_yeri(ON, 0)
        s.basla(0)
        for _ in range(20):
            s.satir_isle(araba.sonraki()[0], araba.t)
        self.assertTrue(s.on_olculuyor)
        self.assertFalse(s.uyari)
        araba.engel_konumu, giris = araba.s + a.on_ileri + 20, araba.t
        while not s.uyari and araba.t < giris + 2:
            s.satir_isle(araba.sonraki()[0], araba.t)
        self.assertLessEqual(araba.t - giris, 0.45)
        self.assertAlmostEqual(s.on_mesafe, 20, delta=2)
        self.assertEqual(s.duvar, {SAG: [], SOL: []})
        s.sensor_yeri(SAG, araba.t)
        self.assertFalse(s.uyari or s.on_olculuyor)

    def test_iki_tur_birlesir(self):
        """Tek kayıtta iki tur: biri sağda, biri solda, hızları farklı. Yalnızca ölçülen duvarlar birleşir."""
        for tohum in range(6):
            a = ayarlar()
            a.sensor_sayisi = 1
            with tempfile.TemporaryDirectory() as k:
                yol = Path(k) / "tur.csv"
                yollar = []
                with open(yol, "w", encoding="utf-8") as dosya:
                    s = Sistem(a, dosya)
                    araba = SanalAraba(a, tohum=tohum)
                    for yer, hiz in ((SAG, 22.0), (SOL, 28.0)):
                        araba.gercek_hiz = hiz
                        s.sensor_yeri(yer, araba.t)          # ekrandaki sıra: O, R, BOŞLUK
                        araba.komut(YER_OLAYI[yer])
                        self.assertEqual(s.yeni_tur_gerekli, yer == SOL)
                        s.sifirla(araba.t)
                        araba.komut("SIFIRLA")
                        self.assertFalse(s.yeni_tur_gerekli)
                        for i in range(2000):
                            if i == 20:
                                araba.komut("BASLA")
                                s.basla(araba.t)
                            satir, bilgi = araba.sonraki()
                            if satir:
                                s.satir_isle(satir, araba.t)
                            if bilgi:
                                s.dur(araba.t)
                                break
                        yollar.append(araba.s)
                turlar = turlari_oku(yol, a)
                self.assertEqual([t.taraf for t in turlar], [SAG, SOL])
                duzeltilmis = [hizi_duzelt(t, y, a) for t, y in zip(turlar, yollar)]
            for (_, hiz), gercek in zip(duzeltilmis, (22, 28)):
                self.assertAlmostEqual(hiz, gercek, delta=1)
            harita = birlestir(duzeltilmis[0][0], duzeltilmis[1][0], a)
            self.assertGreaterEqual(uygun_nokta(harita), 8)
            # Sağ duvar turunda hesaplanan sol duvar birleşik haritaya girmemeli
            self.assertEqual(harita.duvar[SOL], duzeltilmis[1][0].duvar)

    def test_yalniz_kizilotesi(self):
        """Yalnızca KY-032 ve jiroskop: yol çizilir, duvar ve santimetre uydurulmaz, uyarı çalar."""
        for tohum in range(10):
            a = ayarlar()
            a.sensor_sayisi = 0
            s = tur(a, tohum=tohum)
            self.assertEqual(s.duvar, {SAG: [], SOL: []})
            self.assertIsNone(s.on_mesafe)
            self.assertFalse(s.on_olculuyor)
            self.assertTrue(s.uyari)
            self.assertEqual(s.engel_sayisi, 1)      # virajda boş yere çalmaz
            self.assertLess(abs(s.donus - 90), 15)
            self.assertGreater(len(s.iz), 100)

    def test_dort_sensor(self):
        """Üç HC-SR04 ve kızılötesi birlikte: iki duvar da ölçülür, öndeki iki sensör de tek başına uyarır."""
        for tohum in range(10):
            a = ayarlar()
            s = tur(a, tohum=tohum)
            self.assertIsNone(s.hesaplanan_duvar)
            self.assertTrue(s.on_olculuyor and s.kizilotesi_var)
            self.assertGreaterEqual(uygun_nokta(s), 8)
            self.assertTrue(s.uyari)
        for on, kizilotesi in ((20, 0), (-1, 1)):       # yalnızca HC-SR04 görür / yalnızca kızılötesi görür
            s = Sistem(ayarlar())
            for no in range(1, 9):
                s.satir_isle(paket_yaz(no, no * 60, (ON, SAG, ON, SOL)[no % 4], [on, 15, 15], 0, 0, 1, kizilotesi), no * 0.06)
            self.assertTrue(s.uyari)

    def test_kizilotesi_titreme(self):
        """Tek paketlik titreme uyarıyı ne açar ne kapatır."""
        s = Sistem(ayarlar())
        durumlar = []
        for no, k in enumerate([0, 1, 0, 1, 1, 0, 1, 0, 0, 0], 1):
            s.satir_isle(paket_yaz(no, no * 60, -1, [-1, -1, -1], 0, 0, 1, k), no * 0.06)
            durumlar.append(s.uyari)
        self.assertEqual(durumlar, [False] * 4 + [True] * 5 + [False])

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
