#!/usr/bin/env python3
"""Build C#, Swift or JVM service fixtures against the public Runtime release."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
from urllib.request import urlopen

from constants import CORE_SHA, CORE_COMMIT, MAVEN_INPUTS, NUGET_SHA, SWIFT_REVISION

SOURCE = Path(__file__).resolve().parent
ROOT = SOURCE.parents[1]


def require(condition, explanation):
    if not condition:
        raise RuntimeError(explanation)


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def fetch(url, path, expected):
    with urlopen(url, timeout=60) as download, path.open("xb") as output:
        count = 0
        while chunk := download.read(1024 * 1024):
            count += len(chunk)
            require(count <= 128 * 1024**2, "package exceeds preparation bound")
            output.write(chunk)
    require(digest(path) == expected, f"{path.name} differs from the release pin")


def command(argv, *, env=None, cwd=None, timeout=360):
    subprocess.run(list(map(str, argv)), check=True, timeout=timeout, cwd=cwd, env=env)


def image(field, sha, hash_field=None):
    return {"path_field": field, "sha256": sha, "hash_field": hash_field}


def csharp(stage, args):
    dotnet = args.tool
    feed = stage / "feed"
    feed.mkdir()
    name = "coakka.runtime.3.3.1.nupkg"
    url = "https://api.nuget.org/v3-flatcontainer/coakka.runtime/3.3.1/" + name
    fetch(url, feed / name, NUGET_SHA)
    env = dict(os.environ, DOTNET_CLI_HOME=str(stage), NUGET_PACKAGES=str(stage / "nuget"),
               DOTNET_NOLOGO="1", DOTNET_CLI_TELEMETRY_OPTOUT="1",
               DOTNET_GENERATE_ASPNET_CERTIFICATE="false")
    project = stage / "Server.csproj"
    output = stage / "installed"
    command([dotnet, "restore", project, "-r", "linux-arm64", "--source", feed,
             "--source", "https://api.nuget.org/v3/index.json",
             "-p:NuGetAudit=false", "-p:SelfContained=false"], env=env)
    command([dotnet, "publish", project, "-c", "Release", "-r", "linux-arm64",
             "--no-self-contained", "--no-restore", "-p:UseSharedCompilation=false",
             "-o", output], env=env)
    fixture = output / "Server.dll"
    fixture_sha, dotnet_sha = digest(fixture), digest(dotnet)
    module_sha = digest(output / "CoAkka.Runtime.dll")
    return {
        "argv": [str(dotnet), str(fixture), "service", "{port}", "32"],
        "env": {"DOTNET_ROOT": str(dotnet.parent), "QUAL_FIXTURE_SHA256": fixture_sha,
                "QUAL_DOTNET_SHA256": dotnet_sha, "QUAL_IDENTITY_RECEIPT": "{run}/images.json"},
        "images": [
            image("identity.executable_path", fixture_sha, "identity.executable_sha256"),
            image("identity.process_path", dotnet_sha, "identity.process_sha256"),
            image("identity.module_path", module_sha, "identity.module_sha256"),
            image("identity.native_path", CORE_SHA, "identity.native_sha256"),
        ],
        "archive": name, "archive_sha256": NUGET_SHA,
    }


def swift(stage, args):
    swift = args.tool
    cache = args.cache or stage / "cache"
    # SwiftPM's native builder copies the package resource bundle as-is.
    # That bundle also carries release files for non-Linux targets.
    prefix = [swift, "build", "--package-path", stage, "--cache-path", cache,
              "--build-system", "native", "--configuration", "release"]
    command([swift, "package", "--package-path", stage, "--cache-path", cache, "resolve"])
    dependency = stage / ".build/checkouts/coakka-runtime-swift"
    revision = subprocess.check_output(
        ["git", "-C", str(dependency), "rev-parse", "HEAD"], text=True, timeout=15,
    ).strip()
    require(revision == SWIFT_REVISION, "Swift dependency selects a different release")
    command([*prefix, "--disable-automatic-resolution", "-j", "2", "-Xswiftc", "-use-ld=lld"])
    executable_dir = Path(subprocess.check_output(
        list(map(str, [*prefix, "--show-bin-path"])), text=True, timeout=30,
    ).strip())
    fixture = executable_dir / "Service"
    fixture_sha = digest(fixture)
    module_sha = digest(executable_dir / "libCoAkkaRuntime.so")
    lock = stage / "Package.resolved"
    return {
        "argv": [str(fixture), "{port}", "32"],
        "env": {"LD_LIBRARY_PATH": str(executable_dir), "QUAL_BINARY_SHA256": fixture_sha,
                "QUAL_MODULE_SHA256": module_sha, "QUAL_CORE_SHA256": CORE_SHA,
                "QUAL_IDENTITY_RECEIPT": "{run}/images.json"},
        "images": [
            image("identity.executable_path", fixture_sha, "identity.executable_sha256"),
            image("identity.module_path", module_sha, "identity.module_sha256"),
            image("identity.native_path", CORE_SHA, "identity.native_sha256"),
        ],
        "archive": f"coakka-runtime-swift v3.3.1 at {revision}, Package.resolved",
        "archive_sha256": digest(lock),
    }


def jvm(stage, args):
    java = args.tool
    inputs = stage / "inputs"
    inputs.mkdir()
    for name, (path, sha) in MAVEN_INPUTS.items():
        fetch("https://repo.maven.apache.org/maven2/" + path + "/" + name, inputs / name, sha)
    env = dict(os.environ, JAVA_HOME=str(java.parent.parent),
               GRADLE_USER_HOME=str(args.cache or stage / "gradle-home"))
    command([args.gradle, "--no-daemon", "--max-workers", "2",
             "-Pkotlin.compiler.execution.strategy=in-process", "jar"], cwd=stage, env=env)
    jar = inputs / "runtime-3.3.1.jar"
    fixture = stage / "build/libs/fixture.jar"
    classpath = os.pathsep.join(map(str, [fixture, *sorted(inputs.glob("*.jar"))]))
    return {
        "argv": [str(java), "-Duser.home={run}", "-cp", classpath,
                 "coakka.runtime.benchmark.JvmTcpFixture", "service", "{port}", "32"],
        "images": [
            image("jar", digest(jar)), image("fixture", digest(fixture)),
            image("core", CORE_SHA),
            image("bridge", "9907acfe6dfc6a41875eeda6e487fc76aae303888e60b462341ad42c159f8e4e"),
        ],
        "archive": jar.name, "archive_sha256": digest(jar),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lane", choices=("csharp", "swift", "jvm"))
    parser.add_argument("--tool", required=True, type=Path, help="path to dotnet, swift or java")
    parser.add_argument("--gradle", type=Path, help="Gradle executable for the JVM fixture")
    parser.add_argument("--cache", type=Path, help="optional SwiftPM or Gradle dependency cache")
    args = parser.parse_args()
    if args.lane == "jvm" and args.gradle is None:
        parser.error("the JVM fixture requires --gradle")
    args.tool = args.tool.absolute()
    require((ROOT / "service-inputs.json").is_file(), "build the native generator with prepare.py")
    stage = ROOT / "build" / "managed" / args.lane
    stage.parent.mkdir(exist_ok=True)
    shutil.copytree(SOURCE / args.lane, stage)
    build = {"csharp": csharp, "swift": swift, "jvm": jvm}[args.lane]
    lane = build(stage, args)
    lane.setdefault("env", {})
    lane.update(ready_port_field="port", delivered_field="delivered", core_commit=CORE_COMMIT)
    plan = json.loads((SOURCE.parent / "plan.json").read_text())
    plan["lanes"] = {args.lane: lane}
    location = stage / "descriptor.json"
    location.write_text(json.dumps(plan, indent=2) + "\n")
    print(location)


if __name__ == "__main__":
    main()
