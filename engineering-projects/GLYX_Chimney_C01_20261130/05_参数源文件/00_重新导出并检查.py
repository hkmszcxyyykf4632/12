import bpy,json,math,bmesh
from pathlib import Path
from mathutils import Matrix,Vector
OUT=Path(bpy.data.filepath).parent.parent
if not (OUT/'05_参数源文件/最终参数.json').exists():
 raise RuntimeError('请先打开本交付包内的 Blender 工程，并保持目录结构。')
main=bpy.data.scenes['01_完整总装_可拆转子'];bpy.context.window.scene=main
bpy.app.driver_namespace['C01_OUT']=str(OUT)
bpy.app.driver_namespace['C01_MAIN']=main.name
for k,v in json.loads((OUT/'05_参数源文件/最终参数.json').read_text(encoding='utf-8'))['frames_metre_units'].items():bpy.app.driver_namespace[k]=v

import bpy, math, json, bmesh
from mathutils import Vector, Matrix
from pathlib import Path
OUT=Path(bpy.app.driver_namespace['C01_OUT'])
MM=0.001
def mat(name,col,metal=0,alpha=1):
 m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
 m.use_nodes=True
 bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
 bs.inputs['Base Color'].default_value=(*col,alpha)
 bs.inputs['Metallic'].default_value=metal
 bs.inputs['Roughness'].default_value=.34
 bs.inputs['Alpha'].default_value=alpha
 m.diffuse_color=(*col,alpha)
 return m
BLACK=mat('C01_黑色硬材料_牌号待确认',(.018,.024,.032))
TEAL=mat('C01_内芯_硬质工程材料',(.07,.25,.28))
GOLD=mat('C01_锁键_识别色',(.68,.34,.07),.25)
WHITE=mat('C01_光触媒薄片_非打印',(.83,.86,.82))
GLASS=mat('C01_原规格玻璃_非打印',(.55,.82,.9),0,.07)
def active(o):
 bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
def tag(o,pid,material=BLACK,printable=True):
 o.name='C01_'+pid
 o['part_id']=pid;o['printable']=printable;o['assembly']=True
 if not o.data.materials:o.data.materials.append(material)
 return o
def box(pid,size,center,material=BLACK,printable=True):
 bpy.ops.mesh.primitive_cube_add(size=1,location=[v*MM for v in center])
 o=bpy.context.object;o.dimensions=[v*MM for v in size]
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 return tag(o,pid,material,printable)
def cyl(pid,r,depth,center,axis='Z',material=BLACK,printable=True,vertices=80):
 bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r*MM,depth=depth*MM,location=[v*MM for v in center])
 o=bpy.context.object
 if axis=='Y':o.rotation_euler[0]=math.pi/2
 if axis=='X':o.rotation_euler[1]=math.pi/2
 bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
 return tag(o,pid,material,printable)
def boolean(a,b,operation):
 active(a);mod=a.modifiers.new('Exact_'+operation,'BOOLEAN')
 ops=[i.identifier for i in mod.bl_rna.properties['operation'].enum_items]
 assert operation in ops;mod.operation=operation;mod.object=b
 solvers=[i.identifier for i in mod.bl_rna.properties['solver'].enum_items]
 if 'EXACT' in solvers:mod.solver='EXACT'
 bpy.ops.object.modifier_apply(modifier=mod.name)
 bpy.data.objects.remove(b,do_unlink=True)
 return a
def union(parts,pid):
 a=parts[0]
 for b in parts[1:]:boolean(a,b,'UNION')
 a.name='C01_'+pid;a['part_id']=pid
 return a
def cut(a,b):return boolean(a,b,'DIFFERENCE')
def meshobj(pid,verts,faces,material=BLACK,printable=True):
 me=bpy.data.meshes.new(pid);me.from_pydata([[v*MM for v in p] for p in verts],[],faces);me.update()
 o=bpy.data.objects.new('C01_'+pid,me);bpy.context.scene.collection.objects.link(o)
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
 return tag(o,pid,material,printable)
def profile_x(pid,x0,x1,yz,material=BLACK):
 n=len(yz);v=[(x,y,z) for x in [x0,x1] for y,z in yz]
 f=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
 f += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 return meshobj(pid,v,f,material)
def ring_y(pid,ro,ri,y0,y1,z=224,material=BLACK):
 a=cyl(pid,ro,y1-y0,(0,(y0+y1)/2,z),'Y',material)
 return cut(a,cyl('CUT',ri,y1-y0+2,(0,(y0+y1)/2,z),'Y'))
def local_box(pid,size,center,M,material=BLACK):
 a=box(pid,size,center,material);a.matrix_world=M@a.matrix_world;return a
def local_cyl(pid,r,depth,center,M,material=BLACK):
 a=cyl(pid,r,depth,center,material=material);a.matrix_world=M@a.matrix_world;return a
def hole_key(a,x,y,M,n0=-12,n1=18):
 cutter=local_box('CUT',(14,6,n1-n0),(x,y,(n0+n1)/2),M)
 cut(a,cutter)
 cut(a,local_cyl('CUT',4,n1-n0,(x,y,(n0+n1)/2),M))
def snapshot(step,label):
 sc=bpy.context.scene;sc['design_stage']=str(step)+' '+label
 sc.render.filepath=str(OUT/'03_步骤截图'/('%02d_'%step+label+'.png'))
 bpy.ops.render.render(write_still=True)
 bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'01_Blender/GLYX_Chimney_C01_20261130.blend'))
 print('STEP',step,label,'SAVED',sc.render.filepath)

def make_key(pid,x,y,M,front_stack=12):
 shaft=local_cyl(pid,3,26,(x,y,1),M,GOLD)
 # assembled locked position: transverse lug turned 90 degrees from the entry slot
 union([shaft,local_box('LUG',(4,12,3),(x,y,-10.5),M,GOLD)],pid)
 headbase=front_stack+1
 # shorten the exposed shaft for the thinner rear flange
 if front_stack<12:
  cut(shaft,local_box('CUT',(30,30,20),(x,y,headbase+12),M))
 union([shaft,local_cyl('HEAD',7,4,(x,y,headbase+2),M,GOLD)],pid)
 union([shaft,local_box('GRIP',(4,12,3),(x,y,headbase+5.5),M,GOLD)],pid)
 shaft['clearance_radial_mm']=1;shaft['operation']='rotate 90 degrees to align lug with slot then withdraw'
 return shaft

def sector_y(pid,r0,r1,a0,a1,y0,y1,z=224):
 count=max(4,int(abs(a1-a0)/2)+1)
 angles=[math.radians(a0+(a1-a0)*i/count) for i in range(count+1)]
 poly=[(r1*math.cos(a),z+r1*math.sin(a)) for a in angles]+[(r0*math.cos(a),z+r0*math.sin(a)) for a in reversed(angles)]
 n=len(poly);v=[(x,y,h) for y in [y0,y1] for x,h in poly]
 f=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
 f.extend([(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)])
 return meshobj(pid,v,f)
def radial_arm(pid,r0,r1,width,y0,y1,angle,material=BLACK):
 o=box(pid,(r1-r0,y1-y0,width),((r0+r1)/2,(y0+y1)/2,224),material)
 C=Matrix.Translation((0,0,224*MM))
 o.matrix_world=C @ Matrix.Rotation(math.radians(angle),4,'Y') @ C.inverted() @ o.matrix_world
 return o


import bpy,bmesh,json,math,time
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT=Path(bpy.app.driver_namespace['C01_OUT'])
parts=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.get('assembly')]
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
infos=[geom_info(o) for o in parts]
def intersection_vol(a,b):
 aa=a.copy();aa.data=a.data.copy();bpy.context.scene.collection.objects.link(aa)
 aa.name='QA_TEMP';aa['assembly']=False;aa.hide_render=True
 mod=aa.modifiers.new('QA exact intersection','BOOLEAN');mod.operation='INTERSECT';mod.solver='EXACT';mod.object=b
 dg=bpy.context.evaluated_depsgraph_get();ev=aa.evaluated_get(dg);me=ev.to_mesh()
 bm=bmesh.new();bm.from_mesh(me)
 vol=abs(bm.calc_volume(signed=True))*abs(aa.matrix_world.determinant())*1e9
 bm.free();ev.to_mesh_clear();mesh=aa.data;bpy.data.objects.remove(aa,do_unlink=True);bpy.data.meshes.remove(mesh)
 return vol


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


info=[geom_info(o) for o in parts]
collision=[];contacts=[];tested=0
for i,a in enumerate(parts):
 for j in range(i+1,len(parts)):
  b=parts[j];A=info[i]['bounds_mm'];B=info[j]['bounds_mm']
  if min(min(A[1][k],B[1][k])-max(A[0][k],B[0][k]) for k in range(3))<=.0001:continue
  tested+=1;v1=robust_intersection(a,b);v2=robust_intersection(a,b,'EXACT')
  r={'a':a.get('part_id'),'b':b.get('part_id'),'manifold_volume_mm3':v1,'exact_volume_mm3':v2}
  if max(v1,v2)>.1:collision.append(r)
  elif max(v1,v2)>.00001:contacts.append(r)
self_checks=[]
for o in parts+[bpy.data.objects['C01_OPEN_ADAPTER']]:
 bm=bmesh.new();bm.from_mesh(o.data);bm.faces.ensure_lookup_table()
 t=BVHTree.FromBMesh(bm,epsilon=0);pairs=t.overlap(t)
 bad=[(i,j) for i,j in pairs if i<j and not (set(bm.faces[i].verts)&set(bm.faces[j].verts))]
 self_checks.append({'part':o.get('part_id'),'nonadjacent_face_overlap_count':len(bad)});bm.free()
bounds=[[min(d['bounds_mm'][0][k] for d in info) for k in range(3)],[max(d['bounds_mm'][1][k] for d in info) for k in range(3)]]
report={'parts':info+[geom_info(bpy.data.objects['C01_OPEN_ADAPTER'])],'assembly_bounds_mm':bounds,'assembly_size_mm':[bounds[1][k]-bounds[0][k] for k in range(3)],'possible_assembly_pairs':len(parts)*(len(parts)-1)//2,'positive_aabb_pairs_tested':tested,'solver_methods':['millimetre-normalized MANIFOLD','millimetre-normalized EXACT'],'volume_reporting_threshold_mm3':.1,'collisions':collision,'subthreshold_contact_numerics':contacts,'self_overlap_screen':self_checks,'manufacturing_strength_verified':False,'airtightness_verified':False}
(OUT/'04_检查报告/13_最终装配与网格结论.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
bpy.app.driver_namespace['C01_QA_FINAL']=report
print(json.dumps({'dimensions_mm':report['assembly_size_mm'],'total_pairs':report['possible_assembly_pairs'],'tested':tested,'collisions':collision,'topology_flags':[d['part'] for d in report['parts'] if d['nonmanifold_edges'] or d['components']!=1 or d['volume_mm3']<=0],'self_overlap_flags':[s for s in self_checks if s['nonadjacent_face_overlap_count']]},ensure_ascii=False))

from mathutils import Matrix

rotor=bpy.data.objects['C01_ROTOR'];orig=rotor.matrix_world.copy()
C=Matrix.Translation((0,.126,.222))
checks=0;failures=[];maximum=0
cases=[((0,0,0),5)]+[(v,10) for v in [(0.95,0,0),(-.95,0,0),(0,.95,0),(0,-.95,0),(0,0,.95),(0,0,-.95)]]
for offset,step in cases:
 for a in range(0,360,step):
  rotor.matrix_world=Matrix.Translation(Vector(offset)*.001) @ C @ Matrix.Rotation(math.radians(a),4,'Y') @ C.inverted() @ orig
  for fixed in ['C01_EXHAUST_CASSETTE','C01_REAR_CAP']:
   vol=robust_intersection(rotor,bpy.data.objects[fixed]);checks+=1;maximum=max(maximum,vol)
   if vol>.1:failures.append({'offset_mm':offset,'angle':a,'fixed':fixed,'volume_mm3':vol})
rotor.matrix_world=orig
vs=[rotor.matrix_world@v.co for v in rotor.data.vertices]
rmax=max(math.hypot(v.x,v.z-.222) for v in vs)*1000
d={'test':'360 degree rotation plus radial/axial displaced cases','poses':checks//2,'pair_checks':checks,'max_boolean_volume_mm3':maximum,'failure_threshold_mm3':.1,'failures':failures,'rotor_swept_radius_mm':rmax,'minimum_housing_radius_mm':50*math.cos(math.pi/80),'radial_gap_with_1mm_offset_mm':50*math.cos(math.pi/80)-rmax-1,'physical_starting_torque_verified':False}
(OUT/'04_检查报告/07_转子运动检查.json').write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
bpy.app.driver_namespace['C01_ROTOR_QA']=d
print(json.dumps(d,ensure_ascii=False))


from mathutils import Matrix
results=[]
def test_path(label,moving,fixed,transforms):
 original={o.name:o.matrix_world.copy() for o in moving}
 fail=[];count=0;maxvol=0
 for k,T in enumerate(transforms):
  for o in moving:o.matrix_world=T@original[o.name]
  for a in moving:
   for b in fixed:
    vol=robust_intersection(a,b);count+=1;maxvol=max(maxvol,vol)
    if vol>.1:fail.append({'pose':k,'a':a.name,'b':b.name,'volume_mm3':vol})
 for o in moving:o.matrix_world=original[o.name]
 rec={'test':label,'poses':len(transforms),'pair_checks':count,'max_boolean_volume_mm3':maxvol,'failures':fail};results.append(rec)
C=Matrix.Translation((0,0,.222))
cap=bpy.data.objects['C01_REAR_CAP']
test_path('rear cap turn from locked to entry',[cap],[bpy.data.objects['C01_EXHAUST_CASSETTE'],bpy.data.objects['C01_ROTOR']],[C@Matrix.Rotation(math.radians(a*2.5),4,'Y')@C.inverted() for a in range(13)])
orig=cap.matrix_world.copy();cap.matrix_world=C@Matrix.Rotation(math.radians(30),4,'Y')@C.inverted()@orig
test_path('rear cap withdraw after unlock',[cap],[bpy.data.objects['C01_EXHAUST_CASSETTE'],bpy.data.objects['C01_ROTOR']],[Matrix.Translation((0,d*.001,0)) for d in range(0,53,2)])
cap.matrix_world=orig
test_path('rotor withdraw after rear cap removed',[bpy.data.objects['C01_ROTOR']],[bpy.data.objects['C01_EXHAUST_CASSETTE']],[Matrix.Translation((0,d*.001,0)) for d in range(0,73,2)])
test_path('core, carrier and sheet vertical extraction with roof removed',[bpy.data.objects['C01_'+n] for n in ['CORE','PAPER_RETAINER','CATALYST_SHEET']],[bpy.data.objects['C01_BODY']],[Matrix.Translation((0,0,d*.001)) for d in range(0,326,5)])
(OUT/'04_检查报告/08_拆装路径检查.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
bpy.app.driver_namespace['C01_PATH_QA']=results
print(json.dumps([{**r,'failures':r['failures'][:15],'failure_count':len(r['failures'])} for r in results],ensure_ascii=False))


from mathutils import Matrix
results=[]
def test_path(label,moving,fixed,transforms):
 original={o.name:o.matrix_world.copy() for o in moving}
 fail=[];count=0;maxvol=0
 for k,T in enumerate(transforms):
  for o in moving:o.matrix_world=T@original[o.name]
  for a in moving:
   for b in fixed:
    vol=robust_intersection(a,b);count+=1;maxvol=max(maxvol,vol)
    if vol>.1:fail.append({'pose':k,'a':a.name,'b':b.name,'volume_mm3':vol})
 for o in moving:o.matrix_world=original[o.name]
 rec={'test':label,'poses':len(transforms),'pair_checks':count,'max_boolean_volume_mm3':maxvol,'failures':fail};results.append(rec)


Mf=Matrix(bpy.app.driver_namespace['C01_Mf']);Mr=Matrix(bpy.app.driver_namespace['C01_Mr']);Mb=Matrix(bpy.app.driver_namespace['C01_Mb'])
spec=[]
for i,(x,y) in enumerate([(x,y) for x in [-86,86] for y in [48,186]],1):spec.append(('KEY_FRONT_%d'%i,x,y,Mf,['BODY','FRONT_SEAT','FRONT_RETAINER']))
for i,(x,y) in enumerate([(x,y) for x in [-86,86] for y in [-66,66]],1):spec.append(('KEY_ROOF_%d'%i,x,y,Mr,['BODY','ROOF_SEAT','ROOF_RETAINER']))
for i,x in enumerate([-76,76],1):spec.append(('KEY_REAR_%d'%i,x,0,Mb,['BODY','EXHAUST_CASSETTE']))
for pid,x,y,M,fixednames in spec:
 key=bpy.data.objects['C01_'+pid];pivot=M@Vector((x*.001,y*.001,0));P=Matrix.Translation(pivot);axis=M.to_3x3()@Vector((0,0,1))
 fixed=[bpy.data.objects['C01_'+n] for n in fixednames]
 test_path(pid+' turn',[key],fixed,[P@Matrix.Rotation(math.radians(k*4.5),4,axis)@P.inverted() for k in range(21)])
 orig=key.matrix_world.copy();key.matrix_world=P@Matrix.Rotation(math.pi/2,4,axis)@P.inverted()@orig
 test_path(pid+' withdraw',[key],fixed,[Matrix.Translation(axis*d*.001) for d in range(0,41,4)])
 key.matrix_world=orig
normal=Mr.to_3x3()@Vector((0,0,1))
test_path('roof assembly remove after four roof keys removed',[bpy.data.objects['C01_'+n] for n in ['ROOF_SEAT','ROOF_RETAINER','GLASS_ROOF']],[bpy.data.objects['C01_'+n] for n in ['BODY','FRONT_SEAT','FRONT_RETAINER','CORE','PAPER_RETAINER','EXHAUST_CASSETTE']],[Matrix.Translation(normal*d*.001) for d in range(0,61,5)])
test_path('front assembly remove after four front keys removed',[bpy.data.objects['C01_'+n] for n in ['FRONT_SEAT','FRONT_RETAINER','GLASS_FRONT']],[bpy.data.objects['C01_'+n] for n in ['BODY','ROOF_SEAT']],[Matrix.Translation((0,-d*.001,0)) for d in range(0,61,5)])
(OUT/'04_检查报告/09_锁键与盖板路径检查.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
bpy.app.driver_namespace['C01_LOCK_QA']=results
print(json.dumps({'tests':len(results),'poses':sum(r['poses'] for r in results),'pair_checks':sum(r['pair_checks'] for r in results),'max_volume_mm3':max(r['max_boolean_volume_mm3'] for r in results),'failed':[r for r in results if r['failures']]},ensure_ascii=False))


import bpy,bmesh,json,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT=Path(bpy.app.driver_namespace['C01_OUT'])
rows=[]
for o in bpy.context.scene.objects:
 if o.type!='MESH' or not o.get('printable') or (not o.get('assembly') and o.get('part_id')!='OPEN_ADAPTER'):continue
 bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.transform(o.matrix_world);bm.normal_update()
 tree=BVHTree.FromBMesh(bm)
 values=[];low=[];misses=0
 for f in bm.faces:
  area=f.calc_area()*1e6
  if area<.01:continue
  p=f.calc_center_median();n=f.normal.normalized()
  hit=tree.ray_cast(p-n*0.000005,-n,1)
  if hit[0] is None:misses+=1;continue
  t=(hit[3]+.000005)*1000;values.append(t)
  if t<2.95:low.append({'thickness_mm':t,'position_mm':[c*1000 for c in p],'area_mm2':area})
 bm.free()
 rows.append({'part':o.get('part_id'),'rays':len(values),'misses':misses,'minimum_sampled_normal_thickness_mm':min(values) if values else None,'below_2_95_mm':low})
report={'method':'inward face-normal ray at triangle centroids; triangles below 0.01mm2 omitted; 0.005mm origin inset; screening only, not exhaustive minimum-wall certification','parts':rows}
(OUT/'04_检查报告/11_壁厚采样检查.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
bpy.app.driver_namespace['C01_THICKNESS_QA']=report
print(json.dumps([{'part':r['part'],'rays':r['rays'],'min_mm':r['minimum_sampled_normal_thickness_mm'],'low_count':len(r['below_2_95_mm']),'lowest':sorted(r['below_2_95_mm'],key=lambda v:v['thickness_mm'])[:3]} for r in rows],ensure_ascii=False))


import bpy,math,json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT=Path(bpy.app.driver_namespace['C01_OUT'])
path_mm=[(0,-56,-5),(0,-56,12),(0,-56,34),(0,-56,120),(0,-56,200),(0,-54,212),(0,-35,222),(0,-10,234),(16,40,246),(16,86,246),(16,112,246),(16,140,246),(16,180,246)]
trees={}
for o in bpy.context.scene.objects:
 if o.type=='MESH' and o.get('assembly'):
  trees[o.get('part_id')]=BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])
hits=[];minimum=1e9;limiting=None;count=0
for i in range(len(path_mm)-1):
 a=Vector(path_mm[i])*.001;b=Vector(path_mm[i+1])*.001;d=b-a;L=d.length;n=d.normalized()
 for name,tree in trees.items():
  hit=tree.ray_cast(a,n,L)
  if hit[0] is not None:hits.append({'segment':i,'part':name})
 for j in range(math.ceil(L/.002)+1):
  p=a+d*j/max(1,math.ceil(L/.002));count+=1
  for name,tree in trees.items():
   near=tree.find_nearest(p)
   if near[0] is not None and near[3]*1000<minimum:
    minimum=near[3]*1000;limiting={'part':name,'point_mm':list(p*1000)}
d={'method':'piecewise centreline intersection plus nearest-surface samples every <=2mm; continuity/clearance check only, not airflow CFD','path_mm':path_mm,'centreline_hits':hits,'sample_count':count,'minimum_sampled_surface_distance_mm':minimum,'limiting_location':limiting,'bottom_inlet_area_mm2':150*56,'open_adapter_bore_mm':100,'core_to_roof_gap_at_front_mm':247+.45*(-35.3)-214,'separate_room_makeup_air_required':True}
(OUT/'04_检查报告/12_风道连通检查.json').write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
bpy.app.driver_namespace['C01_FLOW_QA']=d
print(json.dumps(d,ensure_ascii=False))

import bpy,bmesh,json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
p=Path(bpy.app.driver_namespace['C01_OUT']);o=bpy.data.objects['C01_BODY']
bm=bmesh.new();bm.from_mesh(o.data);bm.transform(o.matrix_world);bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.normal_update();tree=BVHTree.FromBMesh(bm)
review={'raw_flag_retained':True,'explanation':'The 2.4369 mm path starts on the sloped exposed end face at the top of the 4 mm rear wall and exits the outer wall sideways. This is an end-face ray length, not thickness between the parallel rear wall faces. Original screening flag retained; transverse probes are documented below.','end_face':[],'rear_wall_transverse_probes':[]}
for f in bm.faces:
 c=f.calc_center_median()
 if (c-Vector((-.025,.089,.28705))).length<.00002:
  h=tree.ray_cast(c-f.normal*.000005,-f.normal,1)
  review['end_face'].append({'centroid_mm':[v*1000 for v in c],'normal':list(f.normal),'vertices_mm':[[v*1000 for v in vtx.co] for vtx in f.verts],'hit_mm':[v*1000 for v in h[0]],'normal_path_mm':(h[3]+.000005)*1000})
for x in [-50,0,50]:
 for z in [284,284.5,285]:
  a=tree.ray_cast(Vector((x/1000,.095,z/1000)),Vector((0,-1,0)),.02)
  b=tree.ray_cast(a[0]+Vector((0,-.000005,0)),Vector((0,-1,0)),.02)
  review['rear_wall_transverse_probes'].append({'x_mm':x,'z_mm':z,'entry_y_mm':a[0].y*1000,'exit_y_mm':b[0].y*1000,'wall_mm':(a[0]-b[0]).length*1000})
bm.free()
(p/'04_检查报告/17_后墙顶端面壁厚复核.json').write_text(json.dumps(review,ensure_ascii=False,indent=2),encoding='utf-8')
q=json.loads((p/'04_检查报告/13_最终装配与网格结论.json').read_text(encoding='utf-8'))
print(json.dumps({'edge_review':review,'collisions':q['collisions'],'self_overlap':q['self_overlap_screen'],'envelope':q['assembly_size_mm']},ensure_ascii=False))
import bpy,json,math
from pathlib import Path
p=Path(bpy.app.driver_namespace['C01_OUT']);n=math.sqrt(1+.45**2);vals={}
for pid in ['BODY','ROOF_SEAT']:
 o=bpy.data.objects['C01_'+pid]
 ds=[((o.matrix_world@v.co).z*1000-247-.45*(o.matrix_world@v.co).y*1000)/n for v in o.data.vertices]
 vals[pid]={'min_signed_distance_mm':min(ds),'max_signed_distance_mm':max(ds),'vertex_count':len(ds)}
review={'method':'Separating half-space certificate for the complete triangle meshes. Roof underside plane z = 247 + 0.45y, units mm. Every body vertex is on/below; every roof seat vertex on/above within 0.0001 mm numerical tolerance. Triangles and their enclosed volume remain in the respective half-space.','vertices':vals,'tolerance_mm':.0001,'separated_within_tolerance':vals['BODY']['max_signed_distance_mm']<.0001 and vals['ROOF_SEAT']['min_signed_distance_mm']>-.0001,'interpretation':'EXACT reports an inconsistent volume at coincident faces; MANIFOLD gives subthreshold contact volume. The independent plane check resolves this pair as intended contact, not penetrating solids.'}
(p/'04_检查报告/18_屋顶接触面分离平面复核.json').write_text(json.dumps(review,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(review,ensure_ascii=False))

import bpy,math,json,bmesh
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT=Path(bpy.app.driver_namespace['C01_OUT'])
trees={}
for o in bpy.context.scene.objects:
 if o.type=='MESH' and o.get('assembly') and o.get('part_id')!='CATALYST_SHEET':
  trees[o.get('part_id')]=BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons],all_triangles=False,epsilon=0.0)
samples=[];maps={}
for altitude in [15,30,45,60,75]:
 for azimuth in [-30,0,30]:
  alt=math.radians(altitude);az=math.radians(azimuth)
  ray=Vector((math.cos(alt)*math.sin(az),-math.cos(alt)*math.cos(az),math.sin(alt)))
  counts={'visible_front':0,'visible_roof':0,'blocked':0,'gap_without_glass':0};grid=[]
  for row in range(25):
   line=[]
   z=37+(row+.5)*170/25
   for col in range(21):
    x=-70+(col+.5)*140/21;origin=Vector((x*.001,-.02631,z*.001))
    opaque=[];glass=[]
    for name,tree in trees.items():
     hit=tree.ray_cast(origin,ray,1)
     if hit[0] is None:continue
     (glass if name.startswith('GLASS_') else opaque).append((hit[3],name))
    if opaque:
     status='blocked'
    elif glass:
     nearest=min(glass)[1];status='visible_front' if nearest=='GLASS_FRONT' else 'visible_roof'
    else:status='gap_without_glass'
    counts[status]+=1;line.append(status)
   grid.append(line)
  d={'altitude_deg':altitude,'azimuth_deg':azimuth,**counts,'direct_visible_fraction':(counts['visible_front']+counts['visible_roof'])/525}
  samples.append(d);maps[f'{altitude}_{azimuth}']=grid
report={'method':'525 rays per sun direction, 15 directions, through actual geometry; glasses treated as lossless planar apertures; NO UV attenuation, refraction, diffuse reflections or irradiance uniformity prediction','total_rays':7875,'sheet_mm':[140,170,.3],'samples':samples,'maps':maps,'efficacy_verified':False}
(OUT/'04_检查报告/10_几何光路采样.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
bpy.app.driver_namespace['C01_OPTICS_QA']=report
print(json.dumps({'rays':7875,'results':samples},ensure_ascii=False))


import struct,csv,hashlib
main=bpy.data.scenes[bpy.app.driver_namespace['C01_MAIN']];bpy.context.window.scene=main
root=OUT/'02_STL';(root/'分件_按需选用').mkdir(exist_ok=True);(root/'小件拼盘_不要重复打印').mkdir(exist_ok=True)
Rxminus=Matrix.Rotation(-math.pi/2,4,'X');Rxplus=Matrix.Rotation(math.pi/2,4,'X')
RoofR=Matrix.Rotation(-math.atan(.45),4,'X')
Mf=Matrix(bpy.app.driver_namespace['C01_Mf']);Mb=Matrix(bpy.app.driver_namespace['C01_Mb'])
spec=[
('BODY','一体外壳_含斜底导流',1,Rxminus,'通用'),
('FRONT_SEAT','前窗承托框',1,Rxminus,'通用'),
('FRONT_RETAINER','前窗压框',1,Rxminus,'通用'),
('ROOF_SEAT','斜顶承托框',1,RoofR,'通用'),
('ROOF_RETAINER','斜顶压框',1,RoofR,'通用'),
('CORE','固定光触媒内芯',1,Rxminus,'通用'),
('PAPER_RETAINER','薄片限位框',1,Rxplus,'通用'),
('KEY_FRONT_1','窗框锁键_共8个',8,Matrix.Rotation(math.pi,4,'X')@Mf.inverted(),'通用'),
('KEY_REAR_1','排风锁键_共2个',2,Matrix.Rotation(math.pi,4,'X')@Mb.inverted(),'通用'),
('EXHAUST_CASSETTE','转子接口壳_含固定轴',1,Rxplus,'转子演示模块'),
('ROTOR','气流观察转子',1,Rxplus,'转子演示模块'),
('REAR_CAP','旋锁后盖_含轴套',1,Rxminus,'转子演示模块'),
('OPEN_ADAPTER','无转子通畅替换接口',1,Rxplus,'通畅对照_替换整个转子模块')]

def tri_cross(a,b,c):
 u=[b[k]-a[k] for k in range(3)];v=[c[k]-a[k] for k in range(3)]
 return (u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
def stl_arrays(obj,R):
 import collections
 raw=[tuple((R@(obj.matrix_world@v.co))*1000) for v in obj.data.vertices]
 mn=tuple(min(v[k] for v in raw) for k in range(3))
 verts=[];lookup={};remap={}
 for i,p in enumerate(raw):
  q=tuple(round(p[k]-mn[k],4) for k in range(3))
  if q not in lookup:lookup[q]=len(verts);verts.append(q)
  remap[i]=lookup[q]
 obj.data.calc_loop_triangles();faces=[]
 for t in obj.data.loop_triangles:
  tri=[remap[i] for i in t.vertices]
  if len(set(tri))<3:continue
  cross=tri_cross(*[verts[i] for i in tri])
  if sum(c*c for c in cross)<1e-18:continue
  faces.append(tri)
 # Stitch collinear T junctions created when sub-micron CSG slivers collapse.
 for iteration in range(4):
  edge_counts=collections.Counter(tuple(sorted((f[i],f[(i+1)%len(f)]))) for f in faces for i in range(len(f)))
  boundary={e for e,n in edge_counts.items() if n==1};bv={i for e in boundary for i in e}
  if not boundary:break
  newfaces=[];changes=0
  for f in faces:
   loop=[]
   for i,ia in enumerate(f):
    ib=f[(i+1)%len(f)];loop.append(ia)
    if tuple(sorted((ia,ib))) not in boundary:continue
    a=verts[ia];b=verts[ib];ab=[b[k]-a[k] for k in range(3)];den=sum(c*c for c in ab)
    inserts=[]
    for iv in bv:
     if iv in (ia,ib):continue
     p=verts[iv];t=sum((p[k]-a[k])*ab[k] for k in range(3))/den
     if not 1e-7<t<1-1e-7:continue
     dist2=sum((p[k]-a[k]-t*ab[k])**2 for k in range(3))
     if dist2<0.00015**2:inserts.append((t,iv))
    for t,iv in sorted(inserts):loop.append(iv);changes+=1
   if len(loop)==3:newfaces.append(loop)
   else:
    centre=tuple(sum(verts[i][k] for i in loop)/len(loop) for k in range(3));ic=len(verts);verts.append(centre)
    for j,ia in enumerate(loop):
     ib=loop[(j+1)%len(loop)]
     if ia!=ib:newfaces.append([ia,ib,ic])
  faces=newfaces
  if not changes:break
 return [Vector(v) for v in verts],[tuple(f) for f in faces]
def write_stl(path,verts,tris):
 with open(path,'wb') as f:
  f.write(b'GLYX C01 | millimetres | actual Blender mesh'.ljust(80,b' '));f.write(struct.pack('<I',len(tris)))
  for tri in tris:
   a,b,c=[verts[i] for i in tri];n=(b-a).cross(c-a).normalized()
   f.write(struct.pack('<12fH',*n,*a,*b,*c,0))
manifest=[];arrays={}
for i,(pid,cn,qty,R,variant) in enumerate(spec,1):
 obj=bpy.data.objects['C01_'+pid];verts,tris=stl_arrays(obj,R);arrays[pid]=(verts,tris)
 file=f'{i:02d}_{pid}_{cn}.stl';path=root/'分件_按需选用'/file;write_stl(path,verts,tris)
 dims=[max(v[k] for v in verts) for k in range(3)]
 row={'id':pid,'name_zh':cn,'quantity':qty,'variant':variant,'file':str(path.relative_to(OUT)).replace('\\','/'),'print_bounds_mm':dims,'triangles':len(tris),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'units':'mm','material':'硬材料，具体牌号待确认','support':'切片检查；不承诺免支撑'}
 manifest.append(row);obj['中文说明']=cn
# A plate of the ten actual locking keys, not a fit-test coupon.
vs=[];ts=[]
for i in range(10):
 pid='KEY_FRONT_1' if i<8 else 'KEY_REAR_1';v,t=arrays[pid];offset=Vector(((i%5)*22,(i//5)*22,0));start=len(vs)
 vs.extend([p+offset for p in v]);ts.extend([tuple(start+j for j in tri) for tri in t])
plate=root/'小件拼盘_不要重复打印/99_锁键拼盘_8长2短_整盘一次.stl';write_stl(plate,vs,ts)
(OUT/'零件清单.json').write_text(json.dumps({'unit':'mm','stl_unique_part_files':13,'rotor_variant_printed_piece_count':20,'open_variant_printed_piece_count':18,'plate_is_alternative_to_separate_keys':True,'parts':manifest,'nonprinted':[{'item':'原规格玻璃','quantity':2,'size_mm':[150,170,3]},{'item':'已固定的光触媒薄片','quantity':1,'size_mm':[140,170,.3],'note':'现有资料设计值，实物厚度与涂层牢度待核对'}],'duct_interface':{'body_port_ID_mm':118,'adapter_OD_mm':116,'flow_bore_ID_mm':100,'installed_window_duct_not_included':True}},ensure_ascii=False,indent=2),encoding='utf-8')
with open(OUT/'零件清单.csv','w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['编号','零件','数量','用途/版本','打印朝向包围尺寸mm','文件'])
 for r in manifest:w.writerow([r['id'],r['name_zh'],r['quantity'],r['variant'],' × '.join(f'{v:.2f}' for v in r['print_bounds_mm']),r['file']])
bpy.app.driver_namespace['C01_STL_MANIFEST']=manifest
print(json.dumps({'unique_stl':len(manifest),'key_plate':str(plate),'dimensions':[(r['id'],[round(v,3) for v in r['print_bounds_mm']]) for r in manifest]},ensure_ascii=False))


import struct,json,collections,math
from pathlib import Path
root=Path(bpy.app.driver_namespace['C01_OUT'])
results=[]
for path in sorted((root/'02_STL').rglob('*.stl')):
 data=path.read_bytes();n=struct.unpack_from('<I',data,80)[0];edges=collections.Counter();deg=0;vol=0
 for i in range(n):
  a=struct.unpack_from('<12fH',data,84+50*i)
  coords=[Vector(a[j:j+3]) for j in [3,6,9]]
  v=[tuple(round(c*10000) for c in p) for p in coords]
  if len(set(v))<3:deg+=1;continue
  for j in range(3):edges[tuple(sorted([v[j],v[(j+1)%3]]))]+=1
  vol+=coords[0].dot(coords[1].cross(coords[2]))/6
 results.append({'file':str(path.relative_to(root)).replace('\\','/'),'triangles':n,'byte_length_valid':len(data)==84+50*n,'collapsed_triangles_at_0_0001mm':deg,'boundary_edges':sum(v==1 for v in edges.values()),'non_two_face_edges':sum(v!=2 for v in edges.values()),'volume_mm3':vol})
(root/'04_检查报告/16_STL文件回读检查.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(results,ensure_ascii=False))


import bpy,json,math
from pathlib import Path
OUT=Path(bpy.app.driver_namespace['C01_OUT'])
def readq(n):return json.loads((OUT/'04_检查报告'/n).read_text(encoding='utf-8'))
qa=readq('13_最终装配与网格结论.json');plane=readq('18_屋顶接触面分离平面复核.json');end=readq('17_后墙顶端面壁厚复核.json');wall=readq('11_壁厚采样检查.json')
rot=readq('07_转子运动检查.json');paths=readq('08_拆装路径检查.json')+readq('09_锁键与盖板路径检查.json');stls=readq('16_STL文件回读检查.json')
unresolved=[c for c in qa['collisions'] if not (set([c['a'],c['b']])=={'BODY','ROOF_SEAT'} and plane['separated_within_tolerance'])]
wall_remaining=[{'part':r['part'],'flag':f} for r in wall['parts'] for f in r['below_2_95_mm'] if not (r['part']=='BODY' and abs(f['position_mm'][1]-89)<.001 and abs(f['position_mm'][2]-287.05)<.001 and min(q['wall_mm'] for q in end['rear_wall_transverse_probes'])>3.99)]
final={'version':'GLYX Chimney C01 final after stage 27','scope':'digital concept model, not physical performance certification','envelope_mm':qa['assembly_size_mm'],'assembly_objects':23,'printable_assembly_pieces_rotor_variant':20,'printable_assembly_pieces_open_variant':18,'possible_static_pairs':qa['possible_assembly_pairs'],'candidate_static_pairs':qa['positive_aabb_pairs_tested'],'raw_solver_flags':len(qa['collisions']),'resolved_coplanar_solver_flags':1,'unresolved_static_collisions':unresolved,'motion_poses':rot['poses']+sum(r['poses'] for r in paths),'motion_pair_checks':rot['pair_checks']+sum(r['pair_checks'] for r in paths),'motion_failures':rot['failures']+[f for r in paths for f in r['failures']],'thickness_rays':sum(r['rays'] for r in wall['parts']),'resolved_end_face_ray_flags':1,'unresolved_wall_screen_flags':wall_remaining,'nominal_printed_min_wall_mm':3,'main_wall_mm':4,'rear_port_center_z_mm':222,'rear_port_top_z_mm':281,'rear_roof_inner_z_mm':285.7,'rear_port_top_vertical_ligament_mm':4.7,'stl_files':len(stls),'stl_readback_all_closed':all(r['byte_length_valid'] and r['boundary_edges']==0 and r['non_two_face_edges']==0 and r['collapsed_triangles_at_0_0001mm']==0 and r['volume_mm3']>0 for r in stls),'physical_validation_completed':False,'not_verified':['slicing and support removal','strength and warping','airtightness and latch retention','rotor self-start','natural air volume and reverse flow','UV irradiance and photocatalytic formaldehyde removal']}
(OUT/'04_检查报告/19_最终人工复核结论.json').write_text(json.dumps(final,ensure_ascii=False,indent=2),encoding='utf-8')
rho=1.18;g=9.81;h=.196;T=298.15
stlrot=next(s for s in stls if '11_ROTOR_' in s['file']);mass=stlrot['volume_mm3']/1000*1.2/1000
phys={'formula':'delta_p = rho*g*h*delta_T/T, simplified short-column estimate only','assumptions':{'rho_kg_m3':rho,'g_m_s2':g,'effective_height_m':h,'reference_K':T,'temperature_difference_is_assumed_not_measured':True},'cases':[{'assumed_delta_T_K':d,'estimated_pressure_Pa':rho*g*h*d/T} for d in [0,5,10,20]],'wind_dynamic_pressure_reference_Pa_at_1m_s':.5*rho,'rotor_mass_assuming_1_2g_cm3_kg':mass,'illustrative_plain_bearing_friction_torque_Nm':[mu*mass*g*.004 for mu in [.1,.3]],'pressure_torque_scale_at_10K_Nm':rho*g*h*10/T*math.pi*(.038778**2)*.038778,'torque_numbers_are_not_test_results':True,'note':'The pressure torque figure is only a dimensional scale, not a validated rotor model or rigorous torque bound. Actual startup can fail. Wind, ducts, building pressure and makeup-air losses are excluded. No predicted flow rate is provided.'}
(OUT/'04_检查报告/20_自然驱动量级估算.json').write_text(json.dumps(phys,ensure_ascii=False,indent=2),encoding='utf-8')
frames={k:[list(r) for r in bpy.app.driver_namespace[k]] for k in ['C01_Mf','C01_Mr','C01_Mb']}
params={'unit':'mm','frames_metre_units':frames,'assembly_envelope_mm':qa['assembly_size_mm'],'main_wall_mm':4,'min_printed_feature_mm':3,'roof_slope_dz_dy':.45,'roof_angle_deg':math.degrees(math.atan(.45)),'roof_plane':'z=247+0.45*y','glass_mm':[150,170,3],'glass_pocket_mm':[152,172,5],'sheet_nominal_mm':[140,170,.3],'intake_mm':[150,56],'rear_outlet_center_mm':[0,88,222],'body_port_diameter_mm':118,'connector_outer_diameter_mm':116,'bore_diameter_mm':100,'shaft_mm':8,'rotor_bore_mm':10,'key_shaft_mm':6,'key_hole_mm':8,'key_lug_mm':[12,4,3],'key_entry_mm':[14,6],'fitting_nominal_side_gap_mm':1,'bearing_and_seating_contacts_intentional':True,'back_flow_floor_thickness_normal_mm':4,'back_flow_floor_reference_z_mm':208.546296}
(OUT/'05_参数源文件/最终参数.json').write_text(json.dumps(params,ensure_ascii=False,indent=2),encoding='utf-8')
bpy.context.scene['C01_saved_frames']=json.dumps(frames)
print(json.dumps({'final':final,'physics':phys},ensure_ascii=False))
