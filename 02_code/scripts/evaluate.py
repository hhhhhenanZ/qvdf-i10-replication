"""Evaluation tables E1-E11 for the Phoenix I-10 QVDF replication (see 06_docs/EVALUATION_SPEC.md).

Usage: python evaluate.py <folder root>
Reads 03_runs/runA_repo_input, 03_runs/runB_from_raw, 04_reference_repo, 05_compare and the
published values of R1 (Zhou et al. 2022, Tables 4-7, typed in below from the paper;
https://www.sciencedirect.com/science/article/pii/S277258632200017X).
Writes 05_compare/eval/E*.csv, eval_summary.json and figures fig_*.png.
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
RUNA = os.path.join(ROOT, "03_runs", "runA_repo_input")
RUNB = os.path.join(ROOT, "03_runs", "runB_from_raw")
REF = os.path.join(ROOT, "04_reference_repo", "data2supply_package")
RAW = os.path.join(ROOT, "01_input", "raw_adot_i10_2016")
OUT = os.path.join(ROOT, "05_compare", "eval")
os.makedirs(OUT, exist_ok=True)
DETS = [139, 84, 78, 137]                        # R1 road order 1-4
PERDAY = "fd_corridor_measurement_I10_training_set_per_day.csv"
AVG = "fd_corridor_measurement_I10_training_set.csv"
BLUE, ORANGE, AQUA, GREY, INK = "#2a78d6", "#eb6834", "#1baf7a", "#8e8d88", "#1d1d1b"

# ---- published values, R1 (Multimodal Transportation 1 (2022) 100017) ----
R1_T4 = {139: dict(road_order=1, milepost=146.823, lanes=5, length=1.11),
         84: dict(road_order=2, milepost=145.681, lanes=4, length=1.14),
         78: dict(road_order=3, milepost=144.641, lanes=4, length=1.04),
         137: dict(road_order=4, milepost=143.346, lanes=3, length=1.30)}
R1_T5 = {139: dict(C=1709.2, v_c=51.6, k_c=33.1, v_f=70.0, m=4.5),
         84: dict(C=1816.5, v_c=53.4, k_c=34.0, v_f=70.0, m=5.1),
         78: dict(C=1586.6, v_c=55.9, k_c=28.4, v_f=69.6, m=6.3),
         137: dict(C=1380.6, v_c=50.0, k_c=27.6, v_f=70.0, m=4.1)}
R1_T6 = {139: dict(days=300, pos=239, share=0.80, avgP=4.52), 84: dict(days=325, pos=255, share=0.78, avgP=4.77),
         78: dict(days=325, pos=263, share=0.81, avgP=4.63), 137: dict(days=325, pos=235, share=0.72, avgP=3.96)}
R1_T6_TOTAL = dict(days=1275, pos=992, share=0.78, avgP=4.48)
R1_T7 = {139: dict(f_d=1.43, n=1.06, f_p=0.35, s=1.14, alpha=0.28, beta=1.21),
         84: dict(f_d=1.37, n=1.14, f_p=0.23, s=1.64, alpha=0.21, beta=1.87),
         78: dict(f_d=1.13, n=1.22, f_p=0.11, s=2.10, alpha=0.07, beta=2.55),
         137: dict(f_d=1.73, n=1.02, f_p=0.21, s=1.71, alpha=0.29, beta=1.75)}
# R1 Table 8: mean D/C, mean P (h), mean v_t2, mean v_bar (mi/h), gamma, by detector and day of week
WD = {"Monday": 0, "Tuesday": 1, "Wednesday": 2, "Thursday": 3, "Friday": 4, "Saturday": 5, "Sunday": 6}
R1_T8 = {
    139: {"Friday": (3.82, 5.90, 13.27, 20.12, 3.56), "Thursday": (3.19, 4.87, 15.50, 22.76, 6.21), "Wednesday": (3.06, 4.67, 16.03, 23.36, 7.04),
          "Tuesday": (2.74, 4.16, 17.49, 24.99, 9.88), "Monday": (2.25, 3.38, 20.25, 27.89, 18.09), "Saturday": (1.69, 2.49, 24.49, 31.95, 44.00),
          "Sunday": (0.65, 0.91, 37.21, 41.92, 819.45)},
    84: {"Friday": (3.75, 6.16, 8.78, 14.23, 5.26), "Wednesday": (3.04, 4.85, 11.97, 18.49, 9.52), "Thursday": (3.03, 4.83, 12.03, 18.57, 9.62),
         "Tuesday": (2.92, 4.63, 12.67, 19.38, 10.69), "Monday": (2.79, 4.39, 13.49, 20.39, 12.16), "Saturday": (1.07, 1.48, 34.00, 39.67, 180.60),
         "Sunday": (0.71, 0.93, 40.69, 44.19, 577.90)},
    78: {"Friday": (3.86, 5.83, 9.12, 14.70, 5.39), "Thursday": (3.44, 5.07, 11.50, 17.88, 7.22), "Wednesday": (3.42, 5.03, 11.65, 18.07, 7.34),
         "Tuesday": (3.20, 4.65, 13.18, 19.98, 8.64), "Monday": (3.07, 4.42, 14.23, 21.25, 9.60), "Saturday": (1.22, 1.43, 39.68, 43.45, 99.69),
         "Sunday": (0.70, 0.73, 46.19, 47.35, 406.85)},
    137: {"Friday": (2.64, 4.65, 12.49, 19.15, 8.32), "Thursday": (2.33, 4.09, 14.64, 21.76, 11.17), "Wednesday": (2.29, 4.02, 14.96, 22.14, 11.65),
          "Monday": (2.11, 3.70, 16.44, 23.83, 14.05), "Tuesday": (2.08, 3.64, 16.77, 24.20, 14.62), "Saturday": (0.73, 1.25, 37.49, 42.11, 172.74),
          "Sunday": (0.56, 0.95, 41.05, 44.41, 321.08)}}
R1_CUTOFF_TEXT = 49.0   # Section 5.1.3: 70% of 70 mph


def err(ref, est):
    e = est - ref
    return float(np.mean(np.abs(e))), float(np.sqrt(np.mean(e ** 2))), float(np.sum(np.abs(e)) / np.sum(np.abs(ref)) * 100), float(np.mean(e))


def first(df, cols):
    return df.drop_duplicates("link_id").set_index("link_id")[cols]


def per_day(run):
    d = pd.read_csv(os.path.join(run, PERDAY))
    d["P_obs"] = d.b_congestion_duration
    d["w_ref"] = 60 * d.length * (1 / d.v_t2 - 1 / d.cut_off_speed)
    d["w_est"] = 60 * d.length * (1 / d.est_vt2 - 1 / d.cut_off_speed)
    return d


def intervals(run):
    fd = pd.read_csv(os.path.join(run, "fd_corridor_measurement_I10.csv"), usecols=["link_id", "date"])
    return fd.groupby(["link_id", "date"]).size().rename("n_intervals").reset_index()


def main():
    S = {}
    A, B = per_day(RUNA), per_day(RUNB)
    nA = intervals(RUNA)
    A = A.merge(nA, on=["link_id", "date"], how="left")
    A["complete"] = A.n_intervals == 56
    A["boundary"] = (A.benchmark_t0 == "07:00") | (A.benchmark_t3 == "21:00")
    pos = A[A.P_obs > 0].copy()

    # E1 data coverage
    raw = pd.read_csv(os.path.join(RAW, "I10-vol.csv"), usecols=["det_num", "date", "lane_descr"])
    lp = pd.read_csv(os.path.join(REF, "link_performance.csv"), usecols=["link_id", "date", "lanes", "length"])
    cm = pd.read_csv(os.path.join(RUNA, "corridor_measurement_I10.csv"), usecols=["link_id", "date"])
    rows = []
    for k in DETS:
        r = raw[raw.det_num == k]
        g = A[A.link_id == k]
        rows.append(dict(detector=k, R1_road_order=R1_T4[k]["road_order"], R1_milepost=R1_T4[k]["milepost"],
                         R1_GP_lanes=R1_T4[k]["lanes"], data_GP_lanes=int(lp[lp.link_id == k].lanes.iloc[0]),
                         raw_lane_rows=", ".join(sorted(r.lane_descr.unique())),
                         R1_length_mi=R1_T4[k]["length"], data_length_mi=float(lp[lp.link_id == k].length.iloc[0]),
                         raw_dates=r.date.nunique(), link_performance_dates=lp[lp.link_id == k].date.nunique(),
                         dates_after_outlier_screen=cm[cm.link_id == k].date.nunique(), detector_days_in_fit_table=len(g),
                         incomplete_days=int((~g.complete).sum()), min_intervals=int(g.n_intervals.min())))
    E1 = pd.DataFrame(rows)
    E1.to_csv(os.path.join(OUT, "E1_data_coverage.csv"), index=False)

    # E2 step-0 reproduction and E3 code reproduction (from 05_compare)
    s0 = json.load(open(os.path.join(ROOT, "05_compare", "step0_compare_summary.json")))
    mm = pd.read_csv(os.path.join(ROOT, "05_compare", "step0_mismatches.csv"))
    inwin = mm.time_period.str[:4].between("0700", "2045")
    E2 = pd.DataFrame([dict(item="rows (reference / rebuilt)", value=f"{s0['rows_ref']:,} / {s0['rows_new']:,}"),
                       dict(item="same keys and order", value=str(s0["same_row_order"] and s0["only_ref"] == 0 and s0["only_new"] == 0)),
                       dict(item="volume rows that differ", value=str(s0["rows_differ_volume"])),
                       dict(item="speed rows that differ", value=f"{s0['rows_differ_speed']:,} ({s0['rows_differ_speed'] / s0['rows_ref'] * 100:.1f}%)"),
                       dict(item="  of which inside 07:00-21:00", value=f"{int(inwin.sum())} on {mm[inwin].date.nunique()} dates"),
                       dict(item="  by detector", value=", ".join(f"{k}: {v}" for k, v in mm.groupby("link_id").size().items())),
                       dict(item="max speed difference (mi/h)", value=f"{s0['max_abs_diff_speed']:.1f}"),
                       dict(item="other fields that differ", value=str(sum(v for k, v in s0.items() if k.startswith("rows_differ_") and k not in ("rows_differ_speed", "rows_differ_volume"))))])
    E2.to_csv(os.path.join(OUT, "E2_step0_reproduction.csv"), index=False)
    E3 = pd.read_csv(os.path.join(ROOT, "05_compare", "runA_repo_input_vs_repo.csv"))
    E3b = pd.read_csv(os.path.join(ROOT, "05_compare", "runB_from_raw_vs_repo.csv"))
    E3 = E3[["file", "rows_ref", "rows_run", "same_columns", "max_rel_diff"]].merge(
        E3b[["file", "rows_run", "max_rel_diff"]], on="file", suffixes=("_A", "_B"))
    E3.to_csv(os.path.join(OUT, "E3_code_reproduction.csv"), index=False)

    # E4 FD parameters, E5 cutoff, E7 QVDF coefficients
    fdc = ["ultimate_capacity", "critical_speed", "critical_density", "free_flow_speed", "flatness_of_curve", "cut_off_speed"]
    qc = ["f_d", "nn", "f_p", "ss", "cd_alpha", "cd_beta"]
    pa = first(pd.read_csv(os.path.join(RUNA, AVG)), fdc + qc)
    pb = first(pd.read_csv(os.path.join(RUNB, AVG)), fdc + qc)
    pr = first(pd.read_csv(os.path.join(REF, AVG)), fdc + qc)
    rows = []
    for k in DETS:
        for lab, col, r1 in [("C (veh/h/lane)", "ultimate_capacity", "C"), ("v_c speed at capacity (mi/h)", "critical_speed", "v_c"),
                             ("k_c critical density (veh/mi/lane)", "critical_density", "k_c"), ("v_f free-flow speed (mi/h)", "free_flow_speed", "v_f"),
                             ("m flatness / flow inertia", "flatness_of_curve", "m")]:
            rows.append(dict(detector=k, parameter=lab, R1_table5=R1_T5[k][r1], repository=pr.loc[k, col], run_A=pa.loc[k, col], run_B=pb.loc[k, col]))
    E4 = pd.DataFrame(rows)
    E4["A_minus_R1"] = E4.run_A - E4.R1_table5
    E4["B_vs_A_pct"] = (E4.run_B - E4.run_A) / E4.run_A * 100
    E4.to_csv(os.path.join(OUT, "E4_fd_parameters.csv"), index=False)
    E5 = pd.DataFrame([dict(detector=k, R1_text_cutoff=R1_CUTOFF_TEXT, R1_table5_speed_at_capacity_labelled_cutoff=R1_T5[k]["v_c"],
                            code_v_f=pa.loc[k, "free_flow_speed"], code_cutoff_0p7_vf=pa.loc[k, "cut_off_speed"],
                            code_speed_at_capacity=pa.loc[k, "critical_speed"]) for k in DETS])
    E5.to_csv(os.path.join(OUT, "E5_cutoff_definitions.csv"), index=False)
    rows = []
    for k in DETS:
        for lab, col, r1 in [("f_d", "f_d", "f_d"), ("n", "nn", "n"), ("f_p", "f_p", "f_p"), ("s", "ss", "s"),
                             ("alpha", "cd_alpha", "alpha"), ("beta", "cd_beta", "beta")]:
            rows.append(dict(detector=k, parameter=lab, R1_table7=R1_T7[k][r1], repository=pr.loc[k, col], run_A=pa.loc[k, col], run_B=pb.loc[k, col]))
    E7 = pd.DataFrame(rows)
    E7["A_minus_R1"] = E7.run_A - E7.R1_table7
    E7["B_vs_A_pct"] = (E7.run_B - E7.run_A) / E7.run_A * 100
    E7.to_csv(os.path.join(OUT, "E7_qvdf_coefficients.csv"), index=False)
    # alpha = theta f_p f_d^s check with theta = 8/15
    chk = (8 / 15 * pa.f_p * pa.f_d ** pa.ss - pa.cd_alpha).abs().max(), (pa.nn * pa.ss - pa.cd_beta).abs().max()
    S["alpha_beta_identity_max_abs"] = [float(chk[0]), float(chk[1])]

    # E6 congestion statistics
    rows = []
    for k in DETS + ["total"]:
        for name, d in [("run_A", A), ("run_B", B)]:
            g = d if k == "total" else d[d.link_id == k]
            p = g[g.P_obs > 0]
            r1 = R1_T6_TOTAL if k == "total" else R1_T6[k]
            rows.append(dict(detector=k, source=name, valid_days=len(g), days_P_pos=len(p), share=len(p) / len(g),
                             avg_P_h=p.P_obs.mean(), R1_valid_days=r1["days"], R1_days_P_pos=r1["pos"], R1_share=r1["share"], R1_avg_P_h=r1["avgP"]))
    E6 = pd.DataFrame(rows)
    E6.to_csv(os.path.join(OUT, "E6_congestion_statistics.csv"), index=False)

    # E7b R1 Table 8: forward profile summaries by detector and weekday
    tl = pd.read_csv(os.path.join(RUNA, "tmc_link_performance_fd_corridor_measurement_I10_training_set.csv"))
    rows = []
    for k in DETS:
        for day, vals in R1_T8[k].items():
            r = tl[(tl.link_id == k) & (tl.weekday == WD[day])].iloc[0]
            rows.append(dict(detector=k, weekday=day, R1_DC=vals[0], run_DC=r["D/C"], R1_P=vals[1], run_P=r.Congestion_duration,
                             R1_v_t2=vals[2], run_v_t2=r.v_t2, R1_v_bar=vals[3], run_v_bar=r.cd_speed, R1_gamma=vals[4], run_gamma=r.Gamma))
    E7b = pd.DataFrame(rows)
    for q in ["DC", "P", "v_t2", "v_bar"]:
        E7b[f"diff_{q}"] = E7b[f"run_{q}"] - E7b[f"R1_{q}"]
    E7b["gamma_rel_diff"] = (E7b.run_gamma - E7b.R1_gamma) / E7b.R1_gamma
    E7b.to_csv(os.path.join(OUT, "E7b_r1_table8_profiles.csv"), index=False)
    S["table8_max_abs_diff"] = {q: float(E7b[f"diff_{q}"].abs().max()) for q in ["DC", "P", "v_t2", "v_bar"]}
    S["table8_max_rel_diff_gamma"] = float(E7b.gamma_rel_diff.abs().max())

    # E8 calibration diagnostics (in-sample, P > 0)
    rows = []
    for k in DETS + ["all"]:
        g = pos if k == "all" else pos[pos.link_id == k]
        for q, ref, est, unit in [("congestion duration P", g.P_obs * 60, g.est_cd * 60, "min"),
                                  ("minimum speed v(t2)", g.v_t2, g.est_vt2, "mi/h"),
                                  ("discharge mu = D/P", g.congestion_duration_mean_flow_rate, g.est_mu, "veh/h/lane"),
                                  ("peak delay w(t2) vs cutoff", g.w_ref, g.w_est, "min"),
                                  ("mean speed in congestion", g.cd_mean_speed, g.est_v_bar, "mi/h")]:
            mae, rmse, wape, bias = err(ref.values, est.values)
            rows.append(dict(detector=k, quantity=q, unit=unit, n=len(g), MAE=mae, RMSE=rmse, WAPE_pct=wape, bias=bias))
    E8 = pd.DataFrame(rows)
    E8.to_csv(os.path.join(OUT, "E8_calibration_diagnostics.csv"), index=False)

    # E9 subgroups
    rows = []
    for name, g in [("all", pos), ("complete", pos[pos.complete]), ("complete_no_boundary", pos[pos.complete & ~pos.boundary])]:
        m1 = err(g.congestion_duration_mean_flow_rate.values, g.est_mu.values)
        m2 = err(g.w_ref.values, g.w_est.values)
        m0 = err(g.P_obs.values * 60, g.est_cd.values * 60)
        rows.append(dict(population=name, n=len(g), P_MAE_min=m0[0], mu_MAE=m1[0], mu_WAPE_pct=m1[2], w_MAE_min=m2[0], w_WAPE_pct=m2[2]))
    E9 = pd.DataFrame(rows)
    E9.to_csv(os.path.join(OUT, "E9_subgroup_diagnostics.csv"), index=False)

    # E10 anomalies and code behaviour
    over = pos[pos.est_mu > pos.ultimate_capacity]
    fit_n = sum(int((g.P_obs <= g.P_obs.mean() + g.P_obs.std()).sum()) for _, g in pos.groupby("link_id"))
    det84 = pos[(pos.link_id == 84) & (pos.date == "5/8/2016")]
    E10 = pd.DataFrame([
        dict(check="detector-days in per-day table", value=len(A), note="R1 Table 6 total 1,275"),
        dict(check="  with P > 0", value=len(pos), note="R1 Table 6: 992"),
        dict(check="  admitted to the f_d, n fit (P <= mean + 1 sd per detector)", value=fit_n, note="P > 0 and P <= mean + 1 sd"),
        dict(check="detector-days with fewer than 56 intervals (07:00-21:00)", value=int((~A.complete).sum()), note=f"smallest {int(A.n_intervals.min())}"),
        dict(check="  of which P > 0", value=int((~pos.complete).sum()), note=""),
        dict(check="  of which admitted to the fit", value=int(sum(int(((g.P_obs <= g.P_obs.mean() + g.P_obs.std()) & ~g.complete).sum()) for _, g in pos.groupby("link_id"))), note=""),
        dict(check="P > 0 records touching 07:00 or 21:00", value=int(pos.boundary.sum()), note="censored at the analysis window"),
        dict(check="P > 0 records with mu_hat = D/P_hat above C", value=len(over), note="forward profile caps mu at C, daily fit does not"),
        dict(check="detector 84, 2016-05-08: P_obs (h), mean flow, mu_hat",
             value=f"{det84.P_obs.iloc[0]:.2f}, {det84.congestion_duration_mean_flow_rate.iloc[0]:.2f}, {det84.est_mu.iloc[0]:.0f}" if len(det84) else "n/a",
             note=f"C = {pa.loc[84, 'ultimate_capacity']:.0f}"),
        dict(check="td_speed_ratio output: header columns / row columns", value="{} / {}".format(len(open(os.path.join(RUNA, "td_speed_ratio_fd_corridor_measurement_I10_training_set.csv")).readline().split(",")), pd.read_csv(os.path.join(RUNA, "td_speed_ratio_fd_corridor_measurement_I10_training_set.csv"), header=None, skiprows=1).shape[1]), note="header has one more column than the rows (rows have no weekday)"),
        dict(check="error_cd = inf rows (P_obs = 0)", value=int(np.isinf(A.error_cd).sum()), note="percentage error undefined at zero duration"),
        dict(check="alpha = 8/15 f_p f_d^s, beta = n s (max abs residual)", value=f"{chk[0]:.1e}, {chk[1]:.1e}", note="identity holds"),
    ])
    E10.to_csv(os.path.join(OUT, "E10_anomalies.csv"), index=False)

    # E11 trace: detector 84, weekday, complete, no boundary, P near the detector median
    c = pos[(pos.link_id == 84) & pos.complete & ~pos.boundary & (pos.weekday < 5)].copy()
    c["dist"] = (c.P_obs - c.P_obs.median()).abs() + (c.demand_over_capacity - c.demand_over_capacity.median()).abs() * 0.1
    tr = c.sort_values("dist").iloc[0]
    S["trace"] = {"detector": 84, "date": tr.date}
    fd = pd.read_csv(os.path.join(RUNA, "fd_corridor_measurement_I10.csv"))
    prof = fd[(fd.link_id == 84) & (fd.date == tr.date)].sort_values("time_index").reset_index(drop=True)
    prof["smoothed"] = prof.speed.rolling(5, min_periods=1).mean()
    prof["clock"] = [f"{7 + i // 4:02d}:{(i % 4) * 15:02d}" for i in range(len(prof))]
    prof[["clock", "volume_per_lane", "hourly_volume_per_lane", "speed", "smoothed"]].to_csv(os.path.join(OUT, "E11_trace_profile.csv"), index=False)
    L = tr.length
    E11 = pd.DataFrame([
        dict(group="inputs", quantity="link length L", unit="mi", observed=L, qvdf=np.nan, kind="given"),
        dict(group="inputs", quantity="GP lanes", unit="", observed=tr.lanes, qvdf=np.nan, kind="given"),
        dict(group="inputs", quantity="capacity C (S3 fit)", unit="veh/h/lane", observed=tr.ultimate_capacity, qvdf=np.nan, kind="fitted on all days"),
        dict(group="inputs", quantity="cutoff v_co = 0.7 v_f", unit="mi/h", observed=tr.cut_off_speed, qvdf=np.nan, kind="rule"),
        dict(group="inputs", quantity="demand D in [t0, t3]", unit="veh/lane", observed=tr.demand, qvdf=np.nan, kind="observed counts"),
        dict(group="inputs", quantity="D/C", unit="h", observed=tr.demand_over_capacity, qvdf=np.nan, kind="observed / fitted"),
        dict(group="episode", quantity="onset t0", unit="clock", observed=tr.benchmark_t0, qvdf="", kind="observed (smoothed speed)"),
        dict(group="episode", quantity="minimum-speed time t2", unit="h", observed=tr.t2, qvdf="", kind="observed"),
        dict(group="episode", quantity="clearance t3", unit="clock", observed=tr.benchmark_t3, qvdf="", kind="observed"),
        dict(group="outputs", quantity="congestion duration P", unit="h", observed=tr.P_obs, qvdf=tr.est_cd, kind="independent of the estimate"),
        dict(group="outputs", quantity="minimum speed v(t2)", unit="mi/h", observed=tr.v_t2, qvdf=tr.est_vt2, kind="observed (smoothed)"),
        dict(group="outputs", quantity="discharge mu = D/P", unit="veh/h/lane", observed=tr.congestion_duration_mean_flow_rate, qvdf=tr.est_mu, kind="algebraic: mu_hat/mu = P_obs/P_hat"),
        dict(group="outputs", quantity="peak delay w(t2) vs cutoff", unit="min", observed=tr.w_ref, qvdf=tr.w_est, kind="derived from speed"),
        dict(group="outputs", quantity="mean speed in congestion", unit="mi/h", observed=tr.cd_mean_speed, qvdf=tr.est_v_bar, kind="different definitions"),
    ])
    E11.to_csv(os.path.join(OUT, "E11_trace_table.csv"), index=False)

    # ---------- figures ----------
    plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": GREY,
                         "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK})
    cols = {139: BLUE, 84: ORANGE, 78: AQUA, 137: "#7a5bd1"}
    fig, ax = plt.subplots(1, 4, figsize=(10, 2.6))
    for k in DETS:
        g = pos[pos.link_id == k]
        ax[0].scatter(g.P_obs, g.est_cd, s=5, color=cols[k], alpha=0.5, lw=0, label=str(k))
        ax[1].scatter(g.v_t2, g.est_vt2, s=5, color=cols[k], alpha=0.5, lw=0)
        ax[2].scatter(g.congestion_duration_mean_flow_rate, g.est_mu, s=5, color=cols[k], alpha=0.5, lw=0)
        ax[3].scatter(g.w_ref, g.w_est, s=5, color=cols[k], alpha=0.5, lw=0)
    for a, lim, t in [(ax[0], (0, 14), "P (h)"), (ax[1], (0, 50), "v(t2) (mi/h)"), (ax[2], (0, 2500), "mu (veh/h/lane)"), (ax[3], (0, 12), "w(t2) (min)")]:
        a.plot(lim, lim, ls="--", color=GREY, lw=0.8); a.set_xlim(lim); a.set_ylim(lim)
        a.set_xlabel("detector-derived " + t); a.set_ylabel("QVDF " + t)
    ax[0].legend(frameon=False, fontsize=7, markerscale=2, title="detector", title_fontsize=7)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig_calibration_scatter.png"), dpi=170); plt.close(fig)

    fig, (a1, a2) = plt.subplots(2, 1, figsize=(7.5, 3.6), sharex=True, gridspec_kw=dict(height_ratios=[2, 1]))
    x = np.arange(len(prof))
    a1.plot(x, prof.speed, color=GREY, lw=0.9, label="15-min speed")
    a1.plot(x, prof.smoothed, color=BLUE, lw=1.6, label="smoothed (trailing 5-interval mean, used by the code)")
    a1.axhline(tr.cut_off_speed, color=ORANGE, lw=1, ls="--", label=f"cutoff v_co = {tr.cut_off_speed:.1f} mi/h")
    i0 = prof.index[prof.clock == tr.benchmark_t0]
    i3 = prof.index[prof.clock == tr.benchmark_t3]
    if len(i0) and len(i3):
        a1.axvspan(i0[0], i3[0], color=BLUE, alpha=0.08, lw=0)
        a1.text((i0[0] + i3[0]) / 2, 74, f"P_obs = {tr.P_obs:.2f} h   P_QVDF = {tr.est_cd:.2f} h", ha="center", fontsize=8, color=INK)
    a1.set_ylim(0, 80); a1.set_ylabel("speed (mi/h)"); a1.legend(frameon=False, fontsize=7, loc="lower left")
    a2.bar(x, prof.hourly_volume_per_lane, color=AQUA, width=0.8)
    a2.axhline(tr.ultimate_capacity, color=INK, lw=0.8, ls=":")
    a2.text(1, tr.ultimate_capacity * 1.03, f"C = {tr.ultimate_capacity:.0f}", fontsize=7)
    a2.set_ylabel("flow (veh/h/lane)")
    a2.set_xticks(x[::4]); a2.set_xticklabels(prof.clock[::4], rotation=0, fontsize=7)
    fig.suptitle(f"Detector 84, {tr.date}", fontsize=9, x=0.08, ha="left")
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig_trace_det84.png"), dpi=170); plt.close(fig)

    S.update(dict(detector_days=len(A), positive=len(pos), fit_sample=fit_n, mu_over_C=len(over),
                  incomplete=int((~A.complete).sum()), boundary=int(pos.boundary.sum())))
    json.dump(S, open(os.path.join(OUT, "eval_summary.json"), "w"), indent=1, default=str)
    print(json.dumps(S, indent=1, default=str))


if __name__ == "__main__":
    main()
