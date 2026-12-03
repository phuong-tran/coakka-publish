"""Write the lane manifest for the admitted Linux ARM64 release packages."""

import argparse
from pathlib import Path

from release_controls import sha, write_json
from run import NATIVE_SHA, require


def files(*paths):
    return {str(path.resolve(strict=True)): sha(path) for path in paths}


def native(core, *adapters):
    require(sha(core) == NATIVE_SHA, f"Core hash differs in {core}")
    return files(core, *adapters)


def connector(argv, libraries, modules, *, warmup=5, env=None, exit_codes=None, startup=None):
    # Preserve the venv entry path so Python finds its pyvenv.cfg. The runner
    # separately resolves the mapped interpreter and compares its hash.
    executable = Path(argv[0]).absolute()
    return {
        "argv": [str(executable), *(str(argument) for argument in argv[1:])],
        "exe_sha256": sha(executable),
        "native": libraries,
        "required_loaded_files": modules,
        "warmup_seconds": warmup,
        "ready_marker": "coakka-runtime-info=",
        "shutdown_marker": "benchmark-shutdown=pass",
        "expected_startup": startup or [],
        "env": env or {},
        "exit_codes": exit_codes or [0],
    }


def python_lane(stage):
    python = stage / "python"
    package, = (python / "venv/lib").glob("python*/site-packages/coakka_http")
    core = package / "native/libcoakka_http_host.so.2.3.0"
    adapter, = (package / "native").glob("*.abi3.so")
    source = python / "server.py"
    return connector(
        [python / "venv/bin/python", "-I", "-B", "-u", source, "{port}"],
        native(core, adapter),
        files(source, package / "__init__.py"),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("node", type=Path, nargs="?")
    parser.add_argument("bun", type=Path, nargs="?")
    parser.add_argument("java", type=Path, nargs="?")
    parser.add_argument("--python-only", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    if args.python_only:
        if any((args.node, args.bun, args.java)):
            parser.error("--python-only takes only the fixture root")
        stage = root / "python-release-host"
        write_json(stage / "lanes.json", {"python-coakka": python_lane(stage)})
        return
    if not all((args.node, args.bun, args.java)):
        parser.error("the full connector group requires node, bun and java paths")
    stage = root / "release-hosts"
    inputs = root / "inputs"
    lanes = {}
    for engine, executable in (("node", args.node), ("bun", args.bun)):
        application = stage / engine
        source = application / "server.mjs"
        package = application / "node_modules" / f"coakka-http-runtime-{engine}"
        platform = package / "platforms/linux-arm64"
        images = platform / "native"
        core = images / "libcoakka_http_host.so.1"
        adapters = sorted(path for path in images.iterdir() if path != core)
        lanes[f"{engine}-coakka"] = connector(
            [executable, source, "{port}"],
            native(core, *adapters),
            files(source, package / "src/index.mjs", platform / "src/index.mjs"),
        )
    lanes["python-coakka"] = python_lane(stage)
    go = stage / "go-fixed"
    lanes["go-coakka"] = connector(
        [go, "coakka", "{port}"],
        native(root / "sdk/lib/libcoakka_http_host.so.2.3.0"),
        files(go),
        env={"COAKKA_BENCH_CPU_POLICY": "auto", "GOMAXPROCS": "2"},
        startup=["identity-module-version=v2.3.1"],
    )
    jvm = stage / "jvm"
    core = jvm / "native/libcoakka_http_host.so"
    adapter = jvm / "native/libcoakka_http_jvm.so"
    jar = inputs / "coakka-http-runtime-jvm-2.3.1.jar"
    stdlib = inputs / "kotlin-stdlib-2.3.10.jar"
    classes = jvm / "classes"
    lanes["kotlin-coakka"] = connector(
        [args.java, "-XX:ActiveProcessorCount=2", f"-Dcoakka.http.host.path={core}",
         f"-Dcoakka.http.bridge.path={adapter}", "-cp", f"{classes}:{jar}:{stdlib}",
         "FixedServer", "{port}"],
        native(core, adapter),
        files(jar, classes / "FixedServer.class"),
        warmup=30,
        exit_codes=[0, 143],
    )
    write_json(stage / "lanes.json", lanes)


if __name__ == "__main__":
    main()
