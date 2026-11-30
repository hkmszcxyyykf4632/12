
def boolean(a,b,operation):
 active(a);mod=a.modifiers.new('Manifold_'+operation,'BOOLEAN');mod.operation=operation;mod.solver='MANIFOLD';mod.object=b
 bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(b,do_unlink=True);return a

old=bpy.data.objects['C01_BODY'];bpy.data.objects.remove(old,do_unlink=True)
# A single hollowed wedge avoids coincident internal faces at the floor/wall junction.
body=profile_x('BODY',-99,99,[(-88,24),(90,24),(90,287.5),(-88,207.4)])
cut(body,box('HOLLOW',(190,180,400),(0,-4,228)))
for x in [-87,87]:union([body,box('SKID',(12,178,26),(x,1,13))],'BODY')
for x0,x1 in [(-99,-75),(75,99)]:
 rail=profile_x('ROOF_RAIL',x0,x1,[(-88,199.4),(87,278.15),(87,286.15),(-88,207.4)])
 union([body,rail],'BODY')
for x in [-87,87]:union([body,box('FRONT_RAIL',(24,8,175),(x,-84,114.5))],'BODY')
for x in [-92.5,92.5]:
 for y in [-38.3,-19]:union([body,box('CORE_GUIDE',(7,4,187),(x,y,120.5))],'BODY')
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
# Constant 4 mm NORMAL thickness, with perpendicular end faces.
slope=49/108;dy=4*slope/math.sqrt(1+slope*slope);dz=4/math.sqrt(1+slope*slope)
yt=-21+dy;zt=211.546296-slope*(yt+21)
yb=90;zb=211.546296-slope*(yb+21)
ramp=profile_x('REAR_FLOW_FLOOR',-96,96,[(yt-dy,zt-dz),(yb-dy,zb-dz),(yb,zb),(yt,zt)])
active(body);m=body.modifiers.new('Integral 4mm normal-thickness flow floor','BOOLEAN');m.operation='UNION';m.solver='MANIFOLD';m.object=ramp
bpy.ops.object.modifier_apply(modifier=m.name);bpy.data.objects.remove(ramp,do_unlink=True)
body['flow_floor_normal_thickness_mm']=4;body['core_to_flow_floor_clearance_mm']=1

for name in ['EXHAUST_CASSETTE','OPEN_ADAPTER']:
 o=bpy.data.objects.get('C01_'+name)
 if o:bpy.data.objects.remove(o,do_unlink=True)
adapter=cyl('EXHAUST_CASSETTE',58,83,(0,124.5,224),'Y')
union([adapter,cyl('FLANGE',62,4,(0,92,224),'Y')],'EXHAUST_CASSETTE')
for x in [-75,75]:union([adapter,box('EAR',(30,4,24),(x,92,224))],'EXHAUST_CASSETTE')
cut(adapter,cyl('SINGLE_BORE',50,87,(0,124.5,224),'Y'))
for x in [-76,76]:hole_key(adapter,x,0,Mb,-2,8)
plain=adapter.copy();plain.data=adapter.data.copy();bpy.context.scene.collection.objects.link(plain)
plain.name='C01_OPEN_ADAPTER';plain['part_id']='OPEN_ADAPTER';plain['assembly']=False;plain['variant']='unobstructed baseline';plain.hide_render=True;plain.hide_set(True)
for a in [0,180]:
 cut(adapter,sector_y('CUT',49,54.5,a-6,a+36,154,160))
 cut(adapter,sector_y('CUT',49,54.5,a-6,a+6,154,168))
for a in [0,120,240]:union([adapter,radial_arm('FRONT_SPIDER',0,51,4,100,104,a)],'EXHAUST_CASSETTE')
union([adapter,cyl('AXLE',4,64,(0,134,224),'Y')],'EXHAUST_CASSETTE')
union([adapter,cyl('FRONT_SPACER',8,14,(0,111,224),'Y')],'EXHAUST_CASSETTE')
# All display scenes use the updated solids, except their separately cut cross-sections.
for pid in ['BODY','EXHAUST_CASSETTE','OPEN_ADAPTER']:
 src=bpy.data.objects['C01_'+pid]
 for ob in bpy.data.objects:
  if ob!=src and ob.type=='MESH' and ob.get('part_id')==pid and not ob.name.startswith('SECTION_'):
   ob.data=src.data
snapshot(24,'STL实体导出前的重合面清理')
