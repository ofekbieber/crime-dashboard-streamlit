"""
browser_check.py — the browser check: starts the real app with `streamlit run`, opens every page in Chromium,
works the filters, and saves screenshots, load times and browser errors.

    pip install -r requirements-dev.txt
    python -m playwright install chromium
    python tests/browser_check.py            # or: python tests/browser_check.py --url https://<app>.streamlit.app

Writes tests/screenshots/*.png and tests/screenshots/report.md. Exit code 1 if a page shows a Streamlit error,
a chart is missing, or the browser logs an error.
"""
import argparse
import os
import signal
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "tests", "screenshots")

# page path, minimum Plotly charts on first load, steps: (description, action)
PAGES = [
    ("", "home", 0, []),
    ("q1", "q1", 4, [("שנה 2023", ("select", "שנה", "2023")), ("תצוגת עמודות", ("radio", "עמודות")), ("לשונית ב", ("tab", "ב · מצב כלכלי ופשיעה")),
                     ("לשונית ג", ("tab", "ג · פיזור לפי מחוז"))]),
    ("q2", "q2", 5, [("לשונית המפה", ("tab", "ב · מפה ואשכולות")), ("צביעה לפי אשכולות", ("radio", "אשכולות הרכב הפשיעה"))]),
    ("q3", "q3", 3, [("כל הזוגות", ("radio", "כל הזוגות")), ("לשונית 7 באוקטובר", ("tab", "ב · 7 באוקטובר")), ("לשונית מגמות", ("tab", "ג · מגמות לאורך השנים"))]),
    ("data", "data", 0, []),
]


def wait_ready(url, timeout=90):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with urllib.request.urlopen(url.rstrip("/") + "/_stcore/health", timeout=3) as r:
                if r.status == 200:
                    return time.time() - t0
        except Exception:
            time.sleep(1)
    raise SystemExit(f"the app did not start at {url}")


def settle(page, timeout=60):
    """Wait until Streamlit stops running the script and the charts are drawn."""
    page.wait_for_selector('[data-testid="stApp"]', timeout=timeout * 1000)
    t0 = time.time()
    while time.time() - t0 < timeout:
        running = page.locator('[data-testid="stStatusWidget"]').count()
        if not running:
            break
        time.sleep(0.3)
    page.wait_for_timeout(1500)


def act(page, action):
    kind = action[0]
    if kind == "tab":
        page.get_by_role("tab", name=action[1]).click()
    elif kind == "radio":
        page.get_by_text(action[1], exact=True).first.click()
    elif kind == "select":
        page.get_by_label(action[1]).first.click()
        page.get_by_role("option", name=action[2]).click()
    settle(page)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", help="an app that is already running (default: start one locally)")
    ap.add_argument("--port", type=int, default=8599)
    ap.add_argument("--chrome", help="path to a Chrome/Chromium executable (default: Playwright's Chromium)")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    proc = None
    url = a.url
    if not url:
        url = f"http://localhost:{a.port}"
        proc = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app.py", "--server.headless", "true", "--server.port", str(a.port)],
                                cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    lines, failed = ["# בדיקת דפדפן", "", f"כתובת: {url}", ""], False
    try:
        lines.append(f"זמן עלייה של השרת: {wait_ready(url):.1f} שניות")
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=a.chrome) if a.chrome else pw.chromium.launch()
            for width, label in ((1400, "desktop"), (390, "mobile")):
                ctx = browser.new_context(viewport={"width": width, "height": 900}, locale="he-IL")
                page = ctx.new_page()
                errors = []
                page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda e: errors.append(str(e)))
                lines += ["", f"## {label} ({width}px)", "", "| דף | זמן טעינה | תרשימים | שגיאות Streamlit | שגיאות דפדפן |", "|---|---|---|---|---|"]
                for path, name, min_charts, steps in PAGES:
                    errors.clear()
                    t0 = time.time()
                    page.goto(f"{url}/{path}")
                    settle(page)
                    load = time.time() - t0
                    charts = page.locator(".js-plotly-plot").count()
                    st_err = page.locator('[data-testid="stException"]').count()
                    page.screenshot(path=os.path.join(OUT, f"{name}_{label}.png"), full_page=True)
                    for i, (desc, action) in enumerate(steps if label == "desktop" else []):
                        try:
                            act(page, action)
                            page.screenshot(path=os.path.join(OUT, f"{name}_{label}_{i + 1}.png"), full_page=True)
                            st_err += page.locator('[data-testid="stException"]').count()
                        except Exception as e:
                            errors.append(f"{desc}: {e}")
                    ok = charts >= min_charts and not st_err and not [e for e in errors if "favicon" not in e]
                    failed |= not ok
                    lines.append(f"| {name} | {load:.1f} s | {charts} (מינימום {min_charts}) | {st_err} | {'; '.join(errors)[:300] or '—'} |")
                ctx.close()
            browser.close()
    finally:
        if proc:
            proc.send_signal(signal.SIGINT)
            try:
                proc.wait(10)
            except subprocess.TimeoutExpired:
                proc.kill()
    lines += ["", "תוצאה: " + ("נכשל" if failed else "עבר"), ""]
    open(os.path.join(OUT, "report.md"), "w", encoding="utf-8").write("\n".join(lines))
    print("\n".join(lines))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
