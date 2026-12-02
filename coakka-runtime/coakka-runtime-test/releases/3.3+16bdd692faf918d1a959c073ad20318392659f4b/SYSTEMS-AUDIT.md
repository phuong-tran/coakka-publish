# CoAkka Runtime Test 3.3 systems audit

The five archives use Core SDK `3.3+16bdd692faf918d1a959c073ad20318392659f4b` and C ABI 1. Each native image
is identical to the corresponding image in the SDK. Runtime Test drives the
public C interface and reports the loaded Core identity in its result.

| Native package | Execution host |
| --- | --- |
| Linux ARM64 | Physical Raspberry Pi 5 |
| Linux x86-64 | Windows WSL2 |
| macOS ARM64 | Physical Apple Silicon Mac |
| Windows x86-64 | Physical Windows x86-64, native PowerShell process |
| Windows ARM64 | Windows ARM64 UTM guest, native ARM64 process |

The matching-platform replay covers smoke, pressure, multi-producer races,
route-snapshot hot reload, startup connection strategy, File Lane and Stream
Lane. The smoke and concurrency checks verify reply and rejection accounting.
The lane tests check transfer, completion, and lifecycle through the same C
interface an application uses.

These are correctness checks. Their results apply to the fixtures and profiles
listed here. Core support and platform scope are documented in the
[Native SDK guide](../../../native/README.md).
