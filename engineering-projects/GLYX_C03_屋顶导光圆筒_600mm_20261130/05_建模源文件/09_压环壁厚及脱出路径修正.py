
import bpy,math,json
from pathlib import Path
ROOT=Path(r'C:/Users/acer/Documents/Codex/2026-09-08/3d-3d-25cm-25cm-35cm-3d/outputs/GLYX_C03_屋顶导光圆筒_600mm_20261130')
exec((ROOT/'05_建模源文件/common.py').read_text('utf-8'))
o=mm(bpy.data.objects['C03_UPPER_VENT_TUBE'])
cut(o,ring('remove_overwide_glass_seat',100,106,545.999,550.1));finish(o,'UPPER_VENT_TUBE')
bpy.data.objects.remove(bpy.data.objects['C03_DOME_RETAINER'],do_unlink=True)
o=lathe('retainer',[(101,534),(110,534),(110,558),(math.sqrt(126**2-83**2),558),(101,550)])
for a in [45,135,225,315]:
 cut(o,sector('track',100,106,a-7,a+37,537,543))
 cut(o,sector('entry',100,106,a-7,a+7,533,543))
h=cylinder('key_hole',4,82,120);union(h,box('key_slot',(14,6,38),(0,0,101)))
T=Matrix.Rotation(math.pi/2,4,'Z')@Matrix.Translation((0,0,543))@Matrix.Rotation(math.pi/2,4,'Y')@Matrix.Rotation(math.pi/2,4,'Z')
cut(o,transform(h,T));finish(o,'DOME_RETAINER','frame')
exec((ROOT/'05_建模源文件/运动检查工具.py').read_text('utf-8'))
r=sweep('取出屋顶罩压环_先拔出罩锁键',['DOME_RETAINER'],['UPPER_VENT_TUBE','GLASS_DOME','ROD_TOP_KEEPER'],[zrot(a) for a in range(0,31,3)]+[translation(z=d)@zrot(30) for d in range(2,81,4)])
p=ROOT/'04_检查与说明/04_主要拆装路径检查.json';rep=json.loads(p.read_text('utf-8'));rep[0]=r;p.write_text(json.dumps(rep,ensure_ascii=False,indent=2),'utf-8')
print(json.dumps(r,ensure_ascii=False))
