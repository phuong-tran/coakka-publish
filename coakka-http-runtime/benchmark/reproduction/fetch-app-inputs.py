#!/usr/bin/env python3
"""Fetch the pinned HTTP app-host inputs from their public distributions."""

import argparse
import json
from pathlib import Path
from urllib.request import urlopen

from release_controls import sha

MAVEN = "https://repo.maven.apache.org/maven2"
HTTP_JVM = f"{MAVEN}/io/github/phuong-tran/coakka/coakka-http-runtime-jvm/2.3.1"
PUBLIC_PIN = "11d25e49ac9df27bdb4050887df875b18318217f"
SDK_RELEASE = f"https://raw.githubusercontent.com/phuong-tran/coakka-publish/{PUBLIC_PIN}/coakka-http-runtime/native/releases/2.3.0"
ROOT = Path(__file__).resolve().parent


def download_link(name, digest):
    if name.endswith(".whl"):
        with urlopen("https://pypi.org/pypi/coakka-http-runtime-python/2.3.1/json", timeout=20) as source:
            release = json.load(source)
        matching = [item["url"] for item in release["urls"]
                    if item["filename"] == name and item["digests"]["sha256"] == digest]
        if len(matching) != 1:
            raise RuntimeError("published Python wheel differs")
        return matching[0]
    if name.endswith(".tgz"):
        coordinate = name.removesuffix("-2.3.1.tgz")
        return f"https://registry.npmjs.org/{coordinate}/-/{name}"
    if name == "kotlin-stdlib-2.3.10.jar":
        return f"{MAVEN}/org/jetbrains/kotlin/kotlin-stdlib/2.3.10/{name}"
    if name.startswith("coakka-http-runtime-jvm-"):
        return f"{HTTP_JVM}/{name}"
    if name == "coakka-http-runtime-native-2.3.0-linux-aarch64.tar.gz":
        return f"{SDK_RELEASE}/{name}"
    raise ValueError(f"unknown package input: {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", help="fetch just this filename from inputs.sha256")
    args = parser.parse_args()
    entries = [row.split("  ", 1)
               for row in (ROOT / "inputs.sha256").read_text().splitlines()]
    if args.package:
        entries = [(digest, name) for digest, name in entries if name == args.package]
        if len(entries) != 1:
            parser.error(f"package must appear exactly once in inputs.sha256: {args.package}")
    target = ROOT / "inputs"
    target.mkdir(exist_ok=True)
    for digest, name in entries:
        if Path(name).name != name or name in ("", ".", ".."):
            raise ValueError(f"invalid package filename: {name}")
        destination = target / name
        if destination.exists():
            if sha(destination) != digest:
                raise RuntimeError(f"existing package differs: {name}")
            continue
        url = download_link(name, digest)
        if not url.startswith("https://"):
            raise RuntimeError("package download requires HTTPS")
        pending = target / (name + ".download")
        with pending.open("xb") as output:
            try:
                count = 0
                with urlopen(url, timeout=45) as source:
                    while chunk := source.read(1024 * 1024):
                        count += len(chunk)
                        if count > 128 * 1024**2:
                            raise RuntimeError("package exceeds staging bound")
                        output.write(chunk)
                output.close()
                if sha(pending) != digest:
                    raise RuntimeError(f"downloaded package differs: {name}")
                pending.rename(destination)
            finally:
                pending.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
