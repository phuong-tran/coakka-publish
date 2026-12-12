// Installed public ABI only. Core owns the real TCP and framed I/O engines.
#include "checks.h"
#include "coakka/v2/client.h"
#include "coakka/v2/control.h"
#include "coakka/v2/message_value.h"
#include "coakka/v2/runtime_startup.h"
#include "coakka/v2/transport.h"

#include <array>
#include <cerrno>
#include <chrono>
#include <climits>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <optional>
#include <string>
#include <thread>
#include <vector>
#if defined(_WIN32)
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <io.h>
#include <windows.h>
#include <winsock2.h>
#else
#include <arpa/inet.h>
#if defined(__linux__)
#include <charconv>
#include <dlfcn.h>
#include <filesystem>
#include <sys/stat.h>
#endif
#include <fcntl.h>
#include <poll.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <unistd.h>
#endif

namespace {
using Clock = std::chrono::steady_clock;
using namespace std::chrono_literals;
constexpr size_t body_size = 1024u * 1024u;
constexpr uint32_t wait_ms = 3000;
// A caller's observation window is independent of the request's Core deadline.
// Expiry leaves the ticket pending; allow bounded terminal publication/drain.
constexpr uint32_t terminal_wait_ms = 2u * wait_ms;

uint16_t reserve_port() {
#if defined(_WIN32)
  WSADATA startup{};
  COAKKA_LANE_CHECK(WSAStartup(MAKEWORD(2, 2), &startup) == 0);
  const SOCKET fd = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
  COAKKA_LANE_CHECK(fd != INVALID_SOCKET);
#else
  const int fd = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
  COAKKA_LANE_CHECK(fd >= 0);
#endif
  sockaddr_in address{};
  address.sin_family = AF_INET;
  address.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
  COAKKA_LANE_CHECK(
      bind(fd, reinterpret_cast<sockaddr *>(&address), sizeof(address)) == 0);
#if defined(_WIN32)
  int length = sizeof(address);
#else
  socklen_t length = sizeof(address);
#endif
  COAKKA_LANE_CHECK(
      getsockname(fd, reinterpret_cast<sockaddr *>(&address), &length) == 0);
  const uint16_t port = ntohs(address.sin_port);
#if defined(_WIN32)
  COAKKA_LANE_CHECK(closesocket(fd) == 0);
  COAKKA_LANE_CHECK(WSACleanup() == 0);
#else
  COAKKA_LANE_CHECK(close(fd) == 0);
#endif
  return port;
}

struct PrefixWitness {
  int bytes;
  int capacity;
};

PrefixWitness await_unread_prefix(int fd, int minimum = 1) {
#if defined(_WIN32)
  const intptr_t raw_handle = _get_osfhandle(fd);
  COAKKA_LANE_CHECK(raw_handle != -1);
  const HANDLE pipe = reinterpret_cast<HANDLE>(raw_handle);
  DWORD capacity = 0;
  COAKKA_LANE_CHECK(
      GetNamedPipeInfo(pipe, nullptr, &capacity, nullptr, nullptr));
  COAKKA_LANE_CHECK(capacity > 0 && capacity <= INT_MAX &&
                    capacity < body_size);
  const auto deadline = Clock::now() + std::chrono::milliseconds(wait_ms);
  do {
    DWORD available = 0;
    COAKKA_LANE_CHECK(
        PeekNamedPipe(pipe, nullptr, 0, nullptr, &available, nullptr));
    COAKKA_LANE_CHECK(available <= INT_MAX);
    if (available >= static_cast<DWORD>(minimum))
      return {static_cast<int>(available), static_cast<int>(capacity)};
    // A single fixture checkpoint: observe without consuming Core-owned bytes.
    // Production writers and their readiness/cancellation remain inside Core.
    Sleep(1);
  } while (Clock::now() < deadline);
  COAKKA_LANE_CHECK(false && "no unread Windows pipe prefix before deadline");
  return {};
#else
  int prefix = 0;
  const auto deadline = Clock::now() + std::chrono::milliseconds(wait_ms);
  do {
    pollfd ready{fd, POLLIN, 0};
    COAKKA_LANE_CHECK(poll(&ready, 1, wait_ms) == 1 && (ready.revents & POLLIN) != 0);
    COAKKA_LANE_CHECK(ioctl(fd, FIONREAD, &prefix) == 0);
    if (prefix >= minimum)
      break;
    COAKKA_LANE_CHECK(Clock::now() < deadline);
    std::this_thread::sleep_for(1ms);
  } while (true);
#if defined(F_GETPIPE_SZ)
  const int capacity = fcntl(fd, F_GETPIPE_SZ);
  COAKKA_LANE_CHECK(capacity > 0 && static_cast<size_t>(capacity) < body_size);
#else
  const int capacity = 0; // The positive unread prefix is the OS witness.
#endif
  return {prefix, capacity};
#endif
}

enum class ReceiverIo { off, active, fallback };

struct Host {
  coakka_v2_runtime_t *runtime = nullptr;
  coakka_v2_host_handles_t handles{};
  coakka_v2_ask_client_t *client = nullptr;
  coakka_v2_frame_reader_t *reader = nullptr;
  int request_fd = -1;
  bool stopped = false;
  ReceiverIo receiver_io = ReceiverIo::off;

  Host(bool server, bool separate, uint16_t port, uint16_t alternate = 0,
       uint32_t mode = COAKKA_V2_TCP_CONNECTION_MULTIPLEXED,
       ReceiverIo io = ReceiverIo::off, bool raw_terminal_lanes = false,
       const char *target = "svc.framed")
      : receiver_io(io) {
    const bool opt_in = receiver_io != ReceiverIo::off;
    // Native multiplex selects the framed request lane when its accepted
    // frame ceiling exceeds the owned queue's capacity. Verify that choice
    // below. The combined legacy lane has no public readiness opt-in.
    COAKKA_LANE_CHECK(!opt_in || (server && separate));
    const coakka_v2_runtime_config_t base{"framed-lifecycle",
                                          server ? "server" : "client", 1,
                                          opt_in ? 8192 : 32};
    coakka_v2_tcp_connection_options_t intent{};
    intent.struct_size = sizeof(intent);
    intent.fields = COAKKA_V2_TCP_CONNECTION_FIELD_MODE;
    intent.mode = mode;
    if (server && !opt_in) {
      runtime = coakka_v2_runtime_create(&base);
      COAKKA_LANE_CHECK(runtime != nullptr);
      coakka_v2_runtime_startup_config_t legacy{};
      legacy.struct_size = sizeof(legacy);
      COAKKA_LANE_CHECK(coakka_v2_runtime_get_startup_config(runtime, &legacy) ==
                        COAKKA_V2_ERR_FEATURE_UNAVAILABLE);
      COAKKA_LANE_CHECK(coakka_v2_runtime_apply_tcp_connection_options(
                            runtime, &intent) == COAKKA_V2_OK);
      coakka_v2_tcp_connection_config_snapshot_t accepted{};
      accepted.struct_size = sizeof(accepted);
      COAKKA_LANE_CHECK(coakka_v2_runtime_get_tcp_connection_config(
                            runtime, &accepted) == COAKKA_V2_OK &&
                        accepted.mode == intent.mode);
    } else {
      coakka_v2_runtime_startup_options_t options{};
      options.struct_size = sizeof(options);
      options.connection = &intent;
      const coakka_v2_startup_io_options_t io_intent{sizeof(io_intent), 1u, 0u};
      options.io = opt_in ? &io_intent : nullptr;
      const auto *startup = opt_in || mode != COAKKA_V2_TCP_CONNECTION_MULTIPLEXED
                                ? &options : nullptr;
      COAKKA_LANE_CHECK(coakka_v2_runtime_create_native(
                            &base, startup, &runtime) == COAKKA_V2_OK);
      coakka_v2_runtime_startup_config_t accepted{};
      accepted.struct_size = sizeof(accepted);
      COAKKA_LANE_CHECK(
          coakka_v2_runtime_get_startup_config(runtime, &accepted) ==
              COAKKA_V2_OK &&
          accepted.connection.mode == mode &&
          accepted.connection.explicitly_configured_fields ==
              (startup == nullptr ? 0u : intent.fields));
    }
    if (opt_in) {
      coakka_v2_runtime_delivery_config_t delivery{};
      delivery.struct_size = sizeof(delivery);
      COAKKA_LANE_CHECK(coakka_v2_runtime_get_delivery_config(runtime, &delivery) ==
                            COAKKA_V2_OK &&
                        delivery.request_mode == COAKKA_V2_STARTUP_DELIVERY_FRAMED);
      check_receiver_io("created", false);
    }
    coakka_v2_network_options_t network{};
    network.struct_size = sizeof(network);
    network.fields =
        server ? COAKKA_V2_NETWORK_ALL_FIELDS : COAKKA_V2_NETWORK_FIELD_MODE;
    network.mode =
        server ? COAKKA_V2_NETWORK_NODE : COAKKA_V2_NETWORK_OUTBOUND_ONLY;
    if (server) {
      network.bind_host = network.advertise_host = "127.0.0.1";
      network.bind_port = network.advertise_port = port;
    }
    COAKKA_LANE_CHECK(coakka_v2_runtime_apply_network_options(
                          runtime, &network) == COAKKA_V2_OK);
    const coakka_v2_endpoint_t endpoints[] = {
        {"127.0.0.1", port, 1,
         server ? static_cast<uint32_t>(COAKKA_V2_ENDPOINT_FLAG_LOCAL) : 0u},
        {"127.0.0.1", alternate, 1, 0}};
    const coakka_v2_route_t route{
        target, alternate == 0 ? COAKKA_V2_ROUTE_STRATEGY_SINGLE_OWNER
                                     : COAKKA_V2_ROUTE_STRATEGY_WEIGHTED_ROUND_ROBIN,
        nullptr, 0, endpoints, alternate == 0 ? size_t{1} : size_t{2}};
    const coakka_v2_control_snapshot_t routes{1, &route, 1};
    COAKKA_LANE_CHECK(coakka_v2_runtime_apply_control_snapshot(
                          runtime, &routes) == COAKKA_V2_OK);
    handles.struct_size = sizeof(handles);
    if (server && separate)
      handles.flags =
          COAKKA_V2_HOST_HANDLES_FLAG_SEPARATE_DELIVERED_REQUEST_LANE;
    COAKKA_LANE_CHECK(coakka_v2_runtime_get_host_handles(runtime, &handles) ==
                      COAKKA_V2_OK);
    COAKKA_LANE_CHECK(coakka_v2_runtime_start(runtime) == COAKKA_V2_OK);
    check_receiver_io("started", true);
    if (server) {
      request_fd = separate ? handles.delivered_request_read_fd
                            : handles.response_read_fd;
      reader = coakka_v2_frame_reader_create(request_fd, 2u * body_size);
      COAKKA_LANE_CHECK(reader != nullptr);
    } else if (!raw_terminal_lanes) {
      COAKKA_LANE_CHECK(coakka_v2_ask_client_create_ex(
                            runtime, &handles, &client) == COAKKA_V2_OK);
    }
  }

  void close_request_reader(bool separate) {
    coakka_v2_frame_reader_destroy(reader);
    reader = nullptr;
    int &fd = separate ? handles.delivered_request_read_fd : handles.response_read_fd;
    COAKKA_LANE_CHECK(fd >= 0 && fd == request_fd);
#if defined(_WIN32)
    COAKKA_LANE_CHECK(_close(fd) == 0);
#else
    COAKKA_LANE_CHECK(close(fd) == 0);
#endif
    fd = -1;
    request_fd = -1;
  }

  coakka_v2_runtime_stats_t stats() {
    coakka_v2_runtime_stats_t value{};
    value.struct_size = sizeof(value);
    COAKKA_LANE_CHECK(coakka_v2_runtime_get_stats(runtime, &value) ==
                      COAKKA_V2_OK);
    return value;
  }
  void check_receiver_io(const char *stage, bool running) {
    if (receiver_io == ReceiverIo::off) return;
    const bool active = receiver_io == ReceiverIo::active;
    coakka_v2_runtime_startup_config_t facts{};
    facts.struct_size = sizeof(facts);
    COAKKA_LANE_CHECK(coakka_v2_runtime_get_startup_config(runtime, &facts) == COAKKA_V2_OK);
    COAKKA_LANE_CHECK(facts.io.requested == 1 && facts.io.compiled == 1 && facts.io.probed == 1 &&
                      facts.io.supported == active && facts.io.effective == (running && active) &&
                      facts.io.probe_error == (active ? 0 : EACCES));
    std::printf("receiver_io stage=%s requested=%u supported=%u effective=%u error=%d\n",
                stage, facts.io.requested, facts.io.supported, facts.io.effective, facts.io.probe_error);
  }
  void stop() {
    const auto start = Clock::now();
    COAKKA_LANE_CHECK(coakka_v2_runtime_stop(runtime) == COAKKA_V2_OK);
    COAKKA_LANE_CHECK(Clock::now() - start < 3s);
    stopped = true;
    check_receiver_io("stopped", false);
  }
  ~Host() {
    coakka_v2_frame_reader_destroy(reader);
    coakka_v2_ask_client_destroy(client);
    if (!stopped)
      stop();
    coakka_v2_runtime_destroy(runtime);
    coakka_v2_host_handles_close(&handles);
  }
};

uint8_t *build_request(const char *id, size_t size, uint32_t timeout,
                       size_t &length, const char *target = "svc.framed") {
  std::vector<uint8_t> payload(size);
  for (size_t i = 0; i < size; ++i)
    payload[i] = static_cast<uint8_t>(i * 13u + 7u);
  coakka_v2_client_raw_request_spec_t spec{};
  spec.struct_size = sizeof(spec);
  spec.message_id = id;
  spec.source = "client";
  spec.target = target;
  spec.reply_to = "client/replies";
  spec.payload = payload.data();
  spec.payload_len = payload.size();
  spec.timeout_ms = timeout;
  uint8_t *bytes = nullptr;
  COAKKA_LANE_CHECK(coakka_v2_client_build_raw_request(
                        &spec, &bytes, &length) == COAKKA_V2_OK);
  return bytes;
}

coakka_v2_ask_ticket_t *begin(Host &host, const char *id, size_t size,
                              uint32_t timeout, Clock::time_point *issued_at = nullptr) {
  size_t length = 0;
  auto *bytes = build_request(id, size, timeout, length);
  coakka_v2_ask_ticket_t *ticket = nullptr;
  if (issued_at != nullptr)
    *issued_at = Clock::now();
  COAKKA_LANE_CHECK(coakka_v2_ask_client_begin(host.client, bytes, length,
                                               &ticket) == COAKKA_V2_OK &&
                    ticket != nullptr);
  coakka_v2_client_bytes_release(bytes);
  return ticket;
}

struct ExpectedFailure {
  int32_t reason = 0;
  uint32_t attempts = 1;
  bool ambiguous = false;
  bool allow_ambiguous_transport_failure = false;
};

void await_terminal(coakka_v2_ask_ticket_t *ticket, const char *id,
                    bool response, bool expired,
                    bool stopped_before_expiry = false,
                    size_t original_size = 0,
                    ExpectedFailure expected = {}) {
  uint32_t kind = COAKKA_V2_CLIENT_RESULT_NONE;
  uint8_t *bytes = nullptr;
  size_t size = 0;
  COAKKA_LANE_CHECK(coakka_v2_ask_ticket_await(ticket, terminal_wait_ms, &kind,
                                               &bytes, &size) == COAKKA_V2_OK);
  coakka_v2_message_value_owner_t *owner = nullptr;
  if (response) {
    if (kind == COAKKA_V2_CLIENT_RESULT_DEADLETTER) {
      coakka_v2_deadletter_value_t failure{};
      failure.struct_size = sizeof(failure);
      if (coakka_v2_client_decode_deadletter_value(bytes, size, &owner, &failure) == COAKKA_V2_OK) {
        std::fprintf(stderr, "unexpected deadletter id=%s reason=%d attempts=%u certainty=%u\n",
                     id, failure.reason, failure.endpoint_attempt_count,
                     failure.failure == nullptr ? 0u : failure.failure->certainty);
        coakka_v2_message_value_release(owner);
      }
      coakka_v2_client_bytes_release(bytes);
      COAKKA_LANE_CHECK(false && "expected exact correlated response");
    }
    coakka_v2_message_value_t value{};
    value.struct_size = sizeof(value);
    COAKKA_LANE_CHECK(kind == COAKKA_V2_CLIENT_RESULT_RESPONSE &&
                      coakka_v2_client_decode_message_value(
                          bytes, size, &owner, &value) == COAKKA_V2_OK);
    COAKKA_LANE_CHECK(
        value.address.correlation_id.size == std::strlen(id) &&
        std::memcmp(value.address.correlation_id.data, id, std::strlen(id)) ==
            0 &&
        value.payload.size == 3 && value.payload.data[0] == 0xff &&
        value.payload.data[1] == 0 && value.payload.data[2] == 0x7f);
  } else {
    coakka_v2_deadletter_value_t value{};
    value.struct_size = sizeof(value);
    COAKKA_LANE_CHECK(kind == COAKKA_V2_CLIENT_RESULT_DEADLETTER &&
                      coakka_v2_client_decode_deadletter_value(
                          bytes, size, &owner, &value) == COAKKA_V2_OK);
    if (expected.reason != 0) {
      std::printf("observed %s terminal reason=%d attempts=%u certainty=%u\n", id,
                  value.reason, value.endpoint_attempt_count,
                  value.failure == nullptr ? 0u : value.failure->certainty);
      std::fflush(stdout);
    }
    COAKKA_LANE_CHECK(value.original != nullptr &&
                      value.original->address.message_id.size ==
                          std::strlen(id) &&
                      std::memcmp(value.original->address.message_id.data, id,
                                  std::strlen(id)) == 0 &&
                      value.endpoint_attempt_count == expected.attempts);
    if (expected.reason != 0) {
      const bool transport_closed_first =
          expected.allow_ambiguous_transport_failure &&
          value.reason == COAKKA_V2_DEADLETTER_REASON_REMOTE_TRANSPORT_FAILED &&
          value.failure != nullptr &&
          value.failure->certainty == COAKKA_V2_VALUE_DELIVERY_AMBIGUOUS;
      COAKKA_LANE_CHECK(value.reason == expected.reason || transport_closed_first);
    }
    if (expected.ambiguous)
      COAKKA_LANE_CHECK(value.failure != nullptr &&
                        value.failure->certainty == COAKKA_V2_VALUE_DELIVERY_AMBIGUOUS);
    if (expired)
      COAKKA_LANE_CHECK(value.reason ==
                        COAKKA_V2_DEADLETTER_REASON_REMOTE_REPLY_TIMEOUT);
    if (stopped_before_expiry)
      COAKKA_LANE_CHECK(value.reason !=
                        COAKKA_V2_DEADLETTER_REASON_REMOTE_REPLY_TIMEOUT);
    if (original_size != 0) {
      COAKKA_LANE_CHECK(value.original->payload.size == original_size);
      for (size_t i = 0; i < original_size; ++i)
        COAKKA_LANE_CHECK(value.original->payload.data[i] ==
                          static_cast<uint8_t>(i * 13u + 7u));
    }
  }
  coakka_v2_message_value_release(owner);
  coakka_v2_client_bytes_release(bytes);
  bytes = nullptr;
  size = 0;
  COAKKA_LANE_CHECK(coakka_v2_ask_ticket_poll(ticket, &kind, &bytes, &size) ==
                        COAKKA_V2_ERR_INVALID_ARG &&
                    bytes == nullptr && size == 0);
}

void check_request(const uint8_t *frame, size_t frame_size, const char *id,
                   size_t expected_size) {
  coakka_v2_message_value_owner_t *owner = nullptr;
  coakka_v2_message_value_t value{};
  value.struct_size = sizeof(value);
  COAKKA_LANE_CHECK(coakka_v2_client_decode_message_value(
                        frame, frame_size, &owner, &value) == COAKKA_V2_OK);
  COAKKA_LANE_CHECK(
      value.address.message_id.size == std::strlen(id) &&
      std::memcmp(value.address.message_id.data, id, std::strlen(id)) == 0 &&
      value.payload.size == expected_size);
  for (size_t i = 0; i < expected_size; ++i)
    COAKKA_LANE_CHECK(value.payload.data[i] ==
                      static_cast<uint8_t>(i * 13u + 7u));
  coakka_v2_message_value_release(owner);
}

void reply_with_frame(Host &server, uint8_t *frame, size_t frame_size) {
  const uint8_t payload[]{0xff, 0, 0x7f};
  coakka_v2_client_raw_reply_spec_t spec{};
  spec.struct_size = sizeof(spec);
  spec.request_buf = frame;
  spec.request_len = frame_size;
  spec.source = "svc.framed";
  spec.payload = payload;
  spec.payload_len = sizeof(payload);
  uint8_t *reply = nullptr;
  size_t reply_size = 0;
  COAKKA_LANE_CHECK(coakka_v2_client_build_raw_reply(
                        &spec, &reply, &reply_size) == COAKKA_V2_OK);
  coakka_v2_frame_release(frame);
  // Builder output has its own owner;the original request lease ended above.
  COAKKA_LANE_CHECK(coakka_v2_runtime_submit_envelope(
                        server.runtime, reply, reply_size) == COAKKA_V2_OK);
  coakka_v2_client_bytes_release(reply);
}

void reply_to_frame(Host &server, const char *id, size_t expected_size) {
  uint8_t *frame = nullptr;
  size_t frame_size = 0;
  COAKKA_LANE_CHECK(coakka_v2_frame_read_wait(server.reader, wait_ms, &frame,
                                            &frame_size) == COAKKA_V2_OK);
  check_request(frame, frame_size, id, expected_size);
  reply_with_frame(server, frame, frame_size);
}

void expect_empty_request_lane(Host &host) {
  uint8_t *extra = nullptr;
  size_t extra_size = 0;
  COAKKA_LANE_CHECK(coakka_v2_frame_read_try(host.reader, &extra, &extra_size) ==
                        COAKKA_V2_ERR_WOULD_BLOCK &&
                    extra == nullptr && extra_size == 0);
}

void exercise_failover(bool separate, const char *order, uint32_t mode) {
  const bool cut_payload = std::strcmp(order, "cut-partial-payload") == 0;
  const bool healthy_alternate = cut_payload || std::strcmp(order, "healthy-alternate") == 0;
  const bool exhausted_alternates = std::strcmp(order, "closed-alternates") == 0;
  const bool single_closed = std::strcmp(order, "single-closed") == 0;
  const bool reply_loss = std::strcmp(order, "reply-loss") == 0;
  const bool reply_withheld = std::strcmp(order, "reply-withheld") == 0;
  const bool delivered = reply_loss || reply_withheld;
  COAKKA_LANE_CHECK(healthy_alternate || exhausted_alternates || single_closed ||
                    delivered);
  const size_t payload_size = cut_payload ? body_size : 64u * 1024u;
  const auto primary_port = reserve_port();
  Host primary(true, separate, primary_port, 0, mode);
  uint16_t alternate_port = 0;
  std::optional<Host> alternate;
  if (!single_closed) {
    alternate_port = reserve_port();
    COAKKA_LANE_CHECK(alternate_port != primary_port);
    alternate.emplace(true, separate, alternate_port, 0, mode);
  }
  if (!delivered && !cut_payload)
    primary.close_request_reader(separate);
  if (exhausted_alternates)
    alternate->close_request_reader(separate);

  Host client(false, false, primary_port, alternate_port, mode);
  const uint32_t budget_ms = cut_payload ? 10000u : reply_withheld ? 600u : wait_ms;
  const auto started = Clock::now();
  auto *ticket = begin(client, order, payload_size, budget_ms);
  if (cut_payload) {
    const auto prefix = await_unread_prefix(primary.request_fd, 9);
    COAKKA_LANE_CHECK(static_cast<size_t>(prefix.bytes) < payload_size);
    expect_empty_request_lane(*alternate);
    primary.close_request_reader(separate);
    std::printf("closed the host reader within the payload: unread=%d capacity=%d\n",
                prefix.bytes, prefix.capacity);
  }
  if (delivered) {
    uint8_t *frame = nullptr;
    size_t frame_size = 0;
    COAKKA_LANE_CHECK(coakka_v2_frame_read_wait(primary.reader, wait_ms, &frame,
                                              &frame_size) == COAKKA_V2_OK);
    check_request(frame, frame_size, order, payload_size);
    coakka_v2_frame_release(frame);
    expect_empty_request_lane(primary);
    COAKKA_LANE_CHECK(Clock::now() < started + std::chrono::milliseconds(budget_ms));
    if (reply_loss)
      primary.stop(); // Close the real TCP session after the host owns the request.
  }
  const uint32_t attempts = healthy_alternate || exhausted_alternates ? 2u : 1u;
  if (healthy_alternate) {
    reply_to_frame(*alternate, order, payload_size);
    await_terminal(ticket, order, true, false);
  } else {
    int32_t reason = COAKKA_V2_DEADLETTER_REASON_RUNTIME_STOPPED;
    // An orderly stop ends a per-exchange reply wait with RUNTIME_STOPPED.
    // Multiplex retires the socket, so the sender sees a transport failure.
    // Both carry ambiguous delivery because the host consumed the frame.
    if (reply_loss && mode == COAKKA_V2_TCP_CONNECTION_MULTIPLEXED)
      reason = COAKKA_V2_DEADLETTER_REASON_REMOTE_TRANSPORT_FAILED;
    if (reply_withheld)
      reason = COAKKA_V2_DEADLETTER_REASON_REMOTE_REPLY_TIMEOUT;
    await_terminal(ticket, order, false, false, false, payload_size,
                   {reason, attempts, delivered});
  }
  const auto elapsed = Clock::now() - started;
  if (!reply_withheld)
    COAKKA_LANE_CHECK(elapsed < std::chrono::milliseconds(budget_ms));
  coakka_v2_ask_ticket_destroy(ticket);
  if (alternate && !exhausted_alternates)
    expect_empty_request_lane(*alternate);
  client.stop();
  if (!primary.stopped)
    primary.stop();
  if (alternate)
    alternate->stop();

  const auto sent = client.stats();
  COAKKA_LANE_CHECK(sent.transport_submit_attempt_count == attempts &&
                    sent.transport_probe_connect_success_count == attempts &&
                    sent.transport_probe_connect_failure_count == 0 &&
                    sent.remote_failover_attempt_count == attempts - 1 &&
                    sent.remote_failover_success_count == (healthy_alternate ? 1u : 0u) &&
                    sent.remote_failover_exhausted_count ==
                        (exhausted_alternates || single_closed ? 1u : 0u) &&
                    sent.remote_reply_timeout_count == (reply_withheld ? 1u : 0u) &&
                    sent.deadletter_count == (healthy_alternate ? 0u : 1u) &&
                    sent.remote_response_forwarded_count == (healthy_alternate ? 1u : 0u));
  const auto assert_queued_refusal = [separate](Host &host) {
    const auto received = host.stats();
    const size_t high_water = separate ? received.delivered_request_outbound_queue_high_watermark
                                       : received.response_outbound_queue_high_watermark;
    COAKKA_LANE_CHECK(high_water == 1u && received.deadletter_count == 1u &&
                      received.delivered_request_outbound_queue_depth == 0 &&
                      received.response_outbound_queue_depth == 0);
  };
  if (!delivered)
    assert_queued_refusal(primary);
  if (exhausted_alternates)
    assert_queued_refusal(*alternate);
  std::printf("PASS framed failover order=%s lane=%s mode=%u payload=%zu "
              "attempts=%u terminal_us=%lld\n", order,
              separate ? "separate" : "combined", mode, payload_size, attempts,
              static_cast<long long>(std::chrono::duration_cast<std::chrono::microseconds>(elapsed).count()));
}

void closed_reader_at_deadline(bool separate, bool before, ReceiverIo io,
                               uint32_t mode) {
#if defined(__linux__)
  constexpr size_t payload_size = 64u * 1024u;
  constexpr auto reserve = 40ms;
  constexpr auto post_expiry_window = 70ms;
#elif defined(_WIN32)
  constexpr size_t payload_size = 128u * 1024u;
  constexpr auto reserve = 160ms;
  constexpr auto post_expiry_window = 120ms;
#else
  constexpr size_t payload_size = body_size;
  constexpr auto reserve = 160ms; // Leave room for the larger alternate frame.
  constexpr auto post_expiry_window = 70ms;
#endif
  constexpr uint32_t budget_ms = 1500;
  const char *id = "closed-reader-deadline";
  const uint16_t primary_port = reserve_port();
  Host primary(true, separate, primary_port, 0, mode, io);
  const uint16_t alternate_port = reserve_port();
  Host alternate(true, separate, alternate_port, 0, mode, io);
  Host client(false, false, primary_port, alternate_port, mode);

#if defined(__linux__)
  const int pipe_capacity = fcntl(primary.request_fd, F_SETPIPE_SZ, 4096);
  COAKKA_LANE_CHECK(pipe_capacity > 0 && static_cast<size_t>(pipe_capacity) < payload_size);
#endif
  Clock::time_point submit_start;
  auto *ticket = begin(client, id, payload_size, budget_ms, &submit_start);
  const auto nominal_deadline = submit_start + std::chrono::milliseconds(budget_ms);
  const auto prefix = await_unread_prefix(primary.request_fd);
  COAKKA_LANE_CHECK(prefix.bytes > 0 && static_cast<size_t>(prefix.bytes) < payload_size);
#if defined(__linux__)
  COAKKA_LANE_CHECK(prefix.capacity == pipe_capacity);
#endif
  const auto held = primary.stats();
  const size_t high_water =
      separate ? held.delivered_request_outbound_queue_high_watermark
               : held.response_outbound_queue_high_watermark;
  COAKKA_LANE_CHECK(high_water == 1u && held.deadletter_count == 0u);

  std::this_thread::sleep_until(before ? nominal_deadline - reserve
                                       : nominal_deadline + 20ms);
  Clock::time_point terminal_at;
  if (!before) {
    // Require a Core-issued timeout before closing the real reader. An
    // expired caller wait would leave the Core attempt active.
    await_terminal(ticket, id, false, true, false, payload_size);
    terminal_at = Clock::now();
    COAKKA_LANE_CHECK(client.stats().remote_reply_timeout_count == 1u);
  }
  const auto [unread, capacity] = await_unread_prefix(primary.request_fd, 9);
  COAKKA_LANE_CHECK(static_cast<size_t>(unread) < payload_size);
#if defined(__linux__)
  COAKKA_LANE_CHECK(unread == pipe_capacity);
#endif
  primary.close_request_reader(separate);
  const auto closed_at = Clock::now();
  const auto close_offset = std::chrono::duration_cast<std::chrono::microseconds>(
      closed_at - nominal_deadline).count();
  std::printf("reader closed offset_us=%lld unread=%d capacity=%d\n",
              static_cast<long long>(close_offset), unread, capacity);
  std::fflush(stdout);
  if (before) {
    COAKKA_LANE_CHECK(closed_at >= nominal_deadline - reserve &&
                      closed_at < nominal_deadline);
    reply_to_frame(alternate, id, payload_size);
    await_terminal(ticket, id, true, false);
    terminal_at = Clock::now();
    COAKKA_LANE_CHECK(terminal_at < nominal_deadline);
  } else {
    COAKKA_LANE_CHECK(closed_at > nominal_deadline &&
                      closed_at <= nominal_deadline + post_expiry_window);
  }
  coakka_v2_ask_ticket_destroy(ticket);

  // Let the failed handoff complete while the sender can still receive it.
  // The primary deadletter count witnesses the writer outcome before stop.
  const auto observation_end = closed_at + 100ms;
  std::this_thread::sleep_until(observation_end);
  COAKKA_LANE_CHECK(primary.stats().deadletter_count == 1u);
  uint8_t *extra = nullptr;
  size_t extra_size = 0;
  COAKKA_LANE_CHECK(coakka_v2_frame_read_try(alternate.reader, &extra, &extra_size) ==
                    COAKKA_V2_ERR_WOULD_BLOCK && extra == nullptr && extra_size == 0u);

  client.stop();
  primary.stop();
  alternate.stop();
  const auto sent = client.stats();
  COAKKA_LANE_CHECK(sent.transport_submit_attempt_count == (before ? 2u : 1u) &&
                    sent.remote_failover_attempt_count == (before ? 1u : 0u) &&
                    sent.remote_reply_timeout_count == (before ? 0u : 1u) &&
                    sent.deadletter_count == (before ? 0u : 1u) &&
                    sent.remote_response_forwarded_count == (before ? 1u : 0u));
  const auto released = primary.stats();
  COAKKA_LANE_CHECK(released.delivered_request_outbound_queue_depth == 0u &&
                    released.response_outbound_queue_depth == 0u);
  const auto offset = std::chrono::duration_cast<std::chrono::microseconds>(
      closed_at - nominal_deadline).count();
  const auto elapsed = std::chrono::duration_cast<std::chrono::microseconds>(
      terminal_at - submit_start).count();
  std::printf("PASS timed closed reader order=%s lane=%s payload=%zu "
              "capacity=%d unread=%d hwm=%zu close_offset_us=%lld "
              "terminal_us=%lld attempts=%llu remote_replies=%llu "
              "deadletters=%llu\n",
              before ? "before" : "after", separate ? "separate" : "combined",
              payload_size, capacity, unread, high_water,
              static_cast<long long>(offset), static_cast<long long>(elapsed),
              static_cast<unsigned long long>(sent.transport_submit_attempt_count),
              static_cast<unsigned long long>(sent.remote_response_forwarded_count),
              static_cast<unsigned long long>(sent.deadletter_count));
}

void expect_retired_partial_frame(Host &server) {
  uint8_t *partial = nullptr;
  size_t length = 0;
  COAKKA_LANE_CHECK(coakka_v2_frame_read_wait(server.reader, wait_ms, &partial,
                                              &length) == COAKKA_V2_ERR_IO &&
                    partial == nullptr && length == 0);
}

void require_empty_after_stop(Host &server, const char *checkpoint) {
  const auto stopped = server.stats();
  std::printf("%s: state=%u delivered_depth=%zu response_depth=%zu deadletter_depth=%zu\n",
              checkpoint, static_cast<unsigned>(stopped.runtime_state),
              stopped.delivered_request_outbound_queue_depth,
              stopped.response_outbound_queue_depth,
              stopped.deadletter_outbound_queue_depth);
  std::fflush(stdout);
  COAKKA_LANE_CHECK(stopped.runtime_state == COAKKA_V2_STATE_STOPPED &&
                    stopped.delivered_request_outbound_queue_depth == 0 &&
                    stopped.response_outbound_queue_depth == 0 &&
                    stopped.deadletter_outbound_queue_depth == 0);
}

void exercise_stop_order(bool separate, const char *order, ReceiverIo io,
                         uint32_t mode) {
  const bool reply_first = std::strcmp(order, "reply-before-stop") == 0;
  const bool deadline_first = std::strcmp(order, "deadline-before-stop") == 0;
  const bool cancel_first = std::strcmp(order, "cancel-before-stop") == 0;
  const bool stop_first = std::strcmp(order, "stop-before-cancel") == 0;
  COAKKA_LANE_CHECK(reply_first || deadline_first || cancel_first || stop_first);
  const uint16_t port = reserve_port();
  Host server(true, separate, port, 0, mode, io);
  Host client(false, false, port, 0, mode);
  const uint32_t budget_ms = deadline_first ? 1000u : 10000u;
  const auto started = Clock::now();
  auto *ticket = begin(client, order, body_size, budget_ms);
  if (reply_first) {
    // Successful decode at the caller witnesses publication before stop.
    reply_to_frame(server, order, body_size);
    await_terminal(ticket, order, true, false);
  } else {
    const auto prefix = await_unread_prefix(server.request_fd);
    COAKKA_LANE_CHECK(prefix.bytes > 0 &&
                      static_cast<size_t>(prefix.bytes) < body_size &&
                      Clock::now() < started + std::chrono::milliseconds(budget_ms));
    if (deadline_first)
      await_terminal(ticket, order, false, true, false, body_size);
    if (cancel_first)
      coakka_v2_ask_ticket_cancel(ticket);
  }
  server.stop();
  require_empty_after_stop(server, "immediately after stop");
  if (stop_first)
    await_terminal(ticket, order, false, false, true, body_size);
  if (!reply_first) {
    expect_retired_partial_frame(server);
    require_empty_after_stop(server, "after partial frame retirement");
  }
  coakka_v2_ask_ticket_cancel(ticket);
  uint32_t kind = COAKKA_V2_CLIENT_RESULT_NONE;
  uint8_t *bytes = nullptr;
  size_t size = 0;
  COAKKA_LANE_CHECK(coakka_v2_ask_ticket_poll(ticket, &kind, &bytes, &size) ==
                        COAKKA_V2_ERR_INVALID_ARG &&
                    bytes == nullptr && size == 0);
  coakka_v2_ask_ticket_destroy(ticket);
  client.stop();
  const auto sent = client.stats();
  COAKKA_LANE_CHECK(sent.transport_submit_attempt_count == 1 &&
                    sent.remote_failover_attempt_count == 0 &&
                    sent.remote_reply_timeout_count == (deadline_first ? 1u : 0u) &&
                    sent.remote_response_forwarded_count == (reply_first ? 1u : 0u) &&
                    sent.deadletter_count <= 1u);
  if (!cancel_first)
    COAKKA_LANE_CHECK(sent.deadletter_count == (reply_first ? 0u : 1u));
  std::printf("PASS framed stop order=%s lane=%s one attempt and retired ticket\n",
              order, separate ? "separate" : "combined");
}

void exercise(bool separate, const char *order, bool short_wait) {
  const bool expired = std::strcmp(order, "deadline") == 0;
  const bool cancelled = std::strcmp(order, "cancel") == 0;
  const bool stopping = std::strcmp(order, "stop") == 0;
  COAKKA_LANE_CHECK(expired || cancelled || stopping);
  COAKKA_LANE_CHECK(!short_wait || (!separate && stopping));
  const uint16_t port = reserve_port();
  Host server(true, separate, port);
  Host client(false, false, port);
  auto *ticket = begin(client, "partial-frame", body_size,
                       short_wait ? 10000
                       : expired  ? 1000
                                  : wait_ms);
  const auto [prefix, capacity] = await_unread_prefix(server.request_fd);
  COAKKA_LANE_CHECK(prefix > 0 && static_cast<size_t>(prefix) < body_size);
  const auto held = server.stats();
  const size_t high_water =
      separate ? held.delivered_request_outbound_queue_high_watermark
               : held.response_outbound_queue_high_watermark;
  COAKKA_LANE_CHECK(high_water >= 1 && high_water <= 32);
  std::printf("reached partial framed handoff:lane=%s prefix=%d "
              "pipe_capacity=%d hwm=%zu\n",
              separate ? "separate" : "combined", prefix, capacity, high_water);

  if (stopping) {
    if (short_wait) {
      // No host frame has been drained or replied to, and Core's request
      // deadline remains live. Expiring this caller wait must retain the
      // ticket.
      uint32_t kind = COAKKA_V2_CLIENT_RESULT_NONE;
      uint8_t *bytes = nullptr;
      size_t size = 0;
      COAKKA_LANE_CHECK(
          coakka_v2_ask_ticket_await(ticket, 1u, &kind, &bytes, &size) ==
              COAKKA_V2_ERR_WOULD_BLOCK &&
          kind == COAKKA_V2_CLIENT_RESULT_NONE && bytes == nullptr &&
          size == 0);
    }
    server.stop();
    require_empty_after_stop(server, "immediately after stop");
    await_terminal(ticket, "partial-frame", false, false, short_wait, body_size);
    if (short_wait)
      COAKKA_LANE_CHECK(client.stats().remote_reply_timeout_count == 0);
    expect_retired_partial_frame(server);
    require_empty_after_stop(server, "after partial frame retirement");
  } else {
    if (expired)
      await_terminal(ticket, "partial-frame", false, true, false, body_size);
    if (cancelled) {
      const auto started = Clock::now();
      coakka_v2_ask_ticket_cancel(ticket);
      const auto duration = Clock::now() - started;
      COAKKA_LANE_CHECK(duration < 3s);
      std::printf(
          "cancel_ns=%lld\n",
          static_cast<long long>(
              std::chrono::duration_cast<std::chrono::nanoseconds>(duration)
                  .count()));
    }
    reply_to_frame(server, "partial-frame", body_size);
    auto *healthy = begin(client, "healthy-after-partial", 32, wait_ms);
    reply_to_frame(server, "healthy-after-partial", 32);
    await_terminal(healthy, "healthy-after-partial", true, false);
    coakka_v2_ask_ticket_destroy(healthy);
    const auto source = client.stats();
    COAKKA_LANE_CHECK(source.remote_failover_attempt_count == 0 &&
                      source.transport_submit_attempt_count == 2);
    if (expired)
      COAKKA_LANE_CHECK(source.remote_reply_timeout_count == 1 &&
                        source.transport_probe_connect_success_count == 1 &&
                        source.remote_response_forwarded_count == 1 &&
                        server.stats().late_remote_reply_drop_count == 1);
    if (cancelled) {
      uint32_t kind = COAKKA_V2_CLIENT_RESULT_NONE;
      uint8_t *bytes = nullptr;
      size_t length = 0;
      COAKKA_LANE_CHECK(
          coakka_v2_ask_ticket_poll(ticket, &kind, &bytes, &length) ==
              COAKKA_V2_ERR_INVALID_ARG &&
          bytes == nullptr && length == 0);
    }
  }
  coakka_v2_ask_ticket_destroy(ticket);
  std::printf("PASS real partial framed %s/%s:exact identity,terminal "
              "ownership and joined cleanup\n",
              separate ? "separate" : "combined", order);
}
#if defined(__linux__)
#include "ordered_linux.inc"
#endif
#include "terminal_output_orders.inc"
#include "mixed_lane_orders.inc"
#include "mux_credit_retirement.inc"
} // namespace

int main(int argc, char **argv) {
  coakka_v2_runtime_info_t info{};
  info.struct_size = sizeof(info);
  COAKKA_LANE_CHECK(coakka_v2_runtime_get_info(&info) == COAKKA_V2_OK);
  COAKKA_LANE_CHECK(info.abi_version == 1 && info.runtime_version &&
                    std::strcmp(info.runtime_version, "3.4") == 0 &&
                    info.git_commit && std::strcmp(info.git_commit,
                        "2af7d7bbff82400ef7a4193ea74e764c67c8e5e8") == 0);
  COAKKA_LANE_CHECK((argc == 3 || argc == 4) &&
                    (std::strcmp(argv[1], "separate") == 0 ||
                     std::strcmp(argv[1], "combined") == 0));
  const bool separate = std::strcmp(argv[1], "separate") == 0;
  const char *order = argv[2];
  const bool short_wait = argc == 4 && std::strcmp(argv[3], "short-wait") == 0;
  const bool explicit_mode = argc == 4 && !short_wait;
  uint32_t mode = COAKKA_V2_TCP_CONNECTION_MULTIPLEXED;
  if (explicit_mode) {
    if (std::strcmp(argv[3], "per-exchange") == 0)
      mode = COAKKA_V2_TCP_CONNECTION_PER_EXCHANGE;
    else if (std::strcmp(argv[3], "bounded-pool") == 0)
      mode = COAKKA_V2_TCP_CONNECTION_BOUNDED_POOL;
    else if (std::strcmp(argv[3], "single-flight") == 0)
      mode = COAKKA_V2_TCP_CONNECTION_PERSISTENT_SINGLE_FLIGHT;
    else
      COAKKA_LANE_CHECK(std::strcmp(argv[3], "multiplexed") == 0);
  }
  if (explicit_mode &&
      (std::strcmp(order, "healthy-alternate") == 0 ||
       std::strcmp(order, "cut-partial-payload") == 0 ||
       std::strcmp(order, "closed-alternates") == 0 ||
       std::strcmp(order, "single-closed") == 0 ||
       std::strcmp(order, "reply-loss") == 0 ||
       std::strcmp(order, "reply-withheld") == 0)) {
    exercise_failover(separate, order, mode);
    return 0;
  }
  if (!short_wait && std::strncmp(order, "terminal-output-", 16) == 0) {
    exercise_terminal_output_failure(separate, order, mode);
    return 0;
  }
  if (!short_wait &&
      (std::strcmp(order, "mixed-lanes-drain") == 0 || std::strcmp(order, "mixed-lanes-stop") == 0)) {
    exercise_mixed_lanes(separate, std::strcmp(order, "mixed-lanes-stop") == 0, mode);
    return 0;
  }
  if (argc == 3 && std::strcmp(order, "mux-credit-retirement") == 0) {
    COAKKA_LANE_CHECK(separate);
    exercise_mux_credit_retirement();
    return 0;
  }
#if defined(__linux__)
  const auto io = ordered_receiver_io();
  if (argc == 3 && std::strcmp(order, "close-after-full-write") == 0) {
    exercise_completed_handoff(separate, io);
    return 0;
  }
  if (argc == 3 && std::strcmp(argv[2], "descriptor-reuse") == 0) {
    COAKKA_LANE_CHECK(separate);
    exercise_descriptor_reuse(io, false);
    return 0;
  }
  if (argc == 3 && std::strcmp(order, "descriptor-reuse-duplicate-refusal") == 0) {
    COAKKA_LANE_CHECK(separate);
    exercise_descriptor_reuse(io, true);
    return 0;
  }
  const bool capacity_wait = std::strcmp(argv[2], "stop-during-capacity-wait") == 0;
  if (argc == 3 && (std::strcmp(order, "recover-after-interrupted-write") == 0 ||
                    std::strcmp(order, "refuse-after-interrupted-write") == 0)) {
    exercise_interrupted_write(separate, std::strcmp(order, "recover-after-interrupted-write") == 0, io);
    return 0;
  }
  if (argc == 3 && std::strcmp(order, "replace-under-pressure") == 0) {
    exercise_ordered_stop(separate, StopOrder::replacement, io);
    return 0;
  }
  const bool capacity_full = std::strcmp(argv[2], "stop-at-capacity") == 0;
  if (argc == 3 && (capacity_wait || capacity_full ||
                    std::strcmp(argv[2], "stop-after-detach") == 0)) {
    exercise_ordered_stop(separate, capacity_wait ? StopOrder::waiting :
                          capacity_full ? StopOrder::full : StopOrder::detached,
                          io);
    return 0;
  }
  if (argc == 3 && (std::strcmp(argv[2], "reader-zero-byte") == 0 ||
                    std::strcmp(argv[2], "reader-mid-header") == 0 ||
                    std::strcmp(argv[2], "reader-mid-payload") == 0 ||
                    std::strcmp(argv[2], "cancel-before-refusal") == 0 ||
                    std::strcmp(argv[2], "refusal-before-cancel") == 0)) {
    exercise_reader_fault(separate, argv[2], io);
    return 0;
  }
#else
  const auto io = ReceiverIo::off;
#endif
  const bool before = std::strcmp(order, "close-before-deadline") == 0;
  if (before || std::strcmp(order, "close-after-deadline") == 0) {
    COAKKA_LANE_CHECK(!short_wait);
    closed_reader_at_deadline(separate, before, io, mode);
    return 0;
  }
  if (!short_wait &&
      (std::strcmp(order, "reply-before-stop") == 0 ||
       std::strcmp(order, "deadline-before-stop") == 0 ||
       std::strcmp(order, "cancel-before-stop") == 0 ||
       std::strcmp(order, "stop-before-cancel") == 0)) {
    exercise_stop_order(separate, order, io, mode);
    return 0;
  }
  COAKKA_LANE_CHECK(!explicit_mode);
  exercise(separate, order, short_wait);
  return 0;
}
