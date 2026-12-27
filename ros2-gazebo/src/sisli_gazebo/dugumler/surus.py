"""Şeridi izleyerek süren hesap. ROS'a bağlı değildir. Yalnızca sensör ölçümlerini kullanır.

Yan ses sensörleri arabanın iki duvara uzaklığını, jiroskop dönüşünü verir. Ölçümler seyrek ve oynak
olduğu için bir Kalman süzgeci üç şeyi birlikte kestirir:
  kayma   arabanın pist ortasından sola uzaklığı (metre)
  açı     arabanın yola göre dönüklüğü (radyan, sola artı)
  viraj   yolun eğriliği (1 / yarıçap, sola viraj artı)
Uzunluklar metre, hız metre/saniye, dönüş radyan/saniye (sola dönüş artı).
"""
from collections import deque
from statistics import median

import numpy as np

ORTADAN_KAYMA = -0.03       # araba bilerek 3 cm sağdan gider: sola virajda dış duvara daha eğik bakar,
                            # öndeki ses sensörü viraj duvarını engel sanmaz
IZLEME = 7.0                # büyüdükçe şeride daha sert döner (1 / metre)
OLCUM_OYNAMASI = 0.005      # metre
VIRAJ_DEGISIMI = 3.0        # yolun eğriliği ne kadar hızlı değişebilir
AYKIRI = 0.05               # beklenenden bu kadar sapan yan ölçüm yanlış yankı sayılır
EN_COK_DUZELTME = 0.01      # tek yan ölçüm hesabı en çok bu kadar düzeltir: 3-5 cm sapan bir yanlış yankı
                            # AYKIRI sınırına takılmaz ama direksiyonu sonuna kadar kırdırabiliyordu
EN_COK_DONUS = 1.6
HIZLANMA = 0.25             # metre/saniye kare


class Surus:
    def __init__(self, hiz, durma, pist_genisligi, yan_uzaklik):
        self.hiz, self.durma = hiz, durma
        self.bosluk = pist_genisligi / 2 - yan_uzaklik      # tam ortadayken yan sensörün okuduğu
        self.on = deque(maxlen=3)
        self.v = 0.0
        self.durdu = False
        self.x = np.zeros(3)                                # kayma, açı, viraj
        self.P = np.diag([0.02, 0.05, 0.01]) ** 2
        self._aykiri = 0

    @property
    def kayma(self):
        return float(self.x[0])

    def yan_olcum(self, taraf, d):
        olcum = d - self.bosluk if taraf == "sag" else self.bosluk - d
        fark = olcum - self.x[0]
        if abs(fark) > AYKIRI:
            self._aykiri += 1
            if self._aykiri < 4 or abs(olcum) > self.bosluk:
                return
        self._aykiri = 0
        fark = max(-EN_COK_DUZELTME, min(EN_COK_DUZELTME, fark))
        kazanc = self.P[:, 0] / (self.P[0, 0] + OLCUM_OYNAMASI ** 2)
        self.x = self.x + kazanc * fark
        self.P = self.P - np.outer(kazanc, self.P[0])

    def on_olcum(self, d):
        self.on.append(d)

    def adim(self, dt, donme, guvenli_hiz, kizilotesi):
        """donme: jiroskopun ölçtüğü dönüş. (hız, dönüş komutu) döner. Engelin önünde kalıcı durur."""
        yakin = median(self.on) if len(self.on) == 3 else float("inf")
        # Kızılötesi "var" derse ses ölçümünün de yakın bir şey görmesi beklenir
        if yakin < self.durma or (kizilotesi and yakin < self.durma + 0.05):
            self.durdu = True
        if self.durdu:
            self.v = 0.0
            return 0.0, 0.0

        yol = self.v * dt
        F = np.array([[1, yol, 0], [0, 1, -yol], [0, 0, 1]])
        self.x = F @ self.x + np.array([0, donme * dt, 0])
        self.P = F @ self.P @ F.T + np.diag([1e-7, 1e-5, VIRAJ_DEGISIMI ** 2 * dt * (self.v > 0)])

        self.v = min(self.hiz, guvenli_hiz, self.v + HIZLANMA * dt)
        kayma, aci, viraj = self.x
        egrilik = viraj - IZLEME ** 2 * (kayma - ORTADAN_KAYMA) - 1.8 * IZLEME * aci
        return self.v, float(np.clip(self.v * egrilik, -EN_COK_DONUS, EN_COK_DONUS))
