
import bpy,bmesh,math,json
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(r'C:/Users/acer/Documents/Codex/2026-09-08/3d-3d-25cm-25cm-35cm-3d/outputs/GLYX_C03_屋顶导光圆筒_600mm_20261130')
M={k:bpy.data.materials[v] for k,v in {'shell': 'C03_石墨黑_材料待定', 'frame': 'C03_内部载架', 'key': 'C03_原型旋锁', 'glass': 'C03_玻璃_外观非光学仿真', 'frost': 'C03_待试验磨砂出光区', 'sheet': 'C03_光触媒薄片', 'roof': 'C03_混凝土仅安装示意'}.items()}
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

def mm(o):
 for v in o.data.vertices:v.co*=1000
 o.data.update();return o
