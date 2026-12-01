"""AdventBot 2026: local daily checklist; explicit permission required for browser assistance."""
import argparse
import datetime as dt
import hashlib
import html
import json
import sqlite3
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
BERLIN = ZoneInfo("Europe/Berlin")
VALID_STATES = {"pending", "blocked", "manual", "allowed"}

def load_json(path, default=None):
    if not path.exists() and default is not None:
        return default
    return json.loads(path.read_text(encoding="utf-8"))

def current_day():
    return dt.datetime.now(BERLIN).date()

def active(day):
    return day.year == 2026 and day.month == 12 and 1 <= day.day <= 24

def https_url(url):
    if not isinstance(url, str):
        return False
    p = urlparse(url)
    return p.scheme == "https" and bool(p.hostname) and not p.username and not p.password

def esc(value):
    return html.escape(str(value or ""), quote=True)

def validate_catalog(rows):
    ids = set()
    for row in rows:
        if row["id"] in ids or row["status"] not in VALID_STATES:
            raise ValueError("Invalid calendar catalog")
        ids.add(row["id"])
    return rows

def db_open():
    db = sqlite3.connect(ROOT / "state.db")
    db.execute("CREATE TABLE IF NOT EXISTS daily (day TEXT, calendar_id TEXT, status TEXT, PRIMARY KEY(day, calendar_id))")
    return db

def mark(db, day, calendar_id, status):
    db.execute("INSERT INTO daily VALUES (?, ?, ?) ON CONFLICT(day, calendar_id) DO UPDATE SET status=excluded.status", (day.isoformat(), calendar_id, status))
    db.commit()

def approved(row, approval, day):
    # Fail closed. Both a reviewed catalog entry AND a local approval are required.
    return (active(day) and row["status"] == "allowed"
            and approval.get("explicit_permission") is True
            and approval.get("review_date") == day.isoformat()
            and https_url(row.get("url"))
            and https_url(row.get("terms_url"))
            and approval.get("terms_url") == row["terms_url"]
            and isinstance(approval.get("terms_sha256"), str)
            and len(approval["terms_sha256"]) == 64)

def browser_prepare(row, approval, profile, day):
    """Open and fill only explicitly reviewed fields. No submission in v0.1."""
    if not approved(row, approval, day):
        return "not_approved"
    from playwright.sync_api import sync_playwright
    selectors = approval.get("fields", {})
    if not isinstance(selectors, dict) or not selectors:
        return "adapter_missing"
    if not all(key in {"first_name","last_name","email","street","postal_code","city"} and isinstance(selector, str)
               and isinstance(profile.get(key), str) and profile[key].strip()
               for key, selector in selectors.items()):
        return "profile_or_adapter_missing"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        try:
            context = browser.new_context(accept_downloads=False)
            page = context.new_page()
            page.goto(row["terms_url"], wait_until="domcontentloaded", timeout=25000)
            if page.url != row["terms_url"]:
                return "terms_redirected"
            text = page.locator("body").inner_text(timeout=10000)
            if hashlib.sha256(text.encode("utf-8")).hexdigest() != approval["terms_sha256"]:
                return "terms_changed"
            page.goto(row["url"], wait_until="domcontentloaded", timeout=25000)
            if page.url != approval.get("form_url") or not https_url(page.url):
                return "form_changed"
            if urlparse(page.url).hostname != urlparse(row["url"]).hostname:
                return "unexpected_host"
            if page.locator('iframe[src*="captcha"], [data-sitekey], input[name*="captcha" i]').count():
                return "manual_captcha"
            for key, selector in selectors.items():
                target = page.locator(selector)
                if target.count() != 1 or target.evaluate("el => el.tagName !== 'INPUT' || !['text','email','tel'].includes(el.type)"):
                    return "field_changed"
            for key, selector in selectors.items():
                if page.url != approval.get("form_url"):
                    return "form_changed"
                page.locator(selector).fill(profile[key], timeout=5000)
            # No clicks, consent, account creation, or submission.
            input("Formular vorbereitet. Bitte selbst kontrollieren; Enter schliesst den Browser.")
            return "prepared_only"
        finally:
            browser.close()

def report(rows, statuses, day):
    dest = ROOT / "reports"
    dest.mkdir(exist_ok=True)
    items = []
    for r in rows:
        url = r.get("url") or r["source"]
        label = "Kalender" if r.get("url") else "Recherche"
        link = f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer">{label}</a>' if https_url(url) else ""
        terms = r.get("terms_url")
        terms_link = f' · <a href="{esc(terms)}" target="_blank" rel="noopener noreferrer">Regeln</a>' if https_url(terms) else ""
        status = statuses.get(r["id"], "offen")
        items.append(f'<article><b>{esc(r["name"])}</b><small>{esc(r["status"])} · {esc(status)}</small><p>{esc(r["note"])}</p>{link}{terms_link}</article>')
    done = sum(s == "manual_confirmed" for s in statuses.values())
    document = f"""<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>AdventBot</title><style>
    body{{font:16px system-ui;background:#102b25;color:#fafafa;max-width:760px;margin:auto;padding:16px}}article{{background:#1c4037;padding:15px;margin:10px 0;border-radius:12px}}small{{display:block;color:#b9d1c9;margin-top:5px}}a{{color:#f4d18c}}p{{margin:8px 0}}h1{{margin-bottom:4px}}</style>
    <h1>AdventBot 2026</h1><p>{esc(day)} · {len(rows)} Kalender · {done} manuell bestätigt</p><p>Keine automatischen Teilnahmen in v0.1. Offene Bedingungen sind keine Freigabe.</p>{''.join(items)}</html>"""
    (dest / f"{day.isoformat()}.html").write_text(document, encoding="utf-8")
    (dest / "latest.html").write_text(document, encoding="utf-8")
    print(f"{len(rows)} Kalender, {done} manuell bestaetigt. Bericht: {dest / 'latest.html'}")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mark-done", metavar="ID", help="Mark a participation personally confirmed by the user")
    parser.add_argument("--prepare", metavar="ID", help="Interactive form filling only with explicit reviewed permission")
    args = parser.parse_args()
    day = current_day()
    if not active(day):
        print("AdventBot is inactive outside December 1-24, 2026.")
        return
    rows = validate_catalog(load_json(ROOT / "calendars.json"))
    by_id = {r["id"]:r for r in rows}
    db = db_open()
    try:
        if args.mark_done:
            if args.mark_done not in by_id:
                parser.error("Unknown calendar ID")
            mark(db, day, args.mark_done, "manual_confirmed")
        if args.prepare:
            if args.prepare not in by_id:
                parser.error("Unknown calendar ID")
            existing = db.execute("SELECT status FROM daily WHERE day=? AND calendar_id=?", (day.isoformat(), args.prepare)).fetchone()
            if existing and existing[0] == "manual_confirmed":
                parser.error("Already confirmed for today")
            approvals = load_json(ROOT / "approvals.json", {})
            profile = load_json(ROOT / "profile.json", {})
            status = browser_prepare(by_id[args.prepare], approvals.get(args.prepare, {}), profile, day)
            print(status)
            mark(db, day, args.prepare, status)
        statuses = dict(db.execute("SELECT calendar_id,status FROM daily WHERE day=?", (day.isoformat(),)))
        report(rows, statuses, day)
    finally:
        db.close()

if __name__ == "__main__":
    main()
