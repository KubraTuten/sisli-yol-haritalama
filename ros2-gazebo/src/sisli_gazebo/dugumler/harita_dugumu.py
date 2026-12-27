#!/usr/bin/env python3
"""Haritayı sensör ölçümlerinden çizer. Hesaplar deponun python/cekirdek.py dosyasındadır.

Alır : /paket (mesafeler, jiroskop açısı, engel), /cmd_vel (arabaya verilen hız)
Verir: /harita (duvarlar, yol, engel), /engel_uyarisi, /guvenli_hiz, /gosterge (bilgi paneli),
       /levha (haritanın üstündeki büyük yazı), /ozet (tur sonunda doğruluk), konum (TF)

Arabanın Gazebo'daki gerçek yeri buraya hiç gelmez. Konum = verilen hız × süre + jiroskop açısı,
bu yüzden harita gerçekten biraz sapar. Araba durunca harita, pistin bilinen ölçüleriyle karşılaştırılır.
Bu karşılaştırma yalnızca ekrana yazılır, haritayı değiştirmez.

cekirdek.py'de y ileri, x sağa ve birim santimetredir. ROS'ta x ileri, y sola ve birim metredir.
"""
import csv
import math
from datetime import datetime
from pathlib import Path

import rclpy
from builtin_interfaces.msg import Time
from geometry_msgs.msg import Point, TransformStamped, Twist
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from sensor_msgs.msg import Image
from std_msgs.msg import Bool, ColorRGBA, Float32, String
from tf2_ros import StaticTransformBroadcaster, TransformBroadcaster
from visualization_msgs.msg import Marker, MarkerArray

import gosterge
from ayar import Ayarlar
from benzetim import duvarlar
from cekirdek import SAG, SOL, Sistem
from ozet import ozetle

HARITA, ARABA = "harita", "araba"
RENK = {SAG: (0.18, 0.77, 0.71), SOL: (1.0, 0.72, 0.01)}
KOPUK_CM = 25               # bundan uzak iki duvar noktası çizgiyle birleştirilmez
YUKSEKLIK = 0.15
LEVHA_YERI = (1.42, 0.60)    # levhanın alt kenarının ortası (ileri, sola), metre: pistin dışında kalır
LEVHA_EN = 2.3              # metre
OZET_YERI = (-0.22, 1.03)   # özet kutusu virajın iç tarafındaki boşlukta durur
OZET_EN = 1.4


def nokta(x_cm, y_cm, z=0.0):
    return Point(x=y_cm / 100, y=-x_cm / 100, z=z)


def donus_koy(q, aci):
    q.z, q.w = math.sin(aci / 2), math.cos(aci / 2)


class HaritaDugumu(Node):
    def __init__(self):
        super().__init__("harita_dugumu")
        self.ayar = Ayarlar(self.declare_parameter("ayar_dosyasi", "").value)
        self.klasor = Path(self.declare_parameter("sonuc_klasoru", "sonuclar").value).expanduser()
        self.sistem = Sistem(self.ayar)
        self.hiz = 0.0
        self.engel = None               # son görülen engelin yeri ve yönü
        self.duran_paket = self.no = 0
        self.gezdi = self.yazildi = False
        self.levha_icerigi = None       # levhada şu an yazan

        kalici = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.harita_yayin = self.create_publisher(MarkerArray, "/harita", kalici)
        self.uyari_yayin = self.create_publisher(Bool, "/engel_uyarisi", 10)
        self.guvenli_yayin = self.create_publisher(Float32, "/guvenli_hiz", 10)
        self.panel_yayin = self.create_publisher(Image, "/gosterge", 5)
        self.levha_yayin = self.create_publisher(Marker, "/levha", kalici)
        self.ozet_yayin = self.create_publisher(MarkerArray, "/ozet", kalici)
        self.tf = TransformBroadcaster(self)
        self.sabit_tf = StaticTransformBroadcaster(self)
        self.sensor_yerleri()
        self.create_subscription(Twist, "/cmd_vel", lambda m: setattr(self, "hiz", m.linear.x), 10)
        self.create_subscription(String, "/paket", self.paket_geldi, 50)

    def sensor_yerleri(self):
        a, liste = self.ayar, []
        for ad, x, y, aci in (("ses_on", a.on_ileri, 0, 0), ("ses_sag", a.yan_ileri, -a.yan_uzaklik, -90),
                              ("ses_sol", a.yan_ileri, a.yan_uzaklik, 90)):
            t = TransformStamped()
            t.header.frame_id, t.child_frame_id = ARABA, ad
            t.transform.translation.x, t.transform.translation.y = x / 100, y / 100
            t.transform.translation.z = 0.05
            donus_koy(t.transform.rotation, math.radians(aci))
            liste.append(t)
        self.sabit_tf.sendTransform(liste)

    def paket_geldi(self, m):
        s = self.sistem
        eski = s.son_paket
        hareketli = abs(self.hiz) > 1e-3
        self.ayar.hiz = self.hiz * 100
        simdi = eski.ms / 1000 if eski else 0.0
        if hareketli != s.hareket:
            (s.basla if hareketli else s.dur)(simdi)
        onceki_uyari = s.uyari
        if not s.satir_isle(m.data, simdi):
            return
        self.no += 1
        if s.uyari and s.on_mesafe is not None:
            r, u = math.radians(s.yon), self.ayar.on_ileri + s.on_mesafe
            self.engel = (s.x + u * math.cos(r), s.y + u * math.sin(r), r)
        elif not s.uyari and hareketli:
            self.engel = None           # uyarı bitti: virajın dış duvarı kısa süre engel sanılmış olabilir
        if s.uyari and not onceki_uyari:
            mesafe = f"{s.on_mesafe:.0f} cm" if s.on_mesafe is not None else "mesafe ölçülmedi"
            self.get_logger().warning(f"DİKKAT, ENGEL: {mesafe}, güvenli hız {s.guvenli_hiz:.2f} m/sn")

        self.konum_yayinla(s.son_paket.ms)
        self.uyari_yayin.publish(Bool(data=s.uyari))
        self.guvenli_yayin.publish(Float32(data=float(s.guvenli_hiz)))
        if self.no % 3 == 0:
            self.harita_yayinla()
            self.panel_yayinla()
            self.levha_yayinla()

        self.gezdi = self.gezdi or hareketli
        self.duran_paket = 0 if hareketli else self.duran_paket + 1
        if self.gezdi and self.duran_paket >= 15 and not self.yazildi:
            self.yazildi = True
            self.haritayi_yaz()
            self.ozet_yayinla()
        elif hareketli and self.yazildi:
            self.yazildi = False
            self.ozet_yayin.publish(MarkerArray(markers=[Marker(action=Marker.DELETEALL)]))

    def konum_yayinla(self, ms):
        s, t = self.sistem, TransformStamped()
        t.header.stamp = Time(sec=ms // 1000, nanosec=ms % 1000 * 1000000)
        t.header.frame_id, t.child_frame_id = HARITA, ARABA
        p = nokta(s.x, s.y)
        t.transform.translation.x, t.transform.translation.y = p.x, p.y
        donus_koy(t.transform.rotation, math.radians(s.donus))
        self.tf.sendTransform(t)

    # ---- RViz çizimleri ----
    def _isaret(self, no, tur, renk, boyut, cerceve=HARITA):
        m = Marker(type=tur, action=Marker.ADD, ns="harita", id=no)
        m.header.frame_id = cerceve
        m.color = ColorRGBA(r=renk[0], g=renk[1], b=renk[2], a=1.0)
        m.scale.x, m.scale.y, m.scale.z = boyut
        m.pose.orientation.w = 1.0
        m.frame_locked = cerceve == ARABA
        return m

    def harita_yayinla(self):
        s, liste = self.sistem, []
        if self.engel is None:
            sil = self._isaret(30, Marker.CUBE, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0))
            sil.action = Marker.DELETE
            liste.append(sil)
        for taraf in (SAG, SOL):
            d = s.duvar[taraf]
            cizgi = self._isaret(taraf, Marker.LINE_LIST, RENK[taraf], (0.035, 0.0, 0.0))
            for a, b in zip(d, d[1:]):
                if math.dist(a, b) < KOPUK_CM:
                    cizgi.points += [nokta(*a), nokta(*b)]
            olcum = self._isaret(10 + taraf, Marker.SPHERE_LIST, RENK[taraf], (0.045, 0.045, 0.045))
            olcum.points = [nokta(*p) for p in d]
            liste += [m for m in (cizgi, olcum) if m.points]
        yol = self._isaret(20, Marker.LINE_STRIP, (0.62, 0.7, 0.77), (0.015, 0.0, 0.0))
        yol.points = [nokta(*p, z=0.002) for p in s.iz + [(s.x, s.y)]]
        liste.append(yol)
        if self.engel is not None:
            x, y, r = self.engel
            kutu = self._isaret(30, Marker.CUBE, (0.9, 0.22, 0.23), (0.02, 0.30, YUKSEKLIK))
            kutu.pose.position = nokta(x, y, YUKSEKLIK / 2)
            donus_koy(kutu.pose.orientation, r - math.pi / 2)
            liste.append(kutu)
        kasa = self._isaret(40, Marker.CUBE, (0.93, 0.96, 0.97), (0.15, 0.10, 0.05), ARABA)
        kasa.pose.position.x, kasa.pose.position.z = 0.02, 0.035
        liste.append(kasa)
        self.harita_yayin.publish(MarkerArray(markers=liste))

    def panel_yayinla(self):
        durum = ("Harita çiziliyor." if self.sistem.hareket else
                 "Araba durdu, harita hazır." if self.gezdi else "Hazırlanıyor.")
        r = gosterge.ciz(self.sistem, self.hiz * 100, durum)
        self.panel_yayin.publish(Image(height=r.height, width=r.width, encoding="rgb8", step=r.width * 3,
                                       data=r.tobytes()))

    def levha_yayinla(self):
        """Yazı renkli dikdörtgenlerden oluşur. RViz'in kendi yazısı Türkçe harfleri güvenle göstermiyor,
        resim kaplayınca da eski resim ekranda kalıyor."""
        icerik = gosterge.levha_icerigi(self.sistem, self.sistem.son_paket.durum == 1)
        if icerik == self.levha_icerigi:
            return
        self.levha_icerigi = icerik
        self.levha_yayin.publish(self._resim(0, gosterge.levha(icerik), LEVHA_YERI, LEVHA_EN))

    def _resim(self, no, resim, yer, en):
        """Resmi haritanın düzlemine yatırır. yer: alt kenarın ortası (ileri, sola), en: metre."""
        m = self._isaret(no, Marker.TRIANGLE_LIST, (1.0, 1.0, 1.0), (1.0, 1.0, 1.0))
        olcek = en / resim.width
        ust, sol = yer[0] + resim.height * olcek, yer[1] + en / 2
        for x0, y0, x1, y1, renk in gosterge.dikdortgenler(resim):
            sol_ust, sol_alt, sag_alt, sag_ust = (Point(x=ust - y * olcek, y=sol - x * olcek)
                                                  for x, y in ((x0, y0), (x0, y1), (x1, y1), (x1, y0)))
            m.points += [sol_ust, sol_alt, sag_alt, sol_ust, sag_alt, sag_ust]
            m.colors += [ColorRGBA(r=renk[0] / 255, g=renk[1] / 255, b=renk[2] / 255, a=1.0)] * 6
        return m

    def ozet_yayinla(self):
        o = ozetle(self.sistem)
        liste = [self._resim(0, gosterge.ozet_resmi(o), OZET_YERI, OZET_EN)]
        if o.tam:
            for taraf, d in duvarlar().items():
                cizgi = self._isaret(10 + taraf, Marker.LINE_STRIP, (1.0, 1.0, 1.0), (0.008, 0.0, 0.0))
                cizgi.points = [nokta(*p, z=0.04) for p in d]
                liste.append(cizgi)
            olcum = self._isaret(20, Marker.SPHERE_LIST, (1.0, 1.0, 1.0), (0.06, 0.06, 0.06))
            for p, iyi in o.noktalar:
                olcum.points.append(nokta(*p, z=0.05))
                olcum.colors.append(ColorRGBA(r=0.1 if iyi else 1.0, g=0.85 if iyi else 0.1, b=0.3 if iyi else 0.1, a=1.0))
            liste.append(olcum)
            self.get_logger().info(f"Doğruluk: {o.toplam} noktanın {o.uygun} tanesi 5 cm içinde, "
                                   f"ortalama sapma {o.ortalama:.1f} cm, en çok {o.en_cok:.1f} cm")
        self.ozet_yayin.publish(MarkerArray(markers=liste))

    def haritayi_yaz(self):
        """python/harita.py ile aynı biçim: test/olcum_karsilastir.py bu dosyayı okur."""
        s = self.sistem
        satirlar = [["taraf", "x_cm", "y_cm"]]
        for taraf, ad in ((SAG, "sag"), (SOL, "sol")):
            satirlar += [[ad, f"{p.x:.1f}", f"{p.y:.1f}"] for p in s.duvar[taraf]]
        try:
            self.klasor.mkdir(parents=True, exist_ok=True)
            for ad in (f"harita_{datetime.now():%Y%m%d_%H%M%S}.csv", "son_harita.csv"):
                with open(self.klasor / ad, "w", newline="", encoding="utf-8") as d:
                    csv.writer(d).writerows(satirlar)
        except OSError as hata:
            self.get_logger().error(f"Harita dosyaya yazılamadı: {hata}")
            return
        self.get_logger().info(f"Harita yazıldı: {self.klasor / 'son_harita.csv'}  "
                               f"(dönüş {s.donus:+.1f} derece, {len(satirlar) - 1} duvar noktası)")


def main():
    rclpy.init()
    try:
        rclpy.spin(HaritaDugumu())
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass


if __name__ == "__main__":
    main()
