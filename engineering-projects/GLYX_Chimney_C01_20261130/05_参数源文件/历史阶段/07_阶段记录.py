# 历史制作记录，依赖当时的场景状态；不等于独立重建脚本。

adapter=bpy.data.objects['C01_EXHAUST_CASSETTE']
plain=adapter.copy();plain.data=adapter.data.copy();bpy.context.scene.collection.objects.link(plain)
plain.name='C01_OPEN_ADAPTER';plain['part_id']='OPEN_ADAPTER';plain['assembly']=False
plain['variant']='preferred unobstructed baseline, replaces rotor cassette'
plain.hide_render=True;plain.hide_set(True)
# Bayonet slots retain >=3.5mm radial wall; entry and locked tracks are explicit solids.
for a in [0,180]:
 cut(adapter,sector_y('CUT',49,54.5,a-6,a+36,154,160))
 cut(adapter,sector_y('CUT',49,54.5,a-6,a+6,154,168))
for a in [0,120,240]:
 union([adapter,radial_arm('FRONT_SPIDER',0,51,4,100,104,a)],'EXHAUST_CASSETTE')
union([adapter,cyl('AXLE',4,64,(0,134,224),'Y')],'EXHAUST_CASSETTE')
union([adapter,cyl('FRONT_SPACER',8,14,(0,111,224),'Y')],'EXHAUST_CASSETTE')
rotor=cyl('ROTOR',12,14,(0,126,224),'Y',TEAL)
for a in [0,90,180,270]:
 blade=box('BLADE',(30,3.2,16),(23,126,224),TEAL)
 C=Matrix.Translation((23*MM,126*MM,224*MM))
 blade.matrix_world=C @ Matrix.Rotation(math.radians(30),4,'X') @ C.inverted() @ blade.matrix_world
 C2=Matrix.Translation((0,126*MM,224*MM))
 blade.matrix_world=C2 @ Matrix.Rotation(math.radians(a),4,'Y') @ C2.inverted() @ blade.matrix_world
 union([rotor,blade],'ROTOR')
cut(rotor,cyl('CUT',5,18,(0,126,224),'Y'))
rotor['minimum_blade_thickness_mm']=3.2;rotor['role']='passive wind-driven indicator; starting torque not verified'
rotor['axle_radial_gap_mm']=1;rotor['axial_gap_each_side_mm']=1
cap=ring_y('REAR_CAP',49,45,154,166)
union([cap,ring_y('SHOULDER',58,45,166,170)],'REAR_CAP')
for a in [0,120,240]:
 union([cap,radial_arm('REAR_SPIDER',0,46,4,164,168,a)],'REAR_CAP')
union([cap,cyl('REAR_SPACER',8,34,(0,151,224),'Y')],'REAR_CAP')
cut(cap,cyl('CUT',5,40,(0,151,224),'Y'))
for x in [-50.5,50.5]:union([cap,box('TAB',(5,4,8),(x,157,224))],'REAR_CAP')
C=Matrix.Translation((0,0,224*MM))
cap.matrix_world=C @ Matrix.Rotation(math.radians(-30),4,'Y') @ C.inverted() @ cap.matrix_world
# Positive X rotates toward positive Z under -Y rotation: locked at +30 degrees.
cap['bayonet_locked_angle_deg']=30;cap['nominal_wall_mm']=4
snapshot(7,'可拆无电转子与后端旋锁')
