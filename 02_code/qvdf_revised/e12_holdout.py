"""E12: parameter stability of the public QVDF calibration on reserved dates, Phoenix I-10 (2016).

The episode-demand run is a stability check (D is counted inside the observed episode, so it is not a
forecast). The period-volume run and the weekday-mean baseline are diagnostics: they show that the
bottleneck's own counts cannot supply demand. A prediction test needs demand independent of the queue.

The public code (02_code/qvdf_public_35ba916) is imported and called unchanged. This script only
splits the dates, calls the public calibration on the fitting days, and evaluates the fitted
relations on the reserved days.

Design
  folds      4 folds by week of month: fold k reserves the days with ((day - 1) // 7) % 4 == k
             (days 29-31 go with week 1). Every detector-day is reserved exactly once.
  fitting    for each fold, the public steps 3-4 (calibrate_fundamental_diagram, calibrate_vdf with
             level_of_service = 0.7) run on the fitting days only, so C, v_f, v_co and
             f_d, n, f_p, s, alpha, beta never see the reserved days.
  episodes   on the reserved days the observed episode (P_obs, D, v_t2, mean speed) is found with the
             public function _calculate_congestion_duration, the same 5-interval trailing smoothing,
             and the fold's C and v_co.
  episode    D/C from the reserved day's observed D (sum of flow inside the observed episode).
             This is the code's own definition; it uses the observed episode window.
  volume     D/C from the reserved day's 07:00-21:00 volume V times the QDF = D/V averaged over the
             fitting days of the same detector and weekday (P > 0). No observed episode is used.
  baseline   P and v(t2) = mean of the fitting days of the same detector and weekday (P > 0 days for v_t2).
  measures   MAE, RMSE, bias in minutes (P, w) or mi/h (v); WAPE; congestion occurrence with
             P_hat >= 0.25 h (one 15-min interval) counted as congested.

Usage (in the pinned environment, from the folder root):
  python 02_code/qvdf_revised/e12_holdout.py
Writes 03_runs/e12_holdout/fold_k/ (public-code outputs of each fit) and 05_compare/eval/E12_*.csv.
"""
import contextlib
import io
import os
import shutil
import sys

import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CODE = os.path.join(ROOT, "02_code", "qvdf_public_35ba916")
sys.path.insert(0, CODE)
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import data2supplymodel as ds  # noqa: E402
from data2supplymodel.model_vdf_calibration import _calculate_congestion_duration  # noqa: E402

RUNA = os.path.join(ROOT, "03_runs", "runA_repo_input")
OUT = os.path.join(ROOT, "03_runs", "e12_holdout")
EV = os.path.join(ROOT, "05_compare", "eval")
LOS = 0.7
PERIOD = "0700_2100"
DT_MIN = 15
DETS = [139, 84, 78, 137]
OCC = 0.25   # h, one interval


def fold_of(dates):
    d = pd.to_datetime(dates, format="%m/%d/%Y").dt.day
    return ((d - 1) // 7) % 4


def fit_fold(k, corridor, train_dates):
    wd = os.path.join(OUT, f"fold_{k}")
    shutil.rmtree(wd, ignore_errors=True)
    os.makedirs(wd)
    corridor[corridor.date.isin(train_dates)].to_csv(os.path.join(wd, "corridor_measurement_I10.csv"), index=False)
    for f in ["corridor_pivot_wd_vol_I10.csv", "corridor_pivot_wd_spd_I10.csv"]:
        shutil.copy(os.path.join(RUNA, f), wd)
    cwd = os.getcwd()
    os.chdir(wd)
    log = io.StringIO()
    try:
        with contextlib.redirect_stdout(log):
            ds.calibrate_fundamental_diagram(ft_list="all", at_list="all", measurement_file="corridor_measurement_I10.csv")
            ds.calibrate_vdf(measurement_file="fd_corridor_measurement_I10.csv", level_of_service=LOS)
    finally:
        os.chdir(cwd)
        open(os.path.join(wd, "run.log"), "w").write(log.getvalue())
    avg = pd.read_csv(os.path.join(wd, "fd_corridor_measurement_I10_training_set.csv"))
    per = pd.read_csv(os.path.join(wd, "fd_corridor_measurement_I10_training_set_per_day.csv"))
    par = avg.drop_duplicates("link_id").set_index("link_id")[
        ["ultimate_capacity", "free_flow_speed", "cut_off_speed", "critical_speed", "f_d", "nn", "f_p", "ss", "cd_alpha", "cd_beta", "length"]]
    return par, per


def episodes(fd_all, dates, par):
    """Observed episode on each reserved day with the fold's C and v_co (public function, same smoothing)."""
    rows = []
    sub = fd_all[fd_all.date.isin(dates)]
    for (link, date), g in sub.groupby(["link_id", "date"]):
        g = g.sort_values("time_index").reset_index(drop=True)
        spd = g.speed.rolling(5, min_periods=1).mean().tolist()
        vol = g.volume_per_lane.tolist()
        p = par.loc[link]
        V = float(np.sum(vol))
        P, D, vbar, qdf, dc, t0, t2, t3, mu, vt2, vmax = _calculate_congestion_duration(
            spd, vol, p.cut_off_speed, V, DT_MIN, p.ultimate_capacity, PERIOD)
        rows.append(dict(link_id=link, date=date, weekday=int(g.weekday.iloc[0]), n_intervals=len(g), P_obs=P, D=D, V=V,
                         DC_obs=dc, v_t2=vt2, v_bar=vbar, mu_obs=mu, t0=t0, t3=t3))
    return pd.DataFrame(rows)


def predict(df, par, qdf_tab, base_tab):
    p = par.loc[df.link_id].reset_index(drop=True)
    df = df.reset_index(drop=True)
    C, vco, L = p.ultimate_capacity, p.cut_off_speed, p.length
    key = list(zip(df.link_id, df.weekday))
    df["qdf_fit"] = [qdf_tab.get(x, np.nan) for x in key]
    df["DC_A"] = df.D / C
    df["DC_B"] = df.qdf_fit * df.V / C
    for lay in ["A", "B"]:
        dc = df[f"DC_{lay}"]
        df[f"P_{lay}"] = p.f_d * dc ** p.nn
        df[f"vt2_{lay}"] = vco / (1 + p.f_p * df[f"P_{lay}"] ** p.ss)
        df[f"vbar_{lay}"] = vco / (1 + p.cd_alpha * dc ** p.cd_beta)
        df[f"mu_{lay}"] = df.D / df[f"P_{lay}"] if lay == "A" else df.qdf_fit * df.V / df[f"P_{lay}"]
        df[f"w_{lay}"] = 60 * L * (1 / df[f"vt2_{lay}"] - 1 / vco)
    df["P_base"] = [base_tab["P"].get(x, np.nan) for x in key]
    df["vt2_base"] = [base_tab["vt2"].get(x, np.nan) for x in key]
    df["w_obs"] = 60 * L * (1 / df.v_t2 - 1 / vco)
    df["w_base"] = 60 * L * (1 / df.vt2_base - 1 / vco)
    df["C"], df["v_co"] = C.values, vco.values
    return df


def tables_from_fit(per):
    pos = per[per.b_congestion_duration > 0]
    qdf = pos.groupby(["link_id", "weekday"]).qdf.mean().to_dict()
    P = per.groupby(["link_id", "weekday"]).b_congestion_duration.mean().to_dict()     # all fitting days
    vt2 = pos.groupby(["link_id", "weekday"]).v_t2.mean().to_dict()
    return qdf, {"P": P, "vt2": vt2}


def err(ref, est):
    m = ~(np.isnan(ref) | np.isnan(est))
    ref, est = ref[m], est[m]
    e = est - ref
    return dict(n=int(m.sum()), MAE=np.mean(np.abs(e)), RMSE=np.sqrt(np.mean(e ** 2)),
                WAPE_pct=np.sum(np.abs(e)) / np.sum(np.abs(ref)) * 100, bias=np.mean(e))


def summarise(df, sample):
    rows = []
    pos = df[df.P_obs > 0]
    for k in DETS + ["all"]:
        g_all = df if k == "all" else df[df.link_id == k]
        g = pos if k == "all" else pos[pos.link_id == k]
        for model in ["A", "B", "base"]:
            items = [("P, congested days", g.P_obs * 60, g[f"P_{model}"] * 60, "min"),
                     ("P, all days", g_all.P_obs * 60, g_all[f"P_{model}"] * 60, "min"),
                     ("v(t2), congested days", g.v_t2, g[f"vt2_{model}"], "mi/h"),
                     ("w(t2), congested days", g.w_obs, g[f"w_{model}"], "min")]
            if model != "base":
                items.append(("mean congested speed", g.v_bar, g[f"vbar_{model}"], "mi/h"))
            for q, r, e, u in items:
                rows.append(dict(sample=sample, detector=k, model=model, quantity=q, unit=u, **err(r.values.astype(float), e.values.astype(float))))
            occ_obs = g_all.P_obs >= OCC
            occ_hat = g_all[f"P_{model}"] >= OCC
            rows.append(dict(sample=sample, detector=k, model=model, quantity="congestion occurrence", unit="share",
                             n=len(g_all), MAE=np.nan, RMSE=np.nan, WAPE_pct=np.nan, bias=np.nan,
                             hit_rate=(occ_hat & occ_obs).sum() / max(occ_obs.sum(), 1),
                             false_alarm=(occ_hat & ~occ_obs).sum() / max((~occ_obs).sum(), 1),
                             accuracy=(occ_hat == occ_obs).mean()))
    return pd.DataFrame(rows)


def figure(T):
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False})
    pos = T[T.P_obs > 0]
    fig, ax = plt.subplots(1, 3, figsize=(9, 2.9), sharey=True)
    for a, (col, title, c) in zip(ax, [("P_A", "episode demand (stability check)", "#2a78d6"),
                                          ("P_B", "QDF x period volume", "#eb6834"),
                                          ("P_base", "weekday mean of fitting days", "#8e8d88")]):
        a.scatter(pos.P_obs, pos[col], s=5, alpha=0.45, lw=0, color=c)
        a.plot([0, 14], [0, 14], ls="--", color="#8e8d88", lw=0.8)
        e = pos[col] - pos.P_obs
        a.set_title(f"{title}\nMAE {np.mean(np.abs(e)) * 60:.0f} min", fontsize=8, loc="left")
        a.set_xlim(0, 14); a.set_ylim(0, 14); a.set_xlabel("observed P on reserved day (h)")
    ax[0].set_ylabel("predicted P (h)")
    fig.tight_layout()
    fig.savefig(os.path.join(EV, "fig_e12_holdout_P.png"), dpi=170)
    plt.close(fig)


def main():
    os.makedirs(OUT, exist_ok=True)
    corridor = pd.read_csv(os.path.join(RUNA, "corridor_measurement_I10.csv"))
    fd_all = pd.read_csv(os.path.join(RUNA, "fd_corridor_measurement_I10.csv"))
    dates = pd.Series(sorted(corridor.date.unique()))
    fold = dict(zip(dates, fold_of(dates)))
    test_all, fit_all, params = [], [], []
    for k in range(4):
        tr = [d for d in dates if fold[d] != k]
        te = [d for d in dates if fold[d] == k]
        par, per = fit_fold(k, corridor, tr)
        qdf_tab, base_tab = tables_from_fit(per)
        params.append(par.assign(fold=k).reset_index())
        t = predict(episodes(fd_all, te, par), par, qdf_tab, base_tab).assign(fold=k, sample="reserved")
        f = predict(episodes(fd_all, tr, par), par, qdf_tab, base_tab).assign(fold=k, sample="fitting")
        test_all.append(t)
        fit_all.append(f)
        print(f"fold {k}: fitting dates {len(tr)}, reserved dates {len(te)}, reserved detector-days {len(t)}")
    T = pd.concat(test_all, ignore_index=True)
    F = pd.concat(fit_all, ignore_index=True)
    PAR = pd.concat(params, ignore_index=True)
    os.makedirs(EV, exist_ok=True)
    T.to_csv(os.path.join(OUT, "reserved_day_predictions.csv"), index=False)
    F.to_csv(os.path.join(OUT, "fitting_day_predictions.csv"), index=False)
    PAR.to_csv(os.path.join(EV, "E12_fold_parameters.csv"), index=False)
    full = pd.read_csv(os.path.join(RUNA, "fd_corridor_measurement_I10_training_set.csv")).drop_duplicates("link_id").set_index("link_id")
    stab = []
    for k in DETS:
        for c in ["ultimate_capacity", "cut_off_speed", "f_d", "nn", "f_p", "ss", "cd_alpha", "cd_beta"]:
            v = PAR[PAR.link_id == k][c]
            stab.append(dict(detector=k, parameter=c, full_data=full.loc[k, c], fold_min=v.min(), fold_max=v.max(),
                             fold_range_pct=(v.max() - v.min()) / full.loc[k, c] * 100))
    pd.DataFrame(stab).to_csv(os.path.join(EV, "E12_parameter_stability.csv"), index=False)
    S = pd.concat([summarise(F, "fitting"), summarise(T, "reserved")], ignore_index=True)
    S.to_csv(os.path.join(EV, "E12_holdout_errors.csv"), index=False)
    show = S[(S.detector == "all")]
    pd.set_option("display.width", 200)
    print(show[["sample", "model", "quantity", "n", "MAE", "RMSE", "WAPE_pct", "bias"]].round(3).to_string())
    figure(T)
    print(show[show.quantity == "congestion occurrence"][["sample", "model", "n", "hit_rate", "false_alarm", "accuracy"]].round(3).to_string())


if __name__ == "__main__":
    main()
