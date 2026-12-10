"""Open a site, log in, and save the pages so the search/detail scrapers can be written.

  python I-listings/explore.py itandi            headless
  python I-listings/explore.py reins --show      visible browser window
  python I-listings/explore.py ielove --show

Saves HTML, a screenshot and a list of form fields for each page to data/i-listings/explore/<site>/.
REINS: every page load is counted against listings.reins_monthly_access_cap.
Read-only: it only logs in and looks; it never submits listings or changes anything.
"""
from __future__ import annotations
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "I-listings")]

from core.config import secret  # noqa: E402
from listings import DATA  # noqa: E402
from listings.browser import session  # noqa: E402
from listings import reins_counter  # noqa: E402

SITES = {
    # login URLs: unconfirmed until the first run
    "ielove": {"url": "https://bb.ielove.jp/ielovebb/login/index",
               "id": "IELOVE_LOGIN_ID", "pw": "IELOVE_PASSWORD"},
    "itandi": {"url": "https://itandibb.com/top",
               "id": "ITANDI_LOGIN_ID", "pw": "ITANDI_PASSWORD"},
    # REINS serves an empty page to headless browsers: run with --show. Start page -> #login-button -> login form.
    # Login needs the 規程・ガイドライン checkbox ticked (Leo's declaration, approved 2026-12-09).
    "reins": {"url": "https://system.reins.jp/", "pre_login": "#login-button",
              "agree": "所属機構の規程及びガイドラインを遵守します", "submit": "ログイン",
              "id": "REINS_USER_ID", "pw": "REINS_PASSWORD"},
}


def dump(page, out: Path, name: str) -> None:
    """Save the page. Typed values are blanked first so no ID or password is ever written to disk."""
    out.mkdir(parents=True, exist_ok=True)
    page.eval_on_selector_all(
        "input:not([type=checkbox]):not([type=radio]):not([type=submit]):not([type=button]), textarea",
        """els => { window.__typed = new Map();
                    els.forEach(e => { window.__typed.set(e, e.value); e.value = ''; e.setAttribute('value', ''); }); }""")
    html = page.content()
    fields = page.eval_on_selector_all(
        "input, select, textarea, button, a[href]",
        """els => els.slice(0, 300).map(e => ({tag: e.tagName.toLowerCase(), type: e.type || '',
             name: e.name || '', id: e.id || '',
             text: (e.tagName === 'INPUT' || e.tagName === 'TEXTAREA') ? '' : (e.innerText || '').trim().slice(0, 40),
             href: e.getAttribute('href') || ''}))""")
    page.evaluate("() => { if (window.__typed) { window.__typed.forEach((v, e) => { e.value = v; }); delete window.__typed; } }")
    (out / f"{name}.html").write_text(html, encoding="utf-8")
    page.screenshot(path=str(out / f"{name}.png"), full_page=True)
    (out / f"{name}.fields.json").write_text(json.dumps(fields, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  saved {name}: {page.url}")


def goto(site: str, page, url: str) -> None:
    if site == "reins":
        reins_counter.hit()
    page.goto(url, wait_until="networkidle")


def generic_login(page, login_id: str, password: str, agree: str = "", submit: str = "") -> bool:
    """Fill the first visible text/email field and the password field, tick an agreement box, submit."""
    pw = page.locator("input[type=password]:visible").first
    if pw.count() == 0:
        return False
    user = page.locator(
        "input[type=text]:visible, input[type=email]:visible, input:not([type]):visible").first
    user.fill(login_id)
    pw.fill(password)
    if agree:
        page.get_by_text(agree, exact=False).first.click()
    if submit:
        page.get_by_role("button", name=submit).first.click()
    else:
        pw.press("Enter")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(2000)
    return True


def main() -> None:
    site = sys.argv[1] if len(sys.argv) > 1 else ""
    if site not in SITES:
        sys.exit(f"usage: explore.py {{{'|'.join(SITES)}}} [--show]")
    cfg = SITES[site]
    out = DATA / "explore" / site
    with session(site, headless="--show" not in sys.argv) as ctx:
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        goto(site, page, cfg["url"])
        dump(page, out, "01_start")
        if cfg.get("pre_login") and page.locator(cfg["pre_login"]).count():
            if site == "reins":
                reins_counter.hit()
            page.click(cfg["pre_login"])
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(2000)
            dump(page, out, "01b_login_page")
        if page.locator("input[type=password]:visible").count():
            started = time.time()
            if site == "reins":
                reins_counter.hit()   # the login submit is a page load too
            generic_login(page, secret(cfg["id"]), secret(cfg["pw"]),
                          cfg.get("agree", ""), cfg.get("submit", ""))
            dump(page, out, "02_after_login")
            if site == "ielove" and page.locator("input[type=password]:visible").count() == 0 \
                    and "code" in page.content().lower():
                print("  ielove asked for a 2-step code; see 02_after_login.png (code entry not wired yet)")
                print(f"  login submitted at {started:.0f}")
        else:
            print("  already logged in (saved session)")
    if site == "reins":
        print(f"  REINS accesses this month: {reins_counter.used()} / {reins_counter.cap()}")


if __name__ == "__main__":
    main()
