"""Compare the rebuilt link_performance.csv with the repository file, row by row.

Usage: python step0_compare.py <rebuilt.csv> <repository link_performance.csv> <out_dir>
Writes step0_compare_summary.json and step0_mismatches.csv (empty when identical).
"""
import json
import os
import sys

import numpy as np
import pandas as pd

KEY = ["link_id", "date", "time_period"]


def main(new_file, ref_file, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    n = pd.read_csv(new_file)
    r = pd.read_csv(ref_file)
    m = r.merge(n, on=KEY, how="outer", suffixes=("_ref", "_new"), indicator=True)
    res = {"rows_ref": len(r), "rows_new": len(n), "only_ref": int((m._merge == "left_only").sum()),
           "only_new": int((m._merge == "right_only").sum()), "same_row_order": bool(
               (r[KEY].values == n[KEY].values).all()) if len(r) == len(n) else False}
    b = m[m._merge == "both"]
    bad = pd.Series(False, index=b.index)
    for c in [c for c in r.columns if c not in KEY]:
        x, y = b[c + "_ref"], b[c + "_new"]
        if pd.api.types.is_numeric_dtype(x) and pd.api.types.is_numeric_dtype(y):
            d = (x - y).abs()
            diff = ~np.isclose(x, y, rtol=0, atol=1e-6, equal_nan=True)
            res[f"max_abs_diff_{c}"] = float(d.max())
        else:
            diff = x.astype(str) != y.astype(str)
        res[f"rows_differ_{c}"] = int(diff.sum())
        bad |= diff
    b[bad].to_csv(os.path.join(out_dir, "step0_mismatches.csv"), index=False)
    res["rows_any_difference"] = int(bad.sum())
    res["identical"] = res["only_ref"] == 0 and res["only_new"] == 0 and res["rows_any_difference"] == 0
    json.dump(res, open(os.path.join(out_dir, "step0_compare_summary.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:4])
