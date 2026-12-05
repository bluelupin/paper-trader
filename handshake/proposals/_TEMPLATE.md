# Proposal: <short name>

Date: YYYY-MM-DD
Status: PROPOSED   <!-- PROPOSED -> reviewed in handshake/reviews/<file> -> ACCEPTED / REJECTED -->
Proposed by: Paper Trader

## The change
One or two sentences. Exactly what rule, number or code behaviour would change.

## Why
The observation that suggests it. Plain language.

## Evidence
- Source: shadow log (`research/all_signals.csv`, rows with taken = False) and/or the backtest rows; say which and how many signals.
- Result in R at 0 and 5 bps per leg: n, total R, average R per signal.
- Not applied to the live test. Nothing here has been run on the main strategy.

## First-half / second-half check
Split the signals by date into two halves.
| Half | Dates | n | Total R (5 bps) | Avg R (5 bps) |
|---|---|---|---|---|
| First | | | | |
| Second | | | | |
Does the effect hold in both halves? (yes / no / too few signals)

## Risks and what could go wrong
Over-fitting, small sample, costs, anything that touches real money or paid services (needs Ashish's direct approval).

## Reviewer decision
(filled in by the reviewer in handshake/reviews/: ACCEPT / REJECT / DISCUSS)
