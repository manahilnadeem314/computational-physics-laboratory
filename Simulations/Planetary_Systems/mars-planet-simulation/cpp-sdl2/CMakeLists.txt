cmake_minimum_required(VERSION 3.14)
project(mars_simulation_sdl2 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(SDL2 REQUIRED)
add_executable(mars_sdl2 mars_simulation_sdl2.cpp)
target_link_libraries(mars_sdl2 PRIVATE SDL2::SDL2 m)
