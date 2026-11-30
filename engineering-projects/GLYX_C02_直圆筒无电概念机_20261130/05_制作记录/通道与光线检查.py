import bpy

from pathlib import Path
OUT=Path(bpy.data.filepath).resolve().parent.parent
exec((OUT/'05_制作记录/运动检查工具.py').read_text('utf-8'))
def tree_for(objects):
 vv=[];ff=[]
 for o in objects:
  j=len(vv);vv += [o.matrix_world@v.co for v in o.data.vertices]
  ff += [[j+i for i in f.vertices] for f in o.data.polygons]
 return BVHTree.FromPolygons(vv,ff,all_triangles=False)
parts=[o for o in bpy.context.scene.objects if o.get('assembly')]
solid=tree_for(parts)
path=[(0,-105,12),(0,-85,12),(20,-45,20),(30,-25,40),(30,-25,210),(40,-40,248),(40,-40,310)]
cross=[];nearest=[]
for j,(a,b) in enumerate(zip(path,path[1:])):
 a,b=Vector(a)*.001,Vector(b)*.001;d=b-a
 h=solid.ray_cast(a,d.normalized(),d.length)
 if h[0] is not None:cross.append({'segment':j,'hit_mm':list(h[0]*1000)})
 N=max(1,math.ceil(d.length/.002))
 for i in range(N+1):
  p=a+d*(i/N);h=solid.find_nearest(p)
  nearest.append(h[3]*1000)
(OUT/'04_检查报告/05_通道几何连续性.json').write_text(json.dumps({'path_mm':path,'segment_crossings':cross,'min_distance_to_solid_mm':min(nearest),'sample_count':len(nearest),'scope':'只检验一条通路的几何连通及最近表面距离，不是CFD、有效通风面积或流量。'},ensure_ascii=False,indent=2),'utf-8')
opaque=tree_for([o for o in parts if o.get('printable')])
glass=tree_for([ob('GLASS_FRONT'),ob('GLASS_BACK')])
rays=[]
for alt in [15,30,45,60,75]:
 for az in [-30,0,30]:
  ae,aa=math.radians(alt),math.radians(az);d=Vector((math.sin(aa)*math.cos(ae),-math.cos(aa)*math.cos(ae),math.sin(ae)))
  counts={'through_glass_unblocked':0,'open_exit_unblocked':0,'blocked':0};mask=[]
  for iz in range(25):
   row=[]
   for ix in range(21):
    p=Vector(((-69.5+139*ix/20)*.001,.000999,(53.5+169*iz/24)*.001))
    hit=opaque.ray_cast(p,d,.6)
    if hit[0] is not None:label='blocked';row.append(0)
    elif glass.ray_cast(p,d,.6)[0] is not None:label='through_glass_unblocked';row.append(1)
    else:label='open_exit_unblocked';row.append(2)
    counts[label]+=1
   mask.append(row)
  rays.append({'solar_altitude_deg':alt,'azimuth_from_front_deg':az,'grid_points':525,**counts,'through_glass_fraction':counts['through_glass_unblocked']/525,'mask':mask})
(OUT/'04_检查报告/06_理想直射光线筛查.json').write_text(json.dumps({'method':'从固定薄片前表面向太阳方向发射几何射线，玻璃视为理想透光，不计算光谱或折射。','limitations':'出口无阻挡射线单独记录；接入室外风管后不能算作保证光路。未证明UV强度、照度均匀性和除甲醛效果。','results':rays},ensure_ascii=False,indent=2),'utf-8')
print('FLOW',cross,round(min(nearest),3),'mm')
print('LIGHT',[(r['solar_altitude_deg'],r['azimuth_from_front_deg'],round(r['through_glass_fraction'],3),r['open_exit_unblocked']) for r in rays])
