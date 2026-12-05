"""Offline test of kite_download_daily.py with a fake KiteConnect (no network, no credentials)."""
import csv, os, sys, tempfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kite_download"))
import kite_download_daily as K

IST = timezone(timedelta(hours=5, minutes=30))

class NetworkException(Exception): pass
class TokenException(Exception): pass

class FakeClock:
    def __init__(self): self.t = 0.0
    def __call__(self): return self.t
    def sleep(self, s): self.t += s

class FakeKite:
    def __init__(self, clock, fail_plan=None, fatal_after=None):
        self.clock, self.calls, self.fail_plan, self.fatal_after = clock, [], dict(fail_plan or {}), fatal_after
        self.kwargs = []
    def instruments(self, ex):
        assert ex == "NSE"
        return [{"tradingsymbol": "AAA", "instrument_token": 1, "segment": "NSE", "instrument_type": "EQ"},
                {"tradingsymbol": "M&M", "instrument_token": 2, "segment": "NSE", "instrument_type": "EQ"},
                {"tradingsymbol": "NIFTY 50", "instrument_token": 256265, "segment": "INDICES", "instrument_type": "EQ"},
                {"tradingsymbol": "NEWCO", "instrument_token": 7, "segment": "NSE", "instrument_type": "EQ"},
                {"tradingsymbol": "AAA", "instrument_token": 99, "segment": "NFO-FUT", "instrument_type": "FUT"}]
    def historical_data(self, token, frm, to, interval, continuous=None, oi=None):
        assert interval == "day" and continuous is False and oi is False
        a = datetime.strptime(frm, "%Y-%m-%d %H:%M:%S").date(); b = datetime.strptime(to, "%Y-%m-%d %H:%M:%S").date()
        assert (b - a).days <= 1999, (frm, to)
        self.calls.append((self.clock(), token, a, b))
        if self.fatal_after is not None and len(self.calls) > self.fatal_after:
            raise TokenException("Token is invalid or has expired.")
        if self.fail_plan.get((token, a), 0) > 0:
            self.fail_plan[(token, a)] -= 1
            raise NetworkException("Too many requests")
        listed = date(2024, 1, 1) if token == 7 else date(2008, 3, 3)   # NEWCO listed recently; others from 2008
        out, d = [], max(a, listed)
        while d <= b:
            if d.weekday() < 5:
                out.append({"date": datetime(d.year, d.month, d.day, tzinfo=IST), "open": 1, "high": 2, "low": 0.5, "close": 1.5, "volume": 10})
            d += timedelta(days=1)
        return out

def main():
    work = Path(tempfile.mkdtemp()); os.chdir(work)
    K.OUT_DIR.mkdir(); K.PARTS_DIR.mkdir()
    ch = K.make_chunks(date(2000, 1, 1), date(2026, 12, 4))
    assert len(ch) == 5, ch
    assert all((b - a).days <= 1999 for a, b in ch) and ch[0][0] == date(2000, 1, 1) and ch[-1][1] == date(2026, 12, 4)
    assert all(ch[i + 1][0] == ch[i][1] + timedelta(days=1) for i in range(len(ch) - 1))
    K.remember_secret("SECRETKEY99"); assert "SECRETKEY99" not in K.scrub("bad SECRETKEY99 x")
    syms = ["AAA", "M&M", "NIFTY 50", "NEWCO", "OLDMERGED"]
    clock = FakeClock()
    kite = FakeKite(clock, fail_plan={(1, ch[2][0]): 2})
    lim = K.RateLimiter(clock=clock, sleep=clock.sleep)
    res = K.run(kite, syms, ch, date(2026, 12, 6), limiter=lim, sleep=clock.sleep)
    K.write_log(res)
    gaps = [b[0] - a[0] for a, b in zip(kite.calls, kite.calls[1:])]
    assert min(gaps) >= 0.35 - 1e-9, min(gaps)                     # <= ~3 requests per second
    assert len(kite.calls) == 4 * 5 + 2, len(kite.calls)            # 4 resolvable symbols x 5 chunks + 2 retries
    log = {r["symbol"]: r for r in csv.DictReader(open(K.OUT_DIR / K.LOG_NAME))}
    assert log["OLDMERGED"]["status"] == "MISSING" and log["OLDMERGED"]["instrument_token"] == ""
    assert log["AAA"]["status"] == "OK" and log["AAA"]["instrument_token"] == "1"
    assert log["NIFTY 50"]["status"] == "OK" and (K.OUT_DIR / "NIFTY50.csv").exists()
    assert (K.OUT_DIR / "M&M.csv").exists()
    rows = list(csv.reader(open(K.OUT_DIR / "AAA.csv")))
    assert rows[0] == ["date", "open", "high", "low", "close", "volume"]
    assert rows[1][0].startswith("2008-03-03") and rows[-1][0].startswith("2026-12-04"), (rows[1], rows[-1])
    assert len({r[0] for r in rows[1:]}) == len(rows) - 1          # no duplicate dates across chunks
    newco = list(csv.reader(open(K.OUT_DIR / "NEWCO.csv")))
    assert newco[1][0].startswith("2024-01-01")
    # nothing secret on disk
    for p in work.rglob("*"):
        if p.is_file():
            assert "SECRETKEY99" not in p.read_text(errors="ignore")
    # resume: second run fetches nothing (all chunks before 'today' cached)
    kite2 = FakeKite(clock)
    K.run(kite2, syms, ch, date(2026, 12, 6), limiter=lim, sleep=clock.sleep)
    assert kite2.calls == [], kite2.calls
    # fatal error stops cleanly
    for p in sorted(K.PARTS_DIR.rglob("*.csv")):
        p.unlink()
    kite3 = FakeKite(clock, fatal_after=3)
    r3 = K.run(kite3, syms, ch, date(2026, 12, 6), limiter=lim, sleep=clock.sleep)
    assert r3[-1].symbol == "(stopped)" and r3[-1].status == "STOPPED"
    # only read-only endpoints are referenced in the script
    src = (Path(K.__file__)).read_text()
    for bad in ("place_order", "modify_order", "cancel_order", "place_gtt", "convert_position"):
        assert bad not in src, bad
    print("daily mock test: ALL PASS")

if __name__ == "__main__":
    main()
