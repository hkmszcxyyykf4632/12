# 历史制作记录，依赖当时的场景状态；不等于独立重建脚本。

o=bpy.data.objects['C01_BODY'];bm=bmesh.new();bm.from_mesh(o.data)
splits=0
for iteration in range(12):
 boundary=[e for e in bm.edges if e.is_boundary]
 candidates={v for e in boundary for v in e.verts};found=False
 for e in boundary:
  a,b=e.verts;ab=b.co-a.co;den=ab.length_squared
  if den<1e-16:continue
  for v in list(candidates):
   if v==a or v==b:continue
   t=(v.co-a.co).dot(ab)/den
   if 1e-5<t<1-1e-5 and (v.co-(a.co+t*ab)).length<1e-7:
    bmesh.utils.edge_split(e,a,t);splits+=1;found=True;break
  if found:break
 if not found:break
 bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
bm.to_mesh(o.data);bm.free()
print('T-junction edge splits:',splits)
snapshot(11,'装配检修开口与网格闭合复核')
