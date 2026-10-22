# 2. Running the replication and checking the results

This document explains how to run the replication from the raw data, why it is split into Step 0, run A and run B, and which numbers to check afterwards. The method itself is described in `1_pipeline_method.md`.

---

## Folder layout

| folder | contents |
|---|---|
| `01_input/raw_adot_i10_2016/` | raw ADOT 5-min files `I10-vol.csv`, `I10-mph.csv` (do not edit) |
| `02_code/qvdf_public_35ba916/` | public QVDF code at commit `35ba916`, unchanged (do not edit) |
| `02_code/scripts/` | our scripts: Step 0, comparisons, evaluation, report |
| `02_code/env/` | `requirements_qvdf_py311.txt`, the pinned environment |
| `03_runs/` | outputs of Step 0, run A, run B (rewritten on every run) |
| `04_reference_repo/data2supply_package/` | the repository's own input and outputs at `35ba916` (reference) |
| `05_compare/` | comparison files; `eval/` holds the evaluation tables E1–E11 and figures |
| `06_docs/` | R1 paper, `EVALUATION_SPEC.md`, `evaluation_report.html` / `.md` |

---

## Verification design: why Step 0, run A and run B

The chain from raw data to the published parameters has two links that can fail:

```
raw ADOT data ──[link 1: preprocessing]──▶ link_performance.csv ──[link 2: QVDF code]──▶ parameters, R1 Tables 5–8
```

If you run the whole chain at once and the result differs from the paper, you cannot tell which link caused it. The replication therefore tests each link separately.

| test | input | code | tests | compared with |
|---|---|---|---|---|
| **Step 0** | raw ADOT files | our preprocessing (`step0_raw_to_link_performance.py`) | link 1 | the repository `link_performance.csv`, row by row |
| **Run A** | the repository `link_performance.csv` | public code, unchanged | link 2 only | the repository outputs, file by file; R1 Tables 5–8 |
| **Run B** | the Step 0 `link_performance.csv` | the same public code | links 1 + 2 | the repository outputs |

**Runs A and B differ only in the input file.** Any difference between them therefore comes from the Step 0 input alone, which means from the 2,019 speed values that Step 0 could not reproduce.

Run A answers: does the public code produce the published results? Step 0 and run B answer: can the chain be rebuilt from public raw data, and how much does the remaining preprocessing gap matter?

---

## Environment (once)

The public code uses `DataFrame.append`, which was removed in pandas 2.0. Instead of patching the code, run it in a pinned Python 3.11 environment.

```powershell
# from the folder root (07_cbi_qvdf_test)
py -3.11 -m venv env311                     # or: conda create -n qvdf311 python=3.11
.\env311\Scripts\Activate.ps1               # Linux/macOS: source env311/bin/activate
pip install -r 02_code\env\requirements_qvdf_py311.txt
python -c "import sys,pandas,scipy;print(sys.version.split()[0],pandas.__version__,scipy.__version__)"
# expected: 3.11.x 1.5.3 1.10.1
```

If PowerShell refuses to run `Activate.ps1`, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` first.

## Run

```powershell
$env:PYTHONUTF8=1                            # Windows only, see "Known run problems"
python 02_code\scripts\run_all.py            # Step 0, run A, run B, comparisons   ~1 min
python 02_code\scripts\evaluate.py .         # tables E1–E11 and figures           seconds
python 02_code\scripts\build_report.py .     # evaluation_report.html / .md         seconds
```

| script | does | writes |
|---|---|---|
| `run_all.py` | 1. Step 0: raw → `link_performance.csv`, then `step0_compare.py`<br>2. Run A and run B: copies the input into a fresh folder and runs the public `test.py` there (the code is found through `PYTHONPATH`, never copied or edited)<br>3. `compare_outputs.py`: every output CSV against the repository, aligned by row position | `03_runs/`, `05_compare/` |
| `evaluate.py` | builds tables E1–E11 from the runs and the R1 values typed in at the top of the script | `05_compare/eval/` |
| `build_report.py` | assembles all tables into one report | `06_docs/evaluation_report.*` |

`run_all.py` deletes and rewrites `03_runs/` and `05_compare/`. Copy them first if you want to compare with an earlier run.

### Known run problems

| problem | cause | fix |
|---|---|---|
| `AttributeError: 'DataFrame' object has no attribute 'append'` | pandas ≥ 2.0 | use the pinned environment |
| `UnicodeEncodeError: 'gbk' codec …` in `build_report.py` | the script opens files without `encoding=`; on Chinese-locale Windows the default is GBK | set `$env:PYTHONUTF8=1` before running |
| byte-level differences between two runs | line endings (CRLF / LF) and floating-point noise from the platform | compare numerically, not with `diff` |

---

## Checklist: what to look at after a run

Tolerances: "exact" means identical values; "noise" means relative difference below about 1e-5, which comes from library and platform differences; "rounding" means within the number of decimals printed in R1.

### Step 0 (`05_compare/step0_compare_summary.json`, report E2)

| check | expected | tolerance |
|---|---|---|
| `rows_new` = `rows_ref`, `same_row_order` | 136,032, true | exact |
| `rows_differ_volume` | 0 | exact |
| `rows_differ_speed` | 2,019 (1.5%); 533 inside 07:00–21:00 on 14 dates | exact |
| all other `rows_differ_*` | 0 | exact |

### Run A (`05_compare/runA_repo_input_vs_repo.csv`, report E3)

| check | expected | tolerance |
|---|---|---|
| all 18 output CSVs: same rows and columns as the repository | yes | exact |
| largest relative difference | ≤ 1e-5 (7.7e-6 on the reference machine, 4.4e-6 on another) | noise |

### Run B (`05_compare/runB_from_raw_vs_repo_params.csv`, `params_table.md`, report E4/E7)

| check | expected |
|---|---|
| detectors 78, 137 | parameters identical to the repository |
| detector 84 | within 0.3% (f_p +0.22%) |
| detector 139 | within 2.6% (C 1,711.0 vs 1,709.2; f_p +2.6%; s −1.4%) |
| rows after the outlier screen | 70,325 (run A: 70,308) |

### Against the paper (report E4, E6, E7, E7b)

| table | key values (run A) | tolerance |
|---|---|---|
| R1 Table 5 (E4) | C = 1,709.2 / 1,816.5 / 1,586.6 / 1,380.6 veh/h/lane (139 / 84 / 78 / 137); largest gap 0.050 | rounding |
| R1 Table 6 (E6) | 1,275 detector-days, 992 with P > 0, mean P 4.48 h | rounding |
| R1 Table 7 (E7) | e.g. detector 139: f_d 1.431, n 1.057, f_p 0.353, s 1.144, α 0.284, β 1.209; largest gap 0.005 | rounding |
| R1 Table 8 (E7b) | 28 detector × weekday rows; D/C, P, v(t2), v̄ within ±0.005; γ within 0.1% | rounding |
| identity (E10) | α = (8/15) f_p f_d^s and β = n s hold to ~1e-16 | exact |

### Calibration errors (report E8, E9; in sample)

| quantity, all 992 P > 0 days | MAE | RMSE | WAPE |
|---|---|---|---|
| congestion duration P | 26.507 min | 38.289 min | 9.86% |
| minimum speed v(t2) | 4.702 mi/h | 6.913 mi/h | 27.41% |
| discharge μ | 114.381 veh/h/lane | 197.375 | 10.98% |
| peak delay w(t2) | 1.483 min | 2.124 min | 41.75% |

E9 subgroup: on the 885 complete days (all 56 intervals present), μ MAE is 97.23 and P MAE is 23.89 min.

### Report summary

Open `06_docs/evaluation_report.html`. In the summary table, every reproduction row (run A, Step 0, run B, R1 Tables 5–8) should read Reproduced, Reproduced with a gap, or Close.
