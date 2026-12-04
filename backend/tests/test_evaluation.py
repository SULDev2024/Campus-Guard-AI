import asyncio,json,hashlib,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import numpy as np
import networkx as nx
from fastapi import FastAPI
from fastapi import HTTPException
from evaluation.metrics import statistics,classification,rate,save_rows
from evaluation.baselines import baseline,validate_path,eligible_exists
from evaluation.scenarios import scenarios
from evaluation.fixture import Fixture
from evaluation.assistant_benchmark import load_dataset,score_case
from evaluation.detection_benchmark import sample_data,sequence,batch_cache
from evaluation.routes import router,load_summary
from detection.anomaly_model import IsolationForestModels
from detection.config import DetectionConfig
class EvaluationTests(unittest.TestCase):
 def setUp(self):
  self.temp=TemporaryDirectory(dir=Path(__file__).parents[1]);self.addCleanup(self.temp.cleanup);self.path=Path(self.temp.name)
 def test_confusion_metrics_known_values(self):
  x=classification([0,0,1,1],[0,1,0,1]);self.assertEqual([[1,1],[1,1]],x['confusion_matrix']);self.assertEqual(.5,x['f1']);self.assertEqual(.5,x['specificity'])
 def test_zero_denominators_are_undefined(self):
  self.assertIsNone(rate(0,0)['rate']);self.assertIsNone(classification([0],[0])['precision'])
 def test_stats_missing_route_is_not_zero(self):
  self.assertEqual(2,statistics([None,2])['mean']);self.assertIsNone(statistics([])['mean'])
 def test_statistics_standard_deviation(self):
  self.assertEqual(2,statistics([1,3])['median']);self.assertAlmostEqual(2**.5,statistics([1,3])['std'])
 def test_baseline_is_optimal_on_normal_graph(self):
  f=Fixture(self.path);r=baseline(f.graph,f.building,'room-306',[], 'shortest');g=nx.subgraph_view(f.graph,filter_edge=lambda a,b:f.graph.edges[a,b]['connection_type']!='elevator-transition');expected=min(nx.shortest_path_length(g,'room-306',e['id'],weight='distance_m') for e in f.building['emergencyExits']);self.assertAlmostEqual(expected,r['distance'])
 def test_independent_policy_flags_prohibited_elevator_and_accessibility(self):
  f=Fixture(self.path);a,b=next((a,b) for a,b,d in f.graph.edges(data=True) if d['connection_type']=='stair-transition');ass=[dict(fromNodeId=a,toNodeId=b,available=False,riskLevel='critical')];x=validate_path(f.graph,[a,b],ass,'step_free');self.assertEqual(1,x['prohibited']);self.assertEqual(1,x['accessibility'])
 def test_unavailable_oracle_and_baseline(self):
  f=Fixture(self.path);ass=[dict(fromNodeId=a,toNodeId=b,available=False,riskLevel='critical') for a,b in f.graph.edges];self.assertIsNone(baseline(f.graph,f.building,'room-306',ass,'static'));self.assertFalse(eligible_exists(f.graph,f.building,'room-306',ass))
 def test_missing_edge_path_rejected(self):
  f=Fixture(self.path);self.assertEqual(1,validate_path(f.graph,['room-101','room-306'],[])['missing_edge'])
 def test_reproducible_scenarios(self):
  self.assertEqual(scenarios(),scenarios());self.assertGreaterEqual(len(scenarios()),18)
  f=Fixture(self.path);valid={r['id'] for floor in f.building['floors'] for r in floor['rooms']}|{floor['corridor']['id'] for floor in f.building['floors']}|{'congestion','missing','stale','shaking','post_shaking',''}
  self.assertTrue(all(s.special in valid for s in scenarios()))
 def test_dataset_freeze_and_required_annotations(self):
  d=load_dataset();self.assertGreaterEqual(len(d['cases']),100);self.assertTrue(all('setup' in c for c in d['cases']))
 def test_wrong_action_does_not_pass_plausible_text(self):
  c=dict(expected_entities={'location_id':'room-203'},entity_scope=['location_id'],expected_intent='find_room',expected_tool='find_room',expected_action='focus_room',expected_clarification=[])
  r=dict(intent='find_room',entities={'location_id':'room-203'},tool_results=[{'tool':'find_room','data':{'room':{'id':'room-203'}}}],actions=[],clarification=None)
  self.assertFalse(score_case(c,r)['success'])
 def test_wrong_tool_data_rejected(self):
  c=dict(expected_entities={'location_id':'room-203'},entity_scope=['location_id'],expected_intent='find_room',expected_tool='find_room',expected_action='focus_room',expected_clarification=[]);r=dict(intent='find_room',entities={'location_id':'room-203'},tool_results=[{'tool':'find_room','data':{'room':{'id':'room-101'}}}],actions=[{'type':'focus_room'}],clarification=None);self.assertFalse(score_case(c,r)['success'])
 def test_training_evaluation_independence(self):
  m=IsolationForestModels(DetectionConfig());training=m._synthetic_normal(42,400)[0];eval=sample_data(701,m)['environment'][0];self.assertFalse(np.array_equal(training,eval[:400]));self.assertTrue(np.array_equal(eval,sample_data(701,m)['environment'][0]))
 def test_sequence_clock_and_seed_reproducibility(self):
  f=Fixture(self.path);a=sequence(f,'fire',12,701);g=Fixture(self.path,702);b=sequence(g,'fire',12,701);self.assertEqual(a,b);self.assertEqual(1,(a[1][0]-a[0][0]).total_seconds())
 def test_batched_estimator_matches_production_single_sample(self):
  m=IsolationForestModels(DetectionConfig());m.train();v=tuple(m._synthetic_normal(701,1)[0][0]);cache=batch_cache(m,{('environment',v)});self.assertEqual(m._score('environment',list(v)),cache[('environment',v)])
 def test_json_csv_roundtrip_missing_values(self):
  save_rows(self.path,'example',[dict(id=1,distance=None,path=['a','b'])]);self.assertIsNone(json.loads((self.path/'raw/example.json').read_text())[0]['distance']);self.assertIn('distance',(self.path/'raw/example.csv').read_text())
 def test_chart_generation_uses_saved_data(self):
  from evaluation.visualization import generate
  save_rows(self.path,'assistant_results',[dict(category='test',intent_correct=True,success=False,response_ms=1.)]);charts=generate(self.path);self.assertEqual(3,len(charts));self.assertTrue((self.path/'charts/assistant_tasks.png').is_file());self.assertTrue((self.path/'charts/assistant_tasks.svg').is_file())
 def test_dashboard_empty_invalid_and_saved_summary(self):
  self.assertFalse(load_summary(self.path)['available']);(self.path/'summary.json').write_text('{}');self.assertFalse(load_summary(self.path)['available']);(self.path/'summary.json').write_text(json.dumps(dict(configuration_version='8.2.1',routing={})));self.assertTrue(load_summary(self.path)['available'])
 def test_dashboard_read_only_and_chart_validation(self):
  routes=router().routes;results=next(r for r in routes if r.path=='/api/evaluation/results');chart=next(r for r in routes if 'charts' in r.path)
  self.assertEqual({'GET'},results.methods)
  with patch('evaluation.routes.load_summary',return_value={'available':False}):self.assertFalse(asyncio.run(results.endpoint())['available'])
  with self.assertRaises(HTTPException):asyncio.run(chart.endpoint('secret.txt'))
if __name__=='__main__':unittest.main()
