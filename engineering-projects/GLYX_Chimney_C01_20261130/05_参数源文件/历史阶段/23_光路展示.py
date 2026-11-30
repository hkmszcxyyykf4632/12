
main=bpy.data.scenes[bpy.app.driver_namespace['C01_MAIN']]
def new_display_scene(name):
 sc=bpy.data.scenes.new(name);sc.world=main.world
 sc.render.engine=main.render.engine
 sc.render.resolution_x=1600;sc.render.resolution_y=1200;sc.render.resolution_percentage=100
 sc.eevee.taa_render_samples=128
 sc.unit_settings.system='METRIC';sc.unit_settings.length_unit='MILLIMETERS'
 for obj in main.objects:
  if obj.type in {'CAMERA','LIGHT'} or obj.get('part_id')=='展示台_不打印':
   dup=obj.copy()
   if obj.type=='CAMERA':dup.data=obj.data.copy();sc.camera=dup
   sc.collection.objects.link(dup)
 bpy.context.window.scene=sc
 return sc


opt=new_display_scene('05_光路检查_45度正面')
for obj in main.objects:
 if obj.type!='MESH' or not obj.get('assembly'):continue
 dup=obj.copy();opt.collection.objects.link(dup);dup.name='OPT_'+obj.get('part_id');dup['assembly']=False;dup['printable']=False
frontmat=mat('C01_采样_前窗可见',(.015,.52,.20))
roofmat=mat('C01_采样_顶窗可见',(.01,.27,.72))
blockmat=mat('C01_采样_遮挡',(.82,.22,.035))
grid=bpy.app.driver_namespace['C01_OPTICS_QA']['maps']['45_0']
verts=[];faces=[];indices=[]
for row,line in enumerate(grid):
 for col,status in enumerate(line):
  x=-70+(col+.5)*140/21;z=37+(row+.5)*170/25;dx=140/21*.47;dz=170/25*.47
  k=len(verts);verts.extend([(x-dx,-26.32,z-dz),(x+dx,-26.32,z-dz),(x+dx,-26.32,z+dz),(x-dx,-26.32,z+dz)]);faces.append((k,k+1,k+2,k+3))
  indices.append({'visible_front':0,'visible_roof':1,'blocked':2,'gap_without_glass':2}[status])
overlay=meshobj('几何可见性网格',verts,faces,frontmat,False);overlay['assembly']=False
overlay.data.materials.append(roofmat);overlay.data.materials.append(blockmat)
for p,i in zip(overlay.data.polygons,indices):p.material_index=i
def line3d(pid,points,radius,material):
 cu=bpy.data.curves.new(pid,'CURVE');cu.dimensions='3D';cu.bevel_depth=radius*MM;cu.bevel_resolution=3
 sp=cu.splines.new('POLY');sp.points.add(len(points)-1)
 for p,co in zip(sp.points,points):p.co=(*[v*MM for v in co],1)
 ob=bpy.data.objects.new(pid,cu);bpy.context.scene.collection.objects.link(ob);ob.data.materials.append(material);ob['assembly']=False;ob['printable']=False
 return ob
for x,z,ma in [(-35,90,frontmat),(25,195,roofmat)]:
 p=Vector((x,-26.3,z));sun=Vector((0,-1,1)).normalized();source=p+sun*160
 line3d('直线入射示意',[source,p],1.1,ma)
 bpy.ops.mesh.primitive_cone_add(vertices=20,radius1=.004,radius2=0,depth=.012,location=p*MM)
 ob=bpy.context.object;ob.rotation_euler=(-sun).to_track_quat('Z','Y').to_euler();ob.data.materials.append(ma);ob['assembly']=False;ob['printable']=False
opt.camera.location=(.28,-.66,.33);target=Vector((0,-.02,.16));opt.camera.rotation_euler=(target-opt.camera.location).to_track_quat('-Z','Y').to_euler();opt.camera.data.ortho_scale=.57
fontpath=Path('C:/Windows/Fonts/msyh.ttc')
font=bpy.data.fonts.load(str(fontpath)) if fontpath.exists() else None
def overlay_text(txt,x,y,size,material):
 cu=bpy.data.curves.new('caption','FONT');cu.body=txt;cu.size=size;cu.align_x='LEFT'
 if font:cu.font=font
 ob=bpy.data.objects.new('说明_'+txt,cu);opt.collection.objects.link(ob);cu.materials.append(material)
 R=opt.camera.rotation_euler.to_matrix();ob.location=opt.camera.location+R@Vector((x,y,-.5));ob.rotation_euler=opt.camera.rotation_euler
 ob['assembly']=False;ob['printable']=False
wm=mat('C01_图中文字',(.86,.92,.96))
overlay_text('45° 正面日照｜幾何光路檢查',-.26,.18,.014,wm)
overlay_text('綠：前窗可見   藍：頂窗可見   橙：遮擋',-.26,-.18,.011,wm)
overlay_text('僅檢查遮擋，不代表紫外線強度或淨化率',-.26,-.2,.010,wm)
snapshot(23,'光路采样与遮挡位置')
bpy.context.window.scene=main
