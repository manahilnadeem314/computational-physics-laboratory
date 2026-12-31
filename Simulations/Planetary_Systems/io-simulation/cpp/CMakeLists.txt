cmake_minimum_required(VERSION 3.16)
project(io_volcanic_sim CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

if(MSVC)
    add_compile_options(/W4)
else()
    add_compile_options(-Wall -Wextra -Wpedantic)
endif()

add_executable(io_sim
    src/main.cpp
    src/io_sim.cpp
)

target_include_directories(io_sim PRIVATE include)
