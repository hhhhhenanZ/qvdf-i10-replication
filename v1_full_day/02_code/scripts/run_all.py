"""Run the whole Phoenix I-10 replication from the folder root.

  python 02_code/scripts/run_all.py            (run with the Python of 02_code/env, see README)

Steps
  0  raw ADOT files -> 03_runs/step0_link_performance/link_performance.csv, compared with the repository file
  A  public QVDF workflow (test.py, unmodified) on the repository link_performance.csv -> 03_runs/runA_repo_input
  B  the same workflow on the rebuilt link_performance.csv                              -> 03_runs/runB_from_raw
  C  every output CSV of A and B compared with 04_reference_repo                       -> 05_compare
"""
import os
import shutil
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CODE = os.path.join(ROOT, "02_code", "qvdf_public_35ba916")
SCR = os.path.join(ROOT, "02_code", "scripts")
RAW = os.path.join(ROOT, "01_input", "raw_adot_i10_2016")
REF = os.path.join(ROOT, "04_reference_repo", "data2supply_package")
RUNS = os.path.join(ROOT, "03_runs")
CMP = os.path.join(ROOT, "05_compare")
PY = sys.executable


def sh(args, cwd=ROOT, log=None):
    env = dict(os.environ, PYTHONPATH=CODE, MPLBACKEND="Agg")
    print(">", " ".join(args), "(in", os.path.relpath(cwd, ROOT) + ")")
    with open(log, "w") if log else open(os.devnull, "w") as f:
        r = subprocess.run(args, cwd=cwd, env=env, stdout=f if log else None, stderr=subprocess.STDOUT if log else None)
    if r.returncode:
        sys.exit(f"step failed: {args}")


def workflow(name, link_performance):
    d = os.path.join(RUNS, name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    shutil.copy(link_performance, os.path.join(d, "link_performance.csv"))
    sh([PY, os.path.join(CODE, "test.py")], cwd=d, log=os.path.join(d, "run.log"))
    sh([PY, os.path.join(SCR, "compare_outputs.py"), d, REF, os.path.join(CMP, f"{name}_vs_repo.csv")])


def main():
    os.makedirs(CMP, exist_ok=True)
    s0 = os.path.join(RUNS, "step0_link_performance")
    os.makedirs(s0, exist_ok=True)
    lp = os.path.join(s0, "link_performance.csv")
    sh([PY, os.path.join(SCR, "step0_raw_to_link_performance.py"),
        os.path.join(RAW, "I10-vol.csv"), os.path.join(RAW, "I10-mph.csv"), lp])
    sh([PY, os.path.join(SCR, "step0_compare.py"), lp, os.path.join(REF, "link_performance.csv"), CMP])
    workflow("runA_repo_input", os.path.join(REF, "link_performance.csv"))
    workflow("runB_from_raw", lp)
    print("done")


if __name__ == "__main__":
    main()
