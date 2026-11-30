import bpy

from pathlib import Path
OUT=Path(bpy.data.filepath).resolve().parent.parent
exec((OUT/'05_制作记录/检查工具.py').read_text('utf-8'))
def ob(n):return bpy.data.objects['C02_'+n]
def bounds(o):
 vv=[o.matrix_world@Vector(p) for p in o.bound_box]
 return [[min(v[i] for v in vv) for i in range(3)],[max(v[i] for v in vv) for i in range(3)]]
def overlaps(a,b):
 aa,bb=bounds(a),bounds(b)
 return all(min(aa[1][i],bb[1][i])-max(aa[0][i],bb[0][i])>1e-7 for i in range(3))
def sweep(label,moving,static,transforms):
 moving=[ob(n) for n in moving];static=[ob(n) for n in static]
 originals=[o.matrix_world.copy() for o in moving];fail=[];mx=0.;checks=0
 try:
  for step,T in enumerate(transforms):
   for o,M in zip(moving,originals):o.matrix_world=T@M
   bpy.context.view_layer.update()
   for a in moving:
    for b in static:
     if not overlaps(a,b):continue
     v=robust_intersection(a,b);checks+=1;mx=max(mx,v)
     if v>.1:fail.append({'step':step,'parts':[a['part_id'],b['part_id']],'intersection_mm3':v})
 finally:
  for o,M in zip(moving,originals):o.matrix_world=M
  bpy.context.view_layer.update()
 return {'test':label,'poses':len(transforms),'pair_checks':checks,'maximum_intersection_mm3':mx,'failures':fail}
def translation(x=0,y=0,z=0):return Matrix.Translation(Vector((x,y,z))*.001)
def zrot(deg):return Matrix.Rotation(math.radians(deg),4,'Z')
