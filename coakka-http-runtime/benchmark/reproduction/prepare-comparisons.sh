#!/usr/bin/env bash
# Build the selected fixture outside the network namespace and measured window.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
group="${1:-}"
case "$group" in
  go|js|python|jvm|csharp|swift) ;;
  *) echo "usage: bash prepare-comparisons.sh go|js|python|jvm|csharp|swift" >&2; exit 2 ;;
esac
test "$#" -eq 1
source_dir="$root/fixtures"
stage="$root/comparison-hosts/$group"
mkdir -p "$root/comparison-hosts"
mkdir "$stage"
mkdir "$stage/tmp"
export TMPDIR="$stage/tmp"
trap 'rmdir "$stage/tmp" 2>/dev/null || true' EXIT

case "$group" in
  go)
    go="${BENCHMARK_GO:-$(command -v go)}"
    test "$("$go" env GOVERSION)" = go1.26.3
    cp -R "$source_dir/legacy/go" "$stage/source"
    export GOCACHE="$stage/go-build" GOMODCACHE="$stage/go-mod" GOTOOLCHAIN=local
    (
      cd "$stage/source"
      for name in chi gin; do
        "$go" build -mod=readonly -o "$stage/$name-server" "./$name"
      done
    )
    python3 -B "$root/legacy_lanes.py" "$stage" "$group"
    ;;
  js)
    node="${BENCHMARK_NODE:-$(command -v node)}"
    bun="${BENCHMARK_BUN:-$(command -v bun)}"
    test "$("$node" --version)" = v22.23.3
    test "$("$bun" --version)" = 1.4.2
    cp "$source_dir/legacy/js/"{package.json,package-lock.json,server.mjs,bun-direct.mjs} "$stage/"
    # npm's lock records packages and integrity digests. Lifecycle scripts
    # are unnecessary for these pure-JavaScript fixtures.
    export PATH="$(dirname "$node"):$PATH"
    (cd "$stage" && npm ci --ignore-scripts --no-audit --no-fund --cache "$stage/npm-cache")
    python3 -B "$root/legacy_lanes.py" "$stage" "$group" "$node" "$bun"
    ;;
  python)
    python="${BENCHMARK_PYTHON:-$(command -v python3.13)}"
    cp "$source_dir/legacy/python/server.py" "$stage/"
    "$python" -m venv "$stage/venv"
    pip=("$stage/venv/bin/python" -m pip --disable-pip-version-check --no-cache-dir)
    mkdir "$stage/wheels"
    "${pip[@]}" download --no-deps --only-binary=:all: --require-hashes \
      --dest "$stage/wheels" -r "$source_dir/legacy/python/requirements.lock"
    (cd "$stage/wheels" && sha256sum --strict --check "$source_dir/legacy/python/wheels-linux-aarch64.sha256")
    "${pip[@]}" install --no-index --no-deps --find-links "$stage/wheels" \
      --require-hashes -r "$source_dir/legacy/python/requirements.lock"
    "${pip[@]}" check
    python3 -B "$root/legacy_lanes.py" "$stage" "$group"
    ;;
  jvm)
    java="${BENCHMARK_JAVA:-$(command -v java)}"
    gradle="${BENCHMARK_GRADLE:-$(command -v gradle)}"
    export JAVA_HOME="$(dirname "$(dirname "$(realpath "$java")")")"
    export GRADLE_USER_HOME="${BENCHMARK_GRADLE_HOME:-$stage/gradle-home}"
    cp -R "$source_dir/legacy/jvm" "$stage/source"
    "$gradle" --no-daemon --max-workers 2 -p "$stage/source" \
      "-PsampleBuildDir=$stage" -Pkotlin.compiler.execution.strategy=in-process stage
    for lock in "$stage/source/locks/"*-dependencies.txt; do
      cmp "$lock" "$stage/$(basename "$lock")"
    done
    (cd "$stage/deps" && sha256sum --strict --check "$stage/source/locks/jars.sha256")
    python3 -B "$root/legacy_lanes.py" "$stage" "$group" "$java"
    ;;
  csharp)
    dotnet="${BENCHMARK_DOTNET:-$(command -v dotnet)}"
    runtime="${BENCHMARK_DOTNET_RUN:-$dotnet}"
    export DOTNET_CLI_HOME="$stage" NUGET_PACKAGES="$stage/nuget"
    export DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_GENERATE_ASPNET_CERTIFICATE=false
    mkdir "$stage/feed"
    package="$stage/feed/coakka.http.runtime.2.3.1.nupkg"
    curl --fail --silent --show-error --location --proto '=https' --max-time 120 \
      -o "$package" https://api.nuget.org/v3-flatcontainer/coakka.http.runtime/2.3.1/coakka.http.runtime.2.3.1.nupkg
    printf '%s  %s\n' e23e13c30b9ea9a92c900ab48831849b1474f5a3879dc04270955f3a3fc0bef4 "$package" |
      sha256sum --strict --check
    for variant in coakka kestrel; do
      project="$stage/$variant-project"
      cp -R "$source_dir/csharp/$variant" "$project"
      "$dotnet" restore "$project/Server.csproj" -r linux-arm64 --source "$stage/feed" \
        --source https://api.nuget.org/v3/index.json -p:NuGetAudit=false -p:SelfContained=false
      "$dotnet" publish "$project/Server.csproj" -c Release -r linux-arm64 \
        --no-self-contained --no-restore -p:UseSharedCompilation=false -o "$stage/$variant"
    done
    python3 -B "$root/managed_lanes.py" "$group" "$stage" --dotnet "$runtime"
    ;;
  swift)
    swift="${BENCHMARK_SWIFT:-$(command -v swift)}"
    "$swift" --version | head -n 1
    cache="${BENCHMARK_SWIFT_CACHE:-$stage/cache}"
    mkdir -p "$cache"
    export SWIFTPM_MODULECACHE_OVERRIDE="$stage/clang-cache"
    for variant in coakka vapor hummingbird; do
      project="$stage/$variant"
      test "$variant" = coakka || project="$project-app"
      cp -R "$source_dir/swift/$variant" "$project"
      "$swift" build --package-path "$project" --cache-path "$cache" \
        --disable-automatic-resolution -j 2 --configuration release -Xswiftc -use-ld=lld
      cmp "$source_dir/swift/$variant/Package.resolved" "$project/Package.resolved"
      bin="$("$swift" build --package-path "$project" --configuration release --show-bin-path)"
      ln -s "$bin/Server" "$project/executable"
    done
    ln -s "$stage/coakka/.build/checkouts/coakka-http-runtime-swift/Native/linux-arm64" "$stage/coakka/installed-native"
    python3 -B "$root/managed_lanes.py" "$group" "$stage"
    ;;
esac
