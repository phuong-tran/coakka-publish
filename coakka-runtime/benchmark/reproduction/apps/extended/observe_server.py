#!/usr/bin/env python3
"""Normalize cold phase records and prove which process loaded the sealed images."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

TAURI_A11Y_STARTUP = "SpiRegistry daemon is running with well-known name - org.a11y.atspi.Registry"


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def mappings(pid):
    mapped = {}
    for row in (Path("/proc") / str(pid) / "maps").read_text().splitlines():
        fields = row.split(maxsplit=5)
        if len(fields) == 6 and "x" in fields[1] and fields[5].startswith("/"):
            major, minor = (int(value, 16) for value in fields[3].split(":"))
            mapped.setdefault(Path(fields[5]), set()).add((major, minor, int(fields[4])))
    return mapped


def executable(pid):
    return (Path("/proc") / str(pid) / "exe").resolve(strict=True)


def find_electron(exe, core):
    candidates = []
    for path in Path("/proc").iterdir():
        if not path.name.isdecimal():
            continue
        pid = int(path.name)
        try:
            if os.getpgid(pid) == os.getpgrp() and executable(pid) == exe and core in mappings(pid):
                candidates.append(pid)
        except (FileNotFoundError, PermissionError, ProcessLookupError):
            continue
    check(len(candidates) == 1, "expected exactly one Electron main process in the owned group")
    return candidates[0]


def same_files(files, mapped):
    for name, row in files.items():
        path = Path(row["path"]).resolve(strict=True)
        check(digest(path) == row["sha256"], f"sealed image differs: {name}")
        if name in ("native", "bridge", "values", "mojo_runtime"):
            equivalents = {member for member in mapped
                           if member.name.removesuffix(" (deleted)") == path.name}
            stat = path.stat()
            expected = {(os.major(stat.st_dev), os.minor(stat.st_dev), stat.st_ino)}
            check(equivalents == {path} and mapped[path] == expected, f"loaded image differs: {name}")


def compiled_facts(report, conf):
    identity = report["identity"]
    for key, expected in conf["proof"].items():
        check(identity[key] == expected, f"running compiled source differs: {key}")
    check(identity["core_commit"] == conf["core_commit"] and identity["abi"] == conf["core_abi"],
          "running Core identity differs")
    if conf["lane"] == "rust":
        check(identity["executable"] == conf["files"]["executable"]["path"]
              and identity["core"] == conf["files"]["native"]["path"], "Rust reported image paths differ")
    facts = report["effective"]
    check(facts["selected_cpus"] == [0, 1] and facts["connection_mode"] == 3
          and facts["configured_connection_fields"] == 0 and facts["queue_capacity"] == 256
          and facts["monitor"] is False and facts["security_mode"] == 0
          and facts["request_mode"] == 2 and facts["response_mode"] == 2
          and facts["remote_batch_max_calls"] == 8, "running default Core profile differs")


def electron_facts(report, conf):
    identity = report["identity"]
    fields = (("executable", "executable", "executableSha256"),
              ("entry", "entry", "entrySha256"), ("electron_module", "modulePath", "moduleSha256"),
              ("node_module", "nodeModule", "nodeModuleSha256"))
    for field, path_key, sha_key in fields:
        expected = conf["files"][field]
        check(identity[path_key] == expected["path"] and identity[sha_key] == expected["sha256"],
              f"running Electron source differs: {field}")
    expected_mappings = {conf["files"][name]["path"]: conf["files"][name]["sha256"]
                         for name in ("native", "bridge", "values")}
    check({image["path"]: image["sha256"] for image in identity["loaded"]} == expected_mappings,
          "Electron mapped native components differ")


def observe_ready(row, child, conf, port):
    lane = conf["lane"]
    exe = Path(conf["files"]["executable"]["path"]).resolve(strict=True)
    core = Path(conf["files"]["native"]["path"]).resolve(strict=True)
    if lane == "tauri":
        fields = row["fields"]
        pid, actual_port = fields["pid"], fields["port"]
        check(fields["archive"] == conf["proof"]["archive"] and fields["role"] == "server",
              "Tauri running source archive receipt differs")
        facts = fields["core"]
        check(facts["commit"] == conf["core_commit"] and facts["abi"] == conf["core_abi"]
              and facts["selectedCpuIds"] == [0, 1] and facts["connectionMode"] == 3
              and facts["monitorEnabled"] is False and facts["queueCapacity"] == 256
              and facts["requestMode"] == 2 and facts["responseMode"] == 2,
              "Tauri running Core profile differs")
    elif lane == "electron":
        pid, actual_port = find_electron(exe, core), row["port"]
        electron_facts(row, conf)
    else:
        pid, actual_port = child.pid, row["port"]
        compiled_facts(row, conf)
    check(type(pid) is int and pid > 1 and os.getpgid(pid) == os.getpgrp()
          and actual_port == port and executable(pid) == exe, "running server process differs")
    check(os.sched_getaffinity(pid) == {0, 1}, "running server CPU budget differs")
    files = conf["files"]
    check(digest(Path("/proc") / str(pid) / "exe") == files["executable"]["sha256"],
          "running server executable bytes differ")
    same_files(files, mappings(pid))
    return {"control_schema": 1, "phase": "ready", "pid": pid, "port": port,
            "identity": {"files": files, "build_seal": conf["seal"], "inputs": conf["input"]},
            "host_report": row}


def control_rows(child, conf, port):
    ready, stopped = False, False
    for line in child.stdout:
        if conf["lane"] == "tauri" and line.strip() == TAURI_A11Y_STARTUP:
            print(line.rstrip(), file=sys.stderr, flush=True)
            continue
        row = json.loads(line)
        check(row["control_schema"] == 1, "unsupported server control schema")
        if not ready and row["phase"] == "ready":
            row = observe_ready(row, child, conf, port)
            ready = True
        elif ready and not stopped and row["phase"] == "stopped":
            if conf["lane"] == "tauri":
                row["delivered"] = row["fields"]["delivered"]
            check(type(row["delivered"]) is int and row["delivered"] >= 0, "invalid delivered count")
            stopped = True
        else:
            raise RuntimeError("unexpected server control phase")
        print(json.dumps(row, separators=(",", ":")), flush=True)
    check(ready and stopped, "server phase receipt incomplete")


def main():
    configuration, run, port, *argv = sys.argv[1:]
    conf = json.loads(Path(configuration).read_bytes())
    run_dir = Path(run).resolve(strict=True)
    env = dict(os.environ)
    if conf["lane"] in ("electron", "tauri"):
        scratch = run_dir / "server-scratch"
        scratch.mkdir(mode=0o700)
        env.update(TMPDIR=str(scratch), TMP=str(scratch), TEMP=str(scratch), XDG_RUNTIME_DIR=str(scratch))
    # Keep the worker in the runner's process group. The child owns stdin.
    with subprocess.Popen(argv, env=env, stdout=subprocess.PIPE, text=True) as child:
        try:
            control_rows(child, conf, int(port))
        except BaseException:
            if child.poll() is None:
                child.terminate()
            raise
        check(child.wait(timeout=10) == 0, "server exited unsuccessfully")


if __name__ == "__main__":
    main()
