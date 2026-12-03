// Package sysstat reads real host measurements for the console. A value that
// cannot be measured is reported as nil, never as zero.
package sysstat

import (
	"os"
	"strconv"
	"strings"
	"sync"
)

// Usage is a used/total pair in bytes.
type Usage struct {
	UsedBytes  uint64 `json:"used_bytes"`
	TotalBytes uint64 `json:"total_bytes"`
}

// Sampler keeps the previous CPU counters, since CPU load is a rate.
type Sampler struct {
	procDir string // empty means /proc

	mu          sync.Mutex
	busy, total uint64
}

func (s *Sampler) read(name string) (string, bool) {
	dir := s.procDir
	if dir == "" {
		dir = "/proc"
	}
	b, err := os.ReadFile(dir + "/" + name)
	return string(b), err == nil
}

// CPUPercent returns the CPU load since the previous call. It is nil on the
// first call and wherever /proc/stat is unavailable.
func (s *Sampler) CPUPercent() *float64 {
	text, ok := s.read("stat")
	if !ok {
		return nil
	}
	line, _, _ := strings.Cut(text, "\n")
	f := strings.Fields(line)
	if len(f) < 6 || f[0] != "cpu" {
		return nil
	}
	var busy, total uint64
	// user nice system idle iowait irq softirq steal; guest time is already in user.
	for i, v := range f[1:min(len(f), 9)] {
		n, err := strconv.ParseUint(v, 10, 64)
		if err != nil {
			return nil
		}
		total += n
		if i != 3 && i != 4 {
			busy += n
		}
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	prevBusy, prevTotal := s.busy, s.total
	s.busy, s.total = busy, total
	if prevTotal == 0 || total <= prevTotal || busy < prevBusy {
		return nil
	}
	p := min(100, float64(busy-prevBusy)/float64(total-prevTotal)*100)
	return &p
}

// Memory returns host memory use (MemTotal - MemAvailable). Inside a container
// without LXCFS these are the host's figures, not the cgroup limit.
func (s *Sampler) Memory() *Usage {
	text, ok := s.read("meminfo")
	if !ok {
		return nil
	}
	var total, avail uint64
	var haveAvail bool
	for _, line := range strings.Split(text, "\n") {
		f := strings.Fields(line)
		if len(f) < 2 {
			continue
		}
		n, err := strconv.ParseUint(f[1], 10, 64)
		if err != nil {
			continue
		}
		switch f[0] {
		case "MemTotal:":
			total = n * 1024
		case "MemAvailable:":
			avail, haveAvail = n*1024, true
		}
	}
	if total == 0 || !haveAvail || avail > total {
		return nil
	}
	return &Usage{UsedBytes: total - avail, TotalBytes: total}
}
