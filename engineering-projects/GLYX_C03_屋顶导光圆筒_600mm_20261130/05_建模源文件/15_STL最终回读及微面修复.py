
import bpy,struct,collections,json
from pathlib import Path
ROOT=Path(r'C:/Users/acer/Documents/Codex/2026-09-08/3d-3d-25cm-25cm-35cm-3d/outputs/GLYX_C03_屋顶导光圆筒_600mm_20261130')
# The STL triangulation created a few coincident opposite-facing micro-triangle pairs.
# Cancel only exactly coincident pairs after 0.0001 mm quantization; no hole-filling or broad remesh.
rep=[]
for p in sorted((ROOT/'02_STL_仅原型试制').rglob('*.stl')):
 data=p.read_bytes();n=struct.unpack_from('<I',data,80)[0];groups=collections.defaultdict(lambda:[[],[]]);tris=[]
 for i in range(n):
  a=struct.unpack_from('<12fH',data,84+50*i);ids=[tuple(round(x,4) for x in a[j:j+3]) for j in [3,6,9]];tris.append(ids)
  key=tuple(sorted(ids));order=[key.index(v) for v in ids];parity=sum(order[x]>order[y] for x in range(3) for y in range(x+1,3))%2
  groups[key][parity].append(i)
 remove=set()
 for pair in groups.values():
  m=min(len(pair[0]),len(pair[1]));remove.update(pair[0][:m]);remove.update(pair[1][:m])
 if remove:
  new=data[:80]+struct.pack('<I',n-len(remove))+b''.join(data[84+50*i:134+50*i] for i in range(n) if i not in remove);p.write_bytes(new)
 rep.append({'file':p.relative_to(ROOT).as_posix(),'removed_coincident_opposite_facets':len(remove)})
(ROOT/'04_检查与说明/11_STL微面清理记录.json').write_text(json.dumps(rep,ensure_ascii=False,indent=2),'utf-8')
# Record latest geometry, wall and air-route checks after flat-print keeper and revised key heads.
exec((ROOT/'05_建模源文件/10_最终几何与风道检查.py').read_text('utf-8'))
# Re-read final, physical STL bytes; independent of Blender's internal mesh.
from mathutils import Vector
checks=[]
for p in sorted((ROOT/'02_STL_仅原型试制').rglob('*.stl')):
 data=p.read_bytes();n=struct.unpack_from('<I',data,80)[0];edges=collections.Counter();deg=0;vol=0
 for i in range(n):
  a=struct.unpack_from('<12fH',data,84+50*i);vv=[Vector(a[j:j+3]) for j in [3,6,9]];ids=[tuple(round(x*10000) for x in v) for v in vv]
  if len(set(ids))<3:deg+=1
  for j in range(3):edges[tuple(sorted([ids[j],ids[(j+1)%3]]))]+=1
  vol+=vv[0].dot(vv[1].cross(vv[2]))/6
 checks.append({'file':p.relative_to(ROOT).as_posix(),'triangles':n,'length_valid':len(data)==84+n*50,'degenerate':deg,'non_two_face_edges':sum(x!=2 for x in edges.values()),'volume_mm3':vol})
q=ROOT/'04_检查与说明/10_STL回读与打印清单.json';d=json.loads(q.read_text('utf-8'));d['stl_readback']=checks;q.write_text(json.dumps(d,ensure_ascii=False,indent=2),'utf-8')
print('FINAL_STL_ISSUES',[r for r in checks if r['non_two_face_edges'] or r['degenerate'] or not r['length_valid']])
