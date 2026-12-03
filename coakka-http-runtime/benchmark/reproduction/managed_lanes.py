"""Emit the C# and Swift lane locks from their installed outputs on the Pi."""

import argparse
from pathlib import Path

from release_controls import write_json
from release_lanes import connector, files, native


def csharp_lanes(stage, dotnet):
    coakka = stage / "coakka"
    managed = coakka / "libcoakka_http_managed_host.so"
    core = coakka / "libcoakka_http_host.so.1"
    kestrel = dotnet.parent / "shared/Microsoft.AspNetCore.App/10.0.15"
    assembly = kestrel / "Microsoft.AspNetCore.Server.Kestrel.Core.dll"
    return {
        "csharp-coakka": connector(
            [dotnet, coakka / "Server.dll", "{port}"],
            native(core, managed),
            files(coakka / "CoAkka.Http.dll"),
            warmup=30,
        ),
        "csharp-kestrel": connector(
            [dotnet, stage / "kestrel/Server.dll", "{port}"],
            {},
            files(assembly),
            warmup=30,
        ),
    }


def swift_lanes(stage):
    lanes = {}
    for variant in ("coakka", "vapor", "hummingbird"):
        fixture = stage / (variant if variant == "coakka" else f"{variant}-app")
        executable = (fixture / "executable").resolve(strict=True)
        images = {}
        environment = {}
        if variant == "coakka":
            bundle = (fixture / "installed-native").resolve(strict=True)
            images = native(bundle / "libcoakka_http_host.so.1", bundle / "libcoakka_http_managed_host.so")
            environment["LD_LIBRARY_PATH"] = str(bundle)
        lane = connector([executable, "{port}"], images, {}, env=environment)
        lane["file_inputs"] = files(
            fixture / "Package.swift",
            fixture / "Package.resolved",
            *sorted((fixture / "Sources").rglob("*.swift")),
        )
        if variant != "coakka":
            lane.pop("ready_marker")
        lanes[f"swift-{variant}"] = lane
    return lanes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=("csharp", "swift"))
    parser.add_argument("stage", type=Path)
    parser.add_argument("--dotnet", type=Path)
    args = parser.parse_args()
    stage = args.stage.resolve(strict=True)
    lanes = csharp_lanes(stage, args.dotnet) if args.group == "csharp" else swift_lanes(stage)
    if args.group == "csharp":
        cwd = stage / "coakka"
        lanes["csharp-coakka"]["env"] = {"DOTNET_ROOT": str(args.dotnet.parent)}
        lanes["csharp-coakka"]["file_inputs"] = files(cwd / "Server.dll", cwd / "Server.deps.json")
        lanes["csharp-kestrel"].pop("ready_marker")
        cwd = stage / "kestrel"
        lanes["csharp-kestrel"]["env"] = {"DOTNET_ROOT": str(args.dotnet.parent)}
        lanes["csharp-kestrel"]["file_inputs"] = files(cwd / "Server.dll", cwd / "Server.deps.json")
    write_json(stage / "lanes.json", lanes)


if __name__ == "__main__":
    main()
