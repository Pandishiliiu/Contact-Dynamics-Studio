"""Validate FK against independent PhysX flange records; no dynamics solver."""
import xml.etree.ElementTree as ET
import numpy as np
from scipy.spatial.transform import Rotation
from common import *
from export_robot_model import origin

def fk(tree,q,root_pose):
    pending=list(tree.findall('joint'));children={j.find('child').get('link') for j in pending}
    root=next(x.get('name') for x in tree.findall('link') if x.get('name') not in children)
    poses={root:root_pose}
    while pending:
        ready=[j for j in pending if j.find('parent').get('link') in poses]
        if not ready:raise ValueError('Cyclic/disconnected model')
        for j in ready:
            value=q.get(j.get('name'),0.);m=j.find('mimic')
            if m is not None:value=q[m.get('joint')]*float(m.get('multiplier',1))+float(m.get('offset',0))
            t=origin(j.find('origin'));axis=j.find('axis')
            a=np.fromstring(axis.get('xyz','1 0 0'),sep=' ') if axis is not None else np.array([1.,0,0])
            if j.get('type') in ('revolute','continuous'):t[:3,:3]=t[:3,:3]@Rotation.from_rotvec(a*value).as_matrix()
            elif j.get('type')=='prismatic':t[:3,3]+=t[:3,:3]@a*value
            poses[j.find('child').get('link')]=poses[j.find('parent').get('link')]@t;pending.remove(j)
    return poses

def validate_fk(run,metrics,reset):
    tree=ET.parse(RUNS/run/'assets/desktop_fr3_wave.urdf').getroot()
    state=reset['robot_root_state'];rt=np.eye(4);rt[:3,3]=state[:3];rt[:3,:3]=Rotation.from_quat(np.array(state[3:7])[[1,2,3,0]]).as_matrix()
    checks=[]
    # Initial sample uses the true reset q and reset objects; flange reference begins at 1/60.
    for target in [0,5,10,15,19,metrics[-1]['sim_time_s']]:
        row=min(metrics,key=lambda x:abs(x['sim_time_s']-target))
        poses=fk(tree,dict(zip(reset['joint_order'],row['joint_pos_rad'])),rt)
        for side in ['left','right']:
            actual=row['hand_flange_world_xyz_wxyz'][side];pose=poses[side+'_hand_flange']
            error=float(np.linalg.norm(pose[:3,3]-actual[:3]))
            rotation=Rotation.from_quat(np.array(actual[3:7])[[1,2,3,0]])
            angle=float(np.degrees((Rotation.from_matrix(pose[:3,:3]).inv()*rotation).magnitude()))
            checks.append(dict(requested_time_s=target,sample_time_s=row['sim_time_s'],side=side,position_error_m=error,angle_error_deg=angle))
    assert max(x['position_error_m'] for x in checks)<.001,checks
    assert max(x['angle_error_deg'] for x in checks)<.2,checks
    return checks
