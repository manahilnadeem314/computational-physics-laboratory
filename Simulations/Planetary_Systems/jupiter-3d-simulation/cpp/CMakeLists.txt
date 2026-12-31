cmake_minimum_required(VERSION 3.16)
project(jupiter_simulation VERSION 1.0.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(OpenGL REQUIRED)
find_package(glfw3 3.3 REQUIRED)
find_package(glm REQUIRED)

add_executable(jupiter_simulation src/main.cpp)

target_link_libraries(jupiter_simulation PRIVATE
    OpenGL::GL
    glfw
    glm::glm
)

if(APPLE)
    target_compile_definitions(jupiter_simulation PRIVATE GL_SILENCE_DEPRECATION)
endif()
