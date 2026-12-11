"""Read-only import of real experiment records; recorded truth stays labelled offline."""
import argparse,sys
import numpy as np
from common import *
from export_trajectory import validate_fk

RUN_IDS={'E1_nominal':'E1_nominal_attempt2','E2_withdrawal_failure':'E2_upward_failure','E3_sensor_fault':'E3_missing_stale'}
DISPLAY={'R0_Zero_Baseline':'R0 — Zero Baseline','R1_ResiP_Initialized':'R1 — ResiP Initialized','R2_Bounded_Probe':'R2 — Bounded Probe','R3_Validity_Aware':'R3 — Validity-aware Probe','E1_nominal':'E1 — Nominal Insertion','E2_withdrawal_failure':'E2 — Withdrawal Failure','E3_sensor_fault':'E3 — Sensor Fault Injection'}
ALIASES={'E1_nominal':'success','E2_withdrawal_failure':'failure','E3_sensor_fault':'fault'}

def validate_sequence(rows,run,episode):
    times=[r.get('sim_time_s',r.get('sim_time')) for r in rows]
    assert all(b>a for a,b in zip(times,times[1:])), 'Time is not strictly monotone'
    assert {r['episode_id'] for r in rows}=={episode},'Cross-episode contamination'
    steps=[r['control_step'] for r in rows];assert len(set(steps))==len(steps),'Duplicate control steps'

def independent(ident,run=None):
    run=run or RUN_IDS[ident];folder=RUNS/run;dest=ROOT/'datasets'/ident;dest.mkdir(parents=True,exist_ok=True)
    paths=[folder/name for name in ['metrics.jsonl','contact_pairs.jsonl','peg_contact_diagnostic.jsonl','contact_events.jsonl','contact_consumers.jsonl','episode_events.jsonl','result.json','effective_config.json']]
    metrics,contacts,points,events,consumers,terminal,result,config=map(read,paths)
    for consumer in consumers:
        consumer['action_time_s']=(consumer['action_control_step']-1)/60
        value=consumer['input_valid'];consumer['gate']=bool(value[0] if isinstance(value,list) else value)
    reset=result['resets'][0];episode=reset['episode_id'];validate_sequence(metrics,run,episode)
    order=reset['joint_order'];assert len(order)==58 and len(set(order))==58
    for m in metrics:
        for key in ['joint_pos_rad','joint_vel_rad_s','position_target_rad']:
            assert len(m[key])==len(order) and np.isfinite(m[key]).all()
    assert len(contacts)==len(metrics)*2 and len(points)==len(contacts)
    for m,c in zip(metrics,contacts[1::2]):assert m['control_step']==c['control_step'] and abs(m['sim_time_s']-c['sim_time'])<1e-7
    assert terminal[0]['completed_control_steps']==len(metrics)
    assert abs(terminal[0]['completed_sim_time_s']-metrics[-1]['sim_time_s'])<1e-7
    fk_checks=validate_fk(run,metrics,reset)
    write(ROOT/'reports'/(ident+'_fk_validation.json'),fk_checks)
    alias=ALIASES.get(ident);aligned=read(REVIEW/'data'/(alias+'_aligned.csv.gz')) if alias else []
    # New experiments use the reusable existing analysis; never copy another run's derived values.
    if not alias:
        sys.path.insert(0,str(REPO/'tools'));from analyze_week6_contact import analyze_run
        aligned=analyze_run(folder)[0]
    bookmarks=[];previous=None
    for m in metrics:
        if m['stage']!=previous:bookmarks.append(dict(name=m['stage'].replace('_',' ').title(),time=m['sim_time_s']-1/60,kind='controller'));previous=m['stage']
    retreat=[m for m in metrics if m['stage']=='retreat']
    discoveries=[('Full-hand Re-contact',next((m for m in retreat if m['peg_contact_diagnostic']['right_hand_point_force_sum_N']>.02),None)),
        ('Geometry Failure',next((m for m in retreat if not m['week6_evaluation']['geometry_pass']),None)),
        ('Depth Below 45 mm',next((m for m in retreat if m['insertion_geometry']['depth_m']<.045),None))]
    for name,m in discoveries:
        if m:bookmarks.append(dict(name=name,time=m['sim_time_s'],kind='offline physics'))
    first_stable=next((e for e in events if e['events']['stable_engagement']['value'] is True),None)
    if first_stable:bookmarks.append(dict(name='Stable Engagement Candidate',time=first_stable['sim_time_s'],kind='inferred candidate'))
    for c in contacts:
        if c['pairs']['right_hand_peg'].get('fault')!='none':
            kind=c['pairs']['right_hand_peg']['fault']
            if not any(b['name']==kind for b in bookmarks):bookmarks.append(dict(name=kind,time=c['sim_time'],kind='observation injection'))
    bookmarks.append(dict(name='Termination',time=metrics[-1]['sim_time_s'],kind='terminal'))
    init=dict(time=0.,q=reset['joint_pos_rad'],qd=reset['joint_vel_rad_s'],target=reset['position_target_rad'])
    trajectory=[init]+[dict(time=m['sim_time_s'],q=m['joint_pos_rad'],qd=m['joint_vel_rad_s'],target=m['position_target_rad']) for m in metrics]
    objects=[dict(time=0.,peg=reset['object_states']['peg'][:7],socket=reset['object_states']['socket'][:7])]+[dict(time=m['sim_time_s'],peg=m['peg_xyz_wxyz'],socket=m['socket_xyz_wxyz']) for m in metrics]
    sparse=[]
    for p,c in zip(points,contacts):
        sparse.append(dict(time=p['sim_time_s'],physics_step=c['physics_step'],valid=p['valid'],pairs=p['pairs'],
            com=p['peg_com_world_m'],velocity=p['peg_root_state'][7:10],
            socket_force=p['socket_force_on_peg_world_N'],hand_force=p['right_hand_force_on_peg_world_N'],gravity=p['gravity_world_N']))
    times=np.array([p['time'] for p in sparse]);vz=np.array([p['velocity'][2] for p in sparse]);az=np.gradient(vz,times)
    for p,a in zip(sparse,az):p['acceleration_z_m_s2']=float(a)
    manifest=dict(id=ident,run_id=run,display_name=DISPLAY.get(ident,ident),source_type='Recorded Isaac Lab Simulation',
        group='independent',platform='Dual FR3 + Dual Sharpa Wave',physics_hz=120,control_hz=60,episode_id=episode,
        duration_s=metrics[-1]['sim_time_s'],control_steps=len(metrics),actual_commit=result['code_commit'],joint_order=order,
        robot_root_pose=reset['robot_root_state'][:7],result='success' if terminal[0]['final_success'] else 'failure',
        available_channels=['joint_state','objects','distal_contact','full_hand_points','events','diagnostic_consumer'],
        available_views=['3D actual joint replay'],sources=[source(p) for p in paths],bookmarks=sorted(bookmarks,key=lambda b:b['time']),
        termination=terminal[0],offline_truth_label='Geometry is scoring truth; not an online event input',config=config)
    summary=next((x for x in read(REVIEW/'evidence/analysis_summary.json') if x['run_id']==run),{})
    harness_path=REVIEW/'evidence'/(run+'_aligned_decisions.json')
    payload=dict(manifest=manifest,timeline=aligned,joints=trajectory,objects=objects,contact=contacts,events=events,
        consumers=consumers,points=sparse,summary=summary,harness=read(harness_path) if harness_path.exists() else [],fk_validation=fk_checks)
    rl_path=folder/'rl_consumer_records.jsonl'
    if rl_path.exists():
        records=read(rl_path)
        for record in records:
            step=record.get('observation_physics_step')
            if step and 0<step<=len(points):
                source_point=points[step-1]
                normal=np.zeros(3);friction=np.zeros(3)
                for point in source_point['pairs']:
                    if point['pair_kind']=='peg_socket':
                        normal+=point['normal_force_world_N'];friction+=point['friction_force_world_N']
                record['normal_resultant_w']=normal.tolist();record['friction_resultant_w']=friction.tolist()
                assert np.allclose(normal+friction,record['total_resultant_w'],atol=1e-5)
            if record.get('actor_observation'):
                assert len(record['actor_observation'])==17
                force=record['delivered_force'] or [0.,0.,0.]
                assert np.allclose(record['actor_observation'][12:15],np.clip(force,-100,100),atol=1e-6)
        payload['rl_records']=records
        ri=0
        for row in aligned:
            while ri+1<len(records) and records[ri+1]['sim_time_s']<=row['sim_time_s']+1e-9:ri+=1
            record=records[ri];request=record.get('raw_action_xy',[0.,0.]);actor=record.get('actor_contact_force_w_N')
            row.update(actor_input_valid=record['sample_valid'] and record['sample_fresh'] and record['episode_matches'],actor_input_age_s=record['sample_age_s'],actor_fz=actor[2] if actor else None,residual_ax=request[0],residual_ay=request[1],residual_x_mm=record['applied_world_xy_m'][0]*1000,residual_y_mm=record['applied_world_xy_m'][1]*1000)
        payload['rl_catalog']=[dict(id=p.parent.name,label=p.parent.name.replace('_',' ')) for p in (ROOT/'datasets').glob('R*/replay.json')]
        if ident not in [x['id'] for x in payload['rl_catalog']]:payload['rl_catalog'].append(dict(id=ident,label=ident.replace('_',' ')))
        manifest['available_channels'].append('actual_residual_consumer')
    write(dest/'replay.json',payload);write(dest/'manifest.json',manifest);write(dest/'summary.json',summary)
    print('Imported',ident,len(metrics),len(contacts),'FK max mm',max(x['position_error_m'] for x in fk_checks)*1000)
    return manifest

def team(ident,case,alias):
    folder=REPO/'play2perfect/docs/week6/evidence'/case;dest=ROOT/'datasets'/ident
    truth=read(folder/'scoring_truth.jsonl.gz');contact=read(folder/'contact_pairs.jsonl.gz');meta=read(folder/'summary.json')
    terminal=read(folder/'episode_events.jsonl')[0]
    display='Team — Nominal' if alias=='team_success' else 'Team — Withdrawal Failure'
    manifest=dict(id=ident,run_id=truth[0]['run_id'],display_name=display,group='team',source_type='Same-run recorded video + synchronized contact dynamics',platform='Dual FR3 + Dual Sharpa Wave',
        physics_hz=120,control_hz=60,episode_id=truth[0]['episode_id'],duration_s=truth[-1]['sim_time_s'],control_steps=len(truth),actual_commit=meta['code_commit'],
        joint_order=[],result='success' if terminal['final_success'] else 'failure',available_channels=['contact','geometry','same_run_video'],available_views=['Third-person video','Wrist video'],
        videos={name:'/media/'+ident+'/'+file for name,file in [('overview','reset_0.mp4'),('wrist','reset_0_wrist.mp4')]},
        sources=[source(folder/p) for p in ['contact_pairs.jsonl.gz','scoring_truth.jsonl.gz','visual_input.jsonl','summary.json']],termination=terminal,
        bookmarks=[dict(name=x['stage'].title(),time=x['start_s']-1/60,kind='controller') for x in meta['stage_summary']],
        limitation='No complete joint trajectory in delivered team archive. Same-run video only; no borrowed independent joints.')
    timeline=read(REVIEW/'data'/(alias+'_aligned.csv.gz'))
    write(dest/'replay.json',dict(manifest=manifest,timeline=timeline,joints=[],objects=[],contact=contact,
        events=[c.get('contact_event') for c in contact if c.get('contact_event')],consumers=[],points=[],summary=meta,harness=[]))
    write(dest/'manifest.json',manifest);write(dest/'summary.json',meta)
    return manifest

if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Import a new actual run from configured runs root; writes a new catalog entry')
    parser.add_argument('--id',required=True);parser.add_argument('--run-id',required=True);a=parser.parse_args()
    m=independent(a.id,a.run_id)
    catalog=read(ROOT/'datasets/catalog.json');catalog=[x for x in catalog if x['id']!=m['id']]+[m];write(ROOT/'datasets/catalog.json',catalog)
