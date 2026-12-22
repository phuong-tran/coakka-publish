"""E10. Reuse the one-file authority across a cancelled range."""

import asyncio
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from lifecycle_http3_peer import h3_peer
from lifecycle_interactions_wire import h2_peer, require
from transition_peer import http1, record_image

OTHER = b"independent-file\n"
TOTAL = 8388608
RANGE = b"bytes=1234-7340031"
CONTENT_RANGE = b"bytes 1234-7340031/8388608"


async def request(peer, version, method, value=None, path=b"/download"):
    if version != "1.1":
        headers = [(b"range", value)] if value else []
        if version == "3" and method == b"HEAD":
            # aioquic checks every Content-Length against received DATA
            # without the request method. RFC 9110 sections 8.6 and 9.3.2
            # require us to check the GET size and empty HEAD separately.
            head_id = peer._quic.get_next_available_stream_id()
            check_length = peer.http._check_content_length

            def check_file_length(reply):
                if reply.stream_id != head_id:
                    return check_length(reply)
                print("HEAD length", reply.expected_content_length,
                      "DATA", reply.content_length, flush=True)
                require(reply.expected_content_length == TOTAL and reply.content_length == 0,
                        "Wrong HEAD representation length or unexpected content")

            peer.http._check_content_length = check_file_length
        stream = await peer.request(path, method, extra_headers=headers)
        if version == "3" and method == b"HEAD":
            require(stream == head_id, "Unexpected HEAD stream")
        if version == "3" and value == RANGE:
            peer.held_stream = stream
        return stream
    wire = method + b" /download HTTP/1.1\r\nHost: localhost\r\n"
    if value:
        wire += b"Range: " + value + b"\r\n"
    await peer.write(wire + b"Connection: close\r\n\r\n")
    return None


async def http1_head(peer):
    start, *fields = (await peer.reader.readuntil(b"\r\n\r\n")).split(b"\r\n")
    return start.split()[1], dict(line.lower().split(b": ", 1) for line in fields if b": " in line)


async def order(owner, version, ca, fallback, follow, prefix):
    async def marker():
        return (await asyncio.wait_for(owner.stdout.readline(), 8)).decode().strip()

    ready, port = (await marker()).split()
    require(ready == "READY", ready)
    port = int(port)
    record_image(owner)

    def command(line):
        owner.stdin.write(line + b"\n")

    command(b"check")
    require(await marker() == "STATIC", "Unexpected handler")
    if version == "1.1":
        connection = http1(port, ca if fallback else None)
    elif version == "2":
        connection = h2_peer(port, ca)
    else:
        connection = h3_peer(port, ca, 1024)
    async with connection as peer:
        static_first = version != "1.1" and not fallback
        if not static_first:
            command(b"file")
        stream = await request(peer, version, b"GET", RANGE,
                               b"/assets/asset.txt" if static_first else b"/download")
        if version == "1.1":
            status, headers = await http1_head(peer)
            data = await peer.reader.readexactly(1024)
            peer.writer.transport.abort()
        else:
            response = peer.responses[stream]
            await peer.until(lambda: len(response.body) >= 512)
            require(not response.ended and not response.reset, "Range already retired")
            status, headers, data = response.status, response.headers, bytes(response.body)
            if version == "2":
                await peer.reset(stream)
            else:
                peer._quic.stop_stream(stream, 0x10C)
                peer.transmit()
                await peer.until(lambda: response.reset or response.ended)
                require(response.reset and not response.ended, "Missing range reset")
        require(status == b"206" and headers.get(b"content-range") == CONTENT_RANGE, str(headers))
        require(0 < len(data) <= 1024 and data == prefix[:len(data)], "Bad range offset")
        # SENT follows release of the matching exchange terminal. The
        # authority permits exactly one file. Send B without a grace delay.
        if not static_first:
            require(await marker() == "SENT", "Missing cancelled file terminal")
        command(b"other" if follow == "full-other-file" else b"file")
        method = b"HEAD" if follow == "HEAD" else b"GET"
        value = b"bytes=8388609-" if follow == "unsatisfied-range" else None
        if version == "1.1":
            async with http1(port, ca if fallback else None) as fresh:
                await request(fresh, version, method, value)
                status, headers = await http1_head(fresh)
                length = 0 if method == b"HEAD" else int(headers.get(b"content-length", b"0"))
                require(0 <= length <= 1024, "Unexpected follow-up size")
                data = await fresh.reader.readexactly(length)
                require(not await fresh.reader.read(1), "Unexpected trailing file bytes")
        else:
            stream = await request(peer, version, method, value)
            response = peer.responses[stream]
            await peer.until(lambda: response.ended or response.reset)
            require(not response.reset, "Sibling was reset")
            status, headers, data = response.status, response.headers, bytes(response.body)
        if value:
            require(status == b"416" and headers.get(b"content-range") == b"bytes */8388608",
                    str(headers))
            require(len(data) < 1024 and prefix[:16] not in data, "Old file bytes in 416")
        else:
            expected = TOTAL if method == b"HEAD" else len(OTHER)
            require(status == b"200" and b"content-range" not in headers and
                    headers.get(b"content-length") == str(expected).encode(), str(headers))
            require(data == (b"" if method == b"HEAD" else OTHER), "Previous file leaked")
        require(await marker() == "SENT", "Missing follow-up terminal")
    command(b"stop")
    require((await marker()).startswith("DRAIN COMPLETE "), "Incomplete drain")
    require(await marker() == f"REBOUND {port}", "Failed rebind")
    result = json.loads(await marker())
    require(result["ok"] and result["cleanup"] and await owner.wait() == 0, str(result))


async def main(consumer, certificate, key, ca, scratch, version):
    with TemporaryDirectory(prefix="ranges-", dir=scratch) as folder:
        root = Path(folder)
        block = bytes(range(256)) * 256
        with (root / "asset.txt").open("wb") as asset:
            for _ in range(TOTAL // len(block)):
                asset.write(block)
        (root / "other.txt").write_bytes(OTHER)
        (root / "index.html").write_bytes(b"index")
        for mode in ("--range", "--fallback"):
            for follow in ("HEAD", "unsatisfied-range", "full-other-file"):
                print("BEGIN E10", version, mode, follow, flush=True)
                owner = await asyncio.create_subprocess_exec(
                    consumer, version, certificate, key, folder, mode,
                    stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE)
                try:
                    await asyncio.wait_for(order(owner, version, ca, mode == "--fallback",
                                                 follow, block[1234:2258]), 20)
                finally:
                    if owner.returncode is None:
                        owner.kill()
                        await owner.wait()


if __name__ == "__main__":
    asyncio.run(main(*sys.argv[1:]))
