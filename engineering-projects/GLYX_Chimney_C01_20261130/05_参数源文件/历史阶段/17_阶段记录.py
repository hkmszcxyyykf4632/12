# 历史制作记录，依赖当时的场景状态；不等于独立重建脚本。

main=bpy.data.scenes[bpy.app.driver_namespace['C01_MAIN']];bpy.context.window.scene=main
body=bpy.data.objects['C01_BODY']
ramp=profile_x('REAR_FLOW_FLOOR',-96,96,[(-21,207.546296),(87,158.546296),(87,162.546296),(-21,211.546296)])
active(body);m=body.modifiers.new('Integral sloped flow floor','BOOLEAN');m.operation='UNION';m.solver='MANIFOLD';m.object=ramp
bpy.ops.object.modifier_apply(modifier=m.name);bpy.data.objects.remove(ramp,do_unlink=True)
body['flow_floor_vertical_thickness_mm']=4
body['flow_floor_normal_thickness_mm']=4/math.sqrt(1+(49/108)**2)
body['core_to_flow_floor_clearance_mm']=1
snapshot(17,'增加一体斜底导流层')
# Refresh the real cutaway from the newly checked body geometry.
section=bpy.data.scenes['03_剖面_风道说明'];bpy.context.window.scene=section
old=bpy.data.objects.get('SECTION_BODY')
if old:bpy.data.objects.remove(old,do_unlink=True)
dup=body.copy();dup.data=body.data.copy();section.collection.objects.link(dup);dup.name='SECTION_BODY';dup['assembly']=False;dup['printable']=False
cut(dup,box('SECTION_CUT',(300,650,650),(150,0,180)))
snapshot(18,'斜底导流层剖面')
bpy.context.window.scene=main
