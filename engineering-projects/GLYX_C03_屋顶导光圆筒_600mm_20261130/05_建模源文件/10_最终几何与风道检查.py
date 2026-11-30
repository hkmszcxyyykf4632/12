
import bpy,bmesh,json,math,gzip
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(r'C:/Users/acer/Documents/Codex/2026-09-08/3d-3d-25cm-25cm-35cm-3d/outputs/GLYX_C03_屋顶导光圆筒_600mm_20261130')
exec((ROOT/'05_建模源文件/检查工具.py').read_text('utf-8'))
parts=[o for o in bpy.context.scene.objects if o.get('assembly')]
info=[geom_info(o) for o in parts];pairs=[];tested=0
BB={o.name:(minv,maxv) for o in []}
for o in parts:
 vs=[o.matrix_world@v.co for v in o.data.vertices]
 BB[o.name]=([min(v[i] for v in vs) for i in range(3)],[max(v[i] for v in vs) for i in range(3)])
for i,a in enumerate(parts):
 for b in parts[i+1:]:
  aa,ab=BB[a.name];ba,bb=BB[b.name]
  if any(min(ab[k],bb[k])-max(aa[k],ba[k])<.000001 for k in range(3)):continue
  tested+=1;vol=robust_intersection(a,b)
  if vol>.05:pairs.append({'a':a['part_id'],'b':b['part_id'],'intersection_mm3':vol})
rep={'parts':info,'all_pair_count':378,'tested_overlapping_bounds_pairs':tested,'positive_intersections':pairs,'volume_threshold_mm3':.05,'contact_bbox_tolerance_mm':.001}
(ROOT/'04_检查与说明/06_最终实体检查.json').write_text(json.dumps(rep,ensure_ascii=False,indent=2),'utf-8')
local=[]
for o in parts:
 if not o.get('printable'):continue
 bm=bmesh.new();bm.from_mesh(o.data)
 for v in bm.verts:v.co*=1000
 bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.normal_update();tree=BVHTree.FromBMesh(bm);ds=[];short=[]
 for f in bm.faces:
  if f.calc_area()<.01:continue
  c=f.calc_center_median();n=f.normal.copy();h=tree.ray_cast(c-n*.005,-n,500)
  if h[0] is not None:
   d=h[3]+.005;ds.append(d)
   if d<2.95:short.append({'mm':d,'normal_dot':n.dot(h[1]),'at':list(c),'to':list(h[0])})
 local.append({'part':o['part_id'],'min_ray_mm':min(ds) if ds else None,'rays':len(ds),'edge_flags':short});bm.free()
(ROOT/'04_检查与说明/07_最终壁厚筛查.json').write_text(json.dumps(local,ensure_ascii=False,indent=2),'utf-8')
# Actual complete assembly BVH, used to probe an open continuous air route.
vv=[];ff=[]
for o in parts:
 k=len(vv);vv.extend([tuple((o.matrix_world@v.co)*1000) for v in o.data.vertices]);ff.extend([tuple(k+i for i in p.vertices) for p in o.data.polygons])
tree=BVHTree.FromPolygons(vv,ff,all_triangles=False)
air=[]
for sign in [-1,1]:
 p0=32/math.sqrt(2)
 pts=[(sign*p0,p0,-10),(sign*p0,p0,450),(sign*75,0,500),(sign*110,0,500),(sign*110,0,468),(sign*140,0,468)]
 failures=[];minclear=999
 for a,b in zip(pts[:-1],pts[1:]):
  a,b=Vector(a),Vector(b)
  for j in range(math.ceil((b-a).length)+1):
   p=a+(b-a)*min(1,j/max(1,math.ceil((b-a).length)))
   near=tree.find_nearest(p);d=near[3];minclear=min(minclear,d)
   if d<4:failures.append({'position_mm':list(p),'nearest_mm':d})
  hit=tree.ray_cast(a,(b-a).normalized(),(b-a).length)
  if hit[0] is not None:failures.append({'surface_intersection_mm':list(hit[0])})
 air.append({'side':sign,'route_mm':pts,'probe_radius_mm':4,'minimum_surface_distance_mm':minclear,'failures':failures})
area=2*.5*(120**2-100**2)*math.radians(72)
pressure=[{'delta_T_K':dt,'delta_p_Pa':1.2*9.81*.5*dt/303.15} for dt in [0,5,10,20]]
(ROOT/'04_检查与说明/08_空气通路与压差估算.json').write_text(json.dumps({'routes':air,'hood_bottom_geometric_area_mm2':area,'pressure_assumptions':{'rho':1.2,'H_m':.5,'T_K':303.15},'pressure_cases':pressure,'not_cfd':True,'flow_rate_not_measured':True},ensure_ascii=False,indent=2),'utf-8')
dump=[{'name':o.name,'part_id':o['part_id'],'printable':bool(o.get('printable')),'vertices_m':[list(o.matrix_world@v.co) for v in o.data.vertices],'faces':[list(f.vertices) for f in o.data.polygons]} for o in parts]
with gzip.open(ROOT/'05_建模源文件/最终装配几何.json.gz','wt',encoding='utf-8') as f:json.dump(dump,f,ensure_ascii=False)
print(json.dumps({'solid_failures':pairs,'nonmanifold':[d['part'] for d in info if d['nonmanifold_edges']],'wall_flags':[{'part':r['part'],'n':len(r['edge_flags']),'opposed':sum(x['normal_dot']<-.8 for x in r['edge_flags'])} for r in local if r['edge_flags']],'air':air},ensure_ascii=False))
