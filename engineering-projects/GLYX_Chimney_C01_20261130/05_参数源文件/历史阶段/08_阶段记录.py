# 历史制作记录，依赖当时的场景状态；不等于独立重建脚本。

# Replace affected pieces with continuous solids or positive-overlap joins.
body=bpy.data.objects['C01_BODY'];body['assembly']=True;body['printable']=True
for n in ['CORE','EXHAUST_CASSETTE','OPEN_ADAPTER','REAR_CAP']:
 o=bpy.data.objects.get('C01_'+n)
 if o:bpy.data.objects.remove(o,do_unlink=True)
for o in list(bpy.context.scene.objects):
 if o.name.startswith('C01_KEY_'):bpy.data.objects.remove(o,do_unlink=True)
poly=[(-94,-22),(94,-22),(94,-35.3),(86,-35.3),(86,-32.3),(90,-32.3),(90,-26),(-90,-26),(-90,-32.3),(-86,-32.3),(-86,-35.3),(-94,-35.3)]
n=len(poly)
verts=[(x,y,z) for z in [28,214] for x,y in poly]
faces=[tuple(range(n-1,-1,-1)),tuple(range(n,n*2))]
faces.extend([(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)])
core=meshobj('CORE',verts,faces)
union([core,box('CORE_STOP',(188,13.3,4),(0,-28.65,30))],'CORE')
core['minimum_structural_mm']=3;core['bottom_stop_mm']=4;core['sliding_clearance_each_side_mm']=1
# Correct keys: positive material overlap at the grip.
def fixed_key(pid,x,y,M,stack=12):
 h=stack+1
 shaft=local_cyl(pid,3,h+13,(x,y,(h+1-12)/2),M,GOLD)
 union([shaft,local_box('LUG',(4,12,3),(x,y,-10.5),M,GOLD)],pid)
 union([shaft,local_cyl('HEAD',7,4,(x,y,h+2),M,GOLD)],pid)
 union([shaft,local_box('GRIP',(4,12,3.2),(x,y,h+5.4),M,GOLD)],pid)
 shaft['radial_clearance_mm']=1;return shaft
Mf=Matrix(bpy.app.driver_namespace['C01_Mf']);Mr=Matrix(bpy.app.driver_namespace['C01_Mr']);Mb=Matrix(bpy.app.driver_namespace['C01_Mb'])
for i,(x,h) in enumerate([(x,h) for x in [-86,86] for h in [48,186]],1):fixed_key('KEY_FRONT_%d'%i,x,h,Mf)
for i,(x,y) in enumerate([(x,y) for x in [-86,86] for y in [-66,66]],1):fixed_key('KEY_ROOF_%d'%i,x,y,Mr)
for i,x in enumerate([-76,76],1):fixed_key('KEY_REAR_%d'%i,x,0,Mb,4)
adapter=ring_y('EXHAUST_CASSETTE',58,50,83,166)
union([adapter,ring_y('FLANGE',62,50,90,94)],'EXHAUST_CASSETTE')
for x in [-75,75]:union([adapter,box('EAR',(30,4,24),(x,92,224))],'EXHAUST_CASSETTE')
for x in [-76,76]:hole_key(adapter,x,0,Mb,-2,8)
plain=adapter.copy();plain.data=adapter.data.copy();bpy.context.scene.collection.objects.link(plain)
plain.name='C01_OPEN_ADAPTER';plain['part_id']='OPEN_ADAPTER';plain['assembly']=False;plain['variant']='unobstructed baseline'
plain.hide_render=True;plain.hide_set(True)
for a in [0,180]:
 cut(adapter,sector_y('CUT',49,54.5,a-6,a+36,154,160))
 cut(adapter,sector_y('CUT',49,54.5,a-6,a+6,154,168))
for a in [0,120,240]:union([adapter,radial_arm('FRONT_SPIDER',0,51,4,100,104,a)],'EXHAUST_CASSETTE')
union([adapter,cyl('AXLE',4,64,(0,134,224),'Y')],'EXHAUST_CASSETTE')
union([adapter,cyl('FRONT_SPACER',8,14,(0,111,224),'Y')],'EXHAUST_CASSETTE')
cap=ring_y('REAR_CAP',49,45,154,167)
union([cap,ring_y('SHOULDER',58,45,166,170)],'REAR_CAP')
for a in [0,120,240]:union([cap,radial_arm('REAR_SPIDER',0,46,4,164,168,a)],'REAR_CAP')
union([cap,cyl('REAR_SPACER',8,34,(0,151,224),'Y')],'REAR_CAP')
for x in [-50.5,50.5]:union([cap,box('TAB',(5,4,8),(x,157,224))],'REAR_CAP')
cut(cap,cyl('CUT',5,42,(0,152,224),'Y'))
C=Matrix.Translation((0,0,224*MM))
cap.matrix_world=C @ Matrix.Rotation(math.radians(-30),4,'Y') @ C.inverted() @ cap.matrix_world
cap['bayonet_locked_angle_deg']=30
snapshot(8,'修正接口干涉与实体连接')
