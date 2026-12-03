using System.Runtime.InteropServices;
using System.Security.Cryptography;
using CoAkka.Http;

if (args.Length != 1 || !ushort.TryParse(args[0], out ushort port) || port == 0)
{
    Console.Error.WriteLine("Usage: Server <loopback port>");
    return 2;
}

const ulong binding = 1;
var listener = HttpListenerOptions.Standalone(HttpProtocol.Http11, bindAddress: "127.0.0.1", port: port);
using var service = new HttpService(listener, [new HttpRoute(1, binding, "GET", "/fixed")]);
int stopping = 0;
using var termination = PosixSignalRegistration.Create(PosixSignal.SIGTERM, context =>
{
    context.Cancel = true;
    Volatile.Write(ref stopping, 1);
});
byte[] body = "0123456789abcdef0123456789abcdef"u8.ToArray();
HttpField[] headers = [new("content-type", "application/octet-stream")];

service.Start();
string module = typeof(HttpService).Assembly.Location;
Console.WriteLine($"identity-module={module}\t{Convert.ToHexStringLower(SHA256.HashData(File.ReadAllBytes(module)))}");
Console.WriteLine($"coakka-runtime-info=abi={HttpService.CoreAbi} port={service.Port}");
while (Volatile.Read(ref stopping) == 0)
{
    var request = service.Take(250);
    if (request is not { Kind: EventKind.Request, BindingId: binding })
        continue;

    var status = service.Respond(request.Exchange, 200, body, headers);
    if (status is not (CoreStatus.Ok or CoreStatus.StaleExchange))
        throw new InvalidOperationException($"Response refused: {status}");
}

// With the driver disconnected, no new work arrives while Core drains.
service.BeginDrain();
var drain = service.WaitDrained(5000);
service.Stop();
if (drain.State != DrainState.Complete)
    throw new InvalidOperationException($"Drain failed: {drain.State} ({drain.Status})");

service.Dispose();
Console.WriteLine("benchmark-shutdown=pass");
return 0;
