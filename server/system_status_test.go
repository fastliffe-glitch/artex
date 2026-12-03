package server

import (
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
)

func TestSystemStatusReportsDatabaseOutageWithoutDetails(t *testing.T) {
	s, _ := newReadyServer(t, func(context.Context) error { return errors.New("secret-dsn-detail") })
	s.m.dir = t.TempDir()
	rec := httptest.NewRecorder()
	s.systemStatus(rec, httptest.NewRequest(http.MethodGet, "/api/system/status", nil))
	var got systemStatus
	if err := json.Unmarshal(rec.Body.Bytes(), &got); err != nil {
		t.Fatal(err)
	}
	if rec.Code != http.StatusOK || got.Database.Up || got.Database.SizeBytes != nil {
		t.Fatalf("code=%d database=%+v", rec.Code, got.Database)
	}
	if strings.Contains(rec.Body.String(), "secret-dsn-detail") {
		t.Fatal("database error leaked")
	}
}

func TestSystemStatusRequiresSession(t *testing.T) {
	s := &Server{}
	h := s.requireAuth(http.HandlerFunc(s.systemStatus))
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/api/system/status", nil))
	if rec.Code != http.StatusUnauthorized {
		t.Fatalf("code = %d, want 401", rec.Code)
	}
}
