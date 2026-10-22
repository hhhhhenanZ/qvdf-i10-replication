# Phoenix I-10, PM test P2: results

22 October 2026. Public QVDF code (commit 35ba916) unchanged. ADOT I-10 WB 2016, detectors 139, 84, 78, 137 (travel order). Weekdays without holidays; window 13:00–23:00; 15-min counted volume; S3 fitted by the code; cutoff v_co = 0.7 v_f; one episode per day. Tables: `04_data_quality/DQ*`, `05_compare/eval/T*`.

## 1. Data and sample

| item | value | file |
|---|---|---|
| dates in the raw files | 361 (103 weekend, 12 holidays) | DQ1 |
| weekdays kept | 246 (19–23 per month) | DQ1 |
| detector-days after the code's outlier screen | 865 (139: 203, 84: 220, 78: 221, 137: 221); the screen removed 25–26 dates per detector | DQ2, DQ3 |
| days with dropped 15-min records (volume or speed = 0) | 67 (11–20 per detector) | DQ2 |
| congested days (P > 0) | 864 of 865 | T1 |
| days used in the duration fit (P ≤ mean + 1 sd) | 721 | T1 |
| time of the minimum speed t2 | median 17:15–17:45; 99–100 % of days between 15:00 and 19:00 (all four are PM bottlenecks) | DQ4 |
| onset t0 / clearance t3 (median) | 14:15–15:30 / 19:00–19:30 | DQ4 |
| episodes cut at 13:00 / 23:00 | 82 (139: 46, 84: 20, 78: 12, 137: 4) / 0 | DQ4 |
| free-flow speed by month | stable at 84 and 78 (1–2 mi/h); jumps of 13–14 mi/h at 137 (Apr–Nov) and 139 (Jul–Aug): sensor change | DQ5 |

Episode statistics (congested days, T1): mean P 4.1–5.1 h (10th–90th percentile over all detectors 3.5–6.0 h); mean D/C 2.3–3.3 h; mean μ/C 0.56–0.67; mean v(t2) 11.5–17.1 mi/h.

## 1b. Corridor speed patterns (`04_data_quality/corridor_patterns/`)

| item | 139 | 84 | 78 | 137 |
|---|---|---|---|---|
| share of 15-min intervals congested, 13:00–23:00 | 0.44 | 0.49 | 0.50 | 0.42 |
| share congested at 10:00–12:00 | 0.07 | 0.04 | 0.04 | 0.01 |
| hour with the most congestion | 15 | 16 | 16 | 16 |

Congestion starts after 13:00 at all four (almost none at 10:00–12:00), so the 13:00 window start does not cut the Phoenix episodes. The space-time maps also show the detector-137 sensor change (very high speeds from April to November, DQ5).

## 2. Fundamental diagram (figure `fig_fundamental_diagrams.png`)

For each detector, three panels: speed–density, flow–density, speed–flow. Grey = 15-min observations of the weekdays 13:00–23:00 (density = hourly flow per lane / speed, as in the code); orange = the outer-layer points the code fits S3 to (per speed bin, the mean of the records at or above the 90th density percentile); blue = the fitted S3 curve; dotted = C at k_c and v_c; dashed green = cutoff v_co = 0.7 v_f.

- The S3 curve follows the outer layer closely at 84 and 78, and the peak of the flow–density cloud sits at C (1,814 and 1,574).
- At 78 the curve lies below the congested observations at high density (flow about 800–900 veh/h/lane at 100–140 veh/mi/lane, curve about 500): the outer layer is the upper envelope of density, so the congested branch is drawn to the right of most records.
- **Two detectors show a sensor change, not traffic (DQ5):** the median speed of the uncongested records (density < 20) is 60–61 mi/h at detector 137 in January–March and December but 73–74 mi/h from April to November; at detector 139 it is 66 mi/h in most months but 77 in July and 73 in August. This is the double free-flow band in their speed–density panels. The code's v_f bound (≤ 70 mi/h, the speed limit) hides it in v_f, but it shifts the cutoff-based episodes in those months. Detectors 84 and 78 vary by 1–2 mi/h only.

## 3. Parameters (T2, T3, T4)

| parameter | meaning | 139 | 84 | 78 | 137 | **range** | change over 12 month folds |
|---|---|---|---|---|---|---|---|
| v_f (mi/h) | free-flow speed | 69.3 | 68.9 | 68.0 | 70.0 | **68.0–70.0** | – |
| k_c (veh/mi/lane) | critical density | 32.2 | 34.3 | 28.7 | 27.4 | **27.4–34.3** | – |
| m | flatness of the S3 curve | 4.59 | 5.22 | 6.43 | 4.17 | **4.17–6.43** | – |
| v_c (mi/h) | speed at capacity | 51.2 | 52.8 | 54.8 | 50.2 | **50.2–54.8** | – |
| v_c / v_f | | 0.74 | 0.77 | 0.81 | 0.72 | **0.72–0.81** | – |
| C (veh/h/lane) | capacity per lane | 1,649 | 1,814 | 1,574 | 1,375 | **1,375–1,814** | 0.4–1.5 % |
| v_co (mi/h) | cutoff 0.7 v_f | 48.5 | 48.2 | 47.6 | 49.0 | **47.6–49.0** | 0–1.4 % |
| **f_d** | P at D/C = 1 h | 1.51 | 2.27 | 1.69 | 2.05 | **1.51–2.27** | 6–12 % |
| **n** | elasticity of P to D/C | 0.99 | 0.72 | 0.90 | 0.83 | **0.72–0.99** | 5–16 % |
| **f_p** | speed drop v_co/v(t2) − 1 after 1 h | 0.50 | 0.64 | 0.47 | 0.21 | **0.21–0.64** | 41–75 % |
| **s** | elasticity of the speed drop to P | 0.94 | 1.05 | 1.24 | 1.72 | **0.94–1.72** | 25–40 % |
| **α** | 8/15 f_p f_d^s | 0.39 | 0.80 | 0.48 | 0.39 | **0.39–0.80** | 36–52 % |
| **β** | n s | 0.93 | 0.75 | 1.12 | 1.42 | **0.75–1.42** | 34–44 % |

Means over the four detectors: f_d 1.88, n 0.86, f_p 0.45, s 1.24, α 0.51, β 1.05. α = 8/15 f_p f_d^s and β = n s hold to 2e-16.

Reading: the duration law is close to proportional (n 0.72–0.99) and stable from month to month (n within 5–16 %, f_d within 6–12 %). The speed-drop law is not: f_p and s change by 25–75 % between month folds, and α and β, which are built from them, by 34–52 %. C barely moves (≤ 1.5 %).

## 4. Errors (T5)

| evaluation | quantity | all detectors, MAE | range over detectors (MAE) | WAPE |
|---|---|---|---|---|
| in sample (P > 0 days) | P | **20.5 min** | 16.3–24.1 min | 7 % |
| | v(t2) | **3.4 mi/h** | 2.3–3.9 mi/h | 23 % |
| | μ = D/P | 72 veh/h/lane | 58–96 | 7 % |
| | w(t2) (vs cutoff) | 1.3 min | 0.9–1.5 min | 32 % |
| | mean speed in congestion | 6.8 mi/h (bias −6.3) | 5.1–9.6 | 26 % |
| held-out months, episode volume (D from the day's observed episode) | P | **21.1 min** | 16.8–24.8 min | 7 % |
| | v(t2) | 3.4 mi/h | 2.3–4.0 | 24 % |
| held-out months, window volume (D = QDF × the day's 13–23 volume) | P | **47.3 min** | 39.5–62.5 min | 17 % |
| | v(t2) | 3.9 mi/h | 2.4–5.0 | 27 % |
| held-out months, historical average P (same weekday) | P | **42.3 min** | 33.4–55.9 min | 15 % |
| | v(t2) | 3.5 mi/h | 2.0–4.5 | 24 % |
| forward speed profile, average weekday, 15 min | speed | **11.1 mi/h** (bias −4.0) | 10.5–12.0 mi/h | 24 % |

Reading:
1. **Stability:** the errors on held-out months (episode volume, 21.1 min) equal the in-sample errors (20.5 min), so the fitted relations hold across months when D comes from the observed episode. This is a stability check, not a forecast, because D is counted inside the observed episode.
2. **Forecast from volume:** with D = QDF × the day's 13–23 volume (window volume), the error doubles to 47 min and is worse than the historical average of the fitting days (42 min) at every detector. The detector's own counts cannot stand in for demand: inside a queue they measure discharge, which is capped near capacity.
3. **Speed profile:** the minimum speed is right, but the modelled queue is **late by a median 30 min** (interquartile 15–45 min): the code takes t2 from a trailing 5-interval mean, which shifts it after the raw minimum. Outside the episode the code draws a straight line from v_co to v_max, while the observed speed recovers within about an hour (figure `fig_speed_profiles_wed.png`). These two effects make most of the 11 mi/h.
4. The mean speed in congestion is biased low by 6 mi/h because the two sides are defined differently (model: harmonic, from 8/15 of the peak delay; observed: arithmetic mean of 15-min speeds).

## 5. Seasonal change (`seasonal_analysis.py`; T6, T7, T8; `fig_seasonal_monthly.png`, `fig_seasonal_parameters.png`)

Two views: (1) the episodes month by month with the whole-year calibration (T6); (2) one public-code calibration per season, on that season's P2 records only (winter = Jan, Feb, Dec; spring = Mar–May; summer = Jun–Aug; fall = Sep–Nov; 45–64 days per detector and season), with errors on the same days compared with the whole-year fit (T7, T8).

**Monthly pattern.** Read it from detectors 84 and 78, whose free-flow speed is stable all year:
- mean P is 4.6–5.0 h from April to July and 5.0–5.6 h from September to November, with a peak in March (5.2–5.3 h);
- mean D/C is lowest in June–July (2.7–3.0 h) and highest in September–October (3.4–3.6 h);
- the lowest speed v(t2) is highest in July (15–17 mi/h) and lowest in November–December (9–10 mi/h);
- the episode ends earlier in early summer (median clearance 18:45–19:15 in June) than in fall (19:30–19:45).
So the PM queue is shorter and less severe in early summer and longest in fall.

**Detectors 137 and 139 are confounded by the sensor change.** At 137, P drops from 4.6–5.3 h (Jan–Mar) to 3.2–3.7 h (Apr–Jul) in the same month its uncongested speed jumps from about 61 to about 73 mi/h; at 139, the July dip of P (2.8 h) coincides with the 77 mi/h month. Their seasonal pattern cannot be separated from the sensor change.

**Seasonal calibrations.** Ranges over the four seasons:

| | 139 | 84 | 78 | 137 |
|---|---|---|---|---|
| C | 1,596–1,663 | 1,763–1,813 | 1,550–1,592 | 1,314–1,382 |
| m | 3.9–4.2 | 4.9–5.2 | 6.5–10.0 | 3.2–13.5 |
| f_d | 1.46–1.71 | 1.63–2.55 | 1.32–2.36 | 1.00–2.05 |
| n | 0.84–1.06 | 0.58–1.04 | 0.62–1.13 | 0.82–1.49 |
| f_p | 0.20–0.93 | 0.47–1.46 | 0.17–0.95 | 0.13–1.29 |
| s | 0.66–1.36 | 0.54–1.09 | 0.73–1.80 | 0.64–2.03 |
| α | 0.23–0.66 | 0.69–1.22 | 0.22–0.72 | 0.14–0.69 |
| β | 0.69–1.18 | 0.36–0.66 | 0.68–1.78 | 0.88–2.57 |

C changes by at most 5 %. The QVDF coefficients swing far more than between month folds of the whole-year fit (β up to 0.36–0.66 at 84 and 0.88–2.57 at 137), and m reaches 10.0 (78, spring) and 13.5 (137, summer).

**Does a seasonal calibration help?** P error on each season's own days (MAE, all detectors):

| season | seasonal fit | whole-year fit |
|---|---|---|
| winter | 27.0 min | **21.5 min** |
| spring | **14.3 min** | 15.0 min |
| summer | **22.7 min** | 23.6 min |
| fall | 26.3 min | **22.9 min** |

No. The seasonal fit is slightly better in spring and summer and worse in winter and fall, even on its own days. The reason is the fitting rule: the code fits the power laws to the mean of each distinct P value (each value weighted equally, after dropping P > mean + 1 sd). With 45–64 days per season, several P values rest on one or two days, so the seasonal curves follow noise and do not minimise the daily error.

**Conclusion.** There is a real seasonal pattern in the episodes (shorter, milder queues in early summer; longer in fall), but it is better reported as monthly episode statistics than as seasonal QVDF coefficients: with one season of weekdays the coefficients are not stable, and a seasonal calibration does not reduce the error. One whole-year calibration is kept for Phoenix.

## 6. Figures

Figures (`05_compare/eval/`): `fig_fundamental_diagrams.png` (S3 speed–density, flow–density, speed–flow per detector), `fig_power_laws.png` (the grouped points the code fits and the two fitted laws), `fig_calibration_scatter.png` (observed vs QVDF P, v(t2), w(t2)), `fig_speed_profiles_wed.png` (forward profile vs observed mean Wednesday), `fig_holdout_P.png` (held-out-month P: episode volume, window volume, historical average), `fig_seasonal_monthly.png`, `fig_seasonal_parameters.png`.
