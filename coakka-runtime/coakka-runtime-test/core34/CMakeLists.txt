enable_language(CXX)
find_package(Threads REQUIRED)
add_executable(coakka_runtime_core34_regressions main.cc)
set_target_properties(coakka_runtime_core34_regressions PROPERTIES
  CXX_STANDARD 20 CXX_STANDARD_REQUIRED ON CXX_EXTENSIONS OFF)
target_link_libraries(coakka_runtime_core34_regressions PRIVATE
  ${_coakka_native_runtime_target} Threads::Threads ${CMAKE_DL_LIBS})
if(WIN32)
  target_link_libraries(coakka_runtime_core34_regressions PRIVATE ws2_32)
  add_custom_command(TARGET coakka_runtime_core34_regressions POST_BUILD
    COMMAND "${CMAKE_COMMAND}" -E copy_if_different
      $<TARGET_FILE:${_coakka_native_runtime_target}>
      $<TARGET_FILE_DIR:coakka_runtime_core34_regressions>)
endif()
if(MSVC)
  target_compile_options(coakka_runtime_core34_regressions PRIVATE /W4 /WX)
else()
  target_compile_options(coakka_runtime_core34_regressions PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
endif()

function(add_core34_regression name)
  add_test(NAME core34-${name}
    COMMAND coakka_runtime_core34_regressions ${ARGN})
  set_tests_properties(core34-${name} PROPERTIES TIMEOUT 25 RUN_SERIAL TRUE
    LABELS "core34;installed;tcp")
endfunction()

add_core34_regression(closed-reader-per-exchange separate healthy-alternate per-exchange)
add_core34_regression(closed-reader-multiplexed separate healthy-alternate multiplexed)
add_core34_regression(closed-reader-before-deadline separate close-before-deadline)
add_core34_regression(closed-reader-after-deadline separate close-after-deadline)
add_core34_regression(multiplex-credit-retirement separate mux-credit-retirement)
add_core34_regression(combined-stop-queue-empty combined stop)
add_core34_regression(reply-loss-no-replay separate reply-loss multiplexed)
