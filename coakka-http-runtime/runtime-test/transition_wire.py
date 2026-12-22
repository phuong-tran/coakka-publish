"""Run one named group or one row of the installed native transition matrix."""

import argparse
import asyncio
import csv
from contextlib import AsyncExitStack
from pathlib import Path

from lifecycle_interactions_wire import require
from transition_peer import endpoint, receive, send, verify


async def boundary(args, protocol, row):
    close = row["disposition"] == "close"
    tls = row["transport"] == "tls"
    suffix = {
        "absent": b"\r\n",
        "zero": b"Content-Length: 0\r\n\r\n",
        "fixed": b"Content-Length: 3\r\n\r\naaa",
        "chunked": b"Transfer-Encoding: chunked\r\n\r\n1\r\na\r\n2\r\naa\r\n0\r\n\r\n",
    }[row["body"]]
    first = b"POST /body HTTP/1.1\r\nHost: localhost\r\n"
    if close:
        first += b"Connection: close\r\n"
    first += suffix
    second = b"GET /next HTTP/1.1\r\nHost: localhost\r\n\r\n"
    pair = first + second
    cut = {"coalesced": len(pair), "split-before": len(first) - 1, "split-after": len(first) + 1}
    n = cut[row["boundary"]]
    body = b"aaa" if row["body"] in ("fixed", "chunked") else b""
    async with endpoint(args, protocol, "boundary", tls) as host:
        # The parser probe owns exact read cuts. On the live async listener
        # a complete second request before A's reply is refused as a pipeline.
        async with host.connect(protocol) as peer:
            await peer.write(pair[:n])
            if n < len(pair):
                await peer.write(pair[n:])
            # Cancellation may retire the queued head before the reader
            # wins it. Require exactly one terminal, including in that race.
            # Poll once for a racing HEAD. Readiness can outlive a cancelled
            # queue entry. EOF is the barrier, never an empty reader turn.
            a = await host.read_event(timeout=0)
            require(await peer.reader.read(1) == b"", "Unexpected pipeline response")
            if a is None:
                a = await host.read_event()
            if a.kind == "HEAD":
                require(a.binding == 5 and a.delivery == 1, str(a))
                a.check(body)
                await host.release(a)
                terminal = await host.read_event()
            else:
                terminal = a
            require(terminal.kind == "TERM" and terminal.token == a.token, str(terminal))
            await host.release(terminal)
            await host.reply(a, b"A", result="STALE")
            await host.settle()

        # Withhold B until A is complete. Only a continued connection may
        # deliver B, and a requested close must still send all of A.
        async with host.connect(protocol) as peer:
            await peer.write(first[:n])
            if n < len(first):
                await peer.write(first[n:])
            await host.reply(await host.request(5, body), b"A")
            await verify(peer, None, b"A")
            if close:
                require(await peer.reader.read(1) == b"", "Bytes after requested close")
            else:
                await peer.write(second)
                await host.reply(await host.request(4), b"B")
                await verify(peer, None, b"B")


async def shapes(args, protocol, row):
    async with endpoint(args, protocol, "shapes") as host, host.connect(protocol) as peer:
        for name, shape in zip("AB", row["paths"].split("-")):
            streamed = shape == "stream"
            path, binding = (b"/form", 1) if streamed else (b"/buffer", 3)
            body = b"a" * 128 if name == "A" else (b"b" * 257 if row["B"] == "nonempty" else b"")
            outcome = row["A"] if name == "A" else "completed"
            if outcome in ("refused", "cancelled"):
                # Use the selected route for both A variants. An unrelated
                # route miss would leave buffered and streamed A identical.
                length = len(body) if outcome == "refused" else 512
                stream = await send(peer, path, body, partial=True, size=length)
                if streamed:
                    head = await host.take("HEAD")
                    require(head.binding == binding and head.delivery == 2, str(head))
                    await host.payload(head, body, end=False)
                if outcome == "refused":
                    peer.http.send_headers(stream, [(b"x-final", b"done")], end_stream=True)
                    if protocol == "h2":
                        await peer.flush()
                    else:
                        peer.transmit()
                    refusal = await receive(peer, stream)
                    require(refusal.reset and not refusal.ended, "Expected trailer refusal")
                else:
                    await peer.reset(stream)
                if streamed:
                    await host.take("CANCEL", head)
                    await host.reply(head, result="STALE")
            else:
                stream = await send(peer, path, body)
                head = await host.request(binding, body, streamed)
                reply = name.encode() * 3
                await host.reply(head, reply)
                await verify(peer, stream, reply)
            await host.settle()


async def metadata(args, protocol, row):
    first = 404 if row["A"] == "core-404" else int(row["A"])
    sequence = (first, 200) if row["order"] == "A-first" else (200, first)
    async with endpoint(args, protocol, "metadata") as host, AsyncExitStack() as stack:
        peer = await stack.enter_async_context(host.connect(protocol))
        for index, status in enumerate(sequence):
            body = b"GGG" if status == 200 else b""
            stream = await send(peer, b"/missing" if status == 404 else b"/next")
            if status != 404:
                await host.reply(await host.request(4), body, status)
            response = await verify(peer, stream, body, status)
            if not index and status == 404 and protocol == "h1":
                if response.headers.get(b"connection", b"").lower() == b"close":
                    require(not await peer.reader.read(1), "Expected H1 close")
                    print("RECONNECT after H1 404")
                    peer = await stack.enter_async_context(host.connect(protocol))


async def coding(args, protocol, row):
    async with endpoint(args, protocol, "coding") as host, host.connect(protocol, 1024) as peer:
        encodings = [b"gzip", b"identity"]
        if row.get("first") == "identity":
            encodings.reverse()
        waiting = []
        for i, encoding in enumerate(encodings):
            stream = await send(peer, (b"/next", b"/other")[i], coding=encoding)
            head = await host.request((4, 6)[i])
            body = bytes([97+i]) * 768
            if "parallel" in row:
                waiting.append((stream, head, body, encoding))
            else:
                await host.reply(head, body)
                await verify(peer, stream, body, coding=encoding)
        if row.get("parallel") == "cancel-encoded":
            stream, head, _, _ = waiting.pop(0)
            if protocol == "h3":
                peer.held_stream = stream
            await host.command(f"pattern {head.index} 200 24576 0", "SENT")
            partial = peer.responses[stream]
            await peer.until(lambda: len(partial.body) >= 10 or partial.reset or partial.ended)
            require(not partial.ended and not partial.reset and
                    partial.headers.get(b"content-encoding") == b"gzip" and
                    partial.body.startswith(bytes([31, 139])), "No partial encoded body")
            if protocol == "h3":
                peer._quic.stop_stream(stream, 0x10C)
                peer.transmit()
            else:
                await peer.reset(stream)
            await host.take("TERM", head)
            await host.reply(head, result="STALE")
        for stream, head, body, encoding in reversed(waiting):
            await host.reply(head, body)
            await verify(peer, stream, body, coding=encoding)


async def limits(args, protocol, row):
    async with endpoint(args, protocol, row["smaller"]) as host, AsyncExitStack() as stack:
        peer = await stack.enter_async_context(host.connect(protocol))
        delta = {"below": -1, "equal": 0, "above": 1}[row["size"]]
        request = host.request_limit + delta if row["vary"] == "request" else 768
        reply = host.reply_limit + delta if row["vary"] == "reply" else 768
        encoding = b"gzip" if row["coding"] == "gzip-eligible" else b"identity"
        data = b"q" * request
        print("LIMITS", host.request_limit, host.reply_limit, request, reply, encoding)
        stream = await send(peer, b"/buffer", data, encoding)
        if request > host.request_limit:
            result = await receive(peer, stream)
            require(result.reset or (result.ended and result.status == b"413"), str(result))
            await host.settle()
            if protocol == "h1" and result.headers.get(b"connection", b"").lower() == b"close":
                peer = await stack.enter_async_context(host.connect(protocol))
        else:
            head = await host.request(3, data)
            body = b"x" * reply
            if reply > host.reply_limit:
                await host.reply(head, body, result="LIMIT")
                body = body[:-1]
            await host.reply(head, body)
            await verify(peer, stream, body, coding=encoding)
        follow = await send(peer, b"/buffer", b"z")
        await host.reply(await host.request(3, b"z"), b"Z")
        await verify(peer, follow, b"Z")


async def mixed(args, protocol, row):
    source = protocol.split("-")[1]
    async with endpoint(args, "multi", "mixed") as host, AsyncExitStack() as stack:
        peers = {}
        for name in ("h1", "h2", "h3"):
            peers[name] = await stack.enter_async_context(host.connect(name))
        order = [source] + [name for name in peers if name != source]
        streams = {}
        for name in order:
            body = name[-1:].encode() * 31
            streams[name] = await send(peers[name], b"/buffer", body)
            if name == source:
                held = await host.request(3, body)
        # V1 reserves a share for each protocol. Leave the two siblings
        # waiting for replies while the source retires and refills its share.
        waiting = {}
        while len(waiting) < 2:
            head = await host.take("HEAD")
            name = "h" + chr(head.byte)
            require(name in order[1:] and name not in waiting, str(head))
            require(head.binding == 3 and head.delivery == 1, str(head))
            head.check(bytes([head.byte]) * 31)
            waiting[name] = head
        await host.command("active 3", "ACTIVE")
        await host.command("take 0", "EMPTY")
        await host.reply(held, b"S")
        await verify(peers[source], streams[source], b"S")
        await host.take("TERM", held)
        await host.command("active 2", "ACTIVE")
        refill = await send(peers[source], b"/buffer", b"Z" * 33)
        replacement = await host.request(3, b"Z" * 33)
        require(replacement.token != held.token, "Duplicate source token")
        await host.command("active 3", "ACTIVE")
        await host.reply(replacement, b"Z")
        await verify(peers[source], refill, b"Z")
        for name, head in waiting.items():
            await host.reply(head, bytes([head.byte]))
            await verify(peers[name], streams[name], bytes([head.byte]))
        await host.settle()
        for peer in peers.values():
            stream = await send(peer, b"/next")
            await host.reply(await host.request(4), b"R")
            await verify(peer, stream, b"R")


async def main():
    from pending_orders import pending, dual_pressure
    cases = {"E03": dual_pressure, "E04": boundary, "E05": shapes, "E07": metadata,
             "E08": coding, "E09": limits, "E15": mixed, "N02": pending}
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("consumer", "certificate", "key", "ca"):
        parser.add_argument(name, type=Path)
    parser.add_argument("group", choices=cases)
    parser.add_argument("--only", help="Exact order from the inventory")
    parser.add_argument("--scope")
    args = parser.parse_args()
    count = 0
    with Path(__file__).with_name("transition_orders.csv").open(newline="") as source:
        for item in csv.DictReader(source):
            if item["group"] != args.group or (args.scope and item["scope"] != args.scope):
                continue
            if args.only and item["order"] != args.only:
                continue
            if item["case"].endswith(".event-retirement"):
                continue  # Separate SSE writer in response_policy_wire.py.
            row = dict(field.split("=", 1) for field in item["order"].split(", "))
            row["case"] = item["case"].split(".")[-1]
            print("BEGIN", item, flush=True)
            await asyncio.wait_for(cases[args.group](args, item["scope"], row), 30)
            count += 1
            print("COMPLETED", item, flush=True)
    require(count > 0, "Empty selection")


if __name__ == "__main__":
    asyncio.run(main())
