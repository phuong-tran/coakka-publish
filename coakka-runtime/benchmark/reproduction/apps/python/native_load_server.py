"""Installed Python service for the unchanged native TCP load generator.

The main thread owns the bounded control protocol. Core owns the data plane;
the ordinary payload handler returns prebuilt immutable application bytes.
Identity and snapshots are emitted only before or after measured traffic.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, is_dataclass
import json
import os
from pathlib import Path
import socket
import sys

from wheel_identity import admit, mapped_images


def encode_value(value):
    if is_dataclass(value):
        return asdict(value)
    raise TypeError("unsupported fixture receipt value")


def emit(phase, **values):
    print(
        json.dumps(
            {"control_schema": 1, "phase": phase, **values}, default=encode_value
        ),
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("site", "wheel"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--reply-bytes", type=int, required=True)
    args = parser.parse_args()
    if not 1 <= args.reply_bytes <= 1048576:
        parser.error("reply bytes must be in 1..1048576")
    identity = admit(args.wheel, args.sha256, args.site)

    from coakka_v2_connector import (
        ConnectorConfig,
        PythonRuntimeClient,
        RuntimeLibraryResolver,
        RuntimeNetworkConfig,
        RuntimeTcpConnectionMode,
        local_route,
    )

    # This fixture owns the reservation only until Core binds. A collision is
    # a setup refusal, never silent port/transport fallback.
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    response = b"x" * args.reply_bytes
    library = Path(RuntimeLibraryResolver.resolve())
    with PythonRuntimeClient(
        str(library),
        ConnectorConfig(
            "native-load-python-service",
            "native-load-python-service",
            [local_route("svc.echo", port)],
            queue_capacity=256,
            network=RuntimeNetworkConfig.network_node(
                "127.0.0.1", port, "127.0.0.1", port
            ),
        ),
    ) as server:
        server.register_payload_handler("svc.echo", lambda _payload: response)
        loaded = mapped_images(Path(identity["package"]), library)
        startup = server.runtime_startup_config_snapshot()
        if (
            startup["execution"]["requestedPolicy"] != 0
            or startup["execution"]["selectedCpuCount"] != 2
            or startup["connection"].mode != RuntimeTcpConnectionMode.MULTIPLEXING
            or startup["connection"].explicitly_configured_fields
        ):
            raise RuntimeError("Core did not accept the declared default profile")
        emit(
            "ready",
            port=port,
            server_runtimes=1,
            identity={**identity, "loaded": loaded},
            startup=startup,
            core_info=server.runtime_info_snapshot(),
            process_cpus=sorted(os.sched_getaffinity(0)),
            executable=str(Path(sys.executable).resolve()),
        )
        command = sys.stdin.buffer.readline(65)
        if command != b"stop\n":
            raise RuntimeError("invalid or missing service stop command")
        error = server.take_background_error()
        if error is not None:
            raise error
        host = asdict(server.snapshot_stats())
        if mapped_images(Path(identity["package"]), library) != loaded:
            raise RuntimeError("mapped Python connector images changed during traffic")
    if admit(args.wheel, args.sha256, args.site) != identity:
        raise RuntimeError("installed identity changed during service traffic")
    emit("stopped", host=host)


if __name__ == "__main__":
    main()
