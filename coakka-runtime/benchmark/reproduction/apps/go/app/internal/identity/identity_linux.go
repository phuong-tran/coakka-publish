package identity

import (
	"os"
	"path/filepath"
	"strconv"
	"strings"
)

func samePath(left, right string) bool { return left == right }

func Loaded(filename string) string {
	data, err := os.ReadFile("/proc/self/maps")
	if err != nil {
		panic(err)
	}
	paths := map[string]bool{}
	for _, line := range strings.Split(string(data), "\n") {
		start := strings.IndexByte(line, '/')
		if start < 0 {
			continue
		}
		path := line[start:]
		var decoded strings.Builder
		for index := 0; index < len(path); index++ {
			if path[index] == '\\' && index+3 < len(path) {
				value, parseErr := strconv.ParseUint(path[index+1:index+4], 8, 8)
				if parseErr != nil {
					panic(parseErr)
				}
				decoded.WriteByte(byte(value))
				index += 3
			} else {
				decoded.WriteByte(path[index])
			}
		}
		if filepath.Base(decoded.String()) == filename {
			paths[decoded.String()] = true
		}
	}
	if len(paths) != 1 {
		panic("Core loaded-map uniqueness differs")
	}
	for path := range paths {
		return path
	}
	panic("missing map")
}
