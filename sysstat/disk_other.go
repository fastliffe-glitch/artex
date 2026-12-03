//go:build !linux

package sysstat

// Disk is not measured on this platform.
func Disk(string) *Usage { return nil }
