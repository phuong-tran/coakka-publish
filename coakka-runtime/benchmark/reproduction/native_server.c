#define _POSIX_C_SOURCE 200809L

#include "coakka/v2/client.h"
#include "coakka/v2/control.h"
#include "coakka/v2/runtime.h"
#include "coakka/v2/runtime_startup.h"
#include "coakka/v2/runtime_transport_config.h"
#include "coakka/v2/transport.h"
#include "coakka/v2/utils.h"

#include <arpa/inet.h>
#include <errno.h>
#include <poll.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>

int coakka_perf_admit_loaded_images(void);

enum {
  PAYLOAD_BYTES = 32,
  QUEUE_CAPACITY = 256,
  REQUEST_WAIT_MS = 100,
  CONTROLLER_WAIT_MS = 120000,
};

static const char address[] = "127.0.0.1";
static const char target[] = "svc.echo";
static const uint8_t payload[] = "xxxxxxxxxxxxxxxx" "xxxxxxxxxxxxxxxx";
_Static_assert(sizeof(payload) - 1 == PAYLOAD_BYTES, "fixed payload size");

typedef struct {
  coakka_v2_runtime_t *runtime;
  coakka_v2_host_handles_t handles;
  coakka_v2_request_reader_t *reader;
  pthread_t worker;
  const char *worker_failure;
  coakka_v2_status_t worker_status;
  bool runtime_started;
  bool worker_started;
  _Alignas(64) atomic_bool stopping;
  _Alignas(64) _Atomic uint64_t owned_receipts;
} server_t;

static int check_status(coakka_v2_status_t status, const char *operation) {
  if (status == COAKKA_V2_OK) {
    return 0;
  }
  fprintf(stderr, "%s failed: %s\n", operation, coakka_v2_status_name(status));
  return 1;
}

/* Like the C++ fixture, choose a port in the controller's isolated namespace.
 * Core owns the listening socket once the temporary reservation is released. */
static uint16_t reserve_endpoint_port(void) {
  struct sockaddr_in endpoint = {.sin_family = AF_INET};
  if (inet_pton(AF_INET, address, &endpoint.sin_addr) != 1) {
    fputs("invalid loopback endpoint address\n", stderr);
    return 0;
  }
  const int fd = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
  if (fd < 0) {
    perror("reserve endpoint socket");
    return 0;
  }
  socklen_t length = sizeof(endpoint);
  uint16_t port = 0;
  if (bind(fd, (const struct sockaddr *)&endpoint, sizeof(endpoint)) != 0 ||
      getsockname(fd, (struct sockaddr *)&endpoint, &length) != 0) {
    perror("reserve endpoint port");
  } else {
    port = ntohs(endpoint.sin_port);
  }
  close(fd);
  return port;
}

static int verify_native_defaults(coakka_v2_runtime_t *runtime) {
  coakka_v2_runtime_startup_config_t startup = {.struct_size = sizeof(startup)};
  coakka_v2_runtime_delivery_config_t delivery = {.struct_size = sizeof(delivery)};
  if (check_status(coakka_v2_runtime_get_startup_config(runtime, &startup),
                   "get startup config") ||
      check_status(coakka_v2_runtime_get_delivery_config(runtime, &delivery),
                   "get delivery config")) {
    return 1;
  }
  if (startup.connection.mode != COAKKA_V2_TCP_CONNECTION_MULTIPLEXED ||
      !startup.io.compiled || startup.io.requested || startup.io.probed ||
      startup.io.effective || startup.monitor.enabled ||
      !delivery.compiled ||
      delivery.request_mode != COAKKA_V2_STARTUP_DELIVERY_OWNED_QUEUE ||
      delivery.response_mode != COAKKA_V2_STARTUP_DELIVERY_OWNED_QUEUE ||
      delivery.remote_batch_max_calls != 8 || delivery.slot_capacity != 16 ||
      delivery.byte_capacity != 4u * 1024u * 1024u) {
    fputs("unexpected Core native startup defaults\n", stderr);
    return 1;
  }
  return 0;
}

static void *reply_loop(void *arg) {
  server_t *server = arg;
  while (!atomic_load_explicit(&server->stopping, memory_order_acquire)) {
    coakka_v2_owned_frame_t *frame = NULL;
    coakka_v2_status_t status =
        coakka_v2_request_reader_read(server->reader, REQUEST_WAIT_MS, &frame);
    if (status == COAKKA_V2_ERR_WOULD_BLOCK) {
      continue;
    }
    if (status != COAKKA_V2_OK) {
      server->worker_failure = "request reader";
      server->worker_status = status;
      break;
    }
    /* Match the archived native C++ fixture's delivery bookkeeping. */
    atomic_fetch_add_explicit(&server->owned_receipts, 1, memory_order_relaxed);
    const coakka_v2_client_raw_reply_spec_t spec = {
        .struct_size = sizeof(spec),
        .request_buf = coakka_v2_owned_frame_data(frame),
        .request_len = coakka_v2_owned_frame_size(frame),
        .source = target,
        .payload = payload,
        .payload_len = PAYLOAD_BYTES,
    };
    uint8_t *reply = NULL;
    size_t reply_size = 0;
    status = coakka_v2_client_build_raw_reply(&spec, &reply, &reply_size);
    /* Reply construction copies the fields it needs. Release the request
     * before submitting the independently owned reply. */
    coakka_v2_owned_frame_release(frame);
    if (status != COAKKA_V2_OK) {
      coakka_v2_client_bytes_release(reply);
      server->worker_failure = "build reply";
      server->worker_status = status;
      break;
    }
    status = coakka_v2_runtime_submit_envelope(server->runtime, reply, reply_size);
    coakka_v2_client_bytes_release(reply);
    if (status != COAKKA_V2_OK) {
      server->worker_failure = "submit reply";
      server->worker_status = status;
      break;
    }
  }
  return NULL;
}

static int server_start(server_t *server, uint16_t port) {
  const coakka_v2_runtime_config_t config = {
      .system_name = "tcp-bench-store",
      .node_id = "store-node",
      .strict_no_drop = 1,
      .queue_capacity = QUEUE_CAPACITY,
  };
  const coakka_v2_network_options_t network = {
      .struct_size = sizeof(network),
      .fields = COAKKA_V2_NETWORK_ALL_FIELDS,
      .mode = COAKKA_V2_NETWORK_NODE,
      .bind_host = address,
      .advertise_host = address,
      .bind_port = port,
      .advertise_port = port,
  };
  const coakka_v2_endpoint_t endpoint = {
      .host = address,
      .port = port,
      .weight = 1,
      .flags = COAKKA_V2_ENDPOINT_FLAG_LOCAL,
  };
  const coakka_v2_route_t route = {
      .target = target,
      .strategy = COAKKA_V2_ROUTE_STRATEGY_SINGLE_OWNER,
      .endpoints = &endpoint,
      .endpoint_count = 1,
  };
  const coakka_v2_control_snapshot_t routes = {
      .generation = 1,
      .routes = &route,
      .route_count = 1,
  };
  if (check_status(coakka_v2_runtime_create_native(&config, NULL, &server->runtime),
                   "create native runtime") ||
      check_status(coakka_v2_runtime_apply_network_options(server->runtime, &network),
                   "apply listener options") ||
      verify_native_defaults(server->runtime) ||
      check_status(coakka_v2_runtime_get_host_handles(server->runtime, &server->handles),
                   "acquire host handles") ||
      check_status(coakka_v2_runtime_apply_control_snapshot(server->runtime, &routes),
                   "apply echo route") ||
      check_status(coakka_v2_runtime_start(server->runtime), "start runtime")) {
    return 1;
  }
  server->runtime_started = true;
  if (check_status(coakka_v2_runtime_request_reader_create(
                       server->runtime, &server->handles, &server->reader),
                   "attach request reader")) {
    return 1;
  }
  const int error = pthread_create(&server->worker, NULL, reply_loop, server);
  if (error != 0) {
    fprintf(stderr, "create reply worker: %s\n", strerror(error));
    return 1;
  }
  server->worker_started = true;
  return 0;
}

static int server_stop(server_t *server) {
  if (server->worker_started) {
    atomic_store_explicit(&server->stopping, true, memory_order_release);
    const int error = pthread_join(server->worker, NULL);
    if (error != 0) {
      /* The process must fail without freeing resources a live worker may own. */
      fprintf(stderr, "join reply worker: %s\n", strerror(error));
      return 1;
    }
  }
  int failed = 0;
  if (server->worker_failure != NULL) {
    failed = check_status(server->worker_status, server->worker_failure);
  }
  coakka_v2_request_reader_destroy(server->reader);
  if (server->runtime_started) {
    failed |= check_status(coakka_v2_runtime_stop(server->runtime), "stop runtime");
  }
  coakka_v2_runtime_destroy(server->runtime);
  coakka_v2_host_handles_close(&server->handles);
  return failed;
}

static int64_t monotonic_ms(void) {
  struct timespec now;
  if (clock_gettime(CLOCK_MONOTONIC, &now) != 0) {
    return -1;
  }
  return (int64_t)now.tv_sec * 1000 + now.tv_nsec / 1000000;
}

static int await_stop(void) {
  static const char command[] = "stop\n";
  const int64_t started = monotonic_ms();
  if (started < 0) {
    return 1;
  }
  const int64_t deadline = started + CONTROLLER_WAIT_MS;
  for (size_t offset = 0; offset < sizeof(command) - 1;) {
    const int64_t now = monotonic_ms();
    if (now < 0 || now >= deadline) {
      return 1;
    }
    struct pollfd input = {.fd = STDIN_FILENO, .events = POLLIN};
    const int ready = poll(&input, 1, (int)(deadline - now));
    if (ready < 0 && errno == EINTR) {
      continue;
    }
    if (ready <= 0 || !(input.revents & POLLIN)) {
      return 1;
    }
    char byte = 0;
    const ssize_t count = read(STDIN_FILENO, &byte, 1);
    if (count < 0 && errno == EINTR) {
      continue;
    }
    if (count != 1 || byte != command[offset]) {
      return 1;
    }
    ++offset;
  }
  return 0;
}

int main(int argc, char **argv) {
  if (argc != 3 || strcmp(argv[1], "--server") != 0 || strcmp(argv[2], "32") != 0) {
    fputs("usage: native-c-server --server 32\n", stderr);
    return EXIT_FAILURE;
  }
  if (!coakka_perf_admit_loaded_images()) {
    fputs("identity admission failed before C server startup\n", stderr);
    return EXIT_FAILURE;
  }
  const uint16_t port = reserve_endpoint_port();
  if (port == 0) {
    return EXIT_FAILURE;
  }
  server_t server = {
      .handles = {
          .struct_size = sizeof(server.handles),
          .request_write_fd = -1,
          .response_read_fd = -1,
          .deadletter_read_fd = -1,
          .control_write_fd = -1,
          .monitor_read_fd = -1,
          .delivered_request_read_fd = -1,
      },
  };
  atomic_init(&server.stopping, false);
  atomic_init(&server.owned_receipts, 0);
  int failed = server_start(&server, port);
  if (!failed) {
    if (printf("{\"control_schema\":1,\"phase\":\"ready\",\"port\":%u,\"server_runtimes\":1}\n",
               (unsigned)port) < 0 || fflush(stdout) == EOF) {
      fputs("controller output unavailable before ready\n", stderr);
      failed = 1;
    } else if (await_stop()) {
      fputs("controller stop command invalid, closed or timed out\n", stderr);
      failed = 1;
    }
  }
  failed |= server_stop(&server);
  if (failed || puts("{\"control_schema\":1,\"phase\":\"stopped\"}") == EOF ||
      fflush(stdout) == EOF) {
    return EXIT_FAILURE;
  }
  return EXIT_SUCCESS;
}
