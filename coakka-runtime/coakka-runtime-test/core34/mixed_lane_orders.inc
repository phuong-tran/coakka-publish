void require_forwarded_reply(coakka_v2_frame_reader_t *reader, const char *id) {
  uint8_t *frame = nullptr;
  size_t length = 0;
  COAKKA_LANE_CHECK(coakka_v2_frame_read_wait(reader, wait_ms, &frame, &length) == COAKKA_V2_OK);
  coakka_v2_message_value_owner_t *owner = nullptr;
  coakka_v2_message_value_t reply{};
  reply.struct_size = sizeof(reply);
  COAKKA_LANE_CHECK(coakka_v2_client_decode_message_value(frame, length, &owner, &reply) == COAKKA_V2_OK);
  const uint8_t expected[]{0xff, 0x00, 0x7f};
  COAKKA_LANE_CHECK(reply.address.correlation_id.size == std::strlen(id) &&
                    std::memcmp(reply.address.correlation_id.data, id, std::strlen(id)) == 0 &&
                    reply.payload.size == sizeof(expected) &&
                    std::memcmp(reply.payload.data, expected, sizeof(expected)) == 0);
  coakka_v2_message_value_release(owner);
  coakka_v2_frame_release(frame);
}

void exercise_mixed_lanes(bool separate, bool stopping, uint32_t mode) {
  const auto port = reserve_port();
  Host middle(true, separate, port, 0, mode);
  const auto peer_port = reserve_port();
  Host peer(true, true, peer_port, 0, mode, ReceiverIo::off, false, "svc.peer");
  const coakka_v2_endpoint_t local{"127.0.0.1", port, 1, COAKKA_V2_ENDPOINT_FLAG_LOCAL};
  const coakka_v2_endpoint_t remote{"127.0.0.1", peer_port, 1, 0};
  const coakka_v2_route_t routes[]{
      {"svc.framed", COAKKA_V2_ROUTE_STRATEGY_SINGLE_OWNER, nullptr, 0, &local, 1},
      {"svc.peer", COAKKA_V2_ROUTE_STRATEGY_SINGLE_OWNER, nullptr, 0, &remote, 1},
  };
  const coakka_v2_control_snapshot_t snapshot{2, routes, 2};
  COAKKA_LANE_CHECK(coakka_v2_runtime_apply_control_snapshot(middle.runtime, &snapshot) == COAKKA_V2_OK);

  Host source(false, false, port, 0, mode);
  auto *incoming = begin(source, "incoming-request", body_size, 10000);
  const auto prefix = await_unread_prefix(middle.request_fd);
  COAKKA_LANE_CHECK(prefix.bytes > 0 && static_cast<size_t>(prefix.bytes) < body_size);
  submit_raw_request(middle, "outgoing-reply", "svc.peer");
  reply_to_frame(peer, "outgoing-reply", body_size);
  submit_raw_request(middle, "outgoing-refusal", "svc.missing");

  // Deadletters have their own fd in both layouts. The accepted handle block
  // determines whether an inbound request and a response share one pipe.
  const std::unique_ptr<coakka_v2_frame_reader_t, decltype(&coakka_v2_frame_reader_destroy)>
      deadletters(coakka_v2_frame_reader_create(middle.handles.deadletter_read_fd, 2u * body_size),
                  coakka_v2_frame_reader_destroy);
  COAKKA_LANE_CHECK(deadletters != nullptr);
  require_deadletter(deadletters.get(), "outgoing-refusal", COAKKA_V2_DEADLETTER_REASON_ROUTE_MISS, 0);

  if (separate) {
    COAKKA_LANE_CHECK(middle.request_fd != middle.handles.response_read_fd);
    const std::unique_ptr<coakka_v2_frame_reader_t, decltype(&coakka_v2_frame_reader_destroy)>
        responses(coakka_v2_frame_reader_create(middle.handles.response_read_fd, 2u * body_size),
                  coakka_v2_frame_reader_destroy);
    COAKKA_LANE_CHECK(responses != nullptr);
    require_forwarded_reply(responses.get(), "outgoing-reply");
  } else {
    COAKKA_LANE_CHECK(middle.request_fd == middle.handles.response_read_fd);
    const auto ready_by = Clock::now() + 3s;
    for (;;) {
      const auto stats = middle.stats();
      if (stats.remote_response_forwarded_count == 1 && stats.response_outbound_queue_depth == 1)
        break;
      COAKKA_LANE_CHECK(Clock::now() < ready_by);
      std::this_thread::sleep_for(1ms);
    }
  }

  COAKKA_LANE_CHECK(middle.stats().deadletter_count == 1);
  if (stopping) {
    middle.stop();
    expect_retired_partial_frame(middle);
    await_terminal(incoming, "incoming-request", false, false, true, body_size,
                   {COAKKA_V2_DEADLETTER_REASON_RUNTIME_STOPPED, 1, false, true});
  } else {
    reply_to_frame(middle, "incoming-request", body_size);
    if (!separate)
      require_forwarded_reply(middle.reader, "outgoing-reply");
    await_terminal(incoming, "incoming-request", true, false);
    expect_empty_request_lane(middle);
    middle.stop();
  }
  coakka_v2_ask_ticket_destroy(incoming);
  source.stop();
  peer.stop();
  require_empty_after_stop(middle, "mixed lane stop");
  const auto stats = middle.stats();
  const auto sent = source.stats();
  // Stop accounts the inbound refusal at the receiver as well as at its
  // remote caller. Only the local route miss enters middle's deadletter pipe.
  const auto expected_deadletters = stopping ? 2u : 1u;
  COAKKA_LANE_CHECK(stats.remote_response_forwarded_count == 1 &&
                    stats.deadletter_count == expected_deadletters &&
                    stats.transport_submit_attempt_count == 1 && stats.remote_failover_attempt_count == 0);
  COAKKA_LANE_CHECK(sent.transport_submit_attempt_count == 1 && sent.remote_failover_attempt_count == 0 &&
                    sent.remote_reply_timeout_count == 0 && sent.deadletter_count == (stopping ? 1u : 0u));
  std::printf("PASS mixed lanes separate=%d stopping=%d prefix=%d deadletters=%llu\n",
              separate, stopping, prefix.bytes, static_cast<unsigned long long>(stats.deadletter_count));
}
