from dataclasses import replace
import unittest, random
from trip_lab import Sample,Policy,analyze,fixture,normalize
def s(t,speed,ign=True,eng=True,fix=True):
    return Sample(str(t),t,speed,fix,ign,eng)
class TestActivity(unittest.TestCase):
    def test_main_totals(self):
        self.assertEqual(analyze(fixture())["totals"],{"moving":600,"idle":480,"stationary_engine_off":420,"stationary_engine_unknown":120,"unknown_motion":180})
    def test_partition(self):
        r=analyze(fixture());self.assertEqual(sum(r["totals"].values()),1800)
    def test_trips(self):
        r=analyze(fixture());self.assertEqual([(x["start"],x["end"]) for x in r["trip_candidates"]],[(120,480),(780,1140),(1620,1740)])
    def test_short_stop_bridge(self):
        r=analyze(fixture());self.assertEqual([x["bridged_stop_s"] for x in r["trip_candidates"]],[120,120,0])
    def test_long_stop_exact(self):
        r=analyze(fixture());self.assertEqual(sum(x["confirmed"] for x in r["stops"]),2)
    def test_stop_vs_idle(self):
        self.assertEqual(len(analyze(fixture())["stops"]),6)
    def test_engine_unknown(self):
        self.assertEqual(analyze([s(0,0,eng=None),s(60,0,eng=None)])["totals"]["stationary_engine_unknown"],60)
    def test_ignition_on_engine_off(self):
        self.assertEqual(analyze([s(0,0,eng=False),s(60,0,eng=False)])["totals"]["stationary_engine_off"],60)
    def test_moving_engine_off(self):
        self.assertEqual(analyze([s(0,30,False,False),s(60,30,False,False)])["totals"]["moving"],60)
    def test_gap(self):
        r=analyze([s(0,0),s(91,0)]);self.assertEqual(r["totals"]["unknown_motion"],91)
    def test_gap_exact(self):
        self.assertEqual(analyze([s(0,0),s(90,0)])["totals"]["idle"],90)
    def test_no_gap_edge(self):
        self.assertEqual(analyze([s(0,0,False),s(91,0,True)])["ignition_events"],[])
    def test_edge_within_gap(self):
        self.assertEqual(analyze([s(0,0,False),s(90,0,True)])["ignition_events"][0]["observed_at"],90)
    def test_ignition_unknown(self):
        self.assertFalse(analyze([s(0,0,None),s(60,0,True)])["ignition_events"])
    def test_ignition_independent_of_fix(self):
        self.assertEqual(len(analyze([s(0,0,False,fix=False),s(60,0,True,fix=False)])["ignition_events"]),1)
    def test_invalid_fix(self):
        self.assertEqual(analyze([s(0,20),s(60,20,fix=False)])["totals"]["unknown_motion"],60)
    def test_negative_speed(self):
        self.assertEqual(analyze([s(0,-1),s(60,20)])["totals"]["unknown_motion"],60)
    def test_missing_speed(self):
        self.assertEqual(analyze([s(0,None),s(60,20)])["totals"]["unknown_motion"],60)
    def test_nan_speed(self):
        self.assertEqual(analyze([s(0,float("nan")),s(60,20)])["totals"]["unknown_motion"],60)
    def test_hysteresis(self):
        self.assertEqual(analyze([s(0,6),s(60,3),s(120,1),s(180,1)])["totals"]["moving"],120)
    def test_initial_intermediate(self):
        self.assertEqual(analyze([s(0,3),s(60,3)])["totals"]["unknown_motion"],60)
    def test_hysteresis_reset_after_gap(self):
        self.assertEqual(analyze([s(0,6),s(60,6),s(200,3),s(260,3)])["totals"]["unknown_motion"],200)
    def test_engine_end_missing(self):
        self.assertEqual(analyze([s(0,0,eng=True),s(60,0,eng=None)])["totals"]["stationary_engine_unknown"],60)
    def test_dedup(self):
        p=fixture();self.assertEqual(analyze(p),analyze(p+[p[1]]))
    def test_order(self):
        p=fixture();self.assertEqual(analyze(p),analyze(list(reversed(p))))
    def test_conflicting_id(self):
        p=s(0,0)
        with self.assertRaises(ValueError):normalize([p,replace(p,speed=10)])
    def test_same_time(self):
        p=s(0,0)
        with self.assertRaises(ValueError):normalize([p,replace(p,event_id="other")])
    def test_empty_and_single(self):
        for p in ([],[s(0,2)]):self.assertEqual(analyze(p)["window_s"],0)
    def test_no_extrapolation(self):
        self.assertEqual(analyze([s(0,0),s(30,0)])["totals"]["idle"],30)
    def test_short_motion_not_qualifying(self):
        self.assertEqual(analyze([s(0,20),s(30,0),s(60,0)])["qualifying_trips"],0)
    def test_uncertain_end(self):
        self.assertEqual(analyze([s(0,20),s(60,0),s(120,0)])["trip_candidates"][0]["end_reason"],"unconfirmed_tail_stop")
    def test_unknown_splits(self):
        self.assertEqual(analyze([s(0,20),s(60,20),s(200,20),s(260,20)])["qualifying_trips"],2)
    def test_policy_validation(self):
        with self.assertRaises(ValueError):Policy(start_kmh=2,stop_kmh=5)
    def test_invalid_ignition_type(self):
        with self.assertRaises(ValueError):normalize([replace(s(0,0),ignition=1)])
if __name__=="__main__":unittest.main()
