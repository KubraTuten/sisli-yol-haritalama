#!/usr/bin/env python3
"""Pistin Gazebo dosyasını üretir: src/sisli_gazebo/dunya/sisli_pist.sdf

Ölçüler deponun python/benzetim.py dosyasından alınır, iki simülasyonun pisti aynı kalır.
Pist değişirse: python3 pist_uret.py   ve ardından ./baslat.sh
"""
import math
import sys
from pathlib import Path

KLASOR = Path(__file__).resolve().parent
sys.path.insert(0, str(KLASOR.parent / "python"))
from benzetim import DUZ1, ENGEL_YERI, PIST_GENISLIK, VIRAJ_BOYU, yana_kay  # noqa: E402

CIKTI = KLASOR / "src/sisli_gazebo/dunya/sisli_pist.sdf"
DUVAR_BOYU, DUVAR_KALINLIK = 0.15, 0.01     # metre
VIRAJ_PARCASI = 18                          # viraj duvarı kaç düz parçadan oluşsun
KARTON, KIRMIZI, YOL = "0.62 0.44 0.26 1", "0.85 0.1 0.1 1", "0.22 0.23 0.25 1"

# Gazebo penceresinin parçaları
GIZLI_EKLENTI = """
      <plugin filename="{dosya}" name="{dosya}">
        <gz-gui><property key="resizable" type="bool">false</property>
          <property key="width" type="double">5</property><property key="height" type="double">5</property>
          <property key="state" type="string">floating</property>
          <property key="showTitleBar" type="bool">false</property></gz-gui>
      </plugin>"""
KOSE_EKLENTI = """
      <plugin filename="{dosya}" name="{dosya}">
        <gz-gui><property type="bool" key="showTitleBar">false</property>
          <property type="bool" key="resizable">false</property>
          <property type="double" key="height">72</property><property type="double" key="width">{en}</property>
          <property type="double" key="z">1</property><property type="string" key="state">floating</property>
          <anchors target="3D View"><line own="{sol}" target="{sol}"/><line own="bottom" target="bottom"/></anchors></gz-gui>
        {icerik}
      </plugin>"""


def gazebo(s, yana):
    """Pistteki nokta, metre. Gazebo'da x ileri, y sola: (x, y) = (ileri, -sağ)."""
    sag, ileri = yana_kay(s, yana)
    return ileri / 100, -sag / 100


def kutu(ad, a, b, boy, kalinlik, renk, kayma=0.0):
    """a noktasından b noktasına kutu. kayma: kutuyu sağa (artı) ya da sola iter."""
    aci = math.atan2(b[1] - a[1], b[0] - a[0])
    x = (a[0] + b[0]) / 2 + kayma * math.sin(aci)
    y = (a[1] + b[1]) / 2 - kayma * math.cos(aci)
    sekil = f"<geometry><box><size>{math.dist(a, b):.4f} {kalinlik} {boy}</size></box></geometry>"
    return f"""
        <collision name="{ad}_c"><pose>{x:.4f} {y:.4f} {boy / 2} 0 0 {aci:.4f}</pose>{sekil}</collision>
        <visual name="{ad}_g"><pose>{x:.4f} {y:.4f} {boy / 2} 0 0 {aci:.4f}</pose>{sekil}
          <material><ambient>{renk}</ambient><diffuse>{renk}</diffuse></material></visual>"""


def uret():
    yari = PIST_GENISLIK / 2
    viraj_sonu = DUZ1 + VIRAJ_BOYU
    adimlar = [-20, *(DUZ1 + VIRAJ_BOYU * i / VIRAJ_PARCASI for i in range(VIRAJ_PARCASI + 1)),
               ENGEL_YERI + 20]
    assert viraj_sonu < ENGEL_YERI
    duvarlar = ""
    for ad, yan in (("sag", yari), ("sol", -yari)):
        noktalar = [gazebo(s, yan) for s in adimlar]
        kayma = math.copysign(DUVAR_KALINLIK / 2, yan)      # iç yüz tam pist genişliğinde kalsın
        duvarlar += "".join(kutu(f"{ad}{i}", a, b, DUVAR_BOYU, DUVAR_KALINLIK, KARTON, kayma)
                            for i, (a, b) in enumerate(zip(noktalar, noktalar[1:])))
    engel = kutu("engel", gazebo(ENGEL_YERI, 15), gazebo(ENGEL_YERI, -15), DUVAR_BOYU, 0.01, KIRMIZI, -0.005)
    cizgi = kutu("cizgi", gazebo(0, yari), gazebo(0, -yari), 0.001, 0.02, "1 1 1 1")
    eklentiler = "".join(GIZLI_EKLENTI.format(dosya=d) for d in (
        "GzSceneManager", "InteractiveViewControl", "CameraTracking", "MarkerManager", "SelectEntities"))
    eklentiler += KOSE_EKLENTI.format(dosya="WorldControl", en=121, sol="left", icerik="<play_pause>true</play_pause>"
                                      "<step>true</step><start_paused>false</start_paused><use_event>true</use_event>")
    eklentiler += KOSE_EKLENTI.format(dosya="WorldStats", en=290, sol="right", icerik="<sim_time>true</sim_time>"
                                      "<real_time_factor>true</real_time_factor>")
    return f"""<?xml version="1.0"?>
<!-- pist_uret.py üretir, elle değiştirmeyin. -->
<sdf version="1.9">
  <world name="sisli_pist">
    <physics name="fizik" type="ignored">
      <max_step_size>0.002</max_step_size>
      <real_time_factor>1.0</real_time_factor>
    </physics>
    <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
    <plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
    <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
    <plugin filename="gz-sim-sensors-system" name="gz::sim::systems::Sensors">
      <render_engine>ogre2</render_engine>
    </plugin>
    <plugin filename="gz-sim-imu-system" name="gz::sim::systems::Imu"/>

    <gui fullscreen="false">
      <plugin filename="MinimalScene" name="3D View">
        <gz-gui><title>3D View</title><property type="bool" key="showTitleBar">false</property>
          <property type="string" key="state">docked</property></gz-gui>
        <engine>ogre2</engine><scene>scene</scene>
        <ambient_light>0.75 0.75 0.78</ambient_light>
        <background_color>0.72 0.75 0.78</background_color>
        <camera_pose>-0.55 0.35 1.55 0 0.95 0.12</camera_pose>
      </plugin>{eklentiler}
    </gui>
    <scene>
      <ambient>0.75 0.75 0.78 1</ambient>
      <background>0.72 0.75 0.78 1</background>
      <grid>false</grid>
      <shadows>false</shadows>
    </scene>
    <light type="directional" name="gunes">
      <cast_shadows>false</cast_shadows>
      <pose>0 0 5 0 0 0</pose>
      <diffuse>0.7 0.7 0.7 1</diffuse>
      <specular>0.1 0.1 0.1 1</specular>
      <direction>-0.3 0.2 -0.9</direction>
    </light>

    <model name="zemin">
      <static>true</static>
      <link name="zemin">
        <collision name="c"><geometry><plane><normal>0 0 1</normal><size>10 10</size></plane></geometry></collision>
        <visual name="g"><geometry><plane><normal>0 0 1</normal><size>10 10</size></plane></geometry>
          <material><ambient>{YOL}</ambient><diffuse>{YOL}</diffuse></material></visual>
      </link>
    </model>

    <model name="pist">
      <static>true</static>
      <link name="duvarlar">{duvarlar}
      </link>
    </model>

    <model name="engel">
      <static>true</static>
      <link name="engel">{engel}
      </link>
    </model>

    <model name="baslangic_cizgisi">
      <static>true</static>
      <link name="cizgi">{cizgi}
      </link>
    </model>

    <include>
      <uri>model://araba</uri>
      <name>araba</name>
      <pose>0 0 0.002 0 0 0</pose>
    </include>
  </world>
</sdf>
"""


if __name__ == "__main__":
    CIKTI.write_text(uret(), encoding="utf-8")
    print(f"Yazıldı: {CIKTI}")
