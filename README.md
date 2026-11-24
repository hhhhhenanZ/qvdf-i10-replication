# Phoenix I-10 QVDF: PM test (P2) and full-day replication (v1)

**What:** the public QVDF code (asu-trans-ai-lab/QVDF, commit 35ba916, unchanged) on ADOT I-10 WB 2016, detectors 139, 84, 78, 137 (travel order). Weekdays without holidays, **13:00–23:00**, 15-min counted volume, S3 curve fitted by the code, cutoff v_co = 0.7 v_f, one congestion episode per day.
**Results:** `06_docs/P2_results.md`. The earlier full-day replication (07:00–21:00, all days; the public code reproduces the repository outputs) is kept in `v1_full_day/`.
**Run** (Python 3.11, pandas 1.5.3, `02_code/env/`): `python 02_code/scripts/run_all.py` (about 2.5 min).

## 1. Folders

| folder | contents |
|---|---|
| `01_input/` | raw data and day lists |
| `02_code/` | public code (unchanged) and our scripts |
| `03_runs/` | model runs: P2, 12 month folds, 4 seasons |
| `04_data_quality/` | DQ1–DQ5 data checks |
| `05_compare/eval/` | result tables T1–T8, figures, `summary.json` |
| `06_docs/` | results (`P2_results.md`) |
| `v1_full_day/` | the earlier full-day replication (07:00–21:00, all days), with its own README |

## 2. Inputs (`01_input/`)

| file | content | columns |
|---|---|---|
| `raw_adot_i10_2016/I10-vol.csv`, `I10-mph.csv` | ADOT 5-min volume and speed per lane, 24 h | `det_num`, `date`, `lane_descr`, `H0000` … `H2355` (one column per 5 min) |
| `day_lists/holidays_2016.csv` | 12 holidays: federal (observed) + Friday after Thanksgiving + weekday after Christmas | `date`, `holiday`, `weekday` |
| `day_lists/day_list_P2.csv` | every date and whether it is used | `date_iso`, `date_raw`, `dow` (0 = Mon), `kept`, `reason` (weekend / holiday) |

## 3. Code (`02_code/scripts/`, run in this order by `run_all.py`)

| script | does | writes |
|---|---|---|
| `common.py` | all settings: window 13–23, holidays, detectors, paths | – |
| `step0_raw_to_link_performance.py` | raw 5-min lanes → 15-min link file (GP lanes only), unchanged from `07_cbi_qvdf_test` | `03_runs/step0_link_performance/link_performance.csv` |
| `step1_day_filter.py` | keeps weekdays without holidays | `link_performance_wkday.csv`, day lists |
| `qvdf_workflow.py` | the public `test.py` with `period_list = ['1300_2300']` | `03_runs/P2_wkday_1323/` |
| `data_quality.py` | data checks | `04_data_quality/DQ1–DQ5` |
| `corridor_patterns.py` | corridor speed patterns of the four detectors | `04_data_quality/corridor_patterns/` |
| `holdout_month_folds.py` | refits the public code 12 times, each time leaving one month out | `03_runs/folds/` |
| `evaluate.py` | result tables and figures | `05_compare/eval/T1–T5`, figures |
| `seasonal_analysis.py` | monthly episode statistics; one public-code fit per season | `03_runs/seasons/`, `T6–T8`, figures |

## 4. Outputs

Common column names (used in several files):

| column | meaning (unit) |
|---|---|
| `detector` / `link_id` | ADOT detector number |
| `P`, `b_congestion_duration`, `P_obs` | congestion duration of the day's episode (h); the minutes in the error tables |
| `t0`, `t2`, `t3` | onset, time of the minimum speed, clearance (clock hour) |
| `v_t2` | minimum speed (mi/h) |
| `D`, `demand` | vehicles per lane served during the episode (veh/lane) |
| `DC`, `demand_over_capacity` | D / C (h) |
| `mu` | discharge rate D / P (veh/h/lane) |
| `w` | peak delay against the cutoff speed, 60 L (1/v_t2 − 1/v_co) (min) |
| `C`, `v_c`, `k_c`, `v_f`, `m` | S3 capacity (veh/h/lane), speed at capacity (mi/h), critical density (veh/mi/lane), free-flow speed (mi/h), flatness |
| `v_co` | cutoff speed 0.7 v_f (mi/h) |
| `f_d`, `n` | duration law P = f_d (D/C)^n |
| `f_p`, `s` | speed-drop law v_co / v_t2 − 1 = f_p P^s |
| `alpha`, `beta` | VDF: mean speed = v_co / (1 + α (D/C)^β), α = 8/15 f_p f_d^s, β = n s |
| `MAE`, `RMSE`, `WAPE_pct`, `bias` | mean absolute error, root mean square error, Σ|error| / Σ|observed| × 100, mean (estimate − observed) |

### 4.1 Data quality (`04_data_quality/`)

| file | content | columns |
|---|---|---|
| `DQ1_day_list_summary.csv` | dates per month | `month`, `dates_in_raw`, `weekend`, `holiday`, `kept` |
| `DQ2_detector_coverage.csv` | data used per detector | `weekday_dates_with_data`, `removed_by_outlier_screen` (dates the code drops), `detector_days_used`, `days_with_dropped_intervals` (15-min records with volume or speed = 0), `fewest_intervals`, `intervals_per_full_day` (40), `days_in_fit_table` |
| `DQ3_outlier_screen_dates.csv` | the dates the code's outlier screen removed | `detector`, `date` |
| `DQ4_pm_bottleneck_censoring.csv` | is it a PM bottleneck; episodes cut by the window | `days`, `congested_days`, `t2_median_h`, `t2_p10_h`, `t2_p90_h`, `share_t2_15_to_19h`, `t0_median_h`, `t3_median_h`, `episodes_cut_at_13h`, `episodes_cut_at_23h` |
| `DQ5_freeflow_speed_by_month.csv` | median speed of uncongested records (density < 20) per month; a jump = sensor change | `detector`, `1` … `12` (month), `max_minus_min` |

### 4.1b Corridor speed patterns (`04_data_quality/corridor_patterns/`)

Four detectors in travel order (139 → 84 → 78 → 137), 15-min speeds, weekdays without holidays, 24 h; congested = speed < the detector's P2 cutoff 0.7 v_f. Detector 141 is not used (not in the public file, milepost unknown).

| file | content |
|---|---|
| `hour_month_speed.csv`, `hour_month_congested_share.csv` | `location` (each detector, corridor mean) × `month` × columns `0` … `23` (hour): mean speed (mi/h) / share of 15-min intervals congested |
| `typical_days.csv` | typical weekday per season |
| `fig_hour_month_speed.png`, `fig_hour_month_congested.png` | month × hour heat maps per detector and the corridor; 13:00–23:00 boxed |
| `fig_spacetime_seasons.png` | space-time speed maps (4 detectors × 24 h, 15 min): average weekday and typical day per season; detectors named with mileposts |

### 4.2 Results (`05_compare/eval/`)

**Held-out test: three ways to predict P**

12 runs. Run k fits the coefficients on all months except month k+1 (run 0 leaves out Jan, …, run 11 leaves out Dec), then predicts P on every day of the left-out month. Input series: 15 min; `volume_per_lane` = detector count per lane in the interval; `speed` smoothed over 5 intervals (public code). Columns are in `03_runs/folds/<run>/held_out_day_predictions.csv`.

| Name (files) | Time period | Equation (column names) |
|---|---|---|
| observed episode | window 13:00–23:00 | `t2` = interval of min `speed`; `t0`, `t3` = first and last interval of the run of `speed` < `v_co` (0.7 v_f) that contains `t2`; `P_obs` = `t3` − `t0` (0 if `speed` never < `v_co`) |
| `episode_volume` | `t0` to `t3` of that day | `D` = Σ `volume_per_lane` over `t0`…`t3`; `DC_episode_volume` = `D` / `C`; `P_episode_volume` = f_d · `DC_episode_volume`^n |
| `window_volume` | whole window 13:00–23:00 | `V` = Σ `volume_per_lane` over the window; `qdf_fit` = mean of `D`/`V` over congested days of the fit months, same TMC and weekday; `DC_window_volume` = `qdf_fit` · `V` / `C`; `P_window_volume` = f_d · `DC_window_volume`^n |
| `historical_average` | fit months, same TMC and weekday | `P_historical_average` = mean of `P_obs` over those days (0 on uncongested days). No model; the reference a forecast must beat |

Errors (`holdout_errors.csv`, `model` = the name): MAE of `P_<name>` − `P_obs` on congested held-out days. `episode_volume` needs `t0`, `t3` of the day itself, so it tests the fitted curve, not a forecast; `window_volume` is the forecast.
Example: run 0 fits on Feb–Dec and predicts detector 78 on Mon Jan 11, 2016 (observed P 3.75 h) as 3.9 h (`episode_volume`), 4.1 h (`window_volume`) and 4.4 h (`historical_average`).


| file | content | columns (besides the common ones) |
|---|---|---|
| `T1_episode_statistics.csv` | episodes per detector | `detector_days`, `congested_days`, `P_mean_h`, `P_p10_h`, `P_p90_h`, `DC_mean_h`, `mu_over_C_mean`, `v_t2_mean`, `fit_sample` (days used in the duration fit, P ≤ mean + 1 sd) |
| `T2_fd_parameters.csv` | S3 fit per detector | `lanes`, `length_mi`, `v_f`, `k_c`, `m`, `v_c`, `C`, `v_co`, `vc_over_vf` |
| `T3_qvdf_coefficients.csv` | QVDF coefficients; last rows min, max, mean | `f_d`, `n`, `f_p`, `s`, `alpha`, `beta` |
| `T4_parameter_summary.csv` | every parameter in one table | `parameter`, `unit`, `meaning`, `det_139` … `det_137`, `min_over_detectors`, `max_over_detectors`, `fold_range_pct_min/max` (change over the 12 month folds, % of the whole-year value) |
| `T5_errors.csv` | all errors | `evaluation`: in sample / held-out months episode volume (D from the observed episode) / window volume (D = QDF × 13–23 volume) / historical average / forward speed profile; `quantity`, `unit`, `n`, MAE … |
| `T6_monthly_episodes.csv` | episodes by month (whole-year fit) | `month`, `congested_days`, `P_mean_h`, `t0/t2/t3_median_h`, `DC_mean_h`, `mu_over_C`, `v_t2_mean`, `freeflow_speed_median`, `P_MAE_min_yearfit` |
| `T7_seasonal_parameters.csv` | S3 and QVDF parameters of each seasonal fit and of the whole year | `season` (whole year / winter = Jan, Feb, Dec / spring / summer / fall), `days`, S3 and QVDF parameters |
| `T8_seasonal_errors.csv` | P and v(t2) error on each season's days: seasonal fit vs whole-year fit | `season`, `fit`, `quantity`, `n`, `MAE`, `bias` |
| `summary.json` | checks | α/β identity residual, detector-days, congested days, lag of the code's t2 after the raw minimum speed |
| `fig_fundamental_diagrams.png` | per detector: speed–density, flow–density, speed–flow; observations, fitted points, S3 curve, C, v_c, v_co | |
| `fig_power_laws.png` | P vs D/C and v_co/v_t2 − 1 vs P (log axes), the grouped points the code fits and the fitted laws | |
| `fig_calibration_scatter.png` | observed vs QVDF P, v_t2, w (in sample) | |
| `fig_speed_profiles_wed.png` | QVDF forward speed profile vs observed mean Wednesday | |
| `fig_holdout_P.png` | held-out-month P: episode volume, window volume, historical average | |
| `fig_seasonal_monthly.png`, `fig_seasonal_parameters.png` | monthly episode statistics; parameters by season | |

### 4.3 Runs (`03_runs/`)

| folder / file | content |
|---|---|
| `step0_link_performance/link_performance.csv` | 15-min link file, all dates, 24 h: `link_id`, `lanes`, `length` (mi), `time_period` (hhmm_hhmm), `volume` (veh per 15 min, all GP lanes), `speed` (mi/h), `speed_limit`, `date`, `weekday`; `link_performance_wkday.csv` = weekdays without holidays |
| `P2_wkday_1323/` | all public-code outputs. Main ones: `fundamental_diagram_table.csv` (S3 fit); `fd_corridor_measurement_I10_training_set_per_day.csv` (one row per detector-day: observed episode `b_congestion_duration`, `benchmark_t0/t3`, `t2`, `v_t2`, `demand`, `demand_over_capacity`, and the code's estimates `est_cd`, `est_vt2`, `est_mu`, `est_v_bar`); `fd_corridor_measurement_I10_training_set.csv` (same by detector × weekday, with the fitted `f_d`, `nn` (n), `f_p`, `ss` (s), `cd_alpha`, `cd_beta`); `td_speed_…csv` (forward speed profile, 15 min); `tmc_link_performance_…csv` (forward-profile summary by detector × weekday); `output_fundamental_diagrams/` and `output_calibration…/` (the code's plots); `run.log` |
| `folds/` | `fold_0 … fold_11/` (one public-code fit per left-out month; regenerated by `run_all.py`, not kept on disk); `fold_parameters.csv` (parameters per fold); `parameter_stability.csv` (`full_data`, `fold_min`, `fold_max`, `fold_range_pct`); `holdout_errors.csv` (errors by `sample` fitting / held_out and `model` episode_volume / window_volume / historical_average); `held_out_day_predictions.csv`, `fitting_day_predictions.csv` (one row per detector-day: observed `P_obs`, `v_t2`, `D`, `V`, and predictions `P_A`, `P_B`, `P_base`, `vt2_*`, `w_*`) |
| `seasons/winter … fall/` | one public-code fit per season, same file names as `P2_wkday_1323/` |

## Results for the Nov 20 review (07_results_1124/)

| File | Content |
|---|---|
| 1_AZ_I10_Q1-Q3_overview.pdf | Q1-Q3 overview: observed episodes and N-curves, QVDF on test days, error added by the hourly data form |
| 2_AZ_I10_in_hourly_form_Q3.pdf | Q3 in detail: data degraded step by step (15 min to 1 h, counted flow to flow from speed, window length) |
| 3_PLF_definition.pdf | PLF candidates and the definition chosen: PLF1 = (V/H) / V_ph |
| 4_episode_rule_and_QDF_period.pdf | Episode rule and QDF period: decisions and sensitivity |
