"""Seasonal analysis of the Phoenix PM test P2.

Two parts:
  1. Month by month, from the P2 per-day table (one calibration for the whole year): how the episodes change
     (days, P, onset t0, minimum-speed time t2, clearance t3, D/C, mu/C, v(t2), free-flow speed).
  2. One calibration per season: the public steps 3-4 (calibrate_fundamental_diagram, calibrate_vdf with
     level_of_service = 0.7) run on the P2 corridor records of that season only, unchanged code.
     Seasons: winter = Jan, Feb, Dec; spring = Mar-May; summer = Jun-Aug; fall = Sep-Nov (all 2016).
     Errors of each seasonal fit on its own days are compared with the errors of the whole-year fit on the
     same days, to show what a seasonal calibration gains.

Caution: detector 137 has a free-flow speed of about 61 mi/h in Jan-Mar and Dec and about 73 mi/h in Apr-Nov,
and detector 139 about 77 / 73 mi/h in Jul / Aug (04_data_quality/DQ5). These look like sensor changes and
coincide with the seasons, so seasonal differences at 137 and 139 are not only traffic.

Usage: python 02_code/scripts/seasonal_analysis.py     (after the P2 workflow)
Writes 03_runs/seasons/<season>/ (public-code outputs), 05_compare/eval/T6_monthly_episodes.csv,
T7_seasonal_parameters.csv, T8_seasonal_errors.csv, fig_seasonal_monthly.png, fig_seasonal_parameters.png.
"""
import contextlib
import io
import os
import shutil
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from common import CODE, DETS, EV, LOS, RUN, RUNS  # noqa: E402
sys.path.insert(0, CODE)
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import data2supplymodel as ds  # noqa: E402

OUT = os.path.join(RUNS, "seasons")
SEASONS = {"winter": [1, 2, 12], "spring": [3, 4, 5], "summer": [6, 7, 8], "fall": [9, 10, 11]}
PERDAY = "fd_corridor_measurement_I10_training_set_per_day.csv"
AVG = "fd_corridor_measurement_I10_training_set.csv"
PCOLS = ["ultimate_capacity", "critical_speed", "critical_density", "free_flow_speed", "flatness_of_curve", "cut_off_speed",
         "f_d", "nn", "f_p", "ss", "cd_alpha", "cd_beta"]
NAMES = dict(ultimate_capacity="C", critical_speed="v_c", critical_density="k_c", free_flow_speed="v_f", flatness_of_curve="m",
             cut_off_speed="v_co", nn="n", ss="s", cd_alpha="alpha", cd_beta="beta")
COL = {139: "#2a78d6", 84: "#eb6834", 78: "#1baf7a", 137: "#7a5bd1"}
GREY, INK = "#8e8d88", "#1d1d1b"


def month_of(dates):
    return pd.to_datetime(dates, format="%m/%d/%Y").dt.month


def clock_h(s):
    return s.str[:2].astype(float) + s.str[3:5].astype(float) / 60


def fit_season(name, corridor, months):
    wd = os.path.join(OUT, name)
    shutil.rmtree(wd, ignore_errors=True)
    os.makedirs(wd)
    corridor[month_of(corridor.date).isin(months)].to_csv(os.path.join(wd, "corridor_measurement_I10.csv"), index=False)
    for f in ["corridor_pivot_wd_vol_I10.csv", "corridor_pivot_wd_spd_I10.csv"]:
        shutil.copy(os.path.join(RUN, f), wd)
    cwd, log = os.getcwd(), io.StringIO()
    os.chdir(wd)
    try:
        with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
            ds.calibrate_fundamental_diagram(ft_list="all", at_list="all", measurement_file="corridor_measurement_I10.csv")
            ds.calibrate_vdf(measurement_file="fd_corridor_measurement_I10.csv", level_of_service=LOS)
    finally:
        os.chdir(cwd)
        open(os.path.join(wd, "run.log"), "w").write(log.getvalue())
    par = pd.read_csv(os.path.join(wd, AVG)).drop_duplicates("link_id").set_index("link_id")[PCOLS]
    per = pd.read_csv(os.path.join(wd, PERDAY))
    return par, per


def err(ref, est):
    ref, est = np.asarray(ref, float), np.asarray(est, float)
    m = ~(np.isnan(ref) | np.isnan(est))
    e = est[m] - ref[m]
    return dict(n=int(m.sum()), MAE=float(np.mean(np.abs(e))), bias=float(np.mean(e)))


def main():
    os.makedirs(OUT, exist_ok=True)
    year = pd.read_csv(os.path.join(RUN, PERDAY))
    year["month"] = month_of(year.date)
    year["season"] = year.month.map({m: s for s, ms in SEASONS.items() for m in ms})
    pos = year[year.b_congestion_duration > 0].copy()

    # 1. monthly episodes (whole-year calibration)
    cm = pd.read_csv(os.path.join(RUN, "corridor_measurement_I10.csv"), usecols=["link_id", "date", "speed", "density"])
    cm = cm[(cm.density > 0) & (cm.density < 20)]
    vff = cm.groupby(["link_id", month_of(cm.date).rename("month")]).speed.median()
    rows = []
    for (k, mth), g in pos.groupby(["link_id", "month"]):
        rows.append(dict(detector=k, month=mth, congested_days=len(g), P_mean_h=g.b_congestion_duration.mean(),
                         t0_median_h=clock_h(g.benchmark_t0).median(), t2_median_h=g.t2.median(), t3_median_h=clock_h(g.benchmark_t3).median(),
                         DC_mean_h=g.demand_over_capacity.mean(), mu_over_C=(g.congestion_duration_mean_flow_rate / g.ultimate_capacity).mean(),
                         v_t2_mean=g.v_t2.mean(), freeflow_speed_median=vff.get((k, mth), np.nan),
                         P_MAE_min_yearfit=float(np.mean(np.abs(g.est_cd - g.b_congestion_duration)) * 60)))
    T6 = pd.DataFrame(rows)
    T6.to_csv(os.path.join(EV, "T6_monthly_episodes.csv"), index=False)

    # 2. seasonal calibrations
    corridor = pd.read_csv(os.path.join(RUN, "corridor_measurement_I10.csv"))
    ypar = pd.read_csv(os.path.join(RUN, AVG)).drop_duplicates("link_id").set_index("link_id")[PCOLS]
    prow, erow = [], []
    for k in DETS:
        prow.append(dict(season="whole year", detector=k, days=int((year.link_id == k).sum()), **{NAMES.get(c, c): ypar.loc[k, c] for c in PCOLS}))
    for s, months in SEASONS.items():
        par, per = fit_season(s, corridor, months)
        print(f"{s}: {per.date.nunique()} dates, {len(per)} detector-days")
        for k in DETS:
            g = per[per.link_id == k]
            prow.append(dict(season=s, detector=k, days=len(g), **{NAMES.get(c, c): par.loc[k, c] for c in PCOLS}))
        ps = per[per.b_congestion_duration > 0]
        py = pos[pos.season == s]
        for k in DETS + ["all"]:
            a = ps if k == "all" else ps[ps.link_id == k]
            b = py if k == "all" else py[py.link_id == k]
            for fit, d in [("seasonal fit", a), ("whole-year fit", b)]:
                for q, ref, est, u in [("P", d.b_congestion_duration * 60, d.est_cd * 60, "min"), ("v(t2)", d.v_t2, d.est_vt2, "mi/h")]:
                    erow.append(dict(season=s, detector=k, fit=fit, quantity=q, unit=u, **err(ref, est)))
    T7 = pd.DataFrame(prow)
    T7.to_csv(os.path.join(EV, "T7_seasonal_parameters.csv"), index=False)
    T8 = pd.DataFrame(erow)
    T8.to_csv(os.path.join(EV, "T8_seasonal_errors.csv"), index=False)

    # figures
    plt.rcParams.update({"font.size": 8, "font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": GREY, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK})
    panels = [("P_mean_h", "mean P (h)"), ("DC_mean_h", "mean D/C (h)"), ("v_t2_mean", "mean v(t2) (mi/h)"),
              ("t0_median_h", "median onset t0 (h)"), ("t3_median_h", "median clearance t3 (h)"), ("freeflow_speed_median", "free-flow speed, density < 20 (mi/h)")]
    fig, ax = plt.subplots(2, 3, figsize=(10.5, 5))
    for a, (c, t) in zip(ax.flat, panels):
        for k in DETS:
            g = T6[T6.detector == k]
            a.plot(g.month, g[c], marker="o", ms=3, lw=1.3, color=COL[k], label=str(k))
        a.set_title(t, loc="left"); a.set_xticks(range(1, 13)); a.set_xticklabels([f"{i}\n{m}" for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)], fontsize=6.5); a.set_xlabel("month")
    ax[0, 0].legend(frameon=False, fontsize=7, title="detector", title_fontsize=7)
    fig.tight_layout(); fig.savefig(os.path.join(EV, "fig_seasonal_monthly.png"), dpi=170); plt.close(fig)
    order = ["whole year", "winter", "spring", "summer", "fall"]
    params = [("C", "C (veh/h/lane)"), ("f_d", "f_d"), ("n", "n"), ("f_p", "f_p"), ("s", "s"), ("beta", "beta")]
    fig, ax = plt.subplots(1, 6, figsize=(12, 2.6))
    x = np.arange(len(DETS)); w = 0.16
    shade = {"whole year": INK, "winter": "#9ec5f0", "spring": "#7cc8a6", "summer": "#f2a774", "fall": "#b9a3e6"}
    for a, (c, t) in zip(ax, params):
        for i, s in enumerate(order):
            g = T7[T7.season == s].set_index("detector").loc[DETS]
            a.bar(x + (i - 2) * w, g[c], w, color=shade[s], label=s)
        a.set_xticks(x); a.set_xticklabels([str(k) for k in DETS]); a.set_title(t, loc="left")
    h, l = ax[0].get_legend_handles_labels()
    fig.legend(h, l, frameon=False, fontsize=7, loc="upper center", ncol=5)
    fig.tight_layout(rect=(0, 0, 1, 0.9)); fig.savefig(os.path.join(EV, "fig_seasonal_parameters.png"), dpi=170); plt.close(fig)

    pd.set_option("display.width", 220)
    print(T7.round(3).to_string())
    print(T8[T8.detector == "all"].round(2).to_string())


if __name__ == "__main__":
    main()
