
import bpy
from pathlib import Path
ROOT=Path(r'C:/Users/acer/Documents/Codex/2026-09-08/3d-3d-25cm-25cm-35cm-3d/outputs/GLYX_C03_屋顶导光圆筒_600mm_20261130')
exec((ROOT/'05_建模源文件/common.py').read_text('utf-8'))
u=mm(bpy.data.objects['C03_UPPER_VENT_TUBE'])
for a in [0,180]:
 cut(u,sector('side_port',94,102,a-30,a+30,480,526))
 union(u,sector('hood_outer',120,125,a-39,a+39,478,532))
 union(u,sector('hood_top',99,125,a-39,a+39,526,532))
 for edge in [a-39,a+36]:union(u,sector('hood_cheek',99,125,edge,edge+3,478,532))
# The four lugs retain the glass clamp; building wind fixation remains unverified.
for a in [45,135,225,315]:union(u,sector('dome_lug',99,105,a+24,a+36,538,542))
finish(u,'UPPER_VENT_TUBE')
clamp=lathe('glass_clamp',[(101,536),(109,536),(109,558),(math.sqrt(126**2-83**2),558),(math.sqrt(126**2-75**2),550),(101,550)])
for a in [45,135,225,315]:
 cut(clamp,sector('glass_cap_groove',100,106,a-7,a+37,537,543))
 cut(clamp,sector('glass_cap_entry',100,106,a-7,a+7,535,543))
finish(clamp,'DOME_RETAINER','frame')
outer=[(125*math.sin(math.acos(75/125)*(1-i/36)),475+125*math.cos(math.acos(75/125)*(1-i/36))) for i in range(37)]
inner=[(121*math.sin(math.acos(75/121)*i/36),475+121*math.cos(math.acos(75/121)*i/36)) for i in range(37)]
dome=finish(lathe('dome',outer+inner),'GLASS_DOME','glass',False)
dome['procurement']='定制玻璃罩：基底外径200，高50，球面半径125，名义厚4；不是厂家已确认规格'
snap(2,'顶部弧面玻璃罩与左右下排式侧口')
