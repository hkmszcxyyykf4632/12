import bpy,json,gzip
from pathlib import Path
OUT=Path(bpy.data.filepath).resolve().parent.parent
with gzip.open(OUT/'05_制作记录/最终装配几何.json.gz','rt',encoding='utf-8') as f:parts=json.load(f)
sc=bpy.data.scenes.new('C02_从最终几何快照重建')
sc.unit_settings.system='METRIC';sc.unit_settings.length_unit='MILLIMETERS'
for r in parts:
 me=bpy.data.meshes.new(r['part_id']+'_重建');me.from_pydata(r['vertices_m'],[],r['faces']);me.update()
 ob=bpy.data.objects.new(r['name']+'_重建',me);sc.collection.objects.link(ob)
 ob['part_id']=r['part_id'];ob['printable']=r['printable'];ob['assembly']=True
 for n in r['material_names']:
  if n in bpy.data.materials:me.materials.append(bpy.data.materials[n])
bpy.context.window.scene=sc
print('已按米单位重建',len(parts),'个装配对象；此快照不含相机，不是参数化特征树。')
