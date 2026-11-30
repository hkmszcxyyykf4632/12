
import bpy
from pathlib import Path
ROOT=Path(r'C:/Users/acer/Documents/Codex/2026-09-08/3d-3d-25cm-25cm-35cm-3d/outputs/GLYX_C03_屋顶导光圆筒_600mm_20261130')
exec((ROOT/'05_建模源文件/common.py').read_text('utf-8'))
# Refine the clamp ledge clearance before completing the inner assembly.
old=bpy.data.objects['C03_DOME_RETAINER'];bpy.data.objects.remove(old,do_unlink=True)
ret=lathe('retainer',[(101,536),(109,536),(109,558),(math.sqrt(126**2-83**2),558),(math.sqrt(126**2-75**2),550),(105,550),(105,545),(101,545)])
for a in [45,135,225,315]:
 cut(ret,sector('cap_track',100,106,a-7,a+37,537,543))
 cut(ret,sector('cap_entry',100,106,a-7,a+7,535,543))
finish(ret,'DOME_RETAINER','frame')
cup=ring('cup_outer',88,94,204,210)
union(cup,cylinder('cup_floor',26,204,210))
union(cup,ring('cup_wall',21,26,209.5,223))
for a in [0,120,240]:
 arm=box('cup_arm',(68,8,6),(56,0,207));transform(arm,Matrix.Rotation(math.radians(a),4,'Z'));union(cup,arm)
finish(cup,'ROD_BOTTOM_CUP','frame')
keeper=ring('keeper_outer',88,94,534,540)
union(keeper,ring('upper_rod_guide',21,27,528,542))
union(keeper,ring('upper_rod_stop',18,27,541,547))
for a in [0,120,240]:
 arm=box('keeper_arm',(66,8,6),(57,0,537));transform(arm,Matrix.Rotation(math.radians(a),4,'Z'));union(keeper,arm)
finish(keeper,'ROD_TOP_KEEPER','frame')
profile=[(0,210),(20,210),(20,250),(20,295),(20,305),(20,350),(20,360),(20,405),(20,420),(20,540),(0,540)]
rod=finish(lathe('guide_rod',profile,128),'GLASS_ROD','glass',False)
rod.data.materials.append(M['frost'])
for f in rod.data.polygons:
 z=sum(rod.data.vertices[i].co.z for i in f.vertices)/len(f.vertices)*1000
 if any(lo<z<hi for lo,hi in [(250,295),(305,350),(360,405)]):f.material_index=1
rod['side_emission']='磨砂出光区是加工试验设想；渲染粗糙度不代表真实散射率'
cage=ring('cage_bottom',76,82,230,236);union(cage,ring('cage_top',76,82,424,430))
for a in [45,135,225,315]:
 rib=box('cage_locator',(10,8,200),(84,0,330));transform(rib,Matrix.Rotation(math.radians(a),4,'Z'));union(cage,rib)
# Four fixed backs form one connected carrier; all press frames remain removable.
for i,a in enumerate([0,90,180,270],1):
 R=Matrix.Rotation(math.radians(a),4,'Z')
 back=box('sheet_back',(47,6,200),(0,55,330))
 cut(back,box('aperture',(29,12,164),(0,55,330)))
 cut(back,box('sheet_pocket',(37,2.4,172),(0,53.1,330)))
 for z in [237,423]:
  hole=cylinder('key_round',4,-12,12);slot=box('key_slot',(14,6,24),(0,0,0));union(hole,slot)
  transform(hole,Matrix.Translation((0,55,z))@Matrix.Rotation(math.pi/2,4,'X'));cut(back,hole)
 transform(back,R);union(cage,back)
 for z in [235,425]:
  for x in [-19.5,19.5]:
   arm=box('cage_bridge',(8,28,10),(x,68,z));transform(arm,R);union(cage,arm)
 press=box('sheet_press',(47,4,200),(0,50,330));cut(press,box('press_open',(29,8,164),(0,50,330)))
 for z in [237,423]:
  hole=cylinder('key_round',4,-12,12);union(hole,box('key_slot',(14,6,24),(0,0,0)))
  transform(hole,Matrix.Translation((0,50,z))@Matrix.Rotation(math.pi/2,4,'X'));cut(press,hole)
 transform(press,R);finish(press,'CATALYST_PRESS_'+str(i),'frame')
 sheet=box('sheet',(35,.3,170),(0,53.15,330));transform(sheet,R);finish(sheet,'CATALYST_SHEET_'+str(i),'sheet',False)
# Trim the locator ribs to a true radius 89, giving 1mm at the 90mm joint bore.
boolean(cage,cylinder('cage_envelope',89,229,431),'INTERSECT')
finish(cage,'CATALYST_CAGE','frame')
hidden=[]
for o in bpy.context.scene.objects:
 if o.get('part_id') in ['LOWER_TUBE','MIDDLE_FLANGE','UPPER_VENT_TUBE','DOME_RETAINER','GLASS_DOME']:
  hidden.append(o);o.hide_render=True
snap(3,'中央玻璃导光柱与四面光触媒_隐藏外壳')
for o in hidden:o.hide_render=False
snap(4,'弧面玻璃罩与内部导光总装')
