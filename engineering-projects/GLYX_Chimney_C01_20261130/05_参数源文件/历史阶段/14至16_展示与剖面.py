
main=bpy.context.scene
main.name='01_完整总装_可拆转子'
bpy.app.driver_namespace['C01_MAIN']=main.name
# Presentation transparency only; it is not an optical material measurement.
g=next(n for n in GLASS.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
g.inputs['Alpha'].default_value=.07;g.inputs['Roughness'].default_value=.10
GLASS.diffuse_color=(.55,.82,.9,.07)
main.eevee.taa_render_samples=128
main.render.resolution_x=1600;main.render.resolution_y=1200
# Clean full-assembly front view.
main.camera.data.ortho_scale=.50
snapshot(14,'完整总装前视')
# Rear view of the actually modeled removable rotor.
cam=main.camera;oldpos=cam.location.copy();oldrot=cam.rotation_euler.copy()
cam.location=(.44,.66,.37);target=Vector((0,.035,.15));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
snapshot(15,'后部接口与无电转子')
cam.location=oldpos;cam.rotation_euler=oldrot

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

section=new_display_scene('03_剖面_风道说明')
for obj in list(main.objects):
 if obj.type!='MESH' or not obj.get('assembly'):continue
 dup=obj.copy();dup.data=obj.data.copy();section.collection.objects.link(dup)
 dup.name='SECTION_'+obj.get('part_id');dup['assembly']=False;dup['printable']=False
 if max((dup.matrix_world@v.co).x for v in dup.data.vertices)>0:
  cut(dup,box('SECTION_CUT',(300,650,650),(150,0,180)))
flowmat=mat('C01_示意流线_非仿真',(.01,.66,.82))
def line3d(pid,points,radius,material):
 cu=bpy.data.curves.new(pid,'CURVE');cu.dimensions='3D';cu.bevel_depth=radius*MM;cu.bevel_resolution=3
 sp=cu.splines.new('POLY');sp.points.add(len(points)-1)
 for p,co in zip(sp.points,points):p.co=(*[v*MM for v in co],1)
 ob=bpy.data.objects.new(pid,cu);bpy.context.scene.collection.objects.link(ob);ob.data.materials.append(material)
 ob['printable']=False;ob['assembly']=False;return ob
pts=[(20,-56,-8),(20,-56,30),(20,-56,180),(20,-54,212),(20,-35,222),(20,-10,234),(20,40,246),(20,180,246)]
line3d('预期气流_不是CFD',pts,1.7,flowmat)
for idx in [2,4,7]:
 p=Vector(pts[idx]);prev=Vector(pts[idx-1]);direction=(p-prev).normalized()
 bpy.ops.mesh.primitive_cone_add(vertices=24,radius1=.0055,radius2=0,depth=.014,location=p*MM)
 ob=bpy.context.object;ob.rotation_euler=direction.to_track_quat('Z','Y').to_euler();ob.data.materials.append(flowmat);ob['assembly']=False;ob['printable']=False
section.camera.location=(.65,-.36,.35);target=Vector((0,.025,.15));section.camera.rotation_euler=(target-section.camera.location).to_track_quat('-Z','Y').to_euler();section.camera.data.ortho_scale=.51
section['diagram_note']='illustrative airflow through model; not CFD or measured airflow'
snapshot(16,'剖面展示底部进气至室外排风')
bpy.context.window.scene=main
