import unittest
from datetime import datetime,timezone
from backend.domain.risk import classify,recommend,summarize
from backend.domain.geometry import sample_route
from backend.domain.service import plan,handle_plan

class RiskTests(unittest.TestCase):
    def test_wind_thresholds(self):
        for wind,expected in [(24.99,0),(25,1),(34.99,1),(35,2),(45,3),(55,4)]:
            with self.subTest(wind=wind): self.assertEqual(classify(wind,0,0,0)['score'],expected)
    def test_load_boundaries(self):
        for wind,load,expected in [(45,30000,3),(45,30001,4),(35,40000,2),(35,40001,3),(55,0,4)]:
            self.assertEqual(classify(wind,0,0,load)['score'],expected)
    def test_precipitation_boundaries(self):
        for rain,expected in [(.099,0),(.1,1),(.25,2),(.5,3),(1,3),(1.001,4)]:
            self.assertEqual(classify(0,rain,0,0)['score'],expected)
        for snow,expected in [(.49,0),(.5,1),(1,2),(2,3),(3,3),(3.01,4)]:
            self.assertEqual(classify(0,0,snow,0)['score'],expected)
    def test_invalid_weather(self):
        for bad in [-1,float('nan'),float('inf')]:
            with self.assertRaises(ValueError): classify(bad,0,0,0)
    def test_demo_invariants(self):
        for interval in (10,25,50):
            d=plan(dict(origin='Chicago',destination='Nashville',load=42000,interval=interval,mode='demo',departure=datetime.now(timezone.utc).isoformat()))
            self.assertEqual(len(d['routes']),3)
            self.assertTrue(all(len(c['hours'])==49 for c in d['corridor']))
            for r in d['routes']:
                self.assertAlmostEqual(sum(r['summary']['riskMiles'].values()),r['summary']['distanceMiles'])
                self.assertAlmostEqual(r['checkpoints'][-1]['elapsedSeconds'],r['durationSeconds'])
                for a,b in zip(r['checkpoints'],r['checkpoints'][1:]):
                    self.assertLessEqual(b['mile']-a['mile'],interval+.001)
    def test_invalid_requests(self):
        for body in (b'null',b'[]',b'{',b'{}'):
            self.assertEqual(handle_plan(body)[1],400)
    def test_no_travel_excluded(self):
        self.assertIsNone(recommend([{'id':'a','summary':{'eligible':False}}]))
    def test_recommendation_priority(self):
        def route(id,severe,high,average,seconds):
            return {'id':id,'summary':{'eligible':True,'riskMiles':{'Severe':severe,'High':high},'averageRisk':average,'durationSeconds':seconds}}
        self.assertEqual(recommend([route('fast',1,0,0,1),route('safe',0,10,2,999)]),'safe')

if __name__=='__main__': unittest.main()
