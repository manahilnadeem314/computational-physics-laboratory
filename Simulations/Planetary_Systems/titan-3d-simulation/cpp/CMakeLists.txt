cmake_minimum_required(VERSION 3.14)
project(titan_3d_simulation LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_executable(titan_sim src/main.cpp)
