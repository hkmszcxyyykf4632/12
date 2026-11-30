import bpy

from pathlib import Path
OUT=Path(bpy.data.filepath).resolve().parent.parent
exec((OUT/'05_制作记录/运动检查工具.py').read_text('utf-8'))
p=OUT/'04_检查报告/04b_十枚锁键运动检查.json';data=json.loads(p.read_text('utf-8'))
for i,t in enumerate(data):
 if not t['test'].startswith('CORE_KEY'):continue
 n=t['test'].split('解锁')[0];P=ob(n).matrix_world.copy();Pi=P.inverted()
 Ts=[P@zrot(a)@Pi for a in range(0,91,15)]+[P@translation(z=d)@zrot(90)@Pi for d in range(2,26,2)]
 data[i]=sweep(n+'解锁和抽出',[n],['CORE','SHEET_FRAME'],Ts)
p.write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf-8')
p=OUT/'04_检查报告/04c_主要部件拆卸路径.json';data=json.loads(p.read_text('utf-8'))
data[-1]=sweep('光触媒内芯向上抽出_先取顶环和转子',['CORE','SHEET_FRAME','CATALYST_SHEET','CORE_KEY_1','CORE_KEY_2'],['BODY','WINDOW_FRONT','WINDOW_BACK','GLASS_FRONT','GLASS_BACK'],[translation(z=d) for d in range(0,301,5)])
p.write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf-8')
import struct,collections,gzip
checks=[]
for p in sorted((OUT/'02_STL').rglob('*.stl')):
 data=p.read_bytes();n=struct.unpack_from('<I',data,80)[0];edges=collections.Counter();deg=0;vol=0
 for i in range(n):
  a=struct.unpack_from('<12fH',data,84+50*i);vv=[Vector(a[j:j+3]) for j in [3,6,9]];ids=[tuple(round(x*10000) for x in v) for v in vv]
  if len(set(ids))<3:deg+=1
  for j in range(3):edges[tuple(sorted([ids[j],ids[(j+1)%3]]))]+=1
  vol+=vv[0].dot(vv[1].cross(vv[2]))/6
 checks.append({'file':p.relative_to(OUT).as_posix(),'triangles':n,'length_valid':len(data)==84+n*50,'degenerate':deg,'boundary_edges':sum(x==1 for x in edges.values()),'non_two_face_edges':sum(x!=2 for x in edges.values()),'signed_volume_mm3':vol})
(OUT/'04_检查报告/07_STL实际回读.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),'utf-8')
parts=[o for o in bpy.data.scenes['C02_01_直圆筒总装'].objects if o.get('assembly')]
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
   if d<2.95:short.append({'mm':d,'normal_dot':n.dot(h[1])})
 local.append({'part':o['part_id'],'min_ray_mm':min(ds),'rays':len(ds),'edge_flags':short});bm.free()
(OUT/'04_检查报告/08_局部毫米坐标壁厚复核.json').write_text(json.dumps(local,ensure_ascii=False,indent=2),'utf-8')
dump=[{'name':o.name,'part_id':o['part_id'],'printable':bool(o.get('printable')),'vertices_m':[list(o.matrix_world@v.co) for v in o.data.vertices],'faces':[list(f.vertices) for f in o.data.polygons],'material_names':[m.name for m in o.data.materials if m]} for o in parts]
with gzip.open(OUT/'05_制作记录/最终装配几何.json.gz','wt',encoding='utf-8') as f:json.dump(dump,f,ensure_ascii=False)
print('STL',len(checks),'issues',[(r['file'],r['non_two_face_edges']) for r in checks if r['non_two_face_edges'] or r['degenerate']])
print('FINAL_CORE_PATH',len(json.loads((OUT/'04_检查报告/04c_主要部件拆卸路径.json').read_text('utf-8'))[-1]['failures']))
