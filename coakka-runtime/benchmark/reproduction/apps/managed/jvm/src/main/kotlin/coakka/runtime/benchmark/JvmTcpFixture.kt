package coakka.runtime.benchmark

import coakka.v2.connector.*
import java.io.File
import java.nio.file.Paths
import kotlinx.coroutines.runBlocking

private const val target = "svc.echo"
private const val queueCapacity = 256

private fun quoted(text: String): String =
    "\"" + text.replace("\\", "\\\\").replace("\"", "\\\"") + "\""

private fun command(expected: String) {
    check(readLine() == expected) { "controller did not send $expected" }
}

private fun mappedNative(name: String): String {
    val files = File("/proc/self/maps").readLines()
        .mapNotNull { line -> line.split(Regex("\\s+"), limit = 6).getOrNull(5) }
        .filter { it.endsWith("/$name") }
        .toSet()
    check(files.size == 1) { "unexpected number of mapped $name images" }
    return File(files.single()).canonicalPath
}

private fun announce(
    phase: String,
    port: Int,
    startup: RuntimeStartupConfigSnapshot,
    delivery: RuntimeDeliveryConfigSnapshot,
) {
    val jar = Paths.get(RuntimeClient::class.java.protectionDomain.codeSource.location.toURI())
        .toRealPath().toString()
    val fixture = Paths.get(JvmTcpFixture::class.java.protectionDomain.codeSource.location.toURI())
        .toRealPath().toString()
    check(startup.wasDefaulted(CoakkaRuntimeStartupDefaultGroups.EXECUTION))
    check(startup.wasDefaulted(CoakkaRuntimeStartupDefaultGroups.CONNECTION))
    val info = RuntimeHandle.readRuntimeInfo()
    val fields = listOf(
        "\"control_schema\":1",
        "\"abi\":${info.abiVersion}", "\"core_commit\":${quoted(info.gitCommit)}",
        "\"phase\":${quoted(phase)}", "\"port\":$port", "\"jar\":${quoted(jar)}",
        "\"fixture\":${quoted(fixture)}",
        "\"core\":${quoted(mappedNative("libcoakka_runtime_v2.so"))}",
        "\"bridge\":${quoted(mappedNative("libcoakka_runtime_jvm.so"))}",
        "\"connection_mode\":${startup.connection.mode.value}",
        "\"configured_connection_fields\":${startup.connection.explicitlyConfiguredFields}",
        "\"selected_cpus\":${startup.execution.selectedCpuIds.joinToString(",", "[", "]")}",
        "\"queue_capacity\":${startup.queueCapacity}", "\"monitor\":${startup.monitorEnabled}",
        "\"request_mode\":${delivery.requestMode}", "\"response_mode\":${delivery.responseMode}",
        "\"remote_batch_max_calls\":${delivery.remoteBatchMaxCalls}",
    )
    println(fields.joinToString(",", "{", "}"))
}

private suspend fun service(port: Int, size: Int) {
    // The handler borrows this prebuilt reply for the life of the service.
    val response = ByteArray(size) { 120 }
    val server = RuntimeClient.start(
        startSpec = RuntimeStartSpec(
            systemName = "pi-jvm-runtime",
            nodeId = "pi-jvm-service",
            strictNoDrop = true,
            queueCapacity = queueCapacity,
            routes = RuntimeClient.localRoutes(listOf(target), port),
            network = RuntimeNetworkConfig.networkNode("127.0.0.1", port, "127.0.0.1", port),
        ),
    )
    try {
        server.registerPayloadHandler(target) { request ->
            check(request.size == response.size) { "unexpected request length" }
            response
        }
        announce("ready", port, server.startupConfig(), server.deliveryConfig())
        command("stop")
        val stats = server.snapshotStats()
        println("{\"control_schema\":1,\"phase\":\"stopped\",\"delivered\":${stats.deliveredRequests}," +
            "\"handler_panics\":0,\"pending_requests\":${stats.pendingRequests}}")
    } finally {
        server.shutdown()
    }
}

object JvmTcpFixture {
    @JvmStatic
    fun main(args: Array<String>) = runBlocking {
        require(args.size == 3 && args[0] == "service") { "usage: service port bytes" }
        val port = args[1].toInt()
        val bytes = args[2].toInt()
        require(port in 1..65535 && bytes in 1..1_048_576)
        service(port, bytes)
    }
}
