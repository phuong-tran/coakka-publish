cmake_minimum_required(VERSION 3.20)
project(CoAkkaHttpFixedResponseBenchmarks LANGUAGES C CXX)

find_package(CoAkkaHttpHost 2.3.0 EXACT REQUIRED CONFIG)

add_executable(http-fixed-c fixed.c)
add_executable(http-fixed-cpp fixed.cpp)
set_target_properties(http-fixed-c PROPERTIES C_STANDARD 11
    C_STANDARD_REQUIRED YES C_EXTENSIONS NO)
set_target_properties(http-fixed-cpp PROPERTIES CXX_STANDARD 20
    CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS NO)

foreach(fixture http-fixed-c http-fixed-cpp)
  target_link_libraries(${fixture} PRIVATE CoAkkaHttp::host)
  target_compile_options(${fixture} PRIVATE -Wall -Wextra -Wpedantic -Werror)
endforeach()
