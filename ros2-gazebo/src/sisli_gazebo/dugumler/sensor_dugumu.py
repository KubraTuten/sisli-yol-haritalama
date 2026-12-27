#!/usr/bin/env python3
"""Arabadaki ESP32'nin yerine geçer: Gazebo'nun ham verisini sensör ölçümüne çevirir.

Alır : /ham/ses_on, /ham/ses_sag, /ham/ses_sol, /ham/kizilotesi, /ham/jiroskop
Verir: /ses/on, /ses/sag, /ses/sol   ses sensörlerinin tek sayılık mesafesi
       /kizilotesi                   önde engel var / yok
       /paket                        gerçek ESP32 ile aynı biçimde satır (SIS,...)
"""
import math
import random

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Imu, LaserScan, Range
from std_msgs.msg import Bool, String

from cekirdek import ON, SAG, SOL, paket_yaz
from ses_yankisi import EN_AZ_M, EN_COK_M, yanki

ADLAR = {ON: "on", SAG: "sag", SOL: "sol"}
SIRA = (ON, SAG, ON, SOL)           # gerçekte sensörler birbirini duymasın diye sırayla ölçer
PAKET_ARASI_S = 0.06
KALIBRASYON_S = 2.0                 # başta araba durur, jiroskopun kayması ölçülür
OLCUYOR, HAZIR = 2, 1


def saniye(damga):
    return damga.sec + damga.nanosec * 1e-9


class SensorDugumu(Node):
    def __init__(self):
        super().__init__("sensor_dugumu")
        # Gerçeğe benzesin diye eklenen kusurlar. Tahmindir, gerçek sensörden ölçülmemiştir.
        self.oynama_cm = self.declare_parameter("olcum_oynamasi_cm", 0.3).value
        self.yanlis_orani = self.declare_parameter("yanlis_yanki_orani", 0.03).value
        self.r = random.Random(self.declare_parameter("tohum", 1).value)

        self.ham = {ON: None, SAG: None, SOL: None}
        self.mesafe = [-1.0, -1.0, -1.0]
        self.engel = 0
        self.no = self.adim = 0
        self.aci = self.kayma = 0.0
        self.kayma_ornekleri = []
        self.t0 = self.t_son = self.t_paket = None

        self.ses_yayin = {y: self.create_publisher(Range, f"/ses/{ad}", 10) for y, ad in ADLAR.items()}
        self.kizilotesi_yayin = self.create_publisher(Bool, "/kizilotesi", 10)
        self.paket_yayin = self.create_publisher(String, "/paket", 50)
        for yer, ad in ADLAR.items():
            self.create_subscription(LaserScan, f"/ham/ses_{ad}",
                                     lambda m, yer=yer: self.ham.__setitem__(yer, m), qos_profile_sensor_data)
        self.create_subscription(LaserScan, "/ham/kizilotesi", self.kizilotesi_geldi, qos_profile_sensor_data)
        # Hiçbir jiroskop ölçümü kaçmamalı, yoksa açı kayar
        self.create_subscription(Imu, "/ham/jiroskop", self.jiroskop_geldi, 200)
        self.get_logger().info("Jiroskop ölçülüyor, araba 2 saniye duracak.")

    def kizilotesi_geldi(self, m):
        # KY-032 mesafe söylemez, yalnızca var / yok der
        self.engel = int(any(math.isfinite(d) and d <= m.range_max for d in m.ranges))
        self.kizilotesi_yayin.publish(Bool(data=bool(self.engel)))

    def jiroskop_geldi(self, m):
        t, donme = saniye(m.header.stamp), m.angular_velocity.z
        if self.t0 is None or t < self.t_son:
            self.t0 = self.t_son = self.t_paket = t
            return
        durum = OLCUYOR if t - self.t0 < KALIBRASYON_S else HAZIR
        if durum == OLCUYOR:
            self.kayma_ornekleri.append(donme)
        elif self.kayma_ornekleri:
            self.kayma = sum(self.kayma_ornekleri) / len(self.kayma_ornekleri)
            self.kayma_ornekleri = []
            self.get_logger().info("Jiroskop hazır.")
        donme = 0.0 if durum == OLCUYOR else donme - self.kayma
        self.aci += math.degrees(donme) * (t - self.t_son)
        self.t_son = t
        if t - self.t_paket >= PAKET_ARASI_S - 1e-6:
            self.t_paket += PAKET_ARASI_S
            self.paket_gonder(t, math.degrees(donme), durum, m.header.stamp)

    def olc(self, yer):
        m = self.ham[yer]
        if m is None:
            return -1.0
        if self.r.random() < self.yanlis_orani:
            return self.r.choice([-1.0, self.r.uniform(5, 150)])
        d = yanki(m.ranges, m.angle_increment)
        return -1.0 if d is None else max(EN_AZ_M * 100, d * 100 + self.r.gauss(0, self.oynama_cm))

    def paket_gonder(self, t, donme, durum, damga):
        yer = SIRA[self.adim % len(SIRA)]
        self.adim += 1
        self.no += 1
        cm = self.mesafe[yer] = self.olc(yer)
        r = Range(radiation_type=Range.ULTRASOUND, field_of_view=0.28, min_range=EN_AZ_M, max_range=EN_COK_M,
                  range=math.inf if cm < 0 else cm / 100)
        r.header.stamp, r.header.frame_id = damga, f"ses_{ADLAR[yer]}"
        self.ses_yayin[yer].publish(r)
        self.paket_yayin.publish(String(data=paket_yaz(
            self.no, int(t * 1000), yer, self.mesafe, self.aci, donme, durum, self.engel)))


def main():
    rclpy.init()
    try:
        rclpy.spin(SensorDugumu())
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass


if __name__ == "__main__":
    main()
