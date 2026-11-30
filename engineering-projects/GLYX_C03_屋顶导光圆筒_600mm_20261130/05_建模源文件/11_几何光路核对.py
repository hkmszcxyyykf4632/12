
import bpy,json,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(r'C:/Users/acer/Documents/Codex/2026-09-08/3d-3d-25cm-25cm-35cm-3d/outputs/GLYX_C03_屋顶导光圆筒_600mm_20261130')
v=[];f=[]
for o in bpy.context.scene.objects:
 if not(o.get('assembly') and o.get('printable')):continue
 k=len(v);v.extend([tuple((o.matrix_world@x.co)*1000) for x in o.data.vertices]);f.extend([tuple(k+i for i in p.vertices) for p in o.data.polygons])
tree=BVHTree.FromPolygons(v,f)
C=Vector((0,0,475))
def sphere(p,d,r):
 q=p-C;b=q.dot(d);disc=b*b-q.dot(q)+r*r
 if disc<0:return None
 for t in sorted([-b-math.sqrt(disc),-b+math.sqrt(disc)]):
  if t>1e-5:
   h=p+t*d
   if h.z>=550-1e-6:return h
 return None
def snell(d,n,n1,n2):
 n=n.normalized()
 if d.dot(n)>0:n=-n
 ci=-d.dot(n);eta=n1/n2;k=1-eta*eta*(1-ci*ci)
 return None if k<0 else (eta*d+(eta*ci-math.sqrt(k))*n).normalized()
def blocked(a,b):
 dd=b-a
 if dd.length<1e-5:return False
 return tree.ray_cast(a+dd.normalized()*.001,dd.normalized(),max(0,dd.length-.002))[0] is not None
out=[];examples=[]
grid=[(x,y) for x in range(-99,100,2) for y in range(-99,100,2) if x*x+y*y<10000]
for alt in [30,45,60,75,90]:
 d=Vector((math.cos(math.radians(alt)),0,-math.sin(math.radians(alt))));transmitted=0;hits=0;unobscured=0
 for x,y in grid:
  # Sample uniform circular reference aperture at z=550, trace upstream to z=650.
  p=Vector((x,y,550))-d*(100/-d.z)
  a=sphere(p,d,125)
  if a is None:continue
  d1=snell(d,(a-C)/125,1,1.47)
  if d1 is None:continue
  b=sphere(a+d1*.001,d1,121)
  if b is None:continue
  d2=snell(d1,(b-C)/121,1.47,1)
  if d2 is None or d2.z>=0:continue
  transmitted+=1;t=(540-b.z)/d2.z
  if t<0:continue
  q=b+t*d2
  if q.x*q.x+q.y*q.y<=400:
   hits+=1
   if not(blocked(p,a) or blocked(a,b) or blocked(b,q)):
    unobscured+=1
    if abs(y)<2 and (abs(x)<6 or not any(e['alt']==alt for e in examples)):
     examples.append({'alt':alt,'points_mm':[list(p),list(a),list(b),list(q)]})
 out.append({'sun_altitude_deg':alt,'sample_rays':len(grid),'transmitted_through_two_caps':transmitted,'geometrically_hits_40mm_rod':hits,'unblocked_entrance_rays':unobscured,'fraction_of_reference_sample':unobscured/len(grid)})
rep={'method':'Analytic spherical intersections and Snell refraction (n=1.47), then actual opaque CAD mesh occlusion. Not a radiometric or UVA simulation. No absorption, Fresnel loss, scattering, polarization or measured glass spectrum. Reference samples at circular z550 aperture; not solar collection efficiency.','results':out,'examples':examples[:24],'guide_critical_angle_deg':math.degrees(math.asin(1/1.47)),'entrance_aperture_area_ratio':18**2/100**2,'uniform_side_emission_verified':False,'frost_extraction_is_proposal':True}
(ROOT/'04_检查与说明/09_近轴与斜照光路筛查.json').write_text(json.dumps(rep,ensure_ascii=False,indent=2),'utf-8')
print(json.dumps({'results':out,'examples':len(examples)},ensure_ascii=False))
