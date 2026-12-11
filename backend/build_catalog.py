from common import *
from import_experiment import independent,team,RUN_IDS
def build():
    manifests=[independent(k,v) for k,v in RUN_IDS.items()]
    manifests+=[team('Team_Nominal','live_camera_success_002','team_success'),team('Team_Withdrawal_Failure','live_camera_withdrawal_failure_004','team_failure')]
    for p in sorted(RUNS.glob('R*/rl_consumer_records.jsonl')):
        ident={'R0_zero_contact_v2':'R0_Zero_Baseline','R1_resip_contact':'R1_ResiP_Initialized','R2_probe_contact':'R2_Bounded_Probe','R3_fault_contact':'R3_Validity_Aware'}.get(p.parent.name)
        if ident and (p.parent/'result.json').exists() and read(p.parent/'result.json').get('status')!='error':manifests.append(independent(ident,p.parent.name))
    write(ROOT/'datasets/catalog.json',manifests)
    audit=dict(aligned=read(REVIEW/'figures/figS1_reward_audit.csv'),points=read(REVIEW/'data/reward_audit_points.csv'),
        returns=read(REVIEW/'data/reward_returns.csv'),audit=read(REVIEW/'evidence/reward_audit.json'))
    write(ROOT/'datasets/Week5_Reward_Audit/replay.json',audit)
    report={p.name:p.read_text(encoding='utf8') for p in REVIEW.glob('*.md')}
    write(ROOT/'reports/documentation.json',report)
    write(ROOT/'reports/analysis_parameters.json',dict(events=read(REVIEW/'code_patch/contact_event_config.json'),calibration=read(REVIEW/'evidence/calibration.json')))
    import subprocess,sys
    subprocess.run([sys.executable,str(REPO/'tools/analyze_phase_segmentation.py'),'--runs-root',str(RUNS),'--output',str(ROOT/'reports')],check=True)
    print('Catalog ready',len(manifests))
if __name__=='__main__':build()
