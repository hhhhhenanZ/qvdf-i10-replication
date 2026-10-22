"""Run the Phoenix PM test P2 from the folder root.

  python 02_code/scripts/run_all.py      (Python of 02_code/env, see README)

Steps
  0  raw ADOT files -> 03_runs/step0_link_performance/link_performance.csv (all dates, 24 h, 15 min)
  1  weekdays without holidays -> link_performance_wkday.csv, day lists in 01_input/day_lists
  2  public QVDF workflow, window 13:00-23:00 -> 03_runs/P2_wkday_1323
  3  data-quality tables -> 04_data_quality; corridor speed patterns -> 04_data_quality/corridor_patterns
  4  month-fold refits and held-out-month errors -> 03_runs/folds
  5  result tables T1-T5 and figures -> 05_compare/eval
  6  seasonal analysis (monthly episodes, one calibration per season) -> 03_runs/seasons, T6-T8
"""
import os
import shutil
import subprocess
import sys

from common import CODE, RAW, ROOT, RUN, RUNS, SCR

PY = sys.executable


def sh(args, cwd=ROOT, log=None):
    env = dict(os.environ, PYTHONPATH=CODE + os.pathsep + SCR, MPLBACKEND="Agg")
    print(">", " ".join(os.path.relpath(a, ROOT) if os.path.isabs(a) else a for a in args))
    with open(log, "w") if log else open(os.devnull, "w") as f:
        r = subprocess.run(args, cwd=cwd, env=env, stdout=f if log else None, stderr=subprocess.STDOUT if log else None)
    if r.returncode:
        sys.exit(f"step failed: {args}")


def main():
    s0 = os.path.join(RUNS, "step0_link_performance")
    os.makedirs(s0, exist_ok=True)
    sh([PY, os.path.join(SCR, "step0_raw_to_link_performance.py"),
        os.path.join(RAW, "I10-vol.csv"), os.path.join(RAW, "I10-mph.csv"), os.path.join(s0, "link_performance.csv")])
    sh([PY, os.path.join(SCR, "step1_day_filter.py")])
    shutil.rmtree(RUN, ignore_errors=True)
    os.makedirs(RUN)
    shutil.copy(os.path.join(s0, "link_performance_wkday.csv"), os.path.join(RUN, "link_performance.csv"))
    sh([PY, os.path.join(SCR, "qvdf_workflow.py")], cwd=RUN, log=os.path.join(RUN, "run.log"))
    sh([PY, os.path.join(SCR, "data_quality.py")])
    sh([PY, os.path.join(SCR, "corridor_patterns.py")])
    sh([PY, os.path.join(SCR, "holdout_month_folds.py")])
    sh([PY, os.path.join(SCR, "evaluate.py")])
    sh([PY, os.path.join(SCR, "seasonal_analysis.py")])
    print("done")


if __name__ == "__main__":
    main()
