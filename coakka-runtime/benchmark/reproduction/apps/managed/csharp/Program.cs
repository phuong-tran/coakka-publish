using System.Diagnostics;
using System.Globalization;
using System.Text.Json;
using CoAkka.Runtime;

// Service fixture driven by the same native load generator as the other receivers.
internal static class Program
{
    private static readonly JsonSerializerOptions JsonOptions = new() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };
    internal static string Json(object value) => JsonSerializer.Serialize(value, JsonOptions);
    private static void Emit(object value) => Console.WriteLine(Json(value));

    private static int Main(string[] args)
    {
        CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
        if (args.Length == 3 && args[0] == "service")
            Service(ushort.Parse(args[1], CultureInfo.InvariantCulture), int.Parse(args[2], CultureInfo.InvariantCulture));
        else
            throw new ArgumentException("service port bytes");
        return 0;
    }

    private static byte[] Payload(int size)
    {
        if (size is < 1 or > 1048576) throw new ArgumentOutOfRangeException(nameof(size));
        var bytes = new byte[size];
        Array.Fill(bytes, (byte)0x78);
        return bytes;
    }

    private static void Service(ushort port, int size)
    {
        if (port == 0) throw new ArgumentOutOfRangeException(nameof(port));
        var reply = Payload(size);
        using var host = RuntimeHost.Start(new ConnectorStartSpec("benchmark-service", "benchmark-service",
            QueueCapacity: 256, Routes: [RuntimeHost.LocalRoute("svc.echo", port)],
            Network: RuntimeNetworkConfig.NetworkNode("127.0.0.1", port, "127.0.0.1", port)));
        // The immutable reply stays owned by the fixture until the host stops.
        host.RegisterPayloadHandler("svc.echo", _ => reply);
        var identity = Identity.Verify(host);
        var startup = Identity.Startup(host, 0);
        Emit(new { control_schema = 1, phase = "ready", port, identity, startup });
        if (Console.ReadLine() != "stop") throw new InvalidOperationException("service stop barrier required");
        var stats = host.ClientStats();
        var start = Stopwatch.GetTimestamp();
        host.Dispose();
        Emit(new { control_schema = 1, phase = "stopped", delivered = stats.DeliveredRequests,
            closeMs = Stopwatch.GetElapsedTime(start).TotalMilliseconds });
    }
}
