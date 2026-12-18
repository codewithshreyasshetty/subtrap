"""A single self-contained HTML report. No scripts, no external requests."""
from html import escape


def render_html(subs, today):
    active = [s for s in subs if "looks stopped" not in s.flags]
    total = sum(s.yearly_cost for s in active)
    rows = []
    for s in sorted(subs, key=lambda s: -s.yearly_cost):
        stopped = "looks stopped" in s.flags
        flags = "".join(f'<span class="flag">{escape(f)}</span>' for f in s.flags)
        cancel = ""
        if s.cancel_url and not stopped and s.cancel_url.startswith(("https://", "http://")):
            cancel = f'<a href="{escape(s.cancel_url)}" rel="noopener noreferrer">cancel</a>'
        rows.append(
            f'<tr class="{"stopped" if stopped else ""}"><td>{escape(s.name)}{flags}</td>'
            f"<td>{s.amount:,.2f}</td><td>{escape(s.cadence)}</td><td>{s.yearly_cost:,.2f}</td>"
            f"<td>{s.charges}</td><td>{escape(str(s.last))}</td><td>{cancel}</td></tr>"
        )
    body = "\n".join(rows) or '<tr><td colspan="7">No recurring charges found.</td></tr>'
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>subtrap report</title>
<style>
body{{font:15px/1.5 system-ui,sans-serif;max-width:860px;margin:2rem auto;padding:0 1rem;color:#1a1a1a}}
h1{{margin-bottom:.2rem}} .total{{font-size:1.4rem;margin:1rem 0}}
table{{border-collapse:collapse;width:100%}} th,td{{text-align:left;padding:.45rem .6rem;border-bottom:1px solid #e3e3e3}}
td:nth-child(2),td:nth-child(4){{font-variant-numeric:tabular-nums}}
.flag{{display:inline-block;margin-left:.4rem;padding:0 .45rem;border-radius:9px;background:#fde8d8;font-size:.8rem}}
tr.stopped{{color:#999}} .note{{color:#666;font-size:.85rem;margin-top:1.5rem}}
@media (prefers-color-scheme:dark){{body{{background:#161616;color:#eee}} th,td{{border-color:#333}} .flag{{background:#5a3520}}}}
</style></head><body>
<h1>subtrap</h1>
<div>{len(active)} active subscription(s), statement up to {escape(str(today))}</div>
<div class="total">Total: <b>{total:,.2f}</b> a year ({total / 12:,.2f} a month)</div>
<table><thead><tr><th>Subscription</th><th>Amount</th><th>Cadence</th><th>Per year</th><th>Charges</th><th>Last</th><th></th></tr></thead>
<tbody>
{body}
</tbody></table>
<p class="note">Made by subtrap on your own computer. Nothing was uploaded.</p>
</body></html>
"""
