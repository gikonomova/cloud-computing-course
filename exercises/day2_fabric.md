# Exercise 2 — your own lakehouse in Microsoft Fabric (60 min, individual)

**Goal:** Eurostat CSV → OneLake (Files) → Delta table → SQL → notebook, and catch a unit error.

**Data:** [`data/raw/p1_hicp_bg_hr_ro_ea.csv`](../data/raw/p1_hicp_bg_hr_ro_ea.csv). Eurostat `prc_hicp_minr`; BG, HR, RO and EA; 16 categories; units `I25` (index, 2025 = 100) and `RCH_A` (annual rate of change, %); 1996-12 – 2026-11; downloaded 06.12.2026.
Download: open the file on GitHub → **Download raw file**.

**Status:** the control numbers and the logic of the queries were checked on this file on 06.12.2026. The clicks in Fabric follow Microsoft Learn (checked 06.12.2026). The Fabric UI changes often; if a button has a different name, look for the nearest equivalent.

## Fabric access (each student on their own)
- **A (default):** go to app.fabric.microsoft.com → profile icon (top right) → **Start trial**. The trial is free for 60 days.
- **B:** if you don't see Start trial, tell the instructor. You will get your own workspace on the instructor's capacity.
- **C:** only if the university blocks trials. Create a Fabric capacity **F2** in Azure for Students (Sweden Central, about €0.35/hour) and **pause it** after class.

## Steps
| # | Min | Step | Check |
|---|---|---|---|
| 1 | 5 | **Workspaces → New workspace** → `ws-econ-<your id>`; under Advanced, workspace type: Trial | The workspace opens |
| 2 | 5 | **New item → Lakehouse** → `lh_econ` | You see `Tables` and `Files` |
| 3 | 10 | `Files` → **… → Upload → Upload files** → the CSV | The file is in `Files` |
| 4 | 5 | Right-click the file → **Load to Tables → New table** `hicp`; header ✔, separator `,` | `Tables → hicp` |
| 5 | 15 | Top-right dropdown → **SQL analytics endpoint → New SQL query** → Q1–Q6 | The numbers below |
| 6 | 15 | **New notebook** → **Add lakehouse** `lh_econ` → N1–N3 | The numbers below |
| 7 | 5 | 4 screenshots for the report; **do not delete** the workspace until Homework 2 is graded | — |

## SQL (step 5)
```sql
-- Q1: number of rows                         → 44180
SELECT COUNT(*) AS n_rows FROM dbo.hicp;

-- Q2: BG, total, October 2026, both units     → I25 = 106.62 ; RCH_A = 5.9
SELECT unit, OBS_VALUE FROM dbo.hicp
WHERE geo = 'BG' AND coicop18 = 'TOTAL' AND TIME_PERIOD = '2026-10';

-- Q3: index a year earlier                    → 100.64  (106.62 / 100.64 - 1 = 5.94%)
SELECT OBS_VALUE FROM dbo.hicp
WHERE geo = 'BG' AND coicop18 = 'TOTAL' AND unit = 'I25' AND TIME_PERIOD = '2025-10';

-- Q4: THE TRAP — averaging mixed units         → 54.47 (meaningless) vs 4.56 (%)
SELECT ROUND(AVG(CAST(OBS_VALUE AS FLOAT)), 2) AS avg_all_units,
       ROUND(AVG(CASE WHEN unit = 'RCH_A' THEN CAST(OBS_VALUE AS FLOAT) END), 2) AS avg_rch_a
FROM dbo.hicp
WHERE geo = 'BG' AND coicop18 = 'TOTAL' AND TIME_PERIOD BETWEEN '2026-01' AND '2026-10';

-- Q5: average inflation Jan–Oct 2026 by country → RO 8.22 ; BG 4.56 ; HR 4.26 ; EA 2.91
SELECT geo, ROUND(AVG(CAST(OBS_VALUE AS FLOAT)), 2) AS avg_rch_a_2026
FROM dbo.hicp
WHERE unit = 'RCH_A' AND coicop18 = 'TOTAL' AND TIME_PERIOD BETWEEN '2026-01' AND '2026-10'
GROUP BY geo ORDER BY avg_rch_a_2026 DESC;

-- Q6: try writing — an error is EXPECTED (the SQL endpoint of a lakehouse is read-only)
UPDATE dbo.hicp SET OBS_VALUE = 0 WHERE geo = 'BG';
```

## Notebook (step 6)
```python
# N1 — load into pandas and check the index against the published rate → 5.94% vs 5.9
df = spark.sql("SELECT * FROM hicp").toPandas()      # if "table not found": lh_econ.dbo.hicp
df["v"] = df["OBS_VALUE"].astype(float)
df["TIME_PERIOD"] = df["TIME_PERIOD"].astype(str).str[:7]
bg = df[(df.geo == "BG") & (df.coicop18 == "TOTAL") & (df.unit == "I25")].set_index("TIME_PERIOD")["v"]
print(f"{bg['2026-10'] / bg['2025-10'] - 1:.2%}")
```
```python
# N2 — which categories rose fastest in BG, October 2026 → NRG 22.1 ; CP07 16.5 ; CP112 10.1
oct26 = df[(df.geo == "BG") & (df.unit == "RCH_A") & (df.TIME_PERIOD == "2026-10")]
oct26.sort_values("v", ascending=False)[["coicop18", "v"]].head(3)
```
```python
# N3 — chart: BG vs euro area, annual rate of change, 2021-01 – 2026-10
s = df[(df.unit == "RCH_A") & (df.coicop18 == "TOTAL") & df.geo.isin(["BG", "EA"])
       & (df.TIME_PERIOD >= "2021-01") & (df.TIME_PERIOD <= "2026-10")]
s.pivot(index="TIME_PERIOD", columns="geo", values="v").plot(title="HICP, annual rate of change, %", figsize=(10, 4))
```
Codes: `NRG` energy, `CP07` transport, `CP112` accommodation services. The value for 2026-11 has the flag `e` (estimate), so it is not used.

## Stretch tasks (if you finish early)
```sql
-- S1: a view for the business (views are allowed on the SQL endpoint, writes are not) → 347 rows, 1997-12 … 2026-10
CREATE VIEW dbo.v_bg_rate AS
SELECT TIME_PERIOD, CAST(OBS_VALUE AS FLOAT) AS rate
FROM dbo.hicp
WHERE geo = 'BG' AND coicop18 = 'TOTAL' AND unit = 'RCH_A' AND TIME_PERIOD <= '2026-10';
SELECT COUNT(*), MIN(TIME_PERIOD), MAX(TIME_PERIOD) FROM dbo.v_bg_rate;
```
```python
# S2: your gold table in the notebook → 21,691 rows (RCH_A only, estimates flagged "e" removed)
gold = spark.sql("""
  SELECT geo, coicop18, TIME_PERIOD, CAST(OBS_VALUE AS DOUBLE) AS rate
  FROM hicp
  WHERE unit = 'RCH_A' AND COALESCE(OBS_FLAG, '') <> 'e'
""")
gold.write.mode("overwrite").format("delta").saveAsTable("hicp_rate_gold")
print(gold.count())
```
```sql
-- S3: did the euro raise restaurant prices? Average Jan–Oct, CP111, RCH_A
--     → HR 2022 12.24 · 2023 16.02 · 2024 10.30 ; BG 2025 11.17 · 2026 10.20
SELECT geo, LEFT(TIME_PERIOD, 4) AS yr, ROUND(AVG(CAST(OBS_VALUE AS FLOAT)), 2) AS avg_rate
FROM dbo.hicp
WHERE coicop18 = 'CP111' AND unit = 'RCH_A' AND RIGHT(TIME_PERIOD, 2) BETWEEN '01' AND '10'
  AND ((geo = 'HR' AND LEFT(TIME_PERIOD, 4) IN ('2022', '2023', '2024'))
    OR (geo = 'BG' AND LEFT(TIME_PERIOD, 4) IN ('2025', '2026')))
GROUP BY geo, LEFT(TIME_PERIOD, 4)
ORDER BY geo, yr;
```
Croatia joined the euro on 01.01.2023, Bulgaria on 01.01.2026. Write two sentences: what the numbers suggest, and why they do not prove causality.

## If something doesn't work
- **The table isn't visible in SQL:** in the explorer, … → **Refresh**.
- **`OBS_VALUE` is text:** the queries already use `CAST`.
- **`TIME_PERIOD` was loaded as a date:** compare with `'2026-10-01'` in SQL. In the notebook, `.str[:7]` already handles it.
- **The notebook can't find `hicp`:** pin `lh_econ` as the default lakehouse and restart the session.
- **No Start trial button:** use option B (above).

## What goes in the report
1. Screenshots of `Tables → hicp`, the results of Q1–Q5, the error from Q6 and the chart from N3.
2. A metadata table: dataset, unit, frequency, period, source and download date.
3. Half a page with your conclusions. Why is 54.47 not inflation? Why does Romania have the highest inflation?
