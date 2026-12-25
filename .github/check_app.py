"""The guard for the phone app (Hub-Briefing). Opens every page the way Daniel's phone does and says PASS or FAIL.
GitHub runs it before publishing: a FAIL stops the publish, so the version already on the phone stays up.

Run by hand:  python3 check_app.py <folder with the app>
The outside world (hub, fonts, 3D library) is blocked on purpose: a slow hub must never block a good page, and a page
that dies without signal is broken for a home-screen app."""
import functools, http.server, json, os, re, sys, threading

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
PAGES = {  # page -> a part that must be on screen or the page is not really up
    "index.html": "#boot",
    "ops/index.html": "#dial",
    "ops/map.html": "svg",
    "ops/web.html": "body",
}
PHONE = {"width": 393, "height": 852}
fails = []


def check(name, ok, why=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  ({why})"))
    if not ok:
        fails.append(name)


# 1. Every file the phone saves for offline use is really there. One missing file breaks the whole offline copy.
for sw in ("sw.js", "ops/sw.js"):
    p = os.path.join(ROOT, sw)
    if not os.path.exists(p):
        check(f"{sw} exists", False, "missing")
        continue
    shell = re.search(r"SHELL=\[(.*?)\]", open(p, encoding="utf-8").read(), re.S)
    names = re.findall(r"'([^']+)'", shell.group(1)) if shell else []
    gone = [n for n in names if n != "./" and not os.path.exists(os.path.join(ROOT, os.path.dirname(sw), n))]
    check(f"{sw}: all {len(names)} saved files exist", bool(names) and not gone, ", ".join(gone) or "no file list found")

# 2. The home-screen card (name, icon) can be read
for m in ("manifest.json", "ops/manifest.json"):
    try:
        d = json.load(open(os.path.join(ROOT, m), encoding="utf-8"))
        gone = [i["src"] for i in d["icons"] if not os.path.exists(os.path.join(ROOT, os.path.dirname(m), i["src"]))]
        check(f"{m}: name and icons", bool(d.get("name")) and not gone, "missing " + ", ".join(gone))
    except Exception as e:
        check(f"{m}: name and icons", False, str(e)[:120])

# 3. Open each page at phone size
from playwright.sync_api import sync_playwright


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_port}/"

with sync_playwright() as pw:
    exe = os.environ.get("CHROME_PATH")
    b = pw.chromium.launch(executable_path=exe) if exe else pw.chromium.launch()
    for page_path, must in PAGES.items():
        ctx = b.new_context(viewport=PHONE, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers="block")
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e).splitlines()[0]))
        page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
        try:
            res = page.goto(base + page_path, wait_until="load", timeout=20000)
            page.wait_for_timeout(2500)
            code = [e for e in errs if "Failed to fetch" not in e and "THREE" not in e]
            check(f"{page_path}: opens", res is not None and res.ok, f"status {res.status if res else 'none'}")
            check(f"{page_path}: no code errors", not code, "; ".join(code)[:200])
            check(f"{page_path}: main part is there", page.locator(must).first.is_visible(), f"{must} not visible")
            wide = page.evaluate("Math.max(document.documentElement.scrollWidth, innerWidth)") - PHONE["width"]
            check(f"{page_path}: fits the screen", wide <= 1, f"{wide}px too wide")
            if os.environ.get("SHOTS"):
                page.screenshot(path=os.path.join(os.environ["SHOTS"], page_path.replace("/", "-") + ".png"))
        except Exception as e:
            check(f"{page_path}: opens", False, str(e).splitlines()[0][:200])
        ctx.close()
    b.close()

print(f"\n{'STOP: do not publish.' if fails else 'Safe to publish.'} {len(fails)} failed")
sys.exit(1 if fails else 0)
