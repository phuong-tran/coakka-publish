#!/usr/bin/env python3
"""Verify server inputs and prepare one physical Pi benchmark descriptor."""

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import shutil
import subprocess
import sys
import tarfile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
ELECTRON_SHA = "666b5d62fa891583cf4c121179c6694751740deba2804869458f33a1aaab1521"
MOJO_SOURCE = "eea460a355bf733c90b35359bf6882e610ed5250"
NATIVE_FILES = ("libcoakka_runtime_v2.so", "libcoakka_runtime_node_v2.node",
                "libcoakka_runtime_values.node")


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def matching_file(path, expected):
    check(path.is_file() and digest(path) == expected, f"identity differs: {path}")


def read_json(path):
    return json.loads(path.read_bytes())


def write_json(path, value):
    with path.open("x", encoding="utf-8") as file:
        json.dump(value, file, indent=2)
        file.write("\n")


def find_archives(manifest, directory, archive_dir):
    directory.mkdir()
    files = []
    for package in manifest["packages"]:
        name = package["name"]
        check(Path(name).name == name, "invalid release filename")
        path = directory / name
        if archive_dir is not None:
            source = archive_dir / name
            matching_file(source, package["sha256"])
            check(source.stat().st_size <= 128 * 1024**2, "release package exceeds fixture bound")
            shutil.copyfile(source, path)
        else:
            url = package.get("url", "")
            check(url.startswith("https://"), f"{name} requires --archive-dir with the locked package")
            with urlopen(url, timeout=60) as response, path.open("xb") as out:
                count = 0
                while chunk := response.read(1024 * 1024):
                    count += len(chunk)
                    check(count <= 128 * 1024**2, "release package exceeds fixture bound")
                    out.write(chunk)
        matching_file(path, package["sha256"])
        files.append(path)
    return files


def package_tool(archive_path, member, target):
    # Only read the installer from the verified public archive here. The
    # package's own tool applies its ordinary consumer installation rules.
    with tarfile.open(archive_path, "r:gz") as bundle:
        entry = bundle.getmember(member)
        check(entry.isfile() and entry.size <= 256 * 1024, "invalid package installer")
        with bundle.extractfile(entry) as source, target.open("xb") as output:
            shutil.copyfileobj(source, output)
    return target


def run(argv, cwd, env=None, timeout=240):
    subprocess.run(list(map(str, argv)), cwd=cwd, check=True, env=env, timeout=timeout)


def prepare_compiled(lane, root, manifest, archive, rust_bin):
    command = [sys.executable, "-B", root / "prepare.py"]
    expected = manifest["packages"][0]["sha256"]
    if lane == "rust":
        command.extend([archive, expected, root / "prepared", "--package-tools",
                        package_tool(archive, f"coakka-runtime-rs-{manifest['version']}/tools/package_tools.py",
                                     root / "package_tools.py"), "--cargo", rust_bin / "cargo",
                        "--rustc", rust_bin / "rustc"])
        seal_path = root / "prepared/seal.json"
    elif lane == "zig":
        package = root / "package"
        package.mkdir(exist_ok=True)
        wanted = package / archive.name
        if not wanted.exists():
            wanted.symlink_to(archive)
        matching_file(wanted, expected)
        with (root / "package.sha256").open("x", encoding="ascii") as file:
            file.write(f"{expected}  {archive.name}\n")
        seal_path = root / "seal.json"
    else:
        command.extend([archive, expected, MOJO_SOURCE])
        seal_path = root / "seal.json"
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT)
    run(command, root, env, timeout=480)
    seal = read_json(seal_path)
    check(seal["Core"] == manifest["core_commit"]
          and seal["Core_sha256"] == manifest["core_sha256"]
          and seal["archive_sha256"] == expected, f"{lane} installation seal differs")
    core, executable = (Path(seal[name]) for name in ("core", "executable"))
    matching_file(core, manifest["core_sha256"])
    matching_file(executable, seal["executable_sha256"])
    identity = {"executable": executable, "native": core}
    proof = {"fixture_sha256": manifest["fixtures"]["main.rs" if lane == "rust" else f"bench.{lane}"]}
    service = [executable, "service", "{port}", "32"]
    env = {}
    if lane == "rust":
        proof.update(archive_sha256=expected, manifest_sha256=seal["package_manifest_sha256"])
    else:
        proof["connector_sha256"] = seal["connector_sources_sha256"]
        service.extend([proof["fixture_sha256"], proof["connector_sha256"]])
        if lane == "zig":
            env["COAKKA_RUNTIME_LIB"] = str(core)
        else:
            mojo_runtime = Path(seal["mojo_runtime"])
            matching_file(mojo_runtime, seal["mojo_runtime_sha256"])
            identity["mojo_runtime"] = mojo_runtime
    return service, env, identity, proof, seal_path


def unpack_npm(archive_path, target, name, version):
    target.mkdir(parents=True)
    seen = set()
    with tarfile.open(archive_path) as archive:
        for item in archive:
            member = PurePosixPath(item.name)
            check(not member.is_absolute() and member.parts[0] == "package"
                  and ".." not in member.parts and (item.isfile() or item.isdir()),
                  f"unexpected package member: {item.name}")
            relative = member.parts[1:]
            if not relative or item.isdir():
                continue
            if relative[0] == "native" and relative[1:2] != ("linux-aarch64",):
                continue
            check(relative not in seen, f"duplicate package member: {item.name}")
            seen.add(relative)
            output = target.joinpath(*relative)
            output.parent.mkdir(parents=True, exist_ok=True)
            with archive.extractfile(item) as source, output.open("xb") as file:
                shutil.copyfileobj(source, file)
    metadata = read_json(target / "package.json")
    check((metadata["name"], metadata["version"]) == (name, version), "wrong package identity")
    module = (target / metadata["main"]).resolve(strict=True)
    check(module.is_relative_to(target), f"module outside package: {module}")
    return module


def prepare_electron(root, manifest, archives, executable):
    matching_file(executable, ELECTRON_SHA)
    modules = root / "app/node_modules"
    electron_module, node_module = (
        unpack_npm(bundle, modules / name, name, manifest["version"]) for bundle, name in
        zip(archives, ("coakka-runtime-electron", "coakka-runtime-node"), strict=True)
    )
    electron_metadata = read_json(modules / "coakka-runtime-electron" / "package.json")
    check(electron_metadata["dependencies"]["coakka-runtime-node"] == manifest["version"],
          "Electron dependency differs from the pinned Node package")
    node_root = modules / "coakka-runtime-node"
    manifest_files = read_json(node_root / "native-manifest.json")["targets"]["linux-aarch64"]
    entry = root / "app/bench-main.mjs"
    identity = dict(executable=executable, entry=entry, electron_module=electron_module, node_module=node_module)
    for field, key, expected_name in zip(("native", "bridge", "values"), ("runtime", "bridge", "values"),
                                         NATIVE_FILES, strict=True):
        row = manifest_files[key]
        check(row["file"] == expected_name, "unexpected native manifest file")
        path = node_root / "native/linux-aarch64" / expected_name
        matching_file(path, row["sha256"])
        identity[field] = path
    matching_file(identity["native"], manifest["core_sha256"])
    service = ["/usr/bin/xvfb-run", "-a", executable, entry, "{port}", "32",
               "{run}/electron-user"]
    return service, {}, identity, {}, None


def prepare_tauri(root, manifest, archive, rust_bin, cargo_home, target_cache):
    app = root / "app"
    installed = app / "installed"
    helper = package_tool(archive, f"coakka-runtime-tauri-intents-{manifest['version']}-source/rust/tools/package_tools.py",
                          root / "package_tools.py")
    expected = manifest["packages"][0]["sha256"]
    run([sys.executable, "-B", helper, "unpack", archive, expected, installed], root)
    run([sys.executable, "-B", helper, "verify", installed], root)
    run(["pkg-config", "--exists", "gtk+-3.0", "webkit2gtk-4.1", "javascriptcoregtk-4.1"], root)
    target_dir = target_cache.resolve(strict=True) if target_cache is not None else root / "build"
    if target_cache is not None:
        check(target_dir.is_dir(), "Tauri target cache must be an existing directory")
    env = {key: value for key, value in os.environ.items() if not key.startswith(("CARGO_", "RUST"))}
    cargo_home = cargo_home or root / "cargo-home"
    cargo_home.mkdir(exist_ok=True, parents=True)
    env.update(CARGO_HOME=str(cargo_home), CARGO_TARGET_DIR=str(target_dir),
               RUSTC=str(rust_bin / "rustc"), RUSTFLAGS="-D warnings",
               COAKKA_TAURI_SOURCE_ARCHIVE_SHA256=expected)
    cargo = rust_bin / "cargo"
    run([cargo, "build", "--locked", "--release", "-j", "2", "--bin",
         "coakka-tauri-webview-consumer"], app, env=env, timeout=1800)
    built = target_dir / "release/coakka-tauri-webview-consumer"
    check(built.is_file() and not built.is_symlink(), "Tauri release build did not produce a regular executable")
    built_sha = digest(built)
    # The shared target contains mutable build output. The measured process
    # uses a separately owned executable and adjacent deployed Core resource.
    executable = root / "prepared" / built.name
    executable.parent.mkdir()
    with built.open("rb") as source, executable.open("xb") as destination:
        shutil.copyfileobj(source, destination)
    shutil.copymode(built, executable)
    matching_file(executable, built_sha)
    matching_file(built, built_sha)
    profile = "linux-aarch64"
    run([sys.executable, "-B", installed / "rust/tools/package_tools.py", "deploy",
         installed / "rust", executable, profile], root)
    native = executable.parent / "native" / profile / NATIVE_FILES[0]
    check(native.resolve(strict=True) == native, "Tauri deployed native image is linked")
    matching_file(native, manifest["core_sha256"])
    seal = root / "prepared/seal.json"
    write_json(seal, {"archive": str(archive), "archive_sha256": expected,
                      "toolchain": str(rust_bin), "cargo_home": str(cargo_home),
                      "cargo_target": str(target_dir), "built": str(built),
                      "executable": str(executable), "executable_sha256": built_sha,
                      "core": str(native), "core_sha256": manifest["core_sha256"]})
    service = ["/usr/bin/dbus-run-session", "--", "/usr/bin/xvfb-run", "-a", executable]
    environment = {"COAKKA_GUI_BENCH_PORT": "{port}"}
    return service, environment, {"executable": executable, "native": native}, {"archive": expected}, seal


def descriptor(root, manifest, prepared):
    service, env, identity, proof, seal = prepared
    files = {name: {"path": str(path), "sha256": digest(path)} for name, path in identity.items()}
    configuration = root / "server.json"
    write_json(configuration, {"lane": manifest["lane"], "files": files, "proof": proof,
                               "input": str(root / "input.json"), "seal": str(seal) if seal else None,
                               "core_commit": manifest["core_commit"], "core_abi": manifest["core_abi"]})
    primary = manifest["packages"][0]
    return {
        "argv": ["/usr/bin/python3", "-B", str(ROOT / "observe_server.py"), str(configuration),
                 "{run}", "{port}", *(str(value) for value in service)],
        "env": env, "archive": primary["name"], "archive_sha256": primary["sha256"],
        "ready_port_field": "port", "ready_pid_field": "pid", "delivered_field": "delivered",
        "images": [{"path_field": f"identity.files.{name}.path",
                    "hash_field": f"identity.files.{name}.sha256", "sha256": row["sha256"]}
                   for name, row in files.items()],
        "target": manifest["payload"]["target"], "request": manifest["payload"]["request"],
        "reply": manifest["payload"]["reply"], "message_type": manifest["payload"].get("message_type", "-"),
        "encoding": manifest["payload"]["encoding"], "connector_version": manifest["version"],
        "core_commit": manifest["core_commit"], "target_platform": manifest["target"],
        "identity_files": [str(configuration), str(root / "input.json"), *([str(seal)] if seal else [])],
        "process_scope": "owned-group" if manifest["lane"] in ("electron", "tauri") else "ready-pid",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lane", choices=("rust", "zig", "mojo", "electron", "tauri"))
    parser.add_argument("--archive-dir", type=Path, help="directory of exact pinned release archives")
    parser.add_argument("--rust-bin", type=Path)
    parser.add_argument("--electron", type=Path)
    parser.add_argument("--zig", type=Path)
    parser.add_argument("--mojo-home", type=Path)
    parser.add_argument("--tauri-cargo-home", type=Path)
    parser.add_argument("--tauri-target-cache", type=Path)
    args = parser.parse_args()
    lane = args.lane
    required = {"rust": "rust_bin", "tauri": "rust_bin", "electron": "electron",
                "zig": "zig", "mojo": "mojo_home"}[lane]
    tool = getattr(args, required)
    if tool is None:
        parser.error(f"{lane} requires --{required.replace('_', '-')}")
    if lane in ("zig", "mojo"):
        os.environ[f"BENCHMARK_{required.upper()}"] = str(tool.resolve(strict=True))
    check(platform.machine() == "aarch64" and
          "Raspberry Pi 5" in Path("/proc/device-tree/model").read_text(), "requires physical Pi 5")
    replay = ROOT.parents[1]
    check((replay / "service-inputs.json").is_file(), "first run prepare.py in the replay directory")
    root = replay / "build" / "extended" / lane
    root.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT / lane, root)
    manifest = read_json(root / "input.json")
    manifest["fixtures"] = {
        path.relative_to(root).as_posix(): digest(path)
        for path in root.rglob("*") if path.is_file()
    }
    archives = find_archives(manifest, root / "archives", args.archive_dir)
    if lane == "electron":
        prepared = prepare_electron(root, manifest, archives, args.electron.resolve(strict=True))
    elif lane == "tauri":
        prepared = prepare_tauri(root, manifest, archives[0], args.rust_bin, args.tauri_cargo_home,
                                 args.tauri_target_cache)
    else:
        check(lane in ("rust", "zig", "mojo"), f"unsupported lane {lane}")
        prepared = prepare_compiled(lane, root, manifest, archives[0], args.rust_bin)
    location = root / "descriptor.json"
    plan = read_json(ROOT.parent / "plan.json")
    plan["lanes"] = {lane: descriptor(root, manifest, prepared)}
    write_json(location, plan)
    print(location)


if __name__ == "__main__":
    main()
