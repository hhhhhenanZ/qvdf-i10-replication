"""Corridor speed patterns, Phoenix I-10 WB (the four study detectors, 2016, 15-min speeds, weekdays without holidays).

Input: 03_runs/step0_link_performance/link_performance.csv (all dates, 24 h). Detector 141 (upstream) is not used: it is
not in the public file and its milepost is not known.
Outputs (04_data_quality/corridor_patterns/):
  hour_month_speed.csv            mean speed (mi/h) by detector x month x hour, and the corridor mean of the four detectors
  hour_month_congested_share.csv  share of 15-min intervals below the detector's P2 cutoff 0.7 v_f, same layout
  typical_days.csv                the weekday chosen as typical for each season (closest to the season's median PM speed)
  fig_hour_month_speed.png, fig_hour_month_congested.png   month x hour heat maps per detector (13:00-23:00 boxed)
  fig_spacetime_seasons.png       space-time speed maps (4 detectors in travel order x 24 h, 15 min): average weekday and
                                  typical day per season
Usage: python 02_code/scripts/corridor_patterns.py
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from common import DETS, DQ, END_H, EV, HOLIDAYS_2016, RUNS, START_H  # noqa: E402

OUT = os.path.join(DQ, "corridor_patterns")
MILEPOST = {139: 146.823, 84: 145.681, 78: 144.641, 137: 143.346}    # R1 Table 4; westbound = decreasing milepost
SEASONS = {"winter (Jan, Feb, Dec)": [1, 2, 12], "spring (Mar-May)": [3, 4, 5], "summer (Jun-Aug)": [6, 7, 8], "fall (Sep-Nov)": [9, 10, 11]}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def main():
    os.makedirs(OUT, exist_ok=True)
    d = pd.read_csv(os.path.join(RUNS, "step0_link_performance", "link_performance.csv"), usecols=["link_id", "length", "time_period", "speed", "date"])
    d["dt"] = pd.to_datetime(d.date, format="%m/%d/%Y")
    d["iso"] = d.dt.dt.strftime("%Y-%m-%d")
    d = d[(d.dt.dt.dayofweek < 5) & ~d.iso.isin(HOLIDAYS_2016)].copy()
    d["hour"] = d.time_period.str[:2].astype(int)
    d["slot"] = d.hour * 4 + d.time_period.str[2:4].astype(int) // 15
    d["month"] = d.dt.dt.month
    vco = pd.read_csv(os.path.join(EV, "T2_fd_parameters.csv")).set_index("detector").v_co
    d["cong"] = d.speed < d.link_id.map(vco)
    L = d.drop_duplicates("link_id").set_index("link_id").length
    pos = {k: MILEPOST[DETS[0]] - MILEPOST[k] for k in DETS}                 # distance in travel direction from 139 (mi)

    rows_s, rows_c = [], []
    for loc, g in [(f"detector {k}", d[d.link_id == k]) for k in DETS] + [("corridor (4 detectors)", d)]:
        a = g.groupby(["month", "hour"]).agg(speed=("speed", "mean"), cong=("cong", "mean")).reset_index()
        for col, rows in [("speed", rows_s), ("cong", rows_c)]:
            p = a.pivot(index="month", columns="hour", values=col).round(3)
            p.insert(0, "location", loc)
            rows.append(p.reset_index())
    pd.concat(rows_s).to_csv(os.path.join(OUT, "hour_month_speed.csv"), index=False)
    pd.concat(rows_c).to_csv(os.path.join(OUT, "hour_month_congested_share.csv"), index=False)

    w = d[d.hour.between(START_H, END_H - 1)]

    pm = w.groupby(["iso", "month"]).speed.mean().reset_index()
    typ = {}
    for s, ms in SEASONS.items():
        g = pm[pm.month.isin(ms)]
        typ[s] = g.iloc[(g.speed - g.speed.median()).abs().argsort().iloc[0]].iso
    pd.DataFrame([dict(season=s, date=x, weekday=pd.Timestamp(x).day_name()) for s, x in typ.items()]).to_csv(os.path.join(OUT, "typical_days.csv"), index=False)

    plt.rcParams.update({"font.size": 8, "font.family": "DejaVu Sans"})
    month_labels = [f"{i} {m}" for i, m in enumerate(MONTHS, 1)]
    for col, fn, cmap, vmin, vmax, ttl in [("speed", "fig_hour_month_speed.png", "RdYlGn", 10, 70, "mean speed (mi/h)"),
                                            ("cong", "fig_hour_month_congested.png", "Reds", 0, 1, "share of 15-min intervals below the cutoff 0.7 v_f")]:
        fig, ax = plt.subplots(1, len(DETS) + 1, figsize=(15, 3.2), sharey=True)
        for a, (loc, g) in zip(ax, [(f"detector {k}", d[d.link_id == k]) for k in DETS] + [("corridor (4 detectors)", d)]):
            p = g.groupby(["month", "hour"])[col].mean().unstack().reindex(index=range(1, 13), columns=range(24))
            im = a.imshow(p.values, aspect="auto", cmap=cmap, vmin=vmin, vmax=vmax, origin="upper", extent=(-0.5, 23.5, 12.5, 0.5))
            a.add_patch(mpatches.Rectangle((START_H - 0.5, 0.5), END_H - START_H, 12, fill=False, ec="k", lw=1.2))
            a.set_title(loc, loc="left"); a.set_xticks(range(0, 24, 3)); a.set_xlabel("hour")
            a.set_yticks(range(1, 13)); a.set_yticklabels(month_labels)
        fig.colorbar(im, ax=ax, shrink=0.85, label=ttl)
        fig.text(0.01, -0.08, "weekdays without holidays, 2016; box = analysis window 13:00-23:00", fontsize=7)
        fig.savefig(os.path.join(OUT, fn), dpi=160, bbox_inches="tight"); plt.close(fig)

    fig, ax = plt.subplots(2, 4, figsize=(15, 7), sharex=True, sharey=True)
    fig.subplots_adjust(hspace=0.35)
    for c, (s, ms) in enumerate(SEASONS.items()):
        for rr, (kind, g) in enumerate([("average weekday", d[d.month.isin(ms)]), (f"typical day {typ[s]}", d[d.iso == typ[s]])]):
            a = ax[rr, c]
            for k in DETS:
                v = g[g.link_id == k].groupby("slot").speed.mean().reindex(range(96))
                y0 = pos[k] - L[k] / 2
                im = a.pcolormesh(np.arange(97) / 4, [y0, y0 + L[k]], v.values[None, :], cmap="RdYlGn", vmin=10, vmax=70, shading="flat")
                a.add_patch(mpatches.Rectangle((0, y0), 24, L[k], fill=False, ec="k", lw=0.8))
                if c == 0:
                    a.annotate(f"detector {k}\n(MP {MILEPOST[k]:.1f})", xy=(0, pos[k]), xytext=(-6, 0), textcoords="offset points", ha="right", va="center",
                               fontsize=7, fontweight="bold", annotation_clip=False)
            a.add_patch(mpatches.Rectangle((START_H, -1), END_H - START_H, 6, fill=False, ec="k", lw=1.0))
            a.set_title(f"{s}\n{kind}", loc="left", fontsize=8); a.set_xticks(range(0, 25, 3)); a.set_yticks([])
            if rr == 1:
                a.set_xlabel("hour")
    ax[0, 0].set_ylim(pos[DETS[-1]] + L[DETS[-1]] / 2 + 0.1, pos[DETS[0]] - L[DETS[0]] / 2 - 0.1)
    for a in ax[:, 0]:
        a.set_ylabel("travel direction (downward)", labelpad=62)
    fig.colorbar(im, ax=ax, orientation="horizontal", fraction=0.04, pad=0.09, aspect=50, label="speed (mi/h)")
    fig.text(0.01, -0.02, "I-10 westbound, detectors in travel order (139 upstream, top; 137 downstream, bottom), each drawn over its section length; "
             "white = no data; vertical box = 13:00-23:00. Queues grow upstream, i.e. upward.", fontsize=7)
    fig.savefig(os.path.join(OUT, "fig_spacetime_seasons.png"), dpi=150, bbox_inches="tight"); plt.close(fig)
    pd.set_option("display.width", 220)
    print(pd.read_csv(os.path.join(OUT, "typical_days.csv")).to_string(index=False))


if __name__ == "__main__":
    main()
