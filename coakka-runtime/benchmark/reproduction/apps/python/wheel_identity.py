# Verify the installed package against the wheel and locate its loaded images.
import hashlib
import os
from pathlib import Path
import sys
import zipfile


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def admit(wheel: Path, expected_sha256: str, site: Path) -> dict:
    if digest(wheel) != expected_sha256:
        raise ValueError("wheel hash differs from the independent seal")
    expected = {}
    with zipfile.ZipFile(wheel) as archive:
        for row in archive.infolist():
            if row.filename.startswith("coakka_v2_connector/"):
                path = site / row.filename
                if path.is_symlink() or not path.resolve(strict=True).is_relative_to(
                    site
                ):
                    raise ValueError("installed package escaped the selected site")
                expected[row.filename] = hashlib.sha256(archive.read(row)).hexdigest()
                if digest(path) != expected[row.filename]:
                    raise ValueError(
                        "installed package differs from the wheel: " + row.filename
                    )
    if len(expected) != 26:
        raise ValueError("unexpected managed/native package inventory")
    import coakka_v2_connector as coakka

    origin = Path(coakka.__file__).resolve(strict=True)
    if origin != site / "coakka_v2_connector/__init__.py":
        raise ValueError("import precedence selected another Python package")
    if coakka.COAKKA_V2_NATIVE_GIT_COMMIT != "16bdd692faf918d1a959c073ad20318392659f4b":
        raise ValueError("Python package selected a different Core source")
    return {
        "package": str(origin),
        "package_files": expected,
        "wheel_sha256": expected_sha256,
        "python": sys.version,
        "executable": sys.executable,
    }


def mapped_images(package: Path, library: Path) -> dict:
    """Check the images selected by the connector without loading extra copies."""
    package_native = package.parent / "native"
    adapters = list(package_native.glob("libcoakka_python_values.*"))
    if len(adapters) != 1:
        raise ValueError("one installed Python adapter is required")
    records = Path("/proc/self/maps").read_text().splitlines()
    observed = {}
    for role, image in (("core", library), ("adapter", adapters[0])):
        expected = image.resolve(strict=True)
        metadata = expected.stat()
        for line in records:
            fields = line.split(maxsplit=5)
            if len(fields) != 6 or "x" not in fields[1]:
                continue
            device = tuple(int(part, 16) for part in fields[3].split(":"))
            if (int(fields[4]) == metadata.st_ino
                    and device == (os.major(metadata.st_dev), os.minor(metadata.st_dev))
                    and Path(fields[5]) == expected):
                observed[role] = {"path": str(expected), "sha256": digest(expected)}
                break
        if role not in observed:
            raise ValueError(f"the connector did not map the selected {role} image")
    return observed
