# Package Manager Availability

This page lists package-manager coordinates that are currently available for
the public CoAkka artifact surface. Package versions advance independently;
always use the compatibility matrix and the package's release notes to confirm
its native runtime generation.

## Current Packages

See the [current package ledger](current-packages.md) for all current
registry coordinates and exact installation versions.

JVM, Spring Boot and Quarkus 3.4.1 are available from Maven Central. The checked-in Maven layout remains a historical archive. Native archives and source-first connector
packages are indexed by `artifacts/public-artifacts.tsv` and the
[compatibility matrix](../coakka-runtime/reference/compatibility-matrix.md).

For current installation and verification instructions, see the
[Python](../coakka-runtime/releases/2026-12-14-pypi-python-runtime-3.4.1.md),
[C#](../coakka-runtime/releases/2026-12-14-nuget-csharp-runtime-3.4.1.md),
[Go and Swift](../coakka-runtime/releases/2026-12-14-go-swift-runtime-3.4.1-github.md),
and the [Node.js, Bun and Electron 3.4.1 release record](../coakka-runtime/releases/2026-12-14-npm-node-bun-electron-runtime-3.4.1.md).
The versioned [Go README](https://github.com/phuong-tran/coakka-runtime-go/blob/v3.4.1/README.md)
and [Swift README](https://github.com/phuong-tran/coakka-runtime-swift/blob/v3.4.1/README.md)
include consumption and migration guidance.

## Consumption Rules

- Prefer the package manager's normal install command for the language lane.
- Do not assume version numbers match across different package managers.
- Confirm OS, CPU architecture, connector version, and native generation as one
  compatibility tuple.
- Use the release-local manifest and `SHA256SUMS` for downloaded native
  archives.
- Treat bundled bytes, source compilation, and end-to-end execution as separate
  evidence.

Package managers change installation ergonomics only. The language API remains
the application boundary, with the matching native library supplied through
the published package or release artifact.
