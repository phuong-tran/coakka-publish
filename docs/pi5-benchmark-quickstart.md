# Run your first CoAkka benchmark on a Raspberry Pi 5

The published benchmarks run two programs on one Pi. The **generator** sends
requests on CPUs 2–3. The **service** receives them and sends replies on CPUs
0–1. They connect over real TCP at `127.0.0.1`. The scripts set up an isolated
loopback network and check that each program loads the intended release.

Start with **native C and C++**. The scripts download the matching SDK and
compile both fixtures. Each connector guide then shows how to change the
service while keeping the same generator.

## 1. Check the board

Use a physical Raspberry Pi 5 running a 64-bit Linux installation. The
published runs used Debian 13 arm64 with the Raspberry Pi kernel and fan
at state 4. Stop other CPU-intensive work and let the board cool before
starting.

```sh
tr -d '\000' < /proc/device-tree/model
uname -m
vcgencmd measure_temp
vcgencmd get_throttled
```

Look for Raspberry Pi 5, `aarch64`, a temperature below 50°C, and
`throttled=0x0`. The runner waits for its cooler starting condition and
rejects a run at 49.60°C. If a check fails, read the attempt's receipt,
restore the cooling and idle conditions, and use a fresh output directory.
[Raspberry Pi OS command reference](https://www.raspberrypi.com/documentation/computers/os.html)

Install Git, curl, Python 3, the Linux networking tools and the compiler
listed in the guide for your chosen runtime. Use a regular user account
with administrator-authorized noninteractive sudo for the runner's
network namespace and CPU governor operations. Run the launcher as that
regular user.

On the Debian 13 arm64 base image, install the shared tools and then the
tools for the benchmark you chose.

```sh
sudo apt install git curl python3 iproute2 nftables util-linux
# Runtime
sudo apt install clang-19 libssl-dev
# HTTP Runtime
sudo apt install build-essential cmake nghttp2-client=1.64.0-1.1+deb13u1
```

## 2. Download both fixture directories

```sh
git clone --depth 1 --filter=blob:none --sparse https://github.com/phuong-tran/coakka-publish.git
cd coakka-publish
git sparse-checkout set coakka-runtime/benchmark/reproduction coakka-http-runtime/benchmark/reproduction
```

## 3. Pick the benchmark you want

### Runtime 3.3

The generator sends a 32-byte payload inside a Runtime envelope and checks
the matching reply. **C8** and **C64** mean 8 or 64 outstanding requests.
Both use the same two service CPUs and two generator CPUs.

Run these commands from the checkout root.

```sh
cd coakka-runtime/benchmark/reproduction
sha256sum --strict --check inputs.sha256
python3 -B prepare.py
flock -n "$HOME/.coakka-pi-performance.lock" \
  bash run-isolated.sh --smoke --output "$PWD/first-smoke"
flock -n "$HOME/.coakka-pi-performance.lock" \
  bash run-isolated.sh --output "$PWD/first-results"
python3 -B summarize.py first-results
```

The smoke run checks a short request/reply exchange at each concurrency.
The benchmark then runs each concurrency three times for C and C++.
[Runtime fixture guide](../coakka-runtime/benchmark/reproduction/README.md)

### HTTP Runtime 2.3.1

The generator sends `GET /fixed` over 64 persistent HTTP/1.1 connections
and counts valid 200 responses with a 32-byte body. Install the pinned
arm64 `nghttp2-client` package from the HTTP fixture guide for `h2load`.

Run these commands from the checkout root.

```sh
cd coakka-http-runtime/benchmark/reproduction
sha256sum --strict --check source.sha256
bash prepare.sh
bash run-isolated.sh --check --out "$PWD/first-smoke"
bash run-isolated.sh --out "$PWD/first-results"
python3 -B summarize.py first-results
```

The smoke run checks startup, the returned body, persistent connections,
and shutdown. The benchmark takes three measurements for each native
fixture. [HTTP Runtime fixture guide](../coakka-http-runtime/benchmark/reproduction/README.md)
[Debian h2load package](https://packages.debian.org/trixie/nghttp2-client)

## 4. Read your results

| Column | What it tells you |
| --- | --- |
| Round-trips/s or requests/s | How many valid exchanges finished per second. Compare results within the same workload, fixture and concurrency. |
| Median throughput | The middle rate of the three accepted runs. Review the individual runs to see how much the rate varied. |
| p99 latency | About 99% of completed exchanges took this much time or less. Runtime reports microseconds, and HTTP Runtime reports milliseconds. |
| CPU % | CPU time consumed per side. 100% is one fully used CPU, and 200% is two. |
| Steady and peak RSS | RAM resident in the measured process or process group during the run. Steady RSS uses a median sample, and peak RSS is the largest sample. |
| Peak temperature | The highest recorded temperature in the accepted cohort. |

Keep `host.json` and each run's `receipt.json` with the summary. These
files identify what was run and why any attempt was rejected. Compare
your results with the published tables using the same receiver and
workload. [Runtime results](../coakka-runtime/benchmark/README.md)
[HTTP Runtime results](../coakka-http-runtime/benchmark/README.md)
