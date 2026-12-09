"""
browser_check.py — the browser check: starts the real app with `streamlit run`, opens every page in Chromium,
works the filters and tabs, and checks that each one actually changes what is on screen.

    pip install -r requirements-dev.txt
    python -m playwright install chromium
    python tests/browser_check.py                       # starts the app locally
    python tests/browser_check.py --url https://<app>.streamlit.app

For every page, at desktop (1400px) and mobile (390px) width, it checks:
  - the page loads with no Streamlit error box and no browser error, and draws at least the expected number of charts;
  - every filter step changes the page (its text or its chart data) — a filter that does nothing fails;
  - Streamlit's icons are drawn with the icon font (not as words such as "home");
  - the content is right-to-left, Hebrew text is not aligned to the left edge, and nothing spills sideways off the screen.
It writes tests/screenshots/<page>_<width>[_<step>].png (the whole page, not only the first screen) and
tests/screenshots/report.md. Exit code 1 on any failure.

Two kinds of failed requests are listed but do not fail the check, because they are not the app's:
  - Streamlit's own probe: opening /q1 directly, the browser first asks /q1/_stcore/health, gets 404, and then
    finds the server at /_stcore/health. The check confirms the second request succeeded.
  - a resource on another site that this machine's network refused (a proxy error such as
    ERR_TUNNEL_CONNECTION_FAILED): the street-map tiles (tile.openstreetmap.org), web fonts (fonts.googleapis.com).
    The report lists them as "not checked here"; the map errors they cause in the console are listed with them. The
    map's points and its drawn background do not depend on them, so the map is still checked.
"""
import argparse
import hashlib
import os
import re
import signal
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "tests", "screenshots")

# page path, file name, minimum Plotly charts on first load, steps (description, action) — run at desktop width
PAGES = [
    ("", "home", 0, []),
    ("q1", "q1", 3, [
        ("מסנן שנה → 2023", ("select", "שנה", "2023")),
        ("מסנן אשכול: מ־3", ("select", "אשכול מ־", "3")),
        ("מסנן אשכול: עד 8", ("select", "עד אשכול", "8")),
        ("מסנן גודל אוכלוסייה → לפחות 10,000", ("select", "גודל אוכלוסייה", "לפחות 10,000 תושבים")),
        ("מסנן מחוזות → המרכז", ("ms_type", 'מחוזות (חלוקת הלמ״ס)', "המרכז")),
        ("מסנן מחוזות: ביטול הבחירה (חזרה לכל המחוזות)", ("ms_backspace", 'מחוזות (חלוקת הלמ״ס)')),
        ("פתיחת מסננים נוספים", ("expander", "מסננים נוספים")),
        ("שיעור מקסימלי → 60", ("number", "שיעור פשיעה מקסימלי לכל 1,000 (0 = בלי הגבלה)", "60")),
        ("רשויות מסוימות → חיפה", ("ms_type", "רשויות מסוימות בלבד", "חיפה")),
        ("ביטול הבחירה של חיפה", ("ms_backspace", "רשויות מסוימות בלבד")),
        ("מדד הסקר → שביעות רצון מאזור המגורים", ("radio", "שביעות רצון מאזור המגורים")),
        ("לשונית ב · מצב כלכלי ופשיעה", ("tab", "ב · מצב כלכלי ופשיעה")),
        ("לשונית ג · פיזור לפי מחוז", ("tab", "ג · פיזור לפי מחוז")),
        ("לשונית טבלה", ("tab", "טבלה")),
    ]),
    ("q2", "q2", 4, [
        ("מסנן גודל אוכלוסייה → לפחות 5,000", ("select", "גודל אוכלוסייה", "לפחות 5,000 תושבים")),
        ("צביעת המפה לפי אשכולות", ("radio", "אשכולות הרכב הפשיעה")),
        ("מספר אשכולות K → 4", ("radio", "4", "מספר אשכולות (K)")),
        ("חיפוש רשות במפה → באר שבע", ("ms_type", "חיפוש רשות במפה", "באר שבע")),
        ("מספר אשכולות חברתיים־כלכליים → 2", ("radio", "2", "מספר אשכולות חברתיים־כלכליים")),
        ("לשונית טבלה", ("tab", "טבלה")),
    ]),
    ("q3", "q3", 16, [
        ("זוג להסבר: רבעון → הבא ברשימה", ("select_next", "זוג להסבר: רבעון")),
        ("זוג להסבר: שנה א → הבאה ברשימה", ("select_next", "שנה א")),
        ("מפה: כל הזוגות (בלי בחירת זוג)", ("radio", "כל הזוגות")),
        ("מפה: חזרה לאותו רבעון", ("radio", "אותו רבעון")),
        ("שנים בהשוואה: הסרת השנה האחרונה", ("ms_backspace", "שנים בהשוואה (לפחות 3)")),
        ("הדגשה בלוח הרבעונים → 2023", ("radio", "2023", "מה להדגיש")),
        ("לשונית ב · 7 באוקטובר", ("tab", "ב · 7 באוקטובר")),
        ("כל בועה היא: אופי עבירה", ("radio", "אופי עבירה", "כל בועה היא")),
        ("קטגוריות להצגה → אלימות", ("ms_type", "אילו קטגוריות להציג (ריק = הכול)", "אלימות")),
        ("לשונית ג · מגמות לאורך השנים", ("tab", "ג · מגמות לאורך השנים")),
        ("איך נבחרו המגמות?", ("expander", "איך נבחרו המגמות?")),
    ]),
    ("data", "data", 0, [
        ("לשונית מקורות ושנות ייחוס", ("tab", "מקורות ושנות ייחוס")),
        ("לשונית יחידות ונוסחאות", ("tab", "יחידות ונוסחאות")),
    ]),
]

PROBE = re.compile(r"^https?://[^/]+/[^_][^?]*/_stcore/(health|host-config)")
MAP_ERRORS = re.compile(r"Map error|Style is not done loading|maplibre|AJAXError|tile", re.I)
TILE_URL = re.compile(r"/\d+/\d+/\d+(@2x)?\.(png|jpg|pbf)$")   # a map tile, whatever the server

# what the page looks like, for "did this step change anything": visible text + every chart's data
SIGNATURE_JS = """() => {
  const main = document.querySelector('[data-testid="stMain"]') || document.body;
  const plots = [...document.querySelectorAll('.js-plotly-plot')].map(g => {
    try { return JSON.stringify((g.data || []).map(t => [t.type, t.x, t.y, t.z, t.lat, t.lon, t.values, t.marker && t.marker.color,
                                                         t.node && t.node.label, t.link && t.link.value, t.text]))
                + JSON.stringify(((g.layout || {}).shapes || []).map(sh => [sh.x0, sh.y0, sh.xref])); }
    catch (e) { return 'x'; } });
  return main.innerText + '\\n' + plots.join('|');
}"""

CHECKS_JS = """() => {
  const main = document.querySelector('[data-testid="stMain"]');
  const block = document.querySelector('[data-testid="stMainBlockContainer"]') || document.querySelector('.block-container');
  const icons = [...document.querySelectorAll('[data-testid="stIconMaterial"]')];
  const badIcons = icons.filter(e => e.offsetParent !== null && !/Material Symbols/.test(getComputedStyle(e).fontFamily))
                        .map(e => e.textContent.trim());
  const blockDir = block ? getComputedStyle(block).direction : '?';
  // Hebrew text that is right-to-left but aligned to the left edge (a short line then sits on the wrong side)
  const texts = [...document.querySelectorAll('[data-testid="stMainBlockContainer"] :is(h1, h2, h3, h4, p, li, label)')]
    .filter(e => e.offsetParent !== null && !e.closest('.js-plotly-plot') && /[\u0590-\u05FF]/.test(e.textContent));
  const leftAligned = texts.filter(e => { const cs = getComputedStyle(e); return cs.direction === 'rtl' && cs.textAlign === 'left'; })
                           .map(e => e.textContent.trim().slice(0, 30));
  const overflow = main ? Math.max(0, main.scrollWidth - main.clientWidth) : 0;
  return {badIcons, blockDir, overflow, leftAligned};
}"""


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
    """Wait until Streamlit has stopped running the script and the page has not changed for 2 s.
    Returns the seconds until the last change (the load time, without the 2 s of waiting for quiet)."""
    page.wait_for_selector('[data-testid="stApp"]', timeout=timeout * 1000)
    t0 = time.time()
    last, last_change, quiet = None, t0, 0
    while time.time() - t0 < timeout and quiet < 4:
        running = page.locator('[data-testid="stStatusWidget"]').count()
        sig = (page.locator(".js-plotly-plot").count(), len(page.evaluate("() => (document.querySelector('[data-testid=\"stMain\"]')||document.body).innerText")))
        if sig != last or running:
            last, last_change, quiet = sig, time.time(), 0
        else:
            quiet += 1
        time.sleep(0.5)
    return last_change - t0


def signature(page):
    return hashlib.sha1(page.evaluate(SIGNATURE_JS).encode("utf-8")).hexdigest()


def shoot(page, path, width):
    """A screenshot of the whole page. Streamlit scrolls inside its main element, not the window, so Playwright's
    full_page option only gets the first screen: make the window as tall as the content instead."""
    h = page.evaluate("() => { const m = document.querySelector('[data-testid=\"stMain\"]'); return m ? m.scrollHeight : document.body.scrollHeight }")
    page.set_viewport_size({"width": width, "height": int(min(max(h, 900), 16000))})
    settle(page)
    page.screenshot(path=path)
    page.set_viewport_size({"width": width, "height": 900})
    settle(page)


def act(page, action):
    kind = action[0]
    if kind == "tab":
        page.get_by_role("tab", name=action[1], exact=True).click()
    elif kind == "radio":   # ("radio", option[, group label])
        scope = page.get_by_role("radiogroup", name=action[2], exact=True) if len(action) > 2 else page.locator('[data-testid="stRadio"]')
        scope.locator("label").filter(has_text=re.compile(rf"^\s*{re.escape(action[1])}\s*$")).first.click()
    elif kind == "expander":
        page.locator('[data-testid="stExpander"] summary').filter(has_text=action[1]).first.click()
    elif kind == "number":
        box = page.get_by_label(action[1], exact=True).first
        box.fill(action[2])
        box.press("Enter")
    elif kind == "select_next":
        page.get_by_role("combobox", name=action[1], exact=True).first.click()
        page.keyboard.press("ArrowDown")
        page.keyboard.press("Enter")
    elif kind == "toggle":
        page.locator('[data-testid="stCheckbox"] label').filter(has_text=action[1]).first.click()
    elif kind == "select":
        page.get_by_role("combobox", name=action[1], exact=True).first.click()
        page.get_by_role("option", name=action[2], exact=True).click()
    elif kind == "slider":
        page.locator(f'[data-testid="stSlider"] input[type="range"][aria-label^="{action[1]}"]').first.focus()   # a range slider labels its ends "— start" / "— end"
        page.keyboard.press("PageUp")   # increases in both directions (in a Hebrew browser ArrowRight decreases)
    elif kind == "ms_backspace":
        box = page.get_by_role("combobox", name=action[1], exact=True).first
        box.click()
        page.keyboard.press("Backspace")
        page.keyboard.press("Escape")
    elif kind == "ms_type":
        box = page.get_by_role("combobox", name=action[1], exact=True).first
        box.click()
        page.keyboard.type(action[2])
        page.get_by_role("option", name=action[2], exact=True).first.click()
        page.keyboard.press("Escape")
    return settle(page)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", help="an app that is already running (default: start one locally)")
    ap.add_argument("--port", type=int, default=8599)
    ap.add_argument("--chrome", help="path to a Chrome/Chromium executable (default: Playwright's Chromium)")
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    proc, url = None, a.url
    if not url:
        url = f"http://localhost:{a.port}"
        proc = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app.py", "--server.headless", "true", "--server.port", str(a.port)],
                                cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    lines = ["# בדיקת דפדפן", "", f"כתובת: {url}", ""]
    failed, external, probes = False, set(), set()
    try:
        lines.append(f"זמן עלייה של השרת: {wait_ready(url):.1f} שניות")
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            args = ["--no-sandbox"] if hasattr(os, "geteuid") and os.geteuid() == 0 else []   # Chromium will not run as root otherwise
            proxy_url = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
            kw = {"args": args}
            if proxy_url:   # a machine behind a proxy: the map tiles and web fonts go through it
                kw["proxy"] = {"server": proxy_url, "bypass": "localhost,127.0.0.1"}
            browser = pw.chromium.launch(executable_path=a.chrome, **kw) if a.chrome else pw.chromium.launch(**kw)
            for width, label in ((1400, "desktop"), (390, "mobile")):
                ctx = browser.new_context(viewport={"width": width, "height": 900}, locale="he-IL")
                page = ctx.new_page()
                state = {"errors": [], "blocked": set(), "root_health": False}

                def on_console(m, st=state):
                    if m.type == "error" and "Failed to load resource" not in m.text:
                        st["errors"].append(m.text)

                def on_failed(r, st=state):
                    if "ERR_TUNNEL_CONNECTION_FAILED" in (r.failure or "") or "ERR_PROXY" in (r.failure or ""):
                        st["blocked"].add(r.url.split("?")[0])
                    elif not r.url.startswith(url):
                        st["blocked"].add(r.url.split("?")[0])
                    else:
                        st["errors"].append(f"{r.url.split('?')[0]}: {r.failure}")

                def on_response(r, st=state):
                    u = r.url.split("?")[0]
                    if u.rstrip("/").endswith("/_stcore/health") and not PROBE.match(u) and r.status == 200:
                        st["root_health"] = True
                    if r.status >= 400:
                        if PROBE.match(u) and r.status == 404:
                            probes.add(u.replace(url, ""))
                        else:
                            st["errors"].append(f"{u}: HTTP {r.status}")

                page.on("console", on_console)
                page.on("pageerror", lambda e, st=state: st["errors"].append(f"JS: {e}"))
                page.on("requestfailed", on_failed)
                page.on("response", on_response)
                lines += ["", f"## {label} ({width}px)", "",
                          "| דף | זמן טעינה | תרשימים | שגיאות Streamlit | אייקונים שבורים | כיוון | טקסט עברי מיושר לשמאל | גלישה לרוחב | שגיאות |",
                          "|---|---|---|---|---|---|---|---|---|"]
                step_lines = []
                for path, name, min_charts, steps in PAGES:
                    state["errors"].clear()
                    state["blocked"].clear()
                    page.goto(f"{url}/{path}")
                    load = settle(page)
                    charts = page.locator(".js-plotly-plot").count()
                    st_err = page.locator('[data-testid="stException"]').count()
                    chk = page.evaluate(CHECKS_JS)
                    shoot(page, os.path.join(a.out, f"{name}_{label}.png"), width)
                    if label == "desktop":
                        for i, (desc, action) in enumerate(steps, 1):
                            before = signature(page)
                            try:
                                secs = act(page, action)
                                after = signature(page)
                                exc = page.locator('[data-testid="stException"]').count()
                                changed = after != before
                                ok_step = changed and not exc
                                step_lines.append(f"| {name} | {desc} | {'השתנה' if changed else 'לא השתנה'} | {secs:.1f} s | {'✓' if ok_step else '✗'} |")
                                failed |= not ok_step
                                st_err += exc
                                shoot(page, os.path.join(a.out, f"{name}_{label}_{i}.png"), width)
                            except Exception as e:
                                failed = True
                                step_lines.append(f"| {name} | {desc} | שגיאה: {str(e).splitlines()[0][:120]} | — | ✗ |")
                        chk2 = page.evaluate(CHECKS_JS)
                        chk["badIcons"] = sorted(set(chk["badIcons"]) | set(chk2["badIcons"]))
                        chk["leftAligned"] = list(dict.fromkeys(chk["leftAligned"] + chk2["leftAligned"]))
                    # map errors caused by tiles the network refused belong to the network, not to the app
                    errs = state["errors"]
                    if any(TILE_URL.search(b) or "maplibre" in b for b in state["blocked"]):
                        external.update(f"{e} (בעקבות חסימת שרת המפות)" for e in errs if MAP_ERRORS.search(e))
                        errs = [e for e in errs if not MAP_ERRORS.search(e)]
                    external.update(state["blocked"])
                    ok = (charts >= min_charts and not st_err and not errs and not chk["badIcons"] and not chk["leftAligned"]
                          and chk["blockDir"] == "rtl" and chk["overflow"] <= 2)
                    failed |= not ok
                    lines.append(f"| {name} | {load:.1f} s | {charts} (מינימום {min_charts}) | {st_err} | {', '.join(chk['badIcons']) or '—'} | "
                                 f"{chk['blockDir']} | {len(chk['leftAligned'])}{(' (' + '; '.join(chk['leftAligned'][:3]) + ')') if chk['leftAligned'] else ''} | {chk['overflow']}px | {'; '.join(dict.fromkeys(errs))[:300] or '—'} |")
                if step_lines:
                    lines += ["", "### מסננים ולשוניות (כל צעד חייב לשנות את הדף)", "", "| דף | צעד | הדף | זמן תגובה | תקין |", "|---|---|---|---|---|"] + step_lines
                if probes and not state["root_health"]:
                    failed = True
                    lines += ["", "השרת לא נמצא גם בכתובת השורש /_stcore/health."]
                ctx.close()
            browser.close()
    finally:
        if proc:
            proc.send_signal(signal.SIGINT)
            try:
                proc.wait(10)
            except subprocess.TimeoutExpired:
                proc.kill()
    if probes:
        lines += ["", "בקשות 404 של Streamlit עצמו (בדיקת נתיב הדף לפני נתיב השורש; השרת נמצא בשורש, לא שגיאה של האפליקציה):", ""]
        lines += [f"- {p}" for p in sorted(probes)]
    if external:
        lines += ["", "לא נבדק כאן: משאבים מאתרים אחרים שהרשת של המחשב הזה חסמה (יוצגו אצל צופה עם גישה רגילה לאינטרנט):", ""]
        by_host = {}
        for e in sorted(external):   # one line per site, not one per map tile
            m = re.match(r"^(https?://[^/]+)/", e)
            if m and not e.startswith(("JS", "iV")):
                key = m.group(1)
            elif MAP_ERRORS.search(e) and TILE_URL.search(e.split(" (")[0].split()[-1] if e.split() else ""):
                key = "שגיאות בקונסול על אריחי מפה שלא נטענו"
            else:
                key = e.splitlines()[0][:140]
            by_host[key] = by_host.get(key, 0) + 1
        lines += [f"- {k}" + (f" ({n} בקשות)" if n > 1 else "") for k, n in by_host.items()]
    lines += ["", "תוצאה: " + ("נכשל" if failed else "עבר"), ""]
    open(os.path.join(a.out, "report.md"), "w", encoding="utf-8").write("\n".join(lines))
    print("\n".join(lines))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
