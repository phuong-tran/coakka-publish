# Evidence and reproduction on Raspberry Pi 5

[Benchmark overview](README.md) · [Methodology](benchmark-rpi5.md)

| Campaign | Results | Evidence |
| --- | --- | --- |
| Release confirmation | [Runs](benchmark-runs-rpi5.md) | [JSON](release-confirmation-evidence-rpi5.json) |
| Framework comparison | [Go, Node.js, Bun and Python](framework-runs-rpi5.md) · [C# and Swift](benchmark-runs-rpi5.md#c-and-swift-framework-comparison) | [JSON](framework-evidence-rpi5.json) |
| Bun.serve() paired comparison | [Runs](bun-serve-runs-rpi5.md) | [JSON](bun-serve-evidence-rpi5.json) |
| CPU efficiency | [Runs](node-bun-cpu-runs-rpi5.md) | [JSON](node-bun-cpu-evidence-rpi5.json) |
| JVM framework comparison | [Runs](jvm-full-runs-rpi5.md) | [JSON](jvm-evidence-rpi5.json) |

The evidence records the release inputs, loaded native image digests,
fixture and executable identities, request counts, exact latency
frequencies, resource measurements and thermal admission. The Go fixture
uses the verified `v2.3.1` module and module checksum.

From the repository root, verify the evidence and tables.

```sh
python3 -B coakka-http-runtime/benchmark/verify-evidence.py
```

The [historical replay harness](release-confirmation/README.md) is pinned to
the prior release. The [current workload](benchmark-rpi5.md#acceptance-and-reproduction)
describes the generator commands used with SDK 2.3.0 and connectors 2.3.1.
