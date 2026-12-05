#!/usr/bin/env python3
"""Reviewer point 4: re-run every ledger.csv fill under three realism changes.

Scenarios (each change alone, then all three together):
  a  entry at the OPEN of the 1-minute bar right after the signal candle closes
     (signal = the 5-min close that triggered the trade; the next 1m bar is the
     first bar of the following 5-min candle). Stop/target stay at the ORIGINAL
     signal levels (they do NOT shift with the new entry). Qty is unchanged.
  b  5 bps slippage on each leg, adverse (long: buy +5bps, sell -5bps;
     short: sell -5bps, buy-to-cover +5bps), applied to every fill price
     including stop, target, VWAP-cross, time-stop and 15:15 square-off.
  c  stops gap through: if a 1m bar OPENS beyond the stop, the fill is at that
     open (not the stop price). Stop-vs-target inside one 5-min candle is
     decided by 1-minute bar order (not the old "5-min H/L both touched =>
     stop" override); if both are touched inside the same 1-minute bar the stop
     is assumed. Target fills stay at the target price.
  abc  all three.
  d  (EXTRA sensitivity, not requested) abc + candle-close exits (VWAP-cross,
     1:30 time stop) filled at the next 1m bar's open instead of the candle close.

Everything else is identical to the base replay: same signals, qty, costs model,
VWAP exit, 1:30 PM time stop, 15:15 square-off. Pre-5-Nov rows use the legacy
rule set and the flat Rs 40 cost used when they were logged.

Reads only: ../../ledger.csv and cached Yahoo 1m bars (../raw_1m_*.pkl).
Writes only inside research/realism/.  Never edits the ledger.
Run:  python3 research/realism/rerun.py
"""
from __future__ import annotations
import glob, os, pickle, re, sys
from datetime import time, timedelta
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RESEARCH = os.path.dirname(HERE)
ROOT = os.path.dirname(RESEARCH)
LEDGER = os.path.join(ROOT, 'ledger.csv')
SLIP = 5e-4
YMAP = {'HPCL': 'HINDPETRO'}
TZ = 'Asia/Calcutta'

# ---------------------------------------------------------------- data cache
_cache_index = None
def _index():
    global _cache_index
    if _cache_index is None:
        _cache_index = []
        for f in sorted(glob.glob(os.path.join(RESEARCH, 'raw_1m_*.pkl'))):
            _cache_index.append(f)
    return _cache_index

_loaded = {}
def _load(f):
    if f not in _loaded:
        try: _loaded[f] = pickle.load(open(f, 'rb'))
        except Exception: _loaded[f] = {}
    return _loaded[f]

def day_bars(sym, d):
    """Best cached 1m frame for (symbol, date), bars <= 15:15. Returns (df, source_file)."""
    best = (None, None, -1, -1)
    for f in _index():
        data = _load(f)
        df = data.get(sym) if isinstance(data, dict) else None
        if df is None or len(df) == 0: continue
        x = df[df.index.date == d]
        x = x[x.index.time <= time(15, 15)]
        if x.empty: continue
        live = ('live' in f)
        key = (len(x), 0 if live else 1)
        if best[0] is None or key > (best[2], best[3]):
            best = (x[~x.index.duplicated(keep='last')].sort_index(), f, len(x), 0 if live else 1)
    return best[0], (os.path.basename(best[1]) if best[1] else None)

def vwap_series(df):
    tp = (df['High'] + df['Low'] + df['Close']) / 3.0
    cv = df['Volume'].cumsum().replace(0, np.nan)
    return (tp * df['Volume']).cumsum() / cv

# --------------------------------------------------------------------- costs
def calc_costs(side, qty, entry, exit_, legacy=False):
    if legacy: return 40.0
    buy_to, sell_to = (qty*entry, qty*exit_) if side == 'long' else (qty*exit_, qty*entry)
    brk = 40.0
    stt = round(0.00025*sell_to, 2)
    exch = round(0.0000307*(buy_to+sell_to), 2)
    sebi = round(0.000001*(buy_to+sell_to), 4)
    stamp = round(0.00003*buy_to, 2)
    gst = round(0.18*(brk+exch+sebi), 2)
    return round(brk+stt+exch+sebi+stamp+gst, 2)

# ----------------------------------------------------------------- simulator
def simulate(t, td, a=False, b=False, c=False, d=False, slip_bps=5.0):
    """t: trade dict; td: day's 1m bars. Returns result dict."""
    side, stop, target, qty = t['side'], t['stop'], t['target'], t['qty']
    legacy = t['legacy']; T = t['fill_ts']
    sgn = 1 if side == 'long' else -1
    slip = slip_bps*1e-4 if b else 0.0
    notes = []
    vw = vwap_series(td)

    # ---- entry
    if a and not legacy:
        eb = td[td.index >= T]
        if eb.empty: return None
        ets = eb.index[0]
        if ets != T: notes.append(f'entry bar {ets.time()} not {T.time()}')
        e_px = float(eb.iloc[0]['Open']); e_idx = ets
    else:
        e_px = t['entry']; e_idx = T
    e_fill = e_px * (1 + sgn*slip)

    def gross_net(x_px):
        x_fill = x_px * (1 - sgn*slip)
        g = (x_fill - e_fill)*qty*sgn
        cost = calc_costs(side, qty, e_fill, x_fill, legacy)
        return x_fill, round(g, 2), cost, round(g-cost, 2)

    def done(x_px, x_ts, reason):
        x_fill, g, cost, net = gross_net(x_px)
        return dict(entry=round(e_px, 4), entry_fill=round(e_fill, 4), exit=round(x_px, 4), exit_fill=round(x_fill, 4),
                    exit_time=x_ts.strftime('%H:%M'), reason=reason, gross=g, costs=cost, net=net, notes='; '.join(notes))

    def stop_fill(bar, first_bar_is_entry):
        o = float(bar['Open'])
        if c and not (first_bar_is_entry and legacy):
            if (side == 'long' and o <= stop) or (side == 'short' and o >= stop):
                if o != stop: notes.append('gap-through stop filled at bar open')
                return o
        return stop

    def hit(bar):
        h, l = float(bar['High']), float(bar['Low'])
        if side == 'long': return l <= stop, h >= target
        return h >= stop, l <= target

    # ---- legacy rule set: stop / target / 15:15 only, 1m scan from the 09:15 fill bar
    if legacy:
        for ts, bar in td[td.index >= e_idx].iterrows():
            hs, ht = hit(bar)
            if hs: return done(stop_fill(bar, ts == e_idx), ts, 'STOP')
            if ht: return done(target, ts, 'TARGET')
        last = td.iloc[-1]; return done(float(last['Close']), td.index[-1], 'SQUARE_OFF')

    # ---- Setup A/B rule set: walk 5-min candles from the one after the signal candle
    f5 = td.resample('5min', label='left', closed='left').agg(
        Open=('Open', 'first'), High=('High', 'max'), Low=('Low', 'min'), Close=('Close', 'last')).dropna(subset=['Open'])
    for lab, row in f5[f5.index >= T].iterrows():
        bucket = td[(td.index >= lab) & (td.index < lab + pd.Timedelta(minutes=5))]
        if bucket.empty: continue
        last1 = bucket.index[-1]; dec_t = lab + pd.Timedelta(minutes=5)
        hi, lo, cl = float(row['High']), float(row['Low']), float(row['Close'])
        v = float(vw.loc[last1])
        hs_ = ht_ = False; px = None; ets = None
        if c:
            for ts, bar in bucket.iterrows():
                if a and ts < e_idx: continue
                hs, ht = hit(bar)
                if hs: hs_, px, ets = True, stop_fill(bar, ts == e_idx), ts; break
                if ht: ht_, px, ets = True, target, ts; break
        else:
            for ts, bar in bucket.iterrows():       # original 1m loop (stop first inside a bar)
                if a and ts < e_idx: continue
                hs, ht = hit(bar)
                if hs: hs_, px, ets = True, stop, ts; break
                if ht: ht_, px, ets = True, target, ts; break
            # original 5-min override: stop wins whenever 5m H/L touch the stop
            if side == 'long':
                if lo <= stop: hs_, ht_, px = True, False, stop
                elif hi >= target and not hs_: ht_, px = True, target
            else:
                if hi >= stop: hs_, ht_, px = True, False, stop
                elif lo <= target and not hs_: ht_, px = True, target
            if hs_ or ht_: ets = last1          # base replay logs the bucket's last bar as exit time
        if hs_: return done(px, ets, 'STOP')
        if ht_: return done(px, ets, 'TARGET')

        def at_close(reason):
            if d:
                nxt = td[td.index >= dec_t]
                if not nxt.empty: return done(float(nxt.iloc[0]['Open']), nxt.index[0], reason)
            return done(cl, dec_t, reason)
        if (side == 'long' and cl < v) or (side == 'short' and cl > v): return at_close('VWAP_CROSS')
        if dec_t.time() >= time(13, 30):
            ref = e_fill  # in profit vs actual fill price
            prof = cl > ref if side == 'long' else cl < ref
            if not prof: return at_close('TIME_STOP')
        if dec_t.time() >= time(15, 15) or lab.time() >= time(15, 10):
            t1515 = td.index[td.index.time == time(15, 15)]
            if len(t1515): return done(float(td.loc[t1515[0], 'Close']), t1515[0], 'SQUARE_OFF')
            return done(float(td.iloc[-1]['Close']), td.index[-1], 'SQUARE_OFF')
    return done(float(td.iloc[-1]['Close']), td.index[-1], 'SQUARE_OFF')

# -------------------------------------------------------------------- ledger
def norm_reason(r):
    r = str(r)
    for k, v in [('VWAP_CROSS', 'VWAP_CROSS'), ('TIME_STOP', 'TIME_STOP'), ('SQUARE', 'SQUARE_OFF'),
                 ('TARGET', 'TARGET'), (':STOP', 'STOP')]:
        if k in r.split(':')[0] + ':' + (r.split(':')[1] if ':' in r else ''): return v
    return r.split(':')[0]

def read_ledger():
    L = pd.read_csv(LEDGER, dtype=str).fillna('')
    phase = 1; rows = []
    for i, r in L.iterrows():
        if r['symbol'] == 'PHASE2_START': phase = 2; continue
        if r['symbol'] == 'PHASE3_START': phase = 3; continue
        rows.append((phase, i, r))
    return rows

SCEN = [('orig_replay', {}), ('a_next_open', dict(a=True)), ('b_slip5bps', dict(b=True)),
        ('c_gap_stop', dict(c=True)), ('abc_all', dict(a=True, b=True, c=True)),
        ('d_extra_abc_exit_next_open', dict(a=True, b=True, c=True, d=True))]

def main():
    out = []; skipped = []
    for phase, i, r in read_ledger():
        if r['exit_reason'].startswith('UNFILLED') or r['exit'] == '':
            skipped.append((phase, r['date'], r['symbol'], 'UNFILLED in ledger (no trade, no cost)')); continue
        d = pd.Timestamp(r['date']).date()
        sym = YMAP.get(r['symbol'], r['symbol']) + '.NS'
        m = re.search(r'filled (\d\d):(\d\d) at', r['exit_reason'])
        td, src = day_bars(sym, d)
        if td is None or not m:
            skipped.append((phase, r['date'], r['symbol'], 'no cached Yahoo 1m bars' if td is None else 'cannot parse fill time')); continue
        fill_ts = pd.Timestamp(f"{r['date']} {m.group(1)}:{m.group(2)}", tz=TZ)
        t = dict(side=r['side'], qty=int(float(r['qty'])), entry=float(r['entry']), stop=float(r['stop']), target=float(r['target']),
                 legacy=r['exit_reason'].startswith('SQUARE-OFF'), fill_ts=fill_ts)
        risk = t['qty']*abs(t['entry']-t['stop'])
        setup = 'legacy' if t['legacy'] else ('A' if 'SetupA' in r['exit_reason'] else 'B')
        row = dict(phase=phase, date=r['date'], symbol=r['symbol'], setup=setup, side=t['side'], qty=t['qty'],
                   signal_entry=t['entry'], stop=t['stop'], target=t['target'], planned_risk_rs=round(risk, 2),
                   logged_exit=float(r['exit']), logged_exit_time=r['exit_time'], logged_reason=norm_reason(r['exit_reason']),
                   logged_net=float(r['pnl']), bars=len(td), last_bar=td.index[-1].strftime('%H:%M'), data_file=src)
        for name, kw in SCEN:
            res = simulate(t, td, **kw)
            if res is None:
                for k in ('entry', 'exit', 'exit_time', 'reason', 'net', 'R', 'notes'): row[f'{name}__{k}'] = ''
                continue
            row[f'{name}__entry'] = res['entry_fill']; row[f'{name}__exit'] = res['exit_fill']
            row[f'{name}__exit_time'] = res['exit_time']; row[f'{name}__reason'] = res['reason']
            row[f'{name}__net'] = res['net']; row[f'{name}__R'] = round(res['net']/risk, 3)
            row[f'{name}__notes'] = res['notes']
        out.append(row)
    df = pd.DataFrame(out)
    df.to_csv(os.path.join(HERE, 'rerun_trades.csv'), index=False)
    pd.DataFrame(skipped, columns=['phase', 'date', 'symbol', 'why']).to_csv(os.path.join(HERE, 'rerun_skipped.csv'), index=False)
    print(f'{len(df)} fills re-run, {len(skipped)} rows skipped')
    return df

if __name__ == '__main__':
    main()
