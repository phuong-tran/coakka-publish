#ifndef COAKKA_LANE_FIXTURE_CHECKS_H
#define COAKKA_LANE_FIXTURE_CHECKS_H
#include <stdio.h>
#include <stdlib.h>

#ifdef __cplusplus
[[noreturn]]
#else
_Noreturn
#endif
static void coakka_lane_fixture_failure(const char *expression,
                                        const char *file, int line) {
  fprintf(stderr, "lane fixture assertion failed: %s (%s:%d)\n", expression,
          file, line);
  fflush(stderr);
  _Exit(EXIT_FAILURE);
}

#define COAKKA_LANE_CHECK(expression)                                          \
  ((expression)                                                                \
       ? (void)0                                                               \
       : coakka_lane_fixture_failure(#expression, __FILE__, __LINE__))
#endif
