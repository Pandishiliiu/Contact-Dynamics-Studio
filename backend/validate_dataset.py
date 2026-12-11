from common import *
def validate():
    catalog=read(ROOT/'datasets/catalog.json');results=[]
    for manifest in catalog:
        payload=read(ROOT/'datasets'/manifest['id']/'replay.json')
        rows=payload['timeline'];assert len(rows)==manifest['control_steps']
        assert abs(rows[-1]['sim_time_s']-manifest['duration_s'])<1e-6
        assert len(payload['contact'])==2*len(rows)
        assert len({r['episode_id'] for r in rows})==1
        if manifest['group']=='independent':
            assert len(payload['joints'])==len(rows)+1
            assert len(payload['points'])==2*len(rows)
            assert len(manifest['joint_order'])==58
        results.append(dict(id=manifest['id'],control_steps=len(rows),physics_samples=len(payload['contact']),duration_s=manifest['duration_s'],status='PASS'))
    write(ROOT/'reports/data_validation.json',results);print(results);return results
if __name__=='__main__':validate()
