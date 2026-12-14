void require_deadletter(coakka_v2_frame_reader_t *reader, const char *id,
                        int32_t reason, uint32_t attempts) {
  uint8_t *frame = nullptr;
  size_t length = 0;
  COAKKA_LANE_CHECK(coakka_v2_frame_read_wait(reader, wait_ms, &frame, &length) == COAKKA_V2_OK);
  coakka_v2_message_value_owner_t *owner = nullptr;
  coakka_v2_deadletter_value_t value{};
  value.struct_size = sizeof(value);
  COAKKA_LANE_CHECK(coakka_v2_client_decode_deadletter_value(frame, length, &owner, &value) == COAKKA_V2_OK);
  std::printf("deadletter id=%s reason=%d attempts=%u\n", id, value.reason, value.endpoint_attempt_count);
  COAKKA_LANE_CHECK(value.reason == reason && value.endpoint_attempt_count == attempts &&
                    value.original != nullptr);
  const auto &message = *value.original;
  COAKKA_LANE_CHECK(message.address.message_id.size == std::strlen(id) &&
                    std::memcmp(message.address.message_id.data, id, std::strlen(id)) == 0 &&
                    message.payload.size == body_size);
  for (size_t i = 0; i < body_size; ++i) {
    COAKKA_LANE_CHECK(message.payload.data[i] == static_cast<uint8_t>(i * 13u + 7u));
  }
  coakka_v2_message_value_release(owner);
  coakka_v2_frame_release(frame);
}

void submit_raw_request(Host &host, const char *id, const char *target = "svc.framed") {
  size_t length = 0;
  auto *bytes = build_request(id, body_size, 10000, length, target);
  const auto accepted = coakka_v2_runtime_submit_envelope(host.runtime, bytes, length);
  coakka_v2_client_bytes_release(bytes);
  COAKKA_LANE_CHECK(accepted == COAKKA_V2_OK);
}

void exercise_terminal_output_failure(bool separate, const char *order, uint32_t mode) {
  const bool drain = std::strcmp(order, "terminal-output-drain") == 0;
  const bool close_reader = std::strcmp(order, "terminal-output-close") == 0;
  COAKKA_LANE_CHECK(drain || close_reader || std::strcmp(order, "terminal-output-stop") == 0);
  const auto port = reserve_port();
  Host receiver(true, separate, port, 0, mode);
  receiver.close_request_reader(separate);
  Host source(false, false, port, 0, mode, ReceiverIo::off, true);

  submit_raw_request(source, "blocked-terminal");
  const auto prefix = await_unread_prefix(source.handles.deadletter_read_fd);
  COAKKA_LANE_CHECK(prefix.bytes > 0 && static_cast<size_t>(prefix.bytes) < body_size);
  submit_raw_request(source, "queued-terminal");

  // The first terminal holds the writer on a full pipe. Observe the second
  // failed request in the terminal queue before releasing either owner.
  const auto until = Clock::now() + 5s;
  for (;;) {
    const auto stats = source.stats();
    if (stats.deadletter_count == 2 && stats.deadletter_outbound_queue_depth == 1)
      break;
    COAKKA_LANE_CHECK(Clock::now() < until);
    std::this_thread::sleep_for(1ms);
  }
  std::printf("terminal-output held prefix=%d capacity=%d queued=1 outcomes=2\n",
              prefix.bytes, prefix.capacity);

  if (close_reader) {
    const auto fd = source.handles.deadletter_read_fd;
#if defined(_WIN32)
    COAKKA_LANE_CHECK(_close(fd) == 0);
#else
    COAKKA_LANE_CHECK(close(fd) == 0);
#endif
    source.handles.deadletter_read_fd = -1;
    const auto closed_by = Clock::now() + 3s;
    while (source.stats().deadletter_outbound_queue_depth != 0u) {
      COAKKA_LANE_CHECK(Clock::now() < closed_by);
      std::this_thread::sleep_for(1ms);
    }
    COAKKA_LANE_CHECK(source.stats().runtime_state == COAKKA_V2_STATE_STARTED);
  } else if (drain) {
    const std::unique_ptr<coakka_v2_frame_reader_t, decltype(&coakka_v2_frame_reader_destroy)>
        reader(coakka_v2_frame_reader_create(source.handles.deadletter_read_fd, 2u * body_size),
               coakka_v2_frame_reader_destroy);
    COAKKA_LANE_CHECK(reader != nullptr);
    require_deadletter(reader.get(), "blocked-terminal", COAKKA_V2_DEADLETTER_REASON_RUNTIME_STOPPED, 1);
    require_deadletter(reader.get(), "queued-terminal", COAKKA_V2_DEADLETTER_REASON_RUNTIME_STOPPED, 1);
    uint8_t *frame = nullptr;
    size_t length = 0;
    COAKKA_LANE_CHECK(coakka_v2_frame_read_wait(reader.get(), 50, &frame, &length) ==
                          COAKKA_V2_ERR_WOULD_BLOCK &&
                      frame == nullptr && length == 0);
  }

  source.stop();
  if (!drain && !close_reader) {
    const std::unique_ptr<coakka_v2_frame_reader_t, decltype(&coakka_v2_frame_reader_destroy)>
        reader(coakka_v2_frame_reader_create(source.handles.deadletter_read_fd, 2u * body_size),
               coakka_v2_frame_reader_destroy);
    uint8_t *frame = nullptr;
    size_t length = 0;
    COAKKA_LANE_CHECK(reader &&
                      coakka_v2_frame_read_wait(reader.get(), wait_ms, &frame, &length) ==
                          COAKKA_V2_ERR_IO &&
                      frame == nullptr && length == 0);
  }
  receiver.stop();
  require_empty_after_stop(source, order);
  require_empty_after_stop(receiver, order);
  const auto stats = source.stats();
  COAKKA_LANE_CHECK(stats.deadletter_count == 2 && stats.transport_submit_attempt_count == 2 &&
                    stats.remote_failover_attempt_count == 0 && stats.remote_response_forwarded_count == 0 &&
                    stats.remote_reply_timeout_count == 0);
  std::printf("PASS %s lane=%s two outcomes, zero replay and joined cleanup\n",
              order, separate ? "separate" : "combined");
}
