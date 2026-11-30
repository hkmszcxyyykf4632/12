# 历史制作记录，依赖当时的场景状态；不等于独立重建脚本。

# Clear the extraction path through the top rails; retaining rails remain joined to full walls.
body=bpy.data.objects['C01_BODY']
cut(body,box('CORE_EXTRACTION_NOTCH',(190,27,110),(0,-28.5,269)))
# Capture the thin sheet on all four borders, without adhesive or soft seals.
frame=bpy.data.objects['C01_PAPER_RETAINER']
for x in [-73,73]:
 union([frame,box('PAPER_EDGE',(4,5.3,180),(x,-28.65,122),TEAL)],'PAPER_RETAINER')
union([frame,box('PAPER_BOTTOM',(150,5.3,5),(0,-28.65,34.5),TEAL)],'PAPER_RETAINER')
union([frame,box('PAPER_TOP',(150,5.3,4),(0,-28.65,210),TEAL)],'PAPER_RETAINER')
frame['paper_pocket_width_mm']=142;frame['paper_top_clearance_mm']=1;frame['paper_bottom']='gravity support face'
core=bpy.data.objects['C01_CORE']
cut(core,box('CORE_RELIEF',(180,1.2,185),(0,-25.6,123.5)))
core['backing_after_relief_mm']=3
# Increase the rear plain bearing spacer wall from nominal 3 to 4 mm.
cap=bpy.data.objects['C01_REAR_CAP']
C=Matrix.Translation((0,0,224*MM))
orig=cap.matrix_world.copy()
cap.matrix_world=C @ Matrix.Rotation(math.radians(30),4,'Y') @ C.inverted() @ cap.matrix_world
union([cap,cyl('SPACER_STRENGTH',9,34,(0,151,224),'Y')],'REAR_CAP')
cut(cap,cyl('CUT',5,42,(0,152,224),'Y'))
cap.matrix_world=orig
snapshot(10,'补足内芯抽出通道与薄片限位')
