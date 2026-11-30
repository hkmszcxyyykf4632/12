
main=bpy.data.scenes[bpy.app.driver_namespace['C01_MAIN']];bpy.context.window.scene=main
bs=next(n for n in GLASS.node_tree.nodes if n.type=='BSDF_PRINCIPLED');bs.inputs['Alpha'].default_value=.07;bs.inputs['Roughness'].default_value=.1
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


# Native exploded assembly, each visible shape copied directly from manufacturing geometry.
explode=new_display_scene('04_分件爆炸总览')
N=Matrix(bpy.app.driver_namespace['C01_Mr']).to_3x3()@Vector((0,0,1))
for obj in main.objects:
 if obj.type!='MESH' or not obj.get('assembly'):continue
 dup=obj.copy();explode.collection.objects.link(dup);pid=obj.get('part_id');dup.name='EXP_'+pid;dup['assembly']=False;dup['printable']=False
 shift=Vector((0,0,0))
 if pid=='FRONT_SEAT':shift=Vector((0,-.075,0))
 elif pid=='GLASS_FRONT':shift=Vector((0,-.13,0))
 elif pid=='FRONT_RETAINER':shift=Vector((0,-.19,0))
 elif pid.startswith('KEY_FRONT'):shift=Vector((0,-.23,0))
 elif pid=='ROOF_SEAT':shift=N*.07
 elif pid=='GLASS_ROOF':shift=N*.11
 elif pid=='ROOF_RETAINER':shift=N*.15
 elif pid.startswith('KEY_ROOF'):shift=N*.19
 elif pid=='CORE':shift=Vector((0,0,.11))
 elif pid=='CATALYST_SHEET':shift=Vector((0,-.025,.11))
 elif pid=='PAPER_RETAINER':shift=Vector((0,-.055,.11))
 elif pid=='EXHAUST_CASSETTE':shift=Vector((0,.085,0))
 elif pid=='ROTOR':shift=Vector((0,.17,0))
 elif pid=='REAR_CAP':shift=Vector((0,.24,0))
 elif pid.startswith('KEY_REAR'):shift=Vector((0,.13,0))
 dup.location+=shift
explode.camera.location=(.70,-1.10,.63);target=Vector((0,.025,.225));explode.camera.rotation_euler=(target-explode.camera.location).to_track_quat('-Z','Y').to_euler();explode.camera.data.ortho_scale=.78
snapshot(21,'分件爆炸总览')
# No-rotor baseline is a genuinely unobstructed replacement connector.
baseline=new_display_scene('02_无转子通畅对照')
for obj in main.objects:
 if obj.type!='MESH' or not obj.get('assembly') or obj.get('part_id') in {'EXHAUST_CASSETTE','ROTOR','REAR_CAP'}:continue
 dup=obj.copy();baseline.collection.objects.link(dup);dup.name='BASE_'+obj.get('part_id');dup['assembly']=False;dup['printable']=False
plain=bpy.data.objects['C01_OPEN_ADAPTER'].copy();baseline.collection.objects.link(plain);plain.name='BASE_OPEN_ADAPTER';plain.hide_render=False;plain.hide_set(False);plain['assembly']=False;plain['printable']=False
baseline.camera.location=(.44,.66,.37);target=Vector((0,.035,.15));baseline.camera.rotation_euler=(target-baseline.camera.location).to_track_quat('-Z','Y').to_euler();baseline.camera.data.ortho_scale=.50
snapshot(22,'无转子通畅接口对照')
bpy.context.window.scene=main
