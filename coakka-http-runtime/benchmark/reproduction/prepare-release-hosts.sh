#!/usr/bin/env bash
# Build only the published HTTP 2.3.1 app-host fixtures under a campaign root.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fixture="$root"
inputs="$root/inputs"
sdk="$root/sdk"
python="${BENCHMARK_PYTHON:-/usr/bin/python3.13}"
wheel=coakka_http_runtime_python-2.3.1-cp311-abi3-manylinux_2_28_aarch64.whl

prepare_python() {
  mkdir "$stage/python"
  cp "$fixture/fixtures/python/server.py" "$stage/python/"
  "$python" -m venv "$stage/python/venv"
  "$stage/python/venv/bin/python" -m pip --disable-pip-version-check --no-cache-dir install \
    --no-index --no-deps "$inputs/$wheel"
}

if [[ $# = 1 && $1 = --python-only ]]; then
  stage="$root/python-release-host"
  python3 -B "$fixture/fetch-app-inputs.py" --package "$wheel"
elif [[ $# = 0 ]]; then
  stage="$root/release-hosts"
  : "${BENCHMARK_GO:?set BENCHMARK_GO to the Pi Go 1.26.3 executable}"
  : "${BENCHMARK_NODE:?set BENCHMARK_NODE to the Pi Node 22 executable}"
  : "${BENCHMARK_BUN:?set BENCHMARK_BUN to the Pi Bun 1.4.2 executable}"
  java="${BENCHMARK_JAVA:-/usr/lib/jvm/java-21-openjdk-arm64/bin/java}"
  test "$("$BENCHMARK_GO" env GOVERSION)" = go1.26.3
  test "$("$BENCHMARK_BUN" --version)" = 1.4.2
  python3 -B "$fixture/fetch-app-inputs.py"
  (cd "$inputs" && sha256sum --strict --check "$fixture/inputs.sha256")
else
  echo "usage: bash prepare-release-hosts.sh [--python-only]" >&2
  exit 2
fi

mkdir "$stage"
mkdir "$stage/tmp"
export TMPDIR="$stage/tmp"
trap 'rmdir "$stage/tmp" 2>/dev/null || true' EXIT

if [[ $# = 1 ]]; then
  prepare_python
  "$python" --version
  "$python" -B "$fixture/release_lanes.py" "$root" --python-only
  exit 0
fi
for host in node bun; do
  package="coakka-http-runtime-$host"
  native="$stage/$host/node_modules/$package"
  mkdir -p "$native"
  tar -xzf "$inputs/$package-2.3.1.tgz" -C "$native" --strip-components=1
  cp "$fixture/fixtures/$host/server.mjs" "$stage/$host/"
done

prepare_python

mkdir -p "$stage/jvm/classes"
unzip -q "$inputs/coakka-http-runtime-jvm-2.3.1-linux-aarch64.zip" -d "$stage/jvm"
java_root="$(dirname "$(realpath "$java")")"
jvm_classpath="$inputs/coakka-http-runtime-jvm-2.3.1.jar:$inputs/kotlin-stdlib-2.3.10.jar"
"$java_root/javac" -Xlint:all -Werror -cp "$jvm_classpath" \
  -d "$stage/jvm/classes" "$fixture/fixtures/jvm/FixedServer.java"

cp -R "$fixture/fixtures/go-app" "$stage/"
export GOCACHE="$stage/go-build"
export GOMODCACHE="$stage/go-mod"
export GOTOOLCHAIN=local
export CGO_ENABLED=1
export CGO_CFLAGS="-I$sdk/include"
export CGO_LDFLAGS="-L$sdk/lib -Wl,-rpath,$sdk/lib"
(
  cd "$stage/go-app"
  "$BENCHMARK_GO" mod download
  "$BENCHMARK_GO" build -mod=readonly -o "$stage/go-fixed" .
)
"$BENCHMARK_GO" version -m "$stage/go-fixed"
"$BENCHMARK_NODE" --version
"$BENCHMARK_BUN" --version
"$python" --version
"$java" -version

"$python" -B "$fixture/release_lanes.py" "$root" "$BENCHMARK_NODE" "$BENCHMARK_BUN" "$java"
