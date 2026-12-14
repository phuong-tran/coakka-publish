#define _POSIX_C_SOURCE 200809L

#include "coakka/v2/client.h"
#include "coakka/v2/control.h"
#include "coakka/v2/message_value.h"
#include "coakka/v2/runtime_startup.h"
#include "coakka/v2/runtime_transport_config.h"
#include "coakka/v2/transport.h"

#include <inttypes.h>
#include <pthread.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

int coakka_perf_admit_loaded_images(void);

enum {
    PAYLOAD_BYTES = 32,
    MAX_LANES = 64,
    MAX_SAMPLES = 2 * 1024 * 1024,
    ASK_TIMEOUT_MS = 15000,
};

static const char source[] = "tcp-bench-web-0";
static const char reply_to[] = "tcp-bench-web-0/replies";

typedef struct {
    coakka_v2_ask_client_t *ask;
    const char *target;
    const uint8_t *request;
    const uint8_t *response;
    const char *message_type;
    size_t lanes;
    size_t ready;
    int phase;
    uint64_t start_ns;
    uint64_t deadline_ns;
    pthread_mutex_t lock;
    pthread_cond_t condition;
} run_t;

typedef struct {
    run_t *run;
    size_t index;
    size_t capacity;
    size_t count;
    uint64_t *latency;
    uint64_t finished_ns;
    int failed;
} lane_t;

static uint64_t monotonic_ns(void) {
    struct timespec value;
    if (clock_gettime(CLOCK_MONOTONIC, &value) != 0) {
        perror("clock_gettime");
        abort();
    }
    return (uint64_t)value.tv_sec * UINT64_C(1000000000) + (uint64_t)value.tv_nsec;
}

static unsigned decimal(const char *text, unsigned max) {
    unsigned value = 0;
    if (*text == '\0') return 0;
    for (; *text != '\0'; ++text) {
        if (*text < '0' || *text > '9') return 0;
        const unsigned digit = (unsigned)(*text - '0');
        if (digit > max || value > (max - digit) / 10) return 0;
        value = value * 10 + digit;
    }
    return value;
}

static coakka_v2_message_span_t text_span(const char *value) {
    return (coakka_v2_message_span_t){(const uint8_t *)value, strlen(value)};
}

static coakka_v2_status_t encode(const run_t *run, const char *id,
                                  uint8_t **frame, size_t *length) {
    if (run->message_type == NULL) {
        const coakka_v2_client_raw_request_spec_t request = {
            .struct_size = sizeof(request), .message_id = id,
            .source = source, .target = run->target, .reply_to = reply_to,
            .payload = run->request, .payload_len = PAYLOAD_BYTES,
            .timeout_ms = ASK_TIMEOUT_MS,
            .delivery_hint = COAKKA_V2_CLIENT_DELIVERY_HINT_ROUTER_DEFAULT,
        };
        return coakka_v2_client_build_raw_request(&request, frame, length);
    }

    /* The desktop fixtures consume a typed JSON envelope. Core owns its
     * serialization and matching, just as it does for the raw profile. */
    const coakka_v2_message_payload_identity_t identity = {
        .message_type = text_span(run->message_type), .schema_version = 1,
        .format = 1, /* JSON payload */
    };
    const coakka_v2_message_property_t properties[] = {
        {.key = text_span("method"), .value = text_span("POST")},
        {.key = text_span("operation"), .value = text_span("echo")},
    };
    const coakka_v2_message_value_t request = {
        .struct_size = sizeof(request),
        .address = {
            .message_id = text_span(id), .source = text_span(source),
            .target = text_span(run->target), .reply_to = text_span(reply_to),
        },
        .delivery = {
            .kind = COAKKA_V2_CLIENT_ENVELOPE_REQUEST, .timeout_ms = ASK_TIMEOUT_MS,
            .delivery_hint = COAKKA_V2_CLIENT_DELIVERY_HINT_ROUTER_DEFAULT,
        },
        .payload = {run->request, PAYLOAD_BYTES}, .payload_identity = &identity,
        .properties = properties, .property_count = sizeof(properties) / sizeof(properties[0]),
    };
    return coakka_v2_client_encode_message_value(&request, frame, length);
}

static int roundtrip(const run_t *run, uint64_t sequence) {
    char id[40];
    const int written = snprintf(id, sizeof(id), "tcp-bench-%" PRIu64, sequence);
    if (written < 1 || (size_t)written >= sizeof(id)) return 1;
    coakka_v2_ask_ticket_t *ticket = NULL;
    uint8_t *request = NULL;
    uint8_t *response = NULL;
    uint8_t *payload = NULL;
    size_t request_len = 0;
    size_t response_len = 0;
    size_t payload_len = 0;
    uint32_t kind = COAKKA_V2_CLIENT_RESULT_NONE;
    /* Core associates the reply with this ticket. The fixture counts success
     * only after checking the returned kind, payload size and payload bytes. */
    coakka_v2_status_t status = encode(run, id, &request, &request_len);
    if (status == COAKKA_V2_OK) {
        status = coakka_v2_ask_client_begin(run->ask, request, request_len, &ticket);
    }
    if (status == COAKKA_V2_OK) {
        status = coakka_v2_ask_ticket_await(
            ticket, ASK_TIMEOUT_MS, &kind, &response, &response_len);
    }
    if (status == COAKKA_V2_OK && kind == COAKKA_V2_CLIENT_RESULT_RESPONSE) {
        status = coakka_v2_client_copy_envelope_payload(
            response, response_len, COAKKA_V2_CLIENT_ENVELOPE_RESPONSE,
            &payload, &payload_len);
    }
    const bool valid = status == COAKKA_V2_OK && kind == COAKKA_V2_CLIENT_RESULT_RESPONSE
        && payload_len == PAYLOAD_BYTES && payload != NULL
        && memcmp(payload, run->response, PAYLOAD_BYTES) == 0;
    if (!valid) {
        fprintf(stderr, "roundtrip failed: id=%s status=%d kind=%u payload=%zu\n",
                id, (int)status, kind, payload_len);
    }

    /* A completed ask owns its response until consumption. At this point
     * each returned allocation and the ticket are owned by this lane. */
    coakka_v2_client_bytes_release(payload);
    coakka_v2_client_bytes_release(response);
    coakka_v2_ask_ticket_destroy(ticket);
    coakka_v2_client_bytes_release(request);
    return valid ? 0 : 1;
}

static void *measure_lane(void *argument) {
    lane_t *lane = argument;
    run_t *run = lane->run;
    pthread_mutex_lock(&run->lock);
    ++run->ready;
    pthread_cond_broadcast(&run->condition);
    while (run->phase == 0) {
        pthread_cond_wait(&run->condition, &run->lock);
    }
    const bool measure = run->phase == 1;
    const uint64_t deadline = run->deadline_ns;
    pthread_mutex_unlock(&run->lock);
    if (!measure) return NULL;

    size_t count = 0;
    uint64_t sequence = UINT64_C(1000000) + lane->index;
    uint64_t last = 0;
    /* Each lane keeps one ask outstanding and writes to its own sample span.
     * Once the window closes, let the last submitted ask finish. */
    for (;;) {
        const uint64_t before = monotonic_ns();
        if (before >= deadline) break;
        if (count == lane->capacity || roundtrip(run, sequence) != 0) {
            lane->failed = 1;
            break;
        }
        last = monotonic_ns();
        lane->latency[count++] = last - before;
        sequence += run->lanes;
    }
    lane->count = count;
    lane->finished_ns = last;
    return NULL;
}

static int command(const char *expected) {
    char line[24];
    return fgets(line, sizeof(line), stdin) != NULL && strcmp(line, expected) == 0;
}

static int compare_latency(const void *left, const void *right) {
    const uint64_t a = *(const uint64_t *)left;
    const uint64_t b = *(const uint64_t *)right;
    return (a > b) - (a < b);
}

static int read_stats(coakka_v2_runtime_t *runtime, coakka_v2_runtime_stats_t *stats) {
    stats->struct_size = sizeof(*stats);
    return coakka_v2_runtime_get_stats(runtime, stats) == COAKKA_V2_OK;
}

static int configure_client(unsigned port, run_t *run, coakka_v2_runtime_t **runtime,
                            coakka_v2_host_handles_t *handles) {
    const coakka_v2_runtime_config_t config = {
        .system_name = source, .node_id = "bench-c-client",
        .strict_no_drop = 1, .queue_capacity = 256,
    };
    const coakka_v2_network_options_t network = {
        .struct_size = sizeof(network), .fields = COAKKA_V2_NETWORK_FIELD_MODE,
        .mode = COAKKA_V2_NETWORK_OUTBOUND_ONLY,
    };
    const coakka_v2_endpoint_t endpoint = {.host = "127.0.0.1", .port = (uint16_t)port, .weight = 1};
    const coakka_v2_route_t route = {
        .target = run->target, .strategy = COAKKA_V2_ROUTE_STRATEGY_SINGLE_OWNER,
        .endpoints = &endpoint, .endpoint_count = 1,
    };
    const coakka_v2_control_snapshot_t snapshot = {
        .generation = 1, .routes = &route, .route_count = 1,
    };
    coakka_v2_runtime_startup_config_t accepted = {.struct_size = sizeof(accepted)};
    coakka_v2_runtime_delivery_config_t delivery = {.struct_size = sizeof(delivery)};
    return coakka_v2_runtime_create_native(&config, NULL, runtime) == COAKKA_V2_OK
        && coakka_v2_runtime_apply_network_options(*runtime, &network) == COAKKA_V2_OK
        && coakka_v2_runtime_get_startup_config(*runtime, &accepted) == COAKKA_V2_OK
        && accepted.connection.mode == COAKKA_V2_TCP_CONNECTION_MULTIPLEXED
        && accepted.io.compiled && !accepted.io.requested && !accepted.io.probed
        && !accepted.io.effective && !accepted.monitor.enabled
        && coakka_v2_runtime_get_delivery_config(*runtime, &delivery) == COAKKA_V2_OK
        && delivery.compiled != 0
        && delivery.request_mode == COAKKA_V2_STARTUP_DELIVERY_OWNED_QUEUE
        && delivery.response_mode == COAKKA_V2_STARTUP_DELIVERY_OWNED_QUEUE
        && delivery.remote_batch_max_calls == 8 && delivery.slot_capacity == 16
        && coakka_v2_runtime_get_host_handles(*runtime, handles) == COAKKA_V2_OK
        && coakka_v2_runtime_apply_control_snapshot(*runtime, &snapshot) == COAKKA_V2_OK
        && coakka_v2_runtime_start(*runtime) == COAKKA_V2_OK
        && coakka_v2_ask_client_create_ex(*runtime, handles, &run->ask) == COAKKA_V2_OK;
}

int main(int argc, char **argv) {
    if (argc != 10 || strcmp(argv[1], "--client") != 0) {
        fputs("usage: native-c-client --client PORT TARGET C WARMUP_MS TIME_MS REQUEST REPLY MESSAGE_TYPE_OR_DASH\n", stderr);
        return EXIT_FAILURE;
    }
    const unsigned port = decimal(argv[2], 65535);
    const unsigned concurrency = decimal(argv[4], MAX_LANES);
    const unsigned warmup_ms = decimal(argv[5], 60000);
    const unsigned duration_ms = decimal(argv[6], 20000);
    if (port == 0 || (concurrency != 8 && concurrency != 16) || warmup_ms == 0
        || duration_ms == 0 || strlen(argv[3]) == 0 || strlen(argv[3]) > 127
        || strlen(argv[7]) != PAYLOAD_BYTES || strlen(argv[8]) != PAYLOAD_BYTES
        || strlen(argv[9]) == 0 || strlen(argv[9]) > 127) return EXIT_FAILURE;
    if (!coakka_perf_admit_loaded_images()) return EXIT_FAILURE;

    run_t run = {
        .target = argv[3], .request = (const uint8_t *)argv[7], .response = (const uint8_t *)argv[8],
        .message_type = strcmp(argv[9], "-") == 0 ? NULL : argv[9],
        .lanes = concurrency,
        .lock = PTHREAD_MUTEX_INITIALIZER, .condition = PTHREAD_COND_INITIALIZER,
    };
    coakka_v2_runtime_t *runtime = NULL;
    coakka_v2_host_handles_t handles = {
        .struct_size = sizeof(handles), .request_write_fd = -1, .response_read_fd = -1,
        .deadletter_read_fd = -1, .control_write_fd = -1, .monitor_read_fd = -1,
        .delivered_request_read_fd = -1,
    };
    coakka_v2_runtime_stats_t before = {0}, after = {0};
    uint64_t *buffer = NULL;
    pthread_t threads[MAX_LANES];
    lane_t lanes[MAX_LANES] = {0};
    size_t created = 0;
    int result = EXIT_FAILURE;

    if (!configure_client(port, &run, &runtime, &handles)) {
        fputs("native client setup failed\n", stderr);
        goto cleanup;
    }
    buffer = malloc(MAX_SAMPLES * sizeof(*buffer));
    if (buffer == NULL) goto cleanup;
    const long page_size = sysconf(_SC_PAGESIZE);
    if (page_size <= 0) goto cleanup;
    /* Materialize latency pages before timing. Every worker gets a disjoint
     * span, so the request loop never needs a shared metric or allocation. */
    volatile unsigned char *pages = (unsigned char *)buffer;
    for (size_t offset = 0; offset < MAX_SAMPLES * sizeof(*buffer); offset += (size_t)page_size) {
        pages[offset] = 0;
    }
    const uint64_t warmup_deadline = monotonic_ns() + warmup_ms * UINT64_C(1000000);
    uint64_t warmup = 0;
    do {
        if (warmup == UINT64_C(1000000) || roundtrip(&run, warmup) != 0) goto cleanup;
        ++warmup;
    } while (monotonic_ns() < warmup_deadline);

    for (; created < concurrency; ++created) {
        const size_t capacity = MAX_SAMPLES / concurrency;
        lanes[created] = (lane_t){
            .run = &run, .index = created, .capacity = capacity,
            .latency = buffer + capacity * created,
        };
        if (pthread_create(&threads[created], NULL, measure_lane, &lanes[created]) != 0) goto cleanup;
    }
    pthread_mutex_lock(&run.lock);
    while (run.ready != concurrency) {
        pthread_cond_wait(&run.condition, &run.lock);
    }
    pthread_mutex_unlock(&run.lock);
    if (!read_stats(runtime, &before)) goto cleanup;
    printf("{\"control_schema\":1,\"phase\":\"ready\",\"warmup_requests\":%" PRIu64 "}\n", warmup);
    fflush(stdout);
    if (!command("go\n")) goto cleanup;
    pthread_mutex_lock(&run.lock);
    run.start_ns = monotonic_ns();
    run.deadline_ns = run.start_ns + duration_ms * UINT64_C(1000000);
    run.phase = 1;
    pthread_cond_broadcast(&run.condition);
    pthread_mutex_unlock(&run.lock);
    for (size_t i = 0; i < created; ++i) pthread_join(threads[i], NULL);
    created = 0;

    uint64_t end = 0;
    size_t count = 0;
    for (size_t i = 0; i < concurrency; ++i) {
        if (lanes[i].failed || lanes[i].count == 0) goto cleanup;
        if (lanes[i].finished_ns > end) end = lanes[i].finished_ns;
        count += lanes[i].count;
    }
    if (!read_stats(runtime, &after) || end <= run.start_ns
        || after.transport_submit_attempt_count - before.transport_submit_attempt_count != count
        || after.remote_response_forwarded_count - before.remote_response_forwarded_count != count
        || after.deadletter_count != before.deadletter_count
        || after.transport_probe_connect_failure_count != before.transport_probe_connect_failure_count) {
        fputs("timed terminal accounting did not reconcile\n", stderr);
        goto cleanup;
    }
    puts("{\"control_schema\":1,\"phase\":\"done\"}");
    fflush(stdout);
    if (!command("finish\n")) goto cleanup;

    /* Move samples into the unused tail of the preceding lane spans. This
     * fits within the original buffer and happens after the measured phase. */
    size_t used = 0;
    for (size_t i = 0; i < concurrency; ++i) {
        memmove(buffer + used, lanes[i].latency, lanes[i].count * sizeof(*buffer));
        used += lanes[i].count;
    }
    qsort(buffer, count, sizeof(*buffer), compare_latency);
    const double seconds = (double)(end - run.start_ns) / 1e9;
    printf("{\"status\":\"pass\",\"concurrency\":%u,\"client_runtimes\":1,"
           "\"client_topology\":\"shared\",\"profile\":\"native_auto_multiplexed\","
           "\"transport\":\"tcp-loopback\",\"security_mode\":\"plaintext\","
           "\"request_payload_bytes\":32,\"response_payload_bytes\":32,"
           "\"warmup_requests\":%" PRIu64 ",\"requests\":%zu,\"responses\":%zu,"
           "\"logical_submits\":%zu,\"latency_samples\":%zu,\"payload_validation\":true,"
           "\"physical_connects\":%" PRIu64 ",\"connect_failures\":0,\"deadletters\":0,"
           "\"seconds\":%.6f,\"roundtrips_per_second\":%.3f,"
           "\"latency_p50_us\":%.3f,\"latency_p99_us\":%.3f}\n",
           concurrency, warmup, count, count, count, count,
           after.transport_probe_connect_success_count - before.transport_probe_connect_success_count,
           seconds, count / seconds, buffer[(count * 50 - 1) / 100] / 1000.0,
           buffer[(count * 99 - 1) / 100] / 1000.0);
    fflush(stdout);
    result = EXIT_SUCCESS;

cleanup:
    pthread_mutex_lock(&run.lock);
    run.phase = -1;
    pthread_cond_broadcast(&run.condition);
    pthread_mutex_unlock(&run.lock);
    for (size_t i = 0; i < created; ++i) pthread_join(threads[i], NULL);
    free(buffer);
    coakka_v2_ask_client_destroy(run.ask);
    if (runtime != NULL) {
        coakka_v2_runtime_stop(runtime);
        coakka_v2_runtime_destroy(runtime);
    }
    coakka_v2_host_handles_close(&handles);
    pthread_cond_destroy(&run.condition);
    pthread_mutex_destroy(&run.lock);
    return result;
}
