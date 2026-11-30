
import bpy,bmesh
from pathlib import Path
ROOT=Path(r'C:/Users/acer/Documents/Codex/2026-09-08/3d-3d-25cm-25cm-35cm-3d/outputs/GLYX_C03_屋顶导光圆筒_600mm_20261130')
exec((ROOT/'05_建模源文件/common.py').read_text('utf-8'))
bpy.context.window.scene=bpy.data.scenes['C03_01_600mm屋顶圆筒总装']
# Welded rotational poles contained one internal loose axis edge; remove that edge only.
for pid in ['GLASS_DOME','GLASS_ROD']:
 o=bpy.data.objects['C03_'+pid];bm=bmesh.new();bm.from_mesh(o.data)
 loose=[e for e in bm.edges if not e.link_faces]
 bmesh.ops.delete(bm,geom=loose,context='EDGES')
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free()
# Lower the removable keeper's outer bearing ring, leaving an accessible lock clearance above it.
bpy.data.objects.remove(bpy.data.objects['C03_ROD_TOP_KEEPER'],do_unlink=True)
o=ring('keeper',88,94,528,534)
union(o,ring('guide',21,27,522,542));union(o,ring('stop',18,27,541,547))
for a in [0,120,240]:
 union(o,transform(box('spoke',(66,8,6),(57,0,531)),Matrix.Rotation(math.radians(a),4,'Z')))
finish(o,'ROD_TOP_KEEPER','frame')
o=mm(bpy.data.objects['C03_UPPER_VENT_TUBE'])
cut(o,ring('remove_old_keeper_seat',87.5,95.00001,529.9,534.1))
union(o,ring('new_keeper_seat',88,100,524,528))
# Local clearance for the dome lock crossbar; retains >=5 mm outer body wall.
cut(o,sector('dome_key_turn_relief',89,95,83,97,535,550))
finish(o,'UPPER_VENT_TUBE')
for sc in bpy.data.scenes:
 if sc.name.startswith('C03_') and sc!=bpy.context.scene:
  for dup in sc.objects:
   if dup.get('part_id'):
    original=bpy.data.objects.get('C03_'+dup['part_id'])
    if original:dup.data=original.data.copy()
exec((ROOT.parent/'GLYX_C02_直圆筒无电概念机_20261130/05_制作记录/检查工具.py').read_text('utf-8'))
parts=[o for o in bpy.context.scene.objects if o.get('assembly')]
info=[geom_info(o) for o in parts];pairs=[];tested=0
def bounds(o):
 vs=[o.matrix_world@v.co for v in o.data.vertices]
 return [min(v[i] for v in vs) for i in range(3)],[max(v[i] for v in vs) for i in range(3)]
BB={o.name:bounds(o) for o in parts}
for i,a in enumerate(parts):
 for b in parts[i+1:]:
  aa,ab=BB[a.name];ba,bb=BB[b.name]
  if any(min(ab[k],bb[k])-max(aa[k],ba[k])<.000001 for k in range(3)):continue
  tested+=1;vol=robust_intersection(a,b)
  if vol>.05:pairs.append({'a':a['part_id'],'b':b['part_id'],'intersection_mm3':vol})
report={'parts':info,'all_pair_count':len(parts)*(len(parts)-1)//2,'tested_overlapping_bounds_pairs':tested,'positive_intersections':pairs,'method':'CAD Boolean in mm; volume threshold 0.05 mm3. Bounding boxes with <=0.001 mm overlap excluded as nominal contact.'}
(ROOT/'04_检查与说明/02_修正后实体检查.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8')
print(json.dumps({'count':len(info),'mesh_issues':[x for x in info if x['nonmanifold_edges'] or x['components']!=1 or x['volume_mm3']<=0],'pairs':pairs,'tested':tested},ensure_ascii=False))
