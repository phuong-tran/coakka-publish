// Service-only benchmark fixture. All identity and control work stays outside
// the payload handler; the parent owns load, timing, CPU placement and thermals.
package main

import (
	"bufio"
	"bytes"
	"encoding/json"
	"os"
	"runtime"
	"strconv"
	"time"

	"coakka.qualification/internal/identity"
	c "github.com/phuong-tran/coakka-runtime-go/v3"
)

func check(err error) {
	if err != nil {
		panic(err)
	}
}

func require(value bool, message string) {
	if !value {
		panic(message)
	}
}

func main() {
	require(len(os.Args) == 3, "service requires port and reply size")
	port, err := strconv.Atoi(os.Args[1])
	check(err)
	replySize, err := strconv.Atoi(os.Args[2])
	check(err)
	require(port > 0 && port < 65536 && replySize > 0 && replySize <= 1048576, "service extent")
	identity.Verify()
	response := bytes.Repeat([]byte{0x78}, replySize)
	server, err := c.StartRuntimeHost(c.ConnectorStartSpec{
		SystemName: "benchmark-service", NodeID: "benchmark-service", QueueCapacity: 256, StrictNoDrop: true,
		Routes:  []c.RouteSpec{c.LocalRoute("svc.echo", uint32(port))},
		Network: c.NetworkNode("127.0.0.1", uint16(port), "127.0.0.1", uint16(port)),
	}, "")
	check(err)
	defer func() { check(server.Close()) }()
	// Immutable fixture-owned bytes stay live through close. The ordinary
	// connector keeps its ownership copies; this handler adds no counter/probe.
	check(server.RegisterPayloadHandler("svc.echo", func([]byte) []byte { return response }))
	startup, err := server.StartupConfig()
	check(err)
	info, err := server.RuntimeInfo()
	check(err)
	require(info.GitCommit == c.CoakkaV2NativeGitCommit && info.FeatureFlags == 67108799, "full Core identity")
	require(startup.Execution.RequestedPolicy == 0 && startup.Execution.SelectedCPUIds == [2]uint32{0, 1}, "Core CPU selection")
	require(startup.StrictNoDrop && startup.Connection.Mode == c.RuntimeTCPConnectionMultiplexing && startup.Connection.ExplicitlyConfiguredFields == 0 && !startup.Monitor.Enabled && !startup.IO.Requested && !startup.IO.Effective, "Core defaults")
	require(runtime.GOMAXPROCS(0) == 2, "ordinary Go service CPU affinity")
	data, err := os.ReadFile(os.Getenv("QUAL_IDENTITY_RECEIPT"))
	check(err)
	var admitted map[string]any
	check(json.Unmarshal(data, &admitted))
	output := json.NewEncoder(os.Stdout)
	check(output.Encode(map[string]any{"control_schema": 1, "phase": "ready", "port": port,
		"startup": startup, "info": info, "identity": admitted, "gomaxprocs": runtime.GOMAXPROCS(0)}))
	input := bufio.NewScanner(os.Stdin)
	input.Buffer(make([]byte, 64), 64)
	require(input.Scan() && input.Text() == "stop", "service control stop required")
	stats := server.Client.SnapshotStats()
	start := time.Now()
	check(server.Close())
	check(output.Encode(map[string]any{"control_schema": 1, "phase": "stopped",
		"delivered": stats.DeliveredRequests, "closeMs": float64(time.Since(start).Nanoseconds()) / 1e6}))
}
