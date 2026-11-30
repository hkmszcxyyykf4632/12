
import bpy,math,json,struct,collections,gzip
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(r'C:/Users/acer/Documents/Codex/2026-09-08/3d-3d-25cm-25cm-35cm-3d/outputs/GLYX_C03_屋顶导光圆筒_600mm_20261130')
exec((ROOT/'05_建模源文件/common.py').read_text('utf-8'))
base=bpy.data.scenes['C03_01_600mm屋顶圆筒总装'];bpy.context.window.scene=base
o=mm(bpy.data.objects['C03_ROD_TOP_KEEPER']);boolean(o,cylinder('flat_print_base',92,528,550),'INTERSECT');finish(o,'ROD_TOP_KEEPER','frame')
# Replacing only the full keeper also updates existing display copies.
for sc in bpy.data.scenes:
 if sc.name.startswith('C03_') and sc!=base:
  for d in sc.objects:
   if d.get('part_id')=='ROD_TOP_KEEPER':d.data=o.data.copy()
src=(ROOT.parent/'GLYX_C02_直圆筒无电概念机_20261130/05_制作记录/STL导出工具.py').read_text('utf-8').replace('GLYX C02','GLYX C03 prototype')
(ROOT/'05_建模源文件/STL导出工具.py').write_text(src,'utf-8');exec(src)
rx=lambda a:Matrix.Rotation(math.radians(a),4,'X')
ry=lambda a:Matrix.Rotation(math.radians(a),4,'Y')
rz=lambda a:Matrix.Rotation(math.radians(a),4,'Z')
I=Matrix.Identity(4)
spec=[
 ('LOWER_TUBE','下直筒','ASA',1,I),
 ('MIDDLE_FLANGE','中筒及定位法兰','ASA',1,I),
 ('UPPER_VENT_TUBE','上筒及侧排雨罩','ASA',1,I),
 ('DOME_RETAINER','玻璃罩旋锁压环','PA12',1,I),
 ('ROD_BOTTOM_CUP','玻璃柱下托座','PA12',1,I),
 ('ROD_TOP_KEEPER','玻璃柱上导向架','PA12',1,I),
 ('CATALYST_CAGE','光触媒整体载架','ASA',1,I),
 ('CATALYST_PRESS_1','光触媒硬质压框','ASA',4,rx(90)),
 ('CATALYST_KEY_1_1','光触媒短锁键','PA12',8,rx(-90)),
 ('LOWER_JOINT_KEY','两筒接头防转键','PA12',2,rz(-90)@ry(-90)),
 ('DOME_LOCK_KEY','顶罩防转键','PA12',1,rz(-90)@ry(-90)@rz(-90))
]
folder=ROOT/'02_STL_仅原型试制/单件_按文件名数量打印';folder.mkdir(parents=True,exist_ok=True)
records=[];arrays={}
for i,(pid,cn,mat,qty,R) in enumerate(spec,1):
 o=bpy.data.objects['C03_'+pid];vs,fs=stl_arrays(o,R);arrays[pid]=(vs,fs)
 name=f'{i:02d}_{pid}_{cn}_{mat}_{qty}件.stl';write_stl(folder/name,vs,fs)
 dims=[max(v[k] for v in vs)-min(v[k] for v in vs) for k in range(3)]
 records.append({'id':pid,'name':cn,'material_candidate':mat,'qty':qty,'file':(folder/name).relative_to(ROOT).as_posix(),'print_oriented_size_mm':dims,'material_scope':'仅原型打印候选，未认证户外屋顶使用'})
# Alternative combined plate replaces, rather than adds to, individual key quantities.
vsall=[];fsall=[];place=[]
for i,pid in enumerate(['CATALYST_KEY_1_1']*8+['LOWER_JOINT_KEY']*2+['DOME_LOCK_KEY']):
 vs,fs=arrays[pid];dx=8+(i%4)*27;dy=8+(i//4)*27;off=len(vsall)
 vsall.extend([v+Vector((dx,dy,0)) for v in vs]);fsall.extend([tuple(off+j for j in f) for f in fs]);place.append({'part':pid,'offset_mm':[dx,dy,0]})
plate=ROOT/'02_STL_仅原型试制/可选组盘';plate.mkdir(exist_ok=True)
write_stl(plate/'11枚锁键同盘_替代对应单件数量_PA12.stl',vsall,fsall)
# Native Blender printing layout from the same exported triangles.
sc=bpy.data.scenes.new('C03_05_十一枚锁键打印排版');sc.world=base.world.copy();sc.render.engine=base.render.engine
sc.render.resolution_x=1300;sc.render.resolution_y=1000;sc.render.resolution_percentage=100;sc.view_settings.view_transform=base.view_settings.view_transform;sc.view_settings.exposure=-.9
sc.unit_settings.system='METRIC';sc.unit_settings.length_unit='MILLIMETERS'
for src in base.objects:
 if src.type in ['LIGHT','CAMERA']:
  d=src.copy();d.data=src.data.copy();sc.collection.objects.link(d)
  if src==base.camera:sc.camera=d
bpy.context.window.scene=sc
for i,p in enumerate(place):
 vs,fs=arrays[p['part']];ofs=Vector(p['offset_mm'])
 o=mesh(f'组盘_{i+1:02d}',[tuple((v+ofs)*.001) for v in vs],fs);o.data.materials.append(M['key']);o['display_only']=True
bed=box('200毫米打印平台示意',(200,200,2),(100,100,-1))
for v in bed.data.vertices:v.co*=.001
bed.data.materials.append(M['roof'])
sc.camera.location=(.30,-.35,.40);sc.camera.rotation_euler=(Vector((.08,.065,.012))-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.camera.data.ortho_scale=.28
snap(13,'十一枚锁键同盘_硬材料原型件')
bpy.context.window.scene=base
checks=[]
for p in sorted((ROOT/'02_STL_仅原型试制').rglob('*.stl')):
 data=p.read_bytes();n=struct.unpack_from('<I',data,80)[0];edges=collections.Counter();deg=0;vol=0
 for i in range(n):
  a=struct.unpack_from('<12fH',data,84+50*i);vv=[Vector(a[j:j+3]) for j in [3,6,9]];ids=[tuple(round(x*10000) for x in v) for v in vv]
  if len(set(ids))<3:deg+=1
  for j in range(3):edges[tuple(sorted([ids[j],ids[(j+1)%3]]))]+=1
  vol+=vv[0].dot(vv[1].cross(vv[2]))/6
 checks.append({'file':p.relative_to(ROOT).as_posix(),'triangles':n,'length_valid':len(data)==84+n*50,'degenerate':deg,'non_two_face_edges':sum(x!=2 for x in edges.values()),'volume_mm3':vol})
(ROOT/'04_检查与说明/10_STL回读与打印清单.json').write_text(json.dumps({'unique_printed_parts':11,'total_printed_pieces':22,'plate_alternative':place,'parts':records,'stl_readback':checks},ensure_ascii=False,indent=2),'utf-8')
print(json.dumps({'parts':records,'stl_issues':[r for r in checks if r['non_two_face_edges'] or r['degenerate'] or not r['length_valid']]},ensure_ascii=False))
