cmake_minimum_required(VERSION 3.10)
project(OfflineBlackholeSimulator CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(SDL2 REQUIRED)

add_executable(blackhole_sim blackhole_sim.cpp)
target_include_directories(blackhole_sim PRIVATE ${SDL2_INCLUDE_DIRS})
target_link_libraries(blackhole_sim PRIVATE ${SDL2_LIBRARIES})
if(UNIX AND NOT APPLE)
    target_link_libraries(blackhole_sim PRIVATE m)
endif()
