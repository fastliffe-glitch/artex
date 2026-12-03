package sysstat

import (
	"os"
	"path/filepath"
	"runtime"
	"testing"
)

func write(t *testing.T, dir, name, text string) {
	t.Helper()
	if err := os.WriteFile(filepath.Join(dir, name), []byte(text), 0o600); err != nil {
		t.Fatal(err)
	}
}

func TestCPUPercent(t *testing.T) {
	dir := t.TempDir()
	s := &Sampler{procDir: dir}
	write(t, dir, "stat", "cpu 100 0 100 700 100 0 0 0 0 0\n")
	if p := s.CPUPercent(); p != nil {
		t.Fatalf("first sample = %v, want nil", *p)
	}
	write(t, dir, "stat", "cpu 150 0 150 750 150 0 0 0 0 0\n")
	if p := s.CPUPercent(); p == nil || *p != 50 {
		t.Fatalf("second sample = %v, want 50", p)
	}
}

func TestMemory(t *testing.T) {
	dir := t.TempDir()
	s := &Sampler{procDir: dir}
	write(t, dir, "meminfo", "MemTotal: 1000 kB\nMemFree: 100 kB\nMemAvailable: 400 kB\n")
	m := s.Memory()
	if m == nil || m.TotalBytes != 1024000 || m.UsedBytes != 614400 {
		t.Fatalf("memory = %+v", m)
	}
}

func TestUnavailableIsNil(t *testing.T) {
	s := &Sampler{procDir: t.TempDir()}
	if s.CPUPercent() != nil || s.Memory() != nil || Disk("/no/such/path") != nil {
		t.Fatal("unmeasurable values must be nil")
	}
}

func TestDiskReal(t *testing.T) {
	if runtime.GOOS != "linux" {
		t.Skip("linux only")
	}
	d := Disk(t.TempDir())
	if d == nil || d.TotalBytes == 0 || d.UsedBytes > d.TotalBytes {
		t.Fatalf("disk = %+v", d)
	}
}
