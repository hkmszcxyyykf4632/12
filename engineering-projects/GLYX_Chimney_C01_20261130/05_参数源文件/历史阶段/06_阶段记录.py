# 历史制作记录，依赖当时的场景状态；不等于独立重建脚本。

Mf=Matrix(bpy.app.driver_namespace['C01_Mf']);Mr=Matrix(bpy.app.driver_namespace['C01_Mr'])
for i,(x,h) in enumerate([(x,h) for x in [-86,86] for h in [48,186]],1):
 make_key('KEY_FRONT_%d'%i,x,h,Mf)
for i,(x,y) in enumerate([(x,y) for x in [-86,86] for y in [-66,66]],1):
 make_key('KEY_ROOF_%d'%i,x,y,Mr)
Mb=Matrix.Translation((0,90*MM,224*MM)) @ Matrix.Rotation(-math.pi/2,4,'X')
body=bpy.data.objects['C01_BODY']
for x in [-76,76]:
 union([body,box('REAR_BOSS',(24,8,28),(x,86,224))],'BODY')
 hole_key(body,x,0,Mb)
adapter=ring_y('EXHAUST_CASSETTE',58,50,83,166)
flange=ring_y('FLANGE',66,50,90,94)
union([adapter,flange],'EXHAUST_CASSETTE')
for x in [-76,76]:
 union([adapter,box('EAR',(24,4,24),(x,92,224))],'EXHAUST_CASSETTE')
 hole_key(adapter,x,0,Mb,-2,8)
for i,x in enumerate([-76,76],1):make_key('KEY_REAR_%d'%i,x,0,Mb,4)
adapter['body_port_diametral_clearance_mm']=2
adapter['nominal_wall_mm']=8
bpy.app.driver_namespace['C01_Mb']=[list(row) for row in Mb]
# Keep the user's live viewport framed on the actual assembly.
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   area.spaces.active.region_3d.view_location=(0,.02,.15)
   area.spaces.active.region_3d.view_distance=.56
   area.spaces.active.region_3d.view_rotation=bpy.context.scene.camera.rotation_euler.to_quaternion()
snapshot(6,'厚壁排风接口与可拆锁键')
