from pathlib import Path
import json, re, math, shutil
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.colors import HexColor, white
from reportlab.lib.utils import ImageReader
from manual_plan_v38 import STEPS
R=Path.cwd();W=R/'assembly_arm_base_review/actual_v30';IM=R/'assembly_arm_base_review/manual_v52'
out=R/'试配_v52/制作';out.mkdir(parents=True,exist_ok=True)
pdfmetrics.registerFont(TTFont('CN',r'C:\Windows\Fonts\simhei.ttf'))
PW,PH=landscape(A4);ink=HexColor('#19384a');teal=HexColor('#237b83');orange=HexColor('#ae5116');muted=HexColor('#50636e')
cfgs=['M2006_544mm','M2006_1000mm','M3508_544mm','M3508_1000mm']
aud={c:json.loads((W/(c+'_plan43.json')).read_text(encoding='utf8')) for c in [cfgs[0],cfgs[3]]}
plans={c:{r['title']:r for r in aud[c]} for c in [cfgs[0],cfgs[3]]};spec={s['title']:s for s in STEPS}
labels={c:{n:r['title'] for r in aud[c] if r['scope'] not in ('集成','电气合装','电芯合装') for n in r['parts']} for c in [cfgs[0],cfgs[3]]}
def flags(r):
 d=r['details'];return {k:sum(bool(x.get(k)) for x in d) for k in ('path_hits','tool_hits','hand_hits','errors')}
def warn(r):return any(flags(r).values())
def build_rows():
 rows=[]
 for r in aud[cfgs[0]]:rows.append((cfgs[0],r,spec[r['title']]))
 for r in aud[cfgs[3]]:
  s=spec[r['title']]
  if s['scope'] in ('电机台架','传动','集成','臂体','基座集成') or s['title'].startswith(('基座','合装中央','放入中央','装桥接','固定桥臂','固定半箍','合上基座','安装上桥','安装侧桥')):
   rows.append((cfgs[3],r,s))
 return rows
spec['定位电机板'].update(action='托平左右搭接面，从下方沿 +Z 依次带入三颗 M3×10 螺钉，交替拧紧。',hold='保持板面贴合，手托两片，先让所有螺纹入扣。',check='不装定位销。确认面贴合、轴线对中且无相对滑移。')
spec['安装 M28 前装母座'].update(action='底盖单独放置。对准 D 形平边，从外向内送入前装母座和密封圈，内侧装锁母。',hold='先锁母，退出工具后接两根线。UPS、主控和降压板暂不装。',check='线尾从端子向内引出，绕过载架后再弯向板卡。先用无电线样试合，确认无夹线。')
spec['试装驱动侧轴封'].update(action='固定带一体迷宫环的金属轴封套，从大开口侧压入外购油封。',hold='支撑轴封套端面，压套只推油封外缘，禁止从小孔侧压入。',check='不另装驱动侧迷宫环。唇口方向按实物密封要求核对，不得卷边。')
for step in STEPS:
 for k in ['action','hold','check']:
  step[k]=step[k].replace('图中为包络，标准轮毂存在干涉，先核实试配件。','缩毂轮只用于试配，手托对齿。').replace('防转连接待确认。','对正 D 形平面，勿强压。').replace('从线盘侧将','对齐 D 形平面，从线盘侧将')
rows=build_rows();spec['安装内侧轴承']['title']='安装内侧轴承与轮毂止动件';order=list(range(1,13))+[21,22,23,13,17,18,14,15,16,19,20]+list(range(24,43))+[45,44,43]+list(range(46,81))
rows=[x for x in rows if x[1]['number'] not in (21,23)]
spec['安装电调']['title']='沿侧槽装入电调并检查回弹'
spec['安装电调']['scope']='电调免螺钉安装'
rows.sort(key=lambda x:(x[0],order.index(x[1]['number']) if x[0]==cfgs[0] else {45:42.5}.get(x[1]['number'],x[1]['number'])));tocpages=math.ceil(len(rows)/20);first=3+tocpages
dest=out/'装配说明书.pdf';c=canvas.Canvas(str(dest),pagesize=(PW,PH),pageCompression=1)
c.setTitle('SpiRobs 逐步装配说明书 v52 断电试配');c.setAuthor('SpiRobs')
page=0
def text(x,y,s,size=12,col=ink):
 c.setFillColor(col);c.setFont('CN',size);c.drawString(x,y,str(s).replace('；','。').replace('−','-').replace('Ø','直径 '))
def wrap(s,width,size):
 line='';result=[]
 for ch in str(s):
  if ch=='\n' or pdfmetrics.stringWidth(line+ch,'CN',size)>width:
   result.append(line);line='' if ch=='\n' else ch
  else:line+=ch
 if line:result.append(line)
 return result
def para(x,y,s,width=765,size=12,col=ink,leading=18):
 for line in wrap(s,width,size):text(x,y,line,size,col);y-=leading
 return y
def head(label):
 global page
 page+=1;c.setFillColor(ink);c.rect(0,PH-32,PW,32,fill=1,stroke=0)
 text(24,PH-21,'SpiRobs  ·  首件装配说明  /  v52 断电试配',11,white)
 c.setFont('CN',10);c.setFillColor(white);c.drawRightString(PW-24,PH-21,str(page))
 text(24,18,label,9,muted)
def end():c.showPage()
head('使用前阅读');c.bookmarkPage('cover');c.addOutlineEntry('使用说明','cover',0)
text(30,520,'逐步装配说明书',25);text(30,492,'四种配置共用工序，电机与臂长差异见后部图页。',14)
y=450
for p in [
 '先按目录选配置。橙色为本步零件，青色为已装零件，蓝色为腱线路径。局部剖视省略部分遮挡，胶垫与止动件详见总装，起始方向按正文。',
 '每页左侧显示建议起始位置，右侧显示到位关系。零件由手或工装托住，紧固或锁止后才能松手。带“需复核”的步骤应先排除阻挡。',
 '本册先讲短臂首件，后部仅列变型。换电机只替换基座与传动图，换臂长只替换臂体图。M2006 与 M3508 的基座、传动和电机步骤分别查对应图页，臂段按 544 mm 或 1000 mm 选择。',
 '坐标以总装为准，臂梢朝向为 +Z。各径向件按对应编号的孔轴操作。页面方向数值表示图示首件朝到位方向移动。',
 '断电操作。台架预装时使用软垫支撑，翻转基座和长臂时增加支撑。轴承与油封使用匹配压套，螺钉使用对应批头。',
 '本册为候选工序。几何抽样、工具和手部包络及局部重力释放计算不能证明真实手势、压装力、线束柔性和全部连续路径。未完成实物首件试装前，不可据此判定整机可装。',
 '电芯先装入支架，再从仓底装入。线头穿线盘孔打结并绕线，穿过导向和臂段后在梢端打结。预紧由后续伺服软件执行。',
 '已调整主动轮位置，仍须确认齿隙。请勿直接加工传动件。线径、结头保持力及压装配合须用实物确认。',
 ]:
 y=para(32,y,p,760,14,ink,22)-18
end()
head('整机总览');c.bookmarkPage('overview');c.addOutlineEntry('整机总览','overview',0)
text(30,525,'整机与基座总览',22)
overview=IM/'整机总览.png'
if overview.exists():c.drawImage(ImageReader(str(overview)),30,180,780,310,preserveAspectRatio=True,anchor='c')
para(30,145,'图为 M2006 / 544 mm 实体总装。橙色为臂体相关件，蓝色为腱线，青色为基座与传动等部件。图中包含包络件。',760,13,ink,19)
end()
for p in range(tocpages):
 head('详细目录');key='toc'+str(p);c.bookmarkPage(key);c.addOutlineEntry('详细目录 '+str(p+1),key,0)
 text(30,525,'详细目录  '+str(p+1)+' / '+str(tocpages),21)
 for j,(cfg,r,s) in enumerate(rows[p*20:(p+1)*20]):
  idx=p*20+j;yy=493-j*22;label=f'{idx+1:02d}  {s["scope"]}  ·  {s["title"]}'
  if cfg!=cfgs[0]:label='M3508 / 1000 变型  '+label
  text(35,yy,label,11);c.setFont('CN',11);c.setFillColor(teal);c.drawRightString(PW-35,yy,str(first+idx))
  c.linkRect('',f'step{idx}',(30,yy-4,PW-30,yy+13),relative=0,thickness=0)
 if p==0:
  text(35,45,f'使用说明  第 1 页     整机总览  第 2 页     检查边界  第 {first+len(rows)} 页     工具示例  第 {first+len(rows)+1} 页',11,teal)
  c.linkRect('','cover',(32,40,175,58),relative=0,thickness=0)
  c.linkRect('','overview',(180,40,320,58),relative=0,thickness=0)
  c.linkRect('','limits',(325,40,600,58),relative=0,thickness=0)
  c.linkRect('','tools',(601,40,800,58),relative=0,thickness=0)
 end()
lastscope=None
for idx,(cfg,r,s) in enumerate(rows):
 s=s.copy();i=r['number'];shortcfg=cfg==cfgs[0]
 if shortcfg and i in (21,22,23):s['scope']='空电气仓台架'
 scope=s['scope'];head('候选工序 · '+scope);key=f'step{idx}';c.bookmarkPage(key)
 if scope!=lastscope or idx==len(aud[cfgs[0]])-2:
  # Outline entries are flat chapters plus individual step bookmarks.
  lastscope=scope
 c.addOutlineEntry(f'{idx+1:02d} {s["title"]}'+(' · M3508 / 1000' if cfg!=cfgs[0] else ''),key,0)
 text(725,18,'返回本节目录',10,teal);c.linkRect('','toc'+str(idx//20),(722,12,817,32),relative=0,thickness=0)
 text(28,530,f'{idx+1:02d}  {s["title"]}',21)
 cfglabel='M2006 / 544 mm 代表图' if cfg==cfgs[0] else 'M3508 / 1000 mm 变型图'
 u=next((d['axis'] for d in r['details'] if 'axis' in d),None)
 if s['title']=='装桥接半箍':u=None
 if i==36:u=None
 if i==22:u=[0,0,1 if shortcfg else -1]
 if i==26:u=[0,0,1]
 if i in (14,15,17,18) or shortcfg and i in (21,22,23):u=None
 direction=('  ·  首件进场方向 ('+', '.join(f'{v:.1f}' for v in u)+')') if u else ''
 text(30,509,scope+'  ·  '+cfglabel+direction,10,muted)
 image=IM/cfg/(f'{r["number"]:02d}.png')
 if i==36:image=R/'试配_v46'/f'{i}.png'
 if i==22:image=R/'试配_v48'/(cfg+'.png')
 assert image.exists(), image
 if s['title']=='梢端穿线打结':
  for x,length in [(65,'544mm'),(440,'1000mm')]:
   c.drawImage(ImageReader(str(R/'试配_v51'/(length+'side.png'))),x,218,340,264,preserveAspectRatio=True,anchor='c')
   text(x+115,485,length+' 浅收合梢端',12)
 elif image.exists():c.drawImage(ImageReader(str(image)),30,216,780,278,preserveAspectRatio=True,anchor='c')
 else:text(30,370,'此变型图待生成，按对应通用工序核对。',14,orange)
 s=s.copy()
 if s['title'].startswith('安装臂段锁件'):
  no=s['title'][-2:];short=cfg==cfgs[0]
  item=(('90' if short else '100') if no=='01' else ('36' if short else '55'))
  s['action']=('从燕尾开放端沿孔轴插入直径 3、长 '+item+' mm 的打印锁销。' if no in ['01','03'] else ('先放 M2 方螺母，插入带头锁销并轻旋入扣。' if short else '沿孔轴插入长臂专用金属锁销 '+no+'，核对两端覆盖和防脱。'))
  s['hold']='托住接口两侧，孔道完全对正后手推，遇阻退出。'
 if cfg==cfgs[0]:
  for k in ['action','hold','check']:s[k]=s[k].replace('M3508 使用新增直径 5 mm 检修孔。','').replace('M3508 同时核对汇合底环。','')
 if i==22:
  s.update(action=('C610 在装电芯前从空仓底部沿 +Z 上推。M3508 跳过本步。' if shortcfg else 'C620 在装电机前从电机板上方沿 −Z 下滑。左板两路、右板一路。')+'对准两侧槽，线尾避开弹片，逐路推至止挡。',hold='托稳打印件，按压板边。弹片未回弹就退出，禁止强压元件。',check='轻拉确认不脱出。拆卸时断电，将入口中央弹片压向背板，沿原路反向抽出。')
 if i==18:s.update(action='沿底盖限位边先干配。BMS 自 +Y 侧送入，理想二极管板自 +X 侧，PD 自 −Y 侧。对应胶垫 01、02、08，均放在板下。',hold='底盖独立平放。先确认背面平整，预留离型纸拉片。',check='板卡就位后逐一贴合，不能压住端子。')
 if i==14:s.update(action='底盖开放，稳压、UPS 和降压板从上方沿 −Z 落位。胶垫 06、07 贴各自 −X 面，03 贴降压板 +X 面。',hold='贴近支撑台，先检查新增限位边与端子、焊点及线束的距离。',check='线尾留在板侧，绝缘垫不遮挡元件。')
 if i==15:s.update(action='主控下边缘对准两个托台，背面 −X 两边放 04、05 胶垫，沿 −Z 落入底盖载架后贴合。',hold='托住板边，核实插口方向。',check='检查贴合、插拔和连接器净空。')
 if i==19:s['action']='底盖连同全部板卡沿 +Z 托入。电芯主线与采样线留在固定侧，逐步收回余线，遇阻立即退出。'
 if i==26:s['action']='保持两片贴合，三颗螺钉先对孔。整组入座后从下方沿 +Z 交替紧固。'
 if i==36:s['title']='安装内侧轴承及轮毂止动件';s['check']='轴承就位再撤托具。每路两轮各装 M3×8 平端紧定螺钉，转至检修孔对齐，细端 Ø2.4 长 6 mm，后杆 Ø3.5。抵 D 面，手转检查。'
 if i==45 and not shortcfg:s['check']='完成外轴筒台架预装后，先按通用“固定线头并绕线”操作，再装挡圈。'
 if i==43:s['action']='确认已绕线，外轴筒已预装。两侧逐片放入半环，立即接下一步套入轴筒。'
 if s['title']=='梢端穿线打结':
  s.update(action='三根腱线分别沿对应的 0.8 mm 斜孔逐节穿出，从末节浅收合面上的三个独立孔分别出线并打止挡结。不要将相邻两节绑在一起。',hold='托住末节，使用 0.5 mm 样线先试穿。逐孔查看堵塞、毛刺及层间开裂。',check='轻拉检查止挡结不回穿，关节能弯曲。检查斜面孔缘是否开裂，未验证结头承载能力。')
 y=194
 for label,content in [('操作',s['action']),('支撑与工具',s['hold']),('到位检查',s['check'])]:
  y=para(30,y,label+'  '+content,780,11,ink,15)-5
 f={} if i==22 else flags(r)
 if scope=='传动' or s['title'] in ('固定半箍','固定桥臂','定位臂根螺母和销','安装下罩板','安装 M28 前装母座'):
  para(30,max(43,y-2),'试装前查阅制作须知。图示为分解位置，托具和工具空间需实物复核。',780,10,orange,13)
 elif any(f.values()):
  msg='需复核  '
  for k,label in [('path_hits','进场'),('tool_hits','工具'),('hand_hits','握持'),('errors','计算异常')]:
   if f[k]:msg+=label+' '
  msg+='。'
  for d in r['details']:
   if d.get('path_hits'):
    other=next(iter(d['path_hits'])).split(' / ')[-1];msg+='进场疑点涉及'+labels[cfg].get(other,other)+'。';break
   if d.get('tool_hits') or d.get('hand_hits'):
    h=d.get('tool_hits') or d.get('hand_hits');other=h[0][0];msg+='空间疑点涉及'+labels[cfg].get(other,other)+'。';break
  msg+='沿用前版风险提示，排除阻挡后再继续。'
  para(30,max(43,y-2),msg,780,10,orange,13)
 else:para(30,max(43,y-2),'请确认支撑、工具空间和实物配合后操作。',780,10,teal,13)
 end()
head('配置与检查边界');c.bookmarkPage('limits');c.addOutlineEntry('配置与检查边界','limits',0)
text(30,525,'配置与检查边界',22);y=485
for cfg in aud:
 rr=aud[cfg];n=sum(warn(r) for r in rr)
 y=para(32,y,f'{cfg}  ·  {len(rr)} 个工序，按标题选择电机及臂长变型，疑点见制作须知。',760,14,ink,21)-10
for p in [
 '进场按刚体平移离散采样，板卡和部分硬件为包络，轴及齿轮为试配模型。对已有的名义交叠仅记录移动后新增交叠。转动进场、齿面啮合、柔性穿线与真实工具型号未完成验证。',
 '工具按直杆、手柄和握持包络估算。重力采用短时刚体释放和邻近水平接触面近似，忽略摩擦、卡扣、螺纹和手部约束。无支撑或未锁紧时保持托持。',
 'M28 与全部底盖板卡先在开放台架安装，再将底盖组件从底部入座。径向接口套在核心组件入座后安装。传动组与紧固工具仍有待复核的阻挡，须先核对制作须知。']:
 y=para(32,y,p,760,12,ink,18)-12
end()
head('工具与握持');c.bookmarkPage('tools');c.addOutlineEntry('工具与握持包络示例','tools',0)
text(30,525,'轴封载架紧固工具空间示例',21)
toolimg=IM/'工具包络示例.png'
if toolimg.exists():c.drawImage(ImageReader(str(toolimg)),30,170,780,330,preserveAspectRatio=True,anchor='c')
para(30,145,'橙色为螺钉，紫色为估算批杆与手柄，浅蓝色为握持包络，青色为局部结构。检查批杆能否沿孔轴进入，并为手柄和握持留出空间。实际工具尺寸、手型和反持方式需现场确认。',760,13,ink,20)
end();c.save()
print(dest,'页数',page,'工序图',len(rows))



