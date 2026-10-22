"""Data-quality tables for the Phoenix PM test P2 -> 04_data_quality/.

  DQ1_day_list_summary.csv          dates per month: in the raw files, weekend, holiday, kept
  DQ2_detector_coverage.csv         per detector: kept dates, dates removed by the code's outlier screen,
                                    days on which the code dropped 15-min records inside 13:00-23:00 because the
                                    volume or the speed is 0 (model_fundamental_diagrams._read_data), so the day
                                    has fewer than 40 intervals
  DQ3_outlier_screen_dates.csv      the dates the public code removed per detector (outlier screen)
  DQ4_pm_bottleneck_censoring.csv   hour of the minimum speed t2, onset/clearance, episodes cut at 13:00 or 23:00
  DQ5_freeflow_speed_by_month.csv   median speed of the uncongested records (density < 20 veh/mi/lane) by month: a
                                    jump between months points to a sensor change, not to traffic
Usage: python 02_code/scripts/data_quality.py   (after the P2 workflow)
"""
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from common import DAYS, DETS, DQ, END_H, RUN, START_H  # noqa: E402

N_INT = (END_H - START_H) * 4


def clock_h(s):
    return s.str[:2].astype(float) + s.str[3:5].astype(float) / 60


def main():
    os.makedirs(DQ, exist_ok=True)
    days = pd.read_csv(os.path.join(DAYS, "day_list_P2.csv"))
    days["month"] = days.date_iso.str[:7]
    t = days.groupby("month").agg(dates_in_raw=("date_iso", "size"), weekend=("reason", lambda r: int((r == "weekend").sum())),
                                  holiday=("reason", lambda r: int((r == "holiday").sum())), kept=("kept", "sum")).reset_index()
    t.loc[len(t)] = dict(month="total", dates_in_raw=int(t.dates_in_raw.sum()), weekend=int(t.weekend.sum()), holiday=int(t.holiday.sum()), kept=int(t.kept.sum()))
    t.to_csv(os.path.join(DQ, "DQ1_day_list_summary.csv"), index=False)

    lp = pd.read_csv(os.path.join(RUN, "link_performance.csv"), usecols=["link_id", "date", "time_period"])
    lp = lp[lp.time_period.str[:2].astype(int).between(START_H, END_H - 1)]
    cm = pd.read_csv(os.path.join(RUN, "corridor_measurement_I10.csv"), usecols=["link_id", "date"]).drop_duplicates()
    per = pd.read_csv(os.path.join(RUN, "fd_corridor_measurement_I10_training_set_per_day.csv"))
    fd = pd.read_csv(os.path.join(RUN, "fd_corridor_measurement_I10.csv"), usecols=["link_id", "date"])
    nint = fd.groupby(["link_id", "date"]).size()
    rows, scr = [], []
    for k in DETS:
        din = set(lp[lp.link_id == k].date)
        dkeep = set(cm[cm.link_id == k].date)
        n = nint.loc[k]
        nk = n[n.index.isin(dkeep)]
        rows.append(dict(detector=k, weekday_dates_with_data=len(din), removed_by_outlier_screen=len(din - dkeep), detector_days_used=len(dkeep),
                         days_with_dropped_intervals=int((nk < N_INT).sum()), fewest_intervals=int(nk.min()), intervals_per_full_day=N_INT,
                         days_in_fit_table=int((per.link_id == k).sum())))
        scr += [dict(detector=k, date=d) for d in sorted(din - dkeep, key=lambda x: pd.to_datetime(x))]
    pd.DataFrame(rows).to_csv(os.path.join(DQ, "DQ2_detector_coverage.csv"), index=False)
    pd.DataFrame(scr).to_csv(os.path.join(DQ, "DQ3_outlier_screen_dates.csv"), index=False)

    pos = per[per.b_congestion_duration > 0]
    rows = []
    for k in DETS:
        g = pos[pos.link_id == k]
        t0, t3 = clock_h(g.benchmark_t0), clock_h(g.benchmark_t3)
        rows.append(dict(detector=k, days=int((per.link_id == k).sum()), congested_days=len(g),
                         t2_median_h=g.t2.median(), t2_p10_h=g.t2.quantile(0.1), t2_p90_h=g.t2.quantile(0.9),
                         share_t2_15_to_19h=float(((g.t2 >= 15) & (g.t2 < 19)).mean()),
                         t0_median_h=t0.median(), t3_median_h=t3.median(),
                         episodes_cut_at_13h=int((g.benchmark_t0 == f"{START_H:02d}:00").sum()),
                         episodes_cut_at_23h=int((g.benchmark_t3 == f"{END_H:02d}:00").sum())))
    pd.DataFrame(rows).to_csv(os.path.join(DQ, "DQ4_pm_bottleneck_censoring.csv"), index=False)
    cm = pd.read_csv(os.path.join(RUN, "corridor_measurement_I10.csv"), usecols=["link_id", "date", "speed", "density"])
    cm = cm[(cm.density > 0) & (cm.density < 20)]
    cm["month"] = pd.to_datetime(cm.date, format="%m/%d/%Y").dt.month
    t = cm.groupby(["link_id", "month"]).speed.median().unstack().round(1).loc[DETS]
    t["max_minus_min"] = t.max(axis=1) - t.min(axis=1)
    t.reset_index().rename(columns={"link_id": "detector"}).to_csv(os.path.join(DQ, "DQ5_freeflow_speed_by_month.csv"), index=False)
    for f in sorted(os.listdir(DQ)):
        print(f); print(pd.read_csv(os.path.join(DQ, f)).head(15).to_string()); print()


if __name__ == "__main__":
    main()
