"""The public workflow (02_code/qvdf_public_35ba916/test.py) with the analysis window 13:00-23:00.

Identical to test.py except period_list, which comes from common.PERIOD ('1300_2300' instead of '0700_2100').
Run inside the run folder that holds link_performance.csv.
"""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from common import CODE, LOS, PERIOD  # noqa: E402
sys.path.insert(0, CODE)
import data2supplymodel as ds  # noqa: E402

period_list = [PERIOD]
ds.define_demand_period(period_list, measurement_file='link_performance.csv')
ds.define_corridor(corridor_name='I10', link_measurement_file='corridor_measurement.csv')
ds.calibrate_fundamental_diagram(ft_list='all', at_list='all', measurement_file='corridor_measurement_I10.csv')
ds.calibrate_vdf(measurement_file='fd_corridor_measurement_I10.csv', level_of_service=LOS)
ds.generateTimeDependentQueue(link_file='fd_corridor_measurement_I10_training_set.csv')
