# Raspberry Pi 5 Benchmark Methodology

## Artifact scope

Core and native SDK 2.3.0 and connectors 2.3.1. See the [evidence index](evidence-rpi5.md) for pinned inputs and individual attempts. The [replay guide](reproduction/README.md) links to the fixture source and build commands.

## Comparison scope

The release confirmation covers native C and C++, Go, Node.js, Bun, Python, JVM, C# and Swift.
The review covers the prior frameworks and adds Kestrel, Vapor and Hummingbird.
The comparison tables list qualified results. The JVM reports record exclusions
and individual attempts.

## Machine record

Physical Raspberry Pi 5, Linux AArch64, CPU governor set to performance during load.
The native generator is h2load 1.64.0. Evidence records the
kernel and SHA-256 digests of the measured artifacts.

## Network isolation

App-host and h2load share a fresh Linux network namespace on the physical Pi.
Only `lo` is enabled and both use real IPv4 TCP on `127.0.0.1`. The harness
requires empty netfilter tables and zero tracked connections when the kernel
exposes that count. The host firewall and container networking stay intact.
Checks run outside the request loop. Evidence from the host network namespace
is kept separately and does not enter this refresh's comparisons.

## Workload and CPU budgets

Native h2load uses two workers on CPUs 2–3 to send GET /fixed on 64 persistent HTTP/1.1
connections. CPUs 0–1 serve HTTP 200 with a 32-byte body through the selected app-host.
A common generator keeps the client work fixed while the server changes. The native C and
C++ hosts each run two I/O loops with the same public SDK and request reader.

## Warm-up and cooldown

Release confirmation warms up with a separate client. Frameworks, Bun.serve and the
JVM comparison warm up on the measured connections. The JVM uses three 30-second
warm-ups plus a distinct 40-second check. The Node/Bun CPU campaign uses seconds
5 through 15 of a 17-second load, anchored to the first request log entry. Every
measured window is 10 seconds. The original 2.3.1 campaign used a
49.60°C stop threshold. The later rechecks and new measurements use
the temperature admission rule below. A colder pre-launch ceiling can
be set for retries. Each receipt records its warm-up profile and
pre-launch ceiling.

### Temperature admission for new runs

The Raspberry Pi 5 must be below 50°C immediately before measurement.
A sample above 50°C during measurement or at the immediate post-run
reading excludes the turn. Exactly 50°C is eligible at either of those
points. The receipt records the temperature before measurement, the
measured peak and the immediate post-run reading separately. Require
`throttled=0x0` and keep the colder cooldown ceiling for repeatability.

[Pi setup and run guide](../../docs/pi5-benchmark-quickstart.md) ·
[Recheck results under the 50°C rule](../../docs/pi5-benchmark-reproduction-2026-12-03.md#isolated-temperature-rechecks)

## Metrics and accounting

Record valid completed responses, p50/p95/p99 and response/error accounting.
CPU is measured separately for the server process tree and generator, with 100%
equal to one CPU. RSS columns report idle, timed steady, sampled peak and recovery.
Each fixture lists its individual attempts. Summary throughput is the median
of three admitted rounds. p99 comes from the median-throughput round. CPU
and steady RSS summaries are medians of their own observations. Peak RSS is
the highest timed sample across admitted rounds, reported per side. Failed
or excluded attempts remain in the evidence and are excluded from the median.

## Acceptance and reproduction

Require three matching passing runs, verified loaded artifacts, clean
shutdown and generator headroom. The benchmark compares this fixed response
workload on one Pi 5.

The commands below describe the generator profiles. Start the installed
app-host on CPU 0–1 and run the driver on CPU 2–3, in the same IPv4 loopback-only
network namespace. Verify the body and connection reuse before load and apply
the temperature, throttle and correctness admission rules throughout the run.
Set `url` to the fixture's loopback URL ending in `/fixed` and `warmup` to
the value recorded for that fixture.

```sh
# Release confirmation uses a separate warm-up client.
taskset -c 2-3 h2load --h1 -c 64 -t 2 -m 1 -D "${warmup}s" "$url"
taskset -c 2-3 h2load --h1 -c 64 -t 2 -m 1 -D 10s --log-file=requests.tsv "$url"

# Framework comparison retains the same connections.
taskset -c 2-3 h2load --h1 -c 64 -t 2 -m 1 --warm-up-time="${warmup}s" \
  --duration=10s --log-file=requests.tsv "$url"
```

The CPU-efficiency profile runs a continuous 17-second load and selects
completions in the documented middle 10 seconds. The [evidence index](evidence-rpi5.md)
links the original observations and the table verifier.
