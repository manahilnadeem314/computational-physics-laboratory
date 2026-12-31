cmake_minimum_required(VERSION 3.16)
project(europa_sim VERSION 0.1.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_library(europa_sim_lib
    src/europa_sim.cpp
)
target_include_directories(europa_sim_lib PUBLIC include)

add_executable(europa_sim
    src/main.cpp
)
target_link_libraries(europa_sim PRIVATE europa_sim_lib)
