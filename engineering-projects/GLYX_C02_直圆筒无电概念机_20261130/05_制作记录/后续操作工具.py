import bpy

import bpy,bmesh,math,json
from pathlib import Path
from mathutils import Vector,Matrix
OUT=Path(bpy.data.filepath).resolve().parent.parent
bpy.app.driver_namespace['C02_OUT']=str(OUT)
Mf=Matrix.Translation((0,-.055,0))@Matrix.Rotation(math.pi/2,4,'X')
Mb=Matrix.Rotation(math.pi,4,'Z')@Mf;Mc=Matrix.Rotation(math.pi/2,4,'X')
for k,v in [('C02_Mf',Mf),('C02_Mb',Mb),('C02_Mc',Mc)]:bpy.app.driver_namespace[k]=[list(r) for r in v]
def active(o):
 bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
def box(name,size,centre):
 bpy.ops.mesh.primitive_cube_add(size=1,location=Vector(centre)*.001)
 o=bpy.context.object;o.name=name;o.dimensions=Vector(size)*.001;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);return o
def boolean(a,b,op):
 active(a);m=a.modifiers.new('实体_'+op,'BOOLEAN');m.solver='MANIFOLD';m.operation=op;m.object=b;bpy.ops.object.modifier_apply(modifier=m.name);bpy.data.objects.remove(b,do_unlink=True);return a
def cut(a,b):return boolean(a,b,'DIFFERENCE')
def snap(n,title):
 sc=bpy.context.scene;sc['stage']=n;sc.render.filepath=str(OUT/'03_步骤截图'/('%02d_'%n+title+'.png'));bpy.ops.render.render(write_still=True)
 bpy.data.libraries.write(str(OUT/'01_Blender/GLYX_C02_直圆筒.blend'),{s for s in bpy.data.scenes if s.name.startswith('C02_')},fake_user=True,compress=True)
 print('C02 STEP',n,title)
