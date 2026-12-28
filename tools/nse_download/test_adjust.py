#!/usr/bin/env python3
"""Unit tests for NSE bhavcopy parsing and corporate-action adjustment logic."""
from __future__ import annotations

import io
import sys
from pathlib import Path
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).parent))
from datetime import date

from adjust_and_validate import ParsedAction, compute_adj_factor, parse_action_subject
from rights_exclusion import (
    historical_face_value,
    parse_rights_terms,
    rights_theoretical_drop,
)
from common import (
    MANUAL_ACTIONS,
    RENAME_MAP,
    bhavcopy_url,
    parse_bhavcopy_zip,
    parse_ind_close_all_csv,
)


def _zip_csv(name: str, text: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(name, text)
    return buf.getvalue()


class TestNSEPipeline(unittest.TestCase):
    def test_bhavcopy_urls(self):
        self.assertIn("cm05JUL2024bhav.csv.zip", bhavcopy_url(date(2024, 7, 5)))
        self.assertIn("BhavCopy_NSE_CM_0_0_0_20240708_F_0000.csv.zip", bhavcopy_url(date(2024, 7, 8)))

    def test_parse_old_and_udiff_bhavcopy(self):
        old_csv = (
            "SYMBOL,SERIES,OPEN,HIGH,LOW,CLOSE,LAST,PREVCLOSE,TOTTRDQTY,TOTTRDVAL,TIMESTAMP,ISIN\n"
            "RELIANCE,EQ,1000,1010,990,1005,1005,995,50000,50000000,20-DEC-2019,INE002A01018\n"
            "RELIANCE,BE,1000,1010,990,1005,1005,995,100,100000,20-DEC-2019,INE002A01018\n"
        )
        rows = parse_bhavcopy_zip(_zip_csv("cm20DEC2019bhav.csv", old_csv), date(2019, 12, 20))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["raw_symbol"], "RELIANCE")
        self.assertEqual(rows[0]["close"], 1005.0)

        udiff_csv = (
            "TradDt,TckrSymb,SctySrs,OpnPric,HghPric,LwPric,ClsPric,PrvsClsgPric,TtlTradgVol,ISIN\n"
            "2024-07-08,ETERNAL,EQ,200,210,195,205,201,100000,INE758T01015\n"
        )
        urows = parse_bhavcopy_zip(_zip_csv("udiff.csv", udiff_csv), date(2024, 7, 8))
        self.assertEqual(len(urows), 1)
        self.assertEqual(urows[0]["raw_symbol"], "ETERNAL")
        self.assertEqual(urows[0]["close"], 205.0)

    def test_parse_ind_close_all_names(self):
        csv_2012 = (
            "Index Name,Index Date,Open Index Value,High Index Value,Low Index Value,Closing Index Value,Volume\n"
            "S&P CNX Nifty,01-03-2012,5350.0,5400.0,5320.0,5339.75,123456\n"
        )
        row = parse_ind_close_all_csv(csv_2012, date(2012, 3, 1))
        self.assertIsNotNone(row)
        self.assertEqual(row["close"], 5339.75)

    def test_parse_split_bonus_demerger(self):
        s1 = parse_action_subject("HDFC", date(2010, 8, 18), "Face Value Split From Rs.10/- To Rs.2/-")
        self.assertEqual(len(s1), 1)
        self.assertEqual(s1[0].kind, "split")
        self.assertAlmostEqual(s1[0].factor, 0.2)

        s2 = parse_action_subject(
            "HDFCBANK", date(2019, 9, 19), "Face Value Split (Sub-Division) - From Rs 2 Per Share To Rs 1 Per Share"
        )
        self.assertAlmostEqual(s2[0].factor, 0.5)

        s3 = parse_action_subject(
            "ICICIBANK", date(2014, 12, 4), "Face Value Split (Sub-Division) - From Rs 10/- Per Share To Rs 2/- Per Share"
        )
        self.assertAlmostEqual(s3[0].factor, 0.2)

        s4 = parse_action_subject(
            "SBIN", date(2014, 11, 20), "Face Value Split Rs.10/- To Re.1/- Per Share"
        )
        self.assertAlmostEqual(s4[0].factor, 0.1)

        b1 = parse_action_subject(
            "INFY", date(2015, 6, 15), "Annual General Meeting/ Dividend - Rs 29.50/- Per Share And Bonus 1:1"
        )
        self.assertEqual(len(b1), 1)
        self.assertEqual(b1[0].kind, "bonus")
        self.assertAlmostEqual(b1[0].factor, 0.5)

        b2 = parse_action_subject("ITC", date(2016, 7, 1), " Bonus 1:2")
        self.assertAlmostEqual(b2[0].factor, 2.0 / 3.0)

        d1 = parse_action_subject("RELIANCE", date(2023, 7, 20), "Demerger")
        self.assertEqual(len(d1), 1)
        self.assertEqual(d1[0].kind, "demerger")
        self.assertEqual(d1[0].status, "flagged_unadjusted")

    def test_cumulative_adj_factor(self):
        acts = [
            ParsedAction("RELIANCE", date(2017, 9, 7), "bonus", 0.5, "Bonus 1:1", "nse_api", "applied"),
            ParsedAction("RELIANCE", date(2024, 10, 28), "bonus", 0.5, "Bonus 1:1", "nse_api", "applied"),
        ]
        self.assertAlmostEqual(compute_adj_factor(date(2015, 1, 1), acts), 0.25)
        self.assertAlmostEqual(compute_adj_factor(date(2017, 9, 7), acts), 0.5)
        self.assertAlmostEqual(compute_adj_factor(date(2024, 10, 28), acts), 1.0)

    def test_manual_niftybees_and_renames(self):
        self.assertEqual(MANUAL_ACTIONS["NIFTYBEES"][0]["ex_date"], "2019-12-19")
        self.assertAlmostEqual(MANUAL_ACTIONS["NIFTYBEES"][0]["factor"], 0.1)
        self.assertEqual(RENAME_MAP["ZOMATO"], "ETERNAL")
        self.assertEqual(RENAME_MAP["TATAMOTORS"], "TMPV")
        self.assertEqual(RENAME_MAP["LTIM"], "LTM")

    def test_abbreviated_action_strings(self):
        """Full-backfill audit: NSE abbreviations that the first parser missed."""
        cases = {
            "Fv Splt Frm Rs 10 To Re 1": ("split", 0.1),
            "Fv Splt Frm Rs 10 To Rs 2": ("split", 0.2),
            "Agm/Div-Rs.2/Fv Rs10tors5": ("split", 0.5),
            "Face Valus Split (Sub-Division) - From Rs 10/- Per To Rs 2/- Per Share": ("split", 0.2),
            "Bonus-1:1": ("bonus", 0.5),
            "Annual General Meeting / Dividend - Rs 3/- Per Share / Bonus - 1:2": ("bonus", 2 / 3),
            "Div-Rs.5.50 Pr Sh/Bon 5:1purpose Revised": ("bonus", 1 / 6),
        }
        for subj, (kind, factor) in cases.items():
            acts = parse_action_subject("X", date(2017, 1, 4), subj)
            hit = [a for a in acts if a.kind == kind]
            self.assertTrue(hit, subj)
            self.assertAlmostEqual(hit[0].factor, factor, places=5, msg=subj)
        # Bonus debentures / preference shares are not equity bonuses.
        for subj in ("Scheme Of Arrangement - Bonus Debentures 6:1", "Bonus Preference Shares 21:1",
                     "Sch Of Agmt- Bonus Deb1:1"):
            self.assertFalse([a for a in parse_action_subject("X", date(2011, 3, 17), subj) if a.kind == "bonus"], subj)
        self.assertEqual([a.kind for a in parse_action_subject("TTML", date(2019, 7, 11), "De-Merger")], ["demerger"])
        # Special dividends are not price actions.
        self.assertEqual(parse_action_subject("X", date(2010, 4, 13), "Spl Div-Rs.80/- Per Share"), [])

    def test_plain_http_client_no_impersonation(self):
        """Review 2026-12-23: plain client, honest User-Agent, no browser impersonation."""
        src = (Path(__file__).parent / "nse_download.py").read_text(encoding="utf-8")
        self.assertNotIn("curl_cffi", src)
        self.assertNotIn("impersonate", src)
        self.assertNotIn("Mozilla", src)
        import nse_download
        self.assertEqual(nse_download.USER_AGENT, "paper-trader-nse-download/1.0")
        sess = nse_download.NSESession(delay=0.1)
        self.assertEqual(sess.delay, 0.3)  # minimum polite pacing
        self.assertEqual(sess.sess.headers["User-Agent"], "paper-trader-nse-download/1.0")


    def test_rights_theoretical_drop_guard(self):
        """Review 2026-12-25 item 3: exclude a Nifty 100 rights ex-date when TERP is >2% below the previous close."""
        # BHARTIARTL 2019-04-23: 19 new for 67 held, premium Rs 215, face value Rs 5, previous close 349.40.
        terms = parse_rights_terms("Rights 19:67 @ Premium Rs 215 Per Share")
        self.assertEqual(terms, [(19, 67, 215.0)])
        drop = rights_theoretical_drop(349.40, 5.0, terms)
        self.assertGreater(drop, 0.02)
        self.assertAlmostEqual(drop, 0.0818, places=3)

        # RELIANCE 2020-05-13: 1 new for 15 held, premium Rs 1247, face value Rs 10, previous close 1479.25.
        terms = parse_rights_terms("Rights 1:15 @ Premium Rs 1247")
        drop = rights_theoretical_drop(1479.25, 10.0, terms)
        self.assertLess(drop, 0.02)
        self.assertAlmostEqual(drop, 0.0094, places=3)

        # TATASTEEL 2018-01-31 has a fully paid tranche and a partly paid tranche, both on 25 held.
        terms = parse_rights_terms(
            "Rights - 4:25 Fully Paid Up Shares @ Premium Rs 500/- Per Share / 2:25 Partly Paid Up Shares @ Premium Rs 605/- Per Share"
        )
        self.assertEqual(terms, [(4, 25, 500.0), (2, 25, 605.0)])
        drop = rights_theoretical_drop(775.85, 10.0, terms)
        self.assertGreater(drop, 0.02)

    def test_historical_face_value_reverses_later_split(self):
        acts = [
            ParsedAction("TATASTEEL", date(2022, 7, 28), "split", 0.1, "Face Value Split", "nse_api", "applied"),
        ]
        self.assertAlmostEqual(historical_face_value(acts, date(2018, 1, 31), 1.0), 10.0)
        self.assertAlmostEqual(historical_face_value(acts, date(2022, 7, 28), 1.0), 10.0)
        self.assertAlmostEqual(historical_face_value(acts, date(2023, 1, 1), 1.0), 1.0)



if __name__ == "__main__":
    unittest.main()
