
bpy.context.window.scene=bpy.data.scenes[bpy.app.driver_namespace['C01_MAIN']]
# Lower the complete outlet system 2mm without changing the exterior envelope.
Mb=Matrix(bpy.app.driver_namespace['C01_Mb']);Mb=Matrix.Translation((0,0,-.002))@Mb
bpy.app.driver_namespace['C01_Mb']=[list(row) for row in Mb]
moving={'EXHAUST_CASSETTE','OPEN_ADAPTER','ROTOR','REAR_CAP','KEY_REAR_1','KEY_REAR_2'}
for ob in bpy.data.objects:
 if ob.type=='MESH' and ob.get('part_id') in moving:ob.matrix_world=Matrix.Translation((0,0,-.002))@ob.matrix_world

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
for x in [-76,76]:union([body,box('REAR_BOSS',(24,8,28),(x,86,222))],'BODY')
cut(body,box('INTAKE_CUT',(150,56,10),(0,-56,26)))
cut(body,cyl('OUTLET_CUT',59,16,(0,88,222),'Y'))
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


for ob in list(bpy.data.objects):
 if ob!=body and ob.type=='MESH' and ob.get('part_id')=='BODY' and not ob.name.startswith('SECTION_'):ob.data=body.data
main=bpy.context.scene
section=bpy.data.scenes['03_剖面_风道说明'];bpy.context.window.scene=section
sec=next(o for o in section.objects if o.get('part_id')=='BODY')
sec.data=body.data.copy();sec.matrix_world=body.matrix_world.copy()
cut(sec,box('SECTION_CUT',(300,650,650),(150,0,180)))
bpy.context.window.scene=main
body['rear_outlet_centre_z_mm']=222
body['minimum_vertical_ligament_above_rear_port_mm']=4.7
snapshot(25,'排风孔上缘加厚与后端整体下移2毫米')
print('Rear outlet centre 222mm; rear roof inner edge 285.7mm; port top 281mm; minimum vertical ligament 4.7mm.')
