cmake_minimum_required(VERSION 3.16)
project(ring_system_roche_sandbox LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_executable(roche_sandbox roche_sandbox.cpp)

if(MSVC)
    target_compile_options(roche_sandbox PRIVATE /W4 /WX)
else()
    target_compile_options(roche_sandbox PRIVATE -Wall -Wextra -Wpedantic -Werror)
endif()
