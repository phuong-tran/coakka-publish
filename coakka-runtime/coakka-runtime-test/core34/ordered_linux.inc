// Public ABI fixtures for the Linux pipe checkpoints. The shim controls only
// the local write syscall. The locked Core owns every transition around it.
struct PipeCheckpoint {
  int (*arm)(int, size_t, int);
  int (*arm_retry)(int);
  int (*arm_complete)(int);
  int (*observed_retry)();
  int (*wait)(int);
  void (*release)();

  PipeCheckpoint()
      : arm(symbol<decltype(arm)>("coakka_fixture_arm_pipe")),
        arm_retry(symbol<decltype(arm_retry)>("coakka_fixture_arm_pipe_retry")),
        arm_complete(symbol<decltype(arm_complete)>("coakka_fixture_arm_pipe_complete")),
        observed_retry(symbol<decltype(observed_retry)>("coakka_fixture_observed_retry")),
        wait(symbol<decltype(wait)>("coakka_fixture_wait_pipe")),
        release(symbol<decltype(release)>("coakka_fixture_release_pipe")) {}

  template <typename Function> static Function symbol(const char *name) {
    auto *address = dlsym(RTLD_DEFAULT, name);
    COAKKA_LANE_CHECK(address != nullptr && sizeof(address) == sizeof(Function));
    Function function{};
    std::memcpy(&function, &address, sizeof(function));
    return function;
  }
};

void require_retired_ticket(coakka_v2_ask_ticket_t *ticket) {
  uint32_t kind = COAKKA_V2_CLIENT_RESULT_NONE;
  uint8_t *data = nullptr;
  size_t size = 0;
  COAKKA_LANE_CHECK(coakka_v2_ask_ticket_poll(ticket, &kind, &data, &size) ==
                        COAKKA_V2_ERR_INVALID_ARG && data == nullptr &&
                    size == 0);
}

void observe_pipe_checkpoint(Host &primary, bool separate, PipeCheckpoint &pipe,
                             size_t prefix) {
  COAKKA_LANE_CHECK(pipe.wait(0) == 1);
  int bytes = -1;
  COAKKA_LANE_CHECK(ioctl(primary.request_fd, FIONREAD, &bytes) == 0 &&
                    bytes >= 0 && static_cast<size_t>(bytes) == prefix);
  const auto stats = primary.stats();
  const auto depth = separate ? stats.delivered_request_outbound_queue_depth
                              : stats.response_outbound_queue_depth;
  const auto high_water = separate ? stats.delivered_request_outbound_queue_high_watermark
                                   : stats.response_outbound_queue_high_watermark;
  COAKKA_LANE_CHECK(depth == 0 && high_water == 1 && stats.deadletter_count == 0);
  std::printf("detached prefix=%d depth=%zu high-water=%zu\n", bytes, depth, high_water);
}

template <typename Predicate> void await_checkpoint(Predicate ready) {
  const auto deadline = Clock::now() + 3s;
  while (!ready()) {
    COAKKA_LANE_CHECK(Clock::now() < deadline);
    std::this_thread::sleep_for(1ms);
  }
}

ReceiverIo ordered_receiver_io() {
  const auto *profile = std::getenv("COAKKA_NATIVE_TEST_ORDERED_IO");
  if (profile == nullptr) return ReceiverIo::off;
  if (std::strcmp(profile, "active") == 0) return ReceiverIo::active;
  COAKKA_LANE_CHECK(std::strcmp(profile, "fallback") == 0);
  return ReceiverIo::fallback;
}

void exercise_completed_handoff(bool separate, ReceiverIo io) {
  const auto primary_port = reserve_port();
  Host primary(true, separate, primary_port, 0, COAKKA_V2_TCP_CONNECTION_MULTIPLEXED, io);
  const auto alternate_port = reserve_port();
  Host alternate(true, separate, alternate_port, 0, COAKKA_V2_TCP_CONNECTION_MULTIPLEXED, io);
  Host client(false, false, primary_port, alternate_port);
  constexpr size_t size = 8192;
  constexpr char id[] = "full-framed-handoff";
  COAKKA_LANE_CHECK(fcntl(primary.request_fd, F_GETPIPE_SZ) > static_cast<int>(2 * size));
  PipeCheckpoint pipe;
  COAKKA_LANE_CHECK(pipe.arm_complete(primary.request_fd) == 1);
  auto *ticket = begin(client, id, size, 8000);
  COAKKA_LANE_CHECK(pipe.wait(0) == 1);

  // The kernel accepted the entire frame, while Core still owns its receipt.
  uint8_t *frame = nullptr;
  size_t frame_size = 0;
  COAKKA_LANE_CHECK(coakka_v2_frame_read_wait(primary.reader, wait_ms, &frame, &frame_size) == COAKKA_V2_OK);
  check_request(frame, frame_size, id, size);
  expect_empty_request_lane(primary);
  primary.close_request_reader(separate);
  pipe.release();
  reply_with_frame(primary, frame, frame_size);
  await_terminal(ticket, id, true, false);
  coakka_v2_ask_ticket_destroy(ticket);
  expect_empty_request_lane(alternate);
  client.stop();
  primary.stop();
  alternate.stop();
  require_empty_after_stop(primary, "completed handoff stop");
  const auto sent = client.stats();
  COAKKA_LANE_CHECK(sent.transport_submit_attempt_count == 1 && sent.remote_failover_attempt_count == 0 &&
                    sent.remote_response_forwarded_count == 1 && sent.deadletter_count == 0);
  std::puts("PASS reader closes after full handoff, original reply matches and no alternate is attempted");
}

struct AcceptedSocket {
  int fd;
  ino_t inode;
};

std::optional<AcceptedSocket> accepted_socket(uint16_t port) {
  std::optional<AcceptedSocket> found;
  for (const auto &entry : std::filesystem::directory_iterator("/proc/self/fd")) {
    const auto name = entry.path().filename().string();
    int fd = -1;
    const auto parsed = std::from_chars(name.data(), name.data() + name.size(), fd);
    if (parsed.ec != std::errc{} || parsed.ptr != name.data() + name.size())
      continue;
    sockaddr_in local{}, peer{};
    socklen_t local_size = sizeof(local), peer_size = sizeof(peer);
    if (getsockname(fd, reinterpret_cast<sockaddr *>(&local), &local_size) != 0 ||
        local_size != sizeof(local) || local.sin_family != AF_INET ||
        ntohs(local.sin_port) != port ||
        getpeername(fd, reinterpret_cast<sockaddr *>(&peer), &peer_size) != 0)
      continue;
    struct stat state{};
    COAKKA_LANE_CHECK(fstat(fd, &state) == 0 && S_ISSOCK(state.st_mode) && !found);
    found = AcceptedSocket{fd, state.st_ino};
  }
  return found;
}

size_t count_proc_entries(const char *path) {
  size_t count = 0;
  for ([[maybe_unused]] const auto &entry : std::filesystem::directory_iterator(path))
    ++count;
  return count;
}

void exercise_descriptor_reuse(ReceiverIo io, bool check_duplicate_refusal) {
  const size_t original_fds = count_proc_entries("/proc/self/fd");
  const size_t original_tasks = count_proc_entries("/proc/self/task");
  {
    const auto port = reserve_port();
    Host server(true, true, port, 0, COAKKA_V2_TCP_CONNECTION_MULTIPLEXED, io);
    const size_t server_fds = count_proc_entries("/proc/self/fd");
    constexpr size_t size = 64u * 1024u;
    constexpr char expired_id[] = "retired-connection";
    auto old_client = std::make_unique<Host>(false, false, port);
    auto client = std::make_unique<Host>(false, false, port);
    auto *expired = begin(*old_client, expired_id, size, 650);
    uint8_t *old_frame = nullptr;
    size_t old_size = 0;
    COAKKA_LANE_CHECK(coakka_v2_frame_read_wait(server.reader, wait_ms, &old_frame,
                                              &old_size) == COAKKA_V2_OK);
    check_request(old_frame, old_size, expired_id, size);
    const auto old_socket = accepted_socket(port);
    COAKKA_LANE_CHECK(old_socket.has_value());
    await_terminal(expired, expired_id, false, true, false, size);
    coakka_v2_ask_ticket_destroy(expired);
    old_client->stop();
    const auto sent = old_client->stats();
    COAKKA_LANE_CHECK(sent.deadletter_count == 1 && sent.transport_submit_attempt_count == 1);
    old_client.reset();
    await_checkpoint([&] { return !accepted_socket(port); });

    if (check_duplicate_refusal) {
      // An app-host must supply a fresh message ID. Keep the expired
      // request outstanding at the app-host while testing the refusal.
      {
        Host duplicate(false, false, port);
        auto *reused = begin(duplicate, expired_id, size, wait_ms);
        await_terminal(reused, expired_id, false, false, false, size);
        require_retired_ticket(reused);
        expect_empty_request_lane(server);
        coakka_v2_ask_ticket_destroy(reused);
        duplicate.stop();
        const auto refused = duplicate.stats();
        COAKKA_LANE_CHECK(refused.remote_reply_timeout_count == 0 &&
                          refused.transport_submit_attempt_count == 1 &&
                          refused.deadletter_count == 1 &&
                          refused.remote_response_forwarded_count == 0);
      }
      await_checkpoint([&] { return !accepted_socket(port); });
    }

    // On first use this sender opens a two-fd wakeup before connect. Leave
    // those two slots plus connect and accept. Only touch fixture-owned fds.
    std::vector<int> reservations;
    for (;;) {
      const int fd = open("/dev/null", O_RDONLY | O_CLOEXEC);
      COAKKA_LANE_CHECK(fd >= 0 && fd <= old_socket->fd);
      reservations.push_back(fd);
      if (fd == old_socket->fd) break;
    }
    constexpr int slots_for_connection = 4;
    COAKKA_LANE_CHECK(reservations.size() >= slots_for_connection);
    for (int i = 0; i < slots_for_connection; ++i) {
      COAKKA_LANE_CHECK(close(reservations.back()) == 0);
      reservations.pop_back();
    }
    constexpr char next_id[] = "replacement-connection";
    auto *next = begin(*client, next_id, size, wait_ms);
    COAKKA_LANE_CHECK(await_unread_prefix(server.request_fd).bytes > 0);
    const auto new_socket = accepted_socket(port);
    COAKKA_LANE_CHECK(new_socket.has_value());
    for (const int fd : reservations)
      COAKKA_LANE_CHECK(close(fd) == 0);
    std::fprintf(stderr, "accepted sockets old_fd=%d old_inode=%llu new_fd=%d new_inode=%llu\n",
                 old_socket->fd, static_cast<unsigned long long>(old_socket->inode),
                 new_socket->fd, static_cast<unsigned long long>(new_socket->inode));
    COAKKA_LANE_CHECK(old_socket->fd == new_socket->fd && old_socket->inode != new_socket->inode);
    const uint8_t old_payload[]{0x41, 0x00, 0xff};
    coakka_v2_client_raw_reply_spec_t late{};
    late.struct_size = sizeof(late);
    late.request_buf = old_frame;
    late.request_len = old_size;
    late.source = "svc.framed";
    late.payload = old_payload;
    late.payload_len = sizeof(old_payload);
    uint8_t *old_reply = nullptr;
    size_t old_reply_size = 0;
    COAKKA_LANE_CHECK(coakka_v2_client_build_raw_reply(&late, &old_reply, &old_reply_size) ==
                      COAKKA_V2_OK);
    coakka_v2_frame_release(old_frame);
    COAKKA_LANE_CHECK(coakka_v2_runtime_submit_envelope(server.runtime, old_reply, old_reply_size) ==
                      COAKKA_V2_OK);
    coakka_v2_client_bytes_release(old_reply);

    reply_to_frame(server, next_id, size);
    await_terminal(next, next_id, true, false);
    coakka_v2_ask_ticket_destroy(next);
    constexpr char followup_id[] = "reuse-followup";
    auto *followup = begin(*client, followup_id, 32, wait_ms);
    reply_to_frame(server, followup_id, 32);
    await_terminal(followup, followup_id, true, false);
    coakka_v2_ask_ticket_destroy(followup);
    const auto reused = accepted_socket(port);
    COAKKA_LANE_CHECK(reused && reused->inode == new_socket->inode);
    expect_empty_request_lane(server);
    client->stop();
    const auto replies = client->stats();
    COAKKA_LANE_CHECK(replies.remote_response_forwarded_count == 2 &&
                      replies.deadletter_count == 0 && replies.transport_submit_attempt_count == 2);
    client.reset();
    await_checkpoint([&] { return !accepted_socket(port) &&
                                  count_proc_entries("/proc/self/fd") <= server_fds; });
    server.stop();
  }
  await_checkpoint([&] {
    return count_proc_entries("/proc/self/fd") == original_fds &&
           count_proc_entries("/proc/self/task") == original_tasks;
  });
  std::printf("PASS descriptor reused by a new socket, duplicate-ID refusal=%d, "
              "exact replacement terminals and cleanup\n", check_duplicate_refusal);
}

void exercise_reader_fault(bool separate, const char *order, ReceiverIo io) {
  const bool cancel_before = std::strcmp(order, "cancel-before-refusal") == 0;
  const bool cancel_after = std::strcmp(order, "refusal-before-cancel") == 0;
  const bool cancelled = cancel_before || cancel_after;
  const bool partial_payload = std::strcmp(order, "reader-mid-payload") == 0;
  const size_t prefix = std::strcmp(order, "reader-zero-byte") == 0 ? 0u
                       : partial_payload ? 8u + 64u : 4u;
  constexpr size_t payload = 64u * 1024u;
  constexpr uint32_t budget = 10000u;
  const auto primary_port = reserve_port();
  Host primary(true, separate, primary_port, 0, COAKKA_V2_TCP_CONNECTION_MULTIPLEXED, io);
  const auto alternate_port = reserve_port();
  Host alternate(true, separate, alternate_port, 0, COAKKA_V2_TCP_CONNECTION_MULTIPLEXED, io);
  Host client(false, false, primary_port, alternate_port);
  PipeCheckpoint pipe;
  COAKKA_LANE_CHECK(pipe.arm(primary.request_fd, prefix, 0) == 1);
  const auto started = Clock::now();
  auto *ticket = begin(client, order, payload, budget);
  observe_pipe_checkpoint(primary, separate, pipe, prefix);
  if (prefix > 0u) {
    // The framed reader cannot yield an incomplete request. Closing this
    // reader discards the partial parser state before the alternate proceeds.
    expect_empty_request_lane(primary);
  }
  expect_empty_request_lane(alternate);
  if (cancel_before) {
    coakka_v2_ask_ticket_cancel(ticket);
    require_retired_ticket(ticket);
  }
  primary.close_request_reader(separate);
  pipe.release();
  COAKKA_LANE_CHECK(pipe.wait(1) == 1);
  if (cancel_after) {
    COAKKA_LANE_CHECK(await_unread_prefix(alternate.request_fd).bytes > 0);
    coakka_v2_ask_ticket_cancel(ticket);
    require_retired_ticket(ticket);
  }
  reply_to_frame(alternate, order, payload);
  if (cancelled) {
    // The public cancel retires local matching. The Core may complete the
    // already accepted transport attempt and account for the peer's reply.
    await_checkpoint([&] { return client.stats().remote_response_forwarded_count == 1; });
    require_retired_ticket(ticket);
  } else {
    await_terminal(ticket, order, true, false);
  }
  COAKKA_LANE_CHECK(Clock::now() < started + std::chrono::milliseconds(budget));
  expect_empty_request_lane(alternate);
  coakka_v2_ask_ticket_destroy(ticket);
  client.stop();
  primary.stop();
  alternate.stop();
  const auto sent = client.stats();
  const auto failed = primary.stats();
  COAKKA_LANE_CHECK(sent.transport_submit_attempt_count == 2u &&
                    sent.remote_failover_attempt_count == 1u &&
                    sent.remote_failover_success_count == 1u &&
                    sent.remote_response_forwarded_count == 1u &&
                    sent.remote_reply_timeout_count == 0u && sent.deadletter_count == 0u &&
                    failed.deadletter_count == 1u && failed.response_outbound_queue_depth == 0u &&
                    failed.delivered_request_outbound_queue_depth == 0u);
  std::printf("PASS %s prefix=%zu real EPIPE, 2 attempts, exact alternate frame and 1 Core reply\n", order, prefix);
}

void exercise_interrupted_write(bool separate, bool recover, ReceiverIo io) {
  constexpr size_t payload = 64u * 1024u;
  constexpr uint32_t budget = 10000u;
  constexpr size_t prefix = 4u;
  const char *id = recover ? "recover-after-interrupted-write" : "refuse-after-interrupted-write";
  const auto primary_port = reserve_port();
  Host primary(true, separate, primary_port, 0, COAKKA_V2_TCP_CONNECTION_MULTIPLEXED, io);
  const auto alternate_port = reserve_port();
  Host alternate(true, separate, alternate_port, 0, COAKKA_V2_TCP_CONNECTION_MULTIPLEXED, io);
  Host client(false, false, primary_port, alternate_port);
  PipeCheckpoint pipe;
  COAKKA_LANE_CHECK(pipe.arm_retry(primary.request_fd) == 1);
  const auto admitted = Clock::now();
  auto *ticket = begin(client, id, payload, budget);
  observe_pipe_checkpoint(primary, separate, pipe, prefix);
  expect_empty_request_lane(primary);
  expect_empty_request_lane(alternate);
  if (!recover)
    primary.close_request_reader(separate);
  pipe.release();
  if (!recover)
    COAKKA_LANE_CHECK(pipe.wait(1) == 1);
  Host &receiver = recover ? primary : alternate;
  reply_to_frame(receiver, id, payload);
  await_terminal(ticket, id, true, false);
  COAKKA_LANE_CHECK(pipe.observed_retry() == 1 &&
                    Clock::now() < admitted + std::chrono::milliseconds(budget));
  expect_empty_request_lane(receiver);
  coakka_v2_ask_ticket_destroy(ticket);
  client.stop();
  primary.stop();
  alternate.stop();
  const auto sent = client.stats();
  const auto failed = primary.stats();
  COAKKA_LANE_CHECK(sent.transport_submit_attempt_count == (recover ? 1u : 2u) &&
                    sent.remote_failover_attempt_count == (recover ? 0u : 1u) &&
                    sent.remote_failover_success_count == (recover ? 0u : 1u) &&
                    sent.remote_response_forwarded_count == 1u &&
                    sent.remote_reply_timeout_count == 0u &&
                    sent.deadletter_count == 0u &&
                    failed.deadletter_count == (recover ? 0u : 1u));
  std::printf("PASS %s: four accepted bytes, identical suffix across EINTR and EAGAIN, "
              "writable wait and one exact terminal\n", id);
}

enum class StopOrder { detached, waiting, full, replacement };

void exercise_ordered_stop(bool separate, StopOrder order, ReceiverIo io) {
  const bool capacity_wait = order == StopOrder::waiting;
  const bool replace = order == StopOrder::replacement;
  const bool at_capacity = capacity_wait || order == StopOrder::full || replace;
  COAKKA_LANE_CHECK(!capacity_wait || io == ReceiverIo::off);
  const size_t initial_fds = replace ? count_proc_entries("/proc/self/fd") : 0;
  const size_t initial_tasks = replace ? count_proc_entries("/proc/self/task") : 0;
  constexpr uint32_t budget = 10000u;
  const size_t payload = io == ReceiverIo::off ? body_size : 64u * 1024u;
  const auto port = reserve_port();
  auto original = std::make_unique<Host>(
      true, separate, port, 0, COAKKA_V2_TCP_CONNECTION_MULTIPLEXED, io);
  Host &primary = *original;
  const int original_fd = primary.request_fd;
  struct stat original_pipe{};
  if (replace)
    COAKKA_LANE_CHECK(fstat(original_fd, &original_pipe) == 0);
  auto queue_depth = [&] {
    const auto snapshot = primary.stats();
    return separate ? snapshot.delivered_request_outbound_queue_depth
                    : snapshot.response_outbound_queue_depth;
  };
  std::vector<std::unique_ptr<Host>> clients;
  clients.push_back(std::make_unique<Host>(false, false, port));
  PipeCheckpoint pipe;
  COAKKA_LANE_CHECK(pipe.arm(primary.request_fd, 0u, capacity_wait ? 2 : 1) == 1);
  std::vector<coakka_v2_ask_ticket_t *> tickets;
  char id[40];
  std::snprintf(id, sizeof(id), "ordered-stop-%u", 0u);
  tickets.push_back(begin(*clients.front(), id, payload, budget));
  observe_pipe_checkpoint(primary, separate, pipe, 0u);
  if (at_capacity) {
    const auto snapshot = primary.stats();
    const auto capacity = separate ? snapshot.delivered_request_outbound_queue_capacity
                                   : snapshot.response_outbound_queue_capacity;
    // A detached write occupies one shared multiplex credit. At the native
    // credit limit, one ordinary exchange fills the remaining pipe queue slot.
    constexpr size_t tickets_per_client = 6;
    COAKKA_LANE_CHECK(capacity == (io == ReceiverIo::off ? 4u : 16u));
    const size_t multiplexed = io == ReceiverIo::off ? capacity + 1u + capacity_wait : capacity;
    for (size_t i = 1; i < multiplexed; ++i) {
      if (i % tickets_per_client == 0)
        clients.push_back(std::make_unique<Host>(false, false, port));
      std::snprintf(id, sizeof(id), "ordered-stop-%zu", i);
      tickets.push_back(begin(*clients.back(), id, payload, budget));
    }
    if (io != ReceiverIo::off) {
      await_checkpoint([&] { return queue_depth() == capacity - 1u; });
      clients.push_back(std::make_unique<Host>(
          false, false, port, 0, COAKKA_V2_TCP_CONNECTION_PER_EXCHANGE));
      std::snprintf(id, sizeof(id), "ordered-stop-%zu", capacity);
      tickets.push_back(begin(*clients.back(), id, payload, budget));
    }
    if (capacity_wait)
      COAKKA_LANE_CHECK(pipe.wait(2) == 1);
    else
      await_checkpoint([&] { return queue_depth() == capacity; });
    const auto parked = primary.stats();
    const auto depth = separate ? parked.delivered_request_outbound_queue_depth
                                : parked.response_outbound_queue_depth;
    const auto high_water = separate ? parked.delivered_request_outbound_queue_high_watermark
                                     : parked.response_outbound_queue_high_watermark;
    COAKKA_LANE_CHECK(depth == capacity && high_water == capacity);
    std::printf("depth=%zu capacity=%zu publisher_waiting=%d\n",
                depth, capacity, capacity_wait);
  }
  std::thread stopper([&] { primary.stop(); });
  // A zero-size probe is rejected without admission in the running state.
  // CLOSED specifically witnesses stop sealing public submit while the
  // writer still owns its detached frame and the stop must still join it.
  await_checkpoint([&] { return coakka_v2_runtime_submit_envelope(primary.runtime, nullptr, 0u) ==
                                COAKKA_V2_ERR_CLOSED; });
  if (capacity_wait)
    COAKKA_LANE_CHECK(pipe.wait(3) == 1);
  std::unique_ptr<Host> overlap;
  std::unique_ptr<Host> overlap_client;
  coakka_v2_ask_ticket_t *overlap_ticket = nullptr;
  constexpr char overlap_id[] = "replacement-while-old-stop-joins";
  constexpr size_t replacement_size = 257u;
  if (replace) {
    const auto overlap_port = reserve_port();
    overlap = std::make_unique<Host>(
        true, separate, overlap_port, 0, COAKKA_V2_TCP_CONNECTION_MULTIPLEXED, io);
    overlap_client = std::make_unique<Host>(false, false, overlap_port);
    COAKKA_LANE_CHECK(overlap->request_fd != original_fd);
    overlap_ticket = begin(*overlap_client, overlap_id, replacement_size, budget);
    COAKKA_LANE_CHECK(await_unread_prefix(overlap->request_fd).bytes > 0);
  }
  // The original writer is released only after the replacement owns its own
  // request. The old stop still joins before the original handles can retire.
  pipe.release();
  stopper.join();
  uint8_t *frame = nullptr;
  size_t size = 0;
  COAKKA_LANE_CHECK(coakka_v2_frame_read_wait(primary.reader, wait_ms, &frame, &size) ==
                        COAKKA_V2_ERR_CLOSED && frame == nullptr && size == 0u);
  for (size_t i = 0; i < tickets.size(); ++i) {
    std::snprintf(id, sizeof(id), "ordered-stop-%zu", i);
    await_terminal(tickets[i], id, false, false, true, payload);
    coakka_v2_ask_ticket_destroy(tickets[i]);
  }
  uint64_t attempts = 0;
  uint64_t deadletters = 0;
  for (auto &client : clients) {
    client->stop();
    const auto sent = client->stats();
    attempts += sent.transport_submit_attempt_count;
    deadletters += sent.deadletter_count;
    COAKKA_LANE_CHECK(sent.remote_reply_timeout_count == 0u);
  }
  const auto stopped = primary.stats();
  COAKKA_LANE_CHECK(attempts == tickets.size() && deadletters == tickets.size() &&
                    stopped.runtime_state == COAKKA_V2_STATE_STOPPED &&
                    stopped.response_outbound_queue_depth == 0u &&
                    stopped.delivered_request_outbound_queue_depth == 0u);
  std::printf("PASS stop: full=%d capacity_wait=%d public admission sealed, zero bytes, %zu terminals and joined writer\n",
              at_capacity, capacity_wait, tickets.size());
  if (!replace)
    return;

  reply_to_frame(*overlap, overlap_id, replacement_size);
  await_terminal(overlap_ticket, overlap_id, true, false);
  coakka_v2_ask_ticket_destroy(overlap_ticket);
  expect_empty_request_lane(*overlap);
  overlap_client->stop();
  const auto replacement_stats = overlap_client->stats();
  COAKKA_LANE_CHECK(replacement_stats.transport_submit_attempt_count == 1u &&
                    replacement_stats.remote_response_forwarded_count == 1u &&
                    replacement_stats.deadletter_count == 0u);
  overlap->stop();
  overlap_client.reset();
  overlap.reset();
  clients.clear();
  original.reset();
  auto all_resources_retired = [&] {
    return count_proc_entries("/proc/self/fd") == initial_fds &&
           count_proc_entries("/proc/self/task") == initial_tasks;
  };
  await_checkpoint(all_resources_retired);

  // Reopen the original listener only after the preceding owner joins.
  // The same descriptor number must now identify a different pipe inode.
  {
    Host restarted(true, separate, port, 0, COAKKA_V2_TCP_CONNECTION_MULTIPLEXED, io);
    struct stat replacement_pipe{};
    COAKKA_LANE_CHECK(restarted.request_fd == original_fd &&
                      fstat(restarted.request_fd, &replacement_pipe) == 0 &&
                      replacement_pipe.st_ino != original_pipe.st_ino);
    Host restarted_client(false, false, port);
    constexpr char restarted_id[] = "restarted-after-joined-stop";
    auto *ticket = begin(restarted_client, restarted_id, replacement_size, budget);
    reply_to_frame(restarted, restarted_id, replacement_size);
    await_terminal(ticket, restarted_id, true, false);
    coakka_v2_ask_ticket_destroy(ticket);
    expect_empty_request_lane(restarted);
    restarted_client.stop();
    restarted.stop();
  }
  await_checkpoint(all_resources_retired);
  std::printf("PASS replacement request survived old stop, pipe fd=%d reused and resources retired\n",
              original_fd);
}
