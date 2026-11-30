
import bpy,math,json
from pathlib import Path
from mathutils import Vector
ROOT=Path(r'C:/Users/acer/Documents/Codex/2026-09-08/3d-3d-25cm-25cm-35cm-3d/outputs/GLYX_C03_屋顶导光圆筒_600mm_20261130')
exec((ROOT/'05_建模源文件/common.py').read_text('utf-8'))
base=bpy.data.scenes['C03_01_600mm屋顶圆筒总装']
src=bpy.data.scenes['C03_03_真实零件剖视']
sc=bpy.data.scenes.new('C03_06_光路概念_非光学实测')
sc.world=src.world.copy();sc.render.engine=src.render.engine;sc.render.resolution_x=1500;sc.render.resolution_y=1500;sc.render.resolution_percentage=100
sc.view_settings.view_transform=src.view_settings.view_transform;sc.view_settings.exposure=-.9
for o in src.objects:
 if o.get('schematic'):continue
 d=o.copy()
 if o.data:d.data=o.data.copy()
 sc.collection.objects.link(d)
 if o==src.camera:sc.camera=d
bpy.context.window.scene=sc
sc.camera.data.ortho_scale=.86
sc.camera.rotation_euler=(Vector((0,0,.32))-sc.camera.location).to_track_quat('-Z','Y').to_euler()
mat=bpy.data.materials.new('C03_光线路径示意_不代表强度');mat.use_nodes=True
pn=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED');pn.inputs['Base Color'].default_value=(1,.48,.035,1);pn.inputs['Roughness'].default_value=.5
def rayline(name,pts,r=1.5):
 cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.bevel_depth=r*.001;cu.bevel_resolution=3
 s=cu.splines.new('POLY');s.points.add(len(pts)-1)
 for p,v in zip(s.points,pts):p.co=(*[x*.001 for x in v],1)
 o=bpy.data.objects.new(name,cu);sc.collection.objects.link(o);cu.materials.append(mat);o['schematic']=True
rayline('正上方入射轴线示意',[(0,0,655),(0,0,600),(0,0,596),(0,0,540),(0,0,210)])
# Dashes specifically mean proposed extraction, not numerically verified scattering.
for z in [272,327,382]:
 for a in [0,90,180,270]:
  for r in [21,29,37,45]:
   u=Vector((math.cos(math.radians(a)),math.sin(math.radians(a)),0))
   rayline('虚线_磨砂侧向出光假设',[tuple(u*r+Vector((0,0,z))),tuple(u*(r+4)+Vector((0,0,z)))],.8)
font=None
for f in ['C:/Windows/Fonts/msyh.ttc','C:/Windows/Fonts/simhei.ttf']:
 if Path(f).exists():
  try:font=bpy.data.fonts.load(f);break
  except:pass
txtmat=bpy.data.materials.new('C03_图注');txtmat.diffuse_color=(.06,.08,.1,1)
def label(body,x,y,size):
 cu=bpy.data.curves.new('图注','FONT');cu.body=body;cu.size=size
 if font:cu.font=font
 o=bpy.data.objects.new('图注_'+body,cu);sc.collection.objects.link(o)
 o.location=sc.camera.matrix_world@Vector((x,y,-.7));o.rotation_euler=sc.camera.rotation_euler;cu.materials.append(txtmat);o['schematic']=True
bpy.context.view_layer.update()
label('中央导光柱与四面光触媒',-.39,.38,.016)
label('实线：轴向光路示意    虚线：待验证的侧向出光',-.39,-.39,.012)
snap(14,'光路示意_均匀照射尚未验证')
# Final rendered images and scene descriptions.
bpy.context.window.scene=base
base['design_status']='600mm屋顶穿入概念原型；未核定建筑固定、防水、风荷载与净化效果'
base['envelope_mm']='280x280x600; cylinder diameter 200'
base['roof_type']='用户确认：平混凝土屋顶；厚度未知'
base['fit_policy']='一般打印装配单侧1mm名义间隙；轴向接触支承面除外；没有软垫'
groups={}
for name in ['01_筒体及定位法兰','02_玻璃件_非打印','03_光触媒与支架','04_硬质锁键']:
 co=bpy.data.collections.new('C03_'+name);base.collection.children.link(co);groups[name]=co
for o in list(base.objects):
 p=o.get('part_id','')
 if not p:continue
 if p.startswith('GLASS'):g='02_玻璃件_非打印'
 elif 'KEY' in p:g='04_硬质锁键'
 elif p.startswith('CATALYST') or p.startswith('ROD'):g='03_光触媒与支架'
 else:g='01_筒体及定位法兰'
 groups[g].objects.link(o)
 if o.name in base.collection.objects:base.collection.objects.unlink(o)
 # Metadata supplies actual use without renaming machine-readable IDs.
 o['delivery']='C03 roof concept 600 mm'
snap(15,'最终总装_分组可查看')
bpy.data.libraries.write(str(ROOT/'01_Blender/GLYX_C03_600mm屋顶导光圆筒.blend'),{s for s in bpy.data.scenes if s.name.startswith('C03_')},fake_user=True,compress=True)
print('SCENES',[s.name for s in bpy.data.scenes if s.name.startswith('C03_')])
