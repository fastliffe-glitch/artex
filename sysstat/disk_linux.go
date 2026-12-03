package sysstat

import "syscall"

// Disk returns the use of the filesystem holding path, nil if it cannot be read.
// Used plus free-to-unprivileged is the total, as df computes its percentage.
func Disk(path string) *Usage {
	var st syscall.Statfs_t
	if err := syscall.Statfs(path, &st); err != nil || st.Blocks == 0 {
		return nil
	}
	size := uint64(st.Bsize)
	used := (st.Blocks - st.Bfree) * size
	return &Usage{UsedBytes: used, TotalBytes: used + st.Bavail*size}
}
