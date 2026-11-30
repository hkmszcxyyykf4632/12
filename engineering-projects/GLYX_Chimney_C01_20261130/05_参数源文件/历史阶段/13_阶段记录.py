# 历史制作记录，依赖当时的场景状态；不等于独立重建脚本。

bpy.data.objects.remove(bpy.data.objects['C01_REAR_CAP'],do_unlink=True)
def mb(a,b,op):
 active(a);m=a.modifiers.new('Closed solid '+op,'BOOLEAN');m.operation=op;m.solver='MANIFOLD';m.object=b
 bpy.ops.object.modifier_apply(modifier=m.name);bpy.data.objects.remove(b,do_unlink=True);return a
cap=cyl('REAR_CAP',49,13,(0,160.5,224),'Y')
mb(cap,cyl('CUT',45,17,(0,160.5,224),'Y'),'DIFFERENCE')
shoulder=cyl('SHOULDER',58,4,(0,168,224),'Y')
mb(shoulder,cyl('CUT',45,8,(0,168,224),'Y'),'DIFFERENCE')
mb(cap,shoulder,'UNION')
for a in [0,120,240]:mb(cap,radial_arm('REAR_SPIDER',0,46,4,164,168,a),'UNION')
mb(cap,cyl('REAR_SPACER',9,34,(0,151,224),'Y'),'UNION')
for x in [-50.5,50.5]:mb(cap,box('TAB',(5,4,8),(x,157,224)),'UNION')
mb(cap,cyl('CUT',5,42,(0,152,224),'Y'),'DIFFERENCE')
C=Matrix.Translation((0,0,224*MM))
cap.matrix_world=C @ Matrix.Rotation(math.radians(-30),4,'Y') @ C.inverted() @ cap.matrix_world
cap['bayonet_locked_angle_deg']=30;cap['nominal_bearing_wall_mm']=4
snapshot(13,'后盖轴套实体整理')
