// Installed ABI 10 test endpoint. One reader, independently retained leases.
// The peer supplies a bounded script on stdin. No timing assumptions about
// the relative delivery of stream and exchange terminals are needed.
#include "test_support.h"
#include <inttypes.h>
#include <stdlib.h>
#include <string.h>

enum { max_events = 64, routes_count = 6, reply_ceiling = 32768 };
typedef struct {
  coakka_http_host_request_event_t value;
  int live;
} borrow_t;

static int open_profile(test_service_t *app,
                        coakka_http_host_configuration_t *cfg,
                        coakka_http_host_route_t *routes, int mixed) {
  if (!mixed)
    return test_service_open(app, cfg, routes, routes_count);
  coakka_http_host_multi_listener_api_v1_t api = {0};
  coakka_http_host_multi_listener_info_v1_t info = {0};
  coakka_http_host_issue_t issue;
  uint32_t failed = COAKKA_HTTP_HOST_FAILED_INDEX_NONE;
  api.struct_size = sizeof(api);
  info.struct_size = sizeof(info);
  coakka_http_host_issue_init(&issue);
  const uint32_t all = COAKKA_HTTP_HOST_MULTI_LISTENER_HTTP_1_1 |
                       COAKKA_HTTP_HOST_MULTI_LISTENER_HTTP_2 |
                       COAKKA_HTTP_HOST_MULTI_LISTENER_HTTP_3;
  return coakka_http_host_multi_listener_get_api_v1(&api) ==
             COAKKA_HTTP_HOST_OK &&
         api.create && api.inspect &&
         api.create(cfg, routes, routes_count, &app->service, &failed) ==
             COAKKA_HTTP_HOST_OK &&
         coakka_http_host_service_start(app->service, &issue) ==
             COAKKA_HTTP_HOST_OK &&
         api.inspect(app->service, &info) == COAKKA_HTTP_HOST_OK &&
         info.admitting_protocols == all;
}

// B alone uses route 1. A's cancellation therefore cannot supply a positive
// retirement receipt for B. An applied cut is distinct from a captured one.
static int change_route(coakka_http_host_service_t *service,
                        const coakka_http_host_route_t *routes, unsigned action,
                        unsigned activation) {
  coakka_http_host_route_identity_t identity;
  coakka_http_host_route_state_t states[routes_count];
  coakka_http_host_route_identity_init(&identity);
  if (coakka_http_host_route_snapshot(service, states, routes_count,
                                      &identity) != COAKKA_HTTP_HOST_OK)
    return 0;
  if (action == 2U || action == 4U) {
    coakka_http_host_publication_request_t request;
    coakka_http_host_publication_outcome_t out;
    coakka_http_host_publication_request_init(&request);
    coakka_http_host_publication_outcome_init(&out);
    request.activation_id = activation;
    request.expected_route_generation = identity.route_generation;
    request.expected_metadata_generation = identity.metadata_generation;
    request.expected_binding_change_sequence = identity.binding_change_sequence;
    request.routes = routes + 1;
    request.route_count = routes_count - 1;
    if (coakka_http_host_publish_routes(service, &request, &out) !=
        COAKKA_HTTP_HOST_OK)
      return 0;
    if (action == 4U) {
      // An earlier rebind still has an active capture. A second publication
      // must leave the entire effective route identity unchanged.
      if (out.code != COAKKA_HTTP_HOST_CONTROL_REJECTED || out.changed ||
          out.effective_route_generation != identity.route_generation ||
          out.effective_metadata_generation != identity.metadata_generation ||
          out.effective_binding_change_sequence !=
              identity.binding_change_sequence)
        return 0;
      puts("REJECTED");
      return 1;
    }
    if (out.code != COAKKA_HTTP_HOST_CONTROL_APPLIED || !out.changed ||
        out.effective_route_generation <= identity.route_generation)
      return 0;
    printf("CHANGE %u\n", (unsigned)out.request_retirement.state);
    return 1;
  }
  for (uint32_t i = 0; i < identity.route_count; ++i) {
    if (states[i].route_id != 1U)
      continue;
    coakka_http_host_rebind_request_t request;
    coakka_http_host_rebind_outcome_t out;
    coakka_http_host_rebind_request_init(&request);
    coakka_http_host_rebind_outcome_init(&out);
    request.activation_id = activation;
    request.expected_route_generation = identity.route_generation;
    request.route_id = 1U;
    request.expected_binding_revision =
        states[i].binding_revision + (action == 3U ? 1U : 0U);
    request.new_handler_binding_id = 10U + activation;
    if (coakka_http_host_rebind(service, &request, &out) != COAKKA_HTTP_HOST_OK)
      return 0;
    if (action == 3U) {
      if (out.changed || out.code != COAKKA_HTTP_HOST_CONTROL_REVISION_MISMATCH)
        return 0;
    } else if (!out.changed || out.code != COAKKA_HTTP_HOST_CONTROL_APPLIED ||
               out.effective_handler_binding_id !=
                   request.new_handler_binding_id)
      return 0;
    printf("CHANGE %u\n", (unsigned)out.request_retirement.state);
    return 1;
  }
  return 0;
}

static int emit(coakka_http_host_request_event_t *event, unsigned index) {
  coakka_http_host_bytes_t bytes = {0};
  const char *name;
  uint64_t binding = 0U, generation = 0U, revision = 0U;
  uint32_t delivery = 0U;
  switch (event->kind) {
  case COAKKA_HTTP_HOST_REQUEST: {
    coakka_http_host_request_view_t view;
    coakka_http_host_request_view_init(&view);
    if (coakka_http_host_request_view(event, &view) != COAKKA_HTTP_HOST_OK ||
        view.trailer_count != 0U)
      return 0;
    name = "HEAD";
    binding = event->handler_binding_id;
    generation = view.route_generation;
    revision = view.binding_revision;
    delivery = view.body_delivery;
    bytes = view.body;
    break;
  }
  case COAKKA_HTTP_HOST_REQUEST_DATA:
    name = "DATA";
    bytes = event->data;
    break;
  case COAKKA_HTTP_HOST_REQUEST_END:
    name = "END";
    break;
  case COAKKA_HTTP_HOST_REQUEST_CANCELLED:
    name = "CANCEL";
    break;
  case COAKKA_HTTP_HOST_REQUEST_TERMINAL:
    name = "TERM";
    break;
  default:
    return 0;
  }
  if (bytes.size > reply_ceiling)
    return 0;
  // Each request body is a repeated, distinct byte. Check every byte before
  // returning just its size and value to keep the control pipe bounded.
  for (size_t i = 1; i < bytes.size; ++i)
    if (bytes.data[i] != bytes.data[0])
      return 0;
  printf("%s %u %" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64
         " %u %zu %u\n",
         name, index, (uint64_t)event->exchange.slot,
         (uint64_t)event->exchange.generation, binding, generation, revision,
         (unsigned)delivery, (size_t)bytes.size,
         bytes.size ? (unsigned)bytes.data[0] : 0U);
  return 1;
}

static int run(test_service_t *app, const coakka_http_host_route_t *routes) {
  int ok = 1, finished = 0;
  borrow_t leases[max_events] = {0};
  coakka_http_host_exchange_t ids[max_events] = {0};
  unsigned count = 0U;
  char line[96];
  uint8_t data[reply_ceiling];
  for (unsigned step = 0; step < 256U && fgets(line, sizeof(line), stdin);
       ++step) {
    char op[16];
    unsigned index = 0U, status = 0U, size = 0U, value = 0U;
#ifdef _MSC_VER
    const int fields =
        sscanf_s(line, "%15s %u %u %u %u", op, (unsigned)sizeof(op), &index,
                 &status, &size, &value);
#else
    const int fields =
        sscanf(line, "%15s %u %u %u %u", op, &index, &status, &size, &value);
#endif
    TEST_CHECK(fields >= 1);
    if (!strcmp(op, "take")) {
      TEST_CHECK(count < max_events && fields == 2 && index <= 6000U);
      borrow_t *slot = &leases[count];
      coakka_http_host_request_event_init(&slot->value);
      const coakka_http_host_status_t result =
          coakka_http_host_take_request(app->service, index, &slot->value);
      if (result == COAKKA_HTTP_HOST_TIMEOUT ||
          result == COAKKA_HTTP_HOST_CLOSED) {
        puts(result == COAKKA_HTTP_HOST_TIMEOUT ? "EMPTY" : "CLOSED");
        continue;
      }
      TEST_CHECK(result == COAKKA_HTTP_HOST_OK);
      slot->live = 1;
      ids[count] = slot->value.exchange;
      TEST_CHECK(emit(&slot->value, count));
      ++count;
    } else if (!strcmp(op, "release")) {
      TEST_CHECK(fields == 2 && index < count && leases[index].live);
      TEST_CHECK(coakka_http_host_release_request(app->service,
                                                  &leases[index].value) ==
                 COAKKA_HTTP_HOST_OK);
      leases[index].live = 0;
      puts("RELEASED");
    } else if (!strcmp(op, "reply") || !strcmp(op, "pattern")) {
      TEST_CHECK(fields == 5 && index < count && size <= sizeof(data) &&
                 value <= 255U);
      coakka_http_host_response_t response;
      coakka_http_host_response_init(&response);
      response.status_code = status;
      const coakka_http_host_header_t type = {test_text("content-type"),
                                              test_text("text/plain")};
      if (size) {
        if (!strcmp(op, "pattern")) {
          // Repeated 4 KiB blocks compress well, but even the first block
          // exceeds the peer's 1 KiB window after encoding.
          for (unsigned j = 0; j < size; ++j) {
            const unsigned offset = j % 4096U;
            data[j] = (uint8_t)((offset * offset * 31U + offset * 73U) >> 8U);
          }
        } else {
          memset(data, (int)value, size);
        }
        response.headers = &type;
        response.header_count = 1U;
        response.body.data = data;
        response.body.size = size;
      }
      const coakka_http_host_status_t result =
          coakka_http_host_respond(app->service, ids[index], &response);
      TEST_CHECK(result == COAKKA_HTTP_HOST_OK ||
                 result == COAKKA_HTTP_HOST_CAPACITY_EXHAUSTED ||
                 result == COAKKA_HTTP_HOST_STALE_EXCHANGE);
      puts(result == COAKKA_HTTP_HOST_OK               ? "SENT"
           : result == COAKKA_HTTP_HOST_STALE_EXCHANGE ? "STALE"
                                                       : "LIMIT");
    } else if (!strcmp(op, "change")) {
      TEST_CHECK(fields == 3 &&
                 change_route(app->service, routes, index, status));
    } else if (!strcmp(op, "idle") || !strcmp(op, "active")) {
      coakka_http_host_health_t health;
      coakka_http_host_health_init(&health);
      TEST_CHECK(coakka_http_host_service_health(app->service, &health) ==
                 COAKKA_HTTP_HOST_OK);
      TEST_CHECK((!strcmp(op, "active") ? fields == 2 && index <= 3U
                                       : fields == 1) &&
                 health.activity.active_requests == index &&
                 health.activity.pending_requests == index);
      puts(index ? "ACTIVE" : "IDLE");
    } else if (!strcmp(op, "begin")) {
      TEST_CHECK(coakka_http_host_service_begin_drain(app->service) ==
                 COAKKA_HTTP_HOST_OK);
      puts("DRAIN");
    } else if (!strcmp(op, "stop")) {
      const coakka_http_host_status_t result =
          coakka_http_host_service_stop(app->service);
      printf("STOP %d\n", (int)result);
    } else if (!strcmp(op, "retain")) {
      TEST_CHECK(coakka_http_host_service_destroy(&app->service) !=
                     COAKKA_HTTP_HOST_OK &&
                 app->service);
      puts("RETAINED");
    } else if (!strcmp(op, "finish")) {
      for (unsigned j = 0; j < count; ++j)
        TEST_CHECK(!leases[j].live);
      if (index != 2U) {
        coakka_http_host_drain_state_t state =
            COAKKA_HTTP_HOST_DRAIN_NOT_STARTED;
        if (!index)
          TEST_CHECK(coakka_http_host_service_begin_drain(app->service) ==
                     COAKKA_HTTP_HOST_OK);
        TEST_CHECK(coakka_http_host_service_wait_drained(
                       app->service, 5000U, &state) == COAKKA_HTTP_HOST_OK &&
                   state == COAKKA_HTTP_HOST_DRAIN_COMPLETE);
      }
      TEST_CHECK(coakka_http_host_service_stop(app->service) ==
                 COAKKA_HTTP_HOST_OK);
      finished = 1;
      break;
    } else
      TEST_CHECK(0);
  }
cleanup:
  for (unsigned i = 0; i < max_events; ++i)
    if (leases[i].live && app->service &&
        coakka_http_host_release_request(app->service, &leases[i].value) !=
            COAKKA_HTTP_HOST_OK)
      ok = 0;
  return ok && finished;
}

int main(int argc, char **argv) {
  if (argc != 6 || coakka_http_host_abi_version() != 10U ||
      !test_platform_open())
    return EXIT_FAILURE;
  setvbuf(stdout, NULL, _IONBF, 0);
  int ok = 1;
  test_service_t app;
  test_service_init(&app);
  coakka_http_host_configuration_t config;
  coakka_http_host_configuration_init(&config);
  const int mixed = !strcmp(argv[1], "multi");
  const int limits = !strcmp(argv[2], "request") || !strcmp(argv[2], "reply");
  const int held_terminal = !strcmp(argv[2], "retained-terminal");
  const int siblings = !strcmp(argv[2], "siblings");
  const int pending = held_terminal || siblings || !strcmp(argv[2], "pending");
  // The standalone H3 profile shares the exchange budget across up to
  // eight connections. Sixteen exchanges allow two concurrent streams.
  const uint32_t sibling_budget = !strcmp(argv[1], "h3") ? 16U : 2U;
  // V1 partitions its aggregate capacity across all three protocols.
  // At the minimum accepted budget each lane has one buffered exchange.
  const uint32_t exchanges =
      mixed ? 3U : (siblings ? sibling_budget : (held_terminal ? 2U : 1U));
  const int stream =
      pending || !strcmp(argv[2], "shapes") || !strcmp(argv[2], "dual");
  const char *paths[routes_count] = {"/form", "/seed", "/buffer",
                                     "/next", "/body", "/other"};
  coakka_http_host_route_t routes[routes_count];
  for (unsigned i = 0; i < routes_count; ++i) {
    coakka_http_host_route_init(&routes[i]);
    routes[i].route_id = routes[i].handler_binding_id = i + 1U;
    routes[i].encoded_path_pattern = test_text(paths[i]);
    routes[i].method = test_text(i == 3U || i == 5U ? "GET" : "POST");
    if (stream && i < 2U)
      routes[i].flags = COAKKA_HTTP_HOST_ROUTE_STREAMING_REQUEST;
  }
  if (!mixed)
    config.protocol =
        !strcmp(argv[1], "h1")   ? COAKKA_HTTP_HOST_PROTOCOL_HTTP_1_1
        : !strcmp(argv[1], "h2") ? COAKKA_HTTP_HOST_PROTOCOL_HTTP_2
                                 : COAKKA_HTTP_HOST_PROTOCOL_HTTP_3;
  config.bind_address = test_text("127.0.0.1");
  if (!strcmp(argv[3], "tls")) {
    config.security = COAKKA_HTTP_HOST_SECURITY_TLS;
    config.credential_generation = 1U;
    config.credential_id = test_text("orders");
    config.certificate_chain_file = test_text(argv[4]);
    config.private_key_file = test_text(argv[5]);
  }
  if (!strcmp(argv[2], "dual"))
    config.limits.request_stream_max_retained_items = 1U;
  if (pending || mixed)
    config.limits.max_active_requests = exchanges;
  // A peer must have two stream credits before B and C can compete on
  // one connection. The test still requires proof that B is parked.
  if (siblings)
    config.limits.max_connections = exchanges;
  if (held_terminal)
    config.limits.terminal_queue_capacity = 2U;
  if (limits || !strcmp(argv[2], "coding")) {
    config.compression.enabled = 1U;
    config.compression.minimum_body_bytes = 128U;
  }
  if (limits) {
    config.limits.max_request_body_bytes =
        !strcmp(argv[2], "request") ? 16384U : 24576U;
    config.limits.max_response_body_bytes =
        !strcmp(argv[2], "reply") ? 16384U : 24576U;
  }
  uint16_t port = 0U;
  TEST_CHECK(open_profile(&app, &config, routes, mixed));
  TEST_CHECK(coakka_http_host_service_port(app.service, &port) ==
                 COAKKA_HTTP_HOST_OK &&
             port);
  coakka_http_host_limits_t accepted;
  coakka_http_host_limits_init(&accepted);
  TEST_CHECK(coakka_http_host_service_limits(app.service, &accepted) ==
             COAKKA_HTTP_HOST_OK);
  if (limits)
    TEST_CHECK(accepted.max_request_body_bytes ==
                   config.limits.max_request_body_bytes &&
               accepted.max_response_body_bytes ==
                   config.limits.max_response_body_bytes);
  if (pending || mixed)
    TEST_CHECK(accepted.max_active_requests == exchanges);
  if (siblings)
    TEST_CHECK(accepted.max_connections ==
               (!strcmp(argv[1], "h3") ? 8U : exchanges));
  if (held_terminal)
    TEST_CHECK(accepted.terminal_queue_capacity == 2U);
  if (!strcmp(argv[2], "dual"))
    TEST_CHECK(accepted.request_stream_max_retained_items == 1U);
  printf("READY %u %" PRIu64 " %" PRIu64 " %" PRIu64 "\n", (unsigned)port,
         accepted.max_request_body_bytes, accepted.max_response_body_bytes,
         accepted.handler_timeout_ms);
  TEST_CHECK(run(&app, routes));
  TEST_CHECK(test_service_close(&app));
  config.port = port;
  TEST_CHECK(open_profile(&app, &config, routes, mixed) &&
             test_service_close(&app));
  puts("REOPENED");
cleanup:
  return test_finish("transition", ok, test_service_close(&app));
}
