cmake_minimum_required(VERSION 3.8)
project(sisli_gazebo NONE)

find_package(ament_cmake REQUIRED)

# Harita hesabı kopyalanmaz: deponun python klasöründeki dosyalar aynen kullanılır.
set(DEPO_PYTHON "${CMAKE_CURRENT_SOURCE_DIR}/../../../python")

install(PROGRAMS
  dugumler/sensor_dugumu.py
  dugumler/harita_dugumu.py
  dugumler/surucu_dugumu.py
  dugumler/sis_dugumu.py
  DESTINATION lib/${PROJECT_NAME})
install(FILES
  dugumler/ses_yankisi.py
  dugumler/surus.py
  dugumler/gosterge.py
  dugumler/ozet.py
  ${DEPO_PYTHON}/cekirdek.py
  ${DEPO_PYTHON}/ayar.py
  ${DEPO_PYTHON}/benzetim.py
  ${DEPO_PYTHON}/../test/olcum_karsilastir.py
  DESTINATION lib/${PROJECT_NAME})
install(DIRECTORY launch ayar modeller dunya rviz
  DESTINATION share/${PROJECT_NAME})

ament_package()
