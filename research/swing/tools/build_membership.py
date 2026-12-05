#!/usr/bin/env python3
"""Build membership_nifty100.csv (Nifty 50 = N50, Nifty Next 50 / CNX Nifty Junior = NN50) by rolling back
from the official constituent lists fetched 2026-12-06 through every sourced change, newest first.
Symbols are mapped to the company's CURRENT NSE symbol (what Kite resolves today) so one company keeps one id
across renames; the symbol printed in the press release is kept in pr_symbol."""
import csv, re, sys
from datetime import date, timedelta
from collections import defaultdict

BASE = 'https://www.niftyindices.com/Press_Release/'
# names in 2009-2011 releases had no symbol column -> symbol at the time
NAME2SYM = {
 'Satyam Computer Services Ltd.':'SATYAMCOMP','Reliance Capital Ltd.':'RELCAPITAL','Glenmark Pharmaceuticals Ltd.':'GLENMARK',
 'Suzlon Energy Ltd.':'SUZLON','Grasim Industries Ltd.':'GRASIM','Corporation Bank':'CORPBANK',
 'Mangalore Refinery & Petrochemicals Ltd.':'MRPL','IndusInd Bank Ltd.':'INDUSINDBK','Titan Industries Ltd.':'TITAN',
 'Zee Entertainment Enterprises Ltd.':'ZEEL','ABB Ltd.':'ABB','Idea Cellular Ltd.':'IDEA','Unitech Ltd.':'UNITECH',
 'Bajaj Auto Ltd.':'BAJAJ-AUTO',"Dr. Reddy's Laboratories Ltd.":'DRREDDY','Sesa Goa Ltd.':'SESAGOA',
 'Tata Teleservices (Maharashtra) Ltd.':'TTML','Rural Electrification Corporation Ltd.':'RECLTD',
 'Shriram Transport Finance Co. Ltd.':'SRTRANSFIN','Yes Bank Ltd.':'YESBANK','Reliance Petroleum Ltd.':'RPL',
 'Jindal Steel & Power Ltd.':'JINDALSTEL','Hindustan Petroleum Corporation Ltd.':'HINDPETRO','Kotak Mahindra Bank Ltd.':'KOTAKBANK',
 'Moser Baer India Ltd.':'MOSERBAER','Torrent Power Ltd.':'TORNTPOWER','Punj Lloyd Ltd.':'PUNJLLOYD',
 'National Aluminium Co. Ltd.':'NATIONALUM','Tata Communications Ltd.':'TATACOMM','Jaiprakash Associates Ltd.':'JPASSOCIAT',
 'Infrastructure Development Finance Co. L':'IDFC','Infrastructure Development Finance Co. Ltd.':'IDFC','Vijaya Bank':'VIJAYABANK','Chennai Petroleum Corporation Ltd.':'CHENNPETRO',
 'Apollo Tyres Ltd.':'APOLLOTYRE','Raymond Ltd.':'RAYMOND','Wockhardt Ltd.':'WOCKPHARMA','Crompton Greaves Ltd.':'CROMPGREAV',
 'United Phosphorous Ltd.':'UNIPHOS','Indiabulls Real Estate Ltd.':'IBREALEST','Colgate Palmolive (India) Ltd.':'COLPAL',
 'Federal Bank Ltd.':'FEDERALBNK','Axis Bank Ltd.':'AXISBANK','ING Vysya Bank Ltd.':'INGVYSYABK','Nirma Ltd.':'NIRMA',
 'Aventis Pharma Ltd.':'AVENTIS','Adani Enterprises Ltd.':'ADANIENT','Glaxosmithkline Pharmaceuticals Ltd.':'GLAXO',
}
# old symbol -> current NSE symbol of the same listed company (renames / continuing entity). Delisted or merged-away
# companies keep their old symbol and will show as MISSING in the Kite download (survivorship gap).
RENAME = {
 'SESAGOA':'VEDL','SSLT':'VEDL','UNIPHOS':'UPL','CADILAHC':'ZYDUSLIFE','MOTHERSUMI':'MOTHERSON','LTI':'LTM','LTIM':'LTM',
 'MCDOWELL-N':'UNITDSPR','INFRATEL':'INDUSTOWER','TATAGLOBAL':'TATACONSUM','SRTRANSFIN':'SHRIRAMFIN','ZOMATO':'ETERNAL',
 'TATAMOTORS':'TMPV','IBULHSGFIN':'SAMMAANCAP','L&TFH':'LTF','ADANITRANS':'ADANIENSOL','CROMPGREAV':'CGPOWER',
 'AVENTIS':'SANOFI','BHARTIARTL':'BHARTIARTL','KPIT':'BSOFT','LICHSGFIN':'LICHSGFIN','DMART':'DMART',
 'MPHASIS':'MPHASIS','GMRINFRA':'GMRAIRPORT','ICICIPRULI':'ICICILIFE','IDEA':'IDEA','JUBLFOOD':'JUBLFOOD','PEL':'PEL','HEXAWARE':'HEXAWARE',
}
DELISTED = {
 'HDFC':'merged into HDFC Bank 2023','SATYAMCOMP':'merged into Tech Mahindra 2013','RPL':'merged into Reliance 2009',
 'STER':'merged into Sesa Goa (now VEDL) 2013','RANBAXY':'merged into Sun Pharma 2015','CAIRN':'merged into Vedanta 2017',
 'INGVYSYABK':'merged into Kotak Mahindra Bank 2015','IDFC':'merged into IDFC First Bank 2024','MINDTREE':'merged into LTIMindtree 2022',
 'GSKCONS':'merged into Hindustan Unilever 2020','TATAMTRDVR':'DVR shares cancelled 2024','ABIRLANUVO':'merged into Grasim 2017',
 'RNRL':'merged into Reliance Power 2010','PATNI':'delisted 2012',
 'CORPBANK':'merged into Union Bank 2020','VIJAYABANK':'merged into Bank of Baroda 2019','SYNDIBANK':'merged into Canara Bank 2020',
 'ANDHRABANK':'merged into Union Bank 2020','NIRMA':'delisted 2012','MOSERBAER':'suspended','RELCAPITAL':'insolvency, delisted 2024',
 'JPASSOCIAT':'insolvency, not in NSE equity list',
 'IBREALEST':'merged into Embassy Developments 2025','PUNJLLOYD':'insolvency, not in NSE equity list','PEL':'merged into Piramal Finance (PIRAMALFIN, new ISIN) 2025',
}
# Anchor symbols whose PR-era symbol differs (TMCV is the CV company that took the "Tata Motors Ltd." name in Nov 2025)
def canon(s): return RENAME.get(s, s)

def pdate(s):
    from datetime import datetime
    s = re.sub(r'\s+', ' ', s.replace(' ,', ',')).replace('.', '')
    s = re.sub(r',(\d)', r', \1', s)
    for f in ('%B %d, %Y', '%B %d %Y', '%b %d, %Y'):
        try: return datetime.strptime(s.strip(), f).date()
        except ValueError: pass
    raise ValueError(s)

def load_events():
    ev = []
    for r in csv.DictReader(open('pr_extracts/events_raw.csv')):
        pr, idx, act, sym, name = r['pr'], r['index'], r['action'], r['symbol'], r['name']
        if re.search(r'index:|Nifty (Midcap|Smallcap|Full|200)', name + sym, re.I) or pr == 'ind_prs22022016_1': continue
        if not sym:
            sym = NAME2SYM.get(name)
            if not sym: sys.exit('unmapped name %r in %s' % (name, pr))
        ev.append(dict(pr=pr, d=date.fromisoformat(r['eff_date']), idx=idx, act=act, prsym=sym))
    out, seen = [], set()
    for e in ev:
        # 18 Feb 2020 review was deferred (PRs 23032020, 25032020) and re-issued 10 Jun 2020 effective 26 Jun 2020;
        # Yes Bank was removed early on 19 Mar 2020 (PR 16032020, added below)
        if e['pr'] == 'ind_prs18022020': continue
        # PRs 18112014/21012015 list the CNX 100 change after the Junior change; keep only the first in/out per symbol
        k = (e['pr'], e['idx'], e['act'], e['prsym'])
        if k in seen: continue
        seen.add(k)
        # 21 Feb 2025: third table is the Next 50 inclusions (heading split across the page)
        if e['pr'] == 'ind_prs21022025' and e['act'] == 'in' and e['prsym'] in 'BAJAJHFL BPCL BRITANNIA CGPOWER HYUNDAI INDHOTEL SWIGGY'.split():
            e['idx'] = 'NN50'
        out.append(e)
    # 18112014 / 21012015: only the first inclusion belongs to Junior
    out = [e for e in out if not (e['pr'] == 'ind_prs18112014' and e['act'] == 'in' and e['prsym'] == 'RANBAXY')]
    out = [e for e in out if not (e['pr'] == 'ind_prs21012015' and e['act'] == 'in' and e['prsym'] == 'INGVYSYABK')]
    d = date(2020, 3, 19)
    if not any(e['pr'] == 'ind_prs16032020' for e in out):
      for idx, act, s in (('N50', 'out', 'YESBANK'), ('N50', 'in', 'SHREECEM'), ('NN50', 'out', 'SHREECEM'), ('NN50', 'in', 'ADANITRANS')):
        out.append(dict(pr='ind_prs16032020', d=d, idx=idx, act=act, prsym=s))
    for e in out: e['sym'] = canon(e['prsym'])
    return out

def anchor(path):
    return {canon(r['Symbol'].strip()) for r in csv.DictReader(open(path))}

def main():
    ev = load_events()
    END = date(2026, 12, 4)
    cur = {'N50': anchor('anchor/ind_nifty50list.csv'), 'NN50': anchor('anchor/ind_niftynext50list.csv')}
    assert len(cur['N50']) == 50 and len(cur['NN50']) == 50
    # open interval: symbol -> [idx, in_date(None=unknown yet), out_date, in_src, out_src]
    open_ = {(i, s): [None, None, 'anchor list 2026-12-06'] for i in cur for s in cur[i]}
    rows, problems = [], []
    by_date = defaultdict(list)
    for e in ev: by_date[e['d']].append(e)
    earliest_ok = None
    for d in sorted(by_date, reverse=True):
        es = by_date[d]
        # undo inclusions first, then exclusions (a stock moving N50<->NN50 the same day appears in both)
        for e in [x for x in es if x['act'] == 'in'] + [x for x in es if x['act'] == 'out']:
            i, s = e['idx'], e['sym']
            if e['act'] == 'in':
                if s not in cur[i]:
                    problems.append('%s %s: undo IN %s (%s) but not a member' % (d, i, s, e['pr'])); continue
                cur[i].remove(s)
                iv = open_.pop((i, s))
                rows.append(dict(index=i, symbol=s, pr_symbol=e['prsym'], in_date=d.isoformat(), out_date=iv[0] or '',
                                 in_source=BASE + e['pr'] + '.pdf', out_source=iv[1] or '', note=''))
            else:
                if s in cur[i]:
                    problems.append('%s %s: undo OUT %s (%s) but already a member' % (d, i, s, e['pr'])); continue
                cur[i].add(s)
                open_[(i, s)] = [(d - timedelta(days=1)).isoformat(), BASE + e['pr'] + '.pdf', e['prsym']]
        sz = (len(cur['N50']), len(cur['NN50']))
        # Tata Motors DVR was an extra (51st) Nifty 50 security 2016-04-01..2017-09-28 (PR 22022016_2, 28082017)
        # (state after undoing date d = membership in force just before d)
        want = (51, 50) if date(2016, 4, 1) < d <= date(2017, 9, 29) else (50, 50)
        if sz != want: problems.append('%s sizes after undo: %s' % (d, sz))
    first = min(by_date)
    for (i, s), iv in open_.items():
        rows.append(dict(index=i, symbol=s, pr_symbol=iv[2] if len(iv) > 2 else s, in_date='<=' + first.isoformat(), out_date=iv[0] or '',
                         in_source='member before earliest sourced change', out_source=iv[1] or '', note=''))
    for r in rows:
        if r['pr_symbol'] != r['symbol']:
            r['note'] = 'press release used %s; same listed company now trades as %s' % (r['pr_symbol'], r['symbol'])
        if r['symbol'] in DELISTED:
            r['note'] = (r['note'] + '; ' if r['note'] else '') + 'no longer listed under this symbol (%s): expect MISSING in Kite download' % DELISTED[r['symbol']]
        if not r['out_source']: r['out_source'] = 'still a member on anchor list fetched 2026-12-06'
    rows.sort(key=lambda r: (r['index'], r['symbol'], r['in_date'].lstrip('<=')))
    with open('membership_nifty100.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=['index', 'symbol', 'pr_symbol', 'in_date', 'out_date', 'in_source', 'out_source', 'note'])
        w.writeheader(); w.writerows(rows)
    print('events', len(ev), 'dates', len(by_date), 'rows', len(rows), 'earliest', first)
    print('PROBLEMS', len(problems)); print('\n'.join(problems))

if __name__ == '__main__':
    main()
