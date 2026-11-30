
import bpy,json,math,html
from pathlib import Path
from urllib.parse import quote
OUT=Path(bpy.app.driver_namespace['C01_OUT'])
bom=json.loads((OUT/'零件清单.json').read_text(encoding='utf-8'))
qa=json.loads((OUT/'04_检查报告/19_最终人工复核结论.json').read_text(encoding='utf-8'))
phys=json.loads((OUT/'04_检查报告/20_自然驱动量级估算.json').read_text(encoding='utf-8'))
opt=json.loads((OUT/'04_检查报告/10_几何光路采样.json').read_text(encoding='utf-8'))
def esc(s):return html.escape(str(s))
def link(path,label):return '<a href="'+quote(str(path).replace('\\','/'),safe='/')+'">'+esc(label)+'</a>'
def fig(file,caption):
 return '<figure><a href="'+quote('03_步骤截图/'+file,safe='/')+'"><img src="'+quote('03_步骤截图/'+file,safe='/')+'" loading="lazy" alt="'+esc(caption)+'"></a><figcaption>'+esc(caption)+'</figcaption></figure>'
def table(head,rows):
 return '<div class="table"><table><thead><tr>'+''.join('<th>'+esc(h)+'</th>' for h in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(v)+'</td>' for v in r)+'</tr>' for r in rows)+'</tbody></table></div>'
parts_info={
'BODY':('底部承托、两侧墙、后墙、连续导轨与斜底导流一体成型。','4 mm 主壁；孔口上方竖向留料 4.7 mm。','后墙朝向打印平台；检查圆孔、导轨及内部可拆支撑。'),
'FRONT_SEAT':('竖直前窗的玻璃承托框，贴在外壳前方。','8 mm 总厚；玻璃承托台阶 3 mm。','平放，玻璃槽朝上；清理锁孔。'),
'FRONT_RETAINER':('前窗外侧的硬压框，四个长锁键连接。','4 mm 厚；玻璃周边机械限位。','平放打印。'),
'ROOF_SEAT':('斜顶采光窗承托框，盖住内芯检修开口。','8 mm 总厚；承托台阶 3 mm；前缘搭接。','按 STL 平放；长边 200.147 mm，不能塞进严格 200 mm 平台。'),
'ROOF_RETAINER':('斜顶玻璃外压框，四个长锁键连接。','4 mm 主厚。','平放打印。'),
'CORE':('前窗后的固定光触媒载架；从屋顶抽出。','3 mm 背板与连续边缘导向，底部承托。','背面平放；导向唇边视切片配置可拆支撑。'),
'PAPER_RETAINER':('包住薄片边缘的可拆限位框，沿内芯导轨插入。','4 mm 框体；纸片为非打印参考件。','按 STL 平放；清除内槽支撑，勿磨伤涂层。'),
'KEY_FRONT_1':('前窗 4 个＋屋顶 4 个，共 8 个相同长锁键。','轴 Ø6；横闩 12×4×3；总长 32。','需要关注头部与横闩支撑；勿通过强掰脱模。'),
'KEY_REAR_1':('后部接口两侧，共 2 个短锁键。','轴 Ø6；总长 24。','与长锁键分清；不重复打印拼盘内已有的数量。'),
'EXHAUST_CASSETTE':('后排风口的转子壳、前支臂和固定轴。','外径116 / 风道内径100；轴Ø8。','按 STL 轴向摆放；支臂、轴和台阶需要切片检查。'),
'ROTOR':('由气流带动的可拆观察转子，没有电机。','叶片厚3.2；轴孔Ø10；包络76×76×14。','叶片倾斜，需检查支撑；清除轴孔毛刺。'),
'REAR_CAP':('旋入式后盖与后轴套，约30°旋转锁入。','轴套壁约4；三条支臂与外圈连成一件。','轴套、支臂及旋锁凸耳检查支撑。'),
'OPEN_ADAPTER':('替换整个转子模块的直通接口，用于自然通风对照。','外径116 / 内径100，无转子、轴与支臂。','按 STL 轴向摆放；不得与转子壳叠装。')
}
rows=[]
for r in bom['parts']:
 info=parts_info[r['id']]
 rows.append([link(r['file'],r['id']),esc(r['name_zh']),str(r['quantity']),esc(r['variant']), ' × '.join(f'{v:.3f}'.rstrip('0').rstrip('.') for v in r['print_bounds_mm']),esc(info[0])])
bomtable=table(['STL 标识','名称','件数','使用范围','打印方向包络 / mm','装在哪里'],rows)
printrows=[[esc(r['id']),esc(parts_info[r['id']][1]),esc(parts_info[r['id']][2])] for r in bom['parts']]
optrows=[]
for alt in [15,30,45,60,75]:
 row=[str(alt)+'°']
 for az in [-30,0,30]:
  f=next(s['direct_visible_fraction'] for s in opt['samples'] if s['altitude_deg']==alt and s['azimuth_deg']==az)
  row.append(f'{f*100:.1f}%')
 optrows.append(row)
pressuretable=table(['假定平均温差','短通道浮力压头估算'],[[str(r['assumed_delta_T_K'])+' K',f"{r['estimated_pressure_Pa']:.4f} Pa"] for r in phys['cases']])
sections=[]
sections.append('<section id="overview"><p class="eyebrow">01 / 设计定位</p><h2>一台可拆解、可验证的无电概念机</h2><p>本轮通过 Blender MCP 在原生场景中逐步建立实体，采用固定光触媒薄片、前窗与斜顶采光、底进上出风道，以及可拆气流观察转子。设计用于研究窗边日照和温差驱动的空气交换。它是工程概念与试制模型，尚无自然风量、净化率或寿命实测。</p><p>空气路径是“房间 → 本机 → 专用窗边风管 → 室外”。这属于向外换气，房间还必须有独立补风路径；不是封闭房间里的循环送风。所连接的是专用通风管，不是燃烧设备的排烟管。</p><div class="note"><strong>本轮文件是 C01 新概念结构。</strong>旧版工程未覆盖；本版不是旧 V10/V14 小件的直接替换件。黑色、青色和金色用于辨认模块，不代表已确定材料牌号。</div>'+fig('27_最终总装_完成检查并导出STL.png','图1｜最终实体总装。玻璃透明外观为显示效果，不代表实物的紫外透过率。')+'</section>')
sections.append('<section id="design"><p class="eyebrow">02 / 从 0 到 1</p><h2>每个外形决定都对应一个工程目的</h2>'+table(['决定','设计理由','仍需验证'],[
['底部进气，后部高位出气','沿受光薄片前侧形成连续上升通道，减少无意义折返。','室外风压、补风阻力与温差可能改变流向。'],
['约24.23°斜顶＋竖直前窗','用两片既定规格玻璃覆盖不同入射方向；不增加反射镜或聚光镜。','不同日照方向仍有阴影，不保证均匀照射。'],
['光触媒固定，转子放在后端','光触媒面保持朝向采光窗；转子不放在采光通道中遮挡薄片。','光谱、实际光强、反应接触时间与涂层牢度待测。'],
['一体墙体＋连续导轨','将内芯承托、窗框连接区与墙体连接，避免细长单柱独立受力。','打印方向、层间强度和拆支撑损伤需要试制。'],
['后部一体斜底层','引导上升气流进入排风口，把下部闲置空腔与主要通道分开。','仅确认通道可连通，尚未做流体仿真。'],
['可拆转子与直通对照接口','可以直接比较装转子与不装转子的阻力和风量。','全硬材料滑动轴承可能无法在微弱自然气流下启动。']
])+fig('20_最终风道剖面.png','图2｜真实模型剖面。青色箭头只说明预期通路，不是 CFD 速度场；右侧墙体为展示而切开。')+'</section>')
sections.append('<section id="sizes"><p class="eyebrow">03 / 关键尺寸</p><h2>全部尺寸以毫米为准</h2>'+table(['项目','定稿值','说明'],[
['主机含锁键及后接口','198 × 278 × 298.980','不含外接建筑风管和窗板；三边均小于300。'],
['主体墙 / 斜底板','4 / 法向4','局部导向、台阶及横闩名义最小3；叶片3.2。'],
['前玻璃、斜顶玻璃','150 × 170 × 3，各1片','沿用已知名义规格，实物需复测。'],
['玻璃安装口袋','152 × 172 × 5','厚3玻璃在深5槽内，两侧名义各1间隙；不是夹紧预压。'],
['光触媒薄片','140 × 170 × 0.3，1片','厚度是资料中的设计占位，非实物测量结果。'],
['底进气口','150 × 56，面积8400 mm²','底脚净高约24，不能被桌布或窗台挡住。'],
['后口中心高度 / 壳体孔径','222 / Ø118','接口外径Ø116，名义径向间隙1。'],
['后接口内径 / 最后端外径','Ø100 / Ø116','仅是本机接管基准，不代表已匹配某款商品风管。'],
['屋顶后墙孔口留料','最小竖向4.7','排风模块已下移2，斜底层同步下移3避让。'],
['玻璃开口净透光区域','承托框140 × 160','前窗与顶窗同规格，不计镜面反射与玻璃损耗。']
])+'<p>外接风管若采用刚性套接，模型设计可从接收孔内径118的配合基准开始核对，但还需确定实物风管、公差、固定长度、窗板、防雨与防倒灌方案。本包没有假设它已经与建筑可靠固定。</p></section>')
sections.append('<section id="optics"><p class="eyebrow">04 / 光路</p><h2>采光路径已检查，均匀光照尚未实现</h2><p>光触媒位于前窗后方的固定内芯上，空气沿其受光面上升。低角度光主要经过前窗，高角度光可经过斜顶。黑色壳体会遮光，也可能吸收一部分太阳辐射并转为热；它不会把光自动反射均匀，更不能替代透明采光口。</p>'+fig('23_光路采样与遮挡位置.png','图3｜45°正面光下的几何可见性。绿点从前窗可见，蓝点从顶窗可见，橙色为实体遮挡。')+'<p>每个方向取21×25个薄片采样点，共15个方向、7875条射线。下表是<strong>直接可见面积比例</strong>，不是透光率、紫外强度、去除率或效率。</p>'+table(['太阳高度角','左偏30°','正面0°','右偏30°'],optrows)+'<p>这组方向的结果约为43.6%–88.0%。未模拟玻璃吸收、室内窗玻璃、折射、漫反射及天气。当前结构没有达到“任何时候均匀照亮整个光触媒面”；应通过实际朝向、日照时段和光谱测试来选择安装位置。</p><p>二氧化钛光催化需要合适光谱与表面接触条件。不能因“能看到阳光”就判断其有效工作；固定在载体上的涂层还要检查脱落与老化。本版不使用松散纳米粉末，不加入 UV 灯或反射镜。机理与限制参见 <a href="https://www.epa.gov/sites/default/files/2018-07/documents/residential_air_cleaners_-_a_technical_summary_3rd_edition.pdf">EPA 室内空气净化技术综述（PCO部分）</a>。</p></section>')
sections.append('<section id="physics"><p class="eyebrow">05 / 自然驱动</p><h2>小尺寸意味着驱动力很小</h2><p>热源只可能来自日照或已有温差，没有电加热器。按底进气中心26与排风中心222的高度差196 mm，取空气密度1.18 kg/m³、参考温度298.15 K，使用短气柱近似 Δp ≈ ρgHΔT/T 估算。</p>'+pressuretable+'<p>这些温差是<strong>假定工况</strong>，不是已经实现的升温。ΔT指通道平均空气相对外界参考温度的差，不能用外壳表面温差代替。该公式也没有计入整栋建筑的压差、风管阻力与补风阻力。1 m/s风速的速度压参考值约0.59 Pa，已经高于10 K假设下的0.0761 Pa；真实外墙风压还取决于方向和建筑形状，可能造成倒灌。</p><p>因此，本版没有标注一个未经测试的风量。自然通风需要进气路径与排气路径配合，太阳烟囱的工作也随环境而变，参见 <a href="https://basc.pnnl.gov/resource-guides/passive-and-low-energy-cooling">PNNL / DOE 被动与低能耗降温资料</a>。</p><h3>转子为什么不保证自己转？</h3><p>转子从气流中取能，会增加阻力，不会无中生有地“帮助抽风”。按模型体积10.701 cm³与假定密度1.2 g/cm³，其实心质量约12.84 g。若滑动接触摩擦系数暂取0.1–0.3，轴半径4 mm，对应摩擦转矩量级约0.000050–0.000151 N·m；10 K工况的压强×转子扫掠面积×半径量级仅约0.000014 N·m。这只是量级比较，不是完整转子力学模型，但足以提示自启动风险。</p><div class="note"><strong>先测直通版，再测转子版。</strong>无转子接口随包提供；转子是可拆的气流观察实验件。不能将手拨后转动、动画转动或“几何不碰撞”写成自然气流自启动证据。</div>'+fig('22_无转子通畅接口对照.png','图4｜无转子通畅对照：替换整个后端转子模块，比较其对自然风量的影响。')+'</section>')
sections.append('<section id="parts"><p class="eyebrow">06 / 零件与打印数量</p><h2>按版本选择，不要把两种接口一起装</h2><p>通用件01–09共17件。转子演示结构再加10、11、12各1件，总20件；直通结构加13一件，总18件。玻璃2片和光触媒薄片1片不计入打印数量。</p>'+fig('21_分件爆炸总览.png','图5｜同一组真实零件的爆炸展示，便于理解前窗、斜顶、内芯及后端模块的关系。')+bomtable+'<p>'+link('02_STL/小件拼盘_不要重复打印/99_锁键拼盘_8长2短_整盘一次.stl','10枚锁键合并拼盘')+' 已包含8枚长键和2枚短键。使用拼盘后，不再重复打印08、09。这里没有另做四叉试件。</p></section>')
sections.append('<section id="fit"><p class="eyebrow">07 / 配合与密封边界</p><h2>1 mm 是设计间隙，不是打印机精度</h2>'+table(['配合','实体尺寸','入口/配合尺寸','意义'],[
['锁键轴与孔','Ø6','Ø8','径向每侧1。'],
['锁键横闩与入口','12 × 4','14 × 6','长、宽均总放大2；插入后转90°。'],
['转子孔与固定轴','孔Ø10','轴Ø8','径向每侧1；实际承重时下侧接触。'],
['接口与壳体孔','外Ø116','孔Ø118','径向每侧1。'],
['玻璃与口袋','150 × 170 × 3','152 × 172 × 5','各方向总余量2；靠底部与外框限位。']
])+'<p>承托面、玻璃靠重力落下的位置以及止退接触面允许接触；不把所有接触处都悬空1 mm。模型中不存在软垫、密封胶条或胶粘依赖。硬框搭接可以减少直通缝，但有装配间隙，也没有压紧预载，因此<strong>不能承诺气密、无晃动或运输时不松脱</strong>。</p><p>旋转锁键是防止直接拔出的几何止退结构，不是已验证的抗振锁。使用前要确认横闩已转到与入口错开的方向，并检查受力是否会自行回转。玻璃不能通过过度压紧来补偿缝隙。</p></section>')
sections.append('<section id="print"><p class="eyebrow">08 / 打印交接</p><h2>实体可交给切片，但尚未做实际打印验证</h2><p>STL 坐标单位为毫米，按100%比例导入。主体已按后墙朝平台的方向输出，其包络198×287.5×178 mm，须使用能容纳该尺寸并留有裙边空间的平台。其余零件适合较小平台，其中屋顶承托框最长边为200.147 mm，需超过200 mm；250 mm平台可以容纳其几何包络。</p><p>全部打印结构的名义最小尺寸为3 mm；主墙和导流板取4 mm，叶片3.2 mm。连续支撑结构已经建入模型，但这不等于打印时完全不需要临时支撑。尤其转子、轴、支臂、锁键与局部台阶，必须在切片逐层预览中检查，并确保支撑能够取出。</p>'+table(['零件','厚度 / 结构','摆放和支撑提示'],printrows)+'<h3>材料尚未锁定</h3><p>用户提供的“PLE / PLA / PC”名称不能确定材料牌号。现阶段没有把未知黑色材料认定为耐热或耐候材料。普通PLA可作为室温配合展示样件的候选，但本文件没有批准它长期放在受晒窗边使用。窗边功能试制应先取得材料的温度、蠕变和耐候资料，再用实测表面温度及受力情况选料。</p><p>交给打印方时请特别确认：墙体能形成连续实体；内孔与横闩去支撑后尺寸可用；大件无显著翘曲；玻璃承托面没有尖点；打印层方向能承受拆装。没有指定打印机、材料和切片配置，因此本轮不提供假装可直接开机的 G-code，也不保证一次打印成功。</p></section>')
sections.append('<section id="assembly"><p class="eyebrow">09 / 图文装配</p><h2>先组内芯与玻璃，再封屋顶</h2><ol class="steps"><li><strong>清点与处理。</strong>按上表选一种后端模块。去除支撑与孔口毛刺，核对玻璃实物尺寸。所有表面清洁、干燥；不要靠暴力插入修正误差。</li><li><strong>装光触媒。</strong>在内芯上放入已固定涂层的140×170薄片；薄片朝前窗，底边落在承托处。把薄片限位框沿连续导向槽插入，使边缘被框住。设计以0.3厚为基准，实际薄片过厚或卷曲时不可硬塞。</li><li><strong>装内芯。</strong>保持屋顶打开，将内芯沿外壳导轨从上向下放到底。受光面朝竖直前窗；内芯后面是斜底导流层。检查底部进气口与内芯顶部越流口没有被挡住。</li><li><strong>装前窗。</strong>在承托框口袋中放玻璃，再合上压框。整体贴到外壳前面，插入四枚长锁键，使横闩穿过入口后转90°。玻璃由硬框捕获，有间隙但不能脱出。</li><li><strong>选后端。</strong>首次自然通风试验建议装直通接口13，用两枚短键固定。若做转子试验，改装接口壳10：先把转子11套上固定轴，装后盖12并旋转约30°锁入。手动检查一整圈无刮擦；这一步不代表会自启动。</li><li><strong>装斜顶。</strong>按与前窗相同的顺序组好屋顶承托框、玻璃和压框，落在连续屋顶支撑边上。前缘搭接对齐，插四枚长键并转90°。抬放屋顶时托住玻璃，避免从大间隙中滑动撞边。</li><li><strong>接入环境。</strong>主机竖直、底部进气朝室内；前窗与斜顶面朝有日照的窗。后接口接独立窗边通风管，同时提供房间补风通道。外接风管、窗板固定及室外防雨/倒灌问题需现场完成。</li><li><strong>先做冷态检查。</strong>确认玻璃不脱出、各键不自行回转、进排口无堵塞。再记录有光/无光、室内/室外及通道温度，比较直通与转子两种工况。不要用未经控制的甲醛释放源在居住房间中试验。</li></ol><p>维护时先解除屋顶四枚锁键，沿斜顶法向抬起整组玻璃框，再竖直抽出内芯。模型检查使用325 mm抽出行程，实际安装点上方应留足维护空间；300 mm是主机包络，不是维护所需的全部空间。</p></section>')
sections.append('<section id="checks"><p class="eyebrow">10 / 检查证据</p><h2>几何通过，性能待验证</h2>'+table(['检查','本轮结果','边界'],[
['装配静态干涉','253对先做包络筛查，52对进一步求交；复核后无未解释的实体干涉。','屋顶接触面有求解器数值分歧，已用分离平面复核，原记录保留。'],
['转子与装卸运动','777个姿态，2099次零件配对，超过0.1 mm³的运动干涉为0。','离散采样，不是连续机构认证；转子另做扫掠半径检查。'],
['壁厚筛查','20630条面法向射线；1处顶边短路径经横向复测为4 mm墙。','属于采样筛查，不能证明每个无限小边缘都有3 mm距离。'],
['风道连通','249个中心线样点，无被实体穿断；最小采样邻面距离约8.29 mm。','只是通路存在，不代表风量、低压损或所有区域均有流动。'],
['光路','15个方向共7875条射线。','43.6%–88.0%是几何可见面积；未算光谱和真实光强。'],
['STL交付文件','14份文件回读均闭合、正体积，无边界边及异常多面共享边。','包含13种独立零件＋1份替代锁键拼盘；不是14种都需各打一份。'],
['实物性能','尚未进行。','风量、转子启动、净化、噪声、气密、热变形和机械寿命都不能据此宣称已通过。']
])+'<p>报告19为最终人工复核结论；报告13保留原始数值标记；报告17解释顶端面射线，报告18解释屋顶接触面。早期01–06以及14–15属于建模迭代记录，不能替代本轮最后复核。</p><p>'+link('04_检查报告/19_最终人工复核结论.json','打开最终检查摘要')+' · '+link('04_检查报告/20_自然驱动量级估算.json','打开自然驱动计算假设')+'</p></section>')
sections.append('<section id="testplan"><p class="eyebrow">11 / 下一轮实测</p><h2>先验证空气确实流动，再讨论净化</h2>'+table(['顺序','记录内容','怎样避免误判'],[
['1｜装配','实际壁厚、孔径、玻璃松动、锁键保持、转子手动阻力。','记录照片与尺寸，不用“看起来可以”代替测量。'],
['2｜温差与方向','有光/遮光、室内外温度、通道温度、进排风方向。','温差接近0或室外逆风时，允许记录为停流/倒流。'],
['3｜转子对照','同一安装位置，直通与转子结构的自然风量及自启动。','不手拨助启动；分别记录启动失败和启动时间。'],
['4｜实际照明','各采样点的相关波段辐照与时段。','肉眼明亮与紫外有效照度不是同一回事。'],
['5｜化学试验','空白载体、暗条件、光催化条件的受控对照；检测目标物和可能副产物。','应使用合适测试设施与检测方法；浓度下降也可能来自通风或吸附。'],
['6｜耐久','受晒热变形、涂层脱落、反复拆装与玻璃接触。','长期窗边使用的材料资格仍未确定。']
])+'</section>')
pics=sorted((OUT/'03_步骤截图').glob('*.png'))
gallery='<div class="gallery">'+''.join(fig(f.name,f.stem.replace('_','｜',1)) for f in pics)+'</div>'
sections.append('<section id="gallery"><p class="eyebrow">12 / 建模过程存档</p><h2>27张原生模型截图</h2><p>按编号展示建模、发现问题、修正和检查的全过程。早期图片可能含后来修正的部位；最终设计以27总装、更新后的20–23展示图及当前STL为准。所有图片来自本轮Blender场景，没有用生成图代替模型。</p>'+gallery+'</section>')
sections.append('<section id="files"><p class="eyebrow">13 / 打开文件</p><h2>模型、STL和过程都可继续编辑</h2><p>'+link('01_Blender/GLYX_Chimney_C01_20261130.blend','打开 Blender 工程')+' · '+link('零件清单.csv','下载零件清单 CSV')+' · '+link('05_参数源文件/最终参数.json','查看最终尺寸参数')+'</p><p>工程使用 Blender 5.3.0 制作。打开后，在顶部场景选择器可切换“完整总装”“无转子通畅对照”“剖面”“分件爆炸”“光路检查”五个场景。中键旋转、滚轮缩放；选择零件后小键盘句点可聚焦。STL用切片软件以毫米读取，不要按米放大或缩小。</p><p>参数和制作代码一并存档。阶段脚本是实际制作过程记录，依赖当时的场景状态，不能直接把所有文件连续运行当作一个已验证的自动重建程序。最终可编辑实体以 .blend 为准；复检与导出脚本提供单独入口。</p></section>')
css="""*{box-sizing:border-box}body{margin:0;background:#eef2f2;color:#233238;font-family:'Microsoft YaHei','Noto Sans CJK SC',sans-serif;line-height:1.8}a{color:#117379;text-underline-offset:3px}header{background:#152d33;color:#fff;padding:58px max(6vw,24px) 48px}header p{max-width:900px;color:#c4d9da}h1{font-size:clamp(30px,4vw,54px);line-height:1.2;margin:10px 0 18px}h2{font-size:28px;line-height:1.4;margin:4px 0 22px}h3{font-size:21px}.eyebrow{letter-spacing:2px;font-size:13px;font-weight:bold;color:#43858a;margin:0}.tag{border:1px solid #5d868c;padding:6px 12px;border-radius:30px;font-size:13px;display:inline-block;margin:6px 8px 0 0}.metrics{display:flex;gap:40px;flex-wrap:wrap;padding-top:20px}.metrics b{font-size:28px;display:block;color:#e4c684}.metrics span{font-size:13px;color:#c4d9da}nav{padding:16px 6vw;background:#fff;display:flex;gap:22px;flex-wrap:wrap;border-bottom:1px solid #d2dddd}nav a{font-size:14px}main{max-width:1200px;margin:auto;padding:25px}section{background:#fff;border:1px solid #d9e2e2;border-radius:14px;margin:24px 0;padding:36px}figure{margin:24px 0;break-inside:avoid}figure img{display:block;width:100%;border-radius:8px;border:1px solid #dbe4e4}figcaption{font-size:13px;color:#5d6c72;padding:9px 3px}.note{padding:18px 22px;background:#eef7f5;border-left:4px solid #278f86;margin:25px 0}.table{overflow:auto;margin:20px 0}table{border-collapse:collapse;width:100%;font-size:14px}th{background:#183940;color:white;text-align:left}td,th{padding:12px 14px;border-bottom:1px solid #dfe7e7;vertical-align:top}tbody tr:nth-child(even){background:#f4f8f7}.gallery{display:grid;grid-template-columns:1fr 1fr;gap:18px}.gallery figure{margin:0}.steps li{padding:8px 0 14px 8px}footer{padding:32px;text-align:center;color:#687c80;font-size:13px}@media(max-width:760px){section{padding:22px}main{padding:10px}.gallery{grid-template-columns:1fr}.metrics{gap:20px}h2{font-size:24px}}@media print{body{background:#fff;font-size:11pt}header{background:#fff;color:#142f36;padding:0 0 20px}header p,.metrics span{color:#444}nav{display:none}main{padding:0;max-width:none}section{border:0;border-radius:0;padding:10px 0;margin:15px 0;break-before:page}a{color:inherit}h2{font-size:22pt}figure{max-width:155mm;margin:15px auto}.gallery{grid-template-columns:1fr 1fr}.gallery figure{max-width:none}.table{overflow:visible}th{background:#e5eded;color:#142f36}tr{break-inside:avoid}.tag{border-color:#aaa}.note{background:#f3f7f7}footer{display:none}}"""
nav=[('overview','设计定位'),('sizes','尺寸'),('optics','光路'),('physics','自然驱动'),('parts','分件清单'),('assembly','装配'),('checks','检查'),('gallery','每一步截图'),('files','打开文件')]
doc='<!DOCTYPE html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>光里有息 C01｜模型、装配与检查</title><style>'+css+'</style><header><p class="eyebrow">GLYX / CHIMNEY C01 · 2026.11.30</p><h1>光里有息<br>窗边无电烟囱式概念机</h1><p>澳門濠江中學 · 设计、装配与数字检查记录。通过真实建模，把光路、通风路径与可拆结构放在同一组实体中核对。</p><span class="tag">无电</span><span class="tag">专用风管连通室外</span><span class="tag">硬材料结构</span><span class="tag">尚未实测性能</span><div class="metrics"><div><b>198 × 278 × 298.980</b><span>主机包络 / mm</span></div><div><b>27</b><span>建模步骤截图</span></div><div><b>777</b><span>运动与装卸姿态</span></div></div></header><nav>'+''.join('<a href="#'+i+'">'+t+'</a>' for i,t in nav)+'</nav><main>'+''.join(sections)+'</main><footer>C01｜本机连接专用通风管；尺寸、结构和检查以本交付包为准。渲染外观不等于物理实测结果。</footer></html>'
(OUT/'00_先看这里_图文设计与装配.html').write_text(doc,encoding='utf-8')
(OUT/'打印与使用须知.txt').write_text("""光里有息 C01｜窗边无电概念机
1. 先双击打开 00_先看这里_图文设计与装配.html，图片与清单都在同一文件夹中。
2. Blender 工程位于01_Blender；五个场景含完整总装、直通对照、剖面、爆炸及光路图。
3. 02_STL按毫米、100%读取。13种单件＋1份10枚锁键拼盘；拼盘与单独锁键二选一。
4. 转子结构20件；直通结构18件。玻璃2片、光触媒薄片1片不打印。
5. 主体STL包络198×287.5×178mm，需要相应大平台并预留裙边；屋顶框最长200.147mm，超过严格200mm平台。
6. 设计主墙4mm，局部名义最小3mm。只完成数字检查，没有切片、强度或实际打印合格保证；支撑由打印方按设备和材料检查。
7. 硬材料配合名义每侧1mm，承托面允许接触；没有任何软垫，不能声称气密或无晃动。
8. 无电转子可能无法自启动，会增加通风阻力。随包附完整直通替换接口，建议先测试直通工况。
9. 外接风管、窗板、补风、防雨与倒灌是安装环境要求，不包含在主机300mm包络或本STL件数中。不得连接燃烧设备烟道。
10. 黑色材料牌号尚未确认；不能据此直接确定长期窗边耐热。光触媒、温差、风量和去除率均待实测。
11. 本轮为C01新结构，没有覆盖原旧版工程，不能把它当作旧版小件兼容修改。
12. 最终结果见04_检查报告/19_最终人工复核结论.json；原始提示和复核均保留。
""",encoding='utf-8')
print('HTML_SAVED',len(doc),'characters; gallery',len(pics))
