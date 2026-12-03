"use client";

import * as React from "react";

import { Card, CardContent } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { t } from "@/i18n";
import { api } from "@/lib/api";
import { setVisibleInterval } from "@/lib/polling";
import type { SystemStatus, SystemUsage } from "@/lib/types";

const gb = (n: number) => `${(n / 1024 ** 3).toFixed(1)} GB`;

function uptime(seconds: number): string {
  const d = Math.floor(seconds / 86400);
  const h = Math.floor((seconds % 86400) / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  return `${d}d ${h}h ${m}m`;
}

function Metric({ label, value, percent }: { label: string; value: string; percent?: number }) {
  return (
    <div className="min-w-0">
      <div className="text-[10px] text-muted-foreground">{label}</div>
      <div className="truncate text-sm font-semibold tabular-nums">{value}</div>
      {percent !== undefined && <Progress value={percent} className="mt-1 h-1" />}
    </div>
  );
}

function usage(label: string, u: SystemUsage | null) {
  if (!u?.total_bytes) return <Metric label={label} value="—" />;
  return (
    <Metric
      label={label}
      value={`${gb(u.used_bytes)} / ${gb(u.total_bytes)}`}
      percent={(u.used_bytes / u.total_bytes) * 100}
    />
  );
}

export function SystemHealth() {
  const [status, setStatus] = React.useState<SystemStatus | null>(null);
  const [error, setError] = React.useState("");

  React.useEffect(() => {
    let alive = true;
    const load = async () => {
      try {
        const next = await api.systemStatus();
        if (!alive) return;
        setStatus(next);
        setError("");
      } catch (e) {
        if (alive) setError(e instanceof Error ? e.message : String(e));
      }
    };
    void load();
    const stop = setVisibleInterval(load, 5000);
    return () => {
      alive = false;
      stop();
    };
  }, []);

  const db = status?.database;
  return (
    <Card>
      <CardContent className="space-y-3">
        <div className="text-xs font-semibold">{t("System health")}</div>
        {error && (
          <div role="alert" className="text-xs text-red-500">
            {t("System status unavailable: {error}", { error })}
          </div>
        )}
        {status?.database && (
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
            <Metric
              label={t("CPU")}
              value={status.cpu_percent === null ? "—" : `${status.cpu_percent.toFixed(0)}%`}
              percent={status.cpu_percent ?? undefined}
            />
            {usage(t("Memory"), status.memory)}
            {usage(t("Storage"), status.disk)}
            <Metric
              label={t("Database")}
              value={db?.up ? `${t("Online")} · ${db.latency_ms} ms` : t("Offline")}
            />
            <Metric label={t("Uptime")} value={uptime(status.uptime_seconds)} />
          </div>
        )}
        {status?.checked_at && (
          <div className="text-[10px] text-muted-foreground">
            {t("Last checked: {time}", { time: new Date(status.checked_at).toLocaleTimeString() })}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
