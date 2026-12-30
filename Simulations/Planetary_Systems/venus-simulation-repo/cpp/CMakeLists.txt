cmake_minimum_required(VERSION 3.14)
project(venus_simulation LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_executable(venus_sim main.cpp)
if(UNIX AND NOT APPLE)
    target_link_libraries(venus_sim PRIVATE m)
endif()
