"""Canlı harita ekranı.

  python harita.py --benzetim              donanımsız deneme
  python harita.py                         kablosuz ağ (önce SisliYol ağına bağlanın)
  python harita.py --seri                  USB kablosu (yedek)
  python harita.py --kayit DOSYA           eski bir turu yeniden oynat
  python harita.py --kayit DOSYA --hiz 23  aynı turu başka hız değeriyle çiz
  python harita.py --kayit DOSYA --yol 193 hızı o turun süresinden bul (araba 193 cm gittiyse)
"""
import argparse
import csv
import math
import time
from datetime import datetime
from pathlib import Path

try:
    import tkinter as tk
except ImportError:
    raise SystemExit("tkinter bulunamadı. Python'u python.org adresinden kurun "
                     "(Linux: sudo apt install python3-tk).")

from ayar import AyarHatasi, Ayarlar
from baglanti import KablosuzKaynak, KayitKaynagi, SeriKaynak, kayit_suresi
from cekirdek import OLAY_YERI, ON, SAG, SOL, YER_OLAYI, Sistem
from ses import UyariSesi

KLASOR = Path(__file__).resolve().parent
ZEMIN, PANEL, IZGARA = "#0f1c2e", "#182a42", "#22364f"
YAZI, SOLUK, YESIL, KIRMIZI, SARI = "#eef4f8", "#9db2c4", "#2ec4b6", "#e5383b", "#ffb703"
RENK = {SAG: "#2ec4b6", SOL: "#ffb703"}
JIRO_DURUMU = {0: ("jiroskop YOK", KIRMIZI), 1: ("hazır", YESIL),
               2: ("ölçü alıyor, arabayı oynatmayın", SARI),
               3: ("araba kıpırdadı, K'ye basın", KIRMIZI)}
KARE_MS = 50
TUSLAR = ("BOŞLUK  araba kalktı / durdu\nR  yeni tur (haritayı temizle)\nI  işaret koy (viraj testi)\n"
          "H  haritayı dosyaya yaz\nO  HC-SR04'ün yeri: sağ / sol / ön\nK  jiroskopu yeniden ölç\nS  sesi dene\nF11  tam ekran     ESC  çıkış")


class Ekran:
    def __init__(self, sistem, kaynak, benzetim=False, birlesik=False):
        self.birlesik = birlesik            # iki turdan birleştirilmiş, duran harita
        self.sistem, self.kaynak, self.benzetim = sistem, kaynak, benzetim
        self.ses = UyariSesi()
        self.ses_denemesi_bitis = 0
        self.mesaj, self.mesaj_bitis = "", 0
        self.kareler = []
        self.acik = True
        self.son_bosluk = -10.0

        p = self.pencere = tk.Tk()
        p.title("Sisli havada yol haritalandırma")
        p.configure(bg=ZEMIN)
        p.geometry("1180x720")
        p.minsize(900, 640)
        self.panel = tk.Frame(p, bg=PANEL, width=330)
        self.panel.pack(side="right", fill="y")
        self.panel.pack_propagate(False)
        self.tuval = tk.Canvas(p, bg=ZEMIN, highlightthickness=0)
        self.tuval.pack(side="left", fill="both", expand=True)
        self._paneli_kur()

        self.tuslar = {" ": self.basla_dur, "r": self.yeni_tur, "i": self.isaret, "ı": self.isaret,
                       "h": self.haritayi_yaz, "o": self.sensor_tasi, "k": self.kalibre, "s": self.ses_dene}
        p.bind("<Key>", self._tus)
        p.bind("<F11>", lambda _: p.attributes("-fullscreen", not p.attributes("-fullscreen")))
        p.bind("<Escape>", lambda _: self.kapat())
        p.protocol("WM_DELETE_WINDOW", self.kapat)
        if benzetim:
            p.after(1500, self.basla_dur)
        p.after(KARE_MS, self.kare)

    # ---- panel ----
    def _paneli_kur(self):
        def etiket(metin, boy, renk=YAZI, kalin=False, ust=0):
            e = tk.Label(self.panel, text=metin, bg=PANEL, fg=renk, anchor="w", justify="left",
                         wraplength=295, font=("Segoe UI", boy, "bold" if kalin else "normal"))
            e.pack(fill="x", padx=18, pady=(ust, 0))
            return e

        etiket("Güvenli hız", 12, SOLUK, ust=12)
        self.e_hiz = etiket("—", 32, YESIL, True)
        self.e_hiz_alt = etiket("", 10, SOLUK)
        etiket("Mesafeler", 12, SOLUK, ust=10)
        self.e_on = etiket("", 15, YAZI, True)
        self.e_yan = etiket("", 13)
        etiket("Yön", 12, SOLUK, ust=10)
        self.e_yon = etiket("", 13, YAZI, True)
        etiket("Sistem", 12, SOLUK, ust=10)
        self.e_hareket = etiket("", 12, YAZI, True)
        self.e_baglanti = etiket("", 11)
        self.e_jiro = etiket("", 11)
        self.e_sayac = etiket("", 11)
        tk.Label(self.panel, text=TUSLAR, bg=PANEL, fg=SOLUK, justify="left", anchor="w",
                 font=("Segoe UI", 9)).pack(side="bottom", fill="x", padx=18, pady=12)

    def _paneli_yenile(self, simdi):
        s = self.sistem
        veri = s.veri_var(simdi)
        on = s.on_mesafe
        on_var = veri and s.on_olculuyor
        if on_var:
            v = s.guvenli_hiz
            self.e_hiz.config(text=f"{v:.2f} m/sn", fg=KIRMIZI if s.uyari else YESIL)
            self.e_hiz_alt.config(text=(f"{v * 100:.0f} cm/sn, ön mesafe {on:.1f} cm için" if on is not None else
                                        f"önde engel yok, {s.ayar.en_uzun_algilama:.0f} cm sınırına göre"))
        else:
            self.e_hiz.config(text="—", fg=SOLUK)
            self.e_hiz_alt.config(text="veri gelmeden hesaplanmaz" if not veri else
                                  "ön mesafe ölçülmüyor, hesaplanamaz")

        def cm(d):
            return "yankı yok" if d is None or d < 0 else f"{d:.1f} cm"
        p = s.son_paket
        if veri and not on_var and s.kizilotesi_var:
            self.e_on.config(text="Ön: ENGEL VAR" if s.uyari else "Ön: engel algılanmadı")
        else:
            self.e_on.config(text=f"Ön: {cm(on) if on_var else 'ölçülmüyor' if veri else '—'}")
        sol = cm(p.mesafe[2] + s.ayar.duzeltme[2] if p.mesafe[2] >= 0 else -1) if p else "—"
        sag = cm(p.mesafe[1] + s.ayar.duzeltme[1] if p.mesafe[1] >= 0 else -1) if p else "—"
        if s.ayar.tek_sensor:               # ölçüm hep sağ kanaldan gelir, sensörün takılı olduğu yana yazılır
            sol, sag = (sag, "hesapla") if s.yer == SOL else ("—", "—") if s.onde else ("hesapla", sag)
        elif not s.ayar.sol_var:
            sol = "hesapla"
        self.e_yan.config(text=f"Sol: {sol}    Sağ: {sag}" if veri
                          else "Sol: —    Sağ: —")
        if not s.ayar.duvar_var:
            self.e_yan.config(text=f"Hesaplanan konum:\nileri {s.y:.0f} cm, "
                                   f"{'sağa' if s.x >= 0 else 'sola'} {abs(s.x):.0f} cm")
        taraf = "" if abs(s.donus) < 0.5 else " sola" if s.donus > 0 else " sağa"
        metin = f"{s.viraj}, toplam {abs(s.donus):.0f}°{taraf}"
        if len(s.isaretler) >= 2:
            metin += f"\nSon iki işaret arası: {s.isaretler[-1][2] - s.isaretler[-2][2]:+.1f}°"
        self.e_yon.config(text=metin)
        self.e_hareket.config(text="● Araba hareketli, harita çiziliyor" if s.hareket else f"■ Araba duruyor (BOŞLUK)\nHareket süresi: {s.sure:.1f} sn",
                              fg=YESIL if s.hareket else SOLUK)
        self.e_baglanti.config(text=f"Bağlantı: {self.kaynak.ad}, " + ("veri geliyor" if veri else
                               (self.kaynak.hata or "VERİ YOK")), fg=YAZI if veri else KIRMIZI)
        if self.birlesik:
            self.e_baglanti.config(text="İki kayıttan birleştirildi", fg=YAZI)
        durum, renk = JIRO_DURUMU.get(p.durum if p else -1, ("—", SOLUK))
        self.e_jiro.config(text=f"Jiroskop: {durum}", fg=renk)
        self.e_sayac.config(text=f"Paket kaybı: %{s.kayip_yuzde:.1f}\nSaniyede {s.paket_hizi(simdi):.0f} paket, "
                                 f"{self.kare_hizi:.0f} ekran yenileme")

    # ---- harita ----
    def _haritayi_ciz(self, simdi):
        t, s = self.tuval, self.sistem
        t.delete("all")
        en, boy = t.winfo_width(), t.winfo_height()
        noktalar = s.iz + s.duvar[SAG] + s.duvar[SOL] + [(s.x, s.y)]
        x0, x1 = min(p[0] for p in noktalar) - 25, max(p[0] for p in noktalar) + 25
        y0, y1 = min(p[1] for p in noktalar) - 25, max(p[1] for p in noktalar) + 25
        olcek = min(en / max(x1 - x0, 160), (boy - 40) / max(y1 - y0, 160))
        ox, oy = (x0 + x1) / 2, (y0 + y1) / 2

        def e(x, y):
            return en / 2 + (x - ox) * olcek, (boy + 40) / 2 - (y - oy) * olcek

        # 10 santimetrelik ızgara
        sol_ust = (ox - en / 2 / olcek, oy + boy / olcek)
        for i in range(int(sol_ust[0] // 10), int((ox + en / 2 / olcek) // 10) + 1):
            x = e(i * 10, 0)[0]
            t.create_line(x, 0, x, boy, fill=IZGARA, width=2 if i % 5 == 0 else 1)
        for i in range(int((oy - boy / olcek) // 10), int(sol_ust[1] // 10) + 1):
            y = e(0, i * 10)[1]
            t.create_line(0, y, en, y, fill=IZGARA, width=2 if i % 5 == 0 else 1)
        t.create_line(20, boy - 22, 20 + 50 * olcek, boy - 22, fill=YAZI, width=3)
        t.create_text(20, boy - 36, text="50 cm", fill=YAZI, anchor="w", font=("Segoe UI", 11))
        if not s.ayar.duvar_var:
            t.create_text(en - 16, boy - 18, text="━ arabanın yolu (hız ve jiroskoptan hesaplanan)", fill=RENK[SAG],
                          anchor="e", font=("Segoe UI", 11))
            t.create_text(16, 98, text="Duvarlar ölçülmüyor, çizgi arabanın yoludur", fill=YAZI, anchor="w",
                          font=("Segoe UI", 12, "bold"))
        else:
            hesap = None if self.birlesik else s.hesaplanan_duvar
            t.create_text(en - 16, boy - 36, text="● sol duvar" + (" (hesaplanan)" if hesap == SOL else ""), fill=RENK[SOL], anchor="e", font=("Segoe UI", 11))
            t.create_text(en - 16, boy - 18, text="● sağ duvar" + (" (hesaplanan)" if hesap == SAG else ""), fill=RENK[SAG], anchor="e", font=("Segoe UI", 11))

        if len(s.iz) > 1:
            bicim = {"fill": "#6c8299", "width": 2, "dash": (4, 4)} if s.ayar.duvar_var else {"fill": RENK[SAG], "width": 6}
            t.create_line(*[k for p in s.iz + [(s.x, s.y)] for k in e(*p)], **bicim)
        for taraf, liste in s.duvar.items():
            for a, b in zip(liste, liste[1:]):
                if abs(a[0] - b[0]) + abs(a[1] - b[1]) < 25:
                    t.create_line(*e(*a), *e(*b), fill=RENK[taraf], width=5, capstyle="round")
            for p in liste:
                x, y = e(*p)
                t.create_oval(x - 4, y - 4, x + 4, y + 4, fill=RENK[taraf], outline="")
        for i, (x, y, _) in enumerate(s.isaretler, 1):
            t.create_text(*e(x, y), text=f"✚{i}", fill=YAZI, font=("Segoe UI", 12, "bold"))

        # araba
        r = math.radians(s.yon)
        ix, iy = math.cos(r), math.sin(r)
        kose = [(12, 0), (-8, 6), (-8, -6)]
        t.create_polygon(*[k for a, b in kose for k in e(s.x + a * ix - b * iy, s.y + a * iy + b * ix)],
                         fill=YAZI, outline="")
        on = s.on_mesafe
        if s.uyari and on is not None and s.veri_var(simdi):
            u = s.ayar.on_ileri + on
            ex, ey = s.x + u * ix, s.y + u * iy
            t.create_line(*e(ex - 10 * iy, ey + 10 * ix), *e(ex + 10 * iy, ey - 10 * ix), fill=KIRMIZI, width=8)

        if self.birlesik:
            pass
        elif not s.veri_var(simdi):
            self._serit("VERİ YOK, bağlantıyı kontrol edin", SARI, "#1b1b1b", en)
        elif s.uyari:
            self._serit("DİKKAT, ENGEL" + (f"  {on:.0f} cm" if on is not None else ""), KIRMIZI, "white", en)
        if simdi < self.mesaj_bitis:
            t.create_text(en / 2, boy - 60, text=self.mesaj, fill=YAZI, font=("Segoe UI", 13, "bold"))
        if self.birlesik:
            t.create_text(16, 24, text="BİRLEŞİK HARİTA: sağ duvar bir turdan, sol duvar diğer turdan, ikisi de ölçüldü",
                          fill=YAZI, anchor="w", font=("Segoe UI", 12, "bold"))
        elif s.ayar.tek_sensor:
            t.create_text(16, 98, text={ON: "HC-SR04 ÖNDE: mesafe ve güvenli hız", SAG: "HC-SR04 SAĞDA: sağ duvar ölçülüyor",
                                        SOL: "HC-SR04 SOLDA: sol duvar ölçülüyor"}[s.yer],
                          fill=YAZI, anchor="w", font=("Segoe UI", 12, "bold"))
        if self.benzetim:
            t.create_text(16, 74, text="BENZETİM: veriler sanal", fill=SARI, anchor="w", font=("Segoe UI", 12, "bold"))

    def _serit(self, metin, zemin, yazi, en):
        self.tuval.create_rectangle(0, 0, en, 58, fill=zemin, outline="")
        self.tuval.create_text(en / 2, 29, text=metin, fill=yazi, font=("Segoe UI", 24, "bold"))

    # ---- döngü ----
    @property
    def kare_hizi(self):
        return max(0, len(self.kareler) - 1) / max(self.kareler[-1] - self.kareler[0], 0.01) if self.kareler else 0

    def kare(self):
        if not self.acik:
            return
        for an, satir in self.kaynak.oku():
            if satir.startswith("OLAY,"):
                self._olay(satir[5:].strip(), an)
            else:
                self.sistem.satir_isle(satir, an)
        simdi = time.monotonic()
        self.kareler = [k for k in self.kareler if simdi - k < 2] + [simdi]
        self.ses.ayarla((self.sistem.uyari and self.sistem.veri_var(simdi)) or simdi < self.ses_denemesi_bitis)
        self._haritayi_ciz(simdi)
        self._paneli_yenile(simdi)
        self.pencere.after(KARE_MS, self.kare)

    def _olay(self, olay, an):
        """Kayıttan ya da benzetimden gelen olaylar."""
        s = self.sistem
        if olay == "BASLA":
            s.basla(an)
        elif olay in ("DUR", "DURDU"):
            s.dur(an)
        elif olay == "SIFIRLA":
            s.sifirla(an)
        elif olay == "ISARET":
            s.isaret_koy(an)
        elif olay in OLAY_YERI:
            s.sensor_yeri(OLAY_YERI[olay], an)

    # ---- tuşlar ----
    def _tus(self, olay):
        # Türkçe klavyede büyük I ve İ de işaret tuşu sayılsın
        harf = {"I": "i", "İ": "i"}.get(olay.char, olay.char.lower())
        if harf == " ":
            # Tuş basılı kalınca klavye BOŞLUK'u tekrar tekrar yollar; 1 saniye içindeki tekrarlar sayılmaz
            simdi, onceki = time.monotonic(), self.son_bosluk
            self.son_bosluk = simdi
            if simdi - onceki < 1:
                return
        if harf in self.tuslar:
            self.tuslar[harf]()

    def bildir(self, metin):
        self.mesaj, self.mesaj_bitis = metin, time.monotonic() + 4

    def basla_dur(self):
        simdi = time.monotonic()
        if self.sistem.hareket:
            self.sistem.dur(simdi)
            self.kaynak.gonder("DUR")
        elif self.birlesik:
            self.bildir("Bu ekran birleşik haritayı gösterir. Tur için 2_canli_harita.bat dosyasını açın.")
        elif self.sistem.yeni_tur_gerekli:
            self.bildir("Sensörün yeri değişti. Önce R ile yeni tur açın.")
        else:
            self.sistem.basla(simdi)
            self.kaynak.gonder("BASLA")

    def yeni_tur(self):
        if self.birlesik:
            return
        self.sistem.dur(time.monotonic())
        self.sistem.sifirla(time.monotonic())
        self.kaynak.gonder("SIFIRLA")
        self.bildir("Yeni tur. Araba başlangıç çizgisinde ve ileri bakıyor olmalı.")

    def isaret(self):
        self.sistem.isaret_koy(time.monotonic())

    def sensor_tasi(self):
        s = self.sistem
        if self.birlesik:
            return
        if not s.ayar.tek_sensor:
            self.bildir("O tuşu yalnızca tek HC-SR04 varken kullanılır.")
        elif s.hareket:
            self.bildir("Önce arabayı durdurun (BOŞLUK), sonra sensörü taşıyın.")
        else:
            s.sensor_yeri({SAG: SOL, SOL: ON, ON: SAG}[s.yer], time.monotonic())
            self.kaynak.gonder(YER_OLAYI[s.yer])
            self.bildir({ON: "HC-SR04 ÖNDE: ön mesafe ve güvenli hız açık, duvar çizilmez.",
                         SAG: "HC-SR04 SAĞDA.", SOL: "HC-SR04 SOLDA."}[s.yer]
                        + (" Yeni tur için R." if s.yeni_tur_gerekli and not s.onde else ""))

    def kalibre(self):
        self.kaynak.gonder("KALIBRE")
        self.bildir("Jiroskop ölçülüyor, 2 saniye arabayı oynatmayın.")

    def ses_dene(self):
        self.ses_denemesi_bitis = time.monotonic() + 1
        if not self.ses.kullanilabilir:
            self.bildir("Bu bilgisayarda ses çalıcı bulunamadı.")

    def haritayi_yaz(self):
        duvar_var = self.sistem.ayar.duvar_var
        if not (any(self.sistem.duvar.values()) if duvar_var else len(self.sistem.iz) > 1):
            self.bildir("Henüz çizilmiş bir şey yok, dosya yazılmadı.")
            return
        klasor = KLASOR / "sonuclar"
        klasor.mkdir(exist_ok=True)
        yol = klasor / f"{'harita' if duvar_var else 'yol'}_{datetime.now():%Y%m%d_%H%M%S}{'_birlesik' if self.birlesik else ''}.csv"
        s = self.sistem
        with open(yol, "w", newline="", encoding="utf-8") as dosya:
            yaz = csv.writer(dosya)
            yaz.writerow(["taraf", "x_cm", "y_cm"])
            for taraf, ad in ((SAG, "sag"), (SOL, "sol")):
                yaz.writerows([ad, f"{p.x:.1f}", f"{p.y:.1f}"] for p in s.duvar[taraf])
            if not duvar_var:       # arabanın yolu, duvar değil
                yaz.writerows(["yol", f"{x:.1f}", f"{y:.1f}"] for x, y in s.iz + [(s.x, s.y)])
        self.bildir(f"Yazıldı: sonuclar/{yol.name}")
        print(f"{yol.name}: paket kaybı %{s.kayip_yuzde:.1f}, dönüş {s.donus:+.1f} derece, "
              f"engel uyarısı {s.engel_sayisi} kez")

    def kapat(self):
        self.acik = False
        self.ses.ayarla(False)
        self.kaynak.kapat()
        self.pencere.destroy()


def main():
    a = argparse.ArgumentParser(description="Sisli havada yol haritalandırma ekranı")
    grup = a.add_mutually_exclusive_group()
    grup.add_argument("--benzetim", action="store_true", help="donanımsız deneme")
    grup.add_argument("--seri", action="store_true", help="USB kablosu ile bağlan")
    grup.add_argument("--kayit", metavar="DOSYA", help="eski turu yeniden oynat")
    a.add_argument("--hiz", type=float, metavar="CM_SN", help="ayarlardaki hız yerine bunu kullan")
    a.add_argument("--yol", type=float, metavar="CM", help="kayıttaki turda gidilen yol; hız bundan hesaplanır")
    secim = a.parse_args()
    if secim.yol and not secim.kayit:
        a.error("--yol yalnızca --kayit ile kullanılır")
    if secim.yol and secim.hiz:
        a.error("--yol ile --hiz birlikte kullanılmaz")
    try:
        ayar = Ayarlar()
    except AyarHatasi as hata:
        raise SystemExit(str(hata))

    sunucu = None
    if secim.benzetim:
        from benzetim import BenzetimSunucusu
        sunucu = BenzetimSunucusu(ayar)
        kaynak = KablosuzKaynak(sunucu.adres, sunucu.kapi)
    elif secim.seri:
        kaynak = SeriKaynak(ayar.seri_port)
    elif secim.kayit:
        if secim.yol:
            sure = kayit_suresi(secim.kayit)
            if sure <= 0:
                raise SystemExit("Kayıtta kalkış ve duruş yok, hız hesaplanamadı.")
            secim.hiz = secim.yol / sure
            print(f"Süre {sure:.1f} saniye, hız {secim.hiz:.1f} cm/sn")
        kaynak = KayitKaynagi(secim.kayit)
    else:
        kaynak = KablosuzKaynak(ayar.adres, ayar.kapi)
    if secim.hiz:
        if secim.hiz <= 0:
            raise SystemExit("Hız sıfırdan büyük olmalı.")
        ayar.hiz = secim.hiz

    kayit = None
    if not secim.kayit:
        klasor = KLASOR / "kayitlar"
        klasor.mkdir(exist_ok=True)
        on_ek = "benzetim" if secim.benzetim else "tur"
        kayit = open(klasor / f"{on_ek}_{datetime.now():%Y%m%d_%H%M%S}.csv", "w", encoding="utf-8")
    try:
        Ekran(Sistem(ayar, kayit), kaynak, secim.benzetim).pencere.mainloop()
    finally:
        kaynak.kapat()
        if sunucu:
            sunucu.kapat()
        if kayit:
            kayit.close()


if __name__ == "__main__":
    main()
