import bpy, math, json, bmesh
from mathutils import Vector, Matrix
from pathlib import Path
OUT=Path(bpy.app.driver_namespace['C01_OUT'])
MM=0.001
def mat(name,col,metal=0,alpha=1):
 m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
 m.use_nodes=True
 bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
 bs.inputs['Base Color'].default_value=(*col,alpha)
 bs.inputs['Metallic'].default_value=metal
 bs.inputs['Roughness'].default_value=.34
 bs.inputs['Alpha'].default_value=alpha
 m.diffuse_color=(*col,alpha)
 return m
BLACK=mat('C01_黑色硬材料_牌号待确认',(.018,.024,.032))
TEAL=mat('C01_内芯_硬质工程材料',(.07,.25,.28))
GOLD=mat('C01_锁键_识别色',(.68,.34,.07),.25)
WHITE=mat('C01_光触媒薄片_非打印',(.83,.86,.82))
GLASS=mat('C01_原规格玻璃_非打印',(.55,.82,.9),0,.07)
def active(o):
 bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
def tag(o,pid,material=BLACK,printable=True):
 o.name='C01_'+pid
 o['part_id']=pid;o['printable']=printable;o['assembly']=True
 if not o.data.materials:o.data.materials.append(material)
 return o
def box(pid,size,center,material=BLACK,printable=True):
 bpy.ops.mesh.primitive_cube_add(size=1,location=[v*MM for v in center])
 o=bpy.context.object;o.dimensions=[v*MM for v in size]
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 return tag(o,pid,material,printable)
def cyl(pid,r,depth,center,axis='Z',material=BLACK,printable=True,vertices=80):
 bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r*MM,depth=depth*MM,location=[v*MM for v in center])
 o=bpy.context.object
 if axis=='Y':o.rotation_euler[0]=math.pi/2
 if axis=='X':o.rotation_euler[1]=math.pi/2
 bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
 return tag(o,pid,material,printable)
def boolean(a,b,operation):
 active(a);mod=a.modifiers.new('Exact_'+operation,'BOOLEAN')
 ops=[i.identifier for i in mod.bl_rna.properties['operation'].enum_items]
 assert operation in ops;mod.operation=operation;mod.object=b
 solvers=[i.identifier for i in mod.bl_rna.properties['solver'].enum_items]
 if 'EXACT' in solvers:mod.solver='EXACT'
 bpy.ops.object.modifier_apply(modifier=mod.name)
 bpy.data.objects.remove(b,do_unlink=True)
 return a
def union(parts,pid):
 a=parts[0]
 for b in parts[1:]:boolean(a,b,'UNION')
 a.name='C01_'+pid;a['part_id']=pid
 return a
def cut(a,b):return boolean(a,b,'DIFFERENCE')
def meshobj(pid,verts,faces,material=BLACK,printable=True):
 me=bpy.data.meshes.new(pid);me.from_pydata([[v*MM for v in p] for p in verts],[],faces);me.update()
 o=bpy.data.objects.new('C01_'+pid,me);bpy.context.scene.collection.objects.link(o)
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
 return tag(o,pid,material,printable)
def profile_x(pid,x0,x1,yz,material=BLACK):
 n=len(yz);v=[(x,y,z) for x in [x0,x1] for y,z in yz]
 f=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
 f += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 return meshobj(pid,v,f,material)
def ring_y(pid,ro,ri,y0,y1,z=224,material=BLACK):
 a=cyl(pid,ro,y1-y0,(0,(y0+y1)/2,z),'Y',material)
 return cut(a,cyl('CUT',ri,y1-y0+2,(0,(y0+y1)/2,z),'Y'))
def local_box(pid,size,center,M,material=BLACK):
 a=box(pid,size,center,material);a.matrix_world=M@a.matrix_world;return a
def local_cyl(pid,r,depth,center,M,material=BLACK):
 a=cyl(pid,r,depth,center,material=material);a.matrix_world=M@a.matrix_world;return a
def hole_key(a,x,y,M,n0=-12,n1=18):
 cutter=local_box('CUT',(14,6,n1-n0),(x,y,(n0+n1)/2),M)
 cut(a,cutter)
 cut(a,local_cyl('CUT',4,n1-n0,(x,y,(n0+n1)/2),M))
def snapshot(step,label):
 sc=bpy.context.scene;sc['design_stage']=str(step)+' '+label
 sc.render.filepath=str(OUT/'03_步骤截图'/('%02d_'%step+label+'.png'))
 bpy.ops.render.render(write_still=True)
 bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'01_Blender/GLYX_Chimney_C01_20261130.blend'))
 print('STEP',step,label,'SAVED',sc.render.filepath)

def make_key(pid,x,y,M,front_stack=12):
 shaft=local_cyl(pid,3,26,(x,y,1),M,GOLD)
 # assembled locked position: transverse lug turned 90 degrees from the entry slot
 union([shaft,local_box('LUG',(4,12,3),(x,y,-10.5),M,GOLD)],pid)
 headbase=front_stack+1
 # shorten the exposed shaft for the thinner rear flange
 if front_stack<12:
  cut(shaft,local_box('CUT',(30,30,20),(x,y,headbase+12),M))
 union([shaft,local_cyl('HEAD',7,4,(x,y,headbase+2),M,GOLD)],pid)
 union([shaft,local_box('GRIP',(4,12,3),(x,y,headbase+5.5),M,GOLD)],pid)
 shaft['clearance_radial_mm']=1;shaft['operation']='rotate 90 degrees to align lug with slot then withdraw'
 return shaft

def sector_y(pid,r0,r1,a0,a1,y0,y1,z=224):
 count=max(4,int(abs(a1-a0)/2)+1)
 angles=[math.radians(a0+(a1-a0)*i/count) for i in range(count+1)]
 poly=[(r1*math.cos(a),z+r1*math.sin(a)) for a in angles]+[(r0*math.cos(a),z+r0*math.sin(a)) for a in reversed(angles)]
 n=len(poly);v=[(x,y,h) for y in [y0,y1] for x,h in poly]
 f=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
 f.extend([(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)])
 return meshobj(pid,v,f)
def radial_arm(pid,r0,r1,width,y0,y1,angle,material=BLACK):
 o=box(pid,(r1-r0,y1-y0,width),((r0+r1)/2,(y0+y1)/2,224),material)
 C=Matrix.Translation((0,0,224*MM))
 o.matrix_world=C @ Matrix.Rotation(math.radians(angle),4,'Y') @ C.inverted() @ o.matrix_world
 return o
