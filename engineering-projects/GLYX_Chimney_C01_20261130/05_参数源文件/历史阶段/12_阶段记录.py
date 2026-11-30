# 历史制作记录，依赖当时的场景状态；不等于独立重建脚本。

old=bpy.data.objects['C01_BODY'];bpy.data.objects.remove(old,do_unlink=True)
# A single hollowed wedge avoids coincident internal faces at the floor/wall junction.
body=profile_x('BODY',-99,99,[(-88,24),(90,24),(90,287.5),(-88,207.4)])
cut(body,box('HOLLOW',(190,180,400),(0,-4,228)))
for x in [-87,87]:union([body,box('SKID',(12,178,26),(x,1,13))],'BODY')
for x0,x1 in [(-99,-75),(75,99)]:
 rail=profile_x('ROOF_RAIL',x0,x1,[(-88,199.4),(86,277.7),(86,285.7),(-88,207.4)])
 union([body,rail],'BODY')
for x in [-87,87]:union([body,box('FRONT_RAIL',(24,8,174),(x,-84,115))],'BODY')
for x in [-92.5,92.5]:
 for y in [-38.3,-19]:union([body,box('CORE_GUIDE',(7,4,186),(x,y,121))],'BODY')
for x in [-76,76]:union([body,box('REAR_BOSS',(24,8,28),(x,86,224))],'BODY')
cut(body,box('INTAKE_CUT',(150,56,10),(0,-56,26)))
cut(body,cyl('OUTLET_CUT',59,16,(0,88,224),'Y'))
cut(body,box('CORE_EXTRACTION_NOTCH',(190,27,110),(0,-28.5,269)))
Mf=Matrix(bpy.app.driver_namespace['C01_Mf']);Mr=Matrix(bpy.app.driver_namespace['C01_Mr']);Mb=Matrix(bpy.app.driver_namespace['C01_Mb'])
for x in [-86,86]:
 for y in [48,186]:hole_key(body,x,y,Mf)
 for y in [-66,66]:hole_key(body,x,y,Mr)
for x in [-76,76]:hole_key(body,x,0,Mb)
body['nominal_wall_mm']=4;body['minimum_structural_mm']=4
body['build_orientation']='rear face toward bed; slice and inspect internal supports before manufacture'
snapshot(12,'一体壁体重建与连续连接')
