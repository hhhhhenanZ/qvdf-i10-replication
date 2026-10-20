# 1. QVDF calibration pipeline: what each step does

This document explains the QVDF (queue-based volume delay function) calibration step by step, as implemented in the public code of the reference paper R1:

> Zhou, X. et al. (2022). A meso-to-macro cross-resolution performance approach for connecting polynomial arrival queue model to volume-delay function with inflow demand-to-capacity ratio. *Multimodal Transportation* 1(2), 100017. https://www.sciencedirect.com/science/article/pii/S277258632200017X

It is written for readers who have not used the method before. For each step it answers five questions: what the step does, which data it uses, how the data are screened, how the step works, and where the results are.

- **Case:** Phoenix I-10 westbound, ADOT detectors 78, 84, 137, 139, year 2016.
- **Code:** `asu-trans-ai-lab/QVDF`, commit `35ba916`, folder `Supplementary_Materials/data2supply_package`, run unchanged (copy in `02_code/qvdf_public_35ba916/`).
- **Raw data:** `01_input/raw_adot_i10_2016/I10-vol.csv` and `I10-mph.csv` (5-min counts and speeds by lane).

How to run it and what numbers to expect: `2_run_and_check.md`. How to interpret the results, their limits, and how to apply the method elsewhere: `3_results_and_caveats.md`.

---

## The pipeline at a glance

```
raw 5-min lane data (ADOT)
  │ S0  aggregate to 15-min detector records            step0_raw_to_link_performance.py (ours)
  ▼
link_performance.csv          136,032 rows
  │ S1  keep the analysis window 07:00–21:00            test.py → define_demand_period
  │ S2  derive flow/density, drop outlier days           test.py → define_corridor
  ▼
corridor_measurement_I10.csv   70,308 rows
  │ S3  fit the fundamental diagram per detector         test.py → calibrate_fundamental_diagram
  ▼                            → C, v_f, k_c, m, v_c   (R1 Table 5)
  │ S4  find the congestion episode of every day,        test.py → calibrate_vdf
  │     fit the QVDF relations per detector
  ▼                            → 1,275 detector-days (R1 Table 6); f_d, n, f_p, s, α, β (R1 Table 7)
  │ S5  build time-dependent queue and speed profiles    test.py → generateTimeDependentQueue
  ▼                            → γ, queue and speed by 15 min, per detector × weekday (R1 Table 8)
```

S0 is not part of the public repository. The repository starts from a prepared `link_performance.csv`; we added S0 to rebuild that file from the raw ADOT exports. S1–S5 are the five lines of the public `test.py`.

## Notation

| symbol | meaning | unit | code column |
|---|---|---|---|
| $q$ | flow per lane | veh/h/lane | `hourly_volume_per_lane` |
| $v$ | speed | mi/h | `speed` |
| $k$ | density, $k = q/v$ | veh/mi/lane | `density` |
| $v_f$ | free-flow speed | mi/h | `free_flow_speed` |
| $k_c$ | critical density | veh/mi/lane | `critical_density` |
| $m$ | flatness of the S3 curve | – | `flatness_of_curve` |
| $v_c$ | speed at capacity | mi/h | `speed_at_capacity` / `critical_speed` |
| $C$ | capacity per lane | veh/h/lane | `ultimate_capacity` |
| $v_{co}$ | cutoff speed that defines congestion, $0.7\,v_f$ | mi/h | `cut_off_speed` |
| $t_0, t_2, t_3$ | congestion onset, time of minimum speed, clearance | clock | `benchmark_t0`, `t2`, `benchmark_t3` |
| $P$ | congestion duration, $t_3 - t_0$ | h | `b_congestion_duration` |
| $D$ | demand: vehicles per lane passing during $[t_0, t_3]$ | veh/lane | `demand` |
| $D/C$ | demand-to-capacity ratio (hours of capacity needed to serve $D$) | h | `demand_over_capacity` |
| $\mu$ | mean discharge rate during congestion | veh/h/lane | `congestion_duration_mean_flow_rate` |
| $v_{t2}$ | minimum speed of the day | mi/h | `v_t2` |
| $\bar v$ | mean speed during congestion | mi/h | `cd_mean_speed` |
| $f_d, n$ | coefficients of $P = f_d (D/C)^n$ | – | `f_d`, `nn` |
| $f_p, s$ | coefficients of $v_{co}/v_{t2} - 1 = f_p P^s$ | – | `f_p`, `ss` |
| $\alpha, \beta$ | QVDF coefficients | – | `cd_alpha`, `cd_beta` |
| $\gamma$ | curvature of the queue inflow | veh/h⁴/lane | `Gamma` |

---

## S0. Raw lane data → 15-min detector records

**What it does.** Turns the ADOT 5-min, lane-by-lane exports into one record per detector per 15 minutes, in the GMNS `link_performance.csv` layout that the public code reads. Each detector is treated as one "link".

**Data.**
- Input: `I10-vol.csv` and `I10-mph.csv`. One row per detector × date × lane, with 288 columns of 5-min values.
- Output fields: `link_id, lanes, length, time_period, volume, speed, speed_limit, date, weekday, FT, AT, …`

**Screening.**
- Keep detectors 78, 84, 137, 139. Detector 141 is in the raw files but not in the public input.
- Keep **general-purpose (GP) mainline lanes only** (`lane1 … laneN`). HOV lanes and ramps (`entr …`, `exit …`) are dropped. This gives 4, 4, 3 and 5 lanes for detectors 78, 84, 137 and 139, which matches the public file. Counting the HOV lane, the raw files have 5, 5, 4 and 6 mainline lanes.
- A lane enters a day only if it has both a volume row and a speed row on that day. Detector 139 has no lane-2 speed on 53 days, so its lane-2 volume is also left out on those days.
- Drop 31 Dec 2016, which is not in the public file.

**How.**
1. Volume: $\text{volume}_{15} = \sum_{\text{GP lanes}} \sum_{3 \times 5\text{-min}} \text{count}$. This is vehicles per 15 min over all GP lanes.
2. Speed, per lane: the mean of the non-zero 5-min speeds in the 15 min. A value of 0 means no reading.
3. If a lane has no reading in a 15-min interval, it takes that lane's previous 15-min value.
4. Detector speed: the arithmetic mean over lanes.
5. `date_id` = 100 × month + weekday (Monday = 0). Link length, node IDs and speed limit (70 mi/h) are copied from the public file.

These rules were not documented by the original authors. They were inferred by matching the public file row by row. Volume matches on every row. Speed differs on 2,019 of 136,032 rows (1.5%), all on intervals where some lanes have no reading. The original fill rule for those intervals could not be recovered exactly.

**Results.** `03_runs/step0_link_performance/link_performance.csv`. Comparison with the public file: `05_compare/step0_compare_summary.json`, `step0_mismatches.csv`.

---

## S1. Analysis window

**What it does.** Keeps the period in which congestion is studied.

**Data.** `link_performance.csv` (136,032 rows: 4 detectors × ~361 days × 96 intervals).

**Screening.** Keep records with start time ≥ 07:00 and end time ≤ 21:00, which is 56 intervals per day. The result has 79,352 rows.

**How.** `define_demand_period(['0700_2100'])` adds `time_index` (minutes after 07:00) and labels every record with the period `0700_2100`.

**Results.** `corridor_measurement.csv`.

---

## S2. Derived variables and outlier screening

**What it does.** Computes per-lane flow and density, then removes whole detector-days whose speed pattern is unusual.

**Data.** `corridor_measurement.csv`: `volume`, `speed`, `lanes`, `speed_limit`, `weekday`, `date`.

**Screening.**
1. Drop records with volume = 0 or speed = 0 (−1,220 rows).
2. **Outlier detector-days.** For every detector × weekday × time of day, compute the mean $m$ and standard deviation $\sigma$ of speed over the year. A record outside $[m - \sigma,\ m + \sigma]$ gets a score $|v - m|$; a record inside gets 0. Sum the scores over each detector-day. Within each detector, drop the days whose total score is above the 90th percentile of that detector's days.
   - Result: −7,824 rows. Days per detector fall from 361/361/361/334 to 325/325/325/300 (78/84/137/139).
   - The whole day is removed, not only the unusual intervals.
   - The mean and $\sigma$ are computed from all days, including the days that are later removed.

**How.**

$$q_{\text{lane},15} = \frac{\text{volume}}{\text{lanes}},\qquad q = 4\,q_{\text{lane},15}\ \ (\text{veh/h/lane}),\qquad k = \frac{q}{v}$$

The step also writes pivot tables of mean speed and flow by detector × weekday × 15-min interval. S4 uses them.

**Results.** `corridor_measurement_I10.csv` (70,308 rows), `outlier.csv` (score per detector-day), `corridor_pivot_wd_spd_I10.csv`, `corridor_pivot_wd_vol_I10.csv` and other pivots.

---

## S3. Fundamental diagram (S3 model)

**What it does.** Fits a speed–density curve for each detector and derives capacity $C$, free-flow speed $v_f$ and speed at capacity $v_c$. These feed S4: $C$ turns demand into $D/C$, and $v_f$ sets the cutoff speed.

**Data.** `corridor_measurement_I10.csv`: `speed`, `density`, `speed_limit`. Each detector is fitted separately, because `FT` is set to the detector ID.

**Screening.**
- Only records with speed ≤ the speed limit (70 mi/h) enter the fit: 58,602 of 70,308.
- **Outer layer.** The fit does not use the raw scatter.
  1. Sort records by speed and cut them into 1-mi/h bins (bin width = max(1, range/40)).
  2. In each bin, take the points whose density is at or above the bin's 90th percentile.
  3. Use (mean density of those points, mean speed of the bin) as one fitting point. That gives at most about 70 points per detector.
  - Why: the outer layer traces the upper envelope of the density–speed cloud, which represents capacity flow better than the cloud's centre.
- Bounds: $v_f \in [\text{95th-percentile speed},\ \text{speed limit}]$, $k_c \in [15, 100]$, $m \in [0, 15]$. Three detectors end at the upper bound $v_f = 70$.

**How.** Fit with `scipy.optimize.curve_fit` (least squares):

$$v(k) = \frac{v_f}{\left[1 + (k/k_c)^m\right]^{2/m}}$$

Then

$$v_c = \frac{v_f}{2^{2/m}}, \qquad C = v_c\,k_c .$$

**Results.**
- `fundamental_diagram_table.csv`: one row per detector, R1 Table 5.
- `fd_corridor_measurement_I10.csv`: S2 data plus the fitted parameters on every row.
- `output_fundamental_diagrams/*.png`: speed–density, speed–volume and volume–density plots.

I-10 values (run A): $C$ = 1,709 / 1,817 / 1,587 / 1,381 veh/h/lane for detectors 139 / 84 / 78 / 137.

---

## S4. Daily congestion episodes and QVDF calibration

This is the core step. It works in three parts: (a) measure one congestion episode per detector-day, (b) fit two power laws per detector, (c) combine them into the QVDF and evaluate them on every day.

### S4a. One congestion episode per detector-day

**Data.** `fd_corridor_measurement_I10.csv`, grouped by detector and date, ordered by `time_index`.

**Screening.**
- Days with too few records are meant to be skipped. The rule is $1 - \text{records}/56 \ge$ `MIN_THRESHOLD_SAMPLING`, and the threshold is 1, so only a day with no records at all would be skipped. **In practice no day is skipped.** 157 detector-days have fewer than 56 records (the smallest has 12). Their records are simply placed next to each other, so missing intervals shorten the time axis.

**How.**
1. **Smooth speed** with a trailing 5-interval moving average (75 min): `speed.rolling(5, min_periods=1).mean()`.
2. **Cutoff speed:** $v_{co} = 0.7\,v_f$, which is 49 mi/h, or 48.74 for detector 78. The fitted $v_c$ is *not* used as the cutoff; that line is commented out in the code.
3. **Episode:**
   - $t_2$ = the interval with the minimum smoothed speed; $v_{t2}$ = that minimum.
   - If $v_{t2} \le v_{co}$: move backward and forward from $t_2$ while speed stays ≤ $v_{co}$. This gives $t_0$ and $t_3$, and $P = (\text{number of intervals}) \times 0.25$ h.
   - If $v_{t2} > v_{co}$: the day is uncongested, $P = 0$, and the window is the one-hour period around $t_2$.
4. **Quantities in the window $[t_0, t_3]$:**

$$D = \sum_{t_0}^{t_3} q_{\text{lane},15}, \qquad \frac{D}{C}, \qquad \mu = \text{mean}\big(4\,q_{\text{lane},15}\big), \qquad \bar v = \text{mean}(v), \qquad \text{QDF} = \frac{D}{V}$$

   Here $V$ is the total volume per lane from 07:00 to 21:00. Because $D$ is a sum over the window and $\mu$ is the mean over the same window, $D = \mu P$ holds exactly.

Result: 1,275 detector-days. 992 of them have $P > 0$ (R1 Table 6).

### S4b. Fit the two power laws (per detector, all weekdays together)

**Screening (fit sample only; the days stay in the output files).**
1. Use only days with $P > 0$ (992).
2. Within each detector, drop days with $P > \text{mean}(P) + 1\,\text{sd}(P)$. 881 days remain. These are the longest-congestion days.
3. **Group by identical $P$ value and average.** $P$ takes values on a 15-min grid, so each detector ends up with **18–23 fitting points**, 85 in total.

**How.** Fit with `curve_fit`, unweighted, with bounds [0, 10]:

$$\text{(duration)}\qquad P = f_d\,(D/C)^{\,n}$$

$$\text{(speed drop)}\qquad \frac{v_{co}}{v_{t2}} - 1 = f_p\,P^{\,s} \quad\Longleftrightarrow\quad v_{t2} = \frac{v_{co}}{1 + f_p P^{\,s}}$$

Negative values of $v_{co}/v_{t2} - 1$ are set to 0 before fitting.

### S4c. QVDF coefficients and per-day estimates

**How.**
- The QVDF gives the mean congested speed as a function of $D/C$:

$$\bar v = \frac{v_{co}}{1 + \alpha\,(D/C)^{\beta}}, \qquad \alpha = \frac{8}{15}\,f_p\,f_d^{\,s}, \qquad \beta = n\,s .$$

  Where 8/15 comes from: under the polynomial queue of S5, the average delay over the episode equals 8/15 of the peak delay at $t_2$. Substituting $P = f_d (D/C)^n$ into $v_{t2}$ gives the formula above. So $\alpha$ and $\beta$ are **not fitted separately**; they are derived from $f_d, n, f_p, s$.
- Every detector-day then gets estimates from its own $D/C$:

$$\hat P = f_d (D/C)^n,\quad \hat v_{t2} = \frac{v_{co}}{1+f_p \hat P^{\,s}},\quad \hat\mu = \frac{D}{\hat P},\quad \hat{\bar v} = \frac{v_{co}}{1+\alpha (D/C)^\beta}$$

  The code also writes percentage errors. `error_cd` is infinite on the 283 days with $P = 0$.

**Results.**
- `fd_corridor_measurement_I10_training_set_per_day.csv`: 1,275 rows. Observed and estimated $P$, $v_{t2}$, $\mu$, $\bar v$, plus the coefficients.
- `fd_corridor_measurement_I10_training_set.csv`: 28 rows, the mean of the per-day table by detector × weekday. **This is the input of S5.** It holds $f_d, n, f_p, s, \alpha, \beta$ (R1 Table 7).
- `fd_corridor_measurement_I10_training_set_1.csv`: the same 28 rows with the episode recomputed from the weekday-mean profiles. Not used downstream (see document 3 for a known issue).
- `output_calibrationfd_corridor_measurement_I10/*.png`: the fitted curves.

---

## S5. Time-dependent queue and speed profiles

**What it does.** For each detector × weekday, turns the calibrated relations into a 15-min profile of queue and speed between 07:00 and 21:00. This is how QVDF would be used inside a traffic assignment model.

**Data.** `fd_corridor_measurement_I10_training_set.csv` (28 rows): mean period volume $V$, mean QDF, mean $t_2$, $L$, $C$, $v_{co}$, and the coefficients.

**Screening.** None. Two caps are applied: $P \ge D/C$ and $\mu \le C$.

**How.**

$$D = V \cdot \text{QDF}, \qquad P = \max\!\big(f_d (D/C)^n,\ D/C\big), \qquad v_{t2} = \frac{v_{co}}{1+f_p P^s}$$

$$w = \frac{L}{v_{t2}} - \frac{L}{v_{co}}\ \ (\text{peak delay}),\qquad \mu = \min\!\Big(\frac{D}{P},\ C\Big),\qquad \gamma = \frac{4\,w\,\mu}{(P/2)^4}$$

$$t_0 = t_2 - \tfrac{P}{2},\quad t_3 = t_2 + \tfrac{P}{2},\qquad Q(t) = \tfrac14\,\gamma\,(t - t_0)^2 (t - t_3)^2 \quad (t_0 \le t \le t_3)$$

- Speed inside the episode is $L / \big(Q(t)/\mu + L/v_{co}\big)$, that is, free travel at the cutoff speed plus the queue waiting time $Q/\mu$.
- Outside the episode, speed changes linearly between $v_{co}$ and the detector's highest observed daily maximum speed, capped at $v_f$.
- At $t_2$ the waiting time $Q/\mu$ equals $w$. The average waiting time over the episode is $\gamma P^4/(120\mu) = \tfrac{8}{15} w$.

**Results.**
- `tmc_link_performance_fd_corridor_measurement_I10_training_set.csv`: $D/C$, $P$, $v_{t2}$, $\bar v$, $\mu$, $\gamma$, $t_0$, $t_3$ and maximum queue per detector × weekday (R1 Table 8).
- `td_queue_…csv`, `td_speed_…csv`, `td_speed_ratio_…csv`: the 15-min profiles.

---

## Data funnel (I-10, run A)

| stage | unit | count | step |
|---|---|---|---|
| `link_performance.csv` | 15-min records | 136,032 | S0 |
| 07:00–21:00 | 15-min records | 79,352 | S1 |
| volume and speed > 0 | 15-min records | 78,132 | S2 |
| after outlier detector-days | 15-min records | 70,308 | S2 |
| used in the fundamental-diagram fit (speed ≤ 70) | 15-min records | 58,602 | S3 |
| detector-days | days | 1,275 | S4a |
| with congestion, $P > 0$ | days | 992 | S4b |
| $P \le$ mean + 1 sd | days | 881 | S4b |
| fitting points (mean per distinct $P$) | points | 85 (18–23 per detector) | S4b |
| weekday profiles | detector × weekday | 28 | S5 |

Only S2 removes data for quality reasons. The other reductions are modelling choices: the analysis window, the fit sample and the averaging. When reporting a sample size, state which row of this table it refers to.
