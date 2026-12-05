# Carry-forward choice (development step (b)), first half only

Written 6 Dec 2026, about 00:00 IST, before any second-half (2026-06-12 to 2026-12-04) H1/H2 number was computed.

The pre-registered rule carries a candidate forward if its first-half mean R per trade is > 0 (portfolio view, 5 bps). **Nothing qualifies, so no candidate is carried forward.**

| Candidate | First-half portfolio trades | Mean R at 5 bps | Bootstrap 90% range | Decision |
|---|---|---|---|---|
| C1: H1, both sides | 308 | −0.190 | −0.280 to −0.100 | failed in development |
| C2: H1, shorts only | 175 | −0.147 | −0.270 to −0.022 | failed in development |
| C3: H2, Setup B | 303 | −0.337 | −0.444 to −0.227 | failed in development |

Code checks all pass (`results/verify_first_half.txt`). The A-shorts / standard-exit configuration reproduces the backtest_1y full-universe first half exactly: 244 uncapped and 179 portfolio rows. With the VWAP exit switched off, all 127 non-VWAP-cross trades keep their identical exit, and no VWAP exit remains in either the engine or the realism booking.

As pre-registered, the second half will still be computed once for all three candidates and shown for transparency. None of them can pass, because none was carried forward.

Full first-half tables are in `results/first_half.md`.

Erratum (added after commit ee77f11): this was written on 5 Dec 2026 at about 23:05 IST, not "6 Dec, about 00:00". The git commit time of ee77f11 (5 Dec, 23:06 IST) is the authoritative record. Nothing else changed.
