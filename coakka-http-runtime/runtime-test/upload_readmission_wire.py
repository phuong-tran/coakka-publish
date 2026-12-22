"""Run two streaming POSTs on one connection across the read of A's cancellation."""

import argparse
import asyncio
import json
from pathlib import Path

from lifecycle_http3_peer import h3_peer
from lifecycle_interactions_wire import h2_peer, require

BODY = bytes(range(256)) * 2
FIELDS = [(b"content-type", b"application/octet-stream")]


async def start(peer):
    stream = await peer.request(b"/form", b"POST", len(BODY), FIELDS)
    await peer.send_data(stream, BODY, end_stream=True)
    return peer.responses[stream]


async def verify(peer, response):
    await peer.until(lambda: response.reset or response.ended)
    require(not response.reset, f"Upload reset, code {response.reset_code}")
    require(response.status == b"200" and response.body == BODY, "Incomplete reply")


async def exercise(args):
    print("BEGIN REQ-05.upload-readmission", args.protocol, args.reader, args.order, flush=True)
    app = await asyncio.create_subprocess_exec(
        args.consumer, args.protocol, args.reader, args.certificate, args.key,
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
    )

    async def read():
        return (await asyncio.wait_for(app.stdout.readline(), 7)).decode().strip()

    def connection():
        return h2_peer(port, args.ca) if args.protocol == "2" else h3_peer(port, args.ca, 65536)

    try:
        ready, number = (await read()).split()
        require(ready == "READY", "Listener not ready")
        port = int(number)
        async with connection() as peer:
            first = await peer.request(b"/form", b"POST", len(BODY), FIELDS)
            await peer.send_data(first, BODY[:128])
            require(await read() == "DATA-RETURNED", "A retained the payload")
            await peer.reset(first)
            if args.order == "before-read":
                second = await start(peer)
                # The reader is still gated. The short observation window
                # exposes early refusal. Silence here cannot pass the case.
                try:
                    await asyncio.wait_for(peer.until(lambda: second.reset or second.ended), 0.075)
                except asyncio.TimeoutError:
                    pass
                app.stdin.write(b"read\n")
            else:
                app.stdin.write(b"read\n")
                if args.order == "after-return":
                    require(await read() == "CANCEL-RETURNED", "Missing A cancellation")
                second = await start(peer)
            # No third request or PING can supply progress for B.
            await verify(peer, second)
            if args.protocol == "3":
                await verify(peer, await start(peer))
        if args.protocol == "2":
            async with connection() as fresh:
                await verify(fresh, await start(fresh))
        if args.order != "after-return":
            require(await read() == "CANCEL-RETURNED", "Missing A cancellation")
        require(await read() == "TERMINALS 3", "Wrong terminal count")
        app.stdin.write(b"stop\n")
        require(await read() == "REOPENED", "Port not reusable")
        result = json.loads(await read())
        require(result["ok"] and result["cleanup"] and result["abi"] == 10, "Cleanup failed")
        require(await asyncio.wait_for(app.wait(), 5) == 0, "Consumer failed")
        print("PASS REQ-05.upload-readmission", args.protocol, args.reader, args.order, port)
    finally:
        if app.returncode is None:
            app.kill()
            await app.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("consumer", "certificate", "key", "ca"):
        parser.add_argument(name, type=Path)
    parser.add_argument("protocol", choices=("2", "3"))
    parser.add_argument("reader", choices=("poll", "wait"))
    parser.add_argument("order", choices=("before-read", "immediate", "after-return"))
    asyncio.run(asyncio.wait_for(exercise(parser.parse_args()), 24))


if __name__ == "__main__":
    main()
