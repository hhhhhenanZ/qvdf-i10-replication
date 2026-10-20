# Evaluation tables for the Phoenix I-10 QVDF replication

Purpose: a fixed set of tables that check the replication against the reference paper R1 (Zhou et al. 2022, *Multimodal Transportation* 1(2):100017, https://www.sciencedirect.com/science/article/pii/S277258632200017X). The same tables are later filled for the revised branch (real timestamps, hold-out dates).

- Script: `02_code/scripts/evaluate.py` writes the tables to `05_compare/eval/`.
- Report: `02_code/scripts/build_report.py` writes `06_docs/evaluation_report.md` and `06_docs/evaluation_report.html`.

**Conventions**
- **Runs.** "run A" = public code on the repository input; "run B" = public code on the input rebuilt from the raw ADOT files.
- **Population.** Unless stated, errors use the detector-days with observed congestion duration P > 0 (992 records).
- **Error measures.** MAE = mean absolute error; RMSE = root mean squared error; WAPE = 100 × Σ|error| / Σ|reference|; bias = mean(estimate − reference). Percentage errors on single records are not used, because P = 0 makes them infinite.
- **Evidence type** of every compared quantity:
  - **independent:** the reference does not enter the estimate;
  - **algebraic:** the residual is an identity of another residual;
  - **derived:** the reference is computed from the same speed series;
  - **reproduction:** the same code and data, so the check is of the code itself.

## Tables

| ID | Table | What is compared | Columns | Reference | Evidence type | Pass rule |
|---|---|---|---|---|---|---|
| E1 | Data coverage by detector | lanes, length, dates at each filtering step, incomplete days | detector; R1 road order, milepost, GP lanes, length; data GP lanes; raw lane rows; raw dates; dates in `link_performance.csv`; dates after the outlier screen; detector-days in the fit table; days with < 56 intervals; smallest number of intervals | R1 Table 4, Table 6 (valid days) | reproduction | lanes and lengths equal R1; detector-days equal R1 Table 6 |
| E2 | Raw files → `link_performance.csv` | the rebuilt 15-min input against the repository input | rows; keys and order; rows differing in volume, in speed (all and 07:00–21:00); max speed difference; other fields | repository `link_performance.csv` | reproduction | volume identical; speed differences only on intervals with missing readings, counted and located |
| E3 | Code reproduction | all 18 output CSVs of runs A and B | file; rows (repository / run); same columns; max relative difference A, B | repository outputs at `35ba916` | reproduction | run A ≤ 1e-6 relative |
| E4 | Fundamental diagram | C, v_c, k_c, v_f, m per detector | detector; parameter; R1 Table 5; repository; run A; run B; A − R1; B vs A (%) | R1 Table 5 | reproduction | A − R1 within the rounding of R1 |
| E5 | Cutoff and speed definitions | the cutoff used in the code against the paper's wording | detector; R1 text cutoff (49 mph); R1 Table 5 "speed at capacity as cut-off speed"; code v_f; code cutoff 0.7 v_f; code v_c | R1 §5.1.3, Table 5 | definition check | the cutoff in use is stated once, with its source |
| E6 | Congestion statistics | valid days, days with P > 0, share, mean P | detector or total; run; valid days; P > 0 days; share; mean P (h); the same four values from R1 | R1 Table 6 | reproduction | equal to R1 rounding |
| E7 | QVDF coefficients | f_d, n, f_p, s, α, β | detector; parameter; R1 Table 7; repository; run A; run B; A − R1; B vs A (%); identity α = (8/15) f_p f_d^s, β = n s | R1 Table 7 | reproduction | A − R1 within rounding; identity holds |
| E8 | Calibration diagnostics (in sample) | P, v(t2), μ, w(t2), mean congested speed: detector-derived against QVDF | detector or all; quantity; unit; n; MAE; RMSE; WAPE; bias | – | P: independent of the estimate but in sample; v(t2): in sample; μ: **algebraic** (μ̂/μ = P_obs/P̂); w(t2): **derived** from smoothed speed; mean speed: different definitions on the two sides | each row labelled by evidence type |
| E9 | Subgroup diagnostics | the same parameters on three populations | population (all P > 0; all 56 intervals present; complete and not touching 07:00/21:00); n; P MAE; μ MAE, WAPE; w MAE, WAPE | – | as E8 | shows the effect of incomplete days |
| E10 | Anomalies and code behaviour | counts of known code behaviour | fit sample size; incomplete days; boundary-touching records; μ̂ > C records; detector 84 on 2016-05-08; `inf` error rows; α, β identity | – | audit | every count explained |
| E7b | R1 Table 8 weekday profiles | mean D/C, P, v(t2), v̄ and inflow curvature γ by detector × weekday | detector; weekday; R1 and run A for each | R1 Table 8 | reproduction | within the rounding of R1 |
| E11 | One detector-day trace | inputs, episode times, outputs for one day, side by side, plus the speed and flow profile | group; quantity; unit; detector-derived; QVDF; evidence type | – | as E8 | complete trace with the 15-min profile, smoothed profile, cutoff and episode window |

## Tables for the next steps (empty until those runs exist)

| ID | Table | What is compared | Needs |
|---|---|---|---|
| E12 | Parameter stability on reserved dates (**done**, `02_code/qvdf_revised/e12_holdout.py`) | 4 folds by week of month; refit on fitting days; errors of P, v(t2), w(t2) on fitting against reserved days with episode demand; parameter range across folds. Diagnostics on the same days: QDF × period volume and the weekday mean (show that bottleneck counts cannot supply demand), congestion occurrence (no uncongested state). Not a prediction test | done |
| E12-C | Prediction with demand independent of the queue | upstream detector 141 flow as arrivals to 139 on days 141 is uncongested; P at 139 from that D/C | raw 5-min data of 141 (available) |
| E13 | Discharge from counts | measured 5-min discharge during the queue against C and against μ̂, with the detector location and state stated | 5-min counts, episode times with real timestamps |
| E14 | Timestamp and smoothing sensitivity | P, t0, t3 with real timestamps against list positions; centred against trailing 5-interval smoothing | revised branch |
| E15 | Cutoff sensitivity | f_d, n, f_p, s and the E8 errors with v_co = 0.6, 0.7 v_f and v_c | rerun with level_of_service changed |

## Report layout (`evaluation_report.html`)

1. Summary: verdict per check (reproduced / differs / open).
2. Method: pipeline steps with formulas, inputs and outputs.
3. Inputs: E1, E2.
4. Reproduction: E3, and E4–E7 against R1.
5. Calibration diagnostics: E8 with the four scatter plots, E9.
6. Evidence types: which comparisons are independent.
7. Detector-day trace: E11 with the profile figure.
8. Audit findings: E10 and the code behaviour list.
9. Parameter stability on reserved dates: E12.
