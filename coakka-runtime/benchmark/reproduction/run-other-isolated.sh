#!/usr/bin/env bash
set -euo pipefail

script=$(realpath "$0")
runner=$(dirname "$script")/run_app_other.py

if [[ ${1:-} == --enter ]]; then
  test "$EUID" -eq 0
  shift
  benchmark_user=$1
  host_namespace=$2
  shift 2
  test "$(readlink /proc/self/ns/net)" != "$host_namespace"
  ip link set lo up
  # Keep application processes under the caller's account and leave the
  # anonymous namespace to be reclaimed when the last process exits.
  exec /usr/sbin/runuser --user "$benchmark_user" -- env \
    "COAKKA_BENCH_HOST_NETNS=$host_namespace" python3 -B "$runner" "$@"
fi

test "$EUID" -ne 0
exec sudo -n unshare --net -- bash "$script" --enter \
  "$(id -un)" "$(readlink /proc/self/ns/net)" "$@"
