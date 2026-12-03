#!/usr/bin/env python3
"""Build the native benchmark fixtures with the published Runtime 3.3 SDK."""

import argparse
import shutil
import subprocess
import tarfile
from pathlib import Path, PurePosixPath

import run

SDK_NAME = "coakka-runtime-native-v2-3.3"
SDK_ARCHIVE = SDK_NAME + ".tar.gz"
SDK_URL = (
    "https://raw.githubusercontent.com/phuong-tran/coakka-publish/"
    "11d25e49ac9df27bdb4050887df875b18318217f/coakka-runtime/native/releases/"
    f"3.3%2B{run.COMMIT}/{SDK_ARCHIVE}"
)


def unpack(archive, sdk):
    run.require(run.digest(archive) == run.SDK_SHA, "SDK archive SHA-256 differs")
    with tarfile.open(archive, "r:gz") as bundle:
        for member in bundle.getmembers():
            path = PurePosixPath(member.name)
            if not member.isfile() or not path.parts or path.parts[0] != SDK_NAME:
                continue
            relative = PurePosixPath(*path.parts[1:])
            if not (relative.parts[:3] == ("include", "coakka", "v2") and
                    relative.suffix == ".h") and relative != PurePosixPath(
                        "native/linux-aarch64/libcoakka_runtime_v2.so"):
                continue
            run.require(".." not in relative.parts, "SDK member escapes staging")
            destination = sdk / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            with bundle.extractfile(member) as source, destination.open("xb") as output:
                shutil.copyfileobj(source, output)
    run.require(run.digest(run.CORE) == run.CORE_SHA, "Linux arm64 Core image SHA-256 differs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk-archive", type=Path, help="use a local copy of the exact public archive")
    args = parser.parse_args()
    root = run.ROOT
    build = root / "build"
    build.mkdir()
    archive = args.sdk_archive
    try:
        if archive is None:
            archive = build / SDK_ARCHIVE
            subprocess.run([
                "curl", "--fail", "--location", "--silent", "--show-error",
                "--proto", "=https", "--max-time", "90", "--output", str(archive), SDK_URL,
            ], check=True)
        sdk = build / "sdk"
        unpack(archive, sdk)
        flags = ["-O3", "-DNDEBUG", "-Wall", "-Wextra", "-Wpedantic", "-Werror", f"-I{sdk / 'include'}"]
        ld = [f"-L{run.CORE.parent}", "-lcoakka_runtime_v2",
              "-Wl,-rpath,$ORIGIN/sdk/native/linux-aarch64", "-lcrypto", "-ldl", "-pthread"]
        identity = str(build / "identity.o")
        commands = [
            ["clang-19", "-std=c11", *flags, "-c", "image_identity.c", "-o", identity],
            ["clang-19", "-std=c11", *flags, "native_client.c", identity, *ld, "-o", str(run.BINARY)],
            ["clang-19", "-std=c11", *flags, "native_server.c", identity, *ld,
             "-o", str(run.SERVERS["c"])],
            ["clang++-19", "-std=c++20", *flags, "native_cpp_server.cpp", identity, *ld,
             "-o", str(run.SERVERS["cpp"])],
        ]
        for command in commands:
            subprocess.run(command, cwd=root, check=True)
        toolchain = subprocess.check_output(["clang-19", "--version"], text=True).splitlines()[0]
        run.save(root / "service-inputs.json", {
            "native": run.digest(run.BINARY),
            "servers": {name: run.digest(path) for name, path in run.SERVERS.items()},
            "controller": run.digest(root / "run.py"),
            "process_helper": run.digest(root / "native_bench_process.py"),
            "sources": {name: run.digest(root / name) for name in (
                "image_identity.c", "native_client.c", "native_server.c", "native_cpp_server.cpp",
            )},
            "commands": commands,
            "compiler": toolchain,
            "sdk_archive_sha256": run.SDK_SHA,
        })
    except BaseException:
        shutil.rmtree(build)
        raise
    print(f"Built native fixtures with {toolchain}")


if __name__ == "__main__":
    main()
