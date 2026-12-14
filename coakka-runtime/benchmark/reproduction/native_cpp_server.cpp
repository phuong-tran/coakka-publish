#include "coakka/v2/client.h"
#include "coakka/v2/control.h"
#include "coakka/v2/runtime.h"
#include "coakka/v2/runtime_startup.h"
#include "coakka/v2/runtime_transport_config.h"
#include "coakka/v2/transport.h"

#include <algorithm>
#include <arpa/inet.h>
#include <atomic>
#include <cerrno>
#include <charconv>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <exception>
#include <iostream>
#include <mutex>
#include <poll.h>
#include <sched.h>
#include <stdexcept>
#include <thread>
#include <unistd.h>
#include <vector>

extern "C" int coakka_perf_admit_loaded_images(void);

namespace {

constexpr std::size_t kFrameOverheadAllowance = 1024u * 1024u;

// Harness-owned CPU placement: threads inherit the creator's mask. This does
// not change Core loop counts or claim that process affinity is Core state.
void place_benchmark_threads(const char *name) {
  const char *value = std::getenv(name);
  if (value == nullptr)
    return;
  cpu_set_t mask;
  CPU_ZERO(&mask);
  const char *cursor = value;
  do {
    char *end = nullptr;
    const long cpu = std::strtol(cursor, &end, 10);
    if (end == cursor || cpu < 0 || cpu >= CPU_SETSIZE ||
        (*end != '\0' && *end != ',')) {
      throw std::runtime_error("invalid benchmark CPU list");
    }
    CPU_SET(cpu, &mask);
    if (*end == '\0')
      break;
    cursor = end + 1;
  } while (true);
  if (sched_setaffinity(0, sizeof(mask), &mask) != 0) {
    throw std::runtime_error("benchmark CPU affinity refused");
  }
}

void close_if_open(int &fd) {
  if (fd >= 0) {
    close(fd);
    fd = -1;
  }
}

void close_host_handles(coakka_v2_host_handles_t &handles) {
  close_if_open(handles.request_write_fd);
  close_if_open(handles.response_read_fd);
  close_if_open(handles.delivered_request_read_fd);
  close_if_open(handles.deadletter_read_fd);
  close_if_open(handles.control_write_fd);
  close_if_open(handles.monitor_read_fd);
}

coakka_v2_host_handles_t empty_host_handles() {
  coakka_v2_host_handles_t handles{};
  handles.request_write_fd = handles.response_read_fd =
      handles.delivered_request_read_fd = handles.deadletter_read_fd =
          handles.control_write_fd = handles.monitor_read_fd = -1;
  return handles;
}

const char *benchmark_ipv4_address() {
  const char *configured =
      std::getenv("COAKKA_V2_PUBLIC_TCP_BENCH_IPV4_ADDRESS");
  return configured != nullptr && configured[0] != '\0' ? configured
                                                        : "127.0.0.1";
}

uint16_t reserve_endpoint_port() {
  const int fd = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
  if (fd < 0) {
    throw std::runtime_error("socket failed while reserving endpoint port");
  }

  sockaddr_in address{};
  address.sin_family = AF_INET;
  if (inet_pton(AF_INET, benchmark_ipv4_address(), &address.sin_addr) != 1) {
    close(fd);
    throw std::runtime_error("invalid benchmark IPv4 address");
  }
  address.sin_port = 0;
  if (bind(fd, reinterpret_cast<sockaddr *>(&address), sizeof(address)) != 0) {
    close(fd);
    throw std::runtime_error("bind failed while reserving endpoint port");
  }

  socklen_t address_len = sizeof(address);
  if (getsockname(fd, reinterpret_cast<sockaddr *>(&address), &address_len) !=
      0) {
    close(fd);
    throw std::runtime_error(
        "getsockname failed while reserving endpoint port");
  }
  close(fd);
  return ntohs(address.sin_port);
}

// Only the fixture's controller pipe and unused framed fallback use this wait.
coakka_v2_status_t wait_fd_readable(int fd, int timeout_ms) {
  pollfd descriptor{fd, POLLIN, 0};
  const int status = poll(&descriptor, 1, timeout_ms);
  if (status < 0)
    return errno == EINTR ? COAKKA_V2_ERR_WOULD_BLOCK : COAKKA_V2_ERR_IO;
  if (status == 0)
    return COAKKA_V2_ERR_WOULD_BLOCK;
  if ((descriptor.revents & POLLIN) != 0)
    return COAKKA_V2_OK;
  if ((descriptor.revents & (POLLHUP | POLLNVAL)) != 0)
    return COAKKA_V2_ERR_CLOSED;
  if ((descriptor.revents & POLLERR) != 0)
    return COAKKA_V2_ERR_IO;
  return COAKKA_V2_OK;
}

bool native_product_benchmark_enabled() {
  const char *value = std::getenv("COAKKA_V2_BENCH_NATIVE_PRODUCT");
  if (value == nullptr || std::strcmp(value, "0") == 0)
    return false;
  if (std::strcmp(value, "1") == 0)
    return true;
  throw std::runtime_error("invalid native product benchmark selector");
}

coakka_v2_runtime_t *make_runtime(const char *system_name, const char *node_id,
                                  const coakka_v2_network_options_t &network) {
  coakka_v2_runtime_config_t config{};
  coakka_v2_runtime_t *runtime;

  config.system_name = system_name;
  config.node_id = node_id;
  config.strict_no_drop = 1;
  config.queue_capacity = 256;
  if (native_product_benchmark_enabled()) {
    if (coakka_v2_runtime_create_native(&config, nullptr, &runtime) !=
        COAKKA_V2_OK) {
      return nullptr;
    }
    /* Fixture roles are application intent, not a host default or a
     * capability guess. Never acquire a listener from route metadata. */
    if (coakka_v2_runtime_apply_network_options(runtime, &network) !=
        COAKKA_V2_OK) {
      coakka_v2_runtime_destroy(runtime);
      return nullptr;
    }
    coakka_v2_runtime_startup_config_t accepted{};
    coakka_v2_runtime_delivery_config_t delivery{};
    accepted.struct_size = sizeof(accepted);
    delivery.struct_size = sizeof(delivery);
    if (coakka_v2_runtime_get_startup_config(runtime, &accepted) !=
            COAKKA_V2_OK ||
        coakka_v2_runtime_get_delivery_config(runtime, &delivery) !=
            COAKKA_V2_OK ||
        accepted.connection.mode != COAKKA_V2_TCP_CONNECTION_MULTIPLEXED ||
        !accepted.io.compiled || accepted.io.requested || accepted.io.probed ||
        accepted.io.effective || accepted.monitor.enabled ||
        delivery.compiled == 0u ||
        delivery.request_mode != COAKKA_V2_STARTUP_DELIVERY_OWNED_QUEUE ||
        delivery.response_mode != COAKKA_V2_STARTUP_DELIVERY_OWNED_QUEUE ||
        delivery.remote_batch_max_calls != 8u ||
        delivery.slot_capacity != 16u ||
        delivery.byte_capacity != 4u * 1024u * 1024u) {
      coakka_v2_runtime_destroy(runtime);
      return nullptr;
    }
  } else {
    runtime = coakka_v2_runtime_create(&config);
  }
  const char *tls_fixture_dir =
      std::getenv("COAKKA_V2_PUBLIC_TCP_TLS_FIXTURE_DIR");
  const char *tls_mode = std::getenv("COAKKA_V2_PUBLIC_TCP_TLS_MODE");
  if (runtime != nullptr && tls_fixture_dir != nullptr &&
      tls_fixture_dir[0] != '\0') {
    const std::string ca = std::string(tls_fixture_dir) + "/ca.pem";
    const std::string cert = std::string(tls_fixture_dir) + "/server.pem";
    const std::string key = std::string(tls_fixture_dir) + "/server.key";
    coakka_v2_tcp_security_options_t options{};
    options.struct_size = sizeof(options);
    options.fields = COAKKA_V2_TCP_SECURITY_ALL_FIELDS;
    options.mode = tls_mode != nullptr && std::strcmp(tls_mode, "mtls") == 0
                       ? COAKKA_V2_TCP_SECURITY_MUTUAL_TLS
                       : COAKKA_V2_TCP_SECURITY_TLS;
    options.credential_source_kind = COAKKA_V2_TLS_CREDENTIAL_SOURCE_FILE;
    options.reload_mode = COAKKA_V2_TLS_RELOAD_GRACEFUL;
    options.credential_generation = 1u;
    options.credential_id = "roundtrip-generation-1";
    options.ca_certificate_file = ca.c_str();
    options.identity_certificate_file = cert.c_str();
    options.private_key_file = key.c_str();
    if (coakka_v2_runtime_apply_tcp_security_options(runtime, &options) !=
        COAKKA_V2_OK) {
      coakka_v2_runtime_destroy(runtime);
      return nullptr;
    }
  }
  if (runtime != nullptr) {
    const char *configured_mode =
        std::getenv("COAKKA_V2_PUBLIC_TCP_CONNECTION_MODE");
    uint32_t mode = COAKKA_V2_TCP_CONNECTION_PER_EXCHANGE;
    if (configured_mode != nullptr && configured_mode[0] != '\0') {
      if (std::strcmp(configured_mode, "per_exchange") == 0) {
        mode = COAKKA_V2_TCP_CONNECTION_PER_EXCHANGE;
      } else if (std::strcmp(configured_mode, "persistent_single_flight") ==
                 0) {
        mode = COAKKA_V2_TCP_CONNECTION_PERSISTENT_SINGLE_FLIGHT;
      } else if (std::strcmp(configured_mode, "bounded_pool") == 0) {
        mode = COAKKA_V2_TCP_CONNECTION_BOUNDED_POOL;
      } else if (std::strcmp(configured_mode, "multiplexed") == 0) {
        mode = COAKKA_V2_TCP_CONNECTION_MULTIPLEXED;
      } else {
        coakka_v2_runtime_destroy(runtime);
        return nullptr;
      }
    }
    if (native_product_benchmark_enabled()) {
      if (mode != COAKKA_V2_TCP_CONNECTION_MULTIPLEXED) {
        coakka_v2_runtime_destroy(runtime);
        return nullptr;
      }
    } else if (mode != COAKKA_V2_TCP_CONNECTION_PER_EXCHANGE) {
      coakka_v2_tcp_connection_options_t options{};
      options.struct_size = sizeof(options);
      options.fields = COAKKA_V2_TCP_CONNECTION_FIELD_MODE;
      options.mode = mode;
      if (coakka_v2_runtime_apply_tcp_connection_options(runtime, &options) !=
          COAKKA_V2_OK) {
        coakka_v2_runtime_destroy(runtime);
        return nullptr;
      }
    }
  }
  return runtime;
}

// Benchmark control protocol, used outside the timed request path. The
// controller owns stdin and must send one exact bounded command before its
// deadline. A partial command, EOF or controller failure cannot leave owners
// waiting forever.
void await_bench_command(int fd, const char *expected,
                         std::chrono::milliseconds timeout) {
  const auto deadline = std::chrono::steady_clock::now() + timeout;
  const size_t length = std::strlen(expected);
  if (length > 6u)
    throw std::runtime_error("invalid controller command bound");
  for (size_t index = 0; index <= length;) {
    const auto now = std::chrono::steady_clock::now();
    if (now >= deadline)
      throw std::runtime_error("controller command timed out");
    const auto remaining =
        std::chrono::duration_cast<std::chrono::milliseconds>(deadline - now)
            .count();
    const coakka_v2_status_t ready =
        wait_fd_readable(fd, static_cast<int>(std::max<int64_t>(1, remaining)));
    if (ready == COAKKA_V2_ERR_WOULD_BLOCK)
      continue;
    if (ready != COAKKA_V2_OK)
      throw std::runtime_error("controller input closed or unavailable");
    char byte = 0;
    const auto count = ::read(fd, &byte, 1u);
    if (count < 0 && errno == EINTR)
      continue;
    if (count != 1)
      throw std::runtime_error("controller input truncated");
    if (byte != (index < length ? expected[index] : '\n'))
      throw std::runtime_error("invalid controller command");
    ++index;
  }
}

void bench_phase(const char *phase) {
  std::cout << "{\"control_schema\":1,\"phase\":\"" << phase << "\"}\n"
            << std::flush;
  if (!std::cout)
    throw std::runtime_error("controller output unavailable");
}

size_t strict_bench_number(const char *text, size_t maximum,
                           size_t minimum = 1u) {
  size_t number = 0u;
  const char *end = text + std::strlen(text);
  const auto parsed = std::from_chars(text, end, number);
  if (parsed.ec != std::errc{} || parsed.ptr != end || number < minimum ||
      number > maximum)
    throw std::runtime_error("invalid process benchmark numeric argument");
  return number;
}

size_t benchmark_response_size(size_t request_size) {
  const char *value = std::getenv("COAKKA_V2_BENCH_RESPONSE_BYTES");
  return value == nullptr ? request_size : strict_bench_number(value, 1048576u);
}

// Benchmark-only server owner. The immutable payload borrow outlives this
// object; stop joins the responder before closing handles or releasing runtime.
class BenchServer {
public:
  explicit BenchServer(const std::vector<uint8_t> &payload,
                       const std::vector<uint8_t> *response = nullptr)
      : payload_(payload),
        response_payload_(response == nullptr ? payload : *response) {
    try {
      start();
    } catch (...) {
      stop();
      throw;
    }
  }
  ~BenchServer() { stop(); }
  BenchServer(const BenchServer &) = delete;
  BenchServer &operator=(const BenchServer &) = delete;
  uint16_t port() const noexcept { return port_; }

  void rethrow_error() const {
    std::lock_guard<std::mutex> lock(server_error_mutex_);
    if (server_error_ != nullptr) {
      std::rethrow_exception(server_error_);
    }
  }

private:
  void response_loop() noexcept {
    try {
      while (!stop_response_loop_.load(std::memory_order_acquire)) {
        uint8_t *delivered_buf = nullptr;
        std::size_t delivered_len = 0u;
        const uint8_t *request_bytes = nullptr;
        coakka_v2_owned_frame_t *product_frame = nullptr;
        coakka_v2_status_t read_rc;
        if (store_product_reader_ != nullptr) {
          read_rc = coakka_v2_request_reader_read(store_product_reader_, 100u,
                                                  &product_frame);
          if (read_rc == COAKKA_V2_OK) {
            request_bytes = coakka_v2_owned_frame_data(product_frame);
            delivered_len = coakka_v2_owned_frame_size(product_frame);
            owned_receipts_.fetch_add(1u, std::memory_order_relaxed);
          }
        } else {
          read_rc = coakka_v2_frame_read_try(store_request_reader_,
                                             &delivered_buf, &delivered_len);
          request_bytes = delivered_buf;
        }
        if (read_rc == COAKKA_V2_ERR_WOULD_BLOCK) {
          if (store_product_reader_ != nullptr)
            continue;
          const coakka_v2_status_t wait_rc =
              wait_fd_readable(store_handles_.delivered_request_read_fd, 100);
          if (wait_rc != COAKKA_V2_OK && wait_rc != COAKKA_V2_ERR_WOULD_BLOCK) {
            throw std::runtime_error("store reply pump wait failed");
          }
          continue;
        }
        if (read_rc != COAKKA_V2_OK) {
          throw std::runtime_error("store reply pump frame read failed");
        }

        uint8_t *reply_buf = nullptr;
        std::size_t reply_len = 0u;
        coakka_v2_client_raw_reply_spec_t reply_spec{};
        reply_spec.struct_size = sizeof(reply_spec);
        reply_spec.request_buf = request_bytes;
        reply_spec.request_len = delivered_len;
        reply_spec.source = "svc.echo";
        reply_spec.payload = response_payload_.data();
        reply_spec.payload_len = response_payload_.size();
        const coakka_v2_status_t build_rc = coakka_v2_client_build_raw_reply(
            &reply_spec, &reply_buf, &reply_len);
        // The builder returns independent reply storage. Releasing the
        // delivered frame returns its credit before the reply is submitted.
        if (store_product_reader_ != nullptr)
          coakka_v2_owned_frame_release(product_frame);
        else
          coakka_v2_frame_release(delivered_buf);
        if (build_rc != COAKKA_V2_OK) {
          throw std::runtime_error("store reply pump build failed");
        }
        const coakka_v2_status_t submit_rc = coakka_v2_runtime_submit_envelope(
            store_runtime_, reply_buf, reply_len);
        coakka_v2_client_bytes_release(reply_buf);
        if (submit_rc != COAKKA_V2_OK) {
          throw std::runtime_error("store reply pump submit failed");
        }
      }
    } catch (...) {
      std::lock_guard<std::mutex> lock(server_error_mutex_);
      server_error_ = std::current_exception();
    }
  }

  void start() {
    place_benchmark_threads("COAKKA_V2_BENCH_SERVER_CPUS");
    const char *endpoint_host = benchmark_ipv4_address();
    port_ = reserve_endpoint_port();
    const uint16_t port = port_;
    coakka_v2_endpoint_t store_endpoint{
        .host = endpoint_host,
        .port = port,
        .weight = 1,
        .flags = COAKKA_V2_ENDPOINT_FLAG_LOCAL,
    };
    coakka_v2_route_t store_route{
        .target = "svc.echo",
        .strategy = COAKKA_V2_ROUTE_STRATEGY_SINGLE_OWNER,
        .route_key_hint = nullptr,
        .flags = 0,
        .endpoints = &store_endpoint,
        .endpoint_count = 1,
    };
    coakka_v2_control_snapshot_t store_snapshot{
        .generation = 1,
        .routes = &store_route,
        .route_count = 1,
    };
    coakka_v2_network_options_t network{};
    network.struct_size = sizeof(network);
    network.fields = COAKKA_V2_NETWORK_ALL_FIELDS;
    network.mode = COAKKA_V2_NETWORK_NODE;
    network.bind_host = endpoint_host;
    network.advertise_host = endpoint_host;
    network.bind_port = port;
    network.advertise_port = port;
    store_runtime_ = make_runtime("tcp-bench-store", "store-node", network);
    if (store_runtime_ == nullptr) {
      throw std::runtime_error("runtime_create failed");
    }

    store_handles_.struct_size = sizeof(store_handles_);
    if (!native_product_benchmark_enabled())
      store_handles_.flags =
          COAKKA_V2_HOST_HANDLES_FLAG_SEPARATE_DELIVERED_REQUEST_LANE;
    if (coakka_v2_runtime_get_host_handles(store_runtime_, &store_handles_) !=
        COAKKA_V2_OK) {
      throw std::runtime_error("runtime_get_host_handles failed");
    }
    if (coakka_v2_runtime_apply_control_snapshot(
            store_runtime_, &store_snapshot) != COAKKA_V2_OK) {
      throw std::runtime_error("runtime_apply_control_snapshot failed");
    }
    if (coakka_v2_runtime_start(store_runtime_) != COAKKA_V2_OK) {
      throw std::runtime_error("runtime_start failed");
    }

    if (native_product_benchmark_enabled()) {
      if (coakka_v2_runtime_request_reader_create(
              store_runtime_, &store_handles_, &store_product_reader_) !=
          COAKKA_V2_OK)
        throw std::runtime_error("product request reader creation failed");
    } else {
      store_request_reader_ = coakka_v2_frame_reader_create(
          store_handles_.delivered_request_read_fd,
          payload_.size() + kFrameOverheadAllowance);
    }
    if (store_product_reader_ == nullptr && store_request_reader_ == nullptr) {
      throw std::runtime_error("benchmark client/reader creation failed");
    }
    response_thread_ = std::thread([this] { response_loop(); });
  }

  void stop() noexcept {
    stop_response_loop_.store(true, std::memory_order_release);
    if (response_thread_.joinable()) {
      response_thread_.join();
    }
    if (store_request_reader_ != nullptr) {
      coakka_v2_frame_reader_destroy(store_request_reader_);
      store_request_reader_ = nullptr;
    }
    if (store_product_reader_ != nullptr) {
      coakka_v2_request_reader_destroy(store_product_reader_);
      store_product_reader_ = nullptr;
    }
    if (store_runtime_ != nullptr) {
      (void)coakka_v2_runtime_stop(store_runtime_);
      coakka_v2_runtime_destroy(store_runtime_);
      store_runtime_ = nullptr;
    }
    close_host_handles(store_handles_);
  }

  const std::vector<uint8_t> &payload_;
  // Both immutable buffers are fixture-owned and outlive responder join.
  const std::vector<uint8_t> &response_payload_;
  uint16_t port_ = 0u;
  coakka_v2_runtime_t *store_runtime_ = nullptr;
  coakka_v2_host_handles_t store_handles_ = empty_host_handles();
  coakka_v2_frame_reader_t *store_request_reader_ = nullptr;
  coakka_v2_request_reader_t *store_product_reader_ = nullptr;
  alignas(64) std::atomic<uint64_t> owned_receipts_{0};
  std::thread response_thread_;
  std::atomic<bool> stop_response_loop_{false};
  mutable std::mutex server_error_mutex_;
  std::exception_ptr server_error_;
};

} // namespace

int main(int argc, char **argv) {
  try {
    if (argc != 3 || std::strcmp(argv[1], "--server") != 0 ||
        std::strcmp(argv[2], "32") != 0) {
      throw std::runtime_error("usage: native-cpp-server --server 32");
    }
    if (!coakka_perf_admit_loaded_images()) {
      throw std::runtime_error("loaded image identity differs");
    }
    if (!native_product_benchmark_enabled() ||
        std::strcmp(benchmark_ipv4_address(), "127.0.0.1") != 0) {
      throw std::runtime_error(
          "the benchmark needs the default native TCP loopback profile");
    }
    const std::vector<uint8_t> payload(strict_bench_number(argv[2], 32u), 'x');
    const std::vector<uint8_t> response(benchmark_response_size(payload.size()),
                                        'x');
    {
      BenchServer server(payload, &response);
      std::cout << "{\"control_schema\":1,\"phase\":\"ready\",\"port\":"
                << server.port() << ",\"server_runtimes\":1}\n"
                << std::flush;
      if (!std::cout)
        throw std::runtime_error("controller output unavailable");
      await_bench_command(0, "stop", std::chrono::seconds(120));
      server.rethrow_error();
    }
    bench_phase("stopped");
    return EXIT_SUCCESS;
  } catch (const std::exception &error) {
    std::fprintf(stderr, "%s\n", error.what());
    return EXIT_FAILURE;
  }
}
