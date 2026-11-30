
import bpy,bmesh,math,json
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(r'C:/Users/acer/Documents/Codex/2026-09-08/3d-3d-25cm-25cm-35cm-3d/outputs/GLYX_C03_屋顶导光圆筒_600mm_20261130')
P={'body_radius_mm':100,'body_wall_mm':5,'height_mm':600,'roof_plane_z_mm':300,'roof_demo_thickness_mm':120,'roof_actual_thickness_mm':None,'flange_radius_mm':140,'flange_base_z_mm':300,'dome_base_z_mm':550,'dome_sphere_radius_mm':125,'dome_thickness_mm':4,'rod_radius_mm':20,'rod_bottom_z_mm':210,'rod_top_z_mm':540,'fit_radial_mm':1,'minimum_nominal_printed_section_mm':3}
(ROOT/'设计参数.json').write_text(json.dumps(P,ensure_ascii=False,indent=2),'utf-8')
old=bpy.context.scene
sc=bpy.data.scenes.new('C03_01_600mm屋顶圆筒总装');bpy.context.window.scene=sc
sc.unit_settings.system='METRIC';sc.unit_settings.length_unit='MILLIMETERS'
sc.render.engine=old.render.engine;sc.render.resolution_x=1300;sc.render.resolution_y=1500;sc.render.resolution_percentage=100
sc.view_settings.view_transform=old.view_settings.view_transform;sc.view_settings.exposure=-.4
sc.world=bpy.data.worlds.new('C03_World');sc.world.use_nodes=True
next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND').inputs['Color'].default_value=(.55,.65,.72,1)
next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND').inputs['Strength'].default_value=.5
def material(name,c,rough=.4,metal=0,trans=0):
 m=bpy.data.materials.new('C03_'+name);m.use_nodes=True;m.diffuse_color=(*c,1)
 n=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
 n.inputs['Base Color'].default_value=(*c,1);n.inputs['Roughness'].default_value=rough;n.inputs['Metallic'].default_value=metal
 if 'Transmission Weight' in n.inputs:n.inputs['Transmission Weight'].default_value=trans
 if 'IOR' in n.inputs:n.inputs['IOR'].default_value=1.47
 return m
M={'shell':material('石墨黑_材料待定',(.035,.06,.075),.38),'frame':material('内部载架',(.11,.45,.43),.35),'key':material('原型旋锁',(.8,.48,.14),.35),'glass':material('玻璃_外观非光学仿真',(.80,.94,.99),.07,0,1),'frost':material('待试验磨砂出光区',(.75,.9,.92),.55,0,.65),'sheet':material('光触媒薄片',(.86,.88,.75),.8),'roof':material('混凝土仅安装示意',(.45,.46,.44),.9)}
def active(o):
 bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
def mesh(name,verts,faces):
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-6);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
 o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);return o
def lathe(name,profile,N=192):
 vv=[(r*math.cos(2*math.pi*j/N),r*math.sin(2*math.pi*j/N),z) for r,z in profile for j in range(N)]
 ff=[];K=len(profile)
 for i in range(K):
  for j in range(N):
   a=i*N+j;b=i*N+(j+1)%N;c=((i+1)%K)*N+(j+1)%N;d=((i+1)%K)*N+j
   ff.append((a,b,c,d))
 return mesh(name,vv,ff)
def ring(name,ri,ro,z0,z1):return lathe(name,[(ri,z0),(ro,z0),(ro,z1),(ri,z1)])
def box(name,size,centre):
 bpy.ops.mesh.primitive_cube_add(size=1,location=centre);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=True,rotation=True,scale=True);return o
def cylinder(name,r,z0,z1,xy=(0,0),N=96):
 bpy.ops.mesh.primitive_cylinder_add(vertices=N,radius=r,depth=z1-z0,location=(xy[0],xy[1],(z0+z1)/2))
 o=bpy.context.object;o.name=name;bpy.ops.object.transform_apply(location=True,rotation=True,scale=True);return o
def sector(name,ri,ro,a0,a1,z0,z1,N=48):
 angles=[math.radians(a0+(a1-a0)*i/N) for i in range(N+1)]
 vs=[(r*math.cos(a),r*math.sin(a),z) for z in [z0,z1] for r in [ri,ro] for a in angles];L=N+1
 fs=[]
 for i in range(N):
  fs.extend([(i,i+1,L+i+1,L+i),(2*L+i,3*L+i,3*L+i+1,2*L+i+1),(i,2*L+i,2*L+i+1,i+1),(L+i,L+i+1,3*L+i+1,3*L+i)])
 fs.extend([(0,L,3*L,2*L),(L-1,3*L-1,4*L-1,2*L-1)])
 return mesh(name,vs,fs)
def boolean(a,b,op):
 active(a);m=a.modifiers.new('CAD_'+op,'BOOLEAN');m.operation=op;m.solver='MANIFOLD';m.object=b;bpy.ops.object.modifier_apply(modifier=m.name);bpy.data.objects.remove(b,do_unlink=True);return a
def union(a,b):return boolean(a,b,'UNION')
def cut(a,b):return boolean(a,b,'DIFFERENCE')
def transform(o,M):
 for v in o.data.vertices:v.co=M@v.co
 o.data.update();return o
def finish(o,pid,mat='shell',printable=True):
 o.name='C03_'+pid
 for v in o.data.vertices:v.co*=.001
 o.data.materials.clear();o.data.materials.append(M[mat])
 for f in o.data.polygons:f.material_index=0
 o['part_id']=pid;o['assembly']=True;o['printable']=printable;o['status']='原型设计，未核定建筑安装'
 o.data.update();return o
def snap(step,title):
 scene=bpy.context.scene;scene.render.filepath=str(ROOT/'03_步骤截图'/f'{step:02d}_{title}.png');bpy.ops.render.render(write_still=True)
 bpy.data.libraries.write(str(ROOT/'01_Blender/GLYX_C03_600mm屋顶导光圆筒.blend'),{s for s in bpy.data.scenes if s.name.startswith('C03_')},fake_user=True,compress=True)
 print('C03 STEP',step,title)
bpy.ops.object.camera_add(location=(.86,-1.2,.83));cam=bpy.context.object;cam.name='C03_相机';cam.data.type='ORTHO';cam.data.ortho_scale=.80
cam.rotation_euler=(Vector((0,0,.30))-cam.location).to_track_quat('-Z','Y').to_euler();sc.camera=cam
for name,loc,power,size in [('主光',(.7,-.65,1.0),130,1.1),('补光',(-.6,-.2,.6),55,.8),('轮廓',(.3,.7,.9),100,.8)]:
 bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.name='C03_'+name;o.data.energy=power;o.data.shape='DISK';o.data.size=size;o.rotation_euler=(Vector((0,0,.3))-o.location).to_track_quat('-Z','Y').to_euler()
ground=box('C03_展示地面',(2000,2000,10),(0,0,-8))
for v in ground.data.vertices:v.co*=.001
ground.data.materials.append(material('背景',(.74,.79,.80),.7))
# Female lower tube: thicker collar leaves 4mm outside the bayonet groove.
a=lathe('tail',[(95,0),(100,0),(100,155),(104,155),(104,180),(95,180)])
for ang in [45,135,225,315]:
 cut(a,sector('bayonet',94,100,ang-7,ang+37,164,170))
 cut(a,sector('entry',94,100,ang-7,ang+7,164,182))
finish(a,'LOWER_TUBE')
b=lathe('middle',[(90,160),(94,160),(94,180),(100,180),(100,335),(104,335),(104,360),(95,360),(95,180),(90,180)])
union(b,lathe('flange',[(95,300),(140,300),(140,308),(104,312),(95,312)]))
for ang in [45,135,225,315]:
 union(b,sector('male_lug',93,99,ang+24,ang+36,165,169))
 cut(b,sector('bayonet2',94,100,ang-7,ang+37,344,350))
 cut(b,sector('entry2',94,100,ang-7,ang+7,344,362))
# Blank design slots; not a construction anchor specification.
for ang in [45,135,225,315]:
 rad=math.radians(ang);c=box('roof_slot',(18,10,20),(122,0,305));transform(c,Matrix.Rotation(rad,4,'Z'));cut(b,c)
# Support lands for removable guide cup and catalyst cage.
union(b,ring('cup_seat',88,100,200,204));union(b,ring('cage_seat',80,100,226,230))
finish(b,'MIDDLE_FLANGE')
c=lathe('upper',[(90,340),(94,340),(94,360),(100,360),(100,546),(104,546),(104,550),(92,550),(92,546),(95,546),(95,360),(90,360)])
for ang in [45,135,225,315]:union(c,sector('male_lug3',93,99,ang+24,ang+36,345,349))
union(c,ring('cage_upper_stop',80,100,431,435))
union(c,ring('rod_keeper_seat',88,100,530,534))
finish(c,'UPPER_VENT_TUBE')
snap(1,'600毫米分段圆筒与穿顶定位法兰')
