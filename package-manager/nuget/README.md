# CoAkka on NuGet

Install the .NET 8 runtime and SDK 8 or later for the linked `net8.0`
samples. Check `dotnet --list-runtimes` for `Microsoft.NETCore.App 8.0.x`.
Try the [C# Stock API](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-csharp/README.md)
for all three packages in one application.

<!-- package-catalog -->

### CoAkka Runtime

| Host | Install or dependency coordinate | First run |
| --- | --- | --- |
| C# / .NET | [`dotnet add package CoAkka.Runtime --version 3.4.1`](https://www.nuget.org/packages/CoAkka.Runtime/3.4.1) | [Run the sample](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-runtime/csharp/registry-basic) |

### CoAkka HTTP Runtime

| Host | Install or dependency coordinate | First run |
| --- | --- | --- |
| C# / .NET | [`dotnet add package CoAkka.Http.Runtime --version 2.5.1`](https://www.nuget.org/packages/CoAkka.Http.Runtime/2.5.1) | [Run the sample](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-http-runtime/protocol-listeners/README.md) |

### CoAkka Logger

| Host | Install or dependency coordinate | First run |
| --- | --- | --- |
| C# / .NET | [`dotnet add package CoAkka.Logger --version 1.2.3`](https://www.nuget.org/packages/CoAkka.Logger/1.2.3) | [Run the sample](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-logger/csharp/basic) |

<!-- /package-catalog -->

[Current packages across all channels](../../docs/common/current-packages.md)
 · [HTTP Runtime 2.5.1 and checksums](../../coakka-http-runtime/docs/release-2.5.1.md#download-checksums)
 · [Runtime release and platform evidence](../../docs/coakka-runtime/releases/2026-12-14-nuget-csharp-runtime-3.4.1.md)
 · [Logger 1.2.3 registry checksum and execution evidence](../../docs/coakka-runtime/releases/2026-08-17-dotnet-nuget-app-host-baseline.md)
 · [Machine-readable package record](current.json)

For earlier versions and migration instructions, use the
[Runtime changelog](../../docs/coakka-runtime/CHANGELOG.md).
