import argparse
import json
import sys
from datetime import date
from pathlib import Path

from . import __version__
from .detect import detect
from .io import load_csv, load_ofx
from .report import render_html
from .ics import render_ics


def main(argv=None):
    p = argparse.ArgumentParser(prog="subtrap", description="Find the subscriptions hiding in your bank statement. Nothing leaves your computer.")
    p.add_argument("statement", nargs="+", help="one or more CSV, OFX or QFX exports from your bank or card")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    p.add_argument("--html", metavar="FILE", help="also write a report you can open in a browser")
    p.add_argument("--ics", metavar="FILE", help="calendar reminders 3 days before each renewal")
    p.add_argument("--dayfirst", action="store_true", help="CSV dates look like 31/01/2026")
    p.add_argument("--charges-positive", action="store_true", help="your CSV writes charges as positive numbers")
    p.add_argument("--version", action="version", version=f"subtrap {__version__}")
    a = p.parse_args(argv)
    txns = []
    for path in a.statement:
        if Path(path).suffix.lower() in {".ofx", ".qfx"}:
            try:
                txns += load_ofx(path)
            except (OSError, ValueError) as e:
                p.error(f"{path}: {e}")
        else:
            try:
                txns += load_csv(path, charges_negative=False if a.charges_positive else None, dayfirst=a.dayfirst)
            except OSError as e:
                p.error(f"{path}: {e.strerror or e}")
            except (ValueError, UnicodeError) as e:
                hint = ""
                if "columns" in str(e):
                    hint = ("\n  Your bank uses column names subtrap doesn't know yet. Post the header row (no amounts!) at"
                            "\n  https://github.com/hacker20028/subtrap/issues/4 and we'll add it.")
                elif "date" in str(e) and not a.dayfirst:
                    hint = "\n  If your dates look like 31/01/2026, try --dayfirst."
                p.error(f"{path}: {e}{hint}")
    today = max((t.day for t in txns), default=date.today())
    subs = detect(txns, today=today)
    if a.html:
        Path(a.html).write_text(render_html(subs, today), encoding="utf-8")
        print(f"  report written to {a.html}", file=sys.stderr)
    if a.ics:
        Path(a.ics).write_text(render_ics(subs, today), encoding="utf-8", newline="")
        print(f"  reminders written to {a.ics}", file=sys.stderr)
    if a.json:
        json.dump([{**s.__dict__, "first": str(s.first), "last": str(s.last)} for s in subs], sys.stdout, indent=2)
        print()
        return
    active = [s for s in subs if "looks stopped" not in s.flags]
    if not subs:
        print("No recurring charges found. Either you're very disciplined or the statement needs more months (3+ works best).")
        return
    print(f"\n  subtrap found {len(active)} active subscription(s)\n")
    for s in subs:
        tag = "  " + ", ".join(s.flags) if s.flags else ""
        print(f"  {s.name:<22} {s.amount:>8.2f} {s.cadence:<9} = {s.yearly_cost:>8.2f}/yr{tag}")
        if s.cancel_url and "looks stopped" not in s.flags:
            print(f"  {'':<22} cancel: {s.cancel_url}")
    total = sum(s.yearly_cost for s in active)
    print(f"\n  Total: {total:,.2f} a year ({total / 12:,.2f} a month)\n")
