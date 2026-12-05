"""Collect Nifty 50 / Next 50 inclusion & exclusion events from parsed press releases -> pr_extracts/events_raw.csv"""
import json, re, csv
from datetime import datetime
def idx_of(h):
    h=h.lower()
    if 'junior' in h or 'next' in h: return 'NN50'
    return 'N50'
def pdate(s):
    s=re.sub(r'\s+',' ',s.replace(' ,',',')).replace('.','')
    s=re.sub(r',(\d)',r', \1',s)
    for fmt in ('%B %d, %Y','%B %d %Y','%b %d, %Y','%d %B %Y','%d %B, %Y'):
        try: return datetime.strptime(s.strip(),fmt).date().isoformat()
        except ValueError: pass
    return None
ev=[]; seen=set()
for l in open('pr_extracts/local_parse.jsonl'):
    d=json.loads(l); f=d['file'].replace('.pdf',''); seen.add(f)
    for s in d['sections']:
        for kind,lst in (('out',s['excluded']),('in',s['included'])):
            for name,sym in lst: ev.append((f,d['eff'],idx_of(s['heading']),kind,sym or '',name))
for l in open('pr_extracts/sandbox_rel.jsonl'):
    if not l.strip(): continue
    d=json.loads(l); f=d['file']
    if f in seen: continue
    for s in d.get('s',[]):
        for kind,lst in (('out',s[1]),('in',s[2])):
            for x in lst:
                sym = x if re.fullmatch(r'[A-Z0-9&\-]+',x) else ''
                ev.append((f,d.get('eff'),idx_of(s[0]),kind,sym,'' if sym else x))
# OCR'd semi-annual Aug 2021 (no text layer); read manually from tesseract output
for k,syms in (('out','ABBOTINDIA ALKEM MRF PETRONET UBL'),('in','BANKBARODA CHOLAFIN JINDALSTEL PIIND SAIL')):
    for s_ in syms.split(): ev.append(('ind_prs23082021','September 30, 2021','NN50',k,s_,'(OCR)'))
with open('pr_extracts/events_raw.csv','w',newline='') as fh:
    w=csv.writer(fh); w.writerow(['pr','eff_text','eff_date','index','action','symbol','name'])
    for f,e,i,k,s,n in ev:
        w.writerow([f,e,pdate(e) if e else '',i,k,s,n])
print(len(ev))
