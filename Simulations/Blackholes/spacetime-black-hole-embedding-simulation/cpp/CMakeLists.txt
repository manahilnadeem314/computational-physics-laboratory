cmake_minimum_required(VERSION 3.14)
project(spacetime_black_hole_embedding_sim CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_executable(black_hole_sim main.cpp)
if(UNIX AND NOT APPLE)
    target_link_libraries(black_hole_sim PRIVATE m)
endif()
