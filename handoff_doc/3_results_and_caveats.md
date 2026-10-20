# 3. Results, caveats, and applying the method to a new case

This document explains what the replication shows, how to read each error measure, what the code does that the paper does not state, and what must change to apply the pipeline to another corridor. Step definitions are in `1_pipeline_method.md`; commands and expected numbers are in `2_run_and_check.md`.

---

## 1. What the replication shows

| claim | evidence | status |
|---|---|---|
| The public code reproduces the repository outputs. | Run A: 18 output files, relative difference ≤ 1e-5 (E3) | Reproduced |
| The published parameters come from this code and data. | R1 Tables 5, 6, 7, 8 within the paper's rounding (E4, E6, E7, E7b) | Reproduced |
| The input file can be rebuilt from the public raw data. | Step 0: volume identical; speed differs on 1.5% of rows, all with missing readings (E2) | Reproduced with a gap |
| The gap does not change the conclusions. | Run B: detectors 78 and 137 identical; 84 within 0.3%; 139 within 2.6% (E4, E7) | Close |
| The calibrated QVDF predicts congestion on days it was not fitted to. | needs a hold-out test on reserved dates | Not tested here |

In short, the published numbers are **reproduced**. Whether the model **predicts** is a separate question: all errors in this replication are in sample (§2).

---

## 2. How to read the calibration errors (E8–E11)

All errors in E8–E11 are **in sample**: the same days were used to fit the coefficients. Each compared quantity also has a different evidence type, and that decides what its error can tell you.

| quantity | "observed" side | "estimated" side | evidence type | what the error means |
|---|---|---|---|---|
| fundamental diagram C, v_c, v_f | 15-min counts and speeds | S3 fit to the same data | fit | goodness of fit only |
| congestion duration P | smoothed speed below $v_{co}$ | $f_d (D/C)^n$ | in sample | fit quality of the duration law |
| minimum speed $v_{t2}$ | minimum of smoothed speed | $v_{co}/(1+f_p\hat P^s)$ | in sample | fit quality of the speed-drop law |
| discharge μ | $D/P$ | $D/\hat P$ | **algebraic** | $\hat\mu/\mu = P/\hat P$, so this only repeats the P error; it is **not** a test of capacity or discharge |
| peak delay $w(t_2)$ | $60L(1/v_{t2} - 1/v_{co})$ | the same formula with $\hat v_{t2}$ | derived | a transformation of the $v_{t2}$ error; not a measured queue delay |
| mean congested speed $\bar v$ | arithmetic mean of smoothed speed | $v_{co}/(1+\alpha(D/C)^\beta)$ | different definitions | the model's $\bar v$ is travel-time based (harmonic); the observed one is an arithmetic mean |

Use **MAE in minutes or mi/h**, not the code's `error_cd` percentage. `error_cd` is infinite on the 283 days with $P = 0$.

E9 shows that incomplete days (fewer than 56 intervals) inflate the errors: μ MAE is 114 on all days and 97 on complete days.

E11 traces one ordinary day (detector 84, 2016-05-31) through every quantity and is the best place to see the method work on real data.

**Uncongested days.** E8 uses only the 992 days with P > 0. On the 283 days with $P = 0$, the window falls back to one hour around $t_2$, so $D > 0$ and $\hat P = f_d (D/C)^n$ is still positive. On those days $\hat P$ has a median of 0.96 h, and 97% of them get $\hat P \ge 0.25$ h. The duration law has no threshold below which congestion does not occur.

**Small fitting sample.** Each detector's $f_d, n$ and $f_p, s$ are fitted to 18–23 averaged points (`1_pipeline_method.md`, S4b). Treat the coefficients, especially the speed-drop pair $f_p, s$, as uncertain until they are tested on reserved dates.

---

## 3. Code behaviour the paper does not state

| # | item | what the code does | effect | where |
|---|---|---|---|---|
| 1 | Cutoff speed | $v_{co} = 0.7 v_f$ = 49 mi/h (48.74 for detector 78). R1 §5.1.3 says 49 mi/h, but the R1 Table 5 header calls the speed at capacity (50–56 mi/h) the cutoff. | Defines every episode. E5 lists both. | `calibrate_vdf`, `level_of_service=0.7` |
| 2 | Trailing smoothing | `rolling(5)` averages the current and 4 previous intervals, not a centred window. | On the trace day the smoothed speed crosses the cutoff ~30 min later than the raw speed at both onset and clearance, so episodes shift later. | `calibrate_vdf` |
| 3 | Incomplete days kept | `MIN_THRESHOLD_SAMPLING = 1` skips a day only if it has no records at all. 157 detector-days with 12–55 records are kept, and their records are placed next to each other. | $t_0, t_2, t_3$ are list positions, not clock times; P can be short. 107 of these days have P > 0. | `calibrate_vdf`, `setting.py` |
| 4 | Fit sample | Only P > 0 days with P ≤ mean + 1 sd are used (881 of 992), then averaged by distinct P value, leaving 85 points. Unweighted, bounds [0, 10]. | The longest-congestion days do not inform the fit; each average counts equally regardless of how many days it holds. | `_vdf_calculation_stepwise` |
| 5 | Outlier screen | Removes whole detector-days above the 90th percentile of a speed-deviation score. The mean and sd include the removed days. | ~10% of days per detector are removed by construction, whether or not they are faulty. | `pivot_table` |
| 6 | μ̂ above capacity | The daily estimate $\hat\mu = D/\hat P$ is not capped; S5 caps μ at C. | 8 detector-days have $\hat\mu > C$. Example: detector 84, 2016-05-08, mean flow 3.33, $\hat\mu$ = 3,319 against C = 1,817. | E10 |
| 7 | `_training_set_1.csv` | The weekday-profile episode is computed after the detector loop, with the leftover $C$ and $v_{co}$ of the last detector (139) applied to all four detectors. | D/C in this file is wrong for 78, 84 and 137. The file is not used by S5 or R1 Table 8, so the published results are unaffected. | `calibrate_vdf`, end of function |
| 8 | `td_speed_ratio_…csv` | The header has 60 columns and the rows have 59 (no weekday column). | Read with care. | `generateTimeDependentQueue` |
| 9 | `error_cd` | A percentage error with $P$ in the denominator. | Infinite on 283 days. In `compare_outputs.py` this shows up as 1.8e308 in the run-B column of E3; it is a display artefact. | `calibrate_vdf` |

**Preprocessing gap (Step 0).** The original fill rule for 15-min intervals where some lanes have no speed reading is undocumented. The rule we use leaves 2,019 speed values different, and run B shows the effect is small.

---

## 4. Applying the pipeline to a new case

### 4.1 What the input must look like

One CSV in the `link_performance.csv` layout (`1_pipeline_method.md`, S0), with:
- One row per link × date × fixed interval (15 min here).
- `volume` per interval for all lanes in the lane group, `lanes`, `speed`, `speed_limit`, `length`, `FT`, `AT`, `date`, `weekday`, `corridor_name`.
- **Both flow and speed are required.** S3 (capacity) and S4 (demand $D$) cannot run on speed alone.

### 4.2 What is hard-coded and must be changed

| item | value for I-10 | where | change to |
|---|---|---|---|
| corridor name | `'I10'` | `test.py` (3 file names) **and** `model_vdf_calibration.py` lines 417–418 (`corridor_pivot_wd_vol_I10.csv`, `corridor_pivot_wd_spd_I10.csv`) | the new name; the second location is inside the library and is easy to miss |
| analysis window | `'0700_2100'` | `test.py` | the period that contains the congestion of the new corridor |
| cutoff | `level_of_service=0.7` → $0.7 v_f$ | `test.py` | decide and state it; consider $v_c$ or a sensitivity test |
| VDF grouping | `FT = link_id`, so one curve per detector | Step 0 / input file | group links by facility type if links should share a curve |
| free-flow speed bound | `speed_limit` is the upper bound of $v_f$ | input column | the posted limit of the new corridor |
| smoothing | 5 intervals, trailing | `calibrate_vdf` | keep for replication; centred for a revised version |
| Step 0 rules | detectors, GP lanes only, fill rule, dropped date | `step0_raw_to_link_performance.py` | rewrite for the new raw data format |
| paper values | R1 Tables 4–8 | top of `evaluate.py` | remove or replace; they are I-10 references |

### 4.3 Decisions to make and document

1. **Lane group.** For I-10, GP lanes only, with HOV excluded, so C is per GP lane. Use the same lane definition when the parameters are applied in an assignment network.
2. **Cutoff speed.** It defines P, D and every coefficient. Report which cutoff is used.
3. **Analysis window.** Episodes touching the window edges are censored (6 on I-10).
4. **Data completeness.** Decide whether to drop or repair incomplete days, because the code keeps them (§3, item 3).
5. **Validation.** Report errors on reserved dates next to in-sample errors, and compare against a simple baseline such as the weekday mean.

### 4.4 Speed-only data

Without counts, S3 and S4 cannot be calibrated: there is no $C$, no $D$ and no $D/C$. On speed-only data, only the speed side can be checked (episode times, $P$, $v_{t2}$, speed profiles), and the coefficients must come from a corridor with counts.
