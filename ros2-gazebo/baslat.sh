#!/usr/bin/env bash
# Tek komutla derler ve açar.   ./baslat.sh   ya da örneğin   ./baslat.sh sis:=false
cd "$(dirname "$(readlink -f "$0")")" || exit 1

if [ -z "$ROS_DISTRO" ]; then
    if [ -f /opt/ros/jazzy/setup.bash ]; then
        source /opt/ros/jazzy/setup.bash
    else
        echo "ROS 2 Jazzy bulunamadı. Kurulu sürümler: $(ls /opt/ros 2>/dev/null || echo yok)"
        echo "README.md dosyasındaki 'Sürüm farklıysa' bölümüne bakın."
        exit 1
    fi
fi
if [ "$ROS_DISTRO" != "jazzy" ]; then
    echo "UYARI: Bu paket ROS 2 Jazzy ile denendi, sizde $ROS_DISTRO var. Açılmayabilir."
fi
for p in ros_gz_sim ros_gz_bridge rviz2; do
    if ! ros2 pkg prefix "$p" >/dev/null 2>&1; then
        echo "Eksik paket: $p. Şunu çalıştırın:"
        echo "  sudo apt install ros-$ROS_DISTRO-ros-gz ros-$ROS_DISTRO-rviz2"
        exit 1
    fi
done

colcon build --packages-select sisli_gazebo || exit 1
source install/setup.bash
exec ros2 launch sisli_gazebo sisli_yol.launch.py "$@"
