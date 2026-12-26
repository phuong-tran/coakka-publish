#!/usr/bin/env bash
# Choose the exact lane order and warm-up profile from the published campaign.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$root"
if [[ $# -lt 2 || $# -gt 3 || ( $# -eq 3 && "$3" != --check && "$3" != --additional ) ]]; then
  echo "usage: bash run-comparison.sh PROFILE OUTPUT [--check | --additional]" >&2
  exit 2
fi

profile="$1"
output="$2"
mode=(--same-connections)
case "$profile" in
  go) prepared=go; lanes=(go-coakka go-chi go-gin) ;;
  node) prepared=js; lanes=(node-coakka node-express node-fastify) ;;
  bun) prepared=js; lanes=(bun-coakka bun-elysia bun-hono) ;;
  bun-pair) prepared=js; lanes=(bun-coakka bun-direct) ;;
  js-cpu)
    prepared=js
    mode=(--middle-10-seconds)
    lanes=(node-coakka node-fastify bun-coakka bun-direct)
    ;;
  python) prepared=python; lanes=(python-coakka python-fastapi python-starlette) ;;
  jvm)
    prepared=jvm
    lanes=(kotlin-coakka jvm-tomcat-direct kotlin-jetty kotlin-undertow kotlin-vertx kotlin-webflux kotlin-mvc-tomcat)
    ;;
  jvm-warmup)
    prepared=jvm
    mode+=(--rounds 1 --warmup-seconds 40)
    lanes=(kotlin-coakka jvm-tomcat-direct kotlin-jetty kotlin-undertow kotlin-vertx kotlin-webflux kotlin-mvc-tomcat)
    ;;
  csharp) prepared=csharp; lanes=(csharp-coakka csharp-kestrel) ;;
  swift) prepared=swift; lanes=(swift-coakka swift-vapor swift-hummingbird) ;;
  *) echo "unknown comparison profile: $profile" >&2; exit 2 ;;
esac

if [[ ${3:-} = --additional ]]; then
  mode+=(--rounds 2)
  case "$profile" in
    bun-pair) lanes=(bun-coakka) ;;
    js-cpu) lanes=(bun-coakka node-coakka) ;;
    python) lanes=(python-coakka) ;;
    *) echo "No additional rounds scheduled for $profile" >&2; exit 2 ;;
  esac
fi

plan="$(mktemp "$root/comparison-hosts/.plan.XXXXXXXX")"
trap 'rm -f -- "$plan"' EXIT
trap 'exit 130' HUP INT TERM
python3 -B - "$plan" "$prepared" <<'PY'
import json
from pathlib import Path
import sys

output, group = sys.argv[1:]
comparison = json.loads(Path(f"comparison-hosts/{group}/lanes.json").read_text())
if group not in ("csharp", "swift"):
    connectors = json.loads(Path("release-hosts/lanes.json").read_text())
    if set(comparison) & set(connectors):
        raise ValueError("comparison redefines a release connector")
    comparison.update(connectors)
Path(output).write_text(json.dumps(comparison, indent=2) + "\n")
PY
arguments=(--start-at-most-millicelsius 40000)
for lane in "${lanes[@]}"; do
  arguments+=(--lane "$lane")
done
if [[ ${3:-} = --check ]]; then
  arguments+=(--check)
fi
bash run-isolated.sh --supplemental-lanes "$plan" --out "$output" "${mode[@]}" "${arguments[@]}"
