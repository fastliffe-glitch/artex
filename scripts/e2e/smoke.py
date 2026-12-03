#!/usr/bin/env python3
"""End-to-end checks against a freshly started docker compose stack (CI only).

It sets and changes the admin password: never point it at a real instance.
Results are printed as GitHub annotations. Standard library only.
"""

import json
import os
import re
import secrets
import subprocess
import sys
import time
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8787"
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"{'PASS' if ok else 'FAIL'} {name} {'' if ok else detail}", flush=True)


def call(path, body=None, token=None, method=None, timeout=15):
    req = urllib.request.Request(
        BASE + path,
        data=None if body is None else json.dumps(body).encode(),
        method=method or ("GET" if body is None else "POST"),
    )
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            code, raw = r.status, r.read()
    except urllib.error.HTTPError as e:
        code, raw = e.code, e.read()
    except OSError as e:
        return 0, str(e)
    try:
        return code, json.loads(raw)
    except ValueError:
        return code, raw.decode(errors="replace")


def compose(*args):
    p = subprocess.run(["docker", "compose", *args], capture_output=True, text=True, check=True)
    return p.stdout + p.stderr


def wait(path, want, seconds=180):
    end = time.time() + seconds
    while time.time() < end:
        if call(path, timeout=5)[0] == want:
            return True
        time.sleep(3)
    return False


def health_state():
    cid = compose("ps", "-q", "artex").strip()
    return subprocess.run(
        ["docker", "inspect", "-f", "{{.State.Health.Status}}", cid],
        capture_output=True, text=True, check=True,
    ).stdout.strip()


def run():
    check("ready answers 200", wait("/api/ready", 200))
    for _ in range(40):
        if health_state() == "healthy":
            break
        time.sleep(3)
    check("container healthcheck is healthy", health_state() == "healthy", health_state())

    code, body = call("/api/auth/status")
    check("fresh install is not initialised", code == 200 and body.get("initialized") is False, f"{code} {body}")
    for path in ["/api/system/status", "/api/tasks", "/api/agents", "/api/settings", "/api/logs"]:
        code, _ = call(path)
        check(f"anonymous GET {path} is refused", code == 401, str(code))

    password = secrets.token_urlsafe(24)
    code, _ = call("/api/auth/init", {"password": password, "setup_token": "wrong"})
    check("setup with a wrong token is refused", code == 403, str(code))
    found = re.findall(r"Setup token for the /setup page: ([0-9a-f]{32})", compose("logs", "artex"))
    check("setup token is printed on the console", found)
    setup = found[-1]
    print(f"::add-mask::{setup}")
    print(f"::add-mask::{password}")
    code, _ = call("/api/auth/init", {"password": "short", "setup_token": setup})
    check("short password is refused", code == 400, str(code))
    code, body = call("/api/auth/init", {"password": password, "setup_token": setup})
    check("setup succeeds", code == 200 and body.get("token"), str(code))
    code, _ = call("/api/auth/init", {"password": password, "setup_token": setup})
    check("second setup is refused", code == 403, str(code))

    code, _ = call("/api/auth/login", {"username": "ARTEX", "password": "not-the-password"})
    check("wrong password is refused", code == 401, str(code))
    code, body = call("/api/auth/login", {"username": "ARTEX", "password": password})
    check("login succeeds", code == 200 and body.get("token"), str(code))
    token = body["token"]
    code, _ = call("/api/tasks", token=token[:-4] + "AAAA")
    check("tampered session token is refused", code == 401, str(code))

    for path in [
        "/api/health", "/api/stats", "/api/tasks", "/api/agents", "/api/tools", "/api/mcp",
        "/api/skills", "/api/settings", "/api/llm/profiles", "/api/assets", "/api/companies",
        "/api/exploration/findings", "/api/intercept/pending", "/api/intercept/rules",
        "/api/notify/channels", "/api/conversations", "/api/logs", "/api/traffic",
        "/api/tokens/daily", "/api/commands",
    ]:
        code, body = call(path, token=token)
        check(f"signed-in GET {path}", code == 200, f"{code} {str(body)[:200]}")

    code, health = call("/api/health", token=token)
    mode = health.get("isolation", {}).get("mode")
    check("agent isolation is active", mode == "isolated", json.dumps(health.get("isolation")))

    call("/api/system/status", token=token)
    time.sleep(2)
    code, st = call("/api/system/status", token=token)
    check(
        "system status reports measured values",
        code == 200 and st["database"]["up"] and st["database"]["size_bytes"] > 0
        and st["cpu_percent"] is not None and st["memory"] and st["disk"],
        f"{code} {st}",
    )

    compose("restart", "artex")
    check("ready after restart", wait("/api/ready", 200))
    code, _ = call("/api/tasks", token=token)
    check("session survives a restart", code == 200, str(code))

    compose("stop", "postgres")
    check("ready answers 503 when PostgreSQL is down", wait("/api/ready", 503, 30))
    compose("start", "postgres")
    check("ready recovers when PostgreSQL returns", wait("/api/ready", 200))

    new_password = secrets.token_urlsafe(24)
    print(f"::add-mask::{new_password}")
    code, _ = call("/api/auth/change-password",
                   {"old_password": password, "new_password": new_password}, token=token)
    check("password change succeeds", code == 200, str(code))
    code, _ = call("/api/tasks", token=token)
    check("old session is revoked by the password change", code == 401, str(code))

    # Hand the credential to the browser check, outside the repository.
    with open(os.environ["E2E_PASSWORD_FILE"], "w", encoding="utf-8") as f:
        f.write(new_password)

    codes = [call("/api/auth/login", {"username": "ARTEX", "password": "bad"})[0] for _ in range(12)]
    check("repeated bad logins are rate limited", 429 in codes, str(codes))
    # The limiter lives in memory: restart so the browser check can sign in.
    compose("restart", "artex")
    check("ready after limiter reset", wait("/api/ready", 200))


if __name__ == "__main__":
    try:
        run()
    except Exception as e:  # report what ran before failing
        check("smoke script completed", False, repr(e))
    failed = [n for n, ok in results if not ok]
    summary = f"{len(results) - len(failed)}/{len(results)} passed"
    print(f"::notice title=smoke::{summary}")
    for name in failed:
        print(f"::error title=smoke::{name}")
    sys.exit(1 if failed else 0)
