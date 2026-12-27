"""İki turu tek haritada birleştirir: sağ duvar bir turdan, sol duvar diğer turdan alınır.

  python birlestir.py --yol 193        iki turda da araba 193 cm gittiyse

Turlar kayitlar klasöründen okunur. İkisi aynı kayıtta da olabilir, ayrı kayıtlarda da.
Her turun hızı kendi süresinden bulunur: hız = yol ÷ süre.
İki tur da aynı başlangıç çizgisinden, aynı yöne bakarak başlamış olmalı.
"""
import argparse
import copy
from collections import namedtuple
from pathlib import Path

from ayar import AyarHatasi, Ayarlar
from baglanti import kayit_satirlari
from cekirdek import OLAY_YERI, SAG, SOL, Sistem

KAYITLAR = Path(__file__).resolve().parent / "kayitlar"
EN_KISA_TUR_S = 2       # bundan kısa olanlar deneme sayılır
Tur = namedtuple("Tur", "dosya no taraf sure donus duvar iz")


def turlari_oku(yol, ayar, hizlar=None):
    """Kayıttaki turları bekletmeden yeniden oynatır. hizlar: {tur numarası: cm/sn}"""
    ayar = copy.copy(ayar)
    s, no, turlar = Sistem(ayar), 1, []
    varsayilan = ayar.hiz

    def bitir():
        if s.sure >= EN_KISA_TUR_S and s.tur_yeri in (SAG, SOL) and s.duvar[s.tur_yeri]:
            turlar.append(Tur(Path(yol), no, s.tur_yeri, s.sure, s.donus, s.duvar[s.tur_yeri], s.iz))

    ayar.hiz = (hizlar or {}).get(no, varsayilan)
    for an, tur, icerik in kayit_satirlari(yol):
        if tur == "PAKET":
            s.satir_isle(icerik, an)
        elif icerik == "SIFIRLA":
            bitir()
            s.sifirla(an)
            no += 1
            ayar.hiz = (hizlar or {}).get(no, varsayilan)
        elif icerik == "BASLA":
            s.basla(an)
        elif icerik == "DUR":
            s.dur(an)
        elif icerik in OLAY_YERI:
            s.sensor_yeri(OLAY_YERI[icerik], an)
    bitir()
    return turlar


def hizi_duzelt(tur, yol_cm, ayar):
    """Turu, gidilen yol ve kendi süresinden bulunan hızla yeniden hesaplar."""
    hiz = yol_cm / tur.sure
    return next(t for t in turlari_oku(tur.dosya, ayar, {tur.no: hiz}) if t.no == tur.no), hiz


def birlestir(sag, sol, ayar):
    """Yalnızca ölçülen duvarları içeren harita."""
    s = Sistem(copy.copy(ayar))
    s.duvar = {SAG: sag.duvar, SOL: sol.duvar}
    s.iz = sag.iz
    s.x, s.y = sag.iz[-1]
    s.yon = 90.0 + sag.donus
    s.sure = sag.sure
    return s


def sec(turlar, ad):
    """En yeni tur varsayılandır; istenirse listeden başka tur seçilir."""
    print(f"\n{ad} duvar için turlar:")
    for i, t in enumerate(turlar, 1):
        print(f"  {i}. {t.dosya.name}, {t.no}. tur: {t.sure:.1f} sn, dönüş {t.donus:+.0f}°"
              + ("   <- en yeni" if i == len(turlar) else ""))
    while True:
        cevap = input("Numara (en yenisi için boş bırakıp Enter): ").strip()
        if cevap == "":
            return turlar[-1]
        if cevap.isdigit() and 1 <= int(cevap) <= len(turlar):
            return turlar[int(cevap) - 1]


def main():
    a = argparse.ArgumentParser(description="İki turu tek haritada birleştirir")
    a.add_argument("--yol", type=float, metavar="CM", help="her turda gidilen yol")
    secim = a.parse_args()
    try:
        ayar = Ayarlar()
    except AyarHatasi as hata:
        raise SystemExit(str(hata))
    if not ayar.tek_sensor:
        raise SystemExit("Birleştirme tek HC-SR04 içindir. ayarlar.ini: sensor_sayisi = 1 olmalı.")
    turlar = [t for yol in sorted(KAYITLAR.glob("tur_*.csv"))[-20:] for t in turlari_oku(yol, ayar)]
    taraflar = {k: [t for t in turlar if t.taraf == k] for k in (SAG, SOL)}
    for k, ad in ((SAG, "SAĞDA"), (SOL, "SOLDA")):
        if not taraflar[k]:
            raise SystemExit(f"Sensör {ad} iken atılmış tur bulunamadı. Harita ekranında yer O tuşuyla seçilir.")
    yol = secim.yol
    while not yol or yol <= 0:
        try:
            yol = float(input("Araba bir turda kaç cm gitti (durma çizgisi, örneğin 193)? ").replace(",", "."))
        except ValueError:
            print("Sayı yazın.")
    sonuc = []
    for k, ad in ((SAG, "Sağ"), (SOL, "Sol")):
        tur, hiz = hizi_duzelt(sec(taraflar[k], ad), yol, ayar)
        print(f"{ad} duvar turu: {tur.sure:.1f} saniye, hız {hiz:.1f} cm/sn")
        sonuc.append(tur)
    fark = abs(sonuc[0].donus - sonuc[1].donus)
    if fark > 10:
        print(f"UYARI: iki turun dönüşü {fark:.0f}° farklı. Araba ikisinde de düz ileri bakarak başladı mı?")

    from harita import Ekran
    from baglanti import _Kaynak
    ekran = Ekran(birlestir(*sonuc, ayar), _Kaynak(), birlesik=True)
    ekran.haritayi_yaz()
    ekran.pencere.mainloop()


if __name__ == "__main__":
    main()
