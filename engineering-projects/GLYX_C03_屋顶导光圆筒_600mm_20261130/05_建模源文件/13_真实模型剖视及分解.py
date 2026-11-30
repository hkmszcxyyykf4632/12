
import bpy,json,math
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(r'C:/Users/acer/Documents/Codex/2026-09-08/3d-3d-25cm-25cm-35cm-3d/outputs/GLYX_C03_屋顶导光圆筒_600mm_20261130')
exec((ROOT/'05_建模源文件/common.py').read_text('utf-8'))
base=bpy.data.scenes['C03_01_600mm屋顶圆筒总装'];bpy.context.window.scene=base
base.view_settings.exposure=-.9
pn=next(n for n in M['glass'].node_tree.nodes if n.type=='BSDF_PRINCIPLED')
pn.inputs['Base Color'].default_value=(.7,.91,.95,1);pn.inputs['Roughness'].default_value=.1;pn.inputs['Alpha'].default_value=.38
if pn.inputs.get('Transmission Weight'):pn.inputs['Transmission Weight'].default_value=.5
pn.inputs['IOR'].default_value=1.47
for sc in bpy.data.scenes:
 if sc.name.startswith('C03_') and sc!=base:
  for dup in sc.objects:
   if dup.get('part_id'):
    original=bpy.data.objects.get('C03_'+dup['part_id'])
    if original:dup.data=original.data.copy()
snap(8,'最终外形_直径200法兰280总高600')
def duplicate_scene(name,source=base):
 sc=bpy.data.scenes.new(name);sc.world=source.world.copy()
 sc.render.engine=source.render.engine;sc.render.resolution_x=1500;sc.render.resolution_y=1500;sc.render.resolution_percentage=100
 sc.view_settings.view_transform=source.view_settings.view_transform;sc.view_settings.exposure=-.9
 sc.unit_settings.system='METRIC';sc.unit_settings.length_unit='MILLIMETERS'
 for o in source.objects:
  dup=o.copy()
  if o.data:dup.data=o.data.copy()
  sc.collection.objects.link(dup)
  if o==source.camera:sc.camera=dup
  if o.get('assembly'):dup['display_only']=True
 return sc
sc=duplicate_scene('C03_03_真实零件剖视')
bpy.context.window.scene=sc
for o in list(sc.objects):
 pid=o.get('part_id','')
 if pid in ['LOWER_TUBE','MIDDLE_FLANGE','UPPER_VENT_TUBE','DOME_RETAINER','GLASS_DOME','CATALYST_CAGE']:
  mm(o);cut(o,box('section_cut',(400,210,800),(0,-110,350)))
  for v in o.data.vertices:v.co*=.001
 if pid in ['CATALYST_PRESS_3','CATALYST_SHEET_3','CATALYST_KEY_3_1','CATALYST_KEY_3_2']:o.hide_render=True;o.hide_set(True)
sc.camera.location=(.55,-1.35,.72);sc.camera.rotation_euler=(Vector((0,0,.30))-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.camera.data.ortho_scale=.76
snap(9,'结构剖视_前半外壳与前片移开')
# Clearly schematic flow arrows, using validated route coordinates.
mat=bpy.data.materials.new('C03_气流方向示意_非CFD');mat.use_nodes=True
pn=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED');pn.inputs['Base Color'].default_value=(.03,.35,.8,1);pn.inputs['Roughness'].default_value=.4
def line(name,pts,r=1.8,mat=mat):
 cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.resolution_u=1;cu.bevel_depth=r*.001;cu.bevel_resolution=3
 sp=cu.splines.new('POLY');sp.points.add(len(pts)-1)
 for p,v in zip(sp.points,pts):p.co=(*[x*.001 for x in v],1)
 o=bpy.data.objects.new(name,cu);bpy.context.scene.collection.objects.link(o);cu.materials.append(mat);o['schematic']=True;return o
def arrow(a,b):
 d=Vector(b)-Vector(a);mid=Vector(b)-d.normalized()*6
 bpy.ops.mesh.primitive_cone_add(vertices=32,radius1=.005,radius2=0,depth=.012,location=mid*.001)
 ob=bpy.context.object;ob.rotation_euler=d.to_track_quat('Z','Y').to_euler();ob.data.materials.append(mat);ob['schematic']=True
routes=json.loads((ROOT/'04_检查与说明/08_空气通路与压差估算.json').read_text('utf-8'))['routes']
for rr in routes:
 pts=rr['route_mm'];line('路径示意_非流线模拟',pts)
 arrow(pts[0],(pts[0][0],pts[0][1],160));arrow(pts[1],pts[2]);arrow(pts[-2],pts[-1])
snap(10,'进气上升与两侧向下排气_方向示意')
# Exploded composition, keeping each original part and correspondence.
exp=duplicate_scene('C03_04_分解总装与光学件')
bpy.context.window.scene=exp;exp.render.resolution_x=1700;exp.render.resolution_y=1500
for o in exp.objects:
 p=o.get('part_id','')
 if not p:continue
 d=Vector((0,0,0))
 if p=='LOWER_TUBE':d=Vector((-.235,0,0))
 elif p=='MIDDLE_FLANGE':d=Vector((-.235,0,.03))
 elif p=='UPPER_VENT_TUBE':d=Vector((.235,0,.02))
 elif p in ['DOME_RETAINER','GLASS_DOME']:d=Vector((.235,0,.07 if p=='DOME_RETAINER' else .115))
 elif p=='ROD_BOTTOM_CUP':d=Vector((0,0,-.05))
 elif p=='ROD_TOP_KEEPER':d=Vector((0,0,.06))
 elif p=='GLASS_ROD':d=Vector((0,-.145,.02))
 elif p.startswith('CATALYST_PRESS_') or p.startswith('CATALYST_SHEET_') or p.startswith('CATALYST_KEY_'):
  a=(int(p.split('_')[2])-1)*math.pi/2
  v=Vector((-math.sin(a),math.cos(a),0))
  d=v*(.035 if 'SHEET' in p else .07 if 'PRESS' in p else .095)
 elif p=='LOWER_JOINT_KEY':d=Vector((-.20,0,0))
 elif p=='UPPER_JOINT_KEY':d=Vector((.265,0,.02))
 elif p=='DOME_LOCK_KEY':d=Vector((.235,.05,.07))
 o.location+=d
exp.camera.location=(.95,-1.75,1.05);exp.camera.rotation_euler=(Vector((0,0,.35))-exp.camera.location).to_track_quat('-Z','Y').to_euler();exp.camera.data.ortho_scale=.98
snap(11,'分解总装_玻璃件不打印')
bpy.context.window.scene=bpy.data.scenes['C03_02_屋顶剖面安装示意']
snap(12,'更新后的平混凝土屋顶安装示意')
bpy.context.window.scene=base
