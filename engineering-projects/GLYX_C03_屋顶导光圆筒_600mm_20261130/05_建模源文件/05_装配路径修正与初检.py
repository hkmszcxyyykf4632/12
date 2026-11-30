
import bpy
from pathlib import Path
ROOT=Path(r'C:/Users/acer/Documents/Codex/2026-09-08/3d-3d-25cm-25cm-35cm-3d/outputs/GLYX_C03_屋顶导光圆筒_600mm_20261130')
exec((ROOT/'05_建模源文件/common.py').read_text('utf-8'))
bpy.context.window.scene=bpy.data.scenes['C03_01_600mm屋顶圆筒总装']
old=bpy.data.objects['C03_ROD_BOTTOM_CUP'];bpy.data.objects.remove(old,do_unlink=True)
o=ring('cup',74,79,204,210)
union(o,cylinder('cup_floor',26,204,210));union(o,ring('cup_wall',21,26,209.5,223))
for a in [0,120,240]:
 union(o,transform(box('spoke',(57,8,6),(50.5,0,207)),Matrix.Rotation(math.radians(a),4,'Z')))
finish(o,'ROD_BOTTOM_CUP','frame')
o=mm(bpy.data.objects['C03_MIDDLE_FLANGE']);union(o,ring('reduced_cup_seat',73,100,200,204));finish(o,'MIDDLE_FLANGE')
# Sync installation display to repaired actual mesh.
for sc in bpy.data.scenes:
 if sc.name.startswith('C03_') and sc!=bpy.context.scene:
  for dup in sc.objects:
   if dup.get('part_id') in ['ROD_BOTTOM_CUP','MIDDLE_FLANGE']:
    dup.data=bpy.data.objects['C03_'+dup['part_id']].data.copy()
exec((ROOT.parent/'GLYX_C02_直圆筒无电概念机_20261130/05_制作记录/检查工具.py').read_text('utf-8'))
parts=[o for o in bpy.context.scene.objects if o.get('assembly')]
info=[geom_info(o) for o in parts]
pairs=[];tested=0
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
report={'parts':info,'tested_overlapping_bounds_pairs':tested,'positive_intersections':pairs,'method':'Blender manifold Boolean normalized to millimetres. Reporting intersections >0.05 mm3; surface contacts excluded.'}
(ROOT/'04_检查与说明/01_初次实体检查.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8')
print(json.dumps({'count':len(info),'mesh_issues':[x for x in info if x['nonmanifold_edges'] or x['components']!=1 or x['volume_mm3']<=0],'pairs':pairs,'tested':tested},ensure_ascii=False))
snap(7,'修正玻璃托座可拆装路径')
