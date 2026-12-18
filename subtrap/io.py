"""Read bank and card statement exports."""
import csv
import math
import re
from dataclasses import dataclass
from datetime import date, datetime
from html import unescape
from pathlib import Path
from xml.etree import ElementTree

DATE_COLS = ["date", "transaction date", "posted date", "posting date", "trans. date", "booking date"]
DESC_COLS = ["description", "merchant", "payee", "name", "details", "narrative", "memo"]
AMT_COLS = ["amount", "transaction amount", "amount (usd)", "value"]
DEBIT_COLS = ["debit", "withdrawal", "withdrawals", "money out"]
CREDIT_COLS = ["credit", "deposit", "deposits", "money in"]
DATE_FORMATS = ["%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d", "%d %b %Y", "%b %d, %Y"]


@dataclass(frozen=True)
class Txn:
    day: date
    description: str
    amount: float  # positive = money out (a charge)


def _find(header, names):
    low = {h.strip().lower(): h for h in header}
    for n in names:
        if n in low:
            return low[n]
    return None


def parse_date(s, dayfirst=False):
    s = s.strip()
    fmts = DATE_FORMATS if not dayfirst else ["%d/%m/%Y", "%d-%m-%Y"] + DATE_FORMATS
    for f in fmts:
        try:
            return datetime.strptime(s, f).date()
        except ValueError:
            pass
    raise ValueError(f"unrecognised date: {s!r}")


def parse_amount(s):
    s = (s or "").strip()
    if not s:
        return None
    neg = s.startswith("(") and s.endswith(")")
    s = re.sub(r"[^\d.\-]", "", s)
    if s in ("", "-", "."):
        return None
    v = float(s)
    return -v if neg else v


def load_csv(path, charges_negative=None, dayfirst=False):
    """Return a list of Txn charges (money out, positive amounts).

    charges_negative: True if your bank writes charges as negative numbers
    (most do). None = guess from the data.
    """
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return []
    header = rows[0].keys()
    dc, sc = _find(header, DATE_COLS), _find(header, DESC_COLS)
    ac, dbc, crc = _find(header, AMT_COLS), _find(header, DEBIT_COLS), _find(header, CREDIT_COLS)
    if not dc or not sc or not (ac or dbc):
        raise ValueError(f"couldn't find date/description/amount columns in {list(header)}")
    out = []
    raw = []
    for r in rows:
        try:
            d = parse_date(r[dc], dayfirst)
        except ValueError:
            continue
        if ac:
            v = parse_amount(r[ac])
        else:
            deb, cre = parse_amount(r.get(dbc)), parse_amount(r.get(crc)) if crc else None
            v = -abs(deb) if deb else (abs(cre) if cre else None)
        if v is None:
            continue
        raw.append((d, r[sc].strip(), v))
    if charges_negative is None:
        charges_negative = sum(1 for _, _, v in raw if v < 0) >= len(raw) / 2 or dbc is not None
    for d, desc, v in raw:
        charge = -v if charges_negative else v
        if charge > 0:
            out.append(Txn(d, desc, round(charge, 2)))
    return out


def _ofx_xml_records(data):
    def tag(node):
        return node.tag.rsplit("}", 1)[-1].upper()

    try:
        root = ElementTree.fromstring(data)
    except ElementTree.ParseError as e:
        raise ValueError("invalid OFX XML statement") from e
    if tag(root) != "OFX":
        raise ValueError("missing OFX statement")
    for node in root.iter():
        if tag(node) == "STMTTRN":
            yield {tag(child): (child.text or "").strip() for child in node}


def _ofx_sgml_records(data):
    # OFX 1.x header precedes the SGML payload; leaf tags may omit end tags.
    start = re.search(rb"<OFX\s*>", data, re.I)
    if not start:
        raise ValueError("missing OFX statement")
    header = {key.upper(): value for key, value in
              re.findall(rb"^(\w+):[ \t]*([^\r\n]+)", data[:start.start()], re.M)}
    charset = header.get(b"CHARSET", b"").strip().upper()
    encoding = header.get(b"ENCODING", b"").strip().upper()
    if charset in (b"1252", b"WINDOWS-1252", b"CP1252"):
        codec = "cp1252"
    elif charset in (b"8859-1", b"ISO-8859-1"):
        codec = "iso-8859-1"
    elif encoding == b"USASCII" and charset in (b"", b"NONE"):
        codec = "ascii"
    else:
        codec = "utf-8"
    try:
        text = data[start.start():].decode(codec)
    except UnicodeError as e:
        raise ValueError("cannot decode OFX statement text") from e
    if not re.search(r"</OFX\s*>\s*$", text, re.I):
        raise ValueError("OFX statement has no closing OFX tag")
    for row in re.findall(r"<STMTTRN\s*>(.*?)</STMTTRN\s*>", text, re.I | re.S):
        fields = re.findall(r"<(DTPOSTED|TRNAMT|NAME|MEMO)\s*>([^<]*)", row, re.I)
        yield {key.upper(): unescape(value.strip()) for key, value in fields}


def load_ofx(path):
    """Return money-out Txns from a local OFX/QFX bank or card statement."""
    data = Path(path).read_bytes()
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]
    if data.lstrip()[:10].upper() == b"OFXHEADER:":
        records = _ofx_sgml_records(data)
    else:
        records = _ofx_xml_records(data)

    out = []
    for row in records:
        posted = row.get("DTPOSTED", "")[:8]
        desc = row.get("NAME") or row.get("MEMO")
        if not desc or not re.fullmatch(r"[0-9]{8}", posted):
            continue
        try:
            day = datetime.strptime(posted, "%Y%m%d").date()
            amount = float(row.get("TRNAMT", ""))
        except ValueError:
            continue
        if math.isfinite(amount) and amount < 0:
            out.append(Txn(day, desc, round(-amount, 2)))
    return out
