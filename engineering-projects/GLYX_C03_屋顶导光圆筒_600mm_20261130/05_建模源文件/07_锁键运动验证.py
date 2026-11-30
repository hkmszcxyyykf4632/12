
import bpy,bmesh
from pathlib import Path
ROOT=Path(r'C:/Users/acer/Documents/Codex/2026-09-08/3d-3d-25cm-25cm-35cm-3d/outputs/GLYX_C03_屋顶导光圆筒_600mm_20261130')
exec((ROOT/'05_建模源文件/common.py').read_text('utf-8'))
o=mm(bpy.data.objects['C03_ROD_TOP_KEEPER'])
boolean(o,cylinder('keeper_outer_envelope',91,520,550),'INTERSECT')
finish(o,'ROD_TOP_KEEPER','frame')
basecode=(ROOT.parent/'GLYX_C02_直圆筒无电概念机_20261130/05_制作记录/检查工具.py').read_text('utf-8')
(ROOT/'05_建模源文件/检查工具.py').write_text(basecode,'utf-8')
motion=(ROOT.parent/'GLYX_C02_直圆筒无电概念机_20261130/05_制作记录/运动检查工具.py').read_text('utf-8')
motion=motion.replace("OUT=Path(bpy.data.filepath).resolve().parent.parent","OUT=ROOT").replace("05_制作记录/检查工具.py","05_建模源文件/检查工具.py").replace("'C02_'","'C03_'")
(ROOT/'05_建模源文件/运动检查工具.py').write_text(motion,'utf-8')
exec(motion)
report=[]
for i,a in enumerate([0,90,180,270],1):
 for j,z in enumerate([237,423],1):
  name=f'CATALYST_KEY_{i}_{j}'
  P=Matrix.Rotation(math.radians(a),4,'Z')@Matrix.Translation((0,.052,z*.001))@Matrix.Rotation(math.pi/2,4,'X')
  Pi=P.inverted();Ts=[P@zrot(k)@Pi for k in range(0,91,15)]+[P@translation(z=d)@zrot(90)@Pi for d in range(2,23,2)]
  report.append(sweep(name+'转90度后拔出',[name],['CATALYST_CAGE',f'CATALYST_PRESS_{i}'],Ts))
for names,z,pid,angle in [(['LOWER_TUBE','MIDDLE_FLANGE'],172,'LOWER_JOINT_KEY',0),(['MIDDLE_FLANGE','UPPER_VENT_TUBE'],352,'UPPER_JOINT_KEY',0),(['UPPER_VENT_TUBE','DOME_RETAINER','ROD_TOP_KEEPER'],543,'DOME_LOCK_KEY',90)]:
 P=Matrix.Rotation(math.radians(angle),4,'Z')@Matrix.Translation((0,0,z*.001))@Matrix.Rotation(math.pi/2,4,'Y')@Matrix.Rotation(math.pi/2,4,'Z');Pi=P.inverted()
 Ts=[P@zrot(k)@Pi for k in range(0,91,15)]+[P@translation(z=d)@zrot(90)@Pi for d in range(2,37,2)]
 report.append(sweep(pid+'转90度后拔出',[pid],names,Ts))
(ROOT/'04_检查与说明/03_十一枚锁键运动检查.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8')
print('KEY_MOTION',json.dumps([{'test':r['test'],'poses':r['poses'],'fails':r['failures'][:5],'max':r['maximum_intersection_mm3']} for r in report],ensure_ascii=False))
