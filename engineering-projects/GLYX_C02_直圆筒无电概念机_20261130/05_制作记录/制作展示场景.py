import bpy

from pathlib import Path
OUT=Path(bpy.data.filepath).resolve().parent.parent
exec((OUT/'05_制作记录/后续操作工具.py').read_text('utf-8'))
base=bpy.data.scenes['C02_01_直圆筒总装']
def view_scene(name):
 sc=bpy.data.scenes.new(name);sc.world=base.world.copy()
 sc.render.engine=base.render.engine;sc.render.resolution_x=1400;sc.render.resolution_y=1400;sc.render.resolution_percentage=100
 sc.view_settings.view_transform=base.view_settings.view_transform
 sc.unit_settings.system='METRIC';sc.unit_settings.length_unit='MILLIMETERS'
 maps={}
 for src in base.objects:
  o=src.copy()
  if src.data:o.data=src.data.copy()
  sc.collection.objects.link(o)
  if src==base.camera:sc.camera=o
  if src.get('assembly'):maps[src['part_id']]=o;o['display_only']=True
 bpy.context.window.scene=sc
 return sc,maps
def mat(name,c):
 m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True;n=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');n.inputs['Base Color'].default_value=(*c,1);n.inputs['Roughness'].default_value=.5;return m
def tube(points,color):
 cu=bpy.data.curves.new('Air_route_diagram','CURVE');cu.dimensions='3D';cu.bevel_depth=.0015;cu.bevel_resolution=3
 sp=cu.splines.new('POLY');sp.points.add(len(points)-1)
 for p,co in zip(sp.points,points):p.co=(*[c*.001 for c in co],1)
 o=bpy.data.objects.new('Diagram_only_Not_a_print_part',cu);bpy.context.scene.collection.objects.link(o);cu.materials.append(color)
 return o
sc,maps=view_scene('C02_02_剖视_只作展示')
cut(maps['BODY'],box('display_cut',(210,210,330),(105,-105,155)))
maps['GLASS_FRONT'].hide_render=True;maps['WINDOW_FRONT'].hide_render=True
maps['WINDOW_KEY_FRONT_1'].hide_render=True;maps['WINDOW_KEY_FRONT_2'].hide_render=True
sc.camera.data.ortho_scale=.44
blue=mat('C02_Airflow_Diagram',(.02,.5,.78))
tube([(0,-105,12),(0,-85,12),(20,-45,20),(30,-25,40),(30,-25,210),(40,-40,248),(40,-40,325)],blue)
for z in [.09,.18,.32]:
 bpy.ops.mesh.primitive_cone_add(vertices=32,radius1=.0045,radius2=0,depth=.012,location=(.030 if z<.24 else .04,-.025 if z<.24 else -.04,z))
 bpy.context.object.name='Diagram_Air_direction';bpy.context.object.data.materials.append(blue)
snap(11,'圆筒剖视_蓝线仅为通道示意')
sc,maps=view_scene('C02_03_零件展开_只作展示')
for pid,o in maps.items():
 d=Vector((0,0,0))
 if pid=='TOP_RING':d.z=.15
 elif pid.startswith('TOP_KEY'):d.z=.185
 elif pid=='ROTOR_HOUSING':d.z=.04
 elif pid=='ROTOR':d.z=.08
 elif pid=='ROTOR_CAP':d.z=.115
 elif pid in ['CORE','SHEET_FRAME','CATALYST_SHEET'] or pid.startswith('CORE_KEY'):d.x=.24
 elif 'WINDOW_KEY_FRONT' in pid:d.y=-.19
 elif 'WINDOW_KEY_BACK' in pid:d.y=.19
 elif pid=='WINDOW_FRONT':d.y=-.12
 elif pid=='WINDOW_BACK':d.y=.12
 elif pid=='GLASS_FRONT':d.y=-.07
 elif pid=='GLASS_BACK':d.y=.07
 o.location+=d
sc.camera.location=(.74,-.92,.7);target=Vector((.07,0,.24));sc.camera.rotation_euler=(target-sc.camera.location).to_track_quat('-Z','Y').to_euler()
sc.camera.data.ortho_scale=.84;sc.render.resolution_x=1600;sc.render.resolution_y=1400
snap(12,'圆筒真实分件展开图')
sc,maps=view_scene('C02_04_无转子对照')
for pid in ['ROTOR','ROTOR_CAP','ROTOR_HOUSING']:maps[pid].hide_render=True;maps[pid].hide_viewport=True
sc.camera.data.ortho_scale=.43
snap(13,'直通无转子对照结构')
bpy.context.window.scene=base
bpy.data.libraries.write(str(OUT/'01_Blender/GLYX_C02_直圆筒.blend'),{s for s in bpy.data.scenes if s.name.startswith('C02_')},fake_user=True,compress=True)
