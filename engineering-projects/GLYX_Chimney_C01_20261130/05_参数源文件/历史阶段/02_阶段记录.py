# 历史制作记录，依赖当时的场景状态；不等于独立重建脚本。

# Raise the integrated skids to make room for a bottom intake.
base=bpy.data.objects['C01_BASE_底座_4mm'];base.dimensions=(.198,.178,.004);base.location=(0,.001,.026)
active(base);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
for o in list(bpy.context.scene.objects):
 if o.name.startswith('C01_FOOT'):bpy.data.objects.remove(o,do_unlink=True)
pieces=[base]
for x in [-87,87]:pieces.append(box('SKID',(12,178,24),(x,1,12)))
for x0,x1 in [(-99,-95),(95,99)]:
 pieces.append(profile_x('SIDE',x0,x1,[(-88,28),(90,28),(90,287.5),(-88,207.4)]))
pieces.append(box('BACK',(190,4,259.5),(0,88,157.75)))
body=union(pieces,'BODY')
# continuous roof and front locking rails tied to the walls
for x0,x1 in [(-99,-75),(75,99)]:
 rail=profile_x('ROOF_RAIL',x0,x1,[(-88,199.4),(86,277.7),(86,285.7),(-88,207.4)])
 union([body,rail],'BODY')
for x in [-87,87]:union([body,box('FRONT_RAIL',(24,8,174),(x,-84,115))],'BODY')
# The open bottom aperture stays in front of the reaction bulkhead.
cut(body,box('INTAKE_CUT',(150,56,10),(0,-56,26)))
# Single intended outdoor exhaust opening.
cut(body,cyl('OUTLET_CUT',59,16,(0,88,224),'Y'))
# Internal continuous guide rails, a 1 mm gap around the removable core.
for x in [-92,92]:
 for y in [-38.3,-19]:
  union([body,box('CORE_GUIDE',(6,4,186),(x,y,121))],'BODY')
body['nominal_wall_mm']=4
body['build_orientation']='rear outside face to print bed; no unsupported glazing posts'
sc=bpy.context.scene
for o in sc.objects:
 if o.type=='LIGHT':o.data.energy*=.14
stagefloor=box('展示台_不打印',(600,600,4),(0,0,-3),mat('C01_台面',(.21,.23,.25)),False)
stagefloor['assembly']=False
snapshot(2,'厚壁外壳与底部进气')
