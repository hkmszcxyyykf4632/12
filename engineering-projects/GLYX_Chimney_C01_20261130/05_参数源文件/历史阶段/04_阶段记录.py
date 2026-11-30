# 历史制作记录，依赖当时的场景状态；不等于独立重建脚本。

# Fixed, removable reaction cassette: sunlight-facing thin sheet and parallel airflow.
core=box('CORE',(188,4,186),(0,-24,121),BLACK)
for x in [-92,92]:
 union([core,box('CORE_SIDE',(4,13.3,186),(x,-28.65,121),BLACK)],'CORE')
for x in [-90,90]:
 union([core,box('CORE_LIP',(8,3,186),(x,-33.8,121),BLACK)],'CORE')
union([core,box('CORE_STOP',(188,13.3,3),(0,-28.65,28.5),BLACK)],'CORE')
# The stop was designed with its upper face at Z30; flush lower face corrected to Z28.
# It needs >=3mm thickness, so top is Z31. Raise the retained parts 1mm accordingly.
core['minimum_structural_mm']=3
# Increase stop to 4mm, solidly united to the floor-bearing bulkhead.
union([core,box('CORE_STOP_FILL',(188,13.3,4),(0,-28.65,30),BLACK)],'CORE')
# Paper and its retaining frame sit above the stop, on a continuous backing.
paper=box('CATALYST_SHEET',(140,.3,170),(0,-26.15,122),WHITE,False)
paper['stock_mm']='140 x 170 x 0.3; supplied sheet to verify'
frame=box('PAPER_RETAINER',(178,4,180),(0,-29.3,122),TEAL)
cut(frame,box('CUT',(134,10,164),(0,-29.3,122)))
frame['nominal_thickness_mm']=4
core['sliding_clearance_each_side_mm']=1
core['function']='fixed sunlight facing carrier; air passes beside sheet, not through it'
snapshot(4,'固定光触媒内芯与连续上升风道')

core=bpy.data.objects['C01_CORE']
cut(core,box('CUT',(210,80,40),(0,-24,8)))
# Continuous bottom stop now spans Z28..32 (4 mm), frame rests at Z32.
core['bottom_stop_mm']=4
snapshot(4,'固定光触媒内芯与连续上升风道')
