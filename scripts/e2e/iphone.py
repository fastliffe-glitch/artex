#!/usr/bin/env python3
"""Sign in through the UI on an emulated iPhone (Playwright WebKit) and visit
the console pages. WebKit emulation is close to Safari but is not a real iPhone.
"""

import os
import sys

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8787"
OUT = "e2e-screenshots"
PAGES = [
    "dashboard", "chat", "function/tasks", "function/findings", "function/assets",
    "function/traffic", "system/agents", "system/llm", "system/settings",
    "system/logs", "system/intercept/approvals",
]
problems, notes = [], []


def overflow(page):
    return page.evaluate("document.documentElement.scrollWidth - window.innerWidth")


def main():
    with open(os.environ["E2E_PASSWORD_FILE"], encoding="utf-8") as f:
        password = f.read()
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as p:
        browser = p.webkit.launch()
        context = browser.new_context(**p.devices["iPhone 13"], locale="en-US")
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(f"{BASE}/login/")
        page.locator("#password").wait_for()
        page.screenshot(path=f"{OUT}/login.png", full_page=True)
        page.locator("#password").fill(password)
        page.locator("#agree-terms").click()
        page.locator("button[type=submit]").click()
        page.wait_for_url("**/function/tasks**", timeout=20000)
        notes.append("UI login works")
        for name in PAGES:
            errors.clear()
            page.goto(f"{BASE}/{name}/")
            page.wait_for_timeout(7000 if name == "dashboard" else 3000)
            page.screenshot(path=f"{OUT}/{name.replace('/', '-')}.png")
            if "/login" in page.url:
                problems.append(f"{name}: redirected to login")
            if overflow(page) > 1:
                problems.append(f"{name}: page scrolls sideways by {overflow(page)}px")
            if errors:
                problems.append(f"{name}: script error {errors[0][:200]}")
            if name == "dashboard":
                for label in ["System health", "Database", "Uptime"]:
                    if not page.get_by_text(label, exact=True).first.is_visible():
                        problems.append(f"dashboard: '{label}' not visible")
                if page.get_by_text("System status unavailable").count():
                    problems.append("dashboard: system status reports an error")
        browser.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        problems.append(f"browser check stopped: {str(e)[:300]}")
    for n in notes:
        print(f"::notice title=iphone::{n}")
    print(f"::notice title=iphone::{len(PAGES)} pages planned, {len(problems)} problems")
    for item in problems:
        print(f"::error title=iphone::{item}")
    sys.exit(1 if problems else 0)
