
import bpy
from pathlib import Path
ROOT=Path(r'C:/Users/acer/Documents/Codex/2026-09-08/3d-3d-25cm-25cm-35cm-3d/outputs/GLYX_C03_屋顶导光圆筒_600mm_20261130')
exec((ROOT/'05_建模源文件/common.py').read_text('utf-8'))
def key(name,z0,z1,l0,l1,h0):
 k=cylinder(name,3,z0,z1);union(k,box('cross_lug',(4,12,l1-l0),(0,0,(l0+l1)/2)))
 union(k,cylinder('head',8,h0,h0+3.4));union(k,box('grip',(4,12,3.6),(0,0,h0+4.8)))
 return k
def keyhole(name,z0,z1):
 h=cylinder(name,4,z0,z1);union(h,box('slot',(14,6,z1-z0),(0,0,(z0+z1)/2)));return h
for i,a in enumerate([0,90,180,270],1):
 for j,z in enumerate([237,423],1):
  k=key('small_key',-9,6,-10,-7,5)
  transform(k,Matrix.Rotation(math.radians(a),4,'Z')@Matrix.Translation((0,52,z))@Matrix.Rotation(math.pi/2,4,'X'))
  finish(k,f'CATALYST_KEY_{i}_{j}','key')
for pidA,pidB,z,pid in [('LOWER_TUBE','MIDDLE_FLANGE',172,'LOWER_JOINT_KEY'),('MIDDLE_FLANGE','UPPER_VENT_TUBE',352,'UPPER_JOINT_KEY'),('UPPER_VENT_TUBE','DOME_RETAINER',543,'DOME_LOCK_KEY')]:
 T=Matrix.Translation((0,0,z))@Matrix.Rotation(math.pi/2,4,'Y')@Matrix.Rotation(math.pi/2,4,'Z')
 if pid=='DOME_LOCK_KEY':
  T=Matrix.Rotation(math.pi/2,4,'Z')@T;z0,z1,l0,l1,h0=93,111,91,94,110
 else:z0,z1,l0,l1,h0=88,106,86,89,105
 for name in [pidA,pidB]:
  o=mm(bpy.data.objects['C03_'+name]);cut(o,transform(keyhole('joint_slot',82,120),T));finish(o,name,'frame' if name=='DOME_RETAINER' else 'shell')
 k=key('retention_key',z0,z1,l0,l1,h0);transform(k,T);finish(k,pid,'key')
snap(5,'硬质旋锁与防转键安装完成')
# Installation scene duplicates the real geometry, not a generated picture.
base=bpy.context.scene;sc=bpy.data.scenes.new('C03_02_屋顶剖面安装示意')
sc.world=base.world.copy();sc.render.engine=base.render.engine;sc.render.resolution_x=1500;sc.render.resolution_y=1400;sc.render.resolution_percentage=100;sc.view_settings.view_transform=base.view_settings.view_transform;sc.view_settings.exposure=-1
sc.unit_settings.system='METRIC';sc.unit_settings.length_unit='MILLIMETERS'
for o in base.objects:
 v=o.copy()
 if o.data:v.data=o.data.copy()
 sc.collection.objects.link(v)
 if o==base.camera:sc.camera=v
 if o.get('assembly'):v['display_only']=True
bpy.context.window.scene=sc
roof=box('C03_屋顶示意_120毫米不是测量值',(700,620,120),(0,0,240))
cut(roof,cylinder('illustrative_hole',106,170,310))
cut(roof,box('reveal_front',(800,330,150),(0,-180,240)))
for v in roof.data.vertices:v.co*=.001
roof.data.materials.append(M['roof']);roof['not_printed']=True;roof['actual_roof_thickness']='未知，120仅用于展示';roof['opening_diameter']='212仅示意，禁止据此钻孔'
sc.camera.location=(.88,-1.35,.9);sc.camera.rotation_euler=(Vector((0,0,.29))-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.camera.data.ortho_scale=.85
snap(6,'平混凝土屋顶穿入关系_厚度仅示意')
bpy.context.window.scene=base
