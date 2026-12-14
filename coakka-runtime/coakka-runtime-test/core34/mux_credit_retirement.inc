void exercise_mux_credit_retirement() {
  const auto port = reserve_port();
  Host server(true, true, port);
  Host client(false, false, port);
  constexpr size_t payload = 1024;
  constexpr unsigned batch_width = 8;
  constexpr uint32_t short_budget = 1500;
  constexpr uint32_t live_budget = 12000;
  const auto read = [&](const char *id, size_t &frame_size) {
    uint8_t *frame = nullptr;
    COAKKA_LANE_CHECK(coakka_v2_frame_read_wait(server.reader, wait_ms, &frame, &frame_size) == COAKKA_V2_OK);
    check_request(frame, frame_size, id, payload);
    return frame;
  };
  const auto expire_batch = [&](unsigned first, unsigned count) {
    std::array<coakka_v2_ask_ticket_t *, batch_width> tickets{};
    std::array<std::string, batch_width> ids;
    COAKKA_LANE_CHECK(count <= tickets.size());
    for (unsigned i = 0; i < count; ++i) {
      ids[i] = "mux-expiry-" + std::to_string(first + i);
      tickets[i] = begin(client, ids[i].c_str(), payload, short_budget);
      size_t frame_size = 0;
      coakka_v2_frame_release(read(ids[i].c_str(), frame_size));
    }
    COAKKA_LANE_CHECK(client.stats().transport_probe_connect_success_count == 1);
    for (unsigned i = 0; i < count; ++i) {
      await_terminal(tickets[i], ids[i].c_str(), false, true, false, payload);
      coakka_v2_ask_ticket_destroy(tickets[i]);
    }
  };

  // Use the public runtime's eight-call dispatch width. The socket's
  // late-ID bound counts fully written timeouts across successive batches.
  auto *early_live = begin(client, "mux-first-sibling", payload, live_budget);
  size_t first_size = 0;
  auto *first_frame = read("mux-first-sibling", first_size);
  expire_batch(0, batch_width - 1);
  reply_with_frame(server, first_frame, first_size);
  await_terminal(early_live, "mux-first-sibling", true, false);
  coakka_v2_ask_ticket_destroy(early_live);

  expire_batch(batch_width - 1, batch_width);
  auto *live = begin(client, "mux-survivor", payload, live_budget);
  size_t held_size = 0;
  auto *held = read("mux-survivor", held_size);
  expire_batch(2 * batch_width - 1, 1);
  COAKKA_LANE_CHECK(client.stats().remote_reply_timeout_count == 16);

  // The old connection serves its live request before its owner retires.
  reply_with_frame(server, held, held_size);
  await_terminal(live, "mux-survivor", true, false);
  coakka_v2_ask_ticket_destroy(live);
  auto *fresh = begin(client, "mux-after-retirement", payload, live_budget);
  reply_to_frame(server, "mux-after-retirement", payload);
  await_terminal(fresh, "mux-after-retirement", true, false);
  coakka_v2_ask_ticket_destroy(fresh);
  expect_empty_request_lane(server);
  client.stop();
  server.stop();
  require_empty_after_stop(client, "mux sender stop");
  require_empty_after_stop(server, "mux receiver stop");
  const auto sent = client.stats();
  COAKKA_LANE_CHECK(sent.remote_reply_timeout_count == 16 && sent.deadletter_count == 16 &&
                    sent.remote_response_forwarded_count == 3 &&
                    sent.transport_probe_connect_success_count == 2 &&
                    sent.transport_submit_attempt_count == 19 &&
                    sent.remote_failover_attempt_count == 0 && sent.remote_outbound_queue_depth == 0);
  std::puts("PASS 16 retired IDs across batches, reusable credit, both siblings and one replacement connection");
}
