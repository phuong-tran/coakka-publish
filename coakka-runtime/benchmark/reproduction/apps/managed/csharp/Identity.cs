using System.Reflection;
using System.Runtime;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using CoAkka.Runtime;

internal static class Identity
{
    internal const string PackageSha = "22f845bfd9eaace4c0d4f7fe7e38bb03486b6ca34d181617336b0ff32ec1483c";
    internal const string ManagedSha = "fc8f588330d167c69b894f61abe5061a1d1ece49d913c7a7676f58d688fa9d4b";
    internal const string CoreSha = "4f428b1dcae65c789cd0af46b9c953e405b0073230aa782811b4f9685b70096e";
    internal const string CoreCommit = "2af7d7bbff82400ef7a4193ea74e764c67c8e5e8";

    internal static string Hash(string path)
    {
        using var input = File.OpenRead(path);
        return Convert.ToHexString(SHA256.HashData(input)).ToLowerInvariant();
    }

    // The fixture observes its loaded images before the load process starts.
    // This is package admission, never connector policy or a per-request probe.
    internal static object Verify(RuntimeHost host)
    {
        if (!OperatingSystem.IsLinux() || RuntimeInformation.ProcessArchitecture != Architecture.Arm64)
            throw new InvalidOperationException("physical Pi ARM64 fixture required");
        foreach (var name in new[] { "COAKKA_RUNTIME_LIB", "COAKKA_RUNTIME_NATIVE_PATH" })
            if (Environment.GetEnvironmentVariable(name) is not null)
                throw new InvalidOperationException("ordinary installed native loading required");
        var images = File.ReadLines("/proc/self/maps")
            .Select(line => line.IndexOf('/') is var index && index >= 0 ? line[index..] : string.Empty)
            .Where(path => path.Length > 0).Distinct(StringComparer.Ordinal).ToArray();
        var native = images.Single(path => Path.GetFileName(path) == "libcoakka_runtime_v2.so");
        var clr = images.Single(path => Path.GetFileName(path) == "libcoreclr.so");
        var managed = typeof(RuntimeHost).Assembly.Location;
        var fixture = Assembly.GetExecutingAssembly().Location;
        var process = Environment.ProcessPath ?? throw new InvalidOperationException("process image unavailable");
        if (Hash(native) != CoreSha || Hash(managed) != ManagedSha ||
            Hash(fixture) != Environment.GetEnvironmentVariable("QUAL_FIXTURE_SHA256") ||
            Hash(process) != Environment.GetEnvironmentVariable("QUAL_DOTNET_SHA256") ||
            Path.GetFullPath(native) != Path.GetFullPath(host.RuntimeLibPath) ||
            !Path.GetFullPath(managed).StartsWith(AppContext.BaseDirectory, StringComparison.Ordinal))
            throw new InvalidOperationException("actually loaded package/module/native/process identity differs");
        var info = host.RuntimeInfo();
        if (info.AbiVersion != 1 || info.GitCommit != CoreCommit || info.FeatureFlags != 67108799 ||
            (ulong)RuntimeHost.ReadRuntimeCapabilities().EffectiveCapabilities != 223)
            throw new InvalidOperationException("full Core immutable identity differs");
        var identity = new
        {
            package_sha256 = PackageSha,
            module_path = managed,
            module_sha256 = Hash(managed),
            native_path = native,
            native_sha256 = Hash(native),
            executable_path = fixture,
            executable_sha256 = Hash(fixture),
            process_path = process,
            process_sha256 = Hash(process),
            clr_path = clr,
            clr_sha256 = Hash(clr),
            framework = RuntimeInformation.FrameworkDescription,
            architecture = RuntimeInformation.ProcessArchitecture.ToString(),
            gc_server = GCSettings.IsServerGC,
            gc_latency_mode = GCSettings.LatencyMode.ToString(),
            core_commit = info.GitCommit,
            core_features = info.FeatureFlags,
        };
        var receipt = Environment.GetEnvironmentVariable("QUAL_IDENTITY_RECEIPT")
            ?? throw new InvalidOperationException("identity receipt path required");
        File.WriteAllText(receipt, Program.Json(identity) + "\n");
        return identity;
    }

    internal static object Startup(RuntimeHost host, uint firstCpu)
    {
        var startup = host.StartupConfig();
        var delivery = host.DeliveryConfig();
        if (startup.Execution.RequestedPolicy != 0 || !startup.Execution.StartupApplied ||
            startup.Execution.SelectedCpuCount != 2 || startup.Execution.SelectedCpuId0 != firstCpu ||
            startup.Execution.SelectedCpuId1 != firstCpu + 1 ||
            startup.Connection.Mode != RuntimeTcpConnectionMode.Multiplexing ||
            startup.Connection.ExplicitlyConfiguredFields != 0 || !startup.StrictNoDrop ||
            startup.MonitorEnabled || startup.Io.Requested || startup.Io.Effective ||
            !delivery.Compiled || delivery.RequestMode != 2 || delivery.ResponseMode != 2 ||
            delivery.SlotCapacity != 16 || delivery.ByteCapacity != 4194304 || delivery.RemoteBatchMaxCalls != 8)
            throw new InvalidOperationException("Core accepted startup/delivery facts differ");
        return new
        {
            execution = new { selectedCpuIds = new[] { startup.Execution.SelectedCpuId0, startup.Execution.SelectedCpuId1 } },
            connectionMode = (uint)startup.Connection.Mode,
            monitor = startup.MonitorEnabled,
            accepted = startup,
            delivery,
        };
    }
}
