#!/usr/bin/env python3
"""Admit and build the exact installed Zig source candidate on the Pi."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile

import support as observer

ROOT = Path(__file__).resolve().parent
ZIG = Path(os.environ["BENCHMARK_ZIG"]).resolve(strict=True)
ZIG_SHA = '6e2989a7efbd4e81acbacb6c6378e34340d8e88bb023b10c4a941021be55cdcb'
LOCK_SHA = '4247a4fa641cabb7163d95ef527b30caeda4df578308765a89054e4e34547a95'
NATIVE_SHA = '8d91a9b5c951908600c0a6a7ad0ab2e5e57b6310ab9be942c446e4eef79bebce'
PACKAGE = 'coakka-runtime-zig-3.3.1-source'
FILES = ("bench.zig", "prepare.py")


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def sources(package):
    return {file.relative_to(package).as_posix(): observer.digest(file)
            for file in sorted((package / 'src').iterdir()) if file.is_file() and not file.is_symlink()}


def source_hash(values):
    return hashlib.sha256(json.dumps(values, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def verify_sources(seal):
    package = Path(seal['package'])
    rows = sources(package)
    require(rows == seal['connector_sources'] and source_hash(rows) == seal['connector_sources_sha256'],
            'installed Zig source files differ')
    require(observer.digest(package / 'runtime-core-3.3.sdk-lock.json') == LOCK_SHA, 'SDK lock differs')


def capture(name, command, env, timeout=180):
    result = subprocess.run(list(map(str, command)), cwd=ROOT, env=env,
                            capture_output=True, text=True, timeout=timeout)
    build = ROOT / 'build-evidence'
    (build / (name + '.stdout')).write_text(result.stdout)
    (build / (name + '.stderr')).write_text(result.stderr)
    observer.save(build / (name + '.json'), {'command': list(map(str, command)), 'exit': result.returncode})
    if result.returncode:
        print(result.stderr, file=sys.stderr)
    result.check_returncode()
    return result.stdout


def main():
    require(os.uname().machine == 'aarch64' and 'Raspberry Pi 5' in Path('/proc/device-tree/model').read_text(), 'not physical Pi 5')
    require(observer.digest(ZIG) == ZIG_SHA, 'Zig executable differs')
    archive = ROOT / 'package' / (PACKAGE + '.tar.gz')
    expected = (ROOT / 'package.sha256').read_text().split()[0]
    require(observer.digest(archive) == expected, 'package archive differs')
    for name in ('build-evidence', 'package-input', 'scratch', 'installed'):
        (ROOT / name).mkdir(exist_ok=True)
    unpack = ROOT / 'package-input'
    with tarfile.open(archive) as stream:
        for item in stream.getmembers():
            path = Path(item.name)
            require(path.parts and path.parts[0] == PACKAGE and '..' not in path.parts
                    and (item.isfile() or item.isdir()), f'unexpected member {item.name}')
        stream.extractall(unpack, filter='data')
    package = unpack / PACKAGE
    inputs = {str(ROOT / file): observer.digest(ROOT / file) for file in FILES}
    rows = sources(package)
    combined = source_hash(rows)
    proof = ROOT / 'scratch/identity.zig'
    proof.write_text(f'pub const fixture = "{inputs[str(ROOT / "bench.zig")]}";\npub const connector = "{combined}";\n')
    env = observer.environment()
    env.update(TMPDIR=str(ROOT / 'scratch'), LC_ALL='C')
    capture('zig-version', [ZIG, 'version'], env)
    capture('package-verify', ['bash', package / 'scripts/verify-native-payload.sh'], env)
    core = package / 'native/linux-aarch64/libcoakka_runtime_v2.so'
    exe = ROOT / 'installed/bench'
    require(observer.digest(core) == observer.CORE_SHA, 'Core image differs')
    scratch_flags = ['--cache-dir', ROOT / 'scratch/cache', '--global-cache-dir', ROOT / 'scratch/global']
    capture('installed-build', [ZIG, 'build-exe', '-O', 'ReleaseSafe', '-fllvm', '-lc',
        '-cflags', '-std=c11', '-Wall', '-Wextra', '-Werror', '--', package / 'src/platform_bridge.c',
        '--dep', 'runtime', '--dep', 'identity', '-Mroot=' + str(ROOT / 'bench.zig'),
        '-O', 'ReleaseSafe', '-lc', '-Mruntime=' + str(package / 'src/runtime.zig'),
        '-Midentity=' + str(proof), '-femit-bin=' + str(exe), *scratch_flags], env)
    elf = capture('application-elf', ['readelf', '-W', '-h', '-d', exe], env)
    require(re.search(r'Machine:\s+AArch64', elf), 'consumer architecture differs')
    record = {'schema': 1, 'kind': 'installed Zig connector API', 'Core': observer.COMMIT,
        'Core_sha256': observer.CORE_SHA, 'native': NATIVE_SHA, 'zig_sha256': ZIG_SHA,
        'core': str(core), 'executable': str(exe), 'executable_sha256': observer.digest(exe),
        'archive': str(archive), 'archive_sha256': expected, 'package': str(package),
        'source_files': inputs, 'connector_sources': rows, 'connector_sources_sha256': combined,
        'adapter_source_sha256': rows['src/platform_bridge.c']}
    verify_sources(record)
    observer.save(ROOT / 'seal.json', record)


if __name__ == '__main__':
    main()
