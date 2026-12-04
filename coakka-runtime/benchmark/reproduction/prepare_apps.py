#!/usr/bin/env python3
"""Build or install the pinned public Runtime service fixtures."""

import argparse
from copy import deepcopy
import json
from pathlib import Path
import shutil
from urllib.request import urlopen

import app_packages
import run

SOURCE = run.ROOT / "apps"
GO_INPUTS = {
    "mod": "572e5e1d7328b4bba7dd5ca5b116c865c992909b87f1dd688c12e5492449e54d",
    "zip": "bc0e6fa1189b091ad215adfcf8d2db02a611b50351aa9079391f9fdc76ac3eaa",
}
GO_PROXY_BASE = "https://proxy.golang.org"
GO_RELEASE = "github.com/phuong-tran/coakka-runtime-go/v3/@v/v3.3.1"


def fetch(url, path, expected):
    run.require(url.startswith("https://"), "package download requires HTTPS")
    path.parent.mkdir(parents=True, exist_ok=True)
    with urlopen(url, timeout=45) as source, path.open("xb") as output:
        count = 0
        while chunk := source.read(1024 * 1024):
            count += len(chunk)
            run.require(count <= 128 * 1024**2, "package exceeds staging bound")
            output.write(chunk)
    if expected is not None:
        run.require(run.digest(path) == expected, f"downloaded package digest differs: {path.name}")


def prepare(name, descriptor, target, engine):
    directory = target / name
    if name in ("go", "python"):
        shutil.copytree(SOURCE / name, directory)
    else:
        # Node and Bun share the same fixture source. Each lane still resolves
        # its own installed connector and verifies the actual mapped images.
        directory.mkdir()
        shutil.copyfile(SOURCE / "service.mjs", directory / "service.mjs")
    if name == "go":
        compiler = str(Path(engine).resolve(strict=True))
        descriptor["compiler"] = compiler
        proxy = directory / "proxy"
        info = proxy / f"{GO_RELEASE}.info"
        fetch(f"{GO_PROXY_BASE}/{GO_RELEASE}.info", info, None)
        release = json.loads(info.read_text())
        # Go can re-encode the proxy's JSON. Check the release coordinates
        # and source revision here, and verify exact bytes for module inputs.
        run.require(release["Version"] == "v3.3.1"
                    and release["Origin"]["Hash"] == "2fbd436c31a0901777e2e0a848944d01de65c867",
                    "Go proxy metadata selects a different release")
        for suffix, expected in GO_INPUTS.items():
            relative = f"{GO_RELEASE}.{suffix}"
            fetch(f"{GO_PROXY_BASE}/{relative}", proxy / relative, expected)
        receipt = app_packages.go(directory, descriptor)
    elif name == "python":
        archive = descriptor["archive"]
        with urlopen("https://pypi.org/pypi/coakka-v2-connector/3.3.1/json", timeout=20) as source:
            metadata = json.load(source)
        files = [item for item in metadata["urls"] if item["filename"] == archive]
        run.require(len(files) == 1 and files[0]["digests"]["sha256"] == descriptor["archive_sha256"],
                    "the published wheel identity differs")
        fetch(files[0]["url"], directory / archive, descriptor["archive_sha256"])
        receipt = app_packages.python(directory, descriptor)
    else:
        package = f"coakka-runtime-{name}"
        executable = Path(engine).resolve(strict=True)
        expected = descriptor["images"][0]["sha256"]
        run.require(run.digest(executable) == expected, f"{name} benchmark needs the pinned tool binary")
        descriptor["argv"][0] = str(executable)
        archive = descriptor["archive"]
        fetch(f"https://registry.npmjs.org/{package}/-/{archive}", directory / archive,
              descriptor["archive_sha256"])
        receipt = app_packages.npm(directory, name, descriptor)
    receipt.update(lane=name, archive_sha256=descriptor["archive_sha256"])
    run.save(target / f"{name}-prepared.json", receipt)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lane", choices=("go", "python", "node", "bun"))
    parser.add_argument("--engine", type=Path, help="override the path to the pinned Go, Node or Bun executable")
    args = parser.parse_args()
    plan = json.loads((SOURCE / "plan.json").read_text())
    lane = args.lane
    engine = args.engine or shutil.which(lane)
    if lane != "python" and engine is None:
        parser.error("install the fixture toolchain or pass its executable path")
    app_root = run.ROOT / "build" / "apps"
    run.require((run.ROOT / "service-inputs.json").is_file(), "first run prepare.py")
    app_root.mkdir(exist_ok=True)
    target = app_root / lane
    target.mkdir()
    try:
        descriptor = deepcopy(plan["lanes"][lane])
        prepare(lane, descriptor, target, engine)
        plan["lanes"] = {lane: descriptor}
        run.save(target / "descriptor.json", plan)
    except BaseException:
        shutil.rmtree(target)
        raise
    print(target / "descriptor.json")


if __name__ == "__main__":
    main()
