"""在Blender内打开并运行：从最终几何记录新建总装，不删除现有场景。
这恢复实际网格与基础材质；完整展示场景请直接打开随包.blend。
"""
import bpy,gzip,json,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parent.parent
with gzip.open(ROOT/'05_建模源文件/最终装配几何.json.gz','rt',encoding='utf-8') as f:parts=json.load(f)
sc=bpy.data.scenes.new('C03_由最终记录重建')
bpy.context.window.scene=sc
sc.unit_settings.system='METRIC';sc.unit_settings.length_unit='MILLIMETERS'
mats={}
for key,col in {'shell':(.035,.055,.065,1),'frame':(.1,.42,.45,1),'key':(.72,.45,.15,1),'glass':(.6,.85,.9,.4),'sheet':(.8,.84,.8,1)}.items():
 m=bpy.data.materials.new('C03_REBUILD_'+key);m.use_nodes=True
 n=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');n.inputs['Base Color'].default_value=col;n.inputs['Roughness'].default_value=.35
 if key=='glass':n.inputs['Alpha'].default_value=.4;n.inputs['IOR'].default_value=1.47
 mats[key]=m
for p in parts:
 me=bpy.data.meshes.new(p['part_id']);me.from_pydata(p['vertices_m'],[],p['faces']);me.update()
 o=bpy.data.objects.new(p['name'],me);sc.collection.objects.link(o)
 pid=p['part_id'];key='glass' if pid.startswith('GLASS') else 'sheet' if pid.startswith('CATALYST_SHEET') else 'key' if 'KEY' in pid else 'frame' if pid.startswith(('ROD','CATALYST','DOME_RETAINER')) else 'shell'
 me.materials.append(mats[key]);o['part_id']=pid;o['assembly']=True;o['printable']=p['printable']
bpy.ops.object.camera_add(location=(.86,-1.2,.83));cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,.30))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=.8;sc.camera=cam
for i,loc in enumerate([(.5,-.6,1),(-.5,-.2,.7),(.2,.5,.8)]):
 bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.data.energy=80;o.data.shape='DISK';o.data.size=.8;o.rotation_euler=(Vector((0,0,.3))-o.location).to_track_quat('-Z','Y').to_euler()
sc.world=bpy.data.worlds.new('C03_REBUILD_WORLD');sc.world.color=(.2,.2,.2)
print('已重建总装',len(parts),'个实体。请另存，不覆盖原工程。')
