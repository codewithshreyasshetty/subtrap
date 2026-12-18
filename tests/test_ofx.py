"""OFX/QFX test statements are generated from fictional transactions."""
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

from subtrap.io import Txn, load_csv


class OfxImport(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def test_sgml_qfx_with_legacy_charset(self):
        from subtrap.io import load_ofx

        path = self.root / "fiction.QFX"
        path.write_bytes((
            "OFXHEADER:100\r\nDATA:OFXSGML\r\nVERSION:102\r\nENCODING:USASCII\r\n"
            "CHARSET:1252\r\n\r\n"
            "<OFX><BANKMSGSRSV1><STMTTRNRS><STMTRS><BANKTRANLIST>"
            "<STMTTRN><DTPOSTED>20260105123000.000[-5:EST]<TRNAMT>-7.25"
            "<NAME>Café &amp; Fiction<MEMO>Monthly payment</STMTTRN>"
            "<STMTTRN><DTPOSTED>20260205<TRNAMT>-7.25<MEMO>Café &amp; Fiction</STMTTRN>"
            "<STMTTRN><DTPOSTED>20260106<TRNAMT>100.00<NAME>Fictional credit</STMTTRN>"
            "</BANKTRANLIST></STMTRS></STMTTRNRS></BANKMSGSRSV1></OFX>"
        ).encode("cp1252"))
        self.assertEqual(load_ofx(path), [
            Txn(date(2026, 1, 5), "Café & Fiction", 7.25),
            Txn(date(2026, 2, 5), "Café & Fiction", 7.25),
        ])

    def test_xml_matches_csv_and_cli_accepts_mixed_files(self):
        from subtrap.io import load_ofx

        ofx = self.root / "charges.ofx"
        ofx.write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<?OFX OFXHEADER="200" VERSION="220"?>\n'
            '<OFX><CREDITCARDMSGSRSV1><CCSTMTTRNRS><CCSTMTRS><BANKTRANLIST>'
            '<STMTTRN><DTPOSTED>20260105</DTPOSTED><TRNAMT>-7.25</TRNAMT>'
            '<NAME>Example Club</NAME></STMTTRN>'
            '<STMTTRN><DTPOSTED>20260205</DTPOSTED><TRNAMT>-7.25</TRNAMT>'
            '<MEMO>Example Club</MEMO></STMTTRN>'
            '</BANKTRANLIST></CCSTMTRS></CCSTMTTRNRS></CREDITCARDMSGSRSV1></OFX>',
            encoding="utf-8",
        )
        csv = self.root / "equivalent.csv"
        csv.write_text("Date,Description,Amount\n2026-01-05,Example Club,-7.25\n"
                       "2026-02-05,Example Club,-7.25\n", encoding="utf-8")
        self.assertEqual(load_ofx(ofx), load_csv(csv))

        extra = self.root / "next.csv"
        extra.write_text("Date,Description,Amount\n05/03/2026,Example Club,7.25\n",
                         encoding="utf-8")
        result = subprocess.run(
            [sys.executable, "-m", "subtrap", str(ofx), str(extra), "--json",
             "--dayfirst", "--charges-positive"],
            capture_output=True, text=True, check=True,
        )
        item, = json.loads(result.stdout)
        self.assertEqual((item["cadence"], item["charges"], item["last"], item["yearly_cost"]),
                         ("monthly", 3, "2026-03-05", 87.0))

    def test_invalid_records_and_empty_statement(self):
        from subtrap.io import load_ofx

        path = self.root / "statement.ofx"
        rows = [
            ("20260230", "-1", "Invalid day"),
            ("20260105", "not an amount", "Invalid amount"),
            ("20260105", "-inf", "Non-finite amount"),
            ("20260105", "-1", ""),
        ]
        body = "".join(
            f"<STMTTRN><DTPOSTED>{day}</DTPOSTED><TRNAMT>{amount}</TRNAMT>"
            f"<NAME>{name}</NAME></STMTTRN>" for day, amount, name in rows
        )
        for content in (body, ""):
            with self.subTest(content=content):
                path.write_text(f"<OFX><BANKTRANLIST>{content}</BANKTRANLIST></OFX>", encoding="utf-8")
                self.assertEqual(load_ofx(path), [])

    def test_invalid_ofx_error_has_filename(self):
        path = self.root / "invalid.ofx"
        path.write_text("<OFX><BANKTRANLIST>", encoding="utf-8")
        result = subprocess.run(
            [sys.executable, "-m", "subtrap", str(path)], capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn(str(path), result.stderr)
        self.assertNotIn("Traceback", result.stderr)
