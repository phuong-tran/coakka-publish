"""Private peer and lease accounting for installed ABI 10 transition tests."""

import asyncio
import gzip
import json
import os
import ssl
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path

from lifecycle_http3_peer import h3_peer
from lifecycle_interactions_wire import Response, h2_peer, require


@dataclass(frozen=True)
class Event:
    kind: str
    index: int
    slot: int
    generation: int
    binding: int
    route_generation: int
    revision: int
    delivery: int
    size: int
    byte: int

    @property
    def token(self):
        return self.slot, self.generation

    def check(self, data):
        require(self.size == len(data) and self.byte == (data[0] if data else 0), str(self))


class Host:
    def __init__(self, process, ca, tls):
        self.process = process
        self.ca = ca
        self.tls = tls
        self.heads = set()
        self.terminals = set()
        self.streams = set()
        self.finals = set()
        self.held = {}
        self.finish_mode = 0
        self.unchecked_reset_after = None
        self.unchecked_reset_terminal = None

    async def command(self, line="", expected=None):
        if line:
            self.process.stdin.write((line + "\n").encode())
            await self.process.stdin.drain()
        result = (await asyncio.wait_for(self.process.stdout.readline(), 8)).decode().strip()
        require(result and (expected is None or result == expected), f"{line} -> {result!r}, expected {expected}")
        print("HOST", line, result, flush=True)
        return result

    async def read_event(self, timeout=5000, allow_empty=False):
        name, *values = (await self.command(f"take {timeout}")).split()
        if name == "EMPTY" and (timeout == 0 or allow_empty):
            return None
        require(len(values) == 9, f"Expected event, received {name}")
        event = Event(name, *map(int, values))
        require(event.index not in self.held, str(event))
        self.held[event.index] = event
        return event

    async def take(self, kind, head=None, hold=False, retain_terminal=False, timeout=5000):
        loop = asyncio.get_running_loop()
        reset_after = self.unchecked_reset_after
        deadline = loop.time() + timeout / 1000 if reset_after and timeout else None
        while True:
            if deadline is None:
                event = await self.read_event(timeout)
                if event is None:
                    return None
            else:
                remaining = int((deadline - loop.time()) * 1000)
                require(remaining > 0, f"Timed out waiting for {kind} after pending reset")
                event = await self.read_event(remaining, allow_empty=True)
                if event is None:
                    # Core may spend a take returning an internal lease.
                    await asyncio.sleep(0.001)
                    continue
            name, token = event.kind, event.token
            if name == "TERM" and token not in self.heads and reset_after:
                # B may be admitted and cancelled before checkout. Its exchange
                # terminal remains visible even though no HEAD was delivered.
                require(self.unchecked_reset_terminal is None
                        and token[0] == reset_after[0] and token[1] > reset_after[1]
                        and (head is None or token[1] < head.generation), str(event))
                self.unchecked_reset_terminal = token
                await self.release(event)
                continue
            if name == "HEAD":
                if self.unchecked_reset_terminal:
                    require(token[0] == self.unchecked_reset_terminal[0]
                            and token[1] > self.unchecked_reset_terminal[1], str(event))
                require(token not in self.heads and event.revision and event.route_generation, str(event))
                self.heads.add(token)
                if event.delivery == 2:
                    self.streams.add(token)
            else:
                require(token in self.heads, str(event))
                if name == "TERM":
                    require(token not in self.terminals, str(event))
                    self.terminals.add(token)
                else:
                    require(token in self.streams - self.finals, str(event))
                    if name in ("CANCEL", "END"):
                        self.finals.add(token)
            if name == "TERM" and kind != "TERM":
                if not retain_terminal:
                    await self.release(event)
                continue
            allowed = kind if isinstance(kind, tuple) else (kind,)
            require(name in allowed and (head is None or token == head.token), str((kind, head, event)))
            if not hold:
                await self.release(event)
            return event

    async def release(self, event):
        require(self.held.pop(event.index) == event, "Duplicate return")
        await self.command(f"release {event.index}", "RELEASED")

    async def payload(self, head, body, end=True, retain=False):
        remaining = body
        held = None
        while remaining:
            event = await self.take("DATA", head, hold=True)
            require(0 < event.size <= len(remaining), str(event))
            event.check(remaining[:event.size])
            remaining = remaining[event.size:]
            if retain and not remaining:
                held = event
            else:
                await self.release(event)
        if end:
            await self.take("END", head)
        return held

    async def request(self, binding, body=b"", stream=False):
        head = await self.take("HEAD")
        require(head.binding == binding and head.delivery == (2 if stream else 1), str(head))
        head.check(b"" if stream else body)
        if stream:
            await self.payload(head, body)
        return head

    async def reply(self, head, body=b"", status=200, result="SENT"):
        require(not body or body == body[:1] * len(body), "Expected uniform reply data")
        await self.command(f"reply {head.index} {status} {len(body)} {body[0] if body else 0}", result)

    async def settle(self):
        while self.heads != self.terminals:
            await self.take("TERM")
        require(self.streams == self.finals and not self.held, "Outstanding events or missing FIN")
        result = await self.command("take 0")
        require(result == "EMPTY" or (self.finish_mode and result == "CLOSED"), result)

    def connect(self, protocol, window=65536):
        if protocol == "h1":
            return http1(self.port, self.ca if self.tls else None)
        if protocol == "h2":
            return h2_peer(self.port, self.ca)
        require(protocol == "h3", protocol)
        return h3_peer(self.port, self.ca, window)


def record_image(process):
    """Use the existing platform observer when the campaign supplies its lock."""
    path = os.environ.get("COAKKA_HTTP_TRANSITION_IMAGE")
    digest = os.environ.get("COAKKA_HTTP_TRANSITION_SHA256")
    if path is None and digest is None:
        print("IMAGE UNVERIFIED", process.pid, flush=True)
        return
    require(path and digest, "Incomplete native image identity")
    from response_stop import check_image

    image = Path(path).resolve(strict=True)
    check_image(process, image, digest)
    print("IMAGE", process.pid, image, digest, flush=True)


@asynccontextmanager
async def endpoint(args, protocol, profile, tls=True):
    process = await asyncio.create_subprocess_exec(
        args.consumer, protocol, profile, "tls" if tls else "plain", args.certificate,
        args.key,
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
    )
    host = Host(process, args.ca, tls)
    try:
        ready, *values = (await host.command()).split()
        require(ready == "READY", ready)
        host.port, host.request_limit, host.reply_limit, host.handler_timeout = map(int, values)
        record_image(process)
        yield host
        await host.settle()
        if not host.finish_mode and protocol != "multi":
            await host.command("idle", "IDLE")
        await host.command(f"finish {host.finish_mode}", "REOPENED")
        report = json.loads(await host.command())
        require(report["ok"] and report["cleanup"] and report["abi"] == 10, str(report))
        require(await asyncio.wait_for(process.wait(), 5) == 0, "Host failed")
    finally:
        if process.returncode is None:
            process.stdin.close()
            try:
                await asyncio.wait_for(process.wait(), 3)
            except asyncio.TimeoutError:
                process.kill()
                await process.wait()


class Http1:
    def __init__(self, reader, writer):
        self.reader, self.writer = reader, writer

    async def write(self, data):
        self.writer.write(data)
        await self.writer.drain()

    async def response(self):
        raw = await self.reader.readuntil(b"\r\n\r\n")
        start, *fields = raw[:-4].split(b"\r\n")
        require(start.startswith(b"HTTP/1.1 "), str(start))
        result = Response(status=start.split()[1])
        for field in fields:
            key, value = field.split(b":", 1)
            key = key.lower()
            require(key != b"content-length" or key not in result.headers, str(fields))
            result.headers[key] = value.strip()
        if result.status not in (b"204", b"304"):
            require(b"content-length" in result.headers, str(result.headers))
            size = int(result.headers[b"content-length"])
            require(0 <= size <= 32768, str(size))
            result.body.extend(await self.reader.readexactly(size))
        result.ended = True
        return result


@asynccontextmanager
async def http1(port, ca):
    context = None
    if ca:
        context = ssl.create_default_context(cafile=str(ca))
        context.set_alpn_protocols(["http/1.1"])
    reader, writer = await asyncio.open_connection("127.0.0.1", port, ssl=context,
                                                   server_hostname="localhost" if ca else None)
    try:
        if ca:
            require(writer.get_extra_info("ssl_object").selected_alpn_protocol() in
                    (None, "http/1.1"), "Wrong ALPN")
        yield Http1(reader, writer)
    finally:
        writer.close()


async def send(peer, path, data=None, coding=b"identity", *, partial=False, size=None):
    method = b"GET" if data is None else b"POST"
    length = len(data or b"") if size is None else size
    fields = [(b"accept-encoding", coding)]
    if isinstance(peer, Http1):
        wire = method + b" " + path + b" HTTP/1.1\r\nHost: localhost\r\n"
        if data is not None:
            wire += b"Content-Length: %d\r\n" % length
        await peer.write(wire + b"Accept-Encoding: " + coding + b"\r\n\r\n" + (data or b""))
        return None
    stream = await peer.request(path, method, length, fields)
    if data is not None:
        for offset in range(0, len(data) or 1, 8192):
            await peer.send_data(stream, data[offset:offset+8192],
                                 end_stream=not partial and offset + 8192 >= len(data))
    return stream


async def receive(peer, stream, large=False):
    if isinstance(peer, Http1):
        return await peer.response()
    response = peer.responses[stream]
    if large and hasattr(peer, "frames"):
        await peer.resume(stream)
    await peer.until(lambda: response.reset or response.ended)
    return response


async def verify(peer, stream, body=b"", status=200, coding=None):
    response = await receive(peer, stream, len(body) > 1024)
    require(response.ended and not response.reset and response.status == str(status).encode(),
            f"HTTP {response.status!r} reset={response.reset_code}")
    fields = response.headers
    wire = bytes(response.body)
    if status in (204, 304):
        require(not wire and b"content-length" not in fields and b"transfer-encoding" not in fields,
                str(fields))
    if b"content-length" in fields:
        require(fields[b"content-length"] == str(len(wire)).encode(), str(fields))
    if coding is not None:
        vary = {part.strip() for part in fields.get(b"vary", b"").lower().split(b",")}
        require(b"accept-encoding" in vary, str(fields))
    if coding == b"gzip":
        require(fields.get(b"content-encoding") == b"gzip" and gzip.decompress(wire) == body,
                "Gzip mismatch")
    else:
        require(b"content-encoding" not in fields and (wire == (b"route not found\n" if status == 404 else body)),
                "Identity or metadata mismatch")
    print("WIRE", stream, status, len(body), len(wire), fields.get(b"content-encoding"), flush=True)
    return response
