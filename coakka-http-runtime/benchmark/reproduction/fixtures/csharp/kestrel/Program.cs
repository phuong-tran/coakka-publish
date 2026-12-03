using System.Net;
using System.Security.Cryptography;
using Microsoft.AspNetCore.Server.Kestrel.Core;

if (args.Length != 1 || !ushort.TryParse(args[0], out ushort port) || port == 0)
{
    Console.Error.WriteLine("Usage: Server <loopback port>");
    return 2;
}

var builder = WebApplication.CreateSlimBuilder();
builder.Logging.ClearProviders();
builder.WebHost.ConfigureKestrel(options =>
{
    options.AddServerHeader = false;
    options.Listen(IPAddress.Loopback, port, listen => listen.Protocols = HttpProtocols.Http1);
});
var app = builder.Build();
byte[] body = "0123456789abcdef0123456789abcdef"u8.ToArray();
app.MapGet("/fixed", () => Results.Bytes(body, "application/octet-stream"));

string module = typeof(KestrelServerOptions).Assembly.Location;
Console.WriteLine($"identity-module={module}\t{Convert.ToHexStringLower(SHA256.HashData(File.ReadAllBytes(module)))}");
await app.RunAsync();
Console.WriteLine("benchmark-shutdown=pass");
return 0;
