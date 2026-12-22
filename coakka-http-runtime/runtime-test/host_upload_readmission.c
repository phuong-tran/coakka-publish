#ifndef _WIN32
#define _POSIX_C_SOURCE 200809L
#endif
#ifdef __cplusplus
extern "C" {
#endif
#include "test_support.h"
#ifdef __cplusplus
}
#endif

#include <stdlib.h>
#include <string.h>
#include <time.h>
#ifdef _WIN32
#include <windows.h>
#endif

enum { requests = 3, prefix_bytes = 128, upload_bytes = 512 };

typedef struct upload {
  coakka_http_host_exchange_t id;
  uint8_t data[upload_bytes];
  size_t length;
  int ended;
  int terminal;
} upload_t;

static void marker(const char *text) {
  puts(text);
  fflush(stdout);
}

static int command(const char *expected) {
  char line[16];
  return fgets(line, sizeof(line), stdin) != NULL &&
         strcmp(line, expected) == 0;
}

static int same_id(coakka_http_host_exchange_t a,
                   coakka_http_host_exchange_t b) {
  return a.slot == b.slot && a.generation == b.generation;
}

static int exercise(test_service_t *owner, int poll) {
  upload_t items[requests];
  memset(items, 0, sizeof(items));
  unsigned admitted = 0, terminals = 0;
  int ok = 1;
  uint64_t deadline = 0;
  coakka_http_host_response_t stale;
  TEST_CHECK(test_now_ms(&deadline) &&
             deadline <= UINT64_MAX - TEST_IO_TIMEOUT_MS);
  deadline += TEST_IO_TIMEOUT_MS;
  while (terminals < requests || !items[0].ended) {
    uint64_t now = 0;
    TEST_CHECK(test_now_ms(&now) && now < deadline);
    const coakka_http_host_status_t status = test_take(owner, poll ? 0U : 500U);
    if (status == COAKKA_HTTP_HOST_TIMEOUT) {
      if (poll) {
#ifdef _WIN32
        Sleep(1);
#else
        const struct timespec pause = {0, 1000000L};
        (void)nanosleep(&pause, NULL);
#endif
      }
      continue;
    }
    TEST_CHECK(status == COAKKA_HTTP_HOST_OK);
    const coakka_http_host_exchange_t id = owner->event.exchange;
    const uint32_t kind = owner->event.kind;
    unsigned index = 0;
    while (index < admitted && !same_id(items[index].id, id))
      ++index;
    if (kind == COAKKA_HTTP_HOST_REQUEST) {
      TEST_CHECK(index == admitted && admitted < requests);
      items[admitted++].id = id;
      TEST_CHECK(test_release(owner));
      continue;
    }
    TEST_CHECK(index < admitted);
    upload_t *item = &items[index];
    if (kind == COAKKA_HTTP_HOST_REQUEST_DATA) {
      const size_t limit = index == 0U ? prefix_bytes : upload_bytes;
      TEST_CHECK(!item->ended && owner->event.data.size != 0U &&
                 owner->event.data.size <= limit - item->length);
      memcpy(item->data + item->length, owner->event.data.data,
             owner->event.data.size);
      item->length += owner->event.data.size;
      TEST_CHECK(test_release(owner));
      if (index == 0U && item->length == prefix_bytes) {
        // Only the next read is gated. No payload lease survives this marker.
        for (size_t i = 0; i < prefix_bytes; ++i)
          TEST_CHECK(item->data[i] == (uint8_t)i);
        marker("DATA-RETURNED");
        TEST_CHECK(command("read\n"));
      }
    } else if (kind == COAKKA_HTTP_HOST_REQUEST_CANCELLED) {
      TEST_CHECK(index == 0U && !item->ended && item->length == prefix_bytes);
      item->ended = 1;
      TEST_CHECK(test_release(owner));
      marker("CANCEL-RETURNED");
    } else if (kind == COAKKA_HTTP_HOST_REQUEST_END) {
      TEST_CHECK(index != 0U && !item->ended && item->length == upload_bytes);
      item->ended = 1;
      TEST_CHECK(test_release(owner));
      coakka_http_host_response_t reply;
      coakka_http_host_response_init(&reply);
      reply.status_code = 200U;
      reply.body.data = item->data;
      reply.body.size = item->length;
      TEST_CHECK(coakka_http_host_respond(owner->service, id, &reply) ==
                 COAKKA_HTTP_HOST_OK);
    } else {
      // Exchange TERMINAL can precede the reader's CANCELLED event.
      TEST_CHECK(kind == COAKKA_HTTP_HOST_REQUEST_TERMINAL && !item->terminal);
      item->terminal = 1;
      ++terminals;
      TEST_CHECK(test_release(owner));
    }
  }
  TEST_CHECK(admitted == requests && items[1].ended && items[2].ended);
  coakka_http_host_response_init(&stale);
  stale.status_code = 200U;
  TEST_CHECK(coakka_http_host_respond(owner->service, items[0].id, &stale) ==
             COAKKA_HTTP_HOST_STALE_EXCHANGE);
  TEST_CHECK(test_take(owner, 0U) == COAKKA_HTTP_HOST_TIMEOUT);
  marker("TERMINALS 3");
  TEST_CHECK(command("stop\n"));
cleanup:
  return ok;
}

int main(int argc, char **argv) {
  if (argc != 5 || (strcmp(argv[1], "2") && strcmp(argv[1], "3")) ||
      (strcmp(argv[2], "poll") && strcmp(argv[2], "wait")) ||
      coakka_http_host_abi_version() != 10U || !test_platform_open())
    return EXIT_FAILURE;
  int ok = 1;
  test_service_t owner;
  test_service_init(&owner);
  coakka_http_host_configuration_t config;
  coakka_http_host_configuration_init(&config);
  config.protocol = argv[1][0] == '2' ? COAKKA_HTTP_HOST_PROTOCOL_HTTP_2
                                      : COAKKA_HTTP_HOST_PROTOCOL_HTTP_3;
  config.bind_address = test_text("127.0.0.1");
  config.security = COAKKA_HTTP_HOST_SECURITY_TLS;
  config.credential_generation = 1U;
  config.credential_id = test_text("readmission");
  config.certificate_chain_file = test_text(argv[3]);
  config.private_key_file = test_text(argv[4]);
  coakka_http_host_route_t route;
  coakka_http_host_route_init(&route);
  route.route_id = route.handler_binding_id = 1U;
  route.method = test_text("POST");
  route.encoded_path_pattern = test_text("/form");
  route.flags = COAKKA_HTTP_HOST_ROUTE_STREAMING_REQUEST;
  uint16_t port = 0U;
  coakka_http_host_drain_state_t state = COAKKA_HTTP_HOST_DRAIN_NOT_STARTED;
  TEST_CHECK(test_service_open(&owner, &config, &route, 1U));
  TEST_CHECK(coakka_http_host_service_port(owner.service, &port) ==
                 COAKKA_HTTP_HOST_OK &&
             port != 0U);
  printf("READY %u\n", (unsigned)port);
  fflush(stdout);
  TEST_CHECK(exercise(&owner, strcmp(argv[2], "poll") == 0));
  TEST_CHECK(coakka_http_host_service_begin_drain(owner.service) ==
             COAKKA_HTTP_HOST_OK);
  TEST_CHECK(coakka_http_host_service_wait_drained(
                 owner.service, 5000U, &state) == COAKKA_HTTP_HOST_OK &&
             state == COAKKA_HTTP_HOST_DRAIN_COMPLETE);
  TEST_CHECK(coakka_http_host_service_stop(owner.service) ==
                 COAKKA_HTTP_HOST_OK &&
             test_service_close(&owner));
  config.port = port;
  TEST_CHECK(test_service_open(&owner, &config, &route, 1U) &&
             test_service_close(&owner));
  marker("REOPENED");
cleanup:
  return test_finish("upload-readmission", ok, test_service_close(&owner));
}
