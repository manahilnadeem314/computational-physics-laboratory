cmake_minimum_required(VERSION 3.16)
project(neptune_3d_simulation VERSION 1.0.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_executable(neptune_sim
    src/main.cpp
    src/neptune_sim.cpp
)
target_include_directories(neptune_sim PRIVATE include)
