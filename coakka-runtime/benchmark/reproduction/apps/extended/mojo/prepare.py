#!/usr/bin/env python3
"""Build, install and seal the Mojo connector benchmark on the physical Pi."""
from argparse import ArgumentParser
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile

import support as observer

ROOT = Path(__file__).resolve().parent
MOJO_HOME = Path(os.environ["BENCHMARK_MOJO_HOME"]).resolve(strict=True)
MOJO = MOJO_HOME / "bin/mojo"
MOJO_REAL = MOJO_HOME / "lib/python3.13/site-packages/modular/bin/mojo"
MOJO_RT = MOJO_HOME / "lib/python3.13/site-packages/modular/lib/libKGENCompilerRTShared.so"
LOCK_SHA = "4247a4fa641cabb7163d95ef527b30caeda4df578308765a89054e4e34547a95"
NATIVE_SHA = "8d91a9b5c951908600c0a6a7ad0ab2e5e57b6310ab9be942c446e4eef79bebce"
FILES = ("bench.mojo", "prepare.py")
PACKAGE = "coakka-runtime-mojo-3.3.1-source"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def capture(argv, env, directory, name):
    result = subprocess.run(argv, cwd=ROOT, env=env, capture_output=True,
                            text=True, timeout=240)
    (directory / (name + ".stdout")).write_text(result.stdout)
    (directory / (name + ".stderr")).write_text(result.stderr)
    observer.save(directory / (name + ".json"), {
        "argv": list(map(str, argv)), "exit": result.returncode,
        "stdout_sha256": hashlib.sha256(result.stdout.encode()).hexdigest(),
        "stderr_sha256": hashlib.sha256(result.stderr.encode()).hexdigest(),
    })
    result.check_returncode()
    return result.stdout


def sources(package):
    source = package / "src"
    module = source / "coakka_runtime"
    require((module / "__init__.mojo").is_file(), "actual Mojo source module is missing")
    require((source / "connector_adapter.c").is_file(), "actual C adapter is missing")
    members = [source / "connector_adapter.c", *source.glob("connector_*.h"),
               *(path for path in module.rglob("*") if path.is_file())]
    require(all(not path.is_symlink() for path in members), "connector source is linked")
    rows = {path.relative_to(package).as_posix(): observer.digest(path) for path in sorted(members)}
    return rows


def source_seal(rows):
    return hashlib.sha256(json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def verify_sources(seal):
    package = Path(seal["package"])
    rows = sources(package)
    require(rows == seal["connector_sources"] and
            source_seal(rows) == seal["connector_sources_sha256"],
            "installed connector sources changed")
    require(observer.digest(package / "runtime-core-3.3.sdk-lock.json") == LOCK_SHA,
            "installed SDK lock changed")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("archive_sha256")
    parser.add_argument("source_commit")
    args = parser.parse_args()
    require(os.uname().machine == "aarch64"
            and "Raspberry Pi 5" in Path("/proc/device-tree/model").read_text(),
            "required physical Pi 5")
    archive = args.archive.resolve(strict=True)
    require(observer.digest(archive) == args.archive_sha256, "candidate archive differs")
    require(re.fullmatch(r"[a-f0-9]{40}", args.source_commit), "source commit required")
    install_input = ROOT / "package-input"
    install_input.mkdir()
    build = ROOT / "build-evidence"
    build.mkdir()
    scratch = ROOT / "scratch"
    scratch.mkdir()
    isolated = ROOT / "installed"
    with tarfile.open(archive) as tar:
        for item in tar.getmembers():
            path = Path(item.name)
            require(path.parts and path.parts[0] == PACKAGE and ".." not in path.parts
                    and (item.isfile() or item.isdir()), f"unexpected archive member {item.name}")
        tar.extractall(install_input, filter="data")
    package = install_input / PACKAGE
    lock = json.loads((package / "runtime-core-3.3.sdk-lock.json").read_bytes())
    require(lock["core_source"] == observer.COMMIT and lock["abi_version"] == 1,
            "unexpected Core pin")
    rows = sources(package)
    connector_sha = source_seal(rows)
    source_files = {str(ROOT / name): observer.digest(ROOT / name) for name in FILES}
    env = observer.environment()
    env.update(PATH=str(MOJO_HOME / "bin") + os.pathsep + os.environ["PATH"],
               COAKKA_CONNECTOR_WORK_ROOT=str(scratch), LC_ALL="C")
    for key in ("MODULAR_HOME", "CC", "CFLAGS", "LDFLAGS", "COMPILER_PATH", "LIBRARY_PATH",
                "C_INCLUDE_PATH", "CPATH", "CPLUS_INCLUDE_PATH", "LD_RUN_PATH", "MOJO_PATH",
                "PYTHONHOME", "PYTHONPATH", "_MLIR_ENABLE_TIMING"):
        env.pop(key, None)
    version = capture([MOJO, "--version"], env, build, "mojo-version").strip()
    require(version == "Mojo 1.0.0b2.dev2026052115 (cb8874f5)", "unexpected Mojo compiler")
    compiler = capture(["/usr/bin/cc", "--version"], env, build, "c-version").splitlines()[0]
    result = ["bash", package / "scripts/build-app.sh", ROOT / "bench.mojo", isolated,
              "-Werror", "-DCOAKKA_MOJO_FIXTURE_SHA=" + source_files[str(ROOT / "bench.mojo")],
              "-DCOAKKA_MOJO_CONNECTOR_SHA=" + connector_sha]
    capture(result, env, build, "installed-build")
    require(not any(scratch.iterdir()), "consumer build scratch leaked")
    scratch.rmdir()
    executable = isolated / "bench"
    core = isolated / observer.CORE.name
    require(observer.digest(core) == observer.CORE_SHA, "staged Core image differs")
    elf = capture(["readelf", "-W", "-h", "-d", "-s", executable], env, build, "app-elf")
    require(re.search(r"Machine:\s+AArch64", elf) and observer.CORE.name in elf
            and "$ORIGIN" in elf and re.search(r"\bcm_\w+", elf),
            "expected direct linked Mojo adapter and exact runtime dependency")
    seal = {
        "schema": 1, "kind": "installed Mojo connector API",
        "Core": observer.COMMIT, "Core_sha256": observer.CORE_SHA,
        "sdk_archive_sha256": lock["sdk_archive_sha256"], "native": NATIVE_SHA,
        "core": str(core), "executable": str(executable),
        "executable_sha256": observer.digest(executable),
        "archive": str(archive), "archive_sha256": args.archive_sha256,
        "source_commit": args.source_commit,
        "package": str(package), "source_files": source_files, "connector_sources": rows,
        "connector_sources_sha256": connector_sha,
        "adapter_source_sha256": rows["src/connector_adapter.c"],
        "mojo_version": version, "mojo_compiler_sha256": observer.digest(MOJO_REAL),
        "c_compiler": compiler, "mojo_runtime": str(MOJO_RT),
        "mojo_runtime_sha256": observer.digest(MOJO_RT),
    }
    verify_sources(seal)
    observer.save(ROOT / "seal.json", seal)


if __name__ == "__main__":
    main()
