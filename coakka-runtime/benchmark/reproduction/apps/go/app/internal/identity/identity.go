// Package identity admits the actual installed image before qualification work.
// It is test code, never shipped in the public connector module.
package identity

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"runtime"
	"runtime/debug"

	c "github.com/phuong-tran/coakka-runtime-go/v3"
)

func Hash(path string) string {
	data, err := os.ReadFile(path)
	if err != nil {
		panic(err)
	}
	digest := sha256.Sum256(data)
	return hex.EncodeToString(digest[:])
}

func Verify() {
	executable, err := os.Executable()
	if err != nil {
		panic(err)
	}
	if expected := os.Getenv("QUAL_BINARY_SHA256"); len(expected) != 64 || Hash(executable) != expected {
		panic("qualification executable identity differs")
	}
	capabilities, err := c.ReadRuntimeCapabilities("")
	if err != nil || capabilities.EffectiveCapabilities != 223 {
		panic(fmt.Sprintf("full Core capability identity differs: %+v %v", capabilities, err))
	}
	intended, err := (c.RuntimeLibraryResolver{}).Resolve("")
	if err != nil {
		panic(err)
	}
	actual := Loaded(filepath.Base(intended))
	left, err := filepath.EvalSymlinks(actual)
	if err != nil {
		panic(err)
	}
	right, err := filepath.EvalSymlinks(intended)
	if err != nil || !samePath(left, right) {
		panic("actual Core mapping differs from installed default selection")
	}
	pins := map[string]string{
		"linux-arm64":   "4f428b1dcae65c789cd0af46b9c953e405b0073230aa782811b4f9685b70096e",
		"linux-amd64":   "71729e8c8291b77fa70fa2022ec4643886106031b84cd1d3307a676aef8a6f2f",
		"darwin-arm64":  "dfdbc6a5998eee07be2f6c1e4cdfda386f2afbf8f476a2aef984537520322764",
		"windows-amd64": "c155a8d6d44f3bdf16e1328f1f3b89045b7b034fe2e9e52ed29c3e67e36f8660",
		"windows-arm64": "cdce8abc16bf679bc6d5831fed190cc609b56908ca7eda62ffb353ede1b14b6a",
	}
	if Hash(actual) != pins[runtime.GOOS+"-"+runtime.GOARCH] {
		panic("actual Core hash differs")
	}
	build, ok := debug.ReadBuildInfo()
	file, err := os.OpenFile(os.Getenv("QUAL_IDENTITY_RECEIPT"), os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if err != nil {
		panic(err)
	}
	// Shrink tools may intentionally remove module metadata. The independent
	// build receipt and exact running executable hash remain authoritative.
	err = json.NewEncoder(file).Encode(map[string]any{"executable": executable, "executable_sha256": Hash(executable), "native": actual, "native_sha256": Hash(actual), "go": runtime.Version(), "architecture": runtime.GOARCH, "build_info_available": ok, "build": build})
	closeErr := file.Close()
	if err != nil || closeErr != nil {
		panic(fmt.Sprintf("identity receipt failed: %v %v", err, closeErr))
	}
}
