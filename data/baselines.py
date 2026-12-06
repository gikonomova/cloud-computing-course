"""Reference results for the five projects, computed from the snapshot in data/raw/.

Run:  python data/baselines.py
Standard library only. These are the numbers teams should be able to reproduce
before using Azure (sanity checks + naive baselines that any model must beat).
"""
import csv, statistics as st
from collections import defaultdict
from pathlib import Path

RAW = Path(__file__).parent / "raw"

def load(name, **flt):
    out = {}
    for r in csv.DictReader(open(RAW / f"{name}.csv", encoding="utf-8")):
        if r["OBS_VALUE"] and all(r.get(k) == v for k, v in flt.items()):
            out[r["TIME_PERIOD"]] = float(r["OBS_VALUE"])
    return dict(sorted(out.items()))

def mae(pairs):
    return st.mean(abs(a - b) for a, b in pairs)

def mean_months(s, prefix, months=None):
    v = [x for k, x in s.items() if k.startswith(prefix) and (months is None or int(k[5:7]) in months)]
    return round(st.mean(v), 2) if v else None

def naive_mae(s, start, h):
    """MAE of the 'last known value' forecast h steps ahead, for targets from `start` on."""
    keys = list(s)
    return round(mae([(s[keys[i]], s[keys[i - h]]) for i in range(len(keys)) if keys[i] >= start]), 2)

def p1():
    print("\n== Project 1: euro changeover and prices (annual rate, %) ==")
    m = range(1, 11)
    for cat, label in [("TOTAL", "All items"), ("FOOD", "Food incl. alcohol & tobacco"), ("CP111", "Restaurants, cafés"), ("SERV", "Services"), ("GD", "Goods")]:
        row = []
        for g in ("BG", "HR", "RO", "EA"):
            s = load("p1_hicp_bg_hr_ro_ea", geo=g, unit="RCH_A", coicop18=cat)
            row.append(f"{g} 2025 {mean_months(s, '2025', m)} → 2026 {mean_months(s, '2026', m)}")
        print(f"{label:30s} | " + " | ".join(row))
    hr = load("p1_hicp_bg_hr_ro_ea", geo="HR", unit="RCH_A", coicop18="CP111")
    print(f"Croatia restaurants (euro from Jan 2023): 2022 avg {mean_months(hr, '2022')}, 2023 avg {mean_months(hr, '2023')}, 2024 avg {mean_months(hr, '2024')}")
    print("(2026 = Jan–Oct average; 2025 = same months)")

def p2():
    print("\n== Project 2: unemployment rate, SA, % of labour force ==")
    for g in ("BG", "EU27_2020"):
        s = load("p2_unemployment_bg_eu", geo=g, age="TOTAL", sex="T")
        k = list(s)[-1]
        print(f"{g}: latest {k} = {s[k]}; 2020 peak {max(v for kk, v in s.items() if kk.startswith('2020'))}; "
              f"naive MAE from 2025-01: h=1 {naive_mae(s, '2025-01', 1)}, h=3 {naive_mae(s, '2025-01', 3)}")
    y = load("p2_unemployment_bg_eu", geo="BG", age="Y_LT25", sex="T")
    if y:
        k = list(y)[-1]; print(f"BG youth (<25) latest {k} = {y[k]}")

def p3():
    print("\n== Project 3: nights spent in hotels, Bulgaria ==")
    for res, label in [("FOR", "Foreign"), ("DOM", "Domestic"), ("TOTAL", "Total")]:
        s = load("p3_tourism_nights_bg", c_resid=res)
        y25 = sum(v for k, v in s.items() if k.startswith("2025") and int(k[5:]) <= 9)
        y26 = sum(v for k, v in s.items() if k.startswith("2026") and int(k[5:]) <= 9)
        peak = max((v, k) for k, v in s.items() if k.startswith("2025"))[1]
        keys = [k for k in s if k >= "2025-01"]
        sn = [(s[k], s.get(f"{int(k[:4]) - 1}{k[4:]}")) for k in keys]
        mape = st.mean(abs(a - b) / a for a, b in sn if b) * 100
        print(f"{label:8s}: Jan–Sep 2025 {y25:,.0f} → Jan–Sep 2026 {y26:,.0f} ({(y26 / y25 - 1) * 100:+.1f}%); "
              f"2025 peak month {peak}; seasonal-naive MAPE from 2025-01: {mape:.1f}%")

def p4():
    print("\n== Project 4: GDP growth (y/y, %) and Economic Sentiment Indicator ==")
    g = load("p4_gdp_growth_bg")
    esi = load("p4_sentiment_bg", indic="BS-ESI-I")
    q = defaultdict(list)
    for k, v in esi.items():
        q[f"{k[:4]}-Q{(int(k[5:]) - 1) // 3 + 1}"].append(v)
    pairs = [(st.mean(q[k]), g[k]) for k in g if k in q and len(q[k]) == 3 and "2010" <= k[:4] and k[:4] not in ("2020", "2021")]
    x, y = zip(*pairs)
    b = st.covariance(x, y) / st.variance(x); a = st.mean(y) - b * st.mean(x)
    r = st.correlation(x, y)
    k = list(g)[-1]
    print(f"Latest GDP {k} = {g[k]}; latest ESI {list(esi)[-1]} = {list(esi.values())[-1]}")
    print(f"OLS 2010–2026 excl. 2020–21 (n={len(pairs)}): GDP = {a:.2f} + {b:.3f}·ESI; r = {r:.2f}, R² = {r * r:.2f}")
    gk = list(g); print(f"Naive (last quarter) MAE from 2023-Q1: {round(mae([(g[gk[i]], g[gk[i - 1]]) for i in range(len(gk)) if gk[i] >= '2023-Q1']), 2)}")

def p5():
    print("\n== Project 5: ECB key rates and euro-area inflation ==")
    mrr = load("p5_ecb_main_refinancing_rate"); dfr = load("p5_ecb_deposit_facility_rate")
    since = [k for k in dfr if k >= "2022-01-01"]
    print(f"Deposit facility rate changes since 2022: {len(since)}; latest {since[-1]} = {dfr[since[-1]]}%; MRR latest {list(mrr)[-1]} = {list(mrr.values())[-1]}%")
    print("Deposit rate decisions since 2022:", ", ".join(f"{k[:10]} {dfr[k]}" for k in since))
    for cat in ("TOTAL", "TOT_X_NRG_FOOD"):
        s = load("p5_hicp_ea", coicop18=cat); k = list(s)[-1]
        print(f"EA HICP {cat}: latest {k} = {s[k]}")

if __name__ == "__main__":
    for f in (p1, p2, p3, p4, p5):
        f()
