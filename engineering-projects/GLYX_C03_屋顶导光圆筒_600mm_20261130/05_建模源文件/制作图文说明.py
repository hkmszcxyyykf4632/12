from pathlib import Path
import json, html, csv, sys
from xml.sax.saxutils import escape
sys.stdout.reconfigure(encoding='utf-8')
ROOT=Path(__file__).resolve().parent.parent
D=ROOT/'04_检查与说明'
parts=json.loads((D/'10_STL回读与打印清单.json').read_text('utf-8'))
solid=json.loads((D/'06_最终实体检查.json').read_text('utf-8'))
keytest=json.loads((D/'03_十一枚锁键运动检查.json').read_text('utf-8'))
motion=json.loads((D/'04_主要拆装路径检查.json').read_text('utf-8'))
wall=json.loads((D/'07_最终壁厚筛查.json').read_text('utf-8'))
opt=json.loads((D/'09_近轴与斜照光路筛查.json').read_text('utf-8'))
P=[]
def page(title,kicker='C03 / 设计与试制说明'):
 p={'title':title,'kicker':kicker,'blocks':[]};P.append(p);return p['blocks']
def para(b,t):b.append({'type':'p','text':t})
def image(b,p,caption,h=300):b.append({'type':'image','file':'03_步骤截图/'+p,'caption':caption,'max_h':h})
def table(b,headers,rows,widths=None):b.append({'type':'table','headers':headers,'rows':rows,'widths':widths})
b=page('光里有息 · 屋顶导光圆筒','C03 / 600 mm / 无电概念原型 / 2026.11.30')
para(b,'按“平混凝土屋顶、约600毫米总高”的最新要求建立。直筒主体、弧面玻璃罩、中央玻璃柱、两侧排气口和穿顶定位法兰均已在真实Blender模型中制作。')
image(b,'15_最终总装_分组可查看.png','真实模型总装；材质与透明度仅用于观察结构。',370)
table(b,['主体外径','最大包络','打印件','外部用电'],[['200 mm','280 × 280 × 600 mm','11种 / 22件','无']],[1,1.6,1.3,.8])
para(b,'状态：结构与试制评审版。不是建筑施工图，也不是已经验证净化能力的产品。未开展风量、紫外辐照度、甲醛降解、强度或屋顶防水实测。')
b=page('01 / 结构为什么这样安排')
image(b,'10_进气上升与两侧向下排气_方向示意.png','前半外壳和前片移开；蓝线为方向示意，不是计算流体力学结果。',335)
table(b,['位置','设计内容与作用'],[
 ['下端开口','室内空气入口，向上通入主筒；建筑必须另有补风路径。'],
 ['中央区域','Ø40玻璃柱居中，四片光触媒竖直围绕；空气沿片材之间通过。'],
 ['上部两侧','左右对称开口外加一体式向下排气罩；罩顶与两侧均连在筒壁上。'],
 ['顶端','弧面玻璃罩覆盖上口；它是透光罩，不自动等同于聚光透镜。'],
 ['中部凸缘','Ø280定位法兰放在屋顶上表面，下方保留300毫米插入段。']],[1,4])
para(b,'本版采用无旋转件的直通气道。被气流带动的叶轮会消耗压差，不能额外产生动力；此前的被动转子想法未保留在这次中央玻璃柱版本中。')
b=page('02 / 外形与穿顶位置')
image(b,'12_更新后的平混凝土屋顶安装示意.png','剖开的屋顶厚度120毫米、孔径212毫米均只供展示，禁止据图钻孔。',310)
table(b,['项目','本版名义尺寸 / 状态'],[
 ['总高度','600 mm：下端z=0，玻璃罩顶z=600。'],['屋顶参考面','z=300；屋顶以上300 mm，以下插入长度300 mm。'],
 ['主体与凸缘','主体Ø200；接头局部Ø208；侧罩最大横宽250；法兰Ø280。'],
 ['法兰','底面z=300，外缘厚8 mm；上表面向筒根抬高。'],
 ['穿顶条件','用户确认是平混凝土屋顶；实际厚度、配筋、防水层和固定条件未知。']],[1.2,3.8])
para(b,'法兰有4个18 × 10毫米布局槽，不能据此选择锚栓或确定埋深。下接头位于z≈172；实际混凝土厚度若不同，接头可能被埋在孔内，必须重新核对检修空间。当前模型没有完成屋顶固定设计。')
b=page('03 / 要打印哪些零件')
rows=[]
for i,p in enumerate(parts['parts'],1):
 dims=' × '.join(f'{x:.1f}'.rstrip('0').rstrip('.') for x in p['print_oriented_size_mm'])
 rows.append([f'{i:02d}',p['name'],str(p['qty']),p['material_candidate'],dims])
table(b,['号','零件名称','件数','候选材质','摆放后尺寸 / mm'],rows,[.45,2, .45,.65,1.85])
para(b,'以上为11种、22件。STL文件名已写明数量。另有“11枚锁键同盘”文件：它替代8枚短锁键、2枚筒体防转键、1枚顶罩防转键，不要重复加印。')
image(b,'13_十一枚锁键同盘_硬材料原型件.png','实际STL几何的组盘预览；平台仅示意200 × 200 mm。',220)
para(b,'ASA、PA12是硬质原型候选用料；请让打印方确认具体牌号、工艺和室外老化数据。模型中的黑色不是已确定的材料牌号，PA12也不代表所有普通FDM设备都可直接打印。')
b=page('04 / 不打印的部件与玻璃规格')
table(b,['部件','设计提案尺寸','说明'],[
 ['弧面玻璃罩 ×1','底部外径200；高度50；外球面半径125；名义厚4 mm','内外同心球面壳；边缘加工、强化方式和安全保持需玻璃厂家确认。'],
 ['玻璃导光柱 ×1','实心Ø40 × 330 mm','上端面需具备光学透光质量；不是3D打印透明树脂替代品。'],
 ['试验出光区 ×3','距柱底40–85、95–140、150–195 mm','拟采用侧面粗化或其他可控出光加工；目前没有加工粗糙度和散射数据。'],
 ['光触媒薄片 ×4','每片35 × 170 mm；厚0.3 mm占位','纳米TiO₂固定在可靠载体上的方案；材料厚度、附着性及透光性待实样确认。']],[1.05,1.6,2.35])
para(b,'这些是新增弧面罩与玻璃柱的概念几何，不是已核实的淘宝现货型号或可直接下单的加工图。不要按旧版平板玻璃规格采购本版玻璃。')
para(b,'薄片由硬质压框包边限位，未加胶水或软垫。2.3毫米深的容纳区放置0.3毫米片材，前后各保留约1毫米；这属于宽松限位，不会产生可靠的夹紧密封力。薄片若易弯曲、破损或掉粉，需要先改用经验证的载体。')
para(b,'本版没有H13滤芯，气流也不被强制穿过薄片。它不能据此宣称颗粒物过滤等级，TiO₂光催化能力与空气在表面的实际接触和光谱条件有关。')
image(b,'11_分解总装_玻璃件不打印.png','玻璃柱及玻璃罩单独显示；图中分离距离仅为说明。',235)
b=page('05 / 桌面原型的装配顺序')
image(b,'11_分解总装_玻璃件不打印.png','先在桌面上完成装配验证；本页不是屋顶安装步骤。',280)
table(b,['步骤','操作'],[
 ['1','清除支撑和毛边，按文件数量清点；勿强压有明显翘曲的玻璃座。'],
 ['2','中筒插入下筒；从上往下看，中筒逆时针转约30°进入锁道，再插入下接头防转键并旋转90°。'],
 ['3','把下托座从中筒顶端放入，让它落在z=204的支承面。'],
 ['4','四片材料分别放入载架，盖上4块压框；每块装2枚短锁键，转90°限位。把载架总成从中筒顶部放入。'],
 ['5','装上上筒，逆时针转约30°锁住，再装上接头防转键。'],
 ['6','从顶部缓慢放入玻璃柱至下托座，再装上导向架。手持玻璃完成定位，避免撞击硬座。'],
 ['7','玻璃罩放到顶部环形座上；压环对准入口落下，从上往下看顺时针转约30°，再装顶罩防转键。'],
 ['8','逐个检查零件能否自由拆出、锁键是否到位；拆卸按相反顺序。禁止以压环搬运整机。']],[.5,4.5])
b=page('06 / 间隙、厚度与硬连接')
table(b,['配合处','名义几何','实际含义'],[
 ['两段筒体接头','凸口外径188 / 配合孔径190','单侧径向间隙1 mm。'],['筒体旋锁','锁耳轴向厚4 / 轨道高6 mm','轴向总余量2 mm；锁到位后另用防转键。'],
 ['锁键与圆孔','轴径6 / 圆孔直径8 mm','单侧1 mm；槽口14 × 6匹配横键12 × 4。'],
 ['玻璃柱导向','柱径40 / 导向孔径42 mm','单侧1 mm；上端止挡约1 mm轴向余量。'],
 ['薄片边缘','片35 × 170 / 槽37 × 172 mm','平面两个方向每侧1 mm；尺寸是提案。'],
 ['下托座取出','托座外径158 / 上方孔径160 mm','跨过载架支承圈时单侧1 mm。'],
 ['上导向架取出','外径182 / 顶部最小口径184 mm','顶盖取下后可向上拿出。']],[1.15,1.7,2.15])
para(b,'主体直壁名义厚5毫米；接头凸口4毫米；压框4毫米；载架条与锁键横挡的关键截面不小于3毫米。环形座、槽底均按3毫米或更厚的名义结构设计。')
para(b,'接触支承面本来就需要落座，不能所有方向都额外空出1毫米。上述尺寸是设计间隙，不是“打印误差允许±1毫米”：若打印偏差把间隙吃掉，仍会卡住。')
para(b,'没有软垫、胶封或弹性密封。硬接触加宽松配合不能达到气密或防水保证。法向厚度筛查仍有14个锐边/曲面拼接标记，均不是相对面薄壁；它们不能被用来宣称已经逐点证明所有局部厚度。')
b=page('07 / 光怎样进入，哪些还未成立')
image(b,'14_光路示意_均匀照射尚未验证.png','真实模型加示意线：实线为轴向路径；虚线表示待试验的侧向出光。',330)
para(b,'顶部罩的内外曲面都会折射光，但这个4毫米等厚球壳没有被设计成把整片阳光汇聚到Ø40柱端的聚光镜。玻璃柱的光滑侧壁倾向于导光到末端；拟利用三段侧向粗化区提取部分光线，效果必须测量。')
para(b,'几何筛查按折射率1.47、太阳高度30°至90°、每个角度7860条入射样本计算，再用真实零件检查遮挡。落到柱入口且未被挡住的样本约占参考圆形采样面的1.98%–3.26%；这不是集光效率，更不是紫外能量利用率或净化率。')
para(b,'尚未模拟波长、玻璃吸收、菲涅耳损失、磨砂散射及光触媒受光分布。不能保证四面、上中下三层亮度一致。导光机理参考 Edmund Optics 的光导棒说明；玻璃光谱只能由实际材料实测或厂家数据确认。')
b=page('08 / 无电空气为什么可能向上流')
para(b,'这是室内向室外排气的被动通风构型，不是室内封闭循环。只有温差、受太阳加热或风压提供驱动力时才可能产生流动；室内必须有补风通道。夏季室外更热或外部风压不利时，气流可减弱或倒流。')
table(b,['假设温差 ΔT','理想浮力压差 / Pa'],[[str(t)+' K',f'{1.2*9.81*.5*t/303.15:.3f}'] for t in [0,5,10,20]],[1,1])
para(b,'计算式 Δp ≈ ρgHΔT/T。这里只取ρ=1.2 kg/m³、H=0.5 m、T=303.15 K作量级估算；不是实测，也未扣除弯口、载架、玻璃柱和进出口阻力。总高600毫米不等于始终存在0.6米有效热浮力高度。')
para(b,'左右排气罩下口的名义总几何面积约5529 mm²。它比主筒截面积小，可能成为阻力来源，不能用入口直径直接换算出风量。')
image(b,'10_进气上升与两侧向下排气_方向示意.png','已检查两条连续路径与半径4毫米的几何净空；这只证明存在通道。',280)
para(b,'黑色外壳可能吸收日照，但实际升温取决于材料、太阳角度、风和散热。模型没有测得温升，也未证明有可用净化量。')
b=page('09 / 打印方向与支撑安排')
table(b,['零件','建议摆放与需要关注的位置'],[
 ['下筒 / 中筒','按STL方向直立；接头锁道有局部顶面。中筒法兰有较大外伸，需切片支撑，支撑不能封死锁道。'],
 ['上筒 / 侧排罩','按STL直立。两个罩都与筒壁、侧壁连续连接；罩内顶面仍可能要可拆支撑，不是无支撑打印承诺。'],
 ['顶罩压环','平放；检查内侧曲面、锁道顶面。不能把锁道填实。'],
 ['下托座 / 上导向架','STL已以共同底面落床，避免外圈从空中开始打印；支承爪为连成整体的结构。'],
 ['光触媒载架','直立，高200毫米；顶部闭合圈、桥接段应检查支撑可达性。不要使用无法从窗口清除的支撑布置。'],
 ['4块压框','STL已平放，尺寸47 × 200 × 4毫米；200毫米长边没有给200床面留裙边余量。'],
 ['11枚锁键','轴向直立；横挡落床，头部有45°过渡。小底面应使用合适附着措施；不靠细长单柱承受安装力。']],[1.25,3.75])
para(b,'这些是打印建议，未运行具体打印机的切片、支撑生成或试打。PA12若由SLS/MJF成型，与FDM尼龙的支撑和收缩处理不同；不能按材料名称自动沿用同一参数。')
para(b,'最大单件为280 × 280 × 200毫米，需足够的实际床面和附着边距。不是所有零件都能放进200 × 200 × 200毫米；上筒的高度为210毫米。普通设备能否成功取决于材料与设备状态。')
para(b,'打印前先在切片器查看逐层预览，确认所有薄壁确实形成路径、接头孔未闭合、支撑能取出。零件无需软垫；玻璃接触面仍须去除毛刺。')
b=page('10 / 已完成的检查与边界')
poses=sum(x['poses'] for x in keytest+motion)
table(b,['检查','本轮结果','没有证明的事项'],[
 ['实体网格','28个总装对象；均为封闭连通正体积网格','强度、疲劳、打印层间结合'],
 ['静态干涉',f'378对组合筛选；{solid["tested_overlapping_bounds_pairs"]}对包围盒重叠后做布尔体积检查，未报超阈值干涉','公差累积、变形后的碰撞'],
 ['拆装路径',f'23组动作、{poses}个离散姿态，未报超阈值干涉','连续扫掠、手指操作空间、玻璃搬运可行性'],
 ['通风路径','左右各一条路径，最小表面距离约4.28 / 6.00 mm','风量、净化能力、倒灌'],
 ['STL回读','11份单件文件和1份可选组盘均通过边邻接、长度和体积检查','切片结果和实体打印'],
 ['原生工程','已保存并重新打开：6个场景、28个总装对象','不同旧版本软件兼容性'],
 ['厚度筛查','未发现小于2.95毫米的相对面薄壁标记；保留14个锐边标记','所有点最小壁厚的严格数学证明']],[.8,2.55,1.65])
para(b,'静态实体检查报告阈值为0.05 mm³；拆装检查为0.1 mm³。名义接触面不当作实体穿插。检查结果仅对应交付的C03模型，不是第三方安全认证。')
para(b,'修订记录：缩小下托座以通过上方支承圈；上导向架缩径并做平底；顶盖锁键避让上导向架；顶环下唇加厚；去除阻挡顶环上拔的过宽台阶；锁键增加打印过渡；两份STL取消微小反向重合面。')
b=page('11 / 实际屋顶尚需核定的内容')
para(b,'用户确认的“平混凝土屋顶”决定了安装场景，但不足以确定建筑连接。本版完成的是穿顶关系示意。仅把凸缘放在屋顶上，不能代替抗拔固定与连续防水构造。')
table(b,['待确认事项','为什么影响设计'],[
 ['混凝土厚度与配筋','决定孔位能否施工、插入段是否足够、接头是否可检修。'],
 ['防水层与屋面排水','需要相容的泛水/基座/水密构造；硬打印接缝不能作为已经验证的屋顶密封。'],
 ['风荷载、固定与玻璃保持','本版没有算锚栓拉拔、法兰弯曲、风振和玻璃脱落工况。'],
 ['材料耐候与温升','太阳照射、紫外老化、蠕变、雨水与冷热循环均未测试。'],
 ['雨罩、防虫与凝露','向下开口可改善直落雨遮挡，但没有风驱雨认证、防虫网或凝露排水验证。'],
 ['室内补风与倒流','补风受阻、外部大风或温度反转都可能改变流向。']],[1.4,3.6])
para(b,'在屋顶厚度、固定和防水细节未核定前，只做桌面装配与受控试验。请由具备相应资质的建筑/机电人员确定实际穿顶与安装方案；不要根据本包的示意孔径、槽孔或树脂/塑料件直接上屋顶安装。')
para(b,'无软垫是当前模型约束，不等于已经解决室外防水。若坚持完全不使用弹性密封，需另行设计并验证能与屋顶防水层连接的刚性构造；本版未完成这一步。')
b=page('12 / 下一轮试验、文件与依据')
table(b,['试验','建议记录'],[
 ['装配','实测孔、轴、玻璃接触区和锁键操作；记录松动、卡滞、裂纹。'],
 ['通风与温升','记录室内/室外温度、筒内多点温度、风向和压差；比较有日照/遮光、补风畅通/受限。'],
 ['受光均匀性','在四片材料上、中、下位置测量UVA辐照度；比较不同时段与不同出光加工。'],
 ['材料稳定性','检查片材掉粉、玻璃保持、打印件热变形与锁键耐久。'],
 ['净化效能','若进入性能阶段，由合适实验条件下做空白、遮光、无催化剂和完整装置对照；目前没有净化率数据。']],[1.25,3.75])
para(b,'打开01_Blender内的.blend文件。顶部“场景”选择：总装、屋顶剖面、真实零件剖视、分解总装、锁键排版、光路概念。已在Blender 5.3.0重新打开验证。STL按毫米导入切片器；不要额外放大1000倍。')
para(b,'03_步骤截图保留15张真实制作过程图；过程中的未完成状态以15_最终总装和最终STL为准。04_检查与说明保存检查JSON，05_建模源文件保留各步制作和校验记录。')
para(b,'工程与光学依据（只支持原理，不构成本机认证）：')
refs=[
 ('Edmund Optics：光导棒与全反射原理','https://www.edmundoptics.com/knowledge-center/application-notes/optics/how-to-select-the-right-light-pipe-homogenizing-rod/'),
 ('SCHOTT：BOROFLOAT 33光学资料（平板资料，不能代替本机曲面玻璃数据）','https://www.schott.com/-/media/project/onex/products/b/borofloat/downloads/borofloat33_opt_eng_web.pdf?rev=879ba71fdb194c97a02193ef97cbc900'),
 ('PNNL / DOE：屋顶穿透处的泛水与防水衔接','https://basc.pnnl.gov/resource-guides/flashing-penetrations-existing-roofs'),
 ('PNNL / DOE：被动及低能耗冷却','https://basc.pnnl.gov/resource-guides/passive-and-low-energy-cooling')]
for title,url in refs:b.append({'type':'link','text':title,'url':url})
(ROOT/'说明内容.json').write_text(json.dumps(P,ensure_ascii=False,indent=2),'utf-8')
style='''body{margin:0;background:#e9eeef;color:#20333b;font:15px/1.75 "Microsoft YaHei",sans-serif}.page{max-width:940px;margin:28px auto;padding:42px 50px;background:white;box-sizing:border-box;border-top:7px solid #23545b}h1{font-size:30px;line-height:1.35;margin:8px 0 24px}small{color:#52757b}table{border-collapse:collapse;width:100%;font-size:13px;margin:20px 0}th{background:#23545b;color:white;text-align:left}td,th{padding:10px 12px;border:1px solid #d3e1e4;vertical-align:top}tr:nth-child(even){background:#f1f6f6}figure{margin:22px 0;text-align:center}img{max-width:100%;max-height:650px}figcaption{font-size:12px;color:#5c7075}a{color:#24656a}footer{font-size:11px;color:#708287;text-align:right;margin-top:22px}@media print{body{background:white}.page{margin:0;max-width:none;page-break-after:always;padding:20mm 14mm}img{max-height:100mm}}'''
ht=['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>光里有息 C03 图文装配与检查说明</title><style>'+style+'</style><body>']
for i,p in enumerate(P,1):
 ht.append('<section class="page"><small>'+html.escape(p['kicker'])+'</small><h1>'+html.escape(p['title'])+'</h1>')
 for x in p['blocks']:
  if x['type']=='p':ht.append('<p>'+html.escape(x['text'])+'</p>')
  elif x['type']=='image':ht.append('<figure><img src="'+html.escape(x['file'])+'"><figcaption>'+html.escape(x['caption'])+'</figcaption></figure>')
  elif x['type']=='link':ht.append('<p><a href="'+html.escape(x['url'])+'">'+html.escape(x['text'])+'</a></p>')
  else:
   ht.append('<table><thead><tr>'+''.join('<th>'+html.escape(c)+'</th>' for c in x['headers'])+'</tr></thead><tbody>')
   for row in x['rows']:ht.append('<tr>'+''.join('<td>'+html.escape(str(c))+'</td>' for c in row)+'</tr>')
   ht.append('</tbody></table>')
 ht.append(f'<footer>C03 / 概念原型 / {i:02d}</footer></section>')
ht.append('</body></html>');(ROOT/'开始阅读_图文装配与检查.html').write_text('\n'.join(ht),'utf-8')
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,Image,PageBreak,KeepTogether
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from PIL import Image as PILImage
pdfmetrics.registerFont(TTFont('CJK','C:/Windows/Fonts/msyh.ttc',subfontIndex=0))
W,H=A4;cw=W-88
body=ParagraphStyle('body',fontName='CJK',fontSize=9.5,leading=15,spaceAfter=8,wordWrap='CJK',textColor=colors.HexColor('#24373e'))
title=ParagraphStyle('title',parent=body,fontSize=21,leading=29,spaceAfter=15)
kicker=ParagraphStyle('kicker',parent=body,fontSize=9,leading=13,textColor=colors.HexColor('#52757b'))
cell=ParagraphStyle('cell',parent=body,fontSize=8.4,leading=12,spaceAfter=0)
head=ParagraphStyle('head',parent=cell,textColor=colors.white)
caption=ParagraphStyle('caption',parent=body,fontSize=8,leading=12,textColor=colors.HexColor('#62767d'),alignment=1)
story=[]
for i,p in enumerate(P):
 if i:story.append(PageBreak())
 story.extend([Paragraph(escape(p['kicker']),kicker),Paragraph(escape(p['title']),title)])
 for x in p['blocks']:
  if x['type']=='p':story.append(Paragraph(escape(x['text']),body))
  elif x['type']=='link':story.append(Paragraph('<link href="'+escape(x['url'])+'" color="#23545b">'+escape(x['text'])+'</link>',body))
  elif x['type']=='image':
   path=ROOT/x['file'];iw,ih=PILImage.open(path).size;s=min(cw/iw,x['max_h']/ih)
   story.append(KeepTogether([Image(str(path),width=iw*s,height=ih*s),Spacer(1,5),Paragraph(escape(x['caption']),caption),Spacer(1,10)]))
  else:
   widths=x.get('widths') or [1]*len(x['headers']);widths=[cw*w/sum(widths) for w in widths]
   data=[[Paragraph(escape(str(c)),head) for c in x['headers']]]+[[Paragraph(escape(str(c)),cell) for c in r] for r in x['rows']]
   t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT')
   t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#23545b')),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f1f6f6')]),('BOX',(0,0),(-1,-1),.4,colors.HexColor('#d0dfe2')),('INNERGRID',(0,0),(-1,-1),.3,colors.HexColor('#d0dfe2')),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6)]))
   story.extend([t,Spacer(1,10)])
def foot(c,d):
 c.setStrokeColor(colors.HexColor('#23545b'));c.setLineWidth(1);c.line(44,H-32,W-44,H-32)
 c.setFont('CJK',8);c.setFillColor(colors.HexColor('#698087'));c.drawString(44,23,'GLYX C03  |  概念原型 · 非屋顶施工图');c.drawRightString(W-44,23,f'{d.page:02d}')
file=ROOT/'图文装配与检查说明.pdf'
SimpleDocTemplate(str(file),pagesize=A4,rightMargin=44,leftMargin=44,topMargin=47,bottomMargin=44,title='光里有息 C03 屋顶导光圆筒：图文装配与检查说明',author='光里有息项目').build(story,onFirstPage=foot,onLaterPages=foot)
with (ROOT/'打印与非打印件清单.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['编号','名称','数量','候选材质','尺寸mm','用途','状态'])
 for i,p in enumerate(parts['parts'],1):w.writerow([f'{i:02d}',p['name'],p['qty'],p['material_candidate'],' x '.join(f'{v:.1f}' for v in p['print_oriented_size_mm']),p['file'],'仅原型候选，未核定实际屋顶使用'])
 for row in [('G1','弧面玻璃罩',1,'待厂家确认的透UV玻璃','外径200 x 高50，名义壁4','透光防护','定制提案，非现货规格'),('G2','实心玻璃导光柱',1,'光学玻璃待验证','直径40 x 长330','导光','侧向出光加工尚待试验'),('C1','TiO2固定载体薄片',4,'实际片材待确认','35 x 170 x 0.3占位','光触媒接触面','不是实测净化结果')]:w.writerow(row)
print('PDF created:',file)
