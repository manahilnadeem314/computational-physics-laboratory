cmake_minimum_required(VERSION 3.16)
project(neutron_star_pulsar_sim LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_executable(pulsar_sim pulsar_sim.cpp)

if(MSVC)
    target_compile_options(pulsar_sim PRIVATE /W4 /WX)
else()
    target_compile_options(pulsar_sim PRIVATE -Wall -Wextra -Wpedantic -Werror)
endif()
