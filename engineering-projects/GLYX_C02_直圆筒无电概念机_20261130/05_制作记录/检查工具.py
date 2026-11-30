import bpy,bmesh,json,math
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
def geom_info(o):
 bm=bmesh.new();bm.from_mesh(o.data)
 components=0;seen=set()
 for v in bm.verts:
  if v.index in seen:continue
  components+=1;todo=[v]
  while todo:
   vv=todo.pop()
   if vv.index in seen:continue
   seen.add(vv.index)
   todo += [e.other_vert(vv) for e in vv.link_edges if e.other_vert(vv).index not in seen]
 verts=[o.matrix_world@v.co for v in o.data.vertices]
 mn=[min(v[i] for v in verts) for i in range(3)];mx=[max(v[i] for v in verts) for i in range(3)]
 d={'part':o.get('part_id'), 'printable':bool(o.get('printable')), 'vertices':len(bm.verts),'faces':len(bm.faces),'boundary_edges':sum(e.is_boundary for e in bm.edges),'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges),'components':components,'volume_mm3':bm.calc_volume(signed=True)*abs(o.matrix_world.determinant())*1e9,'bounds_mm':[[v*1000 for v in mn],[v*1000 for v in mx]],'size_mm':[(mx[i]-mn[i])*1000 for i in range(3)]}
 bm.free();return d

def robust_intersection(a,b,solver='MANIFOLD'):
 tmp=[]
 for src in [a,b]:
  me=bpy.data.meshes.new('QA_mm_mesh')
  me.from_pydata([tuple((src.matrix_world@v.co)*1000) for v in src.data.vertices],[],[tuple(p.vertices) for p in src.data.polygons]);me.update()
  ob=bpy.data.objects.new('QA_mm_TEMP',me);bpy.context.scene.collection.objects.link(ob);ob.hide_render=True;tmp.append(ob)
 mod=tmp[0].modifiers.new('QA intersection in millimetres','BOOLEAN');mod.operation='INTERSECT';mod.solver=solver;mod.object=tmp[1]
 dg=bpy.context.evaluated_depsgraph_get();ev=tmp[0].evaluated_get(dg);me=ev.to_mesh()
 bm=bmesh.new();bm.from_mesh(me);vol=abs(bm.calc_volume(signed=True));bm.free();ev.to_mesh_clear()
 for ob in tmp:
  me=ob.data;bpy.data.objects.remove(ob,do_unlink=True);bpy.data.meshes.remove(me)
 return vol
