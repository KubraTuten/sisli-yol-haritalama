"""Sanal araba: gerçek ESP32 ile aynı biçimde paket üretir. Donanım gerekmez.

Pist: 50 santimetre düz yol, 90 derece sola viraj, 90 santimetre düz yol, sonunda engel.
Gerçeğe benzesin diye ölçüm oynaması, yanlış yankı, paket kaybı, jiroskop kayması
ve hız hatası eklenir. Bu sayılar tahmindir, gerçek sensörden ölçülmemiştir.
"""
import math
import random
import socket
import threading
import time

from cekirdek import OLAY_YERI, ON, SAG, SOL, paket_yaz

DUZ1, YARICAP, DUZ2, PIST_GENISLIK = 50.0, 50.0, 90.0, 40.0
VIRAJ_BOYU = YARICAP * math.pi / 2
ENGEL_YERI = DUZ1 + VIRAJ_BOYU + DUZ2


def orta_cizgi(s):
    """Başlangıçtan s santimetre sonra orta çizgide (x, y, yön)."""
    if s <= DUZ1:
        return 0.0, s, 90.0
    if s <= DUZ1 + VIRAJ_BOYU:
        a = (s - DUZ1) / YARICAP
        return -YARICAP + YARICAP * math.cos(a), DUZ1 + YARICAP * math.sin(a), 90 + math.degrees(a)
    return -YARICAP - (s - DUZ1 - VIRAJ_BOYU), DUZ1 + YARICAP, 180.0


def yana_kay(s, uzaklik):
    """Orta çizginin sağında (artı) ya da solunda (eksi) kalan nokta."""
    x, y, yon = orta_cizgi(s)
    r = math.radians(yon)
    return x + uzaklik * math.sin(r), y - uzaklik * math.cos(r)


def duvarlar():
    adimlar = [-20 + 2 * i for i in range(int((ENGEL_YERI + 22) / 2) + 1)]
    yari = PIST_GENISLIK / 2
    return {SAG: [yana_kay(s, yari) for s in adimlar], SOL: [yana_kay(s, -yari) for s in adimlar]}


def kontrol_noktalari():
    """Duvar üzerinde 10 nokta: 5 sağda, 5 solda."""
    yerler = [20, 40, DUZ1 + VIRAJ_BOYU / 2, DUZ1 + VIRAJ_BOYU + 20, DUZ1 + VIRAJ_BOYU + 50]
    return [yana_kay(s, u) for s in yerler for u in (PIST_GENISLIK / 2, -PIST_GENISLIK / 2)]


class SanalAraba:
    PAKET_ARASI = 0.06
    KIZILOTESI_CM = 20      # sanal KY-032'nin engeli gördüğü uzaklık (gerçekte vidayla ayarlanır)
    SIRA = {0: (-1,), 1: (SAG,), 2: (ON, SAG), 3: (ON, SAG, ON, SOL)}

    def __init__(self, ayar, tohum=1, hiz_hatasi=0.03, kayip_orani=0.02, yanlis_orani=0.03):
        self.ayar = ayar
        self.r = random.Random(tohum)
        self.gercek_hiz = ayar.hiz * (1 + hiz_hatasi)
        self.kayip_orani, self.yanlis_orani = kayip_orani, yanlis_orani
        self.kayma = self.r.uniform(-0.1, 0.1)      # derece/saniye
        d = duvarlar()
        self._duvar_parcalari = [p for t in d.values() for p in zip(t, t[1:])]
        self.engel_konumu = ENGEL_YERI
        self.yer = SAG                              # tek HC-SR04'ün yeri
        self.t, self.no, self.adim = 0.0, 0, 0
        self.mesafe = [-1.0, -1.0, -1.0]
        self.kayma_toplami = 0.0
        self.basa_al()

    def basa_al(self):
        self.s, self.hareket, self.bitti, self.yon_onceki = 0.0, False, False, 90.0

    def konum(self):
        x, y, yon = orta_cizgi(self.s)
        # Araba tam düz gitmez: 20 santimetrede bir yön değiştiren küçük salınım (en çok 3 derece)
        sallanti = 1 - math.cos(self.s / 20)
        return (*yana_kay(self.s, sallanti), yon - math.degrees(math.sin(self.s / 20) / 20))

    def _parcalar(self):
        sag = yana_kay(self.engel_konumu, 15)
        sol = yana_kay(self.engel_konumu, -15)
        return self._duvar_parcalari + [(sag, sol)]

    def olc(self, sensor):
        x, y, yon = self.konum()
        a = self.ayar
        r = math.radians(yon)
        ileri = (math.cos(r), math.sin(r))
        sag = (ileri[1], -ileri[0])
        ofset, yana = (a.on_ileri, 0) if sensor == ON else (
            a.yan_ileri, a.yan_uzaklik if sensor == SAG else -a.yan_uzaklik)
        sx = x + ofset * ileri[0] + yana * sag[0]
        sy = y + ofset * ileri[1] + yana * sag[1]
        bakis = yon + {ON: 0, SAG: -90, SOL: 90}[sensor]
        if self.r.random() < self.yanlis_orani:
            return self.r.choice([-1.0, self.r.uniform(5, 150)])
        en_yakin = min((d for sapma in (-8, -4, 0, 4, 8)
                        for d in self._isin(sx, sy, bakis + sapma)), default=None)
        if en_yakin is None or en_yakin > 400:
            return -1.0
        return max(2.0, en_yakin + self.r.gauss(0, 0.3))

    def _isin(self, sx, sy, derece):
        r = math.radians(derece)
        ux, uy = math.cos(r), math.sin(r)
        for (ax, ay), (bx, by) in self._parcalar():
            ex, ey = bx - ax, by - ay
            payda = ux * ey - uy * ex
            if abs(payda) < 1e-9:
                continue
            d = ((ax - sx) * ey - (ay - sy) * ex) / payda
            k = ((ax - sx) * uy - (ay - sy) * ux) / payda
            # Çok eğik yüzeyden ses geri dönmez: dik geliş açısı en fazla 40 derece
            if d > 0 and 0 <= k <= 1 and abs(payda) / math.hypot(ex, ey) > math.cos(math.radians(40)):
                yield d

    def sonraki(self):
        """60 milisaniye ilerler. (satır, bilgi) döner; satır None ise paket yolda kayboldu."""
        self.t += self.PAKET_ARASI
        self.no += 1
        sira = self.SIRA[self.ayar.sensor_sayisi]
        sensor = sira[self.adim % len(sira)]
        self.adim += 1
        if sensor >= 0:
            self.mesafe[sensor] = self.olc(self.yer if self.ayar.tek_sensor else sensor)
        kizilotesi = -1
        if self.ayar.sensor_sayisi <= 1:
            kizilotesi = int(0 <= self.olc(ON) < self.KIZILOTESI_CM)
        bilgi = None
        if self.hareket:
            yol = self.gercek_hiz * (1 + self.r.gauss(0, 0.05)) * self.PAKET_ARASI
            if DUZ1 < self.s < DUZ1 + VIRAJ_BOYU:       # dıştan dönen araba daha uzun yol gider
                yol /= 1 + (1 - math.cos(self.s / 20)) / YARICAP
            self.s += yol
            if self.s >= ENGEL_YERI - self.ayar.on_ileri - 15:
                self.hareket, self.bitti, bilgi = False, True, "DURDU"
        yon = self.konum()[2]
        self.kayma_toplami += self.kayma * self.PAKET_ARASI
        aci = (yon - 90 + self.kayma_toplami) * self.ayar.jiro_yon / self.ayar.jiro_olcek
        donme = (yon - self.yon_onceki) / self.PAKET_ARASI * self.ayar.jiro_yon
        self.yon_onceki = yon
        satir = paket_yaz(self.no, int(self.t * 1000), sensor, self.mesafe, aci, donme, 1, kizilotesi)
        return (None if self.r.random() < self.kayip_orani else satir), bilgi

    def komut(self, metin):
        if metin.startswith("BASLA") and not self.bitti:
            self.hareket = True
        elif metin.startswith("DUR"):
            self.hareket = False
        elif metin.startswith("SIFIRLA"):
            # Gerçekte araba R'ye basılmadan önce başa konur. Jiroskop açısı sıçramasın diye fark eklenir.
            self.kayma_toplami += self.konum()[2] - 90
            self.basa_al()
        elif metin.strip() in OLAY_YERI:
            self.yer = OLAY_YERI[metin.strip()]


class BenzetimSunucusu:
    """Sanal arabayı gerçek ESP32 gibi ağ üzerinden yayınlar (yalnızca bu bilgisayarda)."""

    def __init__(self, ayar, **secenek):
        self.araba = SanalAraba(ayar, **secenek)
        self._soket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._soket.bind(("127.0.0.1", 0))
        self._soket.setblocking(False)
        self.adres, self.kapi = self._soket.getsockname()
        self._acik = True
        threading.Thread(target=self._dongu, daemon=True).start()

    def _dongu(self):
        dinleyici, sonraki = None, time.monotonic()
        while self._acik:
            try:
                while True:
                    veri, dinleyici = self._soket.recvfrom(64)
                    self.araba.komut(veri.decode("ascii", "replace"))
            except OSError:
                pass
            satir, bilgi = self.araba.sonraki()
            try:
                if dinleyici and satir:
                    self._soket.sendto(satir.encode("ascii"), dinleyici)
                if dinleyici and bilgi:
                    self._soket.sendto(f"OLAY,{bilgi}".encode("ascii"), dinleyici)
            except OSError:
                pass
            sonraki += SanalAraba.PAKET_ARASI
            time.sleep(max(0, sonraki - time.monotonic()))
        self._soket.close()

    def kapat(self):
        self._acik = False
