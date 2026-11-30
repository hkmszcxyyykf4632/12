# 历史制作记录，依赖当时的场景状态；不等于独立重建脚本。
import bpy, math, json
from pathlib import Path
from mathutils import Vector
root=Path(r'C:\Users\acer\Documents\Codex\2026-09-08\3d-3d-25cm-25cm-35cm-3d')
out=root/'outputs/GLYX_Chimney_C01_20261130'
for p in ['01_Blender','02_STL','03_步骤截图','04_检查报告','05_参数源文件']:
 (out/p).mkdir(parents=True,exist_ok=True)
sc=bpy.data.scenes.new('C01_烟囱概念_逐步建模')
bpy.context.window.scene=sc
sc.unit_settings.system='METRIC'
sc.unit_settings.scale_length=1.0
sc.unit_settings.length_unit='MILLIMETERS'
sc.render.resolution_x=1400;sc.render.resolution_y=1050;sc.render.resolution_percentage=100
sc.world=bpy.data.worlds.new('C01_World')
sc.world.use_nodes=True
bg=next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND')
bg.inputs[0].default_value=(0.19,0.22,0.26,1);bg.inputs[1].default_value=0.4
m=bpy.data.materials.new('C01_黑色硬材料_牌号待确认');m.use_nodes=True
bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
bs.inputs['Base Color'].default_value=(0.018,0.025,0.032,1);bs.inputs['Roughness'].default_value=0.36
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,0.006))
o=bpy.context.object;o.name='C01_BASE_底座_4mm';o.dimensions=(0.190,0.180,0.004)
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m)
o['part_id']='BASE';o['printable']=True;o['nominal_wall_mm']=4
for x in [-0.080,0.080]:
 for y in [-0.070,0.070]:
  bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,0.002))
  foot=bpy.context.object;foot.name='C01_FOOT';foot.dimensions=(0.020,0.020,0.004)
  bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);foot.data.materials.append(m)
bpy.ops.object.camera_add(location=(0.46,-0.62,0.44))
cam=bpy.context.object;cam.name='C01_展示相机';cam.rotation_euler=(Vector((0,0.025,0.14))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO';cam.data.ortho_scale=0.48;sc.camera=cam
for name,loc,power,size in [('主光',(0.3,-0.4,0.6),90,0.45),('轮廓',(-0.3,0.2,0.45),110,0.35),('补光',(0.4,0.3,0.25),55,0.3)]:
 bpy.ops.object.light_add(type='AREA',location=loc)
 l=bpy.context.object;l.name='C01_'+name;l.data.energy=power;l.data.shape='DISK';l.data.size=size
 l.rotation_euler=(Vector((0,0,0.15))-l.location).to_track_quat('-Z','Y').to_euler()
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
  area.spaces.active.region_3d.view_perspective='CAMERA'
  area.spaces.active.shading.type='MATERIAL'
bpy.app.driver_namespace['C01_OUT']=str(out)
sc['design_stage']='01 底座与300毫米尺寸约束'
sc['scope']='室内窗边专用排风接口；非燃烧烟道；无电概念'
sc['max_envelope_mm']='300 x 300 x 300'
sc.render.image_settings.file_format='PNG'
sc.render.filepath=str(out/'03_步骤截图/01_底座_开始.png')
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'01_Blender/GLYX_Chimney_C01_20261130.blend'))
print(json.dumps({'step':1,'scene':sc.name,'base_mm':[190,180,4],'screenshot':sc.render.filepath,'folder':str(out)},ensure_ascii=False))
