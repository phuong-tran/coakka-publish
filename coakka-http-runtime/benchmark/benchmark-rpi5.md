# Raspberry Pi 5 Benchmark Methodology

## Artifact scope

The release comparison uses Core SDK 2.5.0 and connectors 2.5.1. The [Rust comparison](#rust) uses the published 2.5.2 crate on the same Core. See the [evidence index](evidence-rpi5.md) for pinned inputs and individual attempts. The [replay guide](reproduction/README.md) links to the fixture source and build commands.

## Comparison scope

The release confirmation covers native C and C++, Go, Node.js, Bun, Python, JVM, C# and Swift.
The framework comparison includes Kestrel, Vapor and Hummingbird.
The comparison tables list qualified results. The JVM and Rust reports record exclusions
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

The request has no body. Each connection has one request in flight. Native h2load uses two workers on CPUs 2–3 to send GET /fixed on 64 persistent HTTP/1.1
connections. CPUs 0–1 serve HTTP 200 with a 32-byte body through the selected app-host.
A common generator keeps the client work fixed while the server changes. The native C and
C++ hosts each run two I/O loops with the same public SDK and request reader.

## Warm-up and cooldown

Release confirmation warms up with a separate client. Framework comparisons and
Bun.serve warm up on the measured connections. A five-second warm-up applies to the native hosts, Go, Node.js, Bun, Python and Swift. C#, Rust and the JVM use 30 seconds. The JVM and Rust comparisons use three 30-second
warm-ups plus a distinct 40-second check. The Node/Bun CPU campaign uses seconds
5 through 15 of a 17-second load, anchored to the first request log entry. Every
measured window is 10 seconds. Servers cool for at least 30 seconds before each attempt. The initial ceiling is 40°C, with up to 5% busy time on each core for three consecutive samples.

### Temperature admission for new runs

The CPU must start below 50°C. The original runner automatically retries a thermal rejection from a lower cooldown ceiling. The Rust comparison stops that server after a thermal rejection. Both attempts remain in the log. Each planned slot contributes at most one result. The measured peak and immediate post-run reading can reach 50°C. The fan stays at state 4 and the firmware must report zero throttling. Each generator core must remain below 90% busy in every recorded interval. All admitted runs use these controls.

The Go framework comparison used the preceding runner with a protective stop at 49.60°C. Its temperature and CPU samples were taken consecutively inside each observer iteration. The exported measurement window pairs those samples by acquisition order after checking that the two series have equal lengths. Other groups use the published replay runner with a shared timestamp. The summary tables show the highest observed temperature, including warm-up.
Individual rows show the start and measured peak. The evidence records the immediate post-run reading separately.

## Metrics and accounting

Record valid completed responses, p50/p95/p99 and response/error accounting.
CPU is measured separately for the server process tree and generator, with 100%
equal to one CPU. RSS columns report idle, timed steady, sampled peak and recovery.
The multi-run summaries report median throughput, the full range and p99 from the
median-throughput run. The CPU comparison takes throughput and p99 from the
run with median requests per server CPU-second. CPU, idle, steady and recovered
RSS are medians of their own observations. Peak RSS is the highest timed sample
on each side. The C and C++ medians each use five measurements. Framework
controls use three.

The [latest C++ run](evidence-rpi5.md#latest-c-measurement) uses the same
release workload and admission checks. Every metric in that row comes from
one run. The dash indicates that a single run has no observed range. It
does not enter series selection, medians, averages or pooled p99.

For connectors in the original comparison, we reviewed variability after three rounds. Before running additional load, we selected a CoAkka application profile if its throughput range divided by its mean reached 2%, its mean throughput differed from the archived three-run mean by at least 2% in either direction, or its per-run p99 range divided by its mean reached 20%. These are repeat criteria. They do not discard valid observations or establish statistical significance. The selected profiles have five rounds. The other connector profiles have three. The [averages](evidence-rpi5.md#averages) list the sample sizes.

Rounds one to three alternate the lane order. For native C, native C++ and the selected connector entries, a second pass runs the same fixtures in reverse and then forward order. The records for that pass retain their source attempt IDs and appear as rounds four and five. An independent JVM check after a 40-second warm-up must be within 5% of the original three-run median and, where applicable, the five-run mean. Its responses never enter the benchmark average.

The evidence index also reports mean requests per second, mean requests per
server CPU-second and pooled p99. The ten-second windows have equal weight.
Pooled p99 is the first latency bucket to reach 99% of the combined responses.
In the JVM and Rust comparisons, any thermal rejection excludes that receiver, even if a retry passes. Both comparisons require all three rounds and the longer warm-up check. All other averages require every scheduled run to pass.

The Go comparison uses Go 1.26.3 with GOMAXPROCS set to two. Only the CoAkka server loads Core. Chi and Gin use their own Go servers. Their executables match the previous measurements. The Go results compare complete release pairs. They cannot isolate a change in Core from a change in its connector.

The C and C++ applications reuse the previous benchmark executables with the new SDK through ABI 10. The loader checks and the process maps must identify the 2.5.0 library before load and after recovery. The native group includes terminal notifications. Go, Node.js, Bun, Python and the JVM report one active event loop and notification batches of 64 requests and 32 terminals. The C# and Swift fixtures confirm the bound port at startup. Each language server uses the ordinary package interface. Managed servers report their module identities where applicable. The runner also checks the server executable and every mapped CoAkka library against the prepared manifest.

The runtime versions are Node.js 22.23.3, Bun 1.4.2, CPython 3.13.5, OpenJDK 21.0.12.1, ASP.NET Core 10.0.15 and Swift 6.4.3. The C# server targets Linux ARM64 and was built with SDK 10.0.300. All loads ran on the physical Pi.

After the initial campaign we repeated 12 connector profiles and native
C++ once, with five fresh runs each. The [recheck table](evidence-rpi5.md#rechecks)
gives both means, temperatures and the series selected for each result.
The choice was made after measurement. It favors the higher mean throughput
or, for the CPU comparison, the higher mean requests per server CPU-second.
The initial series wins a tie. We kept all observations from both series.
A recheck changes the sample used for the displayed median only when its
whole-series mean wins.

## Rust

The [Rust comparison](rust-full-runs-rpi5.md) used Rust 1.92.0 release
builds on Linux ARM64. The server used `coakka-http-runtime-rust = "=2.5.2"`
with `Builder::cpu_policy(CpuPolicy::AUTO)`. Core 2.5 reported two active I/O
loops, request and terminal notification batches of eight each, and
`io_uring` off. The ordinary `get` handler receives an owned request and
returns the fixed body with one `content-type` header via `with_header`.

Hyper, Actix Web, Axum and Rocket used two workers each. Every server had
the same two-CPU budget and served the same 32-byte body. Default response
headers varied. The generator recorded 148 HTTP bytes per response for
CoAkka and 266 for Rocket. The comparison measures complete servers on
this workload. It does not isolate framework overhead or test overload
handling.

Keep the 64 connections open across warm-up and measurement. Alternate
the server order across three rounds, then run the longer warm-up check.
Start each attempt after cooling to at most 40°C. Immediately before
the timed window the temperature must be below 50°C. The measured peak
and post-run reading must be at most 50°C. Every sample on each generator
core must stay below 90% busy, including warm-up.

Use all three admitted rounds for the median, range and averages. The
40-second check contributes to none of these figures. The previous
one-loop series used a fixed request count and a different time window.
It stays separate from this comparison. The [evidence index](evidence-rpi5.md#rust)
identifies the measured inputs and replay limits.

## Acceptance and reproduction

For campaign summaries, require three or five matching runs as specified, verified loaded artifacts, clean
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
