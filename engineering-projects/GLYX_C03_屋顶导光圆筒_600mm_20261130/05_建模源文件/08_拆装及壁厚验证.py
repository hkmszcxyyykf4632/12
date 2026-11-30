
import bpy,bmesh,json,math
from pathlib import Path
from mathutils.bvhtree import BVHTree
ROOT=Path(r'C:/Users/acer/Documents/Codex/2026-09-08/3d-3d-25cm-25cm-35cm-3d/outputs/GLYX_C03_屋顶导光圆筒_600mm_20261130')
exec((ROOT/'05_建模源文件/运动检查工具.py').read_text('utf-8'))
rep=[]
rep.append(sweep('取出屋顶罩压环_先拔出罩锁键',['DOME_RETAINER'],['UPPER_VENT_TUBE','GLASS_DOME','ROD_TOP_KEEPER'],[zrot(a) for a in range(0,31,3)]+[translation(z=d)@zrot(30) for d in range(2,81,4)]))
rep.append(sweep('玻璃罩向上取出_先取压环',['GLASS_DOME'],['UPPER_VENT_TUBE','ROD_TOP_KEEPER','GLASS_ROD'],[translation(z=d) for d in range(0,81,4)]))
rep.append(sweep('上导向架向上抽出_先取罩',['ROD_TOP_KEEPER'],['UPPER_VENT_TUBE','GLASS_ROD'],[translation(z=d) for d in range(0,81,4)]))
rep.append(sweep('玻璃柱向上抽出_先取上导向架',['GLASS_ROD'],['UPPER_VENT_TUBE','CATALYST_CAGE','ROD_BOTTOM_CUP'],[translation(z=d) for d in range(0,361,10)]))
cage=[o['part_id'] for o in bpy.context.scene.objects if o.get('assembly') and o['part_id'].startswith('CATALYST_')]
rep.append(sweep('上筒解锁并上提_先拆玻璃和锁键',['UPPER_VENT_TUBE'],['MIDDLE_FLANGE','CATALYST_CAGE','ROD_BOTTOM_CUP'],[zrot(-a) for a in range(0,31,3)]+[translation(z=d)@zrot(-30) for d in range(2,242,8)]))
rep.append(sweep('光触媒总成上提_先取上筒',cage,['MIDDLE_FLANGE'],[translation(z=d) for d in range(0,241,8)]))
rep.append(sweep('下玻璃托座上提_先取光触媒总成',['ROD_BOTTOM_CUP'],['MIDDLE_FLANGE'],[translation(z=d) for d in range(0,181,5)]))
rep.append(sweep('中筒解锁上提_仅未固定屋顶时拆',['MIDDLE_FLANGE'],['LOWER_TUBE'],[zrot(-a) for a in range(0,31,3)]+[translation(z=d)@zrot(-30) for d in range(2,82,4)]))
for i,a in enumerate([0,90,180,270],1):
 Ts=[Matrix.Rotation(math.radians(a),4,'Z')@translation(y=-d)@Matrix.Rotation(-math.radians(a),4,'Z') for d in range(0,25,2)]
 rep.append(sweep('取下光触媒压框'+str(i)+'_总成已取出且卸锁键',[f'CATALYST_PRESS_{i}'],['CATALYST_CAGE',f'CATALYST_SHEET_{i}'],Ts))
(ROOT/'04_检查与说明/04_主要拆装路径检查.json').write_text(json.dumps(rep,ensure_ascii=False,indent=2),'utf-8')
print('MOTION',json.dumps([{'test':r['test'],'poses':r['poses'],'fails':r['failures'][:3],'max':r['maximum_intersection_mm3']} for r in rep],ensure_ascii=False))
# Surface-normal thickness screening; not a strength analysis or universal minimum thickness proof.
local=[]
for o in bpy.context.scene.objects:
 if not(o.get('assembly') and o.get('printable')):continue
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
(ROOT/'04_检查与说明/05_局部法向厚度筛查.json').write_text(json.dumps(local,ensure_ascii=False,indent=2),'utf-8')
print('WALL_FLAGS',json.dumps([{'part':r['part'],'min':r['min_ray_mm'],'n':len(r['edge_flags']),'opposed':sum(x['normal_dot']<-.8 for x in r['edge_flags'])} for r in local if r['edge_flags']],ensure_ascii=False))
