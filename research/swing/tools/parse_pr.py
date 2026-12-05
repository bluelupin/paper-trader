#!/usr/bin/env python3
"""Parse NSE Indices press-release PDFs for Nifty 50 / Nifty Next 50 (CNX Nifty Junior) changes.
Usage: parse_pr.py PDF... -> prints JSON lines {file, eff, sections:[{index, heading, excluded:[(name,sym)], included:[...], text}]}
Text: pdftotext -layout; if no text layer (some 2019-2021 files), OCR with tesseract at 300 dpi."""
import json, os, re, subprocess, sys, tempfile

IDXRE = (r'(S&P\s*CNX\s*Nifty\s*Junior|CNX\s*Nifty\s*Junior|NIFTY\s*Junior|NIFTY\s*Next\s*50|S&P\s*CNX\s*Nifty|CNX\s*Nifty|NIFTY\s*50|NIFTY50)')
HEAD = re.compile(r'^\s*(?:[A-Z]\.\s*|[a-z]\)\s*|\d+\s*[\.\)]\s*|\(\w+\)\s*)?(?:Changes?\s+in\s+(?:the\s+)?)?' + IDXRE +
                  r'\s*(?:Index|Indices)?\s*:?\s*$', re.I)
NEXTHEAD = re.compile(r'^\s*(?:[A-Z]\.\s+\S|[a-z]\)\s*\S|\d+\s*\)\s*\S|\(\w+\)\s*[A-Z]|About\s+(NSE|IISL|India)|For more information)', re.I)
EFF = re.compile(r'(?:effective\s+from|w\.?\s*e\.?\s*f\.?)\s*:?\s*([A-Za-z]+\.?\s*\d{1,2}\s*,?\s*\d{4}|\d{1,2}(?:st|nd|rd|th)?\s*[A-Za-z]+\.?\s*,?\s*\d{4})', re.I)
ROW = re.compile(r'^\s*(\d{1,3})\.?\s+(.+?)\s*$')


def text_of(pdf):
    try:
        t = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True).stdout
    except FileNotFoundError:
        from pypdf import PdfReader
        t = '\n'.join(p.extract_text(extraction_mode='layout') or '' for p in PdfReader(pdf).pages)
    if len(re.sub(r'\s', '', t)) > 200:
        return t, 'pdftotext'
    if os.environ.get('NO_OCR'):
        return '', 'NEED_OCR'
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(['pdftoppm', '-r', '300', '-png', pdf, os.path.join(d, 'p')], check=True)
        out = []
        for f in sorted(os.listdir(d)):
            out.append(subprocess.run(['tesseract', os.path.join(d, f), '-', '--psm', '6'], capture_output=True, text=True).stdout)
        return '\n'.join(out), 'ocr'


def rows(block):
    """Table rows -> [(name, symbol_or_None)]. Layout text separates columns by 2+ spaces."""
    out = []
    for ln in block.splitlines():
        if re.match(r'\s*Notes?\s*:', ln, re.I):
            break
        m = ROW.match(ln)
        if not m:
            continue
        cols = [c for c in re.split(r'\s{2,}', m.group(2).strip()) if c]
        if not cols:
            continue
        sym = None
        if len(cols) >= 2 and re.fullmatch(r'[A-Z0-9&\-\.]{2,20}', cols[-1]):
            sym = cols[-1]
            name = ' '.join(cols[:-1])
        else:
            name = ' '.join(cols)
            mm = re.match(r'(.+?)\s+([A-Z0-9&\-]{2,20})$', name)   # OCR / single-space tables
            if mm and not re.search(r'(Ltd|Limited|Bank|India|Corporation)$', name):
                name, sym = mm.group(1), mm.group(2)
        if re.search(r'Company\s*Name|Sr\.?\s*No', name, re.I):
            continue
        if sym is None and (len(name) > 70 or re.search(r'\b(has|have|been|the|of its|pursuant|average)\b', name)):
            continue
        out.append((name.strip(), sym))
    return out


def parse(pdf):
    txt, how = text_of(pdf)
    flat = ' '.join(txt.split())
    m = EFF.search(flat)
    eff = m.group(1) if m else None
    lines = txt.splitlines()
    secs, i = [], 0
    while i < len(lines):
        if HEAD.match(lines[i]):
            j = i + 1
            while j < len(lines) and not NEXTHEAD.match(lines[j]) and not HEAD.match(lines[j]):
                j += 1
            body = '\n'.join(lines[i + 1:j])
            low = body.lower()
            # split excluded / included parts
            ex_at = [mm.start() for mm in re.finditer(r'exclu', low)]
            in_at = [mm.start() for mm in re.finditer(r'inclu', low)]
            ex, inc = [], []
            if ex_at or in_at:
                marks = sorted([(p, 'ex') for p in ex_at[:1]] + [(p, 'in') for p in in_at[:1]])
                for k, (p, kind) in enumerate(marks):
                    end = marks[k + 1][0] if k + 1 < len(marks) else len(body)
                    part = rows(body[p:end])
                    (ex if kind == 'ex' else inc).extend(part)
            secs.append(dict(heading=lines[i].strip(), excluded=ex, included=inc,
                             nochange=bool(re.search(r'no\s+change', low)), text=' '.join(body.split())[:3000]))
            i = j
        else:
            i += 1
    body = re.split(r'About NSE Indices|About IISL|About India Index|For more information', flat)[0]
    body = re.sub(r'NIFTY\s*50\s*(?:0|Equal|Value|Shariah|Arbitrage|Dividend|USD|Futures|with|TR|PR|Index Futures)', ' ', body, flags=re.I)
    body = re.sub(r'NIFTY\s*Next\s*50\s*(?:Equal|Value|Shariah|Arbitrage|Dividend|USD|Futures|with)', ' ', body, flags=re.I)
    return dict(file=os.path.basename(pdf), how=how, eff=eff, sections=secs,
                mentions=len(re.findall(IDXRE + r'(?!\s*(?:Midcap|Smallcap|Bank|IT|Index Futures|Quality|Alpha|Low|Value|Dividend|Shariah|Equal|Momentum|\d))', body, re.I)))


if __name__ == '__main__':
    for p in sys.argv[1:]:
        print(json.dumps(parse(p)))
