import bpy

from pathlib import Path
OUT=Path(bpy.data.filepath).resolve().parent.parent
exec((OUT/'05_制作记录/运动检查工具.py').read_text('utf-8'))
parts=[o for o in bpy.context.scene.objects if o.get('assembly')]
info=[geom_info(o) for o in parts];pairs=[];flags=[]
for i,a in enumerate(parts):
 for b in parts[i+1:]:
  if not overlaps(a,b):continue
  v=robust_intersection(a,b);pairs.append({'parts':[a['part_id'],b['part_id']],'volume_mm3':v})
  if v>.1:flags.append(pairs[-1])
mn=[min(r['bounds_mm'][0][i] for r in info) for i in range(3)]
mx=[max(r['bounds_mm'][1][i] for r in info) for i in range(3)]
final={'parts':info,'possible_pairs':len(parts)*(len(parts)-1)//2,'tested_pairs':pairs,'collision_flags':flags,'envelope_mm':[mx[i]-mn[i] for i in range(3)]}
(OUT/'04_检查报告/01_静态装配检查.json').write_text(json.dumps(final,ensure_ascii=False,indent=2),'utf-8')
report=[]
for o in parts:
 if not o.get('printable'):continue
 bm=bmesh.new();bm.from_mesh(o.data);bm.transform(o.matrix_world);bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.normal_update();bm.faces.ensure_lookup_table()
 tree=BVHTree.FromBMesh(bm);short=[];values=[]
 for f in bm.faces:
  if f.calc_area()*1e6<.01:continue
  c=f.calc_center_median();n=f.normal.copy();h=tree.ray_cast(c-n*.000005,-n,.5)
  if h[0] is not None:
   d=(h[3]+.000005)*1000;values.append(d)
   if d<2.95:short.append({'mm':d,'xyz_mm':list(c*1000),'normal_dot':n.dot(h[1])})
 report.append({'part':o['part_id'],'minimum_ray_distance_mm':min(values),'sample_count':len(values),'short_ray_flags':short});bm.free()
(OUT/'04_检查报告/02_壁厚采样检查.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8')
print('STATIC',len(pairs),flags,final['envelope_mm'])
print('MESH',[(r['part'],r['components'],r['nonmanifold_edges'],round(r['volume_mm3'])) for r in info])
print('THICKNESS',[(r['part'],round(r['minimum_ray_distance_mm'],3),len(r['short_ray_flags'])) for r in report])
