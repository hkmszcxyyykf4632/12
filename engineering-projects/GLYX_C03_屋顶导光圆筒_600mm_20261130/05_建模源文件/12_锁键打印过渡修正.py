
import bpy,math,json
from pathlib import Path
ROOT=Path(r'C:/Users/acer/Documents/Codex/2026-09-08/3d-3d-25cm-25cm-35cm-3d/outputs/GLYX_C03_屋顶导光圆筒_600mm_20261130')
exec((ROOT/'05_建模源文件/common.py').read_text('utf-8'))
def printable_key(name,z0,z1,l0,l1,h0):
 k=cylinder(name,3,l0,h0+.1)
 union(k,box('cross_lug',(4,12,l1-l0),(0,0,(l0+l1)/2)))
 union(k,lathe('printable_45deg_head',[(0,h0),(3,h0),(8,h0+5),(8,h0+8.4),(0,h0+8.4)]))
 union(k,box('grip',(4,12,3.6),(0,0,h0+9.8)))
 return k
for i,a in enumerate([0,90,180,270],1):
 for j,z in enumerate([237,423],1):
  pid=f'CATALYST_KEY_{i}_{j}';bpy.data.objects.remove(bpy.data.objects['C03_'+pid],do_unlink=True)
  k=printable_key('key',-9,6,-10,-7,5)
  transform(k,Matrix.Rotation(math.radians(a),4,'Z')@Matrix.Translation((0,52,z))@Matrix.Rotation(math.pi/2,4,'X'));finish(k,pid,'key')
for z,pid,ang in [(172,'LOWER_JOINT_KEY',0),(352,'UPPER_JOINT_KEY',0),(543,'DOME_LOCK_KEY',90)]:
 bpy.data.objects.remove(bpy.data.objects['C03_'+pid],do_unlink=True)
 vals=(93,111,91,94,110) if ang else (88,106,86,89,105)
 k=printable_key('key',*vals)
 transform(k,Matrix.Rotation(math.radians(ang),4,'Z')@Matrix.Translation((0,0,z))@Matrix.Rotation(math.pi/2,4,'Y')@Matrix.Rotation(math.pi/2,4,'Z'));finish(k,pid,'key')
# Retest changed key geometry using the previously approved motion sequence only.
src=(ROOT/'05_建模源文件/07_锁键运动验证.py').read_text('utf-8')
src=src[src.index("exec(motion)")+len("exec(motion)"):]
exec((ROOT/'05_建模源文件/运动检查工具.py').read_text('utf-8'))
exec(src)
print('KEY_HEADS tapered for upright prototype printing; nominal structural crossbars >=3 mm.')
