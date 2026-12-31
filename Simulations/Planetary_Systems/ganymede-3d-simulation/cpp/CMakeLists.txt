cmake_minimum_required(VERSION 3.16)
project(ganymede_3d_simulation LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_executable(ganymede_sim ganymede_simulation.cpp)
if (UNIX AND NOT APPLE)
  target_link_libraries(ganymede_sim PRIVATE m)
endif()
