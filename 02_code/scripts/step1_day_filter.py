"""Step 1: keep weekdays without holidays.

Input : 03_runs/step0_link_performance/link_performance.csv (all dates, 24 h, 15 min; from step 0)
Output: 03_runs/step0_link_performance/link_performance_wkday.csv (the input of the P2 workflow)
        01_input/day_lists/holidays_2016.csv, day_list_P2.csv (every date with kept / reason)
"""
import os

import pandas as pd

from common import DAYS, HOLIDAYS_2016, RUNS


def main():
    s0 = os.path.join(RUNS, "step0_link_performance")
    lp = pd.read_csv(os.path.join(s0, "link_performance.csv"))
    d = pd.to_datetime(lp.date, format="%m/%d/%Y")
    iso = d.dt.strftime("%Y-%m-%d")
    os.makedirs(DAYS, exist_ok=True)
    pd.DataFrame([dict(date=k, holiday=v, weekday=pd.Timestamp(k).day_name()) for k, v in HOLIDAYS_2016.items()]).to_csv(
        os.path.join(DAYS, "holidays_2016.csv"), index=False)
    days = pd.DataFrame({"date": lp.date, "iso": iso, "dow": d.dt.dayofweek}).drop_duplicates("date").sort_values("iso")
    days["reason"] = ""
    days.loc[days.dow >= 5, "reason"] = "weekend"
    days.loc[days.iso.isin(HOLIDAYS_2016), "reason"] = "holiday"
    days["kept"] = days.reason == ""
    days[["iso", "date", "dow", "kept", "reason"]].rename(columns={"iso": "date_iso", "date": "date_raw"}).to_csv(
        os.path.join(DAYS, "day_list_P2.csv"), index=False)
    keep = set(days.loc[days.kept, "date"])
    out = lp[lp.date.isin(keep)]
    out.to_csv(os.path.join(s0, "link_performance_wkday.csv"), index=False)
    print(f"dates: {len(days)}, weekend {int((days.reason == 'weekend').sum())}, holiday {int((days.reason == 'holiday').sum())}, kept {len(keep)}")
    print(f"rows: {len(lp):,} -> {len(out):,}")


if __name__ == "__main__":
    main()
