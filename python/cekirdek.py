"""Hesapların tamamı burada: paket okuma, süzme, konum, harita, uyarı, güvenli hız.

Ekran, ağ ve ses bu dosyada yoktur. Bu yüzden donanımsız denenebilir.
Eksenler: başlangıç noktası (0, 0). y ileri, x sağa doğru artar. Birim santimetre.
Yön açısı: 90 derece ileri demektir, araba sola döndükçe artar.
"""
import math
from collections import deque, namedtuple
from statistics import median

ON, SAG, SOL = 0, 1, 2
YER_OLAYI = {SAG: "YANDA", SOL: "SOLDA", ON: "ONDE"}      # tek HC-SR04'ün yeri, kayıttaki adıyla
OLAY_YERI = {ad: yer for yer, ad in YER_OLAYI.items()}
Paket = namedtuple("Paket", "no ms yeni mesafe aci donme durum kizilotesi")
Nokta = namedtuple("Nokta", "x y")

SUPHELI_SICRAMA_CM = 8     # ortancadan bu kadar sapan yan ölçüm atılır
VERI_BEKLEME_S = 1.0       # bu süre paket gelmezse "veri yok" denir


def denetim(govde):
    sonuc = 0
    for b in govde.encode("ascii", "replace"):
        sonuc ^= b
    return sonuc


def paket_yaz(no, ms, yeni, mesafe, aci, donme, durum, kizilotesi=-1):
    govde = (f"SIS,{no},{ms},{yeni},{mesafe[0]:.1f},{mesafe[1]:.1f},{mesafe[2]:.1f},"
             f"{aci:.2f},{donme:.2f},{durum},{kizilotesi}")
    return f"{govde}*{denetim(govde):02X}"


def paket_oku(satir):
    """Satırı pakete çevirir. Bozuk ya da ilgisiz satırda None döner."""
    satir = satir.strip()
    if not satir.startswith("SIS,") or "*" not in satir:
        return None
    govde, _, kod = satir.rpartition("*")
    try:
        if int(kod, 16) != denetim(govde):
            return None
        p = govde.split(",")
        if len(p) not in (10, 11):            # 10: KY-032 eklenmeden önceki kayıtlar
            return None
        return Paket(int(p[1]), int(p[2]), int(p[3]), tuple(float(v) for v in p[4:7]),
                     float(p[7]), float(p[8]), int(p[9]),
                     int(p[10]) if len(p) == 11 else -1)
    except ValueError:
        return None


def guvenli_hiz(mesafe_cm, tepki_s, yavaslama_m_s2):
    """v = a × ( √(t² + 2d / a) − t ). Sonuç metre/saniye."""
    d = max(mesafe_cm, 0) / 100
    a, t = yavaslama_m_s2, tepki_s
    return a * (math.sqrt(t * t + 2 * d / a) - t)


class Sistem:
    """Paketleri sırayla alır; konumu, duvarları, uyarıyı ve sayaçları tutar."""

    def __init__(self, ayar, kayit=None):
        self.ayar = ayar
        self.kayit = None
        self.hareket = False
        self.yer = SAG              # tek HC-SR04 şu an nerede: SAG, SOL ya da ON
        self.son_paket = None
        self.son_gelis = None       # paketin laptopa geldiği an
        self.sifirla(0)
        self.kayit = kayit          # yazılabilir dosya ya da None

    # ---- kullanıcı komutları ----
    def sifirla(self, simdi):
        """Haritayı ve sayaçları temizler. Arabanın şu anki yeri yeni başlangıçtır."""
        self._kaydet(simdi, "OLAY", "SIFIRLA")
        self.x = self.y = 0.0
        self.tur_yeri = self.yer    # bu tur hangi yerleşimle atıldı
        self.aci0 = self.son_paket.aci if self.son_paket else None
        self.yon = 90.0
        self.iz = [Nokta(0.0, 0.0)]
        self.duvar = {SAG: [], SOL: []}
        self.isaretler = []
        self.alinan = self.kayip = 0
        self.sure = 0.0             # arabanın hareketli olduğu süre, saniye
        self.engel_sayisi = 0
        self._mesafe_uyari = self._kizilotesi_uyari = False
        self._kizilotesi_sayac = 0
        self._yan = {SAG: deque(maxlen=5), SOL: deque(maxlen=5)}
        self._on = deque(maxlen=3)
        self._uzak = 0
        self._gelisler = deque(maxlen=60)

    def basla(self, simdi):
        self._kaydet(simdi, "OLAY", "BASLA")
        self.hareket = True

    def dur(self, simdi):
        self._kaydet(simdi, "OLAY", "DUR")
        self.hareket = False

    def sensor_yeri(self, yer, simdi):
        """Tek HC-SR04 başka yere takıldı. Çizilmiş harita yeni tura kadar korunur."""
        self._kaydet(simdi, "OLAY", YER_OLAYI[yer])
        self.yer = yer
        if len(self.iz) == 1:       # araba henüz yola çıkmadı
            self.tur_yeri = yer
        self._mesafe_uyari = False
        self._uzak = 0
        self._on.clear()
        for sira in self._yan.values():
            sira.clear()

    @property
    def onde(self):
        return self.yer == ON

    @property
    def yeni_tur_gerekli(self):
        """Sensörün yeri değişti ama harita eski yerleşimle çizildi: önce yeni tur açılmalı."""
        return self.ayar.tek_sensor and self.yer != self.tur_yeri

    @property
    def hesaplanan_duvar(self):
        """Ölçülmeyip pist genişliğinden hesaplanan taraf. İki taraf da ölçülüyorsa None."""
        if self.ayar.sol_var:
            return None
        return SAG if self.ayar.tek_sensor and self.tur_yeri == SOL else SOL

    def isaret_koy(self, simdi):
        """Virajdan önce ve sonra basılır; iki işaret arasındaki dönüş açısı testte kullanılır."""
        self._kaydet(simdi, "OLAY", "ISARET")
        self.isaretler.append((self.x, self.y, self.donus))

    # ---- veri girişi ----
    def satir_isle(self, satir, simdi):
        p = paket_oku(satir)
        if p is None:
            return False
        eski = self.son_paket
        if eski is not None:
            yeniden_acildi = p.no < eski.no and (p.ms < eski.ms - 1000 or p.no < eski.no - 50)
            if yeniden_acildi:
                self._yeniden_baglan(p)
                eski = None
            elif p.no <= eski.no:
                return False                      # tekrar ya da geç kalmış paket
            else:
                self.kayip += p.no - eski.no - 1
        self._kaydet(simdi, "PAKET", satir.strip())
        self.alinan += 1
        self._gelisler.append(simdi)
        if self.aci0 is None or (eski is not None and eski.durum in (0, 2)):
            # Jiroskop henüz ölçüm yapmıyordu: şu anki açı şu anki yöne karşılık gelir
            self.aci0 = p.aci - self._ham_aci()
        onceki_konum = (self.x, self.y, self.yon)
        self._ilerle(eski, p)
        self.son_paket = p
        self.son_gelis = simdi
        # Ölçüm bir önceki paket anında başladı, o anki konumla eşleştirilir
        onceki_uyari = self.uyari
        self._kizilotesi_isle(p.kizilotesi)
        self._olcum(p, onceki_konum)
        if self.uyari and not onceki_uyari:
            self.engel_sayisi += 1
        return True

    def _ham_aci(self):
        return (self.yon - 90.0) / (self.ayar.jiro_yon * self.ayar.jiro_olcek)

    def _yeniden_baglan(self, p):
        """ESP32 kapanıp açıldı: sayaçları baştan başlar, harita korunur."""
        self.aci0 = p.aci - self._ham_aci()
        self.son_paket = None

    def _ilerle(self, eski, p):
        a = self.ayar
        yeni_yon = 90.0 + a.jiro_yon * a.jiro_olcek * (p.aci - self.aci0)
        if eski is not None and self.hareket:
            dt = (p.ms - eski.ms) / 1000
            self.sure += dt
            yol = a.hiz * dt                             # yol = hız × süre
            orta = math.radians((self.yon + yeni_yon) / 2)
            self.x += yol * math.cos(orta)
            self.y += yol * math.sin(orta)
            son = self.iz[-1]
            if math.hypot(self.x - son.x, self.y - son.y) >= 1:
                self.iz.append(Nokta(self.x, self.y))
        self.yon = yeni_yon

    # ---- ölçümler ----
    def _olcum(self, p, konum):
        if p.yeni not in (ON, SAG, SOL):
            return
        ham = p.mesafe[p.yeni]
        cm = ham + self.ayar.duzeltme[p.yeni] if ham >= 0 else None
        if self.ayar.tek_sensor:
            # Tek sensör hep SAG kanalından gelir; nerede olduğunu kullanıcı bildirir
            if p.yeni != SAG:
                return
            if self.onde:
                self._on_olcum(cm)
            else:
                self._yan_olcum(self.yer, cm, konum)
        elif p.yeni == ON:
            self._on_olcum(cm)
        elif p.yeni == SAG or self.ayar.sol_var:
            self._yan_olcum(p.yeni, cm, konum)

    def _kizilotesi_isle(self, deger):
        """KY-032 yalnızca var / yok der. Açılması için art arda 2, kapanması için 3 paket gerekir."""
        if deger < 0:
            self._kizilotesi_uyari = False
        elif (deger == 1) == self._kizilotesi_uyari:
            self._kizilotesi_sayac = 0
        else:
            self._kizilotesi_sayac += 1
            if self._kizilotesi_sayac >= (3 if self._kizilotesi_uyari else 2):
                self._kizilotesi_uyari = deger == 1
                self._kizilotesi_sayac = 0

    def _on_olcum(self, cm):
        self._on.append(math.inf if cm is None else cm)
        yakin = sum(d < self.ayar.uyari_esik for d in self._on)
        if not self._mesafe_uyari:
            # Son 3 ölçümün 2'si yakınsa uyar: tek yanlış yankı alarm çalmaz
            if yakin >= 2:
                self._mesafe_uyari = True
                self._uzak = 0
        else:
            self._uzak = self._uzak + 1 if self._on[-1] >= self.ayar.uyari_esik + 3 else 0
            if self._uzak >= 3:
                self._mesafe_uyari = False

    def _yan_olcum(self, taraf, cm, konum):
        sira = self._yan[taraf]
        if cm is None or cm > self.ayar.yan_en_fazla:
            sira.append(None)
        else:
            sira.append((cm, konum))
        gecerli = [s[0] for s in sira if s is not None]
        # Ortanca filtresi: beşlinin ortasındaki ölçüm, ortancaya yakınsa kabul edilir
        if len(sira) < 5 or sira[2] is None or len(gecerli) < 3 or not self.hareket:
            return
        olcum, (x, y, yon) = sira[2]
        if abs(olcum - median(gecerli)) > SUPHELI_SICRAMA_CM:
            return
        self._duvar_ekle(taraf, olcum, x, y, yon)
        karsi_taraf = self.hesaplanan_duvar
        if karsi_taraf is not None and karsi_taraf != taraf:
            karsi = self.ayar.pist_genislik - olcum - 2 * self.ayar.yan_uzaklik
            if karsi > 0:
                self._duvar_ekle(karsi_taraf, karsi, x, y, yon)

    def _duvar_ekle(self, taraf, cm, x, y, yon):
        r = math.radians(yon)
        ileri = (math.cos(r), math.sin(r))
        yana = (ileri[1], -ileri[0]) if taraf == SAG else (-ileri[1], ileri[0])
        uz = self.ayar.yan_uzaklik + cm
        self.duvar[taraf].append(Nokta(x + self.ayar.yan_ileri * ileri[0] + uz * yana[0],
                                       y + self.ayar.yan_ileri * ileri[1] + uz * yana[1]))

    # ---- ekrana verilen değerler ----
    @property
    def donus(self):
        """Başlangıçtan beri dönüş, derece. Artı değer sola dönüştür."""
        return self.yon - 90.0

    @property
    def uyari(self):
        return self._mesafe_uyari or self._kizilotesi_uyari

    @property
    def kizilotesi_var(self):
        return self.son_paket is not None and self.son_paket.kizilotesi >= 0

    @property
    def on_olculuyor(self):
        """Öne bakan sensörden veri geliyor mu? Gelmiyorsa "engel yok" denemez."""
        return bool(self._on)

    @property
    def on_mesafe(self):
        """Son ölçümlerin ortancası. Engel görülmüyorsa None."""
        if not self._on:
            return None
        d = median(self._on)
        return None if math.isinf(d) else max(d, 0.0)

    @property
    def guvenli_hiz(self):
        d = self.on_mesafe
        d = self.ayar.en_uzun_algilama if d is None else min(d, self.ayar.en_uzun_algilama)
        return guvenli_hiz(d, self.ayar.tepki, self.ayar.yavaslama)

    @property
    def viraj(self):
        if self.son_paket is None:
            return "—"
        donme = self.son_paket.donme * self.ayar.jiro_yon
        return "SOLA VİRAJ" if donme > 12 else "SAĞA VİRAJ" if donme < -12 else "düz"

    @property
    def kayip_yuzde(self):
        toplam = self.alinan + self.kayip
        return 100 * self.kayip / toplam if toplam else 0.0

    def veri_var(self, simdi):
        return self.son_gelis is not None and simdi - self.son_gelis < VERI_BEKLEME_S

    def paket_hizi(self, simdi):
        return sum(simdi - t <= 2 for t in self._gelisler) / 2

    # ---- kayıt ----
    def _kaydet(self, simdi, tur, icerik):
        if self.kayit is not None:
            self.kayit.write(f"{simdi:.3f};{tur};{icerik}\n")
            if tur == "OLAY":
                self.kayit.flush()
