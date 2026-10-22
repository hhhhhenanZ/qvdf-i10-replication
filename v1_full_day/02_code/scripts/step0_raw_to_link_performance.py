"""Step 0: ADOT I-10 WB raw 5-min lane data -> link_performance.csv (input of the public QVDF workflow).

The public repository (asu-trans-ai-lab/QVDF @ 35ba916) starts from a prepared
`link_performance.csv` (15-min, one row per detector-link and interval, 136,032 rows).
The code that produced it from the ADOT exports is not in the repository. This script
rebuilds it from the two raw files and states every rule. `step0_compare.py` checks the
result row by row against the repository file.

Rules (each one was checked against the repository file, see 05_compare/step0_*):
  detectors   78, 84, 137, 139 (141 is not in the public file)
  lanes       general-purpose mainline lanes only, lane_descr = 'lane1'...'laneN';
              HOV lane and ramp lanes ('entr ...', 'exit ...') excluded
              -> 78: 4, 84: 4, 137: 3, 139: 5 lanes
  volume      15-min volume = sum over the GP lanes of the three 5-min counts (veh per 15 min, all lanes)
  lane-days   a lane enters a day only if it has both a volume row and a speed row that day
              (detector 139 has no lane2 speed on 53 days; its lane2 volume is then left out too)
  speed       per lane, mean of the non-zero 5-min speeds in the 15 min (0 = no reading);
              a lane-interval without a non-zero reading takes that lane's previous 15-min value
              (chronological, carried across days); then the arithmetic mean over lanes.
              This reproduces 134,013 of 136,032 rows exactly; 2,019 rows (533 inside 07:00-21:00)
              differ, all on intervals with missing speed readings, whose fill rule in the original
              preparation is not documented
  dates       all dates in the raw files except 12/31/2016 (not in the public file)
  date_id     100 * month + weekday (Monday = 0)
  link fields length, road_order, nodes, speed_limit as in the public file (corridor table below)
  periods     assignment_period 1800_0600, 0600_0900, 0900_1400, 1400_1800 by interval start

Usage: python step0_raw_to_link_performance.py <I10-vol.csv> <I10-mph.csv> <out link_performance.csv>
"""
import sys

import numpy as np
import pandas as pd

# corridor table: link_id -> road_order, length (mi), from/to node (values of the public link_performance.csv)
LINKS = {
    137: dict(road_order=37, length=1.30, from_node_id=1, to_node_id=2),
    78: dict(road_order=78, length=1.04, from_node_id=3, to_node_id=4),
    84: dict(road_order=84, length=1.14, from_node_id=5, to_node_id=6),
    139: dict(road_order=139, length=1.11, from_node_id=7, to_node_id=8),
}
LINK_ORDER = [137, 78, 84, 139]
SPEED_LIMIT = 70
DROP_DATES = {"12/31/2016"}


def period_of(hhmm):
    h = int(hhmm[:2])
    if 6 <= h < 9:
        return "0600_0900"
    if 9 <= h < 14:
        return "0900_1400"
    if 14 <= h < 18:
        return "1400_1800"
    return "1800_0600"


def long_format(df, value):
    cols = [c for c in df.columns if c.startswith("H")]
    d = df[df.lane_descr.str.fullmatch(r"lane\d")].melt(
        id_vars=["det_num", "date", "lane_descr"], value_vars=cols, var_name="h", value_name=value)
    m = d.h.str[1:3].astype(int) * 60 + d.h.str[3:5].astype(int)
    d["t15"] = (m // 15) * 15
    return d


def main(vol_file, spd_file, out_file):
    vol = pd.read_csv(vol_file)
    spd = pd.read_csv(spd_file)
    vol = vol[vol.det_num.isin(LINKS) & ~vol.date.isin(DROP_DATES)]
    spd = spd[spd.det_num.isin(LINKS) & ~spd.date.isin(DROP_DATES)]

    v = long_format(vol, "count")
    s = long_format(spd, "mph")
    lanes = v.groupby("det_num").lane_descr.nunique()
    # a lane enters a day only if it has both a volume row and a speed row that day
    both = v[["det_num", "date", "lane_descr"]].drop_duplicates().merge(
        s[["det_num", "date", "lane_descr"]].drop_duplicates())
    v = v.merge(both)
    s = s.merge(both)
    V = v.groupby(["det_num", "date", "t15"])["count"].sum(min_count=1).rename("volume")
    # speed: per lane, mean of the non-zero 5-min speeds in the 15 min (0 = no reading);
    # a lane-interval without any non-zero reading takes that lane's previous 15-min value
    # (chronological, carried across days); then the mean over lanes
    s["mph"] = s.mph.where(s.mph > 0)
    s["_dt"] = pd.to_datetime(s.date, format="%m/%d/%Y")
    lm = (s.groupby(["det_num", "lane_descr", "_dt", "date", "t15"])["mph"].mean()
          .rename("lm").reset_index().sort_values(["det_num", "lane_descr", "_dt", "t15"]))
    lm["filled"] = lm.lm.isna()
    lm["lm"] = lm.groupby(["det_num", "lane_descr"]).lm.ffill()
    S = lm.groupby(["det_num", "date", "t15"]).agg(speed=("lm", "mean"), speed_filled=("filled", "any"))
    out = pd.concat([V, S], axis=1).reset_index()

    out["link_id"] = out.det_num
    for k in ["road_order", "length", "from_node_id", "to_node_id"]:
        out[k] = out.link_id.map({i: LINKS[i][k] for i in LINKS})
    out["lanes"] = out.link_id.map(lanes)
    out["FT"] = out.link_id
    out["AT"] = 0
    out["dir_flag"] = 1
    a = out.t15
    b = a + 15
    out["time_period"] = [f"{x // 60:02d}{x % 60:02d}_{(y // 60) % 24 if y < 1440 else 24:02d}{y % 60:02d}" for x, y in zip(a, b)]
    out["time_period"] = out.time_period.str.replace("_2400", "_0000")
    out["assignment_period"] = out.time_period.str[:4].map(period_of)
    out["speed_limit"] = SPEED_LIMIT
    dt = pd.to_datetime(out.date, format="%m/%d/%Y")
    out["weekday"] = dt.dt.weekday
    out["date_id"] = 100 * dt.dt.month + out.weekday
    out["corridor_name"] = "I10"
    out["_lo"] = out.link_id.map({k: i for i, k in enumerate(LINK_ORDER)})
    out = out.assign(_dt=dt).sort_values(["_lo", "_dt", "t15"])
    cols = ["link_id", "road_order", "lanes", "length", "from_node_id", "to_node_id", "FT", "AT", "dir_flag",
            "time_period", "assignment_period", "volume", "speed", "speed_limit", "date", "date_id", "weekday",
            "corridor_name"]
    out[cols].to_csv(out_file, index=False)
    print(f"wrote {out_file}: {len(out)} rows; lanes {lanes.to_dict()}; "
          f"missing volume {out.volume.isna().sum()}, speed filled {int(out.speed_filled.sum())}, "
          f"still missing speed {out.speed.isna().sum()}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
