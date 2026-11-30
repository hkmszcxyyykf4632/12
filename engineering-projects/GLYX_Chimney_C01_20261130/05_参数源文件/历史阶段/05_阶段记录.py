# 历史制作记录，依赖当时的场景状态；不等于独立重建脚本。

Mr=Matrix.Translation((0,0,247*MM)) @ Matrix.Rotation(math.atan(.45),4,'X')
roof=local_box('ROOF_SEAT',(198,200,8),(0,0,4),Mr)
cut(roof,local_box('CUT',(140,160,14),(0,0,4),Mr))
cut(roof,local_box('CUT',(152,172,6),(0,0,6),Mr))
# Trim front edge at Y=-88 so the roof never cuts into the front seat.
cut(roof,box('CUT',(240,100,360),(0,-138,160)))
union([roof,box('ROOF_FRONT_LAP',(198,4,4),(0,-90,209.4))],'ROOF_SEAT')
roof['minimum_ledge_mm']=3
rret=local_box('ROOF_RETAINER',(198,200,4),(0,0,10),Mr,TEAL)
cut(rret,local_box('CUT',(144,164,10),(0,0,10),Mr))
cut(rret,box('CUT',(240,100,360),(0,-138,160)))
rglass=local_box('GLASS_ROOF',(150,170,3),(0,0,5.5),Mr,GLASS)
rglass['printable']=False;rglass['stock_mm']='150 x 170 x 3'
body=bpy.data.objects['C01_BODY']
for x in [-86,86]:
 for y in [-66,66]:
  for o in [roof,rret,body]:hole_key(o,x,y,Mr)
bpy.app.driver_namespace['C01_Mr']=[list(row) for row in Mr]
snapshot(5,'斜顶采光窗与前窗搭接')
