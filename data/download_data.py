"""Download every dataset used by the five group projects from official APIs.

Run:  python data/download_data.py
Needs only the Python standard library (3.9+). Writes data/raw/<name>.csv and
prints a one-line summary per file. Re-running fetches the latest release, so
numbers may differ from the snapshot committed in data/raw/ (see SOURCES.md).
"""
import csv, io, ssl, sys, urllib.request
from pathlib import Path

EUROSTAT = "https://ec.europa.eu/eurostat/api/dissemination/sdmx/3.0/data/dataflow/ESTAT/{ds}/1.0/*?{q}&format=csvdata&formatVersion=2.0&compress=false"
ECB = "https://data-api.ecb.europa.eu/service/data/FM/{key}?format=csvdata"

def f(**dims):  # Eurostat filter: f(geo="BG,HR") -> c[geo]=BG,HR
    return "&".join(f"c%5B{k}%5D={v}" for k, v in dims.items())

HICP_CATS = "TOTAL,FOOD,CP01,CP011,CP02,CP04,CP045,CP07,CP09,CP11,CP111,CP112,SERV,GD,NRG,TOT_X_NRG_FOOD"

DATASETS = {
    # Project 1 — euro changeover and prices
    "p1_hicp_bg_hr_ro_ea": EUROSTAT.format(ds="prc_hicp_minr", q=f(geo="BG,HR,RO,EA", unit="I25,RCH_A", coicop18=HICP_CATS)),
    # Project 2 — unemployment
    "p2_unemployment_bg_eu": EUROSTAT.format(ds="une_rt_m", q=f(geo="BG,EU27_2020", s_adj="SA", age="TOTAL,Y_LT25", sex="T,M,F", unit="PC_ACT")),
    # Project 3 — tourism (hotels, nights spent)
    "p3_tourism_nights_bg": EUROSTAT.format(ds="tour_occ_nim", q=f(geo="BG", unit="NR", nace_r2="I551")),
    # Project 4 — GDP nowcasting from sentiment
    "p4_gdp_growth_bg": EUROSTAT.format(ds="namq_10_gdp", q=f(geo="BG", unit="CLV_PCH_SM", s_adj="SCA", na_item="B1GQ")),
    "p4_sentiment_bg": EUROSTAT.format(ds="ei_bssi_m_r2", q=f(geo="BG", s_adj="SA")),
    # Project 5 — ECB rates and euro-area inflation
    "p5_ecb_main_refinancing_rate": ECB.format(key="B.U2.EUR.4F.KR.MRR_FR.LEV"),
    "p5_ecb_deposit_facility_rate": ECB.format(key="B.U2.EUR.4F.KR.DFR.LEV"),
    "p5_hicp_ea": EUROSTAT.format(ds="prc_hicp_minr", q=f(geo="EA", unit="RCH_A", coicop18="TOTAL,TOT_X_NRG_FOOD,SERV,NRG,FOOD")),
}

def context():
    try:
        import certifi  # optional; fixes "certificate verify failed" on some macOS Pythons
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()

def get(url, ctx):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (course data download)"})
    return urllib.request.urlopen(req, context=ctx, timeout=120).read().decode("utf-8", "replace")

def ecb_decisions(out, ctx, years=range(2022, 2027)):
    """Project 5: text of every ECB 'Monetary policy decisions' press release.
    Source: ECB, ecb.europa.eu — reproduced accurately with the ECB cited as source (ECB copyright terms)."""
    import re, html
    rows = []
    for y in years:
        idx = get(f"https://www.ecb.europa.eu/press/govcdec/mopo/{y}/html/index_include.en.html", ctx)
        for path in sorted(set(re.findall(r'href="(/press/pr/date/\d{4}/html/ecb\.mp(\d{6})~[0-9a-f]+\.en\.html)"', idx))):
            url, d = "https://www.ecb.europa.eu" + path[0], path[1]
            page = get(url, ctx)
            main = re.search(r"<main.*?</main>", page, re.S).group(0)
            text = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", main))).strip()
            rows.append({"announcement_date": f"20{d[:2]}-{d[2:4]}-{d[4:]}", "url": url, "text": text})
    with open(out / "p5_ecb_decisions_text.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["announcement_date", "url", "text"]); w.writeheader(); w.writerows(rows)
    print(f"p5_ecb_decisions_text: {len(rows)} press releases, {rows[0]['announcement_date']} .. {rows[-1]['announcement_date']}")

def main():
    out = Path(__file__).parent / "raw"
    out.mkdir(exist_ok=True)
    ctx = context()
    try:
        ecb_decisions(out, ctx)
    except Exception as e:
        print(f"FAILED p5_ecb_decisions_text: {e}", file=sys.stderr)
    for name, url in DATASETS.items():
        try:
            text = urllib.request.urlopen(url, context=ctx, timeout=120).read().decode("utf-8")
        except Exception as e:
            print(f"FAILED {name}: {e}", file=sys.stderr)
            continue
        rows = list(csv.DictReader(io.StringIO(text)))
        obs = [r for r in rows if r.get("OBS_VALUE")]
        if not obs:
            print(f"FAILED {name}: no observations (check the query)", file=sys.stderr)
            continue
        (out / f"{name}.csv").write_text(text, encoding="utf-8")
        periods = sorted(r["TIME_PERIOD"] for r in obs)
        print(f"{name}: {len(obs)} observations, {periods[0]} .. {periods[-1]}")

if __name__ == "__main__":
    main()
