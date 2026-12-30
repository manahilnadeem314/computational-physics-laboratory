cmake_minimum_required(VERSION 3.14)
project(mercury_3d_simulation LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_executable(mercury_sim
    src/main.cpp
)

if(MSVC)
    target_compile_options(mercury_sim PRIVATE /W4)
else()
    target_compile_options(mercury_sim PRIVATE -Wall -Wextra -O2)
endif()
