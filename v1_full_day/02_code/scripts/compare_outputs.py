"""Compare every CSV output of a run folder with the repository reference outputs.

Usage: python compare_outputs.py <run_dir> <reference_dir> <out_csv>
For each CSV present in both folders: rows, columns, and for numeric columns the
maximum absolute and relative difference (rows aligned by position).
Also writes <out_csv>_params.csv: the fitted parameters per link (fundamental diagram
and QVDF coefficients) side by side.
"""
import os
import sys

import numpy as np
import pandas as pd

PARAM_FILE = "fd_corridor_measurement_I10_training_set.csv"


def compare(run_dir, ref_dir, out_csv):
    rows = []
    for f in sorted(os.listdir(ref_dir)):
        if not f.endswith(".csv") or not os.path.exists(os.path.join(run_dir, f)):
            continue
        a = pd.read_csv(os.path.join(ref_dir, f), low_memory=False)
        b = pd.read_csv(os.path.join(run_dir, f), low_memory=False)
        r = {"file": f, "rows_ref": len(a), "rows_run": len(b), "cols_ref": a.shape[1], "cols_run": b.shape[1],
             "same_columns": list(a.columns) == list(b.columns)}
        if len(a) == len(b):
            mabs, mrel, worst, nonnum_diff = 0.0, 0.0, "", 0
            for c in a.columns.intersection(b.columns):
                x, y = a[c], b[c]
                if pd.api.types.is_numeric_dtype(x) and pd.api.types.is_numeric_dtype(y):
                    d = (x - y).abs()
                    rel = d / x.abs().where(x.abs() > 1e-12)
                    if d.max() > mabs:
                        mabs, worst = float(d.max()), c
                    mrel = max(mrel, float(np.nan_to_num(rel.max())))
                else:
                    nonnum_diff += int((x.astype(str) != y.astype(str)).sum())
            r.update(max_abs_diff=mabs, max_rel_diff=mrel, worst_column=worst, text_cells_differ=nonnum_diff)
        rows.append(r)
    out = pd.DataFrame(rows)
    out.to_csv(out_csv, index=False)
    print(out.to_string())
    return out


def params(run_dir, ref_dir, out_csv):
    keep = ["link_id", "lanes", "free_flow_speed", "critical_speed", "cut_off_speed", "ultimate_capacity",
            "critical_density", "flatness_of_curve", "f_d", "nn", "f_p", "ss", "cd_alpha", "cd_beta"]
    a = pd.read_csv(os.path.join(ref_dir, PARAM_FILE))
    b = pd.read_csv(os.path.join(run_dir, PARAM_FILE))
    keep = [k for k in keep if k in a.columns]
    pa = a[keep].drop_duplicates("link_id").set_index("link_id")
    pb = b[keep].drop_duplicates("link_id").set_index("link_id")
    t = pa.join(pb, lsuffix="_ref", rsuffix="_run")
    t.to_csv(out_csv.replace(".csv", "_params.csv"))
    print(t.T.to_string())


if __name__ == "__main__":
    compare(*sys.argv[1:4])
    params(*sys.argv[1:4])
