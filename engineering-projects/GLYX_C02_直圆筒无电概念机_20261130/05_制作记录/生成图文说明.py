import bpy

from pathlib import Path
import json,html,math
OUT=Path(bpy.data.filepath).resolve().parent.parent
def read(n):return json.loads((OUT/n).read_text('utf-8'))
bom=read('零件清单.json');stat=read('04_检查报告/01_静态装配检查.json')
motion=[]
for p in sorted((OUT/'04_检查报告').glob('04*.json')):motion+=json.loads(p.read_text('utf-8'))
stls=read('04_检查报告/07_STL实际回读.json');wall=read('04_检查报告/08_局部毫米坐标壁厚复核.json')
light=read('04_检查报告/06_理想直射光线筛查.json')
qa={'version':'C02 最终直圆筒','envelope_mm':[200,200,298],'static_possible_pairs':stat['possible_pairs'],'static_intersection_tests':len(stat['tested_pairs']),'static_collisions_over_0_1_mm3':stat['collision_flags'],'motion_cases':len(motion),'motion_poses':sum(x['poses'] for x in motion),'motion_pair_checks':sum(x['pair_checks'] for x in motion),'motion_failures':[f for x in motion for f in x['failures']],'stl_files':len(stls),'stl_all_closed':all(x['non_two_face_edges']==0 and x['degenerate']==0 and x['signed_volume_mm3']>0 for x in stls),'wall_scope':'结构名义截面按至少3mm设计；主体圆壁4mm。局部毫米坐标筛查中除主壳开口棱边26条短射线外，其余打印件未出现2.95mm以下筛查项；开口边缘已按位置/相邻面复核，仍需切片核查，不能等同全模型逐点壁厚认证。','flow_scope':'已检查一条几何连通路线，未进行CFD。','not_validated':['实物打印尺寸和强度','水密或气密','材料耐温和UV老化','实际风量及倒灌','转子自行起转','实际UV照度与光谱','甲醛去除率','窗管安装和室内补风路径'],'light_result':'不能保证高太阳高度角时均匀照射。'}
(OUT/'04_检查报告/00_最终结论.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2),'utf-8')
params={'unit':'mm','outer_diameter':200,'assembly_height':298,'body_height':286,'body_radial_wall':4,'nominal_min_printed_section':3,'top_free_bore_diameter':156,'inlet_slots':{'count':48,'width':8,'height':16,'bottom_z':4},'glass':[150,170,3],'glass_qty':2,'glass_front_y':-57.5,'glass_back_y':57.5,'glass_centre_z':138,'window_retainer':[154,204,4],'retainer_recess':[160,206,8],'photocatalyst_sheet_nominal':[140,170,.3],'photocatalyst_clear_aperture':[134,162],'sheet_side_capture_min':2,'nominal_pin_shaft_diameter':6,'nominal_pin_bore_diameter':8,'rotor_shaft_diameter':8,'rotor_bore_diameter':10,'rotor_blade_thickness':3.2,'rotor_housing_OD':152.24,'nominal_fit_per_side':1,'exceptions':'接触承托面不留空隙；压框横向退让3mm，由D6/D8锁键定位；转子筒与顶环径向约1.88mm。不能把1mm装配间隙称为打印机精度。'}
(OUT/'设计尺寸.json').write_text(json.dumps(params,ensure_ascii=False,indent=2),'utf-8')
def img(fn,caption):
 return '<figure><img src="03_步骤截图/'+html.escape(fn)+'"><figcaption>'+caption+'</figcaption></figure>'
hero=img('18_薄片边缘保留至少两毫米防脱覆盖.png','图1 · 最终C02总装。直圆筒 Ø200 × 298 mm；图片来自实际Blender网格。')
section=img('19_交付剖视_已加宽薄片防脱边.png','图2 · 剖视：删去部分外壳与前侧玻璃以看清内部。蓝线是一条几何通路，不是流场。')
exploded=img('20_交付分件图.png','图3 · 实际分件展开图；展开位置用于识别零件，不表示真实拆装运动。')
baseline=img('21_交付直通无转子对照.png','图4 · 取出三件转子组件后的直通对照。两种状态都不用电。')
rows=''
for r in bom['parts']:
 rows+='<tr><td>'+r['id']+'</td><td>'+r['name_zh']+'</td><td>'+str(r['quantity'])+'</td><td>'+' × '.join(f'{x:.2f}' for x in r['print_bounds_mm'])+'</td><td>'+r['support']+'</td></tr>'
gallery=''.join(img(p.name,p.stem.replace('_',' · ')) for p in sorted((OUT/'03_步骤截图').glob('*.png')))
plots=''
for alt in [15,45,75]:
 r=next(x for x in light['results'] if x['solar_altitude_deg']==alt and x['azimuth_from_front_deg']==0)
 svg='<svg viewBox="0 0 230 280" xmlns="http://www.w3.org/2000/svg">'
 for iz,row in enumerate(r['mask']):
  for ix,v in enumerate(row):
   svg+=f'<rect x="{10+ix*10}" y="{10+(24-iz)*10}" width="9" height="9" fill="{["#dce2e7","#157f7b","#d69a37"][v]}"/>'
 svg+='</svg>'
 plots+=f'<div>{svg}<strong>太阳高度 {alt}°</strong><p>经玻璃且无遮挡点：{r["through_glass_fraction"]*100:.1f}%</p></div>'
dp=''.join(f'<tr><td>{t} K</td><td>{1.18*9.81*.284*t/298.15:.3f} Pa</td></tr>' for t in [0,5,10,20])
css="""
*{box-sizing:border-box}body{margin:0;background:#e9eef0;color:#193137;font-family:"Microsoft YaHei","Noto Sans CJK SC",sans-serif;line-height:1.85}
main{max-width:1120px;margin:auto;background:white;padding:46px 64px}h1{font-size:42px;line-height:1.25;margin:12px 0 20px}h2{font-size:27px;color:#126c68;margin:42px 0 15px;border-top:1px solid #d7e1e3;padding-top:24px}h3{font-size:20px}p{margin:10px 0}a{color:#126c68}small,.muted,figcaption{color:#5c7278}.tag{font-size:14px;letter-spacing:2px;color:#126c68}
.banner{padding:18px 24px;background:#eaf5f2;border-left:5px solid #148b7a;margin:20px 0}.caution{background:#fff4df;border-color:#c48b2b}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:26px;align-items:start}figure{margin:18px 0}figure img{display:block;width:100%;border-radius:12px}figcaption{font-size:13px;line-height:1.6;margin-top:8px}.hero{max-width:620px;margin:auto}
table{width:100%;border-collapse:collapse;font-size:13px;margin:18px 0}th,td{border:1px solid #d9e4e7;padding:9px;text-align:left;vertical-align:top}th{background:#e8f3f1}code{font-family:Consolas,monospace}
.gallery{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}.gallery figure{margin:4px 0 12px}.plots{display:grid;grid-template-columns:repeat(3,1fr);gap:26px;text-align:center}.plots svg{width:100%;max-height:280px}
li{margin:10px 0}.small{font-size:13px}@media(max-width:800px){main{padding:28px 22px}h1{font-size:32px}.cols,.gallery{grid-template-columns:1fr}.plots{gap:8px}table{font-size:11px;display:block;overflow:auto}}
@media print{body{background:white}main{padding:0;max-width:none}h2{break-before:page}figure,table,.banner{break-inside:avoid}.gallery{grid-template-columns:repeat(2,1fr)}a{color:inherit}}
"""
body=f"""
<div class="tag">光里有息 · C02 · BLENDER MCP 实际建模记录 · 2026.11.30</div>
<h1>直圆筒无电烟囱概念机<br>结构、打印与装配说明</h1>
<p>主机外形为<strong>直径200 mm、高298 mm的直圆筒</strong>。底部环形开槽进气，顶部同轴圆口出气。两片现有规格玻璃嵌入圆筒侧壁，内部设置固定光触媒薄片与可拆被动观察转子。</p>
<div class="banner">本版按“完全圆筒、直筒烟囱”重新制作；作为C02替代此前C01外形方案。主机满足300 × 300 × 300 mm包络。外接窗管、窗板、室内补风路径不在该主机包络内，也尚未形成安装实物验证。</div>
<div class="hero">{hero}</div>
<h2>01 · 文件从哪里打开</h2>
<table><tr><th>文件</th><th>作用</th></tr>
<tr><td><a href="01_Blender/GLYX_C02_直圆筒.blend">GLYX_C02_直圆筒.blend</a></td><td>在Blender中打开。场景有总装、剖视、分件展开、无转子对照四种；后面三种用于展示。</td></tr>
<tr><td>02_STL / 分件</td><td>11种零件，文件名写明所需数量；切片导入单位选毫米。完整观察转子装配共19件打印件。</td></tr>
<tr><td>02_STL / 小件拼盘_二选一</td><td>十枚真实锁键已排在同一盘。打印拼盘后，不再重复打印四枚玻璃键、两枚内芯键和四枚顶环键。</td></tr>
<tr><td><a href="零件清单.csv">零件清单.csv</a> / <a href="设计尺寸.json">设计尺寸.json</a></td><td>数量、摆放尺寸与主要设计参数。尺寸是模型公称值，不等于打印精度。</td></tr>
<tr><td>03_步骤截图 / 04_检查报告 / 05_制作记录</td><td>21张真实阶段渲染、检查原始数据、最终几何快照及检查/导出脚本。没有添加试配样件。</td></tr></table>
<p class="small">STL是打印用网格，不是参数化CAD实体。Blender文件保留逐件对象；最终装配几何.json.gz记录最终顶点与面，可用于重建几何，不冒充完整的逐操作建模历史。</p>
<h2>02 · 圆筒结构与作用</h2>
<div class="cols">{section}<div>
<h3>从下到上的连续通路</h3>
<ol><li><strong>底部进气：</strong>48个8 × 16 mm开槽，底边距底面4 mm。</li>
<li><strong>竖直主腔：</strong>内壁导轨与筒壁连成实体，承托光触媒内芯；空气可以从薄片两侧向上经过。</li>
<li><strong>固定薄片：</strong>采用140 × 170 × 0.3 mm名义薄片；前后硬框限位，不加软垫，不涂胶粘住有效面。</li>
<li><strong>上端观察模块：</strong>气流经过可拆转子，再进入上方同轴出口。它没有电机，也不会主动加速气流。</li>
<li><strong>外接窗管：</strong>需要与室外连通并有房间补风。顶部外径200 mm、检修顶环通孔156 mm；外接管尺寸与接口固定方式仍须按现场确定。</li></ol>
<p>两块玻璃的规格为150 × 170 × 3 mm，中心高度138 mm，分别在前后两侧。侧窗是向内收的平面，不把主体变成方壳。</p>
</div></div>
<h2>03 · 尺寸、间隙与硬材料限位</h2>
<table><tr><th>位置</th><th>本版设计</th><th>解释</th></tr>
<tr><td>主体筒壁</td><td>名义径向4 mm</td><td>结构截面按至少3 mm设计；开口棱边需结合切片复核。</td></tr>
<tr><td>玻璃压框</td><td>154 × 204 × 4 mm；凹位160 × 206 mm</td><td>上下各1 mm，横向各3 mm退让；D6键配D8孔定位，不谎称所有面都恰好1 mm。</td></tr>
<tr><td>薄片内芯与压框</td><td>内芯厚6 mm，后承托3.7 mm；压框厚4 mm；透光口134 × 162 mm</td><td>薄片在槽内允许移动后，侧边仍至少保留2 mm防脱覆盖。它是松配限位，不是无间隙压紧密封。</td></tr>
<tr><td>三类旋锁键</td><td>杆D6 / 孔D8，总直径余量2 mm</td><td>单侧公称1 mm；旋转90°后退出。薄凸耳厚3 mm。</td></tr>
<tr><td>转子</td><td>叶片厚3.2 mm；轴D8 / 孔D10</td><td>径向每侧1 mm；转子上下轴向各约1 mm，不代表可以自行起转。</td></tr>
<tr><td>转子筒与顶环</td><td>筒外径152.24 / 顶环孔径156 mm</td><td>径向约1.88 mm，为可抽取间隙；由支承台和上环限位。</td></tr>
<tr><td>密封</td><td>硬件搭接、没有软垫</td><td>硬塑料、玻璃和装配间隙不能保证气密；本版没有宣称整机只在进出口漏气。</td></tr></table>
<div class="banner caution">1 mm是设计装配间隙，不是机器误差允许值。锁键、玻璃和薄片都是可拆结构，实物可能存在晃动、摩擦与漏气，必须在清理支撑后试装。</div>
<h2>04 · 打印清单</h2>
<p>无转子对照不装最后三种转子零件，共16件打印件；带观察转子共19件。两者均为无电状态。两片玻璃与光触媒薄片不计入打印件。</p>
<table><tr><th>编号</th><th>名称</th><th>数量</th><th>STL摆放包围尺寸 / mm</th><th>打印提示</th></tr>{rows}</table>
<p>最大的主壳为200 × 200 × 286 mm，使用你确认可打印300 mm级外壳的设备。玻璃压框和内芯有204 mm长边，不能称为“全部放进200 mm立方体”；它们适合原先250 mm级平台。十键拼盘约112 × 114.6 mm。</p>
<div class="banner caution"><strong>需要支撑的位置已明确：</strong>一体筒身的矩形窗洞上缘跨度约140 mm，必须在切片中设置可拆支撑；转子座辐条、转子叶片和局部台阶也需检查支撑。结构已经接入壁面，不代表FDM能从空气中直接起印。本包没有附未核实的G-code，也不保证任意打印机都能免支撑一次成功。</div>
<p>材料仅采用硬材料。黑色材料的准确牌号尚未确定，不能把PLA、PC等名称混用。日照窗边使用前，应向打印方确认所用牌号的耐温、抗紫外与层间性能；本次数字检查没有验证材料耐热，更没有将PLA默认批准为窗边长期工作材料。</p>
<h2>05 · 按这个顺序装配</h2>
{exploded}
<ol>
<li><strong>清理主壳。</strong>拆掉窗洞、台阶内的打印支撑，清理48个底槽、两侧导轨、锁键孔和顶端承托台。不要把永久导轨误当支撑剪掉。</li>
<li><strong>先装两片玻璃。</strong>顶环和内芯暂不装。玻璃从上口进入腔内，前玻璃先置于Y≈−20 mm，再向前移入玻璃座；后侧对称。玻璃尺寸为150 × 170 × 3 mm，避免用打印毛刺直接顶压玻璃边缘。</li>
<li><strong>装玻璃硬压框。</strong>压框同样从上口进入，移向玻璃座。每侧使用两枚长键，从筒外穿入对齐的槽，转90°锁住。玻璃是硬限位夹持，不能宣称缓冲或气密。</li>
<li><strong>组装光触媒内芯。</strong>将已固定涂层的薄片放入内芯槽，合上薄片硬框，以两枚短键旋锁。不要把纳米二氧化钛散粉直接放进通风腔。名义薄片厚0.3 mm，实物厚度和涂层牢度仍需核对。</li>
<li><strong>滑入内芯。</strong>从上口沿两条连续导轨下滑至止挡。有效薄片保持竖直，光线从侧窗进入；不要将薄片横放堵住整个烟道。</li>
<li><strong>选择观察转子。</strong>先把转子放到D8轴上，再装转子上盖并旋转30°锁入。把整个组件放在主壳上端承托台。若做低阻力对照，则整组省略。</li>
<li><strong>安装顶环。</strong>对齐四个承托凸台，放下圆形检修环；用四枚顶环键转90°锁合。顶环上的限位边防止转子组件上抬。</li>
<li><strong>检查后再接窗管。</strong>手动确认转子无卡滞、键不会自行掉出、玻璃无裂损。室外专用管、窗口固定与补风路径需另作现场安装设计，不能直接将这个主机模型视为完整通风系统。</li>
</ol>
<p><strong>拆卸顺序：</strong>四枚顶环键 → 顶环 → 转子整组 → 光触媒内芯 → 相应侧的两枚长键 → 压框向腔内移33 mm再上提 → 玻璃向腔内移37.5 mm再上提。空间路径已做离散碰撞检查，实际操作仍需保留手部拿取空间。</p>
<h2>06 · 无电驱动与观察转子的真实作用</h2>
<div class="cols">{baseline}<div>
<p>原动力来自空气密度差与安装系统中的压力差。若筒内空气确实比外部参考空气暖，且有足够的高度差和补风通道，就可能形成向上的浮力通风。黑色外壳只改变吸收条件，不能保证阴天或隔着窗玻璃时出现足够温升。</p>
<p>以本机下进气中心至顶口的约0.284 m高度，采用简化估算：Δp ≈ ρgHΔT/T。取ρ=1.18 kg/m³、T=298.15 K，下表只是<strong>假设温差</strong>，不是测量值，也未扣除风道阻力。</p>
<table><tr><th>假设温差</th><th>浮力压差数量级</th></tr>{dp}</table>
<p>压力差很小。无电转子会取走气流能量、增加阻力；硬塑料轴承的摩擦与竖轴止推摩擦可能阻止起转。因此它被设计为可拆观察模块。现有资料不能证明装上转子后风量更大。</p>
<p>当室内更冷、室外更热或室外风压不利时，可能无流动或倒灌。本版没有自动止回阀，也没有将风向恒定作为结论。</p>
</div></div>
<h2>07 · 光路检查：目前做到了什么</h2>
<p>太阳直射从侧面玻璃进入，照到固定薄片前表面。纳米二氧化钛的实际响应取决于材料、到达表面的光谱与强度。透光玻璃并不自动代表足够的紫外线；双侧玻璃也不等于薄片两面都具有有效涂层。</p>
<div class="plots">{plots}</div>
<p class="small">每幅图为21 × 25个薄片位置的理想几何射线筛查。绿色：能经玻璃向外连通；灰色：被硬件遮挡；黄色：通向上出口，实际接入风管后不能计作保证入光。玻璃视为理想透明，未计算光谱透射、折射、散射或光强。</p>
<div class="banner caution"><strong>不能声称均匀照射。</strong>在正对前窗条件下，太阳高度15°时约69.5%的采样点具有无遮挡玻璃路径，45°降至35.2%，75°为0%。这不是净化率，也不是UV利用率。没有新增反射镜或主动光源，本版保留该限制，不画出不存在的均匀光路。</div>
<p>本概念机尚无实测甲醛浓度、风量或温度数据；不能声称高效除醛、已通过净化测试或可替代正规室内污染治理。研究可同时比较薄片有/无涂层、转子装/不装、日照/遮光条件。</p>
<h2>08 · 数字检查结果与边界</h2>
<table><tr><th>项目</th><th>本次结果</th></tr>
<tr><td>主机包络</td><td>Ø200 × 298 mm；浮点数误差按0.001 mm取整。</td></tr>
<tr><td>网格</td><td>22个装配对象，19个打印对象；各零件单一连通、闭合、正体积。</td></tr>
<tr><td>静态碰撞</td><td>231个可能部件对，经包围盒筛选后检查48对；未发现大于0.1 mm³的实体穿插。</td></tr>
<tr><td>运动及拆装</td><td>20组测试、1,006个采样位置、1,424次部件配合；未发现超阈值穿插。含转子旋转及游隙偏移、十键解锁、顶环/内芯/玻璃拆出。</td></tr>
<tr><td>厚度筛查</td><td>18个非主壳打印实例在局部毫米坐标射线筛查中未出现2.95 mm以下记录。主壳有26个开口棱边短射线，已保留原始记录与相邻面复核；不把它们当作全模型最小壁厚认证。</td></tr>
<tr><td>STL回读</td><td>12文件：11种单件加1拼盘；零开放边、零非双面边、零退化三角形、体积为正。</td></tr>
<tr><td>风道</td><td>一条底部至顶部的路线几何连通，采样最近实体约4 mm；不等于净通风面积、风速或CFD结果。</td></tr></table>
<p>0.1 mm³是碰撞判断的数值阈值，不是装配余量。运动检查为离散采样，不是连续运动证明。射线筛查、封闭网格和漂亮渲染都不能代替实物打印与受力试验。</p>
<h2>09 · 试制后应记录的结果</h2>
<ol><li>确认实际材料牌号、打印方向、支撑清理和玻璃座/旋锁孔尺寸；检查玻璃是否松脱或被硬点顶压。</li>
<li>先测试不装转子时的流向，再比较装转子时的流向、风量与起转情况。</li>
<li>同步记录室内、筒内、室外温度以及日照条件；不要把估算温差写成测得温升。</li>
<li>在真实窗玻璃和本机玻璃之后测量薄片面的光谱/UV与不同位置照度。</li>
<li>除醛研究需空白对照、可靠浓度测量及副产物评价；当前没有这一结果。</li></ol>
<p class="small">原理资料：<a href="https://basc.pnnl.gov/resource-guides/passive-and-low-energy-cooling">PNNL / DOE：Passive and Low-Energy Cooling</a>讨论被动通风；<a href="https://www.epa.gov/sites/default/files/2018-07/documents/residential_air_cleaners_-_a_technical_summary_3rd_edition.pdf">美国EPA：Residential Air Cleaners 技术综述</a>说明空气净化技术及光催化评价的限制。上述来源不构成本作品的测试认证。</p>
<h2>10 · 每一步真实建模截图</h2>
<p>图片按保存顺序排列。前面的阶段保留了修改过程；最终交付几何以第18—21步及Blender总装场景为准。</p>
<div class="gallery">{gallery}</div>
<p class="muted">C02交付记录 · 2026年11月30日 · 所有模型图来自本轮Blender MCP实际场景。</p>
"""
doc='<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>光里有息 C02 直圆筒装配与检查</title><style>'+css+'</style><main>'+body+'</main></html>'
(OUT/'打开我_图文装配与检查.html').write_text(doc,'utf-8')
(OUT/'README.md').write_text("""# 光里有息 C02 · 直圆筒无电概念机
日期：2026-11-30。当前方案是直圆筒 Ø200 × 298 mm。
用浏览器打开“打开我_图文装配与检查.html”；用 Blender 打开“01_Blender/GLYX_C02_直圆筒.blend”。
STL单位为毫米，清单数量见“零件清单.csv”。完整19件；不装观察转子16件。锁键拼盘与单独锁键二选一，勿重复打印。

这是数字设计与试制文件，不是已证明净化效果的成品。模型碰撞与STL闭合已检查；窗洞上缘等处需要切片支撑。主壳厚度短射线原始记录已保留，不宣称全点测厚认证。窗边专用管、窗板和补风安装尚未定型。转子能否自行起转、气密性、真实UV均匀性、耐温与除醛能力均未实测。本版不能保证高太阳角度下均匀入光。

制作记录包含最终几何快照和后续修订/检查脚本。原C01方壳方案已被本圆筒方案替代。
""",'utf-8')
from html.parser import HTMLParser
class Check(HTMLParser):
 def __init__(self):super().__init__();self.missing=[];self.images=0
 def handle_starttag(self,tag,attrs):
  d=dict(attrs);p=d.get('src') if tag=='img' else d.get('href') if tag=='a' else None
  if tag=='img':self.images+=1
  if p and not p.startswith(('http','#','data:')) and not (OUT/p).exists():self.missing.append(p)
c=Check();c.feed(doc)
(OUT/'04_检查报告/09_图文文件链接检查.json').write_text(json.dumps({'images':c.images,'missing_local_assets':c.missing},ensure_ascii=False,indent=2),'utf-8')
print('REPORT',len(doc),'characters',c.images,'images; missing',c.missing)
