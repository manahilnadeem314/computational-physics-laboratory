cmake_minimum_required(VERSION 3.14)
project(ceres_dwarf_planet_simulation LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_executable(ceres_simulation ceres_simulation.cpp)
if(UNIX AND NOT APPLE)
  target_link_libraries(ceres_simulation PRIVATE m)
endif()
