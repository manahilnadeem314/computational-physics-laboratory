cmake_minimum_required(VERSION 3.14)
project(white_dwarf_sim LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_executable(white_dwarf_sim white_dwarf_sim.cpp)
if(UNIX AND NOT APPLE)
  target_link_libraries(white_dwarf_sim PRIVATE m)
endif()
