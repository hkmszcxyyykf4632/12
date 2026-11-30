import bpy

from pathlib import Path
OUT=Path(bpy.data.filepath).resolve().parent.parent
import bpy,math,json,struct,csv,hashlib
from mathutils import Matrix,Vector
func=(OUT/'05_制作记录/STL导出工具.py').read_text('utf-8')
exec(func)
I=Matrix.Identity(4);RX=Matrix.Rotation(-math.pi/2,4,'X');RXUP=Matrix.Rotation(math.pi/2,4,'X')
spec=[
 ('BODY','一体圆筒主壳',1,I,'基础','直立；窗洞上缘需支撑，禁止跨140mm裸桥接'),
 ('WINDOW_FRONT','玻璃压框',2,RX,'基础','平放，贴床面保持平整'),
 ('WINDOW_KEY_FRONT_1','玻璃长旋锁键',4,I,'基础','横放；检查圆杆与把手下方支撑'),
 ('CORE','光触媒承载内芯',1,RX,'基础','平放，薄片槽朝上'),
 ('SHEET_FRAME','薄片硬压框',1,RX,'基础','平放'),
 ('CORE_KEY_1','内芯短旋锁键',2,I,'基础','横放；检查圆杆下方支撑'),
 ('TOP_RING','圆形检修顶环',1,I,'基础','轴线竖直；内外台阶下方检查支撑'),
 ('TOP_KEY_1','顶环旋锁键',4,RXUP,'基础','横放；检查支撑'),
 ('ROTOR_HOUSING','转子轴座及外环',1,I,'可拆观察模块','轴线竖直；三辐臂及轴座下方需要支撑'),
 ('ROTOR','被动观察转子',1,I,'可拆观察模块','轴线竖直；叶片下方需要支撑'),
 ('ROTOR_CAP','转子旋锁上盖',1,I,'可拆观察模块','建议在切片中翻面复核支撑')]
root=OUT/'02_STL';(root/'分件').mkdir(exist_ok=True);(root/'小件拼盘_二选一').mkdir(exist_ok=True)
manifest=[];arrays={}
for i,(pid,cn,qty,R,variant,support) in enumerate(spec,1):
 o=bpy.data.objects['C02_'+pid]
 # put keys in their own local frame then lay the axis horizontally
 if 'KEY' in pid:R=Matrix.Rotation(math.pi/2,4,'X')@o.matrix_world.inverted()
 v,t=stl_arrays(o,R);arrays[pid]=(v,t);p=root/'分件'/f'{i:02d}_{pid}_{cn}_需{qty}件.stl';write_stl(p,v,t)
 dims=[max(a[k] for a in v) for k in range(3)]
 manifest.append({'id':pid,'name_zh':cn,'quantity':qty,'variant':variant,'print_bounds_mm':dims,'file':p.relative_to(OUT).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'support':support})
 o['中文名称']=cn
vAll=[];fAll=[]
ids=['WINDOW_KEY_FRONT_1']*4+['CORE_KEY_1']*2+['TOP_KEY_1']*4
for i,pid in enumerate(ids):
 v,t=arrays[pid];offset=Vector(((i%5)*24,(i//5)*62,0));k=len(vAll)
 vAll.extend([a+offset for a in v]);fAll.extend([tuple(k+j for j in f) for f in t])
plate=root/'小件拼盘_二选一/12_十枚锁键拼盘_4长2短4顶锁.stl';write_stl(plate,vAll,fAll)
bom={'version':'C02 圆筒','units':'mm','main_envelope_mm':[200,200,298],'printed_piece_count_with_rotor':19,'printed_piece_count_without_rotor':16,'unique_stl_part_types':11,'additional_key_plate':1,'plate_replaces_individual_keys_not_extra':True,'parts':manifest,'nonprinted':[{'name':'已有玻璃','quantity':2,'nominal_mm':[150,170,3]},{'name':'固定涂层光触媒薄片','quantity':1,'nominal_mm':[140,170,.3],'note':'实物厚度、固定牢度、UV响应需核对'}],'duct':'顶端同轴出口；外接窗管及房间补风通道不包含在本次主机模型，不能视为安装完成。','materials':'仅硬材料；黑色材料牌号未确定。窗边耐温、紫外老化与玻璃装配需要实物验证。'}
(OUT/'零件清单.json').write_text(json.dumps(bom,ensure_ascii=False,indent=2),'utf-8')
with (OUT/'零件清单.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['零件编号','名称','数量','模块','打印尺寸mm','支撑说明','文件'])
 for r in manifest:w.writerow([r['id'],r['name_zh'],r['quantity'],r['variant'],' × '.join(f'{d:.2f}' for d in r['print_bounds_mm']),r['support'],r['file']])
print([(r['name_zh'],r['quantity'],[round(x,2) for x in r['print_bounds_mm']]) for r in manifest])
