"""URDF visuals/origins and name-mapped joints, adapted from evaluation/_viser_demo.py."""
import json,sys,xml.etree.ElementTree as ET
import numpy as np
import trimesh
from scipy.spatial.transform import Rotation
from common import *

def origin(elem):
    t=np.eye(4)
    if elem is not None:
        t[:3,3]=np.fromstring(elem.get('xyz','0 0 0'),sep=' ')
        t[:3,:3]=Rotation.from_euler('xyz',np.fromstring(elem.get('rpy','0 0 0'),sep=' ')).as_matrix()
    return t

def export_urdf(path,dest,tag):
    tree=ET.parse(path).getroot();scene=trimesh.Scene();errors=[];vertices=0
    for link in tree.findall('link'):
        name=link.get('name');parts=[]
        elements=link.findall(tag)
        if not elements and tag=='visual':elements=link.findall('collision')
        for el in elements:
            geom=el.find('geometry');mesh=geom.find('mesh')
            try:
                if mesh is not None:
                    filename=(path.parent/mesh.get('filename')).resolve()
                    loaded=trimesh.load(filename)
                    sub=list(loaded.dump()) if isinstance(loaded,trimesh.Scene) else [loaded]
                    for part in sub:
                        part=part.copy();part.apply_scale(np.fromstring(mesh.get('scale','1 1 1'),sep=' '));part.apply_transform(origin(el.find('origin')));parts.append(part)
                elif geom.find('box') is not None:
                    part=trimesh.creation.box(np.fromstring(geom.find('box').get('size'),sep=' '));part.apply_transform(origin(el.find('origin')));parts.append(part)
                elif geom.find('cylinder') is not None:
                    c=geom.find('cylinder');part=trimesh.creation.cylinder(float(c.get('radius')),float(c.get('length')),sections=24);part.apply_transform(origin(el.find('origin')));parts.append(part)
            except Exception as error:errors.append(dict(link=name,error=str(error)))
        if parts:
            mesh=trimesh.util.concatenate(parts)
            rgba=[184,192,197,255] if '_fr3_' in name else [63,72,81,255]
            if 'elastomer' in name:rgba=[31,38,44,255]
            if 'peg' in name:rgba=[187,157,76,255]
            if 'hole' in name:rgba=[101,133,151,255]
            mesh.visual=trimesh.visual.ColorVisuals(mesh=mesh,face_colors=rgba)
            vertices+=len(mesh.vertices)
            scene.add_geometry(mesh,node_name=name,geom_name=name)
    dest.write_bytes(scene.export(file_type='glb'))
    return dict(file=dest.name,vertices=vertices,mesh_links=list(scene.graph.nodes_geometry),errors=errors,source=source(path))

def export_models():
    output=ROOT/'models';output.mkdir(exist_ok=True)
    robot=RUNS/'E1_nominal_attempt2/assets/desktop_fr3_wave.urdf';tree=ET.parse(robot).getroot()
    joints=[]
    for j in tree.findall('joint'):
        axis=j.find('axis');mimic=j.find('mimic')
        joints.append(dict(name=j.get('name'),type=j.get('type'),parent=j.find('parent').get('link'),child=j.find('child').get('link'),
            origin=origin(j.find('origin')).T.reshape(-1).tolist(),axis=np.fromstring(axis.get('xyz'),sep=' ').tolist() if axis is not None else [1,0,0],
            mimic=dict(mimic.attrib) if mimic is not None else None))
    exports=[export_urdf(robot,output/'robot_visual.glb','visual'),export_urdf(robot,output/'robot_collision.glb','collision')]
    config=read(RUNS/'E1_nominal_attempt2/effective_config.json')
    for name in ['peg','socket']:
        path=REPO/'play2perfect'/config['objects'][name]['urdf'];exports.append(export_urdf(path,output/(name+'.glb'),'visual'))
    children={j['child'] for j in joints};root=next(l.get('name') for l in tree.findall('link') if l.get('name') not in children)
    manifest=dict(root=root,links=[l.get('name') for l in tree.findall('link')],joints=joints,exports=exports,
        source_commit='c29988f34c75f1a095f7b8da698c8d72379f509c',coordinate_system='world Z-up, metres; matrices column-major',
        quaternion='source wxyz; Three.js xyzw',base_transform='Already included in URDF fixed joints; do not apply again',
        reused_methods='evaluation/_viser_demo.py mesh/scene loading, origin composition and joint-name mapping',table=config['table'],cameras=config['cameras'])
    write(output/'robot_manifest.json',manifest)
    print('Exported models',[(e['file'],e['vertices'],len(e['errors'])) for e in exports])
    if any(e['errors'] for e in exports):raise RuntimeError('Mesh export errors: '+str(exports))
    return manifest
if __name__=='__main__':export_models()
