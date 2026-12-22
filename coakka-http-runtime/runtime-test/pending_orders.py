"""N02 and E03. The installed service is the only source of admission facts."""

import asyncio
from contextlib import AsyncExitStack

from lifecycle_http3_peer import h3_peer
from lifecycle_interactions_wire import require
from transition_peer import endpoint, send, verify


async def barrier(peer, stream=None):
    # Only before the triggering return. The receipt below proves capture.
    # A PING acknowledgement alone says nothing about application dispatch.
    if hasattr(peer, "frames"):
        peer.barrier_ack = None
        peer.http.ping(b"capture!")
        await peer.flush()
        await peer.until(lambda: peer.barrier_ack == b"capture!")
    else:
        if stream is not None:
            # QUIC may send and acknowledge a PING before a paced STREAM
            # frame even leaves the peer. Pin the queued prefix now and wait
            # for its contiguous ACK. Only Core can attest route capture.
            sender = peer._quic._streams[stream].sender
            end = sender._buffer_stop
            require(end > 0, "No stream bytes queued")
            await peer.until(lambda: sender._buffer_start >= end)
            print("ACKED", stream, end, flush=True)
        await asyncio.wait_for(peer.ping(), 3)


async def complete(host, peer, binding, path=b"/form"):
    stream = await send(peer, path, b"c" * 257)
    head = await host.request(binding, b"c" * 257, True)
    await host.reply(head, b"C")
    await verify(peer, stream, b"C")
    return head


async def reset(peer, stream, fin):
    if fin and not hasattr(peer, "frames"):
        peer._quic.stop_stream(stream, 0x10C)
        peer.transmit()
    else:
        await peer.reset(stream)


async def stop_with_borrow(host, row, a, cancel, data):
    # Destroy may abandon queued observations. Consume those before checking
    # that an actual caller lease prevents destruction.
    # A queued stream final still owns its slot before take. Every order
    # here retains either that final or a caller lease at the first stop.
    require(host.held or row["event"] == "queued", "No outstanding owner")
    await host.command("stop", "STOP 1")
    host.finish_mode = 2
    if row["event"] == "queued":
        await host.take("CANCEL", a)
    if a.token not in host.terminals:
        await host.take("TERM", a)
    if host.held:
        await host.command("retain", "RETAINED")
    if row["event"] == "borrowed":
        await host.release(cancel)
    if data:
        await host.release(data)
    if a.index in host.held:
        await host.release(a)
    await host.command("stop", "STOP 0")


async def serve_competing_uploads(host, previous, expected):
    # HEAD and DATA live on independent queues. C may start before B's END
    # is taken. Check order within each exchange and reply on its own END.
    active = {}
    while expected or active:
        event = await host.take(("HEAD", "DATA", "END"))
        if event.kind == "HEAD":
            require(event.delivery == 2 and event.binding in expected, str(event))
            event.check(b"")
            if event.binding == 1:
                require(event.slot == previous.slot and event.generation > previous.generation,
                        "B did not reuse A's slot")
            active[event.token] = (event, expected.pop(event.binding), 0)
            continue
        require(event.token in active, str(event))
        head, target, offset = active[event.token]
        client, stream, body = target
        if event.kind == "DATA":
            require(0 < event.size <= len(body) - offset, str(event))
            event.check(body[offset:offset + event.size])
            active[event.token] = (head, target, offset + event.size)
            continue
        require(offset == len(body), "Short upload")
        del active[event.token]
        await host.reply(head, body)
        await verify(client, stream, body)


async def pending(args, protocol, row):
    case = row["case"]
    keep = row.get("end") == "reset-B-return-A-last" and row["begin"] == "after-publication"
    profile = "retained-terminal" if keep else "pending"
    if row.get("competing") == "same-connection":
        profile = "siblings"
    async with endpoint(args, protocol, profile) as host, AsyncExitStack() as stack:
        connection = host.connect(protocol)
        peer = await stack.enter_async_context(connection)
        # Independent no-pressure control, on the same route and service.
        control = await complete(host, peer, 1)
        await host.settle()
        if keep:
            # A borrowed observation occupies one terminal queue entry. Two
            # entries require two exchange slots. Keep a GET active so B can
            # only reuse A's slot and both observations still fit.
            # Separate transport credit from the exchange-slot constraint.
            anchor_peer = await stack.enter_async_context(host.connect(protocol))
            anchor_stream = await anchor_peer.request(b"/next")
            anchor = await host.request(4)
        a_stream = await send(peer, b"/seed", b"a" * 128, size=512, partial=True)
        # A held DATA view alone must reject a colliding generation. Keep the
        # request itself when that view is held, or when CANCELLED is returned
        # before stop, so B parks at exchange capacity until the stop boundary.
        hold_request = case == "pending-stop" and (
            row["payload"] == "held" or row["event"] == "returned"
        )
        a = await host.take("HEAD", hold=hold_request)
        require(a.binding == 2 and a.delivery == 2, str(a))
        data = await host.payload(a, b"a" * 128, end=False, retain=row.get("payload") == "held")
        await peer.reset(a_stream)
        cancel = None
        if row.get("event") != "queued":
            # After publication only the independent exchange observation can
            # still be held. A stream return is needed for B to be admitted.
            cancel = await host.take("CANCEL", a, hold=True, retain_terminal=keep)
            if keep:
                if a.token not in host.terminals:
                    await host.take("TERM", a, hold=True)
                terminal = next(event for event in host.held.values() if event.kind == "TERM")
        else:
            await barrier(peer)

        fin = row.get("body") == "queued-data-fin"
        # Arm the peer transport budget once, before submitting the head.
        # The Core handler clock belongs to a later admission.
        loop = asyncio.get_running_loop()
        cutoff = loop.time() + 1.0
        if fin:
            b = await send(peer, b"/form", b"bbb")
        else:
            b = await peer.request(b"/form", b"POST", 3)
        await barrier(peer, b)
        waiting = row.get("timing") == "waiting"
        action = {"remove": 2, "replace": 1, "refuse": 3}.get(row.get("update"), 1)
        # A successful rebind is itself a publication. Core retains one cut
        # while B still uses it. In the after-admit arm, use B's actual HEAD
        # as the witness and reserve that first publication for the action.
        after_admit = case == "pending-route-change" and not waiting
        if not after_admit:
            await host.command(f"change {action if waiting and action != 3 else 1} 1", "CHANGE 1")
        if keep or hold_request:
            await host.command("active 1", "ACTIVE")
        else:
            await host.command("idle", "IDLE")
        if waiting and action == 3:
            outcome = await host.command("change 3 2")
            require(outcome.startswith("CHANGE "), outcome)
        if cancel and a.token in host.terminals:
            await host.command("take 0", "EMPTY")
        require(not peer.responses[b].reset and not peer.responses[b].ended, "B retired before trigger")
        if case == "pending-stop":
            if row["event"] == "returned":
                await host.release(cancel)
            await stop_with_borrow(host, row, a, cancel, data)
            return

        async def release():
            await host.release(cancel)

        async def admitted():
            head = await host.take("HEAD")
            require(head.slot == a.slot and head.generation > a.generation, "B did not reuse A's slot")
            require(head.binding == 1 and head.delivery == 2 and
                    head.route_generation == control.route_generation and head.revision == control.revision,
                    f"B lost original capture {head}")
            return head

        async def finish(head):
            await peer.send_data(b, b"bbb", end_stream=True)
            await host.payload(head, b"bbb")
            await host.reply(head, b"B")
            await verify(peer, b, b"B")

        if case == "pending-reset":
            if row["when"] == "before-return":
                await reset(peer, b, fin)
                await barrier(peer)
                await release()
            else:
                await asyncio.gather(reset(peer, b, fin), release())
        elif case == "pending-disconnect":
            await stack.aclose()
            if row["return-A"] == "before-reconnect":
                await release()
            peer = await stack.enter_async_context(host.connect(protocol))
            if row["return-A"] == "after-reconnect":
                await release()
        elif case == "pending-deadline":
            position = row["return-A"]
            require(loop.time() < cutoff, "Setup exhausted the peer deadline")
            print("TIMER peer", position, "handler_ms", host.handler_timeout, flush=True)
            if position == "before":
                await release()
                head = await admitted()
                await asyncio.wait_for(finish(head), max(0, cutoff - loop.time()))
            else:
                due = loop.create_future()
                timer = loop.call_at(cutoff, due.set_result, None)
                try:
                    await due
                finally:
                    timer.cancel()
                require(loop.time() >= cutoff - 0.001, "Early timer")
                if position == "at":
                    # Both operations start on this turn, with no peer wake
                    # after capacity is returned.
                    await asyncio.gather(peer.reset(b), release())
                else:
                    await peer.reset(b)
                    await barrier(peer)
                    await release()
        elif case == "pending-drain":
            after = row["begin"] == "after-publication"
            drop = row["end"] != "normal"
            if after:
                await release()
                head = await admitted()
            await host.command("begin", "DRAIN")
            host.finish_mode = 1
            if drop:
                await peer.reset(b)
                if after:
                    await host.take("CANCEL", head)
                    if head.token not in host.terminals:
                        await host.take("TERM", head)
                    await host.release(terminal)
                    await host.reply(anchor, b"G")
                    await verify(anchor_peer, anchor_stream, b"G")
            if not after:
                await release()
                if not drop:
                    await peer.until(lambda: peer.responses[b].reset or getattr(peer, "goaway", None) is not None)
            elif not drop:
                await finish(head)
            await host.settle()
            return
        elif case == "pending-route-change":
            await release()
            head = await admitted()
            if after_admit:
                expected = None if action == 3 else "CHANGE 1"
                outcome = await host.command(f"change {action} 1", expected)
                require(outcome.startswith("CHANGE "), outcome)
            elif action == 1:
                # Preserve the original two-update trace as a refusal control.
                await host.command("change 4 2", "REJECTED")
            await finish(head)
            if action == 2:
                missing = await send(peer, b"/form", b"ccc")
                await verify(peer, missing, status=404)
                fresh = await complete(host, peer, 2, b"/seed")
                require(fresh.route_generation > head.route_generation, "Route removal was not visible")
                return
            if after_admit and action == 3:
                fresh = await complete(host, peer, 1)
                require(fresh.revision == head.revision, "Refused rebind changed the binding")
            else:
                fresh = await complete(host, peer, 11)
                require(fresh.revision > head.revision, "New binding was not used")
            require(fresh.route_generation == head.route_generation, "Unexpected route generation")
            return
        elif case == "pending-fairness":
            competitor = peer if row["competing"] == "same-connection" else await stack.enter_async_context(
                host.connect(protocol))
            await peer.send_data(b, b"bbb", end_stream=True)
            c = await send(competitor, b"/form", b"ccc")
            await barrier(competitor, c)
            await release()
            await serve_competing_uploads(host, a, {1: (peer, b, b"bbb"), 11: (competitor, c, b"ccc")})
            return
        else:
            raise ValueError(case)
        await host.reply(a, result="STALE")
        # Returning A can admit B before its reset wins checkout, regardless
        # of the protocol or how much of B arrived. The before-return barrier
        # deliberately excludes that ordering.
        concurrent_reset = case == "pending-reset" and row["when"] == "with-return"
        if concurrent_reset:
            host.unchecked_reset_after = a.token
        c = await complete(host, peer, 11)
        if concurrent_reset:
            # A late terminal can also arrive during C's final observation.
            # Correlate it with the complete interval, including both ends.
            await host.settle()
            host.unchecked_reset_after = None
            require(c.slot == a.slot and c.generation > a.generation, str(c))
            terminal = host.unchecked_reset_terminal
            if terminal is not None:
                slot, generation = terminal
                require(slot == a.slot and a.generation < generation < c.generation,
                        f"Unmatched terminal {terminal} outside {a.token}..{c.token}")


async def dual_pressure(args, protocol, row):
    async with endpoint(args, protocol, "dual") as host:
        connection = host.connect(protocol) if protocol == "h2" else h3_peer(host.port, args.ca, 1024)
        async with connection as peer:
            a = await send(peer, b"/seed", b"a" * 128, partial=True, size=256)
            upload = await host.take("HEAD")
            require(upload.binding == 2 and upload.delivery == 2, str(upload))
            lease = await host.payload(upload, b"a" * 128, end=False, retain=True)
            # Admit B before exhausting the input lane. An unread DATA item
            # can stop the connection parser before it sees a later HEAD.
            b = await send(peer, b"/next")
            if protocol == "h3":
                peer.held_stream = b
            writer = await host.request(4)
            body = b"w" * 24576
            await host.reply(writer, body)
            output = peer.responses[b]
            await peer.until(lambda: len(output.body) > 0)
            require(not output.ended and len(output.body) <= 1024, "Writer was not blocked")
            await peer.send_data(a, b"b" * 128, end_stream=True)
            # A buffered reply can retire the exchange before the last
            # wire byte. That observation returns no inbound DATA credit.
            if await host.take("TERM", writer, timeout=0):
                await host.command("take 0", "EMPTY")

            async def inbound():
                await host.release(lease)
                await host.payload(upload, b"b" * 128)
                await host.reply(upload, b"I")
                await verify(peer, a, b"I")

            async def outbound():
                if protocol == "h3":
                    await peer.resume(b)
                await verify(peer, b, body)

            restore = row["restore"]
            if restore.startswith("inbound"):
                await inbound()
                require(not output.ended, "Input released the writer")
                if restore == "inbound-only":
                    await reset(peer, b, True)
                else:
                    await outbound()
            else:
                await outbound()
                if restore == "output-only":
                    await peer.reset(a)
                    await host.release(lease)
                    await host.take("CANCEL", upload)
                else:
                    await inbound()
