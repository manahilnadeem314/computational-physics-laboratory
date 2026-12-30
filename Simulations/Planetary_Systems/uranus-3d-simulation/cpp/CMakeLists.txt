cmake_minimum_required(VERSION 3.16)
project(uranus_3d_simulation LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_executable(uranus_sim main.cpp)
if(UNIX AND NOT APPLE)
    target_link_libraries(uranus_sim PRIVATE m)
endif()
