"""Result tables and figures for the Phoenix PM test P2 (weekdays without holidays, 13:00-23:00, 15 min, counts).

Usage: python 02_code/scripts/evaluate.py      (after the P2 workflow and holdout_month_folds.py)
Reads 03_runs/P2_wkday_1323 and 03_runs/folds. Writes 05_compare/eval/:

  T1_episode_statistics.csv    per detector: days, congested days, P, D/C, mu/C, v(t2)
  T2_fd_parameters.csv         S3 fundamental diagram per detector (fitted by the code)
  T3_qvdf_coefficients.csv     f_d, n, f_p, s, alpha, beta per detector, with min / max / mean over detectors
  T4_parameter_summary.csv     every parameter: range over the four detectors and range over the 12 month folds
  T5_errors.csv                errors: in sample, held-out months (episode volume, window volume, historical average), forward speed profile
  summary.json                 headline numbers and checks
  fig_fundamental_diagrams.png  S3 curves per detector: speed-density, flow-density, speed-flow, with the
                               15-min observations, the outer-layer points the code fits, C, k_c, v_c and v_co
  fig_power_laws.png, fig_calibration_scatter.png, fig_speed_profiles_wed.png (fig_holdout_P.png from the folds)
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from common import DETS, END_H, EV, FOLDS, RUN, START_H  # noqa: E402

os.makedirs(EV, exist_ok=True)
AVG = "fd_corridor_measurement_I10_training_set.csv"
PERDAY = "fd_corridor_measurement_I10_training_set_per_day.csv"
N_INT = (END_H - START_H) * 4
BLUE, ORANGE, AQUA, PURPLE, GREY, INK = "#2a78d6", "#eb6834", "#1baf7a", "#7a5bd1", "#8e8d88", "#1d1d1b"
COL = {139: BLUE, 84: ORANGE, 78: AQUA, 137: PURPLE}
FD = [("v_f", "free_flow_speed", "mi/h", "free-flow speed"), ("k_c", "critical_density", "veh/mi/lane", "critical density"),
      ("m", "flatness_of_curve", "-", "flatness of the S3 curve"), ("v_c", "critical_speed", "mi/h", "speed at capacity"),
      ("C", "ultimate_capacity", "veh/h/lane", "capacity per lane"), ("v_co", "cut_off_speed", "mi/h", "cutoff 0.7 v_f")]
QC = [("f_d", "f_d", "duration at D/C = 1 h (h)"), ("n", "nn", "elasticity of P to D/C"),
      ("f_p", "f_p", "speed drop below the cutoff after 1 h of congestion"), ("s", "ss", "elasticity of the speed drop to P"),
      ("alpha", "cd_alpha", "VDF coefficient = 8/15 f_p f_d^s"), ("beta", "cd_beta", "VDF exponent = n s")]


def s3_speed(k, vf, kc, m):
    return vf / np.power(1 + np.power(k / kc, m), 2 / m)


def outer_layer(d):
    """The points the public code fits S3 to (model_fundamental_diagrams._calibrate_traffic_flow_model):
    records with speed <= speed limit, speed bins of width max(1, int(range / 40)) mi/h, per bin the mean speed and
    the mean density of the records at or above the bin's 90th density percentile."""
    d = d[d.speed <= d.speed_limit.mean()].sort_values("speed")
    step = max(1, int((d.speed.max() - d.speed.min()) / 40))
    X, Y = [], []
    for k in range(0, int(np.ceil(d.speed.max())), step):
        g = d[(d.speed >= k) & (d.speed < k + step)]
        if len(g):
            X.append(g[g.density >= g.density.quantile(0.9)].density.mean()); Y.append(g.speed.mean())
    return np.array(X), np.array(Y)


def fd_figure(par, out):
    cm = pd.read_csv(os.path.join(RUN, "corridor_measurement_I10.csv"), usecols=["link_id", "speed", "speed_limit", "volume", "hourly_volume_per_lane", "density"])
    cm = cm[(cm.volume > 0) & (cm.speed > 0)]
    fig, ax = plt.subplots(len(DETS), 3, figsize=(11, 2.8 * len(DETS)))
    kk = np.linspace(0.01, 160, 400)
    for i, k in enumerate(DETS):
        d = cm[cm.link_id == k]; p = par.loc[k]
        vf, kc, m, C, vc, vco = p.free_flow_speed, p.critical_density, p.flatness_of_curve, p.ultimate_capacity, p.critical_speed, p.cut_off_speed
        X, Y = outer_layer(d)
        v = s3_speed(kk, vf, kc, m); q = kk * v
        a0, a1, a2 = ax[i]
        a0.scatter(d.density, d.speed, s=1.5, color=GREY, alpha=0.25, lw=0, label="15-min observations")
        a0.scatter(X, Y, s=10, color=ORANGE, zorder=3, label="outer layer (fitted points)")
        a0.plot(kk, v, color=BLUE, lw=1.6, label="S3 curve")
        a0.axhline(vco, color=AQUA, ls="--", lw=0.9, label=f"cutoff v_co = {vco:.1f}")
        a0.plot([kc, kc], [0, vc], color=INK, ls=":", lw=0.8); a0.plot([0, kc], [vc, vc], color=INK, ls=":", lw=0.8)
        a0.set_xlim(0, 160); a0.set_ylim(0, 80); a0.set_xlabel("density (veh/mi/lane)"); a0.set_ylabel("speed (mi/h)")
        a0.set_title(f"detector {k}: v_f {vf:.1f}, k_c {kc:.1f}, m {m:.2f}", loc="left")
        a1.scatter(d.density, d.hourly_volume_per_lane, s=1.5, color=GREY, alpha=0.25, lw=0)
        a1.plot(kk, q, color=BLUE, lw=1.6)
        a1.plot([kc, kc], [0, C], color=INK, ls=":", lw=0.8); a1.axhline(C, color=INK, ls=":", lw=0.8)
        a1.text(kc + 3, C * 1.03, f"C = {C:.0f} at k_c = {kc:.1f}", fontsize=7)
        a1.set_xlim(0, 160); a1.set_ylim(0, 2500); a1.set_xlabel("density (veh/mi/lane)"); a1.set_ylabel("flow (veh/h/lane)")
        a1.set_title("flow-density", loc="left")
        a2.scatter(d.hourly_volume_per_lane, d.speed, s=1.5, color=GREY, alpha=0.25, lw=0)
        a2.plot(q, v, color=BLUE, lw=1.6)
        a2.axhline(vco, color=AQUA, ls="--", lw=0.9)
        a2.plot([C], [vc], "o", color=INK, ms=4); a2.text(C * 0.55, vc + 3, f"(C, v_c) = ({C:.0f}, {vc:.1f})", fontsize=7)
        a2.set_xlim(0, 2500); a2.set_ylim(0, 80); a2.set_xlabel("flow (veh/h/lane)"); a2.set_ylabel("speed (mi/h)")
        a2.set_title("speed-flow", loc="left")
        if i == 0:
            a0.legend(frameon=False, fontsize=6.5, loc="upper right", markerscale=3)
    fig.tight_layout(); fig.savefig(out, dpi=150); plt.close(fig)


def err(ref, est):
    ref, est = np.asarray(ref, float), np.asarray(est, float)
    m = ~(np.isnan(ref) | np.isnan(est))
    e = est[m] - ref[m]
    return dict(n=int(m.sum()), MAE=float(np.mean(np.abs(e))), RMSE=float(np.sqrt(np.mean(e ** 2))),
                WAPE_pct=float(np.sum(np.abs(e)) / np.sum(np.abs(ref[m])) * 100), bias=float(np.mean(e)))


def main():
    S = {}
    par = pd.read_csv(os.path.join(RUN, AVG)).drop_duplicates("link_id").set_index("link_id").loc[DETS]
    A = pd.read_csv(os.path.join(RUN, PERDAY))
    A["P_obs"] = A.b_congestion_duration
    A["w_ref"] = 60 * A.length * (1 / A.v_t2 - 1 / A.cut_off_speed)
    A["w_est"] = 60 * A.length * (1 / A.est_vt2 - 1 / A.cut_off_speed)
    pos = A[A.P_obs > 0].copy()

    # T1 episode statistics
    rows = []
    for k in DETS + ["all"]:
        g = A if k == "all" else A[A.link_id == k]
        p = g[g.P_obs > 0]
        rows.append(dict(detector=k, detector_days=len(g), congested_days=len(p), P_mean_h=p.P_obs.mean(), P_p10_h=p.P_obs.quantile(0.1),
                         P_p90_h=p.P_obs.quantile(0.9), DC_mean_h=p.demand_over_capacity.mean(),
                         mu_over_C_mean=(p.congestion_duration_mean_flow_rate / p.ultimate_capacity).mean(),
                         v_t2_mean=p.v_t2.mean(), fit_sample=int(sum(int((q.P_obs <= q.P_obs.mean() + q.P_obs.std()).sum()) for _, q in p.groupby("link_id")))))
    T1 = pd.DataFrame(rows)
    T1.to_csv(os.path.join(EV, "T1_episode_statistics.csv"), index=False)

    # T2 / T3
    T2 = pd.DataFrame([dict(detector=k, lanes=int(par.loc[k, "lanes"]), length_mi=par.loc[k, "length"],
                            **{s: par.loc[k, c] for s, c, _, _ in FD}, vc_over_vf=par.loc[k, "critical_speed"] / par.loc[k, "free_flow_speed"]) for k in DETS])
    T2.to_csv(os.path.join(EV, "T2_fd_parameters.csv"), index=False)
    T3 = pd.DataFrame([dict(detector=k, **{s: par.loc[k, c] for s, c, _ in QC}) for k in DETS])
    for f, lab in [(np.min, "min"), (np.max, "max"), (np.mean, "mean")]:
        T3.loc[len(T3)] = dict(detector=lab, **{s: f(T3.loc[:3, s]) for s, _, _ in QC})
    T3.to_csv(os.path.join(EV, "T3_qvdf_coefficients.csv"), index=False)
    S["alpha_beta_identity_max_abs"] = [float((8 / 15 * par.f_p * par.f_d ** par.ss - par.cd_alpha).abs().max()),
                                        float((par.nn * par.ss - par.cd_beta).abs().max())]

    # T4 parameter summary (detectors and month folds)
    stab = pd.read_csv(os.path.join(FOLDS, "parameter_stability.csv"))
    rows = []
    for s, c, u, d in FD + [(q[0], q[1], "-", q[2]) for q in QC]:
        v = par[c]
        st = stab[stab.parameter == c]
        rows.append(dict(parameter=s, unit=u, meaning=d, **{f"det_{k}": par.loc[k, c] for k in DETS}, min_over_detectors=v.min(),
                         max_over_detectors=v.max(), fold_range_pct_min=st.fold_range_pct.min() if len(st) else np.nan,
                         fold_range_pct_max=st.fold_range_pct.max() if len(st) else np.nan))
    T4 = pd.DataFrame(rows)
    T4.to_csv(os.path.join(EV, "T4_parameter_summary.csv"), index=False)

    # T5 errors
    rows = []
    for k in DETS + ["all"]:
        g = pos if k == "all" else pos[pos.link_id == k]
        for q, ref, est, unit in [("P", g.P_obs * 60, g.est_cd * 60, "min"), ("v(t2)", g.v_t2, g.est_vt2, "mi/h"),
                                  ("mu = D/P", g.congestion_duration_mean_flow_rate, g.est_mu, "veh/h/lane"),
                                  ("w(t2) vs cutoff", g.w_ref, g.w_est, "min"), ("mean speed in congestion", g.cd_mean_speed, g.est_v_bar, "mi/h")]:
            rows.append(dict(evaluation="in sample (fit days, P > 0)", detector=k, quantity=q, unit=unit, **err(ref, est)))
    ho = pd.read_csv(os.path.join(FOLDS, "holdout_errors.csv"))
    ho = ho[(ho["sample"] == "held_out") & ho.quantity.isin(["P, congested days", "v(t2), congested days", "w(t2), congested days"])]
    lab = {"episode_volume": "held-out months, episode volume (D = volume from t0 to t3)", "window_volume": "held-out months, window volume (D = QDF x window volume V)",
           "historical_average": "held-out months, historical average P (same weekday)"}
    qn = {"P, congested days": "P", "v(t2), congested days": "v(t2)", "w(t2), congested days": "w(t2) vs cutoff"}
    for _, r in ho.iterrows():
        rows.append(dict(evaluation=lab[r.model], detector=r.detector if r.detector == "all" else int(r.detector), quantity=qn[r.quantity],
                         unit=r.unit, n=int(r.n), MAE=r.MAE, RMSE=r.RMSE, WAPE_pct=r.WAPE_pct, bias=r.bias))
    td = pd.read_csv(os.path.join(RUN, "td_speed_fd_corridor_measurement_I10_training_set.csv"))
    obs = pd.read_csv(os.path.join(RUN, "corridor_pivot_wd_spd_I10.csv"))
    tcols = [c for c in td.columns if ":" in c][:N_INT]
    ocols = [c for c in obs.columns if "_" in c and c[:4].isdigit()][:N_INT]
    prof = []
    for _, r in td.iterrows():
        o = obs[(obs.link_id == r.link_id) & (obs.weekday == r.weekday)]
        prof.append(pd.DataFrame(dict(detector=int(r.link_id), weekday=int(r.weekday), clock=[c[:5] for c in tcols],
                                      observed=o.iloc[0][ocols].values.astype(float), qvdf=r[tcols].values.astype(float))))
    prof = pd.concat(prof)
    for k in DETS + ["all"]:
        g = prof if k == "all" else prof[prof.detector == k]
        rows.append(dict(evaluation="forward speed profile, average weekday (15 min, 13-23)", detector=k, quantity="speed", unit="mi/h", **err(g.observed, g.qvdf)))
    T5 = pd.DataFrame(rows)
    T5.to_csv(os.path.join(EV, "T5_errors.csv"), index=False)

    # lag of the episode: code's t2 (trailing 5-interval mean) vs raw minimum
    fd = pd.read_csv(os.path.join(RUN, "fd_corridor_measurement_I10.csv"), usecols=["link_id", "date", "time_index", "speed"]).sort_values(["link_id", "date", "time_index"])
    raw_t2 = fd.loc[fd.groupby(["link_id", "date"]).speed.idxmin()].set_index(["link_id", "date"]).time_index / 60 + START_H
    lag = (A.set_index(["link_id", "date"]).t2 - raw_t2).dropna() * 60
    S.update(detector_days=len(A), congested_days=len(pos), t2_lag_vs_raw_minimum_median_min=float(lag.median()),
             t2_lag_vs_raw_minimum_p25_p75_min=[float(lag.quantile(0.25)), float(lag.quantile(0.75))])

    # ---------- figures ----------
    plt.rcParams.update({"font.size": 8, "font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": GREY, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK})
    fd_figure(par, os.path.join(EV, "fig_fundamental_diagrams.png"))
    # power laws: the grouped points the code fits, with the fitted curves
    fig, ax = plt.subplots(1, 2, figsize=(8, 3))
    for k in DETS:
        g = pos[pos.link_id == k]
        g = g[g.P_obs <= g.P_obs.mean() + g.P_obs.std()]
        grp = g.assign(sev=g.cut_off_speed / g.v_t2 - 1).groupby("P_obs").agg(n=("date", "size"), DC=("demand_over_capacity", "mean"), sev=("sev", "mean")).reset_index()
        p = par.loc[k]
        ax[0].scatter(grp.DC, grp.P_obs, s=10 + 2 * grp.n, color=COL[k], alpha=0.7, lw=0, label=f"{k}: f_d {p.f_d:.2f}, n {p.nn:.2f}")
        xx = np.linspace(grp.DC.min(), grp.DC.max(), 50); ax[0].plot(xx, p.f_d * xx ** p.nn, color=COL[k], lw=1)
        ax[1].scatter(grp.P_obs, grp.sev, s=10 + 2 * grp.n, color=COL[k], alpha=0.7, lw=0, label=f"{k}: f_p {p.f_p:.2f}, s {p.ss:.2f}")
        xx = np.linspace(grp.P_obs.min(), grp.P_obs.max(), 50); ax[1].plot(xx, p.f_p * xx ** p.ss, color=COL[k], lw=1)
    for a, xl, yl, t in [(ax[0], "D/C (h)", "P (h)", "P = f_d (D/C)^n"), (ax[1], "P (h)", "v_co / v(t2) - 1", "v_co / v(t2) - 1 = f_p P^s")]:
        a.set_xscale("log"); a.set_yscale("log"); a.set_xlabel(xl); a.set_ylabel(yl); a.legend(frameon=False, fontsize=6.5); a.set_title(t, loc="left")
        for axis in (a.xaxis, a.yaxis):
            axis.set_major_formatter(mticker.FormatStrFormatter("%g")); axis.set_minor_formatter(mticker.FormatStrFormatter("%g"))
    fig.text(0.01, 0.01, "points: mean of the fit days with the same P (size = number of days)", fontsize=6.5, color=GREY)
    fig.tight_layout(); fig.savefig(os.path.join(EV, "fig_power_laws.png"), dpi=170); plt.close(fig)
    # in-sample scatter
    fig, ax = plt.subplots(1, 3, figsize=(8.4, 2.7))
    for k in DETS:
        g = pos[pos.link_id == k]
        ax[0].scatter(g.P_obs, g.est_cd, s=5, color=COL[k], alpha=0.5, lw=0, label=str(k))
        ax[1].scatter(g.v_t2, g.est_vt2, s=5, color=COL[k], alpha=0.5, lw=0)
        ax[2].scatter(g.w_ref, g.w_est, s=5, color=COL[k], alpha=0.5, lw=0)
    for a, lim, t in [(ax[0], (0, 10), "P (h)"), (ax[1], (0, 50), "v(t2) (mi/h)"), (ax[2], (0, 12), "w(t2) (min)")]:
        a.plot(lim, lim, ls="--", color=GREY, lw=0.8); a.set_xlim(lim); a.set_ylim(lim)
        a.set_xlabel("observed " + t); a.set_ylabel("QVDF " + t)
    ax[0].legend(frameon=False, fontsize=7, markerscale=2, title="detector", title_fontsize=7)
    fig.tight_layout(); fig.savefig(os.path.join(EV, "fig_calibration_scatter.png"), dpi=170); plt.close(fig)
    # forward speed profiles, Wednesday
    fig, ax = plt.subplots(1, 4, figsize=(11, 2.6), sharey=True)
    for a, k in zip(ax, DETS):
        g = prof[(prof.detector == k) & (prof.weekday == 2)]
        xx = np.arange(len(g))
        a.plot(xx, g.observed, color=GREY, lw=1.6, label="observed (mean Wednesday)")
        a.plot(xx, g.qvdf, color=BLUE, lw=1.4, label="QVDF forward profile")
        a.axhline(par.loc[k, "cut_off_speed"], color=ORANGE, lw=0.8, ls="--", label="cutoff 0.7 v_f")
        a.set_xticks(xx[::8]); a.set_xticklabels(g.clock.values[::8]); a.set_title(f"detector {k}", loc="left"); a.set_ylim(0, 75)
    ax[0].set_ylabel("speed (mi/h)"); ax[0].legend(frameon=False, fontsize=6.5, loc="lower left")
    fig.tight_layout(); fig.savefig(os.path.join(EV, "fig_speed_profiles_wed.png"), dpi=170); plt.close(fig)

    json.dump(S, open(os.path.join(EV, "summary.json"), "w"), indent=1, default=str)
    pd.set_option("display.width", 220)
    print(T3.round(3).to_string()); print(T4.round(3).to_string())
    print(T5[T5.detector == "all"].round(2).to_string()); print(json.dumps(S, indent=1))


if __name__ == "__main__":
    main()
