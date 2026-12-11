import json,pathlib,sys,unittest,urllib.request,urllib.error
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'backend'))
from common import ROOT,read
class DatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.catalog=read(ROOT/'datasets/catalog.json')
    def test_actual_counts_and_terminal_identity(self):
        for ident,n,end in [('E1_nominal',1440,24),('E2_withdrawal_failure',1321,1321/60),('E3_sensor_fault',1440,24)]:
            m=next(x for x in self.catalog if x['id']==ident)
            self.assertEqual(m['control_steps'],n);self.assertAlmostEqual(m['duration_s'],end)
            self.assertEqual(len(m['joint_order']),58)
        self.assertNotIn('E1_nominal_attempt1',[x['id'] for x in self.catalog])
    def test_distinct_failure_data_not_team_substitution(self):
        own=read(ROOT/'datasets/E2_withdrawal_failure/replay.json');team=read(ROOT/'datasets/Team_Withdrawal_Failure/replay.json')
        self.assertAlmostEqual(own['timeline'][-1]['depth_mm'],3.739885498939846)
        self.assertAlmostEqual(team['timeline'][-1]['depth_mm'],2.8734368631208733)
        self.assertEqual(team['joints'],[])
    def test_all_declared_fk_targets_pass(self):
        for p in (ROOT/'reports').glob('*_fk_validation.json'):
            checks=read(p);self.assertLess(max(c.get('position_error_m',c.get('position_error_mm',0)/1000) for c in checks),.001)
            self.assertLess(max(c.get('angle_error_deg',c.get('angular_error_deg',0)) for c in checks),.2)
    def test_missing_zero_and_gate_alignment(self):
        data=read(ROOT/'datasets/E3_sensor_fault/replay.json')
        c=next(c for c in data['contact'] if abs(c['sim_time']-8.2)<1e-8)['pairs']['right_hand_peg']
        self.assertFalse(c['force_valid'][0][0][0]);self.assertNotEqual(c['raw_sensor_force_w'][0][0][0],[0,0,0])
        for t,gate in [(8.2,False),(8.3,True),(12.6,False),(12.8,True)]:
            row=next(c for c in data['consumers'] if abs(c['action_time_s']-t)<1e-8)
            self.assertEqual(row['gate'],gate);self.assertEqual(row['action_after_gate'],[0,0])
    def test_full_physics_balance_not_decimated(self):
        data=read(ROOT/'datasets/E1_nominal/replay.json');s=data['summary']
        self.assertEqual(s['support_force_physics_samples'],240)
        self.assertAlmostEqual(s['mean_vertical_support_N'],.5669477524856726)
        hold=[p for p in data['points'] if p['time']>22]
        self.assertAlmostEqual(sum(p['socket_force'][2] for p in hold)/len(hold),s['mean_vertical_support_N'])
    def test_phase_false_positive_preserved(self):
        data=read(ROOT/'datasets/E2_withdrawal_failure/replay.json')
        first=next(e for e in data['events'] if e['events']['stable_engagement']['value'] is True)
        self.assertAlmostEqual(first['sim_time_s'],20.958333333333332)
        self.assertIsNone(first['events']['suspected_slip']['value'])
if __name__=='__main__':unittest.main()
