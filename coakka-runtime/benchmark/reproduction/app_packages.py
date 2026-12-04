"""Installation of pinned public benchmark packages before load."""

import hashlib
import json
import os
import shutil
import subprocess
import tarfile
import zipfile
from pathlib import Path, PurePosixPath


def sha256(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def checked_member(name, prefix=None):
    member = PurePosixPath(name)
    require(not member.is_absolute() and ".." not in member.parts, f"Unsafe package path {name}")
    if prefix is not None:
        require(member.parts and member.parts[0] == prefix, f"Unexpected package path {name}")
        member = PurePosixPath(*member.parts[1:])
    return member


def copy_member(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("xb") as output:
        shutil.copyfileobj(source, output)


def npm(lane, kind, descriptor):
    package_name = f"coakka-runtime-{kind}"
    directory = lane / "node_modules" / package_name
    files = {}
    with tarfile.open(lane / descriptor["archive"]) as archive:
        members = archive.getmembers()
        require(len(members) < 1000 and sum(member.size for member in members) < 128 * 1024**2, "Excess npm package size")
        for member in members:
            name = checked_member(member.name, "package")
            if member.isdir():
                continue
            require(member.isfile(), f"Unexpected npm member type {member.name}")
            with archive.extractfile(member) as source:
                copy_member(source, directory / name)
            (directory / name).chmod(member.mode & 0o777)
            files[str(name)] = sha256(directory / name)
    metadata = json.loads((directory / "package.json").read_text())
    require(metadata["name"] == package_name and metadata["version"] == descriptor["connector_version"], "Wrong npm coordinate")
    exports = metadata.get("exports", {})
    module = exports.get(".") if isinstance(exports, dict) and "." in exports else exports
    while isinstance(module, dict):
        module = module.get("import", module.get("default"))
    module = module or metadata.get("module") or metadata["main"]
    module = str(checked_member(module))
    manifest = json.loads((directory / "native-manifest.json").read_text())["targets"]["linux-aarch64"]
    for role in ("runtime", "bridge", "values"):
        expected = next(image for image in descriptor["images"] if f".{role}." in image["path_field"])
        native = manifest[role]
        require(native["sha256"] == expected["sha256"], f"Npm {role} lock differs")
        require(files["native/linux-aarch64/" + native["file"]] == native["sha256"], f"Npm {role} bytes differ")
    (lane / "inputs.json").write_text(json.dumps({"packages": {kind: {"files": files}}}, indent=2) + "\n")
    return {"module_sha256": files[module]}


def python(lane, descriptor):
    site = lane / "site-packages"
    with zipfile.ZipFile(lane / descriptor["archive"]) as archive:
        members = archive.infolist()
        require(len(members) < 1000 and sum(member.file_size for member in members) < 128 * 1024**2,
                "Excess wheel size")
        for member in members:
            name = checked_member(member.filename)
            if member.is_dir():
                continue
            with archive.open(member) as source:
                copy_member(source, site / name)
    return {}


def go(lane, descriptor):
    compiler = Path(descriptor["compiler"])
    cache = lane / "cache"
    temporary = cache / "tmp"
    temporary.mkdir(parents=True, exist_ok=True)
    env = {
        "PATH": str(compiler.parent) + ":/usr/bin:/bin",
        "GOTOOLCHAIN": "local",
        "GOWORK": "off",
        "CGO_ENABLED": "1",
        "CC": "/usr/bin/clang-19",
        "GOPROXY": (lane / "proxy").as_uri(),
        "GOSUMDB": "off",
        "GOCACHE": str(cache / "build"),
        "GOMODCACHE": str(cache / "mod"),
        "GOPATH": str(cache / "path"),
        "GOTMPDIR": str(temporary),
        "TMPDIR": str(temporary),
    }
    if "HOME" in os.environ:
        env["HOME"] = os.environ["HOME"]

    def invoke(*args):
        return subprocess.check_output([str(compiler), *map(str, args)], env=env, cwd=lane / "app", timeout=400, text=True)

    version = invoke("version").strip()
    require("go1.26.3 linux/arm64" in version, f"Unexpected Go toolchain {version}")
    module = json.loads(invoke("mod", "download", "-json", descriptor["module"]))
    require(module["Sum"] == descriptor["module_sum"], "Public Go module h1 differs")
    require(module["GoModSum"] == descriptor["module_go_mod_sum"], "Public Go go.mod h1 differs")
    require(sha256(Path(module["Zip"])) == descriptor["archive_sha256"], "Go module proxy bytes differ")
    executable = lane / "go-service"
    invoke("build", "-trimpath", "-ldflags=-s -w", "-o", executable, "./service")
    return {"go_binary_sha256": sha256(executable), "go_version": version, "go_module": module}
