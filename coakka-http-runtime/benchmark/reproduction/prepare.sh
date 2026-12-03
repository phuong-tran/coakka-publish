#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

sdk_name=coakka-http-runtime-native-2.3.0-linux-aarch64.tar.gz
sdk_sha=0a80c7b43af2220d6cfaeae73e334df93baa70c299d57232b3a476df556b4a95
commit=11d25e49ac9df27bdb4050887df875b18318217f
url="https://raw.githubusercontent.com/phuong-tran/coakka-publish/${commit}/coakka-http-runtime/native/releases/2.3.0/${sdk_name}"
[[ $# -le 1 ]] || { echo "usage: bash prepare.sh [SDK-archive]" >&2; exit 2; }
[[ ! -e sdk && ! -e build ]] || { echo "use a fresh reproduction directory" >&2; exit 2; }
stage="$(mktemp -d "$PWD/.sdk-intake.XXXXXXXX")"
trap 'rm -rf -- "$stage"' EXIT
trap 'exit 130' HUP INT TERM

archive="${1:-$stage/$sdk_name}"
if [[ $# -eq 0 ]]; then
  curl --proto '=https' --fail --location --silent --show-error --max-time 90 \
    --output "$archive" "$url"
fi
printf '%s  %s\n' "$sdk_sha" "$archive" | sha256sum -c
mkdir "$stage/sdk"
tar --no-same-owner --no-same-permissions -xzf "$archive" -C "$stage/sdk"
mv "$stage/sdk" sdk
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DCMAKE_PREFIX_PATH="$PWD/sdk"
cmake --build build -j 2
