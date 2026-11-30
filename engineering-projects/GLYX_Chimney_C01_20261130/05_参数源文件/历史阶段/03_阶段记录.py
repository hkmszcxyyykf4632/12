# 历史制作记录，依赖当时的场景状态；不等于独立重建脚本。

# Front glazing seat, full perimeter support, no freestanding thin posts.
Mf=Matrix.Translation((0,-88*MM,0)) @ Matrix.Rotation(math.pi/2,4,'X')
panel=local_box('FRONT_SEAT',(198,179.4,8),(0,117.7,4),Mf)
cut(panel,local_box('CUT',(140,160,14),(0,117,4),Mf))
cut(panel,local_box('CUT',(152,172,6),(0,117,6),Mf))
panel['minimum_ledge_mm']=3
ret=local_box('FRONT_RETAINER',(198,180,4),(0,117,10),Mf,TEAL)
cut(ret,local_box('CUT',(144,164,10),(0,117,10),Mf))
glass=local_box('GLASS_FRONT',(150,170,3),(0,117,5.5),Mf,GLASS)
glass['printable']=False;glass['stock_mm']='150 x 170 x 3'
body=bpy.data.objects['C01_BODY']
for x in [-86,86]:
 for h in [48,186]:
  for o in [panel,ret,body]:hole_key(o,x,h,Mf)
bpy.app.driver_namespace['C01_Mf']=[list(row) for row in Mf]
snapshot(3,'连续承托的前窗与玻璃压框')
