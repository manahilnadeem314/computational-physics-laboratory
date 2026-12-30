cmake_minimum_required(VERSION 3.14)
project(mars_simulation_console LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_executable(mars_console mars_simulation_console.cpp)
target_link_libraries(mars_console PRIVATE m)
