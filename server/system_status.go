package server

import (
	"context"
	"net/http"
	"time"

	"github.com/Autumn-27/artex/sysstat"
)

const systemDBTimeout = 2 * time.Second

var (
	processStarted = time.Now()
	hostSampler    sysstat.Sampler
)

type databaseStatus struct {
	Up        bool   `json:"up"`
	LatencyMS *int64 `json:"latency_ms"`
	SizeBytes *int64 `json:"size_bytes"`
}

type systemStatus struct {
	CheckedAt     time.Time      `json:"checked_at"`
	UptimeSeconds int64          `json:"uptime_seconds"`
	CPUPercent    *float64       `json:"cpu_percent"`
	Memory        *sysstat.Usage `json:"memory"`
	Disk          *sysstat.Usage `json:"disk"`
	Database      databaseStatus `json:"database"`
}

// GET /api/system/status reports measured host and database health. It needs a
// session (requireAuth), and database errors are not echoed to the caller.
func (s *Server) systemStatus(w http.ResponseWriter, r *http.Request) {
	out := systemStatus{
		CheckedAt:     time.Now().UTC(),
		UptimeSeconds: int64(time.Since(processStarted).Seconds()),
		CPUPercent:    hostSampler.CPUPercent(),
		Memory:        hostSampler.Memory(),
	}
	if s.m != nil {
		out.Disk = sysstat.Disk(s.m.dir)
		if s.m.pg != nil {
			ctx, cancel := context.WithTimeout(r.Context(), systemDBTimeout)
			defer cancel()
			start := time.Now()
			if err := s.m.pg.PingContext(ctx); err == nil {
				ms := time.Since(start).Milliseconds()
				out.Database = databaseStatus{Up: true, LatencyMS: &ms}
				var size int64
				if err := s.m.pg.QueryRowContext(ctx, `SELECT pg_database_size(current_database())`).Scan(&size); err == nil {
					out.Database.SizeBytes = &size
				}
			}
		}
	}
	w.Header().Set("Cache-Control", "no-store")
	writeJSON(w, http.StatusOK, out)
}
