"""Calendar reminders (.ics) a few days before each expected renewal."""
from datetime import timedelta

from .detect import CADENCES

_DAYS = {name: days for name, days, _, _ in CADENCES}


def _esc(text):
    return (str(text).replace("\\", "\\\\").replace(";", "\;")
            .replace(",", "\\,").replace("\n", "\\n"))


def next_renewal(sub, today):
    days = _DAYS.get(sub.cadence)
    if not days:
        return None
    nxt = sub.last
    while nxt <= today:
        nxt = nxt + timedelta(days=round(days))
    return nxt


def render_ics(subs, today, days_before=3):
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//subtrap//renewal reminders//EN"]
    for s in subs:
        if "looks stopped" in s.flags:
            continue
        nxt = next_renewal(s, today)
        if nxt is None:
            continue
        remind = nxt - timedelta(days=days_before)
        desc = f"{s.name} renews around {nxt} for about {s.amount:.2f} ({s.yearly_cost:.2f} a year)."
        if s.cancel_url:
            desc += f" Cancel: {s.cancel_url}"
        uid = f"subtrap-{''.join(c for c in s.name.lower() if c.isalnum())}-{nxt:%Y%m%d}@subtrap"
        lines += [
            "BEGIN:VEVENT", f"UID:{uid}", f"DTSTAMP:{today:%Y%m%d}T000000Z",
            f"DTSTART;VALUE=DATE:{remind:%Y%m%d}",
            f"DTEND;VALUE=DATE:{remind + timedelta(days=1):%Y%m%d}",
            f"SUMMARY:{_esc('Keep or cancel ' + s.name + '?')}",
            f"DESCRIPTION:{_esc(desc)}", "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"
