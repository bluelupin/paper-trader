# Zerodha equity delivery (CNC) charges for the swing backtest

**Checked:** 6 Dec 2026, about 00:20 IST, on <https://zerodha.com/charges>. The page was read twice: once through a fetch tool and once with a direct `curl` from the box, and the two agree. Re-check before any real-money decision, because Zerodha and the exchanges change these from time to time.

## Charges on Zerodha's page (equity delivery column)

| Item | Rate | Side | Exact wording on the page |
|---|---|---|---|
| Brokerage | ₹0 | both | "Zero Brokerage", "All equity delivery investments (NSE, BSE), are absolutely free — ₹ 0 brokerage" |
| STT | 0.1% of trade value | **buy and sell** | "STT/CTT: 0.1% on buy & sell" |
| Exchange transaction charge | NSE 0.00307% (BSE 0.00375%) | both | "Transaction charges: NSE: 0.00307% BSE: 0.00375%" |
| SEBI turnover fee | ₹10 per crore (0.0001%) | both | "SEBI charges: ₹10 / crore" |
| Stamp duty | 0.015% (₹1,500 per crore) | **buy only** | "Stamp charges: 0.015% or ₹1500 / crore on buy side" |
| GST | 18% of (brokerage + SEBI fee + transaction charge) | both | "GST: 18% on (brokerage + SEBI charges + transaction charges)" |
| DP charge | **₹15.34 per scrip per sell day**, whatever the quantity | sell only | "₹15.34 per scrip (₹3.5 CDSL fee + ₹9.5 Zerodha fee + ₹2.34 GST) is charged on the trading account ledger when stocks are sold, irrespective of quantity." |
| NSE IPFT | ₹0.01 per crore + GST (negligible) | both | "Equity and Futures - ₹0.01 per crore + GST of the traded value." |

Two further notes from the same page:
- **Women first holders:** they get ₹0.25 off the CDSL part of the DP charge.
- **Demat AMC:** this is an account fee, not a per-trade cost, so it is left out of the backtest. It is free for BSDA accounts with holdings under ₹4 lakh; otherwise ₹300 a year + GST.

## Formula the backtest will use (NSE, per round trip)

For buy value B and sell value S (in ₹, after the 5 bps slippage the review asks for):

```
STT        = 0.001 * B + 0.001 * S
stamp      = 0.00015 * B
exchange   = 0.0000307 * (B + S)
sebi       = 0.000001 * (B + S)
gst        = 0.18 * (exchange + sebi)          # brokerage is 0
dp         = 15.34                              # one per sell, per stock
total      = STT + stamp + exchange + sebi + gst + dp   (IPFT ignored: about ₹0.0001 per lakh)
```

**Worked example:** buy ₹1,00,000 and sell ₹1,00,000.

| Component | ₹ |
|---|---|
| STT | 200.00 |
| Stamp duty | 15.00 |
| Exchange transaction charge | 6.14 |
| SEBI fee | 0.20 |
| GST | 1.14 |
| DP charge | 15.34 |
| **Total** | **≈ ₹237.8** |

That is about **0.24% of the position** per round trip, before slippage. With 5 bps slippage on each leg (₹50 + ₹50 on ₹1 lakh), the round trip costs about **₹338, or 0.34%**.

On a ₹1,000-risk trade with a 2-ATR stop of about 4%, a ₹25,000 position costs about ₹75 in charges (₹60 + ₹15.34 DP) plus ₹25 of slippage. That's roughly **0.1R per trade**, which is why the review's "+0.1R after full costs" bar matters.

## Historical note (for the backtest window)

These are **today's** rates. Several have changed over the development period. Examples, from general knowledge and not re-verified tonight:
- STT on delivery was 0.125% before mid-2013.
- Stamp duty varied by state before it became a uniform 0.015% on 1 Jul 2020.
- NSE's transaction charge has been revised several times.

Using today's rates for the whole history is what the review asked for ("Zerodha's current delivery charges"). This is a known approximation, and it will be stated in the results.
