from pathlib import Path
from docx import Document
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import fitz,zipfile,re
from PIL import Image
o=Path('试配_v52/制作')
pdfmetrics.registerFont(TTFont('cn','C:/Windows/Fonts/simhei.ttf'))
c=Canvas(str(o/'硬件与制造清单.pdf'),pagesize=(595,842));c.setTitle('四配置 | 硬件与制造清单')
def txt(x,y,s,z=10,col='#18374a'):
 c.setFillColor(col);c.setFont('cn',z);c.drawString(x,y,s)
num=0
def page(title):
 global num,y
 if num:c.showPage()
 num+=1;txt(33,800,'SpiRobs    /    四配置模块选件表                                               v52    /    %02d'%num,11,'#167269')
 txt(33,754,title,21);txt(33,28,'断电试配用    /    数量依次为 2006短、2006长、3508短、3508长。尺寸单位为 mm。',10)
 y=710
def lines(v,w):
 a=''
 for k in v.replace('Ø','直径 '):
  if pdfmetrics.stringWidth(a+k,'cn',10)>w:yield a;a=''
  a+=k
 yield a
def row(name,n,v):
 global y
 ls=[list(lines(str(k),w)) for k,w in zip((name,n,v),(135,103,277))]
 h=max(map(len,ls))*14+13
 if y-h<48:page(title+'   续');row('部件','数量','规格与处理')
 c.setStrokeColorRGB(.77,.84,.86);c.line(33,y,562,y)
 for x,l in zip([35,177,285],ls):
  for i,a in enumerate(l):txt(x,y-16-14*i,a,10,'#167269' if x==177 or name=='部件' else '#18374a')
 y-=h
fix={'驱动侧轴封套':'CNC 一体迷宫环载架，油封单独外购。','带挡圈捕获套的外轴筒':'外购匹配件或 CNC。外侧隔环单独安装。','电机':'按电机模块选 M2006 P36 或 M3508 P19。','第二接口带头锁销':'仅短臂。金属带头销配 M2 方螺母。','燕尾锁件 01':'打印。直径 3，短臂长 90，长臂长 100。','燕尾锁件 03':'打印。直径 3，短臂长 36，长臂长 55。','燕尾锁件 02':'长臂专用金属圆销，按接口 02 模型选购或 CNC。','燕尾锁件 04':'长臂专用金属圆销，按接口 04 模型选购或 CNC。','外侧阶梯隔环':'外购或 CNC，核对轴向间隙。','内轴承定位套':'金属件外购或 CNC，核对内外径及同轴度。','连续腱线':'每路一根。直径 0.5 UHMWPE 候选。留足安全圈和两端结头，穿完再裁线。','线盘驱动销':'直径 2.5，长 19。核对销尾与线头避让。','防压套':'金属套，外购或 CNC，核对六件等高。','电机板左片':'打印。保留下搭舌，已取消板框定位销孔。','电机板右片':'打印。上搭板与左片贴合，螺钉交替带紧。'}
for n in ['主动伞齿轮','从动伞齿轮','输入轴','输出轴']:fix[n]='D 形接口断电试配模型，工作件暂缓加工。'
doc=Document(next(Path('SpiRobs_首件候选_v38/06_硬件清单').glob('基准*.docx')))
for t,title in zip(doc.tables,['壳体、臂段与辅材','传动、锁件与紧固件','电气与接插件']):
 page(title);row('部件','两电机各短 / 长','规格与处理')
 for r in t.rows[1:]:
  n,*q,v=[c.text for c in r.cells]
  if n in ['绝缘垫柱','M2×6 电调螺钉','M2×8 电调螺钉','Ø2×8 定位销','驱动侧迷宫环']:continue
  if n in ['C610 电调','C620 电调']:v='一体滑槽固定，核对板边、散热与接头。'
  v=fix.get(n,v).replace('；','。').replace('选对应机型及臂长模型，按排盘材料打印。接口公差须试装确认。','按对应模块打印，核对配合。')
  row(n,' / '.join(q),v)
page('新增试配件与工具')
row('部件','单机数量','规格与处理')
row('轮毂平端紧定螺钉','6','M3×0.5×8。区别于罩板螺钉。模型孔为大径示意，严禁按该直径钻攻丝底孔。')
row('绝缘双面胶垫','8','厚 1。按零件模型 01 至 08 顺序，尺寸 40×10、20×10、30×10、60×6 两片、70×10 两片、30×10。断电试配，粘接保持力待测。')
row('阶梯批杆','1','前端外径不超过 2.4，长 6，后杆外径不超过 3.5。按实际螺钉选型。')
page('M2006 首件选料')
row('模块','选择','制作范围')
row('基座与电气','通用一套','新版底盖已并入九处托台和限位边，八片绝缘胶垫仍保留。')
row('电机','M2006 一套','三台电机、三路 C610。按表第一数量列选料。')
row('臂长','544 mm 一套','含四段 TPU、对应燕尾锁件及横放锁销盘。')
row('试片','两盘','与整机件分开，先检查胶垫贴合、导轨回弹、孔座和梢端通孔。')
c.save()