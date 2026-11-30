# 历史制作记录，依赖当时的场景状态；不等于独立重建脚本。

body=bpy.data.objects['C01_BODY']
for x in [-87,87]:
 union([body,box('SKID_ROOT',(12,178,4),(x,1,24))],'BODY')
cut(body,profile_x('ROOF_PLANE_TRIM',-150,150,[(-120,193),(120,301),(120,450),(-120,450)]))
body['assembly']=True;body['printable']=True
body['minimum_structural_mm']=4
snapshot(9,'底脚加固与屋顶斜面贴合')
