# Nifty 50 / Nifty Next 50 membership, 2009-01-12 to 2026-12-04

`membership_nifty100.csv` lists every stint a company had in the **Nifty 50 (N50)** or the **Nifty Next 50 (NN50**, called "CNX Nifty Junior" before Nov 2015). Built 6 Dec 2026 IST.

## Columns

| column | meaning |
|---|---|
| index | N50 or NN50 |
| symbol | today's NSE symbol for that listed company (what Kite resolves); merged or delisted companies keep their last symbol |
| pr_symbol | symbol printed in the press release (differs after a rename, e.g. ZOMATO → ETERNAL) |
| in_date | first trading day in the index (the "effective from" date). `<=2009-01-12` means already a member before the earliest change we sourced |
| out_date | last day in the index (the day before the effective date of the exclusion). Blank means still a member on 2026-12-04 |
| in_source, out_source | the NSE Indices press-release PDF for that change, or "anchor list fetched 2026-12-06" |
| note | renames, and companies that no longer trade (expected MISSING in the Kite download) |

## How it was built

1. **Anchor:** the official current constituent files `ind_nifty50list.csv` and `ind_niftynext50list.csv` from niftyindices.com, fetched 6 Dec 2026 (copies in `anchor/`). The Nifty 50 anchor matches `tools/kite_download/nifty50_membership.csv` exactly on 2026-12-04. A Next 50 change effective 11 Dec 2026 (ind_prs03122026_1) falls after the window and isn't applied.
2. **Changes:** every NSE Indices press release from 2009 onward whose title suggests an index change (semi-annual reviews, "Replacement(s) in indices", "Change in Indices", "Index Changes", and the Yes Bank exclusion) was downloaded from `https://www.niftyindices.com/Press_Release/` and parsed for the Nifty 50 / Next 50 / CNX Nifty / CNX Nifty Junior tables (`tools/parse_pr.py`, `tools/collect_events.py`). Older tables without a symbol column were mapped by company name. One release with no text layer (ind_prs23082021) was read with OCR. Raw parse output is in `pr_extracts/events_raw.csv`.
3. **Rollback** (`tools/build_membership.py`): starting from the anchor, every change was undone newest-first: an inclusion removes the stock, an exclusion adds it back.
4. **Checks:** at every one of the 51 change dates back to 2009-01-12, both sets came out at exactly 50 stocks (51 for the Nifty 50 between 1 Apr 2016 and 28 Sep 2017, when Tata Motors DVR was an official extra security). Every undone inclusion was a member at that point, and every undone exclusion wasn't. **0 inconsistencies.** The Nifty 50 also matches the earlier, independently sourced `nifty50_membership.csv` for Dec 2025 to Dec 2026. A missed change would almost always break one of these checks.

Special cases handled by hand (all from the cited releases):
- The 18 Feb 2020 review was deferred (ind_prs23032020, ind_prs25032020) and re-issued 10 Jun 2020, effective 26 Jun 2020 (ind_prs10062020). Yes Bank was removed early, on 19 Mar 2020 (ind_prs16032020: Shree Cement into Nifty 50, Adani Transmission into Next 50).
- Tata Motors DVR as the 51st Nifty 50 security (ind_prs22022016_2, ind_prs28082017).

## Coverage and known gaps (read before using)

- **Both indices are covered from 12 Jan 2009 onward.** That includes the Next 50, sourced from the same releases (the CNX Nifty Junior tables before 2015). Before 2009-01-12 there's no membership data. Kite daily prices go back further, but the backtest should start no earlier than 2009-01-12, or treat earlier years as unknown membership.
- **Temporary demerger "stub" listings aren't modelled.** When a member demerges, NSE briefly adds the new company to the index and removes it within days: Jio Financial (Jul–Sep 2023), ITC Hotels (Jan–Feb 2025), Tata Motors CV (Oct–Nov 2025), Kwality Wall's (Feb 2026), the Vedanta spin-offs (2026). These are tiny, short-lived positions an index fund doesn't really trade, so a swing backtest should ignore them. KWIL is still in the download list for completeness.
- **Survivorship gap:** 25 companies in this file no longer trade (merged or delisted). Kite can't return their prices, so they'll be MISSING in the download. The list is in `tools/kite_download/README_daily.md`. The research must quantify the share of member stock-days lost.
- **Mid-review corporate-action replacements** after 2009 were collected from the release titles. Any that had a non-standard title could have been missed, but the 50-stock and presence checks above would normally catch that.
- Nifty indices are reconstituted on the effective date's open (the release says "close of the previous day"). `in_date` is the first full day as a member.
