import bpy
import struct
from mathutils import Vector
def tri_cross(a,b,c):
 u=[b[k]-a[k] for k in range(3)];v=[c[k]-a[k] for k in range(3)]
 return (u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
def stl_arrays(obj,R):
 import collections
 raw=[tuple((R@(obj.matrix_world@v.co))*1000) for v in obj.data.vertices]
 mn=tuple(min(v[k] for v in raw) for k in range(3))
 verts=[];lookup={};remap={}
 for i,p in enumerate(raw):
  q=tuple(round(p[k]-mn[k],4) for k in range(3))
  if q not in lookup:lookup[q]=len(verts);verts.append(q)
  remap[i]=lookup[q]
 obj.data.calc_loop_triangles();faces=[]
 for t in obj.data.loop_triangles:
  tri=[remap[i] for i in t.vertices]
  if len(set(tri))<3:continue
  cross=tri_cross(*[verts[i] for i in tri])
  if sum(c*c for c in cross)<1e-18:continue
  faces.append(tri)
 # Stitch collinear T junctions created when sub-micron CSG slivers collapse.
 for iteration in range(4):
  edge_counts=collections.Counter(tuple(sorted((f[i],f[(i+1)%len(f)]))) for f in faces for i in range(len(f)))
  boundary={e for e,n in edge_counts.items() if n==1};bv={i for e in boundary for i in e}
  if not boundary:break
  newfaces=[];changes=0
  for f in faces:
   loop=[]
   for i,ia in enumerate(f):
    ib=f[(i+1)%len(f)];loop.append(ia)
    if tuple(sorted((ia,ib))) not in boundary:continue
    a=verts[ia];b=verts[ib];ab=[b[k]-a[k] for k in range(3)];den=sum(c*c for c in ab)
    inserts=[]
    for iv in bv:
     if iv in (ia,ib):continue
     p=verts[iv];t=sum((p[k]-a[k])*ab[k] for k in range(3))/den
     if not 1e-7<t<1-1e-7:continue
     dist2=sum((p[k]-a[k]-t*ab[k])**2 for k in range(3))
     if dist2<0.00015**2:inserts.append((t,iv))
    for t,iv in sorted(inserts):loop.append(iv);changes+=1
   if len(loop)==3:newfaces.append(loop)
   else:
    centre=tuple(sum(verts[i][k] for i in loop)/len(loop) for k in range(3));ic=len(verts);verts.append(centre)
    for j,ia in enumerate(loop):
     ib=loop[(j+1)%len(loop)]
     if ia!=ib:newfaces.append([ia,ib,ic])
  faces=newfaces
  if not changes:break
 return [Vector(v) for v in verts],[tuple(f) for f in faces]
def write_stl(path,verts,tris):
 with open(path,'wb') as f:
  f.write(b'GLYX C03 prototype | millimetres | actual Blender mesh'.ljust(80,b' '));f.write(struct.pack('<I',len(tris)))
  for tri in tris:
   a,b,c=[verts[i] for i in tri];n=(b-a).cross(c-a).normalized()
   f.write(struct.pack('<12fH',*n,*a,*b,*c,0))
