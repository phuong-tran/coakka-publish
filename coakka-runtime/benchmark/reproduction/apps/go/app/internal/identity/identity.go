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
		"linux-arm64":   "caee625657621a0735f351b80eed993c59b668f330bfc775e1898986111aeb6d",
		"linux-amd64":   "0af4847dccd278cce04223a04395250e6707947638783532cbec0ea5b7539cdf",
		"darwin-arm64":  "e54ec1ace0c74a2d82f1f58b9dac8f5213955236d1029e48d5df28a0b74e7021",
		"windows-amd64": "308ba485152288fbe722db0fdc74fb71c9b807fa0e0edfb3e1fd2818b8621aa8",
		"windows-arm64": "70ce99d8933bb167f451ea08d75ad8fae3967488e63398d83b50c81d96b63344",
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
