"""Her şeyi tek komutla açar: Gazebo, sis, sensörler, harita, sürücü ve RViz.

  ros2 launch sisli_gazebo sisli_yol.launch.py
  ros2 launch sisli_gazebo sisli_yol.launch.py sis:=false       sissiz, karşılaştırma için
  ros2 launch sisli_gazebo sisli_yol.launch.py gorus_mesafesi_cm:=60   daha hafif sis
  ros2 launch sisli_gazebo sisli_yol.launch.py surucu:=false    arabayı siz sürersiniz
  ros2 launch sisli_gazebo sisli_yol.launch.py pencere:=false rviz:=false   ekransız deneme
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (AppendEnvironmentVariable, DeclareLaunchArgument, IncludeLaunchDescription)
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PythonExpression
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

# ROS 2 Jazzy + Gazebo Harmonic içindir. Başka sürümde önce buraya ve ayar/kopru.yaml içindeki
# "gz.msgs" adlarına bakın.
GAZEBO_SURUMU = "8"


def generate_launch_description():
    paket = get_package_share_directory("sisli_gazebo")
    dunya = os.path.join(paket, "dunya", "sisli_pist.sdf")
    ayar = {"ayar_dosyasi": os.path.join(paket, "ayar", "gazebo_ayarlari.ini")}
    pencere = LaunchConfiguration("pencere")

    def dugum(ad, **secenek):
        return Node(package="sisli_gazebo", executable=f"{ad}.py", name=ad, output="screen", **secenek)

    return LaunchDescription([
        DeclareLaunchArgument("sis", default_value="true", description="Sis olsun mu"),
        DeclareLaunchArgument("gorus_mesafesi_cm", default_value="25.0", description="Siste kameranın görüş mesafesi"),
        DeclareLaunchArgument("surucu", default_value="true", description="Araba kendi kendine sürülsün mü"),
        DeclareLaunchArgument("rviz", default_value="true", description="Harita penceresi açılsın mı"),
        DeclareLaunchArgument("pencere", default_value="true", description="Gazebo penceresi açılsın mı"),
        DeclareLaunchArgument("sonuc_klasoru", default_value="sonuclar", description="Haritanın yazıldığı klasör"),
        DeclareLaunchArgument("tohum", default_value="1", description="Ölçüm oynamasının rastgelelik sayısı"),
        AppendEnvironmentVariable("GZ_SIM_RESOURCE_PATH", os.path.join(paket, "modeller")),

        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(
                get_package_share_directory("ros_gz_sim"), "launch", "gz_sim.launch.py")),
            launch_arguments={
                "gz_args": PythonExpression(["'-r ", dunya, "' if '", pencere, "' == 'true' else '-r -s ", dunya, "'"]),
                "gz_version": GAZEBO_SURUMU,
                "on_exit_shutdown": "true",
            }.items()),
        Node(package="ros_gz_sim", executable="create", name="sis_ekle", output="screen",
             condition=IfCondition(LaunchConfiguration("sis")),
             arguments=["-world", "sisli_pist", "-name", "sis",
                        "-file", os.path.join(paket, "modeller", "sis", "model.sdf")]),
        Node(package="ros_gz_bridge", executable="parameter_bridge", name="kopru", output="screen",
             parameters=[{"config_file": os.path.join(paket, "ayar", "kopru.yaml")}]),

        dugum("sensor_dugumu", parameters=[{"tohum": LaunchConfiguration("tohum")}]),
        dugum("sis_dugumu", parameters=[{
            "sis": ParameterValue(LaunchConfiguration("sis"), value_type=bool),
            "gorus_mesafesi_cm": ParameterValue(LaunchConfiguration("gorus_mesafesi_cm"), value_type=float)}]),
        dugum("harita_dugumu", parameters=[ayar, {"sonuc_klasoru": LaunchConfiguration("sonuc_klasoru")}]),
        dugum("surucu_dugumu", parameters=[ayar], condition=IfCondition(LaunchConfiguration("surucu"))),
        Node(package="rviz2", executable="rviz2", name="rviz2", output="log",
             condition=IfCondition(LaunchConfiguration("rviz")),
             arguments=["-d", os.path.join(paket, "rviz", "sisli_yol.rviz")],
             parameters=[{"use_sim_time": True}]),
    ])
