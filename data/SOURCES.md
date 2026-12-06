# Източници на данните

Изтеглено на **06.12.2026** със `data/download_data.py`. Всички файлове в `raw/` са непроменени отговори на официалните API.

| Файл | Източник | Набор / серия | Филтри | Период |
|---|---|---|---|---|
| `p1_hicp_bg_hr_ro_ea.csv` | Евростат | `prc_hicp_minr` — HICP, ECOICOP ver.2, месечни | geo BG, HR, RO, EA; unit I25 (индекс 2025=100), RCH_A (годишно изменение, %); 16 категории | 1996-01 – 2026-11 |
| `p2_unemployment_bg_eu.csv` | Евростат | `une_rt_m` — безработица, месечни | geo BG, EU27_2020; сезонно изгладени (SA); възраст TOTAL, Y_LT25; пол T, M, F; % от работната сила | 2000-01 – 2026-10 |
| `p3_tourism_nights_bg.csv` | Евростат | `tour_occ_nim` — нощувки, месечни | geo BG; хотели (NACE I551); местни (DOM), чуждестранни (FOR), общо | 2002-01 – 2026-09 |
| `p4_gdp_growth_bg.csv` | Евростат | `namq_10_gdp` — БВП, тримесечни | geo BG; реален растеж спрямо същото тримесечие (CLV_PCH_SM); сезонно и календарно изгладени | 1997-Q1 – 2026-Q3 |
| `p4_sentiment_bg.csv` | Евростат | `ei_bssi_m_r2` — бизнес и потребителски нагласи, месечни | geo BG; SA; ESI и доверие в промишлеността, услугите, търговията на дребно, строителството, потребителите | 1993-01 – 2026-11 |
| `p5_ecb_main_refinancing_rate.csv` | ECB Data Portal | `FM.B.U2.EUR.4F.KR.MRR_FR.LEV` | Лихва по основните операции по рефинансиране, дата на влизане в сила | 1999 – 2026-09-16 |
| `p5_ecb_deposit_facility_rate.csv` | ECB Data Portal | `FM.B.U2.EUR.4F.KR.DFR.LEV` | Лихва по депозитното улеснение, дата на влизане в сила | 1999 – 2026-09-16 |
| `p5_hicp_ea.csv` | Евростат | `prc_hicp_minr` | geo EA; RCH_A; TOTAL, без енергия и храни, услуги, енергия, храни | 1997-01 – 2026-11 |
| `p5_ecb_decisions_text.csv` | ЕЦБ, ecb.europa.eu | Съобщения „Monetary policy decisions“ | 39 съобщения, текст без форматиране | 2022-02-03 – 2026-10-29 |

## Условия за използване

- **Евростат:** © Европейски съюз; свободно повторно използване с посочване на източника.
- **ЕЦБ:** „users of this website may make free use of the information obtained directly from it … it must appear accurately and the ECB must be cited as the source. … If the information is modified by the user … this must be stated explicitly“ (ecb.europa.eu → Disclaimer & copyright, прочетено на 06.12.2026). Текстовете в `p5_ecb_decisions_text.csv` са възпроизведени точно; премахнато е само HTML форматирането.

## Как да цитирате

> Eurostat (2026). *HICP — monthly data (prc_hicp_minr)*. Изтеглено на 06.12.2026 от https://ec.europa.eu/eurostat/databrowser/view/prc_hicp_minr/default/table
>
> European Central Bank (2026). *Key ECB interest rates (FM dataset)*. ECB Data Portal, изтеглено на 06.12.2026 от https://data.ecb.europa.eu
