from paper import *
from chapters import content
from order import build,PRINT
from math import ceil
import insets
ALBUM=TMP/'stepbook';FILE=PRINT/'装配说明书.pdf'
def brochure():
 f=Sheet(FILE,'螺旋柔性机械臂 · 装配说明书','SPIRAL ROBOTS   /   59     断电首件装配')
 models=CONFIGS
 data={cfg:content(cfg) for cfg in models}
 rows={cfg:{r['code']:r for r in build(cfg)} for cfg in models}
 blocks=[]
 names=['A  框架与臂根接收座','B  伞齿传动与轴封','C  光筒线盘与绕线','D  M2006 与 C610','D  M3508 与 C620','E  一体电气仓','F  底盖、插座与板卡','G  臂根与导向','H  544 mm 短臂','H  1000 mm 长臂','J  罩板与收尾']
 for i,(ch,idx) in enumerate(zip('ABCDDEFGHHJ',[0,0,0,0,1,0,0,0,0,1,0])):
  cfg=models[idx]
  block=[]
  for k,r in rows[cfg].items():
   if not k.startswith(ch):continue
   key=k+('L' if idx else '')
   block.append(dict(row=r,cfg=cfg,desc=data[cfg][k],key=key,block=names[i],order=i))
   more=insets.info(cfg,k)
   if more:
    code=k+'P';detail=dict(r,code=code,title=more[0])
    block.append(dict(row=detail,cfg=cfg,desc=more[1:],key=code+('L' if idx else ''),block=names[i],order=i,supplement=True))
  blocks.append(block)
 items=sum(blocks,[])
 per=32;tocn=ceil(len(items)/per);first=5+tocn
 for j,t in enumerate(items):t['p']=first+j
 pages={t['key']:t['p']for t in items}
 last=first+len(items)
 f.start('title','封面')
 f.rect(0,0,W,H,faint);f.rect(0,0,340,H,ink)
 f.label(32,55,'SPIRAL  /  ROBOTS',15,'#78d9c6','eng')
 f.label(32,128,'螺旋柔性机械臂',32,white,'bold')
 f.label(32,179,'首件装配说明书',29,white,'bold')
 f.rule(32,206,258,'#63858a',.85)
 f.label(32,248,'01    M2006  +  C610',15,white,'bold')
 f.label(71,273,'544 mm   /   四段柔性臂',12,'#b1dbd9')
 f.label(32,319,'02    M3508  +  C620',15,white,'bold')
 f.label(71,344,'1000 mm   /   五段柔性臂',12,'#b1dbd9')
 f.label(32,414,'装配步骤与逐步总览',14.2,white,'bold')
 f.label(32,441,'断电试装版    ·    共用工序只做一次',11.6,'#c0d6d9')
 f.jump('index',32,486,132,'打开详细目录',white,teal)
 f.label(32,H-30,'V59     /     模块化样机',10.6,'#94b4bd','bold')
 for i,cfg in enumerate(models):
  ht=336 if i==0 else 498;x=365+220*i
  f.image(TMP/(cfg+'full.png'),x,530-ht,208,ht)
  f.label(x+104,557,'544 mm' if i==0 else '1000 mm',12.8,ink,'eng','center')
 f.start('index','目录与路线',tag='装配说明书    /    目录与路线',extra='点击章节或页码跳转')
 f.label(28,79,'先选一条路线',24,ink,'bold')
 f.label(28,105,'A、B、C、E、F、G、J 为共用工序。D 和 H 按选定型号各做一组。',12.5,muted)
 for i,cap in enumerate(['首件    M2006  +  C610  /  544 mm','长臂    M3508  +  C620  /  1000 mm']):
  x=27+402*i;f.rect(x,127,387,79,pale if i==0 else faint,r=6);f.label(x+15,153,cap,14.2,ink,'bold')
  for j,(key,tt) in enumerate([('A01','起点 A01'),('D01' if i==0 else 'D01L','电机 D01'),('H01' if i==0 else 'H01L','臂段 H01')]):
   f.jump(key,x+14+121*j,168,112,tt+'   '+str(pages[key]))
 for j,(target,txt) in enumerate([('prep','读图与工具'),('sequence','逐步总览'),('toc1','全部步骤'),('done','收尾与回拆')]):
  f.jump(target,28+j*199,220,187,txt,pale,teal)
 for i,b in enumerate(blocks):
  col=i//6;row=i%6;x=28+399*col;y=276+row*42
  f.label(x,y,b[0]['block'],12,ink,'bold')
  f.label(x+365,y,str(b[0]['p'])+'  –  '+str(b[-1]['p']),11,teal,'eng','right')
  f.link(b[0]['key'],x,y-21,373,34);f.rule(x,y+11,370)
 f.label(427,486,'收尾    断电检查与检修顺序',12,ink,'bold')
 f.label(792,486,last,11,teal,'eng','right');f.link('done',427,465,374,34);f.rule(427,497,370)
 f.label(28,534,'读完共用章节后，按绿色跳转按钮选择分支。封面模型按各自版面缩放，尺寸以模型为准。',10.7,muted)
 f.foot(('prep','下一页    读图与工具'))
 f.start('prep','开工前与读图',tag='装配说明书    /    准备',extra='全程断电')
 f.label(27,78,'零件如何进入，靠什么托住',22.5,ink,'bold')
 f.image(TMP/(models[0]+'trans.png'),27,101,220,409)
 notes=[
 ('方向','以臂梢为上、底盖为下。图中会转动相机或剖开遮挡件。每条传动的外侧均指线盘和外轴筒一端，内侧指另一端的轴承端盖。'),
 ('读图','橙色为本步零件，金色常表示螺母、线根或垫片，蓝绿色是已有件。箭头表示入位方向。右侧小图显示当前台架或主机的累计结果。'),
 ('重复件','图中放大一个典型工位。带数量的步骤要把其余同类件全部装上。左右板先独立作业。独立预装的部件只在合装步骤进入主机。'),
 ('台架','准备开口台架、软夹、平托或升降托、细镊子、长内六角批杆、薄壁套筒、外挡圈钳和对应压套。长臂用两处以上软托。'),
 ('配合','先装一条传动。打印孔先清理，按清单完成螺纹和压配面。螺钉头形和长度都要核对。遇到错位、顶底或卡死，退回上一步。'),
 ('边界','电芯使用无电占位件。板卡、接口与线束按到货件复核。书中只说明机械安装，未定义接电、带载和水下运行条件。')]
 for i,(t,b) in enumerate(notes):
  y=112+i*73
  f.label(252,y,t,13,teal,'bold')
  f.para(316,y,b,480,11.7,17,n=3);f.rule(252,y+49,554)
 f.label(139,532,'单路传动的相对位置',10.5,muted,'normal','center')
 f.foot(('sequence','下一页    逐步总览'), 'index')
 f.start('sequence','逐步总览',tag='装配说明书    /    逐步总览',extra='主机与分台预装相互衔接')
 f.label(26,74,'从开架到整机',22,ink,'bold')
 for i,(k,txt) in enumerate([('A02','上下扇区'),('A12','接收座'),('B17','三路传动'),('C10','绕线及外轴筒'),('D09','电机分台合板'),('D14','电机入框'),('E07','仓体就位'),('F14','底盖合仓'),('G08','第一臂段'),('H09','短臂梢端'),('H09L','长臂梢端'),('J13','封罩完成')]):
  cfg=models[1] if k.endswith('L') else models[0];x=27+(i%4)*199;y=91+int(i/4)*146
  f.rect(x,y,190,110,faint,r=3)
  f.image(ALBUM/cfg/(k.rstrip('L')+'_3.png'),x,y+2,190,106)
  f.label(x,y+127,k.rstrip('L'),10.6,teal,'eng');f.label(x+31,y+127,txt,10.6,ink,'bold')
  f.label(x+186,y+127,pages[k],10,muted,'eng','right');f.link(k,x,y,190,134)
 f.label(28,542,'缩略图可点击。短臂和长臂二选一。共用图以 M2006 为例，电机板和臂段见对应分支。',10.5,muted)
 f.foot(('toc1','下一页    全部步骤目录'),'prep')
 for j in range(tocn):
  f.start('toc'+str(j+1),'详细目录 '+str(j+1),tag='装配说明书    /    全部步骤',extra=f'详细目录   {j+1} / {tocn}')
  f.label(27,75,'详细目录',21,ink,'bold')
  for z in range(tocn):f.jump('toc'+str(z+1),W-345+63*z,53,55,str(z+1),teal if j==z else pale,white if j==z else teal)
  for i,t in enumerate(items[j*per:(j+1)*per]):
   x=27+(i//16)*402;y=106+(i%16)*27.5
   r=t['row'];var=t['cfg']==models[1];code=r['code']
   if i%2==0:f.rect(x,y-16,384,25,faint)
   name=(('3508   ' if var else '2006   ') if code[0]=='D' else ('长臂   ' if var else '短臂   ') if code[0]=='H' else '')+r['title']
   f.label(x+6,y,code,10.4,orange if var else teal,'eng')
   f.label(x+54,y,name,11.2,ink,limit=277);f.label(x+376,y,t['p'],10.7,teal,'eng','right')
   f.link(t['key'],x,y-16,385,26)
  f.foot(('toc'+str(j+2),'下一页    详细目录') if j+1<tocn else ('A01','开始装配    A01'),('toc'+str(j)) if j>0 else 'sequence')
 for i,t in enumerate(items):
  cfg=t['cfg'];var=cfg==models[1];r=t['row'];k=r['code'];file=ALBUM/cfg;label=t['block'];key=t['key']
  isfirst=t==blocks[t['order']][0]
  which=(('M3508   /   C620' if var else 'M2006   /   C610') if k[0]=='D' else ('1000 mm' if var else '544 mm') if k[0]=='H' else '两种机型共用')
  f.start(key,(label+'    '+k+' '+r['title']) if isfirst else k+'   '+r['title'],0 if isfirst else 1,tag=label,extra=which)
  assert t['p']==f.no
  if t.get('supplement'):
   nxt=(items[i+1]['key'],'下一步    '+items[i+1]['row']['code']+'    '+items[i+1]['row']['title'])
   insets.render(f,t['desc'],key,k,r['title'],nxt,items[i-1]['key'])
   continue
  f.label(27,78,k,23,teal,'eng')
  f.label(124 if k=='B12P' else 111,78,r['title'],21,ink,'bold',limit=517)
  tag=r['bench'];f.label(W-27,76,('台架    '+tag if tag!='主机' else '主机装配'),12,teal,'bold','right')
  mat,action,hold,check=t['desc']
  f.label(28,105,'本步取件',11,orange,'bold')
  f.label(100,105,mat,12.,ink,'bold',limit=684)
  for col in range(2):
   x=27+310*col;f.rect(x,122,302,249,faint)
   f.image(file/(k+'_'+str(col+1)+'.png'),x,123,302,247)
   texts=['入位方向','就位局部']
   if r['mode']=='bench':texts=['正面与外形','翻面识别']
   if k=='C00':texts=['小孔入口','另一侧留短线头']
   if k=='C04':texts=['沿筒面排线','从盘底引向臂根']
   if k=='H09':texts=['浅收合梢段','三条线分别出孔']
   if k.startswith('J') and int(k[1:])>1 and int(k[1:])%2==1:texts=['先装下孔','再装上孔']
   if k in ['A12','D10','D11','D13','E07','F14','G08']:texts=['全部位置','单处放大']
   f.rect(x+6,128,26,20,teal,r=2);f.label(x+19,142,str(col+1),10.5,white,'eng','center')
   f.label(x+151,389,texts[col],10.7,muted,'bold','center')
  x=647;f.rect(x,122,168,249,faint)
  f.image(file/(k+'_3.png'),x+1,138,166,139)
  f.rule(x+10,289,148)
  f.label(x+84,312,'累计装配',11.8,teal,'bold','center')
  f.label(x+84,336,'本台已装  '+str(len(r['prev'])+len(r['now']))+'  组',10.2,ink,'normal','center')
  f.label(x+84,356,'当前台架' if tag!='主机' else '整机视图',9.7,muted,'normal','center')
  f.label(x+84,389,'同色件按数量重复',10.2,muted,'normal','center')
  f.rule(27,404,W-54)
  for z,(title,body) in enumerate([('装入',action),('托持与工具',hold),('放手前确认',check)]):
   x=28+266*z;f.label(x,430,title,13.2,teal if z!=2 else orange,'bold')
   f.para(x,453,body,246,12.1,18.5,ink,n=5)
  prev=items[i-1]['key'] if i else 'toc1'
  nxt=(items[i+1]['key'],'下一步    '+items[i+1]['row']['code']+'    '+items[i+1]['row']['title']) if i+1<len(items) else ('done','断电收尾与检修')
  if k=='C10' or k=='G08':
   c='D01' if k=='C10' else 'H01';opts=['M2006','M3508'] if k=='C10' else ['544 mm','1000 mm']
   for j,op in enumerate(opts):
    f.jump(c+('L' if j else ''),W-266+j*122,86,117,'转到 '+op)
   nxt=('index','按本页右上方按钮选择模块')
  if k=='D14':nxt=('E01','跳至共用步骤    E01    支承电芯托架')
  if k=='H09':nxt=('J01','跳至共用步骤    J01    扣合下罩板')
  if k=='D01':prev='C10'
  if k=='H01':prev='G08'
  if k in ['E01','J01']:prev='index'
  f.foot(nxt,prev)
 f.start('done','断电收尾与检修',tag='装配说明书    /    收尾',extra='确认装配完整后再进入独立调试流程')
 f.label(27,80,'完成装配后，先逐路手转',22,ink,'bold')
 checks=[
 ('01','核对紧固件','每片上罩板两枚，下罩板只靠卡持。拆下罩板见 J01P。取完工装、夹片、临时胶带和仓内余料。手扶底部确认接收座、仓筒和板架不会滑落。'),
 ('02','逐路看传动','在支撑臂体的条件下，缓慢拨动一路线盘，观察同路伞齿和电机输出轴。阻力突变或有刮擦时退回 B、C、D 章检查。'),
 ('03','顺线到梢端','轻轻收放每一路，核对同号导向孔和梢端结头。最大放线时仍留安全圈，线不爬边。后续预紧由伺服软件执行。'),
 ('04','检查线根','保持断电。确认所有插头锁止、线束不承力、卡扣不顶住开关，母座外部插头可插拔。电气包络不提供接线定义。'),
 ('05','检修电调','先断开外接线，拆对应罩板，标记并解除线束牵制。若电调无法沿原路径抽出，先托住仓筒与电机板，再逆序卸仓和拆板。'),
 ('06','拆柔性臂','先支承臂体并释放腱线张力。逐段退出锁件，先解开梢端结并标记线序。短臂接口 02 松开带头销后收好方螺母。')]
 for j,(num,a,b)in enumerate(checks):
  y=118+69*j;f.label(30,y,num,13.5,orange,'eng');f.label(76,y,a,13.2,teal,'bold')
  f.para(209,y,b,588,12.,18,n=3);f.rule(27,y+43,W-54)
 f.label(28,539,'按需回到对应章节。对电机扭矩、密封、续航和负载的判断另行进行。',11.,muted)
 f.foot(('index','回到目录'),'J13')
 assert last==f.no;f.save()
 write(LOG/'装配书目录与工序.json',dict(页数=f.no,目录=pages,排版告警=f.errors,缺字=sorted(f.missing),分支=[dict(程序=cfg,步骤=[r['code'] for r in rows[cfg].values()]) for cfg in models]))
if __name__=='__main__':brochure()
