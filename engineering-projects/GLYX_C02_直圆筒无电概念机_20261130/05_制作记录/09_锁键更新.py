import bpy

from pathlib import Path
OUT=Path(bpy.data.filepath).resolve().parent.parent
exec((OUT/'05_制作记录/后续操作工具.py').read_text('utf-8'))
def mm_cyl(r,z0,z1):
 bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=r,depth=z1-z0,location=(0,0,(z0+z1)/2))
 ob=bpy.context.object;bpy.ops.object.transform_apply(location=True,rotation=True,scale=True);return ob
def mm_box(x,y,z0,z1):
 bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,(z0+z1)/2))
 ob=bpy.context.object;ob.dimensions=(x,y,z1-z0);bpy.ops.object.transform_apply(location=True,rotation=True,scale=True);return ob
for cat in ['WINDOW','CORE','TOP']:
 if cat=='WINDOW':z0,z1,l0,l1,h0,h1,g0,g1,R,L=-7,39,-8,-5,38,41.4,41,44.6,8,12
 elif cat=='CORE':z0,z1,l0,l1,h0,h1,g0,g1,R,L=-9,6,-10,-7,5,8.4,8,11.6,8,12
 else:z0,z1,l0,l1,h0,h1,g0,g1,R,L=-17,6,-18,-15,5,8.4,8,11.6,6,8
 a=mm_cyl(3,z0,z1)
 for b in [mm_box(4,12,l0,l1),mm_cyl(R,h0,h1),mm_box(4,L,g0,g1)]:
  boolean(a,b,'UNION')
 me=a.data.copy()
 for v in me.vertices:v.co*=.001
 me.update()
 for o in list(bpy.context.scene.objects):
  if not o.name.startswith('C02_'+cat+'_KEY'):continue
  oldmat=list(o.data.materials);pid=o['part_id']
  if cat=='WINDOW':
   n=int(pid[-1]);z=44 if n==1 else 232;P=(Mf if 'FRONT' in pid else Mb)@Matrix.Translation((0,z*.001,0))
  elif cat=='CORE':P=Mc@Matrix.Translation((0,(44 if pid[-1]=='1' else 232)*.001,0))
  else:
   a0=math.radians(45+(int(pid[-1])-1)*90);P=Matrix.Translation((.088*math.cos(a0),.088*math.sin(a0),.286))@Matrix.Rotation(a0+math.pi/2,4,'Z')
  o.data=me.copy();o.matrix_world=P
  for m in oldmat:o.data.materials.append(m)
 bpy.data.objects.remove(a,do_unlink=True)
snap(9,'锁键把手加厚与最终圆筒')
