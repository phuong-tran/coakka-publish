#!/usr/bin/env python3
"""Build an ordinary-API Rust consumer from the exact archive."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys

CORE_COMMIT = "16bdd692faf918d1a959c073ad20318392659f4b"
CORE_SHA256 = "caee625657621a0735f351b80eed993c59b668f330bfc775e1898986111aeb6d"
CORE_RESOURCE = Path("native/linux-aarch64/libcoakka_runtime_v2.so")
FILES = ("main.rs", "prepare.py")
VERSION = "3.3.1"
BENCH_RUST = "1.92.0"
ROOT = Path(__file__).resolve().parent


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def require(condition, description):
    if not condition:
        raise RuntimeError(description)


def sanitized_env():
    # These inputs change the library loaded or the compiled code. Pin them
    # explicitly, while preserving the host's ordinary linker and tools.
    banned = ("COAKKA_", "CARGO_", "RUST", "MALLOC_", "ASAN_", "TSAN_", "UBSAN_")
    return {
        key: value
        for key, value in os.environ.items()
        if not key.startswith(banned)
        and key not in ("LD_PRELOAD", "LD_LIBRARY_PATH", "GLIBC_TUNABLES")
    }


def build(args):
    archive = args.archive.resolve(strict=True)
    tool = args.package_tools.resolve(strict=True)
    cargo = args.cargo.absolute()
    rustc = args.rustc.absolute()
    require(digest(archive) == args.archive_sha, "archive identity mismatch")
    tool_sha = digest(tool)
    sources = {name: digest(ROOT / name) for name in FILES}
    output = args.output.resolve()
    output.mkdir()
    installed_source = output / "installed-source"
    consumer = output / "consumer"
    application = output / "application"
    consumer.mkdir()
    application.mkdir()
    cargo_home = output / "cargo-home"
    cargo_home.mkdir()
    env = sanitized_env()
    env.update(
        PATH=str(cargo.parent) + os.pathsep + env.get("PATH", ""),
        CARGO_HOME=str(cargo_home),
        CARGO_TARGET_DIR=str(output / "target"),
        RUSTC=str(rustc),
        CARGO_ENCODED_RUSTFLAGS="\x1f".join(("-Dwarnings", "--remap-path-prefix",
                                             f"{output}=coakka-rust-replay")),
    )
    subprocess.run(
        [sys.executable, "-B", tool, "unpack", archive, args.archive_sha, installed_source],
        check=True,
        timeout=90,
        env=env,
    )
    manifest_file = installed_source / "package-manifest.json"
    manifest = json.loads(manifest_file.read_bytes())
    require(
        manifest["host"] == "rust" and manifest["version"] == VERSION
        and manifest["core_commit"] == CORE_COMMIT and manifest["publication"] is False,
        "wrong installed Rust artifact",
    )
    native_manifest = json.loads((installed_source / "native-manifest.json").read_bytes())
    require(
        native_manifest["abi_version"] == 1
        and native_manifest["core_commit"] == CORE_COMMIT
        and native_manifest["targets"]["linux-aarch64"]["sha256"] == CORE_SHA256
        and digest(installed_source / CORE_RESOURCE) == CORE_SHA256,
        "wrong installed Core artifact",
    )
    manifest_sha = digest(manifest_file)
    version = subprocess.check_output([rustc, "-vV"], text=True, env=env, timeout=15)
    require(
        version.splitlines()[0].startswith(f"rustc {BENCH_RUST} ") and "host: aarch64-unknown-linux-gnu" in version,
        f"expected pinned Rust benchmark compiler on aarch64 Linux, got {version}",
    )
    cargo_version = subprocess.check_output([cargo, "-Vv"], text=True, env=env, timeout=15)
    require(cargo_version.splitlines()[0].startswith(f"cargo {BENCH_RUST} "), "Cargo pin mismatch")
    env.update(
        COAKKA_BENCH_ARCHIVE_SHA=args.archive_sha,
        COAKKA_BENCH_PACKAGE_MANIFEST_SHA=manifest_sha,
        COAKKA_BENCH_SOURCE_SHA=sources["main.rs"],
    )
    shutil.copyfile(ROOT / "main.rs", consumer / "main.rs")
    (consumer / "Cargo.toml").write_text(
        '[package]\nname = "runtime-rust-replay"\nversion = "0.0.0"\n'
        'edition = "2021"\nrust-version = "1.77.2"\npublish = false\n'
        '\n[[bin]]\nname = "runtime-rust-replay"\npath = "main.rs"\n'
        '\n[dependencies]\ncoakka-runtime-rs = { path = "../installed-source" }\n'
        '\n[profile.release]\nlto = "thin"\ncodegen-units = 1\n'
        'strip = "symbols"\npanic = "unwind"\n',
        encoding="utf-8",
    )
    (consumer / "Cargo.lock").write_text(
        'version = 3\n\n[[package]]\nname = "coakka-runtime-rs"\n'
        f'version = "{VERSION}"\n\n[[package]]\nname = "runtime-rust-replay"\n'
        'version = "0.0.0"\ndependencies = [\n "coakka-runtime-rs",\n]\n',
        encoding="utf-8",
    )
    command = [cargo, "build", "--offline", "--locked", "--release", "--verbose"]
    with (output / "build.log").open("xb") as log:
        subprocess.run(command, cwd=consumer, env=env, check=True, timeout=180,
                       stdout=log, stderr=subprocess.STDOUT)
    executable = application / "runtime-rust-replay"
    shutil.copyfile(output / "target/release" / executable.name, executable)
    executable.chmod(stat.S_IRUSR | stat.S_IXUSR)
    subprocess.run(
        [sys.executable, "-B", tool, "deploy", installed_source, executable, "linux-aarch64"],
        env=env,
        check=True,
        timeout=45,
    )
    core = executable.parent / CORE_RESOURCE
    require(digest(core) == CORE_SHA256, "unexpected staged Core resource")
    require(digest(archive) == args.archive_sha and digest(manifest_file) == manifest_sha
            and digest(tool) == tool_sha,
            "inputs changed during consumer preparation")
    for name, sha in sources.items():
        require(digest(ROOT / name) == sha, f"fixture changed during build: {name}")
    seal = {
        "schema": 1,
        "version": VERSION,
        "Core": CORE_COMMIT,
        "Core_sha256": CORE_SHA256,
        "native": "8d91a9b5c951908600c0a6a7ad0ab2e5e57b6310ab9be942c446e4eef79bebce",
        "archive": str(archive),
        "archive_sha256": args.archive_sha,
        "package_manifest": str(manifest_file),
        "package_manifest_sha256": manifest_sha,
        "installed_source": str(installed_source),
        "executable": str(executable),
        "executable_sha256": digest(executable),
        "core": str(core),
        "source_files": {str(ROOT / name): sha for name, sha in sources.items()},
        "package_tools": {"path": str(tool), "sha256": tool_sha},
        "rustc": {"path": str(rustc), "version": version, "sha256": digest(rustc)},
        "cargo": {"path": str(cargo), "version": cargo_version, "sha256": digest(cargo)},
        "command": [str(arg) for arg in command],
        "profile_manifest_sha256": digest(consumer / "Cargo.toml"),
        "cargo_lock_sha256": digest(consumer / "Cargo.lock"),
        "rustflags": env["CARGO_ENCODED_RUSTFLAGS"].split("\x1f"),
    }
    (output / "seal.json").write_text(json.dumps(seal, indent=2) + "\n", encoding="utf-8")
    print(output / "seal.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("archive_sha")
    parser.add_argument("output", type=Path)
    parser.add_argument("--package-tools", type=Path, required=True)
    parser.add_argument("--cargo", type=Path, required=True)
    parser.add_argument("--rustc", type=Path, required=True)
    build(parser.parse_args())


if __name__ == "__main__":
    main()
