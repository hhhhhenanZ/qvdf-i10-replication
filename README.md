# Phoenix I-10 QVDF replication from the raw detector files

This repository reproduces the public QVDF calibration (Zhou et al. 2022, *Multimodal Transportation* 1(2):100017) on ADOT I-10 westbound, 2016, starting from the raw ADOT 5-min lane exports.

- **Code:** the public repository `asu-trans-ai-lab/QVDF`, commit `35ba916` (main HEAD), `Supplementary_Materials/data2supply_package`. It runs **unmodified**.

## Folder structure

| folder | contents |
|---|---|
| `01_input/raw_adot_i10_2016/` | `I10-vol.csv`, `I10-mph.csv`: ADOT I-10 WB 5-min counts and speeds by lane, 2016, detectors 78, 84, 137, 139, 141 (hashes below) |
| `handoff_doc/` | learning notes: `1_pipeline_method.md` (each step, with formulas), `2_run_and_check.md` (how to run, what to check), `3_results_and_caveats.md` (interpretation, code behaviour, new cases) |
| `02_code/qvdf_public_35ba916/` | `test.py` and `data2supplymodel/` from the repository, unchanged |
| `02_code/qvdf_revised/` | new analyses that call the public code without changing it: `e12_holdout.py` (parameter stability on reserved dates, with diagnostics) |
| `02_code/scripts/` | `step0_raw_to_link_performance.py` (raw → 15-min link file), `step0_compare.py`, `compare_outputs.py`, `run_all.py` |
| `02_code/env/` | `requirements_qvdf_py311.txt`: the pinned environment the unmodified code runs in |
| `03_runs/` | *generated, not in git:* run outputs, rebuilt by the commands below |
| `03_runs/step0_link_performance/` | the rebuilt `link_performance.csv` |
| `03_runs/runA_repo_input/` | public workflow on the repository `link_performance.csv` (all outputs, figures, `run.log`) |
| `03_runs/runB_from_raw/` | public workflow on the rebuilt `link_performance.csv` |
| `03_runs/e12_holdout/` | the four fold fits (`fold_k/`) and the reserved- and fitting-day predictions |
| `04_reference_repo/data2supply_package/` | the repository's own input and output files at `35ba916` (reference) |
| `05_compare/` | reference results of the last run (kept in git so the conclusions can be read without running): step-0 comparison, file-by-file output comparison of runs A and B, parameter tables |
| `06_docs/` | `EVALUATION_SPEC.md` (the evaluation tables E1–E15), `evaluation_report.html` / `.md` (filled report) |

## Run

The code was written for pandas 1.x (it uses `DataFrame.append`, removed in pandas 2.0; the repository's `__pycache__` is CPython 3.11). Instead of patching it, run it in the pinned environment:

```
# Python 3.11
python -m venv env311
env311\Scripts\activate                     (Linux/macOS: source env311/bin/activate)
pip install -r 02_code/env/requirements_qvdf_py311.txt
python 02_code/scripts/run_all.py           (about 1–2 minutes)
```

`run_all.py` runs step 0, run A, run B and all comparisons, and rewrites `03_runs/` and `05_compare/`. Then

```
python 02_code/scripts/evaluate.py .        (tables E1–E11 and figures -> 05_compare/eval)
python 02_code/qvdf_revised/e12_holdout.py  (E12 parameter stability on reserved dates, about 1 minute -> 03_runs/e12_holdout, 05_compare/eval/E12_*)
python 02_code/scripts/build_report.py .    (06_docs/evaluation_report.html and .md)
```

On Windows with a Chinese locale, set `$env:PYTHONUTF8=1` in PowerShell first; otherwise `build_report.py` fails with a GBK `UnicodeEncodeError`.

## What the public workflow does (`test.py`)

| step | function | input → output |
|---|---|---|
| 1 | `define_demand_period(['0700_2100'])` | `link_performance.csv` → `corridor_measurement.csv` (07:00–21:00) |
| 2 | `define_corridor('I10')` | → `corridor_measurement_I10.csv`, pivots, `outlier.csv` (drops detector-days whose summed deviation of out-of-range speeds is above the 90th percentile of that detector) |
| 3 | `calibrate_fundamental_diagram` | → `fd_corridor_measurement_I10.csv`, `fundamental_diagram_table.csv` (S3: v_f, v_c, C, k_c, m) |
| 4 | `calibrate_vdf(level_of_service=0.7)` | → `..._training_set_per_day.csv` (1,275 detector-days), `..._training_set.csv` (28 detector × weekday rows; f_d, n, f_p, s, α, β) |
| 5 | `generateTimeDependentQueue` | → `td_speed_…`, `td_queue_…`, `td_speed_ratio_…`, `tmc_link_performance_…` |

`link_performance.csv` is the name of the **input** here: the 15-min detector measurements written in the GMNS link-performance layout, not an assignment output. The repository has no code that builds it from the ADOT files, so step 0 below adds that step.

## Step 0: raw ADOT files → `link_performance.csv`

`02_code/scripts/step0_raw_to_link_performance.py`. The rules were found by matching the repository file:

| item | rule |
|---|---|
| detectors | 78, 84, 137, 139 (141 is not in the public file) |
| lanes | general-purpose mainline lanes `lane1…laneN` only; HOV and ramp lanes (`entr …`, `exit …`) excluded → 78: 4, 84: 4, 137: 3, 139: 5 lanes. This explains the 4/4/3/5 lanes of the public data against the 5/5/4/6 mainline lanes in the raw files (which include the HOV lane) |
| lane-days | a lane enters a day only if it has both a volume row and a speed row that day (detector 139 has no lane2 speed on 53 days; its lane2 volume is then dropped too) |
| volume | 15-min volume = sum over lanes of the three 5-min counts (veh per 15 min, all lanes) |
| speed | per lane, mean of the non-zero 5-min speeds (0 = no reading); a lane-interval without any reading takes that lane's previous 15-min value; then the mean over lanes |
| dates | every raw date except 12/31/2016; `date_id` = 100 × month + weekday (Monday = 0) |
| link fields | length, road order, nodes, speed limit 70 as in the public file |

**Result** (`05_compare/step0_compare_summary.json`): 136,032 rows, same rows, same order. All fields are identical, including volume on every row, except speed on **2,019 rows (1.5%)**: 533 of them inside 07:00–21:00, on 14 dates (2,019 rows on 45 dates in all), all on intervals where some lanes have no speed reading. The fill rule of the original preparation for those intervals is not documented and could not be recovered exactly. Several plain rules were tried; the one above leaves the fewest differences.

## Results

**Run A: unmodified public code on the repository input** (`05_compare/runA_repo_input_vs_repo*.csv`)
- All 18 output CSVs have the same rows and columns as the repository outputs.
- Largest relative difference: 1.1 × 10⁻⁸ (fitted parameters), 7.7 × 10⁻⁶ (per-day estimates). This is floating-point noise from library versions.
- **The public workflow and its saved results are reproduced.** The code is unchanged; no pandas compatibility patch is needed.

**Run B: the same code on the rebuilt input** (`05_compare/runB_from_raw_vs_repo*.csv`, `params_table.md`)

| detector | parameters |
|---|---|
| 78, 137 | identical to the repository (≤ 1e-8) |
| 84 | f_d +0.03%, n −0.05%, f_p +0.22%, s −0.11% |
| 139 | C 1,711.0 vs 1,709.2 veh/h/lane (+0.11%), v_c +0.15%, f_d +0.53%, n −0.29%, f_p +2.6%, s −1.8% |

The differences come only from the 2,019 speed values with missing readings. Through the outlier screen (step 2), they also move 112 detector-intervals of 139 into the sample (70,325 vs 70,308 rows). **The chain from the raw ADOT files to the QVDF parameters is reproduced, with this one documented gap.**

## Facts to keep in mind

- Cutoff: `v_co = 0.7 × v_f` (49 mph; 48.74 for detector 78). The speed at capacity v_c is fitted but not used as the cutoff.
- Lanes: GP lanes only; C is per GP lane.
- Sample: 07:00–21:00, all weekdays including weekends (28 detector × weekday groups); 1,275 detector-days in the per-day table.
- The per-day errors (`est_cd`, `est_mu`, `error_cd`, …) are in `..._training_set_per_day.csv` of each run. `error_cd` is a percentage error and is `inf` on the 283 detector-days with zero observed duration (same in the repository file), so errors are reported as MAE in minutes.

## Evaluation

Read the report on GitHub: [`06_docs/evaluation_report.md`](06_docs/evaluation_report.md), with tables E1–E12 (defined in `06_docs/EVALUATION_SPEC.md`) and figures. The same report as a self-contained page is `06_docs/evaluation_report.html`; download it and open it in a browser. R1 Tables 5, 6, 7 and 8 are reproduced. E1–E11 are in-sample errors; E12 refits on part of the dates to check parameter stability.

## Possible next steps

1. Discharge measured from the 5-min counts during the episode, against μ̂ = D/P̂ (an independent check; μ̂ against D/P is algebraic).
2. A revised branch that keeps real timestamps and uses centred smoothing.
3. Cutoff sensitivity: v_co = 0.6 v_f, 0.7 v_f and v_c.
4. A prediction test with upstream detector 141 as demand for detector 139 (E12-C).

## Reference

R1: Zhou, X. et al. (2022). A meso-to-macro cross-resolution performance approach for connecting polynomial arrival queue model to volume-delay function with inflow demand-to-capacity ratio. *Multimodal Transportation* 1(2), 100017. https://www.sciencedirect.com/science/article/pii/S277258632200017X

The paper is not included in this repository; see the link above.

## Hashes (SHA-256)

| file | hash |
|---|---|
| `I10-vol.csv` | `4e0f70446c7fdda4b7b4fb8a3f2fe7f44344d9bab772bf769464e638c7be1c4f` |
| `I10-mph.csv` | `bd406ab9813878f0454d7776cac38f23ea2199acddba58dd76ebde639888371b` |
| repository `link_performance.csv` | `eab2fcde8554d9e1bf5cd428e394c644325f45e688a023d5ca50bd05bbd3ed04` |
