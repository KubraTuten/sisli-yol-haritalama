"""Cumartesi ölçümleri. Sorulara cevap verin, sonucu ayarlar.ini dosyasına kendisi yazar.

  python kalibrasyon.py          kablosuz ağ
  python kalibrasyon.py --seri   USB kablosu
"""
import argparse
import time
from statistics import mean, median

from ayar import AyarHatasi, Ayarlar, deger_yaz
from baglanti import KablosuzKaynak, SeriKaynak
from cekirdek import ON, SAG, SOL, paket_oku

ADLAR = {ON: "ön", SAG: "sağ", SOL: "sol"}
ANAHTAR = {ON: "on_cm", SAG: "sag_cm", SOL: "sol_cm"}


def hiz_hesapla(olcumler):
    """(saniye, ön mesafe) listesinden hız. Kalkış ve duruş kısımları atılır."""
    if len(olcumler) < 8:
        return None
    ilk = median(d for _, d in olcumler[:5])
    son = min(d for _, d in olcumler)
    secilen = [(t, d) for t, d in olcumler if son + 5 < d < ilk - 10]
    for _ in range(2):                      # ikinci geçişte çizgiden uzak ölçümler atılır
        if len(secilen) < 5:
            return None
        t0, d0 = mean(t for t, _ in secilen), mean(d for _, d in secilen)
        payda = sum((t - t0) ** 2 for t, _ in secilen)
        if payda == 0:
            return None
        egim = sum((t - t0) * (d - d0) for t, d in secilen) / payda
        fark = [(abs(d - d0 - egim * (t - t0)), t, d) for t, d in secilen]
        sinir = max(3, 3 * median(f for f, _, _ in fark))
        secilen = [(t, d) for f, t, d in fark if f <= sinir]
    return -egim if egim < 0 else None


def sayi_sor(soru):
    while True:
        cevap = input(soru).strip().replace(",", ".")
        if cevap == "":
            return None
        try:
            return float(cevap)
        except ValueError:
            print("Sayı yazın ya da boş bırakıp Enter'a basın.")


def kaydet_sor(ad, deger):
    if input(f"{ad} = {deger} ayarlar.ini dosyasına yazılsın mı? (e/h) ").strip().lower().startswith("e"):
        deger_yaz(ad, deger)
        print("Yazıldı.")


class Kalibrasyon:
    def __init__(self, kaynak, ayar):
        self.kaynak = kaynak
        self.tek = ayar.tek_sensor
        self.takili = {0: (), 1: (SAG,), 2: (ON, SAG), 3: (ON, SAG, SOL)}[ayar.sensor_sayisi]
        self.on = SAG if self.tek else ON     # tek sensör öne çevrilse de SAG kanalından gelir

    def topla(self, saniye, bitir=None):
        """Belirtilen süre boyunca gelen paketleri toplar."""
        self.kaynak.oku()                   # eski birikmişleri at
        paketler, bitis = [], time.monotonic() + saniye
        while time.monotonic() < bitis:
            for _, satir in self.kaynak.oku():
                p = paket_oku(satir)
                if p:
                    paketler.append(p)
                    if bitir and bitir(paketler):
                        return paketler
            time.sleep(0.02)
        if not paketler:
            print("VERİ GELMİYOR.", self.kaynak.hata or "ESP32 açık mı, laptop SisliYol ağında mı?")
        return paketler

    def izle(self):
        for _ in range(20):
            paketler = self.topla(0.5)
            if not paketler:
                return
            p = paketler[-1]
            print("   ".join(f"{'sensör' if self.tek else ADLAR[i]}: {'yankı yok' if p.mesafe[i] < 0 else f'{p.mesafe[i]:.1f} cm'}"
                             for i in self.takili) + ("" if p.kizilotesi < 0 else f"   kızılötesi: {'ENGEL' if p.kizilotesi else 'yol açık'}")
                  + f"   açı: {p.aci:.1f}°   jiroskop durumu: {p.durum}")

    def mesafe(self):
        if not self.takili:
            print("HC-SR04 yok. Kızılötesi sensör mesafe ölçmez, bu adımı atlayın.")
            return
        if self.tek:
            s = SAG
        else:
            secim = input("Hangi sensör? 1 ön, 2 sağ, 3 sol: ").strip()
            if secim not in [str(i + 1) for i in self.takili]:
                return
            s = int(secim) - 1
        farklar = []
        for _ in range(3):
            gercek = sayi_sor("Düz bir kartonu sensörün tam karşısına koyun. Cetvelle mesafe (cm, bitirmek için boş): ")
            if gercek is None:
                break
            degerler = [p.mesafe[s] for p in self.topla(4) if p.yeni == s and p.mesafe[s] >= 0]
            if len(degerler) < 5:
                print("Yeterli yankı gelmedi. Kartonu sensöre dik tutun.")
                continue
            okunan = median(degerler)
            farklar.append(gercek - okunan)
            print(f"Sensör {okunan:.1f} cm okudu, cetvel {gercek:.1f} cm. Fark {gercek - okunan:+.1f} cm")
        if farklar:
            kaydet_sor(ANAHTAR[s], round(mean(farklar), 1))

    def jiroskop(self):
        print("Arabayı düz bir kenara dayayın, oynatmayın.")
        input("Hazırsa Enter: ")
        once = self.topla(1)
        if not once:
            return
        if once[-1].durum != 1:
            print("Jiroskop hazır değil. Arabayı oynatmadan ESP32'nin EN düğmesine basın, 5 saniye bekleyin.")
            return
        input("Arabayı SOLA tam 90 derece çevirip aynı kenara dik dayayın, sonra Enter: ")
        sonra = self.topla(1)
        if not sonra:
            return
        aci = median(p.aci for p in sonra) - median(p.aci for p in once)
        print(f"Jiroskop {aci:+.1f} derece ölçtü.")
        if not 60 < abs(aci) < 120:
            print("90 dereceden çok uzak. Jiroskop kartı düz takılı mı? Yeniden deneyin.")
            return
        kaydet_sor("yon", 1 if aci > 0 else -1)
        kaydet_sor("olcek", round(90 / abs(aci), 3))

    def hiz_sensorle(self):
        if not self.takili:
            print("HC-SR04 yok. Hız için 5. seçimi (kronometre) kullanın.")
            return
        if self.tek:
            print("Tek sensörü önce arabanın ÖNÜNE taşıyın, kablosunu değiştirmeyin.")
        print("Arabayı bir duvardan yaklaşık 150 cm uzağa, duvara dik bakacak şekilde koyun.\n"
              "Araba duvara doğru gider. Duvara 20 cm kala elinizle durdurun.")
        hizlar = []
        for tur in range(1, 6):
            if input(f"Deneme {tur}/5. Enter'a basın, sonra arabayı bırakın (bitirmek için q): ").strip().lower() == "q":
                break

            def yaklasti(paketler):
                on = [p.mesafe[self.on] for p in paketler if p.yeni == self.on][-3:]
                return len(on) == 3 and all(0 <= d < 25 for d in on)
            olcum = [(p.ms / 1000, p.mesafe[self.on]) for p in self.topla(20, yaklasti)
                     if p.yeni == self.on and p.mesafe[self.on] >= 0]
            hiz = hiz_hesapla(olcum)
            if hiz is None:
                print("Hız hesaplanamadı. Duvar düz mü, araba duvara dik mi gidiyor?")
                continue
            hizlar.append(hiz)
            print(f"Hız: {hiz:.1f} cm/sn")
        self._hiz_bitir(hizlar)

    def hiz_kronometre(self):
        yol = sayi_sor("Ölçülen yol kaç cm? ")
        if not yol:
            return
        hizlar = []
        for tur in range(1, 6):
            sure = sayi_sor(f"Deneme {tur}/5, süre kaç saniye? (bitirmek için boş) ")
            if not sure or sure <= 0:
                break
            hizlar.append(yol / sure)
        self._hiz_bitir(hizlar)

    @staticmethod
    def _hiz_bitir(hizlar):
        if not hizlar:
            return
        ort = mean(hizlar)
        oynama = 100 * max(abs(h - ort) for h in hizlar) / ort
        print(f"Ortalama hız {ort:.1f} cm/sn, en büyük sapma %{oynama:.0f}")
        if oynama > 5:
            print("Hız turdan tura çok değişiyor. Pili kontrol edin ya da arabayı iple sabit tempoda çekin.")
        kaydet_sor("hiz_cm_s", round(ort, 1))


def main():
    a = argparse.ArgumentParser(description="Kalibrasyon")
    a.add_argument("--seri", action="store_true", help="USB kablosu ile bağlan")
    secim = a.parse_args()
    try:
        ayar = Ayarlar()
    except AyarHatasi as hata:
        raise SystemExit(str(hata))
    kaynak = SeriKaynak(ayar.seri_port) if secim.seri else KablosuzKaynak(ayar.adres, ayar.kapi)
    k = Kalibrasyon(kaynak, ayar)
    isler = {"1": k.izle, "2": k.mesafe, "3": k.jiroskop, "4": k.hiz_sensorle, "5": k.hiz_kronometre}
    while True:
        secilen = input("\n1 Sensörleri izle\n2 Mesafe sensörünü cetvelle karşılaştır\n3 Jiroskop: 90 derece testi\n"
                        "4 Hız: öne bakan sensörle otomatik\n5 Hız: kronometreyle\n0 Çıkış\nSeçim: ").strip()
        if secilen == "0":
            kaynak.kapat()
            return
        if secilen in isler:
            isler[secilen]()


if __name__ == "__main__":
    main()
