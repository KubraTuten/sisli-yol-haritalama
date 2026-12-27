#!/usr/bin/env python3
"""Kamera görüntüsüne sis ekler.

Alır : /ham/kamera/image, /ham/kamera/depth_image   Verir: /kamera

Her görüntü noktası, uzaklığına göre sis rengine karışır: kalan = e^(-k × uzaklık), k = 3,912 / görüş mesafesi
(Koschmieder bağıntısı: görüş mesafesinde karşıtlığın %2'si kalır).
Gazebo'nun parçacık sisi kullanılmadı, çünkü denemede öndeki ses sensörünün ölçümünü de bozdu.
"""
import numpy as np
import rclpy
from PIL import Image as Resim
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image

SIS_RENGI = np.array([205, 210, 215], dtype=np.float32)
EN_UZAK_M = 10.0


def sis_ekle(renkli, uzaklik, gorus_m, bulut=None):
    """renkli: (boy, en, 3) uint8. uzaklik: (boy, en) metre, sonsuz olabilir. bulut: yoğunluk çarpanı."""
    d = np.nan_to_num(uzaklik, nan=EN_UZAK_M, posinf=EN_UZAK_M, neginf=0.0)
    k = 3.912 / gorus_m * (1.0 if bulut is None else bulut)
    kalan = np.exp(-k * d)[..., None].astype(np.float32)
    return (renkli * kalan + SIS_RENGI * (1 - kalan)).astype(np.uint8)


class SisDugumu(Node):
    def __init__(self):
        super().__init__("sis_dugumu")
        self.sis = self.declare_parameter("sis", True).value
        self.gorus = max(1.0, self.declare_parameter("gorus_mesafesi_cm", 25.0).value) / 100
        self.uzaklik = None
        self.kare = 0
        # Yavaşça kayan bulutlu doku
        kaba = np.random.default_rng(3).integers(0, 255, (6, 12), dtype=np.uint8)
        doku = Resim.fromarray(np.hstack([kaba, kaba[:, :1]])).resize((960, 300), Resim.BICUBIC)
        self.doku = 0.75 + 0.5 * np.asarray(doku, dtype=np.float32) / 255
        self.yayin = self.create_publisher(Image, "/kamera", 5)
        self.create_subscription(Image, "/ham/kamera/depth_image", self.uzaklik_geldi, qos_profile_sensor_data)
        self.create_subscription(Image, "/ham/kamera/image", self.renkli_geldi, qos_profile_sensor_data)

    def uzaklik_geldi(self, m):
        self.uzaklik = np.frombuffer(m.data, dtype=np.float32).reshape(m.height, m.width)

    def renkli_geldi(self, m):
        if self.sis:
            if self.uzaklik is None:
                return
            renkli = np.frombuffer(m.data, dtype=np.uint8).reshape(m.height, m.width, 3)
            self.kare += 2
            bulut = np.roll(self.doku, self.kare, axis=1)[:m.height, :m.width]
            m.data = sis_ekle(renkli, self.uzaklik, self.gorus,
                              bulut if bulut.shape == self.uzaklik.shape else None).tobytes()
        self.yayin.publish(m)


def main():
    rclpy.init()
    try:
        rclpy.spin(SisDugumu())
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass


if __name__ == "__main__":
    main()
