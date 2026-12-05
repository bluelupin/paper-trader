import {
  BackToTop,
  Callout,
  Checklist,
  Columns,
  Floating,
  Grid,
  LineChart,
  Metrics,
  Page,
  Properties,
  Rows,
  Section,
  Segmented,
  Table,
  Text,
  UsageBar,
  useMemo,
  useState,
} from "cursor/pages";

type Side = "Buy" | "Short";
type ExitReason =
  | "target hit"
  | "average-price exit"
  | "time stop"
  | "3:15 square-off"
  | "stop";
type Setup = "A" | "B" | "none";
type Filter = "all" | "wins" | "losses";

type Trade = {
  date: string;
  stock: string;
  side: Side;
  qty: number;
  entry: number;
  exit: number;
  reason: ExitReason;
  pnl: number;
  setup: Setup;
};

/** Phase 2 filled trades from ledger.csv, oldest first. Unfilled rows are omitted. */
const TRADES: Trade[] = [
  {
    date: "4 Nov",
    stock: "Power Grid",
    side: "Short",
    qty: 194,
    entry: 257.3,
    exit: 260.85,
    reason: "3:15 square-off",
    pnl: -728.7,
    setup: "none",
  },
  {
    date: "5 Nov",
    stock: "Dabur",
    side: "Short",
    qty: 116,
    entry: 385.2,
    exit: 387.6,
    reason: "time stop",
    pnl: -341.47,
    setup: "A",
  },
  {
    date: "5 Nov",
    stock: "PI Industries",
    side: "Short",
    qty: 13,
    entry: 1858.9,
    exit: 1769.0,
    reason: "3:15 square-off",
    pnl: 1113.0,
    setup: "A",
  },
  {
    date: "6 Nov",
    stock: "Bharti Airtel",
    side: "Short",
    qty: 24,
    entry: 2060.3,
    exit: 2085.3,
    reason: "average-price exit",
    pnl: -664.78,
    setup: "A",
  },
  {
    date: "6 Nov",
    stock: "PI Industries",
    side: "Short",
    qty: 28,
    entry: 1728.0,
    exit: 1728.3,
    reason: "time stop",
    pnl: -72.77,
    setup: "A",
  },
  {
    date: "9 Nov",
    stock: "ICICI Bank",
    side: "Short",
    qty: 31,
    entry: 1577.9,
    exit: 1580.5,
    reason: "average-price exit",
    pnl: -145.17,
    setup: "B",
  },
  {
    date: "9 Nov",
    stock: "SBI",
    side: "Buy",
    qty: 47,
    entry: 1045.85,
    exit: 1037.15,
    reason: "average-price exit",
    pnl: -473.43,
    setup: "A",
  },
  {
    date: "11 Nov",
    stock: "SBI Life",
    side: "Short",
    qty: 28,
    entry: 1754.0,
    exit: 1769.0,
    reason: "average-price exit",
    pnl: -484.66,
    setup: "A",
  },
  {
    date: "11 Nov",
    stock: "Tata Power",
    side: "Buy",
    qty: 137,
    entry: 364.7,
    exit: 367.92,
    reason: "target hit",
    pnl: 376.09,
    setup: "B",
  },
  {
    date: "12 Nov",
    stock: "Bajaj Finserv",
    side: "Buy",
    qty: 26,
    entry: 1900.9,
    exit: 1892.6,
    reason: "average-price exit",
    pnl: -280.47,
    setup: "A",
  },
  {
    date: "12 Nov",
    stock: "Grasim",
    side: "Buy",
    qty: 15,
    entry: 3127.3,
    exit: 3124.3,
    reason: "average-price exit",
    pnl: -108.84,
    setup: "B",
  },
  {
    date: "13 Nov",
    stock: "Alkem",
    side: "Short",
    qty: 9,
    entry: 5176.5,
    exit: 5110.0,
    reason: "3:15 square-off",
    pnl: 534.81,
    setup: "B",
  },
  {
    date: "16 Nov",
    stock: "Tata Motors PV",
    side: "Buy",
    qty: 187,
    entry: 266.5,
    exit: 265.75,
    reason: "average-price exit",
    pnl: -205.1,
    setup: "B",
  },
  {
    date: "16 Nov",
    stock: "Eicher Motors",
    side: "Short",
    qty: 5,
    entry: 7623.5,
    exit: 7625.0,
    reason: "time stop",
    pnl: -68.22,
    setup: "A",
  },
];

TRADES.push(
  {
    date: "18 Nov",
    stock: "Polycab",
    side: "Short",
    qty: 6,
    entry: 7516.5,
    exit: 7456.37,
    reason: "target hit",
    pnl: 297.62,
    setup: "B",
  },
  {
    date: "18 Nov",
    stock: "IIFL",
    side: "Short",
    qty: 74,
    entry: 670.55,
    exit: 671.7,
    reason: "average-price exit",
    pnl: -149.92,
    setup: "B",
  },
  {
    date: "19 Nov",
    stock: "Maruti Suzuki",
    side: "Buy",
    qty: 2,
    entry: 13273.0,
    exit: 13554.0,
    reason: "3:15 square-off",
    pnl: 505.21,
    setup: "A",
  },
  {
    date: "19 Nov",
    stock: "Hindustan Unilever",
    side: "Buy",
    qty: 24,
    entry: 2023.8,
    exit: 2023.0,
    reason: "average-price exit",
    pnl: -83.63,
    setup: "B",
  },
  {
    date: "20 Nov",
    stock: "Apollo Hospitals",
    side: "Buy",
    qty: 5,
    entry: 9093.5,
    exit: 9062.5,
    reason: "average-price exit",
    pnl: -218.29,
    setup: "A",
  },
  {
    date: "20 Nov",
    stock: "HCL Tech",
    side: "Buy",
    qty: 36,
    entry: 1354.2,
    exit: 1353.3,
    reason: "average-price exit",
    pnl: -96.89,
    setup: "B",
  },
);

TRADES.push(
  {
    date: "23 Nov",
    stock: "Tata Steel",
    side: "Short",
    qty: 296,
    entry: 168.45,
    exit: 162.6,
    reason: "target hit",
    pnl: 1666.82,
    setup: "A",
  },
  {
    date: "23 Nov",
    stock: "APL Apollo Tubes",
    side: "Short",
    qty: 13,
    entry: 1803.4,
    exit: 1659.13,
    reason: "target hit",
    pnl: 1820.14,
    setup: "A",
  },
);

TRADES.push(
  {
    date: "25 Nov",
    stock: "Cipla",
    side: "Buy",
    qty: 35,
    entry: 1425.2,
    exit: 1430.9,
    reason: "average-price exit",
    pnl: 134.54,
    setup: "A",
  },
  {
    date: "25 Nov",
    stock: "Tata Consumer",
    side: "Buy",
    qty: 42,
    entry: 1174.9,
    exit: 1170.8,
    reason: "average-price exit",
    pnl: -236.85,
    setup: "A",
  },
);

TRADES.push(
  {
    date: "26 Nov",
    stock: "HDFC Bank",
    side: "Buy",
    qty: 57,
    entry: 863.25,
    exit: 862.4,
    reason: "time stop",
    pnl: -113.1,
    setup: "A",
  },
  {
    date: "26 Nov",
    stock: "Schaeffler India",
    side: "Buy",
    qty: 13,
    entry: 3754.0,
    exit: 3732.0,
    reason: "average-price exit",
    pnl: -350.44,
    setup: "B",
  },
);

TRADES.push(
  {
    date: "27 Nov",
    stock: "Adani Ports",
    side: "Short",
    qty: 26,
    entry: 1907.6,
    exit: 1884.9,
    reason: "3:15 square-off",
    pnl: 525.44,
    setup: "A",
  },
  {
    date: "27 Nov",
    stock: "BSE",
    side: "Buy",
    qty: 12,
    entry: 4044.0,
    exit: 4036.4,
    reason: "average-price exit",
    pnl: -155.6,
    setup: "B",
  },
);

const START_EQUITY = 100000;
const EQUITY_AFTER = [
  99271.3, 98929.83, 100042.83, 99378.05, 99305.28, 99160.11, 98686.68,
  98202.02, 98578.11, 98297.64, 98188.8, 98723.61, 98518.51, 98450.29, 98747.91, 98597.99, 99103.2, 99019.57, 98801.28, 98704.39, 100371.21, 102191.35, 102325.89, 102089.04, 101975.94, 101625.5, 102150.94, 101995.34,
];
const PHASE2_EQUITY = 101995.34;
const NET_PNL = 1995.34;
const WINS = TRADES.filter((t) => t.pnl > 0);
const LOSSES = TRADES.filter((t) => t.pnl < 0);
const N_FILLS = TRADES.length;
const AVG_WIN =
  WINS.reduce((s, t) => s + t.pnl, 0) / Math.max(WINS.length, 1);
const AVG_LOSS =
  LOSSES.reduce((s, t) => s + t.pnl, 0) / Math.max(LOSSES.length, 1);
const WIN_PCT = N_FILLS ? Math.round((WINS.length / N_FILLS) * 100) : 0;
const PEAK_EQUITY = 100042.83; // max-drawdown peak (5 Nov); equity is now above it
const TROUGH_EQUITY = 98188.8;
const MAX_DROP = 1854.03;

/** Phase 3 filled trades from ledger.csv (from 30 Nov 2026, ₹3,00,000 start), in fill order. */
const P3_START = 300000;
const P3_TRADES: (Trade & { time: string })[] = [
  { date: "30 Nov", time: "9:55", stock: "BPCL", side: "Short", qty: 177, entry: 302.55, exit: 303.2, reason: "time stop", pnl: -181.26, setup: "A" },
  { date: "30 Nov", time: "10:05", stock: "KEC International", side: "Short", qty: 151, entry: 297.65, exit: 295.55, reason: "3:15 square-off", pnl: 253.97, setup: "A" },
  { date: "30 Nov", time: "10:05", stock: "IndiGo", side: "Short", qty: 18, entry: 5530.5, exit: 5543.0, reason: "average-price exit", pnl: -307.54, setup: "B" },
  { date: "30 Nov", time: "10:15", stock: "Adani Enterprises", side: "Short", qty: 37, entry: 2654.6, exit: 2665.22, reason: "stop", pnl: -474.96, setup: "B" },
  { date: "1 Dec", time: "9:55", stock: "Power Grid", side: "Short", qty: 192, entry: 271.55, exit: 272.4, reason: "time stop", pnl: -228.91, setup: "A" },
  { date: "1 Dec", time: "9:55", stock: "Sun Pharma", side: "Short", qty: 51, entry: 1924.2, exit: 1919.4, reason: "average-price exit", pnl: 162.79, setup: "A" },
  { date: "1 Dec", time: "9:55", stock: "Adani Green", side: "Short", qty: 35, entry: 1218.3, exit: 1221.8, reason: "average-price exit", pnl: -184.84, setup: "A" },
  { date: "2 Dec", time: "10:10", stock: "Paytm", side: "Short", qty: 36, entry: 1733.6, exit: 1750.4, reason: "average-price exit", pnl: -674.19, setup: "A" },
  { date: "2 Dec", time: "10:10", stock: "Aditya Birla Capital", side: "Short", qty: 237, entry: 420.25, exit: 416.89, reason: "target hit", pnl: 714.31, setup: "B" },
  { date: "2 Dec", time: "10:45", stock: "Welspun Corp", side: "Short", qty: 41, entry: 2402.0, exit: 2375.78, reason: "target hit", pnl: 992.96, setup: "B" },
  { date: "2 Dec", time: "10:50", stock: "APL Apollo Tubes", side: "Short", qty: 24, entry: 1584.9, exit: 1620.4, reason: "average-price exit", pnl: -912.76, setup: "A" },
  { date: "3 Dec", time: "10:05", stock: "Trent", side: "Short", qty: 22, entry: 3386.0, exit: 3416.9, reason: "average-price exit", pnl: -753.47, setup: "A" },
  { date: "3 Dec", time: "11:10", stock: "Cipla", side: "Short", qty: 69, entry: 1442.8, exit: 1443.5, reason: "average-price exit", pnl: -130.83, setup: "B" },
  { date: "3 Dec", time: "11:25", stock: "BEL", side: "Buy", qty: 234, entry: 426.5, exit: 425.45, reason: "average-price exit", pnl: -328.24, setup: "A" },
  { date: "4 Dec", time: "10:00", stock: "Dr. Reddy's", side: "Short", qty: 72, entry: 1388.3, exit: 1387.3, reason: "average-price exit", pnl: -10.67, setup: "A" },
  { date: "4 Dec", time: "10:10", stock: "HCL Tech", side: "Buy", qty: 70, entry: 1426.8, exit: 1424.1, reason: "average-price exit", pnl: -271.6, setup: "B" },
  { date: "4 Dec", time: "10:10", stock: "Tech Mahindra", side: "Buy", qty: 108, entry: 921.25, exit: 918.35, reason: "average-price exit", pnl: -395.61, setup: "B" },
  { date: "4 Dec", time: "11:20", stock: "HUL", side: "Buy", qty: 35, entry: 2217.2, exit: 2211.8, reason: "time stop", pnl: -263.67, setup: "A" },
];
const P3_EQUITY_AFTER = [299818.74, 300072.71, 299765.17, 299290.21, 299061.3, 299224.09, 299039.25, 298365.06, 299079.37, 300072.33, 299159.57, 298406.1, 298275.27, 297947.03, 297936.36, 297664.76, 297269.15, 297005.48];
const P3_EQUITY = 297005.48;
const P3_NET = -2994.52;
const P3_WINS = P3_TRADES.filter((t) => t.pnl > 0);
const P3_LOSSES = P3_TRADES.filter((t) => t.pnl < 0);
const P3_MAX_DROP = 3067.23;
const P3_DAYS = 5;
const COMBINED_FILLS = 46;
const COMBINED_NET = -999.18;
const COMBINED_NET_EX_BEST = -4486.14;
const DATA_AS_OF = "4 Dec 2026 close";
/** [R, best move in R, worst move in R] per filled trade in ledger order. From ledger.csv columns R, MFE_R, MAE_R (null = no usable price bars). */
type RRow = [number, number | null, number | null];
const P1_R: RRow[] = [
  [0.1, 0.55, 0.0], [-0.33, 0.1, -0.31], [-0.51, 0.05, -0.45],
];
const P2_R: RRow[] = [
  [-0.37, null, null], [-0.34, 0.11, -0.42], [1.15, 1.47, -0.42], [-0.9, 0.01, -0.87], [-0.17, 0.76, -0.27], [-0.74, 0.21, -0.62], [-0.86, 0.15, -0.81], [-0.78, 0.26, -0.67], [1.71, 2.0, -0.37], [-0.51, 0.24, -0.49], [-0.58, 0.86, -0.42], [1.54, 1.86, -0.21], [-1.03, 0.14, -0.84], [-0.08, 0.18, -0.4], [1.65, 2.0, -0.43], [-0.18, 0.21, -0.12], [0.67, 0.89, -0.15], [-0.43, 0.67, -0.2], [-0.33, 0.81, -0.23], [-0.5, 1.09, -0.5], [1.92, 2.0, -0.09], [1.94, 2.0, -0.07], [0.33, 1.86, -0.11], [-0.48, 0.42, -0.57], [-0.17, 0.73, -0.15], [-0.52, 0.07, -0.45], [1.06, 1.48, -0.39], [-0.8, 0.04, -0.72],
];
const P3_R: RRow[] = [
  [-0.18, 0.18, -0.18], [0.25, 0.67, -0.14], [-0.77, 0.25, -0.65], [-1.21, 0.0, -1.0], [-0.23, 0.34, -0.42], [0.25, 1.46, -0.06], [-0.18, 0.63, -0.13], [-0.69, 0.08, -0.69], [1.79, 2.0, -0.12], [1.85, 2.0, -0.38], [-0.92, 0.01, -0.88], [-0.77, 0.13, -0.73], [-0.26, 1.84, -0.43], [-0.48, 0.03, -0.39], [-0.02, 1.18, -0.33], [-0.32, 0.67, -0.23], [-0.59, 0.57, -0.52], [-0.27, 0.27, -0.49],
];
/** Every filled trade, Phase 2 then Phase 3, for the full trade log. */
type RFields = { r: number; mfe: number | null; mae: number | null };
function withR<T extends Trade>(rows: T[], r: RRow[]): (T & RFields)[] {
  return rows.map((t, i) => ({ ...t, r: r[i][0], mfe: r[i][1], mae: r[i][2] }));
}
const P3_ROWS = withR(P3_TRADES, P3_R);
const ALL_TRADES: (Trade & RFields)[] = [...withR(TRADES, P2_R), ...P3_ROWS];
const ALL_WINS = ALL_TRADES.filter((t) => t.pnl > 0);
const ALL_LOSSES = ALL_TRADES.filter((t) => t.pnl < 0);
/** Phase 3 day totals, built from P3_TRADES so new days appear automatically. */
const P3_DAILY = Object.entries(
  P3_TRADES.reduce((m, t) => {
    m[t.date] = (m[t.date] ?? 0) + t.pnl;
    return m;
  }, {} as Record<string, number>),
).map(([label, v]) => {
  const value = Math.round(v * 100) / 100;
  return { label, value, display: signedRupees(value) };
});

/* ===================== FIXED TEST: Setup A shorts only (from 7 Dec 2026) =====================
 * Close-out routine: run `python3 /home/box/paper-trader/research/test_stats.py --canvas`, append the printed
 * rows to TEST_TRADES (ledger order, nothing else changes) and set TEST_AS_OF. Everything in the fixed-test
 * section below (bar progress, tables, curves) is computed from these constants.
 * TEST_BACKTEST is frozen (Setup A short first signals before 7 Dec, uncapped, from research/all_signals.csv). */
type TestTrade = {
  date: string; time: string; stock: string; qty: number; entry: number; exit: number; reason: string;
  pnl0: number; r0: number; pnl5: number; r5: number; mfe: number | null; mae: number | null;
};
const TEST_START_EQUITY = 297005.48; // ledger equity after the 4 Dec close
const TEST_AS_OF = "setup done 5 Dec 2026; first test day is Mon 7 Dec";
const TEST_TRADES: TestTrade[] = [
  // ---- close-out appends one row per filled test trade below this line ----
];
/** [day, R at 0 bps, R at 5 bps], oldest first. */
const TEST_BACKTEST: [string, number, number][] = [
  ["4 Nov", -0.116, -0.184],
  ["5 Nov", -1.121, -1.268],
  ["5 Nov", -0.72, -0.844],
  ["5 Nov", -0.325, -0.371],
  ["5 Nov", 0.974, 0.826],
  ["5 Nov", 1.118, 1.094],
  ["9 Nov", 0.395, 0.346],
  ["11 Nov", -0.749, -0.828],
  ["12 Nov", 1.815, 1.592],
  ["12 Nov", 0.394, 0.322],
  ["16 Nov", -0.364, -0.435],
  ["16 Nov", -0.289, -0.347],
  ["16 Nov", -0.081, -0.126],
  ["16 Nov", -0.082, -0.107],
  ["18 Nov", 1.919, 1.833],
  ["23 Nov", 1.932, 1.876],
  ["23 Nov", 1.941, 1.917],
  ["23 Nov", 0.888, 0.812],
  ["25 Nov", 0.735, 0.652],
  ["27 Nov", -1.074, -1.149],
  ["27 Nov", -0.121, -0.168],
  ["27 Nov", 1.232, 1.09],
  ["27 Nov", 1.106, 1.006],
  ["30 Nov", -0.182, -0.236],
  ["30 Nov", 0.255, 0.21],
  ["1 Dec", -0.333, -0.43],
  ["1 Dec", -0.185, -0.228],
  ["1 Dec", -0.229, -0.282],
  ["1 Dec", -0.222, -0.304],
  ["1 Dec", 0.246, 0.098],
  ["1 Dec", -0.531, -0.637],
  ["2 Dec", -0.689, -0.753],
  ["2 Dec", -0.922, -0.961],
  ["2 Dec", 1.462, 1.33],
  ["2 Dec", 0.318, 0.257],
  ["2 Dec", 0.298, 0.22],
  ["3 Dec", -0.77, -0.846],
  ["4 Dec", -0.016, -0.17],
];
type TestRow = { day: string; r0: number; r5: number };
const TEST_SEQ: TestRow[] = [
  ...TEST_BACKTEST.map(([day, r0, r5]) => ({ day, r0, r5 })),
  ...TEST_TRADES.map((t) => ({ day: t.date, r0: t.r0, r5: t.r5 })),
];
const BAR_MIN_TRADES = 100;
const BAR_MIN_AVG_R = 0.1;
const BAR_MAX_DD_R = 8;
const BAR_DROP_DAYS = 2;
function barEval(rows: TestRow[], key: "r0" | "r5") {
  const vals = rows.map((x) => x[key]);
  const total = vals.reduce((s, v) => s + v, 0);
  const byDay: Record<string, number> = {};
  rows.forEach((x) => {
    byDay[x.day] = (byDay[x.day] ?? 0) + x[key];
  });
  const days = Object.entries(byDay).sort((a, b) => b[1] - a[1]);
  const best = days.slice(0, BAR_DROP_DAYS);
  const exBest = days.length > BAR_DROP_DAYS ? total - best.reduce((s, d) => s + d[1], 0) : null;
  let cum = 0;
  let peak = 0;
  let dd = 0;
  vals.forEach((v) => {
    cum += v;
    peak = Math.max(peak, cum);
    dd = Math.max(dd, peak - cum);
  });
  return { n: vals.length, total, avg: vals.length ? total / vals.length : 0, best, exBest, dd, wins: vals.filter((v) => v > 0).length };
}
const BAR5 = barEval(TEST_SEQ, "r5");
const BAR0 = barEval(TEST_SEQ, "r0");
const BAR_OK = [
  BAR5.n >= BAR_MIN_TRADES,
  BAR5.avg >= BAR_MIN_AVG_R,
  BAR5.exBest !== null && BAR5.exBest > 0,
  BAR5.dd <= BAR_MAX_DD_R,
];
const BAR_MET = BAR_OK.every((x) => x);
function cumSum(xs: number[]): number[] {
  let s = 0;
  return xs.map((x) => {
    s += x;
    return Math.round(s * 100) / 100;
  });
}
const T_CUM_R0 = cumSum(TEST_TRADES.map((t) => t.r0));
const T_CUM_R5 = cumSum(TEST_TRADES.map((t) => t.r5));
const T_EQ0 = cumSum(TEST_TRADES.map((t) => t.pnl0)).map((v) => Math.round((TEST_START_EQUITY + v) * 100) / 100);
const T_EQ5 = cumSum(TEST_TRADES.map((t) => t.pnl5)).map((v) => Math.round((TEST_START_EQUITY + v) * 100) / 100);
const T_NET0 = TEST_TRADES.reduce((s, t) => s + t.pnl0, 0);
const T_NET5 = TEST_TRADES.reduce((s, t) => s + t.pnl5, 0);
function testLabel(i: number): string {
  const n = TEST_TRADES.length;
  return i === 0 || i === n - 1 || i % Math.max(1, Math.ceil(n / 5)) === 0 ? TEST_TRADES[i].date : "";
}

function rupees(n: number, paise = true): string {
  const sign = n < 0 ? "\u2212" : "";
  const abs = Math.abs(n);
  const usePaise = paise || abs % 1 !== 0;
  const [whole, fraction] = (usePaise ? abs.toFixed(2) : abs.toFixed(0)).split(
    ".",
  );
  const last3 = whole.slice(-3);
  const head = whole.slice(0, -3);
  const grouped = head
    ? head.replace(/\B(?=(\d{2})+(?!\d))/g, ",") + "," + last3
    : last3;
  return fraction !== undefined
    ? `${sign}\u20B9${grouped}.${fraction}`
    : `${sign}\u20B9${grouped}`;
}

function signedRupees(n: number): string {
  if (n > 0) return "+" + rupees(n);
  return rupees(n);
}

function pnlTone(n: number): "success" | "danger" | undefined {
  if (n > 0) return "success";
  if (n < 0) return "danger";
  return undefined;
}

function sumPnl(rows: Trade[]): number {
  return rows.reduce((s, t) => s + t.pnl, 0);
}

function signedR(n: number): string {
  const sign = n > 0 ? "+" : n < 0 ? "\u2212" : "";
  return `${sign}${Math.abs(n).toFixed(2)}R`;
}

function mean(xs: number[]): number {
  return xs.length ? xs.reduce((s, x) => s + x, 0) / xs.length : 0;
}

function rStats(r: RRow[]) {
  const all = r.map((x) => x[0]);
  return {
    n: r.length,
    total: all.reduce((s, x) => s + x, 0),
    avg: mean(all),
    avgWin: mean(all.filter((x) => x > 0)),
    avgLoss: mean(all.filter((x) => x < 0)),
    avgBest: mean(r.map((x) => x[1]).filter((x): x is number => x !== null)),
    avgWorst: mean(r.map((x) => x[2]).filter((x): x is number => x !== null)),
  };
}

function rOrBlank(v: number | null): string {
  return v === null ? "\u2014" : signedR(v);
}

const EXIT_ORDER: ExitReason[] = [
  "target hit",
  "average-price exit",
  "time stop",
  "3:15 square-off",
  "stop",
];

export default function PaperTradingDashboard() {
  const [filter, setFilter] = useState<Filter>("all");

  const visible = useMemo(() => {
    const rows =
      filter === "wins" ? ALL_WINS : filter === "losses" ? ALL_LOSSES : ALL_TRADES;
    return [...rows].reverse();
  }, [filter]);

  return (
    <Page
      title="Paper Trading Dashboard"
      width="wide"
      summary={`Fixed test from 7 Dec (Setup A shorts only): ${BAR5.n} of ${BAR_MIN_TRADES} trades toward the new real-money bar, average ${signedR(BAR5.avg)} a trade after 5 bps (needs +${BAR_MIN_AVG_R.toFixed(2)}R); answer stays keep paper trading until all four conditions hold. Earlier phases below are frozen. Phase 3 (from \u20B93,00,000 on 30 Nov) is at ${rupees(P3_EQUITY)} after 5 days: ${P3_TRADES.length} trades, ${P3_WINS.length} wins, ${signedRupees(P3_NET)} net (\u22121.00%). Phase 2 stays frozen at \u20B91,01,995.34 (28 trades, +2.00%). Phase 3 in R: ${signedR(rStats(P3_R).total)} (average ${signedR(rStats(P3_R).avg)} a trade). Combined readiness: ${COMBINED_FILLS} of 60 fills. Data as of ${DATA_AS_OF}; paper trades only.`}
    >
      <Section
        heading="Fixed test: Setup A shorts (from 7 Dec)"
        id="fixedtest"
        caption={`From Mon 7 Dec 2026 only Setup A shorts are traded, with no rule changes during the test. Every other signal is logged as a shadow, not traded. Every trade is shown at 0 bps and after 5 bps of slippage on each leg. Data as of ${TEST_AS_OF}.`}
      >
        <Callout tone={BAR_MET ? "success" : "warning"} lead={BAR_MET ? "All four conditions are met" : "Keep paper trading"}>
          {BAR_MET
            ? "The new real-money bar is met on paper. Going live is Ashish's decision, with the reviewer's check first."
            : "The answer stays \"keep paper trading\", including on 31 Dec, until all four conditions below hold at the same time."}
        </Callout>
        <Metrics
          metrics={[
            {
              value: `${BAR5.n} of ${BAR_MIN_TRADES}`,
              label: "Setup A short trades toward the bar",
              detail: `${TEST_BACKTEST.length} backtest + ${TEST_TRADES.length} paper`,
            },
            {
              value: signedR(BAR5.avg),
              label: "Average R per trade, after 5 bps",
              detail: `Needs +${BAR_MIN_AVG_R.toFixed(2)}R. Before slippage: ${signedR(BAR0.avg)}`,
              tone: BAR5.avg >= BAR_MIN_AVG_R ? "success" : "danger",
            },
            {
              value: BAR5.exBest === null ? "\u2014" : signedR(BAR5.exBest),
              label: "Total R without the best 2 days",
              detail: `Total with all days ${signedR(BAR5.total)} after 5 bps; must stay above zero`,
              tone: BAR5.exBest === null ? undefined : pnlTone(BAR5.exBest),
            },
            {
              value: `${BAR5.dd.toFixed(2)}R`,
              label: "Largest drawdown, after 5 bps",
              detail: `Must be ${BAR_MAX_DD_R}R or less. Before slippage: ${BAR0.dd.toFixed(2)}R`,
              tone: BAR5.dd <= BAR_MAX_DD_R ? undefined : "danger",
            },
            {
              value: String(TEST_TRADES.length),
              label: "Paper test trades since 7 Dec",
              detail: `${TEST_TRADES.filter((t) => t.r5 > 0).length} won after 5 bps, ${TEST_TRADES.filter((t) => t.r0 > 0).length} before`,
            },
            {
              value: signedR(T_CUM_R0.length ? T_CUM_R0[T_CUM_R0.length - 1] : 0),
              label: "Test R so far, 0 bps",
              detail: `${signedRupees(T_NET0)} net of charges`,
              tone: pnlTone(T_NET0),
            },
            {
              value: signedR(T_CUM_R5.length ? T_CUM_R5[T_CUM_R5.length - 1] : 0),
              label: "Test R so far, after 5 bps",
              detail: `${signedRupees(T_NET5)} net of charges`,
              tone: pnlTone(T_NET5),
            },
          ]}
        />
        <UsageBar
          total={BAR_MIN_TRADES}
          topLeftLabel="Setup A short trades toward the 100-trade minimum"
          topRightLabel={`${BAR5.n} of ${BAR_MIN_TRADES}`}
          segments={[
            { id: "backtest", value: TEST_BACKTEST.length, color: "blue" },
            { id: "paper", value: TEST_TRADES.length, color: "green" },
          ]}
        />
        <Text>Blue is the backtest (uncapped Setup A short signals on real 1-minute prices, 4 Nov to 4 Dec). Green is the paper test from 7 Dec.</Text>
        <Checklist
          items={[
            {
              text: `At least ${BAR_MIN_TRADES} Setup A short trades (backtest plus paper)`,
              done: BAR_OK[0],
              meta: `${BAR5.n} of ${BAR_MIN_TRADES}`,
            },
            {
              text: `Average at least +${BAR_MIN_AVG_R.toFixed(2)}R per trade after 5 bps`,
              done: BAR_OK[1],
              meta: `${signedR(BAR5.avg)} after 5 bps; ${signedR(BAR0.avg)} before`,
            },
            {
              text: "Still positive without the best 2 days",
              done: BAR_OK[2],
              meta: `Best days: ${BAR5.best.map((d) => `${d[0]} ${signedR(d[1])}`).join(", ")}. Without them: ${BAR5.exBest === null ? "not enough days" : signedR(BAR5.exBest)} after 5 bps (before slippage ${BAR0.exBest === null ? "not enough days" : signedR(BAR0.exBest)})`,
            },
            {
              text: `Largest drawdown no more than ${BAR_MAX_DD_R}R`,
              done: BAR_OK[3],
              meta: `${BAR5.dd.toFixed(2)}R after 5 bps; ${BAR0.dd.toFixed(2)}R before`,
            },
          ]}
        />
        {TEST_TRADES.length > 0 ? (
          <Grid columns={2}>
            <LineChart
              ceiling={Math.ceil(Math.max(1, ...T_CUM_R0, ...T_CUM_R5))}
              floor={Math.floor(Math.min(-1, ...T_CUM_R0, ...T_CUM_R5))}
              format={(v) => signedR(v)}
              points={[{ label: "Start", value: 0 }, ...T_CUM_R0.map((v, i) => ({ label: testLabel(i), value: v }))]}
              secondary={{ label: "After 5 bps", values: [0, ...T_CUM_R5] }}
              labels={["Test R, 0 bps", "Test R, after 5 bps"]}
            />
            <LineChart
              ceiling={Math.ceil(Math.max(TEST_START_EQUITY, ...T_EQ0, ...T_EQ5) / 500) * 500}
              floor={Math.floor(Math.min(TEST_START_EQUITY, ...T_EQ0, ...T_EQ5) / 500) * 500}
              format={(v) => rupees(v, false)}
              points={[{ label: "Start", value: TEST_START_EQUITY }, ...T_EQ0.map((v, i) => ({ label: testLabel(i), value: v }))]}
              secondary={{ label: "After 5 bps", values: [TEST_START_EQUITY, ...T_EQ5] }}
              labels={["Test equity, 0 bps", "Test equity, after 5 bps"]}
            />
          </Grid>
        ) : null}
        {TEST_TRADES.length > 0 ? (
          <Table
            columns={["Date", "Time", "Stock", "Shares", "Entry", "Exit", "How it ended", "Net P&L, 0 bps", "R, 0 bps", "Net P&L, 5 bps", "R, 5 bps", "Best move", "Worst move"]}
            align={["start", "start", "start", "end", "end", "end", "start", "end", "end", "end", "end", "end", "end"]}
            rows={[...TEST_TRADES].reverse().map((t) => [
              t.date,
              t.time,
              t.stock,
              String(t.qty),
              rupees(t.entry),
              rupees(t.exit),
              t.reason,
              { text: signedRupees(t.pnl0), tone: pnlTone(t.pnl0) },
              { text: signedR(t.r0), tone: pnlTone(t.r0) },
              { text: signedRupees(t.pnl5), tone: pnlTone(t.pnl5) },
              { text: signedR(t.r5), tone: pnlTone(t.r5) },
              rOrBlank(t.mfe),
              rOrBlank(t.mae),
            ])}
          />
        ) : null}
        <Properties
          items={[
            {
              label: "What is traded",
              value: "Setup A shorts only, exactly as the rules did them before 7 Dec: breakout below the 9:15\u20139:45 range between 9:50 and 11:30, Nifty below its average price, a stock at least twice as busy as usual. No range-width filter, no time cut. Risk \u20B91,000 a trade, position up to \u20B91,00,000, at most 3 open and 4 a day, daily stop at \u2212\u20B92,000 counting open trades.",
            },
            {
              label: "What is only logged",
              value: "Setup A buys and every Setup B signal go into the shadow log (taken = false) every day, so the full picture keeps building without trading it.",
            },
            {
              label: "Two ways of booking",
              value: "Every trade is recorded at real prices (0 bps) and again with 5 bps of slippage on each of the two fills, the way a real order would likely fill. The bar uses the 5 bps numbers.",
            },
            {
              label: "No changes during the test",
              value: "Ideas go into proposals in the repo and are reviewed weekly. Only items the reviewer marks ACCEPT are applied, on Monday mornings.",
            },
          ]}
        />
      </Section>

      <Section heading="Where things stand" id="stand" caption={`Live: the \u20B93,00,000 December pool (Phase 3). Data as of ${DATA_AS_OF}.`}>
        <Metrics
          metrics={[
            {
              value: rupees(P3_EQUITY),
              label: "Current equity (\u20B93L pool)",
              detail: `${((P3_EQUITY / P3_START - 1) * 100).toFixed(2)}% from \u20B93,00,000 since 30 Nov`,
              tone: pnlTone(P3_NET),
            },
            {
              value: signedRupees(P3_NET),
              label: "December net P&L",
              detail: `After charges; ${P3_WINS.length} of ${P3_TRADES.length} trades won`,
              tone: pnlTone(P3_NET),
            },
            {
              value: `${COMBINED_FILLS} of 60`,
              label: "Old 60-trade check (replaced 5 Dec)",
              detail: "November and December together",
            },
            {
              value: signedRupees(COMBINED_NET_EX_BEST),
              label: "Net without best day",
              detail: `Combined net ${signedRupees(COMBINED_NET)}; must be positive to pass`,
              tone: pnlTone(COMBINED_NET_EX_BEST),
            },
          ]}
        />
        <Text>{"November's \u20B91 lakh run (Phase 2), finished and frozen:"}</Text>
        <Metrics
          metrics={[
            {
              value: rupees(PHASE2_EQUITY),
              label: "Phase 2 equity (frozen)",
              detail: "Up 2.00% from \u20B91,00,000; Phase 3 starts 30 Nov at \u20B93,00,000",
              tone: "success",
            },
            {
              value: signedRupees(NET_PNL),
              label: "Phase 2 net P&L",
              detail: "After charges, 4\u201327 Nov",
              tone: "success",
            },
            {
              value: `${WINS.length} of ${N_FILLS}`,
              label: "Win rate",
              detail: `${WIN_PCT}% \u2014 ${WINS.length} wins, ${LOSSES.length} losses`,
            },
            {
              value: String(N_FILLS),
              label: "Filled trades",
              detail: "15 days with fills; 17 Nov had none",
            },
          ]}
        />
        <Metrics
          metrics={[
            {
              value: rupees(AVG_WIN),
              label: "Average win",
              detail: "Across the 9 winning trades",
            },
            {
              value: signedRupees(AVG_LOSS),
              label: "Average loss",
              detail: "Across the 19 losing trades",
              tone: "danger",
            },
            {
              value: rupees(MAX_DROP),
              label: "Biggest drop from a peak",
              detail: `1.85% from ${rupees(PEAK_EQUITY)} down to ${rupees(TROUGH_EQUITY)}`,
              tone: "danger",
            },
          ]}
        />
      </Section>

      <Section
        heading={"Phase 3 (live book, from \u20B93,00,000)"}
        id="phase3"
        caption={`December paper trading uses a \u20B93,00,000 pool, the same size as the planned real budget from 1 Jan 2027. Phase 2 is kept as a finished record. Data as of ${DATA_AS_OF}.`}
      >
        <Metrics
          metrics={[
            {
              value: rupees(P3_EQUITY),
              label: "Phase 3 equity",
              detail: `${((P3_EQUITY / P3_START - 1) * 100).toFixed(2)}% from \u20B93,00,000`,
              tone: pnlTone(P3_NET),
            },
            {
              value: signedRupees(P3_NET),
              label: "Phase 3 net P&L",
              detail: "After charges, since 30 Nov",
              tone: pnlTone(P3_NET),
            },
            {
              value: `${P3_WINS.length} of ${P3_TRADES.length}`,
              label: "Win rate",
              detail: `${Math.round((P3_WINS.length / P3_TRADES.length) * 100)}% \u2014 ${P3_WINS.length} wins, ${P3_LOSSES.length} losses`,
            },
            {
              value: String(P3_DAYS),
              label: "Days logged",
            },
          ]}
        />
        <Metrics
          metrics={[
            {
              value: rupees(sumPnl(P3_WINS) / Math.max(P3_WINS.length, 1)),
              label: "Average win",
            },
            {
              value: signedRupees(sumPnl(P3_LOSSES) / Math.max(P3_LOSSES.length, 1)),
              label: "Average loss",
              tone: "danger",
            },
            {
              value: rupees(P3_MAX_DROP),
              label: "Biggest drop from a peak",
              detail: "1.02% from \u20B93,00,072.71 (30 Nov) to \u20B92,97,005.48 (4 Dec close)",
              tone: "danger",
            },
          ]}
        />
        <Metrics
          metrics={[
            {
              value: signedR(rStats(P3_R).total),
              label: "Phase 3 total in R",
              detail: "1R = the money planned to risk on a trade",
              tone: pnlTone(rStats(P3_R).total),
            },
            {
              value: signedR(rStats(P3_R).avg),
              label: "Average per trade",
              detail: `Wins average ${signedR(rStats(P3_R).avgWin)}, losses ${signedR(rStats(P3_R).avgLoss)}`,
              tone: pnlTone(rStats(P3_R).avg),
            },
            {
              value: signedR(rStats(P3_R).avgBest),
              label: "Average best move",
              detail: "How far trades ran our way before they ended",
            },
            {
              value: signedR(rStats(P3_R).avgWorst),
              label: "Average worst move",
              detail: "How far trades ran against us before they ended",
            },
          ]}
        />
        <LineChart
          ceiling={300500}
          floor={297800}
          format={(v) => rupees(v, false)}
          points={[
            { label: "Start", value: P3_START },
            ...P3_EQUITY_AFTER.map((v, i) => ({ label: i === 0 ? "30 Nov" : i === 4 ? "1 Dec" : i === 7 ? "2 Dec" : i === 11 ? "3 Dec" : i === 14 ? "4 Dec" : "", value: v })),
          ]}
        />
        <Table
          columns={["Date", "Time", "Stock", "Buy or short", "Setup", "Shares", "Entry", "Exit", "How it ended", "Net P&L", "R", "Best move", "Worst move"]}
          align={["start", "start", "start", "start", "start", "end", "end", "end", "start", "end", "end", "end", "end"]}
          rows={[...P3_ROWS].reverse().map((t) => [
            t.date,
            t.time,
            t.stock,
            t.side,
            t.setup,
            String(t.qty),
            rupees(t.entry),
            rupees(t.exit),
            t.reason,
            { text: signedRupees(t.pnl), tone: pnlTone(t.pnl) },
            { text: signedR(t.r), tone: pnlTone(t.r) },
            rOrBlank(t.mfe),
            rOrBlank(t.mae),
          ])}
        />
        <Properties
          items={[
            {
              label: "Started",
              value: "Monday 30 Nov 2026, at \u20B93,00,000",
            },
            {
              label: "Phase 2 record",
              value: "Frozen at \u20B91,01,995.34 after 28 trades, 9 wins (4\u201327 Nov)",
            },
            {
              label: "Risk and size",
              value:
                "Still \u20B91,000 risk per trade. A position can be up to \u20B91,00,000, with at most 3 trades open at once so we never use borrowed money, and at most 4 trades a day. The daily stop stays at \u20B92,000, now counting open trades too.",
            },
            {
              label: "Real-money review",
              value:
                "End of December 2026, for a target start of 1 Jan 2027. The bar uses Phase 2 and Phase 3 trades together.",
            },
          ]}
        />
      </Section>

      <Section
        heading="Results in R"
        id="rmultiples"
        caption={"R is a trade's net profit or loss (after charges) divided by the money we planned to risk on it: shares times the distance from entry to the stop. +1R means we made what we risked, \u22121R means we lost it. Best and worst move are how far the price went for and against us while the trade was open, from Yahoo 1-minute prices, in R. The 4 Nov Power Grid trade has no usable price bars, so its best and worst move are blank. R is the same rupee result, just measured against the risk taken."}
      >
        <Table
          columns={["Phase", "Trades", "Total", "Average", "Average win", "Average loss", "Average best move", "Average worst move"]}
          align={["start", "end", "end", "end", "end", "end", "end", "end"]}
          rows={(
            [
              ["Phase 1 (\u20B910,000)", P1_R],
              ["Phase 2 (\u20B91 lakh, frozen)", P2_R],
              ["Phase 3 (\u20B93 lakh)", P3_R],
              ["All three", [...P1_R, ...P2_R, ...P3_R]],
            ] as [string, RRow[]][]
          ).map(([label, rows]) => {
            const s = rStats(rows);
            return [
              label,
              String(s.n),
              { text: signedR(s.total), tone: pnlTone(s.total) },
              { text: signedR(s.avg), tone: pnlTone(s.avg) },
              signedR(s.avgWin),
              signedR(s.avgLoss),
              signedR(s.avgBest),
              signedR(s.avgWorst),
            ];
          })}
        />
        <Table
          columns={["How the trade ended (Phases 2 and 3)", "Trades", "Total in R", "Average", "Average best move", "Average worst move"]}
          align={["start", "end", "end", "end", "end", "end"]}
          rows={EXIT_ORDER.map((reason) => {
            const rows = ALL_TRADES.filter((t) => t.reason === reason);
            const total = rows.reduce((s, t) => s + t.r, 0);
            const best = rows.map((t) => t.mfe).filter((x): x is number => x !== null);
            const worst = rows.map((t) => t.mae).filter((x): x is number => x !== null);
            return [
              reason,
              String(rows.length),
              rows.length === 0 ? "\u2014" : { text: signedR(total), tone: pnlTone(total) },
              rows.length === 0 ? "\u2014" : signedR(total / rows.length),
              rows.length === 0 ? "\u2014" : signedR(mean(best)),
              rows.length === 0 ? "\u2014" : signedR(mean(worst)),
            ];
          })}
        />
        <Properties
          items={[
            {
              label: "Stops rarely mattered",
              value: "Only 1 of 49 trades hit its stop (Adani Enterprises, 30 Nov). Almost every loss came from an exit rule, not the stop. Winners never went further than \u22120.43R against us before they won.",
            },
            {
              label: "Trades often get ahead, then give it back",
              value: "Of 48 trades with price bars, 14 reached +1R at some point but only 6 reached the +2R target. 3 of the 14 still ended at or below zero (HCL Tech 20 Nov, Cipla 3 Dec, Dr. Reddy's 4 Dec) because the average-price exit closed them first. 11 of the 34 losers had been at least +0.5R ahead.",
            },
            {
              label: "The average-price exit is where the R goes",
              value: "26 trades ended on the average-price exit: \u221213.06R in total, \u22120.50R each, with an average best move of only +0.53R. Every other exit type together made +11.77R. This is an observation on 46 trades, not a rule change; no rule changes until the reviewer has seen the realistic-fill re-run.",
            },
            {
              label: "Who counts the R",
              value: "Every ledger row now carries planned risk, R, best move and worst move, and the close-out writes them for each new trade.",
            },
          ]}
        />
      </Section>

      <Section
        heading="How the paper account has moved"
        id="equity"
        caption={`Phase 2 only, now frozen. After each paper trade, starting at ${rupees(START_EQUITY, false)}. The dashed line is that starting amount. The lowest point was ${rupees(TROUGH_EQUITY)} after Grasim on 12 Nov, a drop of ${rupees(MAX_DROP)} (1.85%) from the peak of ${rupees(PEAK_EQUITY)} after PI Industries on 5 Nov.`}
      >
        <LineChart
          points={[
            { label: "Start", value: START_EQUITY },
            { label: "4 Nov", value: EQUITY_AFTER[0] },
            { label: "", value: EQUITY_AFTER[1] },
            { label: "5 Nov", value: EQUITY_AFTER[2] },
            { label: "6 Nov", value: EQUITY_AFTER[3] },
            { label: "", value: EQUITY_AFTER[4] },
            { label: "9 Nov", value: EQUITY_AFTER[5] },
            { label: "", value: EQUITY_AFTER[6] },
            { label: "", value: EQUITY_AFTER[7] },
            { label: "11 Nov", value: EQUITY_AFTER[8] },
            { label: "", value: EQUITY_AFTER[9] },
            { label: "12 Nov", value: EQUITY_AFTER[10] },
            { label: "13 Nov", value: EQUITY_AFTER[11] },
            { label: "16 Nov", value: EQUITY_AFTER[12] },
            { label: "", value: EQUITY_AFTER[13] },
{ label: "", value: EQUITY_AFTER[14] },
{ label: "18 Nov", value: EQUITY_AFTER[15] },
{ label: "", value: EQUITY_AFTER[16] },
{ label: "19 Nov", value: EQUITY_AFTER[17] },
{ label: "", value: EQUITY_AFTER[18] },
{ label: "20 Nov", value: EQUITY_AFTER[19] },
{ label: "", value: EQUITY_AFTER[20] },
{ label: "23 Nov", value: EQUITY_AFTER[21] },
{ label: "", value: EQUITY_AFTER[22] },
{ label: "25 Nov", value: EQUITY_AFTER[23] },
{ label: "", value: EQUITY_AFTER[24] },
{ label: "", value: EQUITY_AFTER[25] },
{ label: "27 Nov", value: EQUITY_AFTER[26] },
{ label: "", value: EQUITY_AFTER[27] },
          ]}
          floor={98000}
          ceiling={102500}
          format={(v) => rupees(v, false)}
          secondary={{
            label: "Starting \u20B91,00,000",
            values: Array(29).fill(START_EQUITY),
          }}
          labels={["Paper account", "Starting \u20B91,00,000"]}
        />
      </Section>

      <Section
        heading="Profit or loss by day"
        id="daily"
        caption={"Net result for each day that had a filled trade, after charges. Losing days hang below the line in red. 5 Nov, 13 Nov, 18 Nov, 19 Nov, 23 Nov and 27 Nov are the gaining days so far; 23 Nov, with two target hits, made +\u20B93,486.96, the best day yet. 25 Nov was \u2212\u20B9102.31, 26 Nov \u2212\u20B9463.54, and 27 Nov +\u20B9369.84. From 30 Nov the days are from the \u20B93 lakh December pool, still at \u20B91,000 risk per trade; 30 Nov was \u2212\u20B9709.79, 1 Dec \u2212\u20B9250.96, 2 Dec +\u20B9120.32, 3 Dec \u2212\u20B91,212.54 and 4 Dec \u2212\u20B9941.55."}
      >
        <Columns
          emphasis="none"
          points={[
            { label: "4 Nov", value: -728.7, display: signedRupees(-728.7) },
            { label: "5 Nov", value: 771.53, display: signedRupees(771.53) },
            { label: "6 Nov", value: -737.55, display: signedRupees(-737.55) },
            { label: "9 Nov", value: -618.6, display: signedRupees(-618.6) },
            {
              label: "11 Nov",
              value: -108.57,
              display: signedRupees(-108.57),
            },
            {
              label: "12 Nov",
              value: -389.31,
              display: signedRupees(-389.31),
            },
            { label: "13 Nov", value: 534.81, display: signedRupees(534.81) },
            { label: "16 Nov", value: -273.32, display: signedRupees(-273.32) },
{ label: "18 Nov", value: 147.7, display: signedRupees(147.7) },
{ label: "19 Nov", value: 421.58, display: signedRupees(421.58) },
{ label: "20 Nov", value: -315.18, display: signedRupees(-315.18) },
{ label: "23 Nov", value: 3486.96, display: signedRupees(3486.96) },
{ label: "25 Nov", value: -102.31, display: signedRupees(-102.31) },
{ label: "26 Nov", value: -463.54, display: signedRupees(-463.54) },
{ label: "27 Nov", value: 369.84, display: signedRupees(369.84) },
            ...P3_DAILY,
          ]}
        />
      </Section>

      <Section
        heading="Every paper trade"
        id="log"
        caption={"Newest first, November (\u20B91 lakh) and December (\u20B93 lakh) together. Every losing trade is listed. One idea did not fill (an SBI short on 4 Nov) and is not in this list. An average-price exit means a 5-minute candle closed back across the day's average price, so the rules took us out."}
        actions={
          <Segmented
            options={[
              { value: "all", label: "All", count: ALL_TRADES.length },
              { value: "wins", label: "Wins", count: ALL_WINS.length },
              { value: "losses", label: "Losses", count: ALL_LOSSES.length },
            ]}
            value={filter}
            onChange={setFilter}
          />
        }
      >
        {visible.length === 0 ? (
          <Text>No trades in this view.</Text>
        ) : (
          <Table
            columns={["Date", "Stock", "Buy or short", "Shares", "Entry", "Exit", "How it ended", "Net P&L", "R", "Best move", "Worst move"]}
            align={["start", "start", "start", "end", "end", "end", "start", "end", "end", "end", "end"]}
            rows={visible.map((t) => [
              t.date,
              t.stock,
              t.side,
              String(t.qty),
              rupees(t.entry),
              rupees(t.exit),
              t.reason,
              { text: signedRupees(t.pnl), tone: pnlTone(t.pnl) },
              { text: signedR(t.r), tone: pnlTone(t.r) },
              rOrBlank(t.mfe),
              rOrBlank(t.mae),
            ])}
          />
        )}
      </Section>

      <Section
        heading="Where the profit and loss came from"
        id="breakdown"
        caption={"Power Grid on 4 Nov has no breakout or pullback tag \u2014 it was taken before the current rules started on 5 Nov, and was held to the 3:15 close because the 1:30 time stop was not in force yet. No trade has hit its hard stop."}
      >
        <Grid columns={3}>
          <div>
            <Text>How the trade ended</Text>
            <Table
              columns={["Reason", "Trades", "Net P&L"]}
              align={["start", "end", "end"]}
              rows={EXIT_ORDER.map((reason) => {
                const rows = TRADES.filter((t) => t.reason === reason);
                const total = sumPnl(rows);
                return [
                  reason,
                  String(rows.length),
                  rows.length === 0
                    ? "\u2014"
                    : {
                        text: signedRupees(total),
                        tone: pnlTone(total),
                      },
                ];
              })}
            />
          </div>
          <div>
            <Text>Buy vs short</Text>
            <Table
              columns={["Side", "Trades", "Net P&L"]}
              align={["start", "end", "end"]}
              rows={(
                [
                  ["Buy", "Buy"],
                  ["Short", "Short"],
                ] as const
              ).map(([label, side]) => {
                const rows = TRADES.filter((t) => t.side === side);
                const total = sumPnl(rows);
                return [
                  label,
                  String(rows.length),
                  { text: signedRupees(total), tone: pnlTone(total) },
                ];
              })}
            />
          </div>
          <div>
            <Text>Breakout vs pullback</Text>
            <Table
              columns={["Setup", "Trades", "Net P&L"]}
              align={["start", "end", "end"]}
              rows={(
                [
                  ["Breakout (Setup A)", "A"],
                  ["Pullback to the day's average (Setup B)", "B"],
                  ["Before current rules", "none"],
                ] as const
              ).map(([label, setup]) => {
                const rows = TRADES.filter((t) => t.setup === setup);
                const total = sumPnl(rows);
                return [
                  label,
                  String(rows.length),
                  { text: signedRupees(total), tone: pnlTone(total) },
                ];
              })}
            />
          </div>
        </Grid>
      </Section>

      <Section
        heading="Old readiness bar (replaced 5 Dec 2026)"
        id="readiness"
        caption="The bar we set before trading real money, reviewed at the end of December for a 1 Jan 2027 start: 60 filled trades across Phase 2 and Phase 3, losses stayed inside their stops, a net profit after costs, and still a profit after taking out the single best day. The checklist is recorded status as of 4 Dec 2026 close; these items cannot be ticked on the page."
      >
        <Callout tone="warning" lead="Not ready for real money yet">
          {`We have ${COMBINED_FILLS} of the 60 combined fills (28 Phase 2 + 18 Phase 3). Combined net is ${signedRupees(COMBINED_NET)} after costs, but without the best day (23 Nov, +\u20B93,486.96) it would be ${signedRupees(COMBINED_NET_EX_BEST)}. A go or no-go for real trading on 1 Jan 2027 comes at the end of December.`}
        </Callout>
        <UsageBar
          total={60}
          topLeftLabel="Filled paper trades toward the 60-trade minimum (Phase 2 + Phase 3)"
          topRightLabel={`${COMBINED_FILLS} of 60`}
          segments={[
            { id: "p2", value: N_FILLS, color: "blue" },
            { id: "p3", value: P3_TRADES.length, color: "green" },
          ]}
        />
        <Text>{"The count is Phase 2 and Phase 3 together, because both use the same \u20B91,000 risk per trade. Blue is Phase 2 (28, frozen); green is Phase 3 (18 so far)."}</Text>
        <Checklist
          items={[
            {
              text: "60 filled paper trades across Phase 2 and Phase 3",
              done: false,
              meta: `${COMBINED_FILLS} of 60 so far (28 Phase 2 + ${P3_TRADES.length} Phase 3)`,
            },
            {
              text: "Losses stayed inside their planned stops",
              done: true,
              meta: "All 46 trades lost no more than planned. One (Adani Enterprises, 30 Nov) hit its hard stop exactly, \u2212\u20B9474.96 after charges. The 4 Nov Power Grid trade was placed before the \u20B91,000 risk cap started on 5 Nov; its actual loss was \u20B9728.70, still under that cap.",
            },
            {
              text: "Combined net is still profitable after costs, even without the single best day",
              done: false,
              meta: `Combined net is ${signedRupees(COMBINED_NET)} after costs, but without 23 Nov (\u20B93,486.96) it is ${signedRupees(COMBINED_NET_EX_BEST)}`,
            },
          ]}
        />
      </Section>

      <Section heading="Rules in force" id="rules">
        <Properties
          items={[
            {
              label: "Fixed test from 7 Dec",
              value:
                "Only Setup A shorts are traded; Setup A buys and every Setup B signal are logged, not traded. The setup rules listed below stay as written. No rule changes during the test. Real-money bar: 100 Setup A short trades, average +0.10R or better after 5 bps, still positive without the best 2 days, drawdown 8R or less.",
            },
            {
              label: "Hours",
              value:
                "Intraday only. Everything is closed by 3:15 PM IST.",
            },
            {
              label: "How many",
              value:
                "From Mon 30 Nov (Phase 3): at most 4 trades a day, no more than 3 open at once, one trade per stock per day, and stop for the day when the loss, counting trades still open, reaches \u20B92,000 (checked every minute; open trades are closed when it is hit). A new trade is made smaller, or skipped, if the money in open trades plus the new one would pass the paper equity, so there is no borrowed money. Through 27 Nov the cap was 2 trades a day.",
            },
            {
              label: "RBI and Budget days",
              value:
                "From Mon 7 Dec: no new trade from the announcement time until 15 minutes after it. A setup that fires inside that window is checked again afterwards. Open trades are not touched. Next listed: RBI decision, Fri 5 Feb 2027, 10:00 AM IST.",
            },
            {
              label: "Banned stocks",
              value:
                "A stock in the F&O ban list can still be traded for cash intraday; the ban no longer blocks a trade.",
            },
            {
              label: "Size",
              value:
                "Risk at most \u20B91,000 on each trade. From 30 Nov, no single position bigger than \u20B91,00,000 (it was \u20B950,000 in Phase 2). Phase 3 starts at \u20B93,00,000.",
            },
            {
              label: "Which stocks",
              value:
                "Only names that were at least twice as busy as usual in the first 30 minutes (9:16\u20139:45 AM). From 9 Nov, scan all Nifty 50 names, not just the morning list. Skip a stock filled the previous session unless it is at least 5 times as busy as usual.",
            },
            {
              label: "When to enter",
              value:
                "Setup A: a breakout from the 9:15\u20139:45 AM range, between 9:50 and 11:30. Setup B: a pullback to the day's average price, between 10:00 and 12:30. Only trade in the same direction Nifty is leaning versus its own day average.",
            },
            {
              label: "When to exit",
              value:
                "Aim for a gain twice the amount we are willing to lose. Get out if a 5-minute candle closes back across the day's average price, at 1:30 PM if the trade is not in profit, or at 3:15 PM at the latest.",
            },
            {
              label: "Costs and prices",
              value:
                "Full statutory charges, including \u20B920 brokerage on each side. Prices come from real Yahoo 1-minute prints. Missing prices are reported as missing, never invented.",
            },
          ]}
        />
      </Section>

      <Section
        heading="Latest lessons"
        id="lessons"
        caption="The most recent notes from the research log, written in plain language."
      >
        <Rows
          rows={[
            {
              lead: "4 Dec",
              title: "Phase 3 day 5 (RBI day): the rate-hike whipsaw; four trades, no winners",
              detail: "RBI raised the repo rate by 0.50% to 6.00% at 10:00, the bigger of the two expected sizes. Nifty dropped about 150 points in five minutes (25,633 to 25,481), was back at 25,696 by 10:15, and ended the day slightly higher at 25,742. Only five names were at least twice as busy as usual early on (HUL 5.4 times, HCL Tech 3.0, Kaynes 2.9, Tech Mahindra 2.3, Dr. Reddy's 2.1). Dr. Reddy's (breakout short) filled on the 10:00 candle itself and went nowhere, closed at 1:35 PM, \u2212\u20B910.67. HCL Tech and Tech Mahindra (pullback buys at 10:10, right after the whipsaw) were closed when they fell back under the day's average price, \u2212\u20B9271.60 and \u2212\u20B9395.61. HUL (breakout buy, 11:20) was not in profit at 1:30 PM and was closed, \u2212\u20B9263.67. Kaynes fell 6.6% but never gave a signal, because its first half hour was already 5.4% wide. Every morning suspect except Dr. Reddy's was too quiet (SBI, Bajaj Finance, Max Healthcare, Apollo Hospitals, Infosys, Grasim, BSE, BPCL). Setup B is now 18 trades, +\u20B939.66. Lesson: signals in the first 15 minutes after a big scheduled announcement were noise. Day: \u2212\u20B9941.55 after charges; Phase 3 account \u20B92,97,005.48.",
            },
            {
              lead: "3 Dec",
              title: "Phase 3 day 4: a quiet, sideways day; three trades, all closed by the average-price exit, no winners",
              detail: "Only four names were at least twice as busy as usual early on (Cipla 4.3 times, Aditya Birla Capital 3.3 but skipped because we traded it Wednesday, BEL 2.3, Trent 2.1). None of the morning suspects were busy enough (BPCL, HPCL, TCS, IndiGo, Reliance, BSE, HCL Tech, Infosys). Nifty opened higher at 25,780, fell below its first-half-hour low by about 9:50, then moved sideways and ended near Wednesday's level at 25,614. Trent (breakout short, 10:05) never moved more than \u20B96 our way and was closed at 11:05 when it climbed back over the day's average price, \u2212\u20B9753.47. BEL (breakout buy, 11:25) was allowed only because Nifty poked above its average for one candle; it reversed at once and was closed at 11:30, \u2212\u20B9328.24. Cipla (pullback short, 11:10) came within \u20B91.12 of its target at 11:47, then drifted back and was closed at 1:10 PM, \u2212\u20B9130.83. No limits were hit. Setup B is now 16 trades, +\u20B9706.87. Lesson: on a quiet day with few busy names and Nifty hugging its average, signals are close to coin flips and charges tip them into losses. Day: \u2212\u20B91,212.54 after charges; Phase 3 account \u20B92,97,947.03.",
            },
            {
              lead: "2 Dec",
              title: "Phase 3 day 3: on a falling day, both pullback shorts hit their targets and both breakout shorts lost",
              detail: "Only five names were at least twice as busy as usual early on (Aditya Birla Capital 5.2 times, APL Apollo 3.6, BPCL 3.0, Welspun Corp 2.7, Paytm 2.1). Nifty opened weak, broke below its first-half-hour low by 10:04 and ended about 1.1% lower at 25,598, so only shorts were allowed. Welspun Corp (pullback short, 10:45) hit its target at 11:09, +\u20B9992.96; Aditya Birla Capital (pullback short, 10:10) hit its target at 12:04, +\u20B9714.31. Paytm (breakout short, 10:10) bounced back over the day's average price by 10:30, \u2212\u20B9674.19; APL Apollo (breakout short, 10:50, after it had already fallen a long way) bounced back over the average at 12:15, \u2212\u20B9912.76. The 4-trade cap blocked one signal for the first time this month: BPCL short at 11:25 would have made about +\u20B9318. Setup B is now 15 trades, +\u20B9837.70, positive for the first time. Morning suspects: APL Apollo passed and lost; BPCL passed but was blocked; Tata Steel, ONGC and Hero MotoCorp were not busy enough. Day: +\u20B9120.32 after charges; Phase 3 account \u20B92,99,159.57.",
            },
            {
              lead: "1 Dec",
              title: "Phase 3 day 2: three early breakout shorts were ahead by noon, then Nifty bounced and gave most of it back",
              detail: "Sixteen names were at least twice as busy as usual early on (Dr Reddy's 9.6 times, Tata Chemicals 6.8, Power Grid 6.25, Tech Mahindra 4.7, Adani Green 3.7 and more). Nifty opened lower, slid to about 25,895 by 11:40, then climbed back to 25,990 by 3:15. All three open slots went to breakout shorts at 9:55; together they were about +\u20B9704 ahead at 11:40. Sun Pharma closed at 2:55 when a candle crossed back over the day's average price, +\u20B9162.79; Adani Green crossed back at 12:40, \u2212\u20B9184.84; Power Grid was closed by the 1:30 time stop, \u2212\u20B9228.91. Nine later signals were skipped because three trades were already open, and all nine would have lost (about \u2212\u20B93,083 together, Tata Motors PV alone \u2212\u20B91,070.46). No pullback trades today, so Setup B stays at 13 trades, \u2212\u20B9869.57. Morning suspects: Dr Reddy's passed but never triggered; Tata Chemicals and Lupin passed but only gave skipped signals; Tata Steel, Bajaj Auto, TCS and APL Apollo were not busy enough. Day: \u2212\u20B9250.96 after charges; Phase 3 account \u20B92,99,039.25.",
            },
            {
              lead: "30 Nov",
              title: "Phase 3 day 1: four early shorts, then Nifty rallied all day; the breakout short held to the close was the only winner",
              detail: "Eight names were at least twice as busy as usual early on (KEC International 30 times, ITC Hotels 19.9 on a block deal, BEML 4.7, Lupin 3.3, Adani Enterprises 2.65, BPCL 2.45, IndiGo 2.2, SBI Life 2.1). Nifty opened higher, slipped below its day average until about 10:15, then climbed all day. All four trade slots went to shorts by 10:15: KEC (breakout, 10:05) held to 3:15 for +\u20B9253.97; BPCL (breakout, 9:55) closed by the 1:30 time stop, \u2212\u20B9181.26; IndiGo (pullback, 10:05) cut 10 minutes later at the average-price exit, \u2212\u20B9307.54; Adani Enterprises (pullback, 10:15) hit its stop, \u2212\u20B9474.96. Later buy signals were skipped by the 4-trade cap: Lupin would have made +\u20B9696.77, but BEML (\u2212\u20B9498.69), ITC Hotels (\u2212\u20B9550.74) and SBI Life (\u2212\u20B9130.22) would have lost, \u2212\u20B9482.88 together. Pullback trades (Setup B) are now 13 trades and \u2212\u20B9869.57; they get dropped if still negative after 20. Morning suspects TCS, HCL Tech, Shriram Finance, BEL, HAL and Titan were not busy enough; Lupin passed but was capped. Day: \u2212\u20B9709.79 after charges; Phase 3 account \u20B92,99,290.21.",
            },
            {
              lead: "27 Nov",
              title: "A green day: the breakout short held to the close, the quick pullback buy was cut early",
              detail: "Four Nifty 50 names were at least twice as busy as usual early on (Adani Ports 11.5 times, Shriram Finance 4.7, Adani Enterprises 3.85, Titan 3.7); outside the index Zydus Life (5.3), Prestige (3.0) and BSE (2.3) passed. Adani Ports (short, 9:55, not on the morning list) was held to the 3:15 PM close for +\u20B9525.44. BSE (buy, 10:10) was closed five minutes later when a candle closed back under the day's average price: \u2212\u20B991.20 before charges, \u2212\u20B9155.60 after. Morning suspects HCL Tech (1.3 times), TCS (1.4), Asian Paints (0.8) and MCX (1.2) were filtered out; Zydus Life passed but never triggered. Three later shorts were skipped by the 2-trade cap. Preview of Monday's 4-trade rule: Shriram Finance would have been taken and hit its stop (\u2212\u20B9723.25), turning today into about \u2212\u20B9353. Day: +\u20B9369.84 after charges; account \u20B91,01,995.34.",
            },
            {
              lead: "26 Nov",
              title: "Two small losing buys; the busiest names were busy because of block deals, not a trend",
              detail: "Only two Nifty 50 names were at least twice as busy as usual early on (Wipro 3.75 times, HDFC Bank 2.6). Outside the index, Schaeffler India (24.8 times, parent's block sale) and LG Electronics India (21.0 times, promoter block sale) were the busiest. HDFC Bank (breakout buy, 10:20) peaked at \u20B9871.60, well short of its \u20B9886.05 target, and was closed by the 1:30 PM time stop at 1:55 for \u2212\u20B9113.10 (charges \u20B964.65 were more than half of it). Schaeffler (pullback buy, 10:25) was closed 10 minutes later when it fell back under the day's average price, \u2212\u20B9350.44. Wipro's 11:05 buy hit the 2-trade cap and would have lost about \u20B9470, so the cap helped. Morning suspects Tata Steel (1.65 times), APL Apollo (1.6), HUL (1.9), HDFC Life (1.1) and Lupin (1.5) were filtered out. Two days running, the busiest names lost, so very high volume from a block deal is not a signal by itself. Win rate 8 of 26 (31%). Day: \u2212\u20B9463.54 after charges; account \u20B91,01,625.50.",
            },
            {
              lead: "25 Nov",
              title: "Two early breakout buys, both closed by the average-price exit when Nifty turned down around midday",
              detail: "Nine Nifty 50 names were at least twice as busy as usual early on (Adani Ports 11.6 times, Bajaj Finserv 4.6, Tata Consumer 4.2, HDFC Life 3.4, Adani Enterprises 3.1, Cipla 2.8, Infosys 2.4, Reliance 2.4, ITC 2.0), plus APL Apollo Tubes (13.1, radar list). Cipla (buy, 9:55) peaked at \u20B91,447.00 at 11:15, just \u20B91.70 short of its \u20B91,448.70 target, then was closed at 12:55 on the average-price exit for +\u20B9134.54. Tata Consumer (buy, 9:55) was closed at 12:45 the same way for \u2212\u20B9236.85. Eight more signals hit the 2-trade cap; together they would have lost about \u20B91,071, led by APL Apollo Tubes (stopped out, \u2212\u20B91,033) even though it was the busiest name, so very high early volume alone is not an edge. Morning suspects TCS (1.9 times), Tata Steel (1.85), Hindalco (0.9) and Axis Bank (1.0) were filtered out; Adani Enterprises passed but its short was capped. Win rate 8 of 24 (33%). Day: \u2212\u20B9102.31 after charges; account \u20B91,02,089.04.",
            },
            {
              lead: "23 Nov",
              title: "Best day so far: two shorts, both reached their targets",
              detail: "Tata Steel (7.1 times its usual early volume, after the board approved selling its tubes business) was shorted at 9:55 and reached its target at 12:39 for +\u20B91,666.82 after charges. APL Apollo Tubes (37.8 times, outside the Nifty 50 and on the radar list) was shorted at 10:00 and reached its target at 1:34 PM for +\u20B91,820.14. Nifty was leaning down at both entries. Seven Nifty 50 names were busy enough (Tata Steel, Shriram Finance 3.2, Apollo Hospitals 3.0, Axis Bank 2.5, Adani Enterprises 2.45, TechM 2.4, Maruti 2.2); Indusind Bank (2.3, a morning suspect) also passed. Shriram Finance, Indusind Bank, Adani Enterprises and Axis Bank also gave short signals but the 2-trade cap was used. Infosys (1.5 times) was filtered out. Both winners were news-driven names far busier than usual, as with Alkem on 13 Nov. Win rate is now 7 of 22 (32%); a 2-to-1 target needs about 33% to break even. Day: +\u20B93,486.96 after charges; account \u20B91,02,191.35.",
            },
            {
              lead: "20 Nov",
              title: "Two Nifty 50 buys, both closed by the average-price exit for small losses; 7 more signals hit the 2-trade cap",
              detail: "Nine Nifty 50 names were at least twice as busy as usual early on (Tata Steel 5.1 times, UltraTech 3.3, Bajaj Auto 2.9, TechM 2.8, Maruti 2.5, Apollo 2.4, Infosys 2.1, HCL Tech 2.1, Wipro 2.05). Apollo Hospitals (buy, 9:55) was closed at 10:55 when a candle crossed back under the day's average price: \u2212\u20B9155 before charges, \u2212\u20B9218.29 after, and it rallied later. HCL Tech (buy, 10:10) was closed at 11:05: \u2212\u20B932.40 before charges, \u2212\u20B996.89 after, so charges were two thirds of that loss. Paytm, TechM, Infosys and Wipro also signalled but the cap was used. Morning suspects: Eicher (0.7 times) and M&M (0.7) were filtered out, Voltas just missed (1.99 times). With 20 fills reached, 10 of 15 losers ended on this average-price exit, so the 2-candle version of that exit is the next test. Day: \u2212\u20B9315.18 after charges; account \u20B998,704.39.",
            },
            {
              lead: "19 Nov",
              title: "The Nifty 50 scan produced both trades for the first time; one big hold-to-close win, one small average-price loss",
              detail: "Four Nifty 50 names were at least twice as busy as usual early on: Eternal 2.5 times, SBI 2.3, Hindustan Unilever 2.05 and Maruti 2.0. Maruti (buy, 9:55) was held to the 3:15 PM close for +\u20B9505.21. Hindustan Unilever (buy, 10:30) was closed at 11:00 when a candle crossed back under the day's average price: only \u2212\u20B919.20 before charges, \u2212\u20B983.63 after, so charges of \u20B964 were most of the loss. An Eternal signal at 12:35 and a later Hindustan Unilever one were skipped because the 2-trade cap was used. Morning suspects Titan (1.2 times), Hindalco (1.8), Cipla (1.8), Coal India (0.7) and IIFL (1.15) were filtered out; SBI passed but never triggered; Polycab (4.2 times) was skipped because it was filled the day before and needed 5 times. Day: +\u20B9421.58 after charges; account \u20B999,019.57.",
            },
            {
              lead: "18 Nov",
              title: "Nothing in the Nifty 50 was busy enough; both trades came from outside the index and the day ended slightly up",
              detail: "No Nifty 50 name reached twice its usual early volume (closest: Bajaj Finserv and Axis Bank at 1.3 times). Polycab (3.4 times, on the radar list) gave a short at 10:15 that reached its target at 11:19 for +\u20B9297.62. IIFL (12.4 times, a morning suspect after the Fairfax block sale) gave a short at 11:15 that was closed at 11:40 when a candle crossed back over the day's average price (\u2212\u20B9149.92). Of the other morning suspects, HCL Tech, Coal India, Adani Enterprises and Ashok Leyland were filtered out. Day: +\u20B9147.70 after charges; account \u20B998,597.99."
            },
            {
              lead: "17 Nov",
              title: "A no-trade day: nothing in the Nifty 50 was busy enough early",
              detail: "No Nifty 50 name reached twice its usual early volume (closest: Tata Motors PV at 1.7 times, but it was filled the day before so it needed 5 times). Only Max Healthcare, outside the index and a morning suspect, passed (2.4 times) but never broke its opening range or pulled back to the day's average price. The other morning suspects were filtered out. After a \u22121.9% US night, the filter correctly stood aside. Day: \u20B90; account unchanged at \u20B998,450.29.",
            },
            {
              lead: "16 Nov",
              title: "Two busy names, both morning suspects, and both trades lost a little",
              detail: "Only Tata Motors PV (9.7 times its usual early volume) and Eicher Motors (9.5 times) passed among the Nifty 50. The Tata Motors PV buy at 10:20 was cut 5 minutes later when it crossed back under the day's average price (\u2212\u20B9205). Nifty's lean flipped from up to down between that signal and the next, so the buy was against the later trend. The Eicher short at 10:25 went nowhere and was closed by the 1:30 PM time stop (\u2212\u20B968). Natco Pharma and ABB also gave short signals at 10:25 but the 2-trade cap was used. Day: \u2212\u20B9273.32.",
            },
            {
              lead: "13 Nov",
              title: "No Nifty 50 name was busy enough; the one trade came from Alkem and it won by being held to the close",
              detail: "Nothing in the Nifty 50 reached twice its usual early volume (closest: HAL and Eicher Motors at about 1.9 times). Alkem, outside the index and not on the morning list, was 7.3 times as busy; a short at 11:40 was held to 3:15 PM for a net gain of \u20B9534.81. Of the five morning news names, three were filtered out, and Oil India and Page Industries were busy but never triggered. A trade that was not cut early by the average-price exit was the winner.",
            },
            {
              lead: "12 Nov",
              title: "Every morning suspect was filtered out, and both trades were cut by the average-price exit",
              detail: "Only 3 Nifty 50 names were busy enough early on (HDFC Life, Bajaj Finserv, Grasim), plus Tata Power and BPCL outside the index; none of the five morning news names qualified. Bajaj Finserv (\u2212\u20B9280) and Grasim (\u2212\u20B9109) were both buys entered 10:00\u201310:15 and exited at 11:15 when a candle closed back under the day's average price. All 5 losing trades since 9 Nov ended this way, so watch whether that exit is too tight; charges of about \u20B964 a trade are a big share of small losses.",
            },
            {
              lead: "11 Nov",
              title: "The only winner was a results-day name, and the early-exit rule helped",
              detail:
                "Tata Power, busy enough on results day, reached its target for a gain of \u20B9376. SBI Life was taken out when it crossed back over its day average, which saved about \u20B9140 versus waiting for the stop. Both were the earliest signals; seven later buy signals were skipped because the 2-trade daily cap was already used. Keep watching whether that cap hides better later trades.",
            },
          ]}
        />
      </Section>

      <Section
        heading="Phase 1, now closed"
        id="phase1"
        caption={"A smaller practice book, 30 Oct to 3 Nov 2026, kept for the record. Phase 2 started fresh at \u20B91,00,000 on 4 Nov."}
      >
        <Metrics
          metrics={[
            {
              value: rupees(10000, false),
              label: "Starting amount",
            },
            {
              value: rupees(9854.75),
              label: "Ended at",
              detail: "Net \u2212\u20B9145.25 after charges",
              tone: "danger",
            },
            {
              value: "1 of 3",
              label: "Win rate",
              detail: "3 filled trades; Reliance did not fill",
            },
          ]}
        />
        <Table
          columns={[
            "Date",
            "Stock",
            "Buy or short",
            "Shares",
            "Entry",
            "Exit",
            "How it ended",
            "Net P&L",
          ]}
          align={[
            "start",
            "start",
            "start",
            "end",
            "end",
            "end",
            "start",
            "end",
          ]}
          rows={[
            [
              "2 Nov",
              "IOC",
              "Buy",
              "37",
              rupees(133.06),
              rupees(134.75),
              "3:15 square-off",
              { text: signedRupees(22.53), tone: "success" },
            ],
            [
              "3 Nov",
              "ONGC",
              "Buy",
              "21",
              rupees(232.13),
              rupees(231.23),
              "3:15 square-off",
              { text: signedRupees(-58.9), tone: "danger" },
            ],
            [
              "3 Nov",
              "Tata Steel",
              "Buy",
              "28",
              rupees(178.51),
              rupees(176.05),
              "3:15 square-off",
              { text: signedRupees(-108.88), tone: "danger" },
            ],
          ]}
        />
      </Section>

      <Floating edge="bottom" align="end">
        <BackToTop />
      </Floating>
    </Page>
  );
}
