#!/usr/bin/env python3
"""Arabayı sensör ölçümleriyle sürer: iki duvarı ortalar, güvenli hızı aşmaz, engelin önünde durur.

Alır : /ses/on, /ses/sag, /ses/sol, /kizilotesi, /guvenli_hiz, /paket (jiroskop hazır mı)
Verir: /cmd_vel   hız ve dönüş komutu
"""
import math
import time

import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from sensor_msgs.msg import Range
from std_msgs.msg import Bool, Float32, String

from ayar import Ayarlar
from cekirdek import paket_oku
from surus import Surus

VERI_BEKLEME_S = 2.0      # gerçek saatle


class SurucuDugumu(Node):
    def __init__(self):
        super().__init__("surucu_dugumu")
        ayar = Ayarlar(self.declare_parameter("ayar_dosyasi", "").value)
        durma = self.declare_parameter("durma_mesafesi_cm", 15.0).value / 100
        self.bekleme = self.declare_parameter("bekleme_s", 2.0).value
        self.surus = Surus(ayar.hiz / 100, durma, ayar.pist_genislik / 100, ayar.yan_uzaklik / 100)
        self.guvenli = 0.0              # harita düğümünden ilk değer gelene kadar kalkma
        self.kizilotesi = False
        self.t_son = self.t_hazir = None
        self.bildirildi = False
        self.son_gelis = None

        self.komut = self.create_publisher(Twist, "/cmd_vel", 10)
        self.create_subscription(Range, "/ses/on", lambda m: self.surus.on_olcum(m.range), 10)
        for taraf in ("sag", "sol"):
            self.create_subscription(Range, f"/ses/{taraf}",
                                     lambda m, t=taraf: self.surus.yan_olcum(t, m.range), 10)
        self.create_subscription(Bool, "/kizilotesi", lambda m: setattr(self, "kizilotesi", m.data), 10)
        self.create_subscription(Float32, "/guvenli_hiz", lambda m: setattr(self, "guvenli", m.data), 10)
        self.create_subscription(String, "/paket", self.paket_geldi, 50)
        self.create_timer(0.5, self.veri_denetle)

    def veri_denetle(self):
        """Sensör verisi kesilirse arabayı durdurur."""
        if self.son_gelis is not None and time.monotonic() - self.son_gelis > VERI_BEKLEME_S:
            self.surus.v = 0.0
            self.komut.publish(Twist())

    def paket_geldi(self, m):
        """Her pakette (60 milisaniyede bir) yeni komut verir."""
        self.son_gelis = time.monotonic()
        p = paket_oku(m.data)
        if p is None or p.durum != 1:
            return
        t = p.ms / 1000
        if self.t_hazir is None:
            self.t_hazir = self.t_son = t
        dt, self.t_son = t - self.t_son, t
        if dt <= 0 or t - self.t_hazir < self.bekleme:
            return
        k = Twist()
        k.linear.x, k.angular.z = map(float, self.surus.adim(dt, math.radians(p.donme), self.guvenli, self.kizilotesi))
        self.komut.publish(k)
        if self.surus.durdu and not self.bildirildi:
            self.bildirildi = True
            self.get_logger().info("Engelin önünde durdu.")


def main():
    rclpy.init()
    try:
        rclpy.spin(SurucuDugumu())
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass


if __name__ == "__main__":
    main()
