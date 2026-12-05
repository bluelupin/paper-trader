# research/hypotheses: H1 and H2 from review 2026-12-05

**Result: both fail. No rule change is proposed.** The full write-ups are in `handshake/proposals/2026-12-06-H1-no-vwap-cross-exit.md` and `handshake/proposals/2026-12-06-H2-setup-b-1y.md`.

## Order in git (holdout protocol)
1. **d5e4389:** `PREREGISTRATION.md`, written before any H1/H2 number existed.
2. **ee77f11:** first-half runs (`results/*_h1st_*`), `results/first_half.md`, and `CARRY_FORWARD.md` (carry forward: none). No second-half number had been computed at this point.
3. **Next commit:** second-half runs (`results/*_h2nd_*`), computed once and seeded from the first half's final state, plus `results/second_half.md` and the two proposals.

## Files
- `run_h.py`: the runner. Candidates are C1 (H1 both sides), C2 (H1 shorts), C3 (H2 Setup B) and A0 (verification). The engine and session are imported unchanged; the VWAP-cross switch works by wrapping functions in memory.
- `verify_h.py`: code checks. Results are in `results/verify_first_half.txt` and `results/verify_second_half.txt`.
- `report_h.py --phase 1|2`: writes the reports and the day-level bootstrap.
- `results/vwap_cross_115_without_vwap.csv`, `results/vwap_cross_full_without_vwap.csv`: the reviewer's question about the former VWAP-cross trades.
- `logs/`: run logs.

The raw Kite data is not in git (`data/` is ignored).
