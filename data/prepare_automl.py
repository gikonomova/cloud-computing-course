"""Build the Azure ML (AutoML) inputs for projects 1–4 from data/raw/.

Run:  python data/prepare_automl.py
For each project writes projects/<p>/automl/{train,test}/data.csv + MLTable.
The job definitions are projects/<p>/automl/job.yml. Submit with:
  az ml job create -f projects/<p>/automl/job.yml -g <resource-group> -w <workspace>
Standard library only.
"""
import csv, statistics as st
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
MLTABLE = 'paths:\n  - file: ./data.csv\ntransformations:\n  - read_delimited:\n      delimiter: ","\n      encoding: utf8\n      header: all_files_same_headers\n'

def series(name, **flt):
    out = {}
    for r in csv.DictReader(open(RAW / f"{name}.csv", encoding="utf-8")):
        if r["OBS_VALUE"] and all(r.get(k) == v for k, v in flt.items()):
            out[r["TIME_PERIOD"]] = float(r["OBS_VALUE"])
    return dict(sorted(out.items()))

def write(project, header, train, test):
    for part, rows in (("train", train), ("test", test)):
        d = ROOT / "projects" / project / "automl" / part
        d.mkdir(parents=True, exist_ok=True)
        with open(d / "data.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh); w.writerow(header); w.writerows(rows)
        (d / "MLTable").write_text(MLTABLE)
    print(f"{project}: train {len(train)} rows, test {len(test)} rows")

def monthly(s, start, split, end="9999"):
    rows = [(k + "-01", v) for k, v in s.items() if start <= k <= end]
    return [r for r in rows if r[0][:7] < split], [r for r in rows if r[0][:7] >= split]

def main():
    # P1: Bulgarian restaurant & café prices (index 2025=100) — train up to the euro changeover, test = 2026
    s = series("p1_hicp_bg_hr_ro_ea", geo="BG", unit="I25", coicop18="CP111")
    write("p1_euro_prices", ["month", "price_index"], *monthly(s, "2010-01", "2026-01", "2026-10"))
    # P2: Bulgarian unemployment rate, seasonally adjusted
    s = series("p2_unemployment_bg_eu", geo="BG", age="TOTAL", sex="T")
    write("p2_unemployment", ["month", "unemployment_rate"], *monthly(s, "2005-01", "2025-01"))
    # P3: hotel nights in Bulgaria, all residents
    s = series("p3_tourism_nights_bg", c_resid="TOTAL")
    write("p3_tourism", ["month", "nights"], *monthly(s, "2010-01", "2025-01"))
    # P4: quarterly GDP growth from quarterly averages of six sentiment indicators (regression)
    g = series("p4_gdp_growth_bg")
    ind = ["BS-ESI-I", "BS-ICI-BAL", "BS-SCI-BAL", "BS-CSMCI-BAL", "BS-RCI-BAL", "BS-CCI-BAL"]
    q = defaultdict(lambda: defaultdict(list))
    for i in ind:
        for k, v in series("p4_sentiment_bg", indic=i).items():
            q[f"{k[:4]}-Q{(int(k[5:]) - 1) // 3 + 1}"][i].append(v)
    rows = []
    for k, y in g.items():
        if k < "2010" or k[:4] in ("2020", "2021"):   # pandemic quarters excluded: a structural break
            continue
        if all(len(q[k][i]) == 3 for i in ind):
            rows.append([k] + [round(st.mean(q[k][i]), 2) for i in ind] + [y])
    header = ["esi", "industry", "services", "consumers", "retail", "construction", "gdp_growth"]
    # the quarter label is not a feature; row order is kept (test rows = 2023-Q1 onward, see quarters.csv)
    write("p4_gdp_nowcast", header, [r[1:] for r in rows if r[0] < "2023"], [r[1:] for r in rows if r[0] >= "2023"])
    with open(ROOT / "projects" / "p4_gdp_nowcast" / "automl" / "quarters.csv", "w", encoding="utf-8") as fh:
        fh.write("quarter,set\n" + "".join(f"{r[0]},{'test' if r[0] >= '2023' else 'train'}\n" for r in rows))

if __name__ == "__main__":
    main()
