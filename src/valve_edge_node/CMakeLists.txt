cmake_minimum_required(VERSION 3.0.2)
project(valve_edge_node)

find_package(catkin REQUIRED COMPONENTS rospy std_msgs sensor_msgs irrigation_msgs)
catkin_python_setup()
catkin_package(CATKIN_DEPENDS rospy std_msgs sensor_msgs irrigation_msgs)

catkin_install_python(PROGRAMS
  scripts/edge_node.py
  scripts/step_response.py
  DESTINATION ${CATKIN_PACKAGE_BIN_DESTINATION})

install(DIRECTORY config launch
  DESTINATION ${CATKIN_PACKAGE_SHARE_DESTINATION}
  OPTIONAL)
