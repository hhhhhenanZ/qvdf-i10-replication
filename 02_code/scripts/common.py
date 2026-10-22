"""All settings of the Phoenix PM test (P2). Every other script imports from here.

P2 = public QVDF code (asu-trans-ai-lab/QVDF @ 35ba916), unchanged, on the raw ADOT I-10 WB 2016 data,
15-min intervals, counted volume, S3 fitted by the code. Only two things differ from the previous run
(07_cbi_qvdf_test/03_runs/runB_from_raw):
  days    weekdays only, holidays excluded
  window  13:00-23:00 (was 07:00-21:00)
"""
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CODE = os.path.join(ROOT, "02_code", "qvdf_public_35ba916")
SCR = os.path.join(ROOT, "02_code", "scripts")
RAW = os.path.join(ROOT, "01_input", "raw_adot_i10_2016")
DAYS = os.path.join(ROOT, "01_input", "day_lists")
RUNS = os.path.join(ROOT, "03_runs")
RUN = os.path.join(RUNS, "P2_wkday_1323")
FOLDS = os.path.join(RUNS, "folds")
DQ = os.path.join(ROOT, "04_data_quality")
CMP = os.path.join(ROOT, "05_compare")
EV = os.path.join(CMP, "eval")

PERIOD = "1300_2300"          # analysis window (public code: period_list)
START_H, END_H = 13, 23
DT_MIN = 15
LOS = 0.7                     # cutoff v_co = 0.7 v_f (public code, level_of_service)
DETS = [139, 84, 78, 137]     # travel order (R1 road order 1-4)

# Holidays 2016: federal holidays (observed dates) + Friday after Thanksgiving + weekday after Christmas
HOLIDAYS_2016 = {
    "2016-01-01": "New Year's Day",
    "2016-01-18": "Martin Luther King Jr. Day",
    "2016-02-15": "Washington's Birthday",
    "2016-05-30": "Memorial Day",
    "2016-07-04": "Independence Day",
    "2016-09-05": "Labor Day",
    "2016-10-10": "Columbus Day",
    "2016-11-11": "Veterans Day",
    "2016-11-24": "Thanksgiving Day",
    "2016-11-25": "Friday after Thanksgiving",
    "2016-12-26": "Christmas Day (observed)",
    "2016-12-27": "weekday after Christmas",
}
