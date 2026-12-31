cmake_minimum_required(VERSION 3.14)
project(lunar_phases_simulation CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_executable(lunar_phases lunar_phases.cpp)
