from geom import *
import itertools
P0=D/'P0复查'
URL={"m6":"https://cdn-hz.robomaster.com/tem/RM%20M2006%20P36%E7%9B%B4%E6%B5%81%E6%97%A0%E5%88%B7%E5%87%8F%E9%80%9F%E7%94%B5%E6%9C%BA%E4%BD%BF%E7%94%A8%E8%AF%B4%E6%98%8E%20%E5%8F%91%E5%B8%83%E7%89%88.pdf","m8":"https://cdn-hz.robomaster.com/robomasters/public/document/RoboMaster%20M3508%20P19%20Brushless%20DC%20Gear%20Motor.pdf","c8":"https://cdn-hz.robomaster.com/robomasters/public/document/RoboMaster%20C620%20Brushless%20DC%20Motor%20Speed%20Controller%20V1.01.pdf","mol":"https://www.molicel.com/wp-content/uploads/INR21700P42A_1.7_Product-Data-Sheet-of-INR-21700-P42A-80092.pdf","adi":"https://www.analog.com/en/resources/analog-dialogue/articles/2023/10/25/17/31/integrated-ideal-diode-source-selector.html","ti":"https://www.ti.com/lit/an/slla270/slla270.pdf#page=5","ti2":"https://www.ti.com/lit/an/slla486c/slla486c.pdf#page=5","st":"https://www.st.com/resource/en/datasheet/stm32f407vg.pdf#page=1"}
def initial():
 return {CONFIGS[0]:dict(额定输入电流=3.,转矩=1.,额定转速=416.,空载电流=.60),CONFIGS[1]:dict(额定输入电流=10.,转矩=3.,额定转速=469.,空载电流=.78)}
def circuit(voc,W,eff,R):
 # Compare the high-voltage root only. A mathematical root is not a permissible battery operating point.
 watts=W/eff
 discr=voc*voc-4*R*watts
 if discr<0:return dict(状态='该等效内阻下无稳态交点')
 a=2*watts/(voc+math.sqrt(discr))
 v=voc-a*R
 assert abs(a*v-watts)<1.e-6 and abs(a*v+a*a*R-a*voc)<1.e-6
 return dict(状态='仅数学交点',端压=round(v,4),电流=round(a,3),串联损耗=round(a*a*R,3),超过假设40A=a>40.,低于12V敏感性点=v<12.,超过示例电芯45A=a>45.)
def loadline(params):
 detail=[];curves=[]
 for n,V,eta,aux in itertools.product(range(1,4),[12.,14.4,16.8],[.85,.90,.95],[0.,10.,20.]):
  W=n*params['额定输入电流']*24.+aux
  a=W/(eta*V)
  detail.append(dict(额定同时路数=n,变换器输入端压=V,效率=eta,辅助负载=aux,总输出瓦=W,输出电流=round(W/24,3),要求输入电流=round(a,3),变换损耗瓦=round(W*(1/eta-1),3),输出对360W余量=360.-W,输入对40A余量=round(40.-a,3),按1点2倍的输出要求瓦=round(1.2*W,2)))
 for n,V,eta,aux,R in itertools.product([1,2,3],[12.,14.4,16.8],[.85,.9,.95],[0.,10.,20.],[.0,.032,.064,.074,.094]):
  w=n*params['额定输入电流']*24+aux
  curves.append(dict(额定同时路数=n,开路电压=V,效率=eta,辅助负载=aux,总串联欧姆=R,**circuit(V,w,eta,R)))
 return detail,curves
def can(cfg):
 path=read(P0/(cfg+'总线束路径.json'))
 q=read(P0/(cfg+'总线束实体复核.json'))['线束'];d={}
 for i in '123':
  k='CAN主控'+i
  upper=max(v['长度']for n,v in q.items() if n.startswith('C610通信'+i)or n=='C620信号'+i)
  end=path[k]['中心线'][-1]
  hp=[v['中心线'][-1] for n,v in path.items() if n.startswith('C610通信'+i) or n=='C620信号'+i]
  bridgelength=max(float(np.linalg.norm(np.array(p)-end))for p in hp)
  d[i]=dict(上支毫米=upper,下支毫米=q[k]['长度'],中接包络端面跨度=round(bridgelength,2),走线总长毫米=round(q[k]['长度']+upper+bridgelength,2),板端坐标=path[k]['中心线'][0])
  assert d[i]['走线总长毫米']>300.
 s=np.linalg.norm(np.array(d['1']['板端坐标'])-d['2']['板端坐标'])
 candidates=[]
 for a,b,c in [(1,2,3),(1,3,2),(2,3,1)]:
  x,y,p=[d[str(i)]for i in (a,b,c)]
  connector=float(np.linalg.norm(np.array(x['板端坐标'])-y['板端坐标']))
  candidates.append(dict(第一总线两端=[a,b],第二总线电调=c,两板端参考点间距=round(connector,4),第一干线参考长=round(x['走线总长毫米']+y['走线总长毫米']+connector,3),第二干线参考长=p['走线总长毫米']))
 best=min(candidates,key=lambda x:x['两板端参考点间距'])
 assert best['第一总线两端']==[1,2] and abs(float(s)-4.)<.05
 term=[]
 for bits in itertools.product([0,1],repeat=5):
  # Nodes in order: ESC1, CAN1 board tap, ESC2, CAN2 board end, ESC3.
  l=sum(bits[:3]);r=sum(bits[3:])
  term.append(dict(开关=bits,一侧欧姆=120/l if l else None,二侧欧姆=120/r if r else None,位置符合=bits==(1,0,1,1,1)))
 assert sum(t['位置符合']for t in term)==1
 return dict(每路=d,候选=candidates,建议=best,终端枚举=term)
def run():
 data=dict(规格=initial(),资料=URL,设计输入=dict(供电=24.,稳压候选瓦=360.,电池候选='4S1P',假设保护板安=40.,未定义='具体板卡、电芯、线材、温升和保护动作均未实测'))
 for cfg,params in initial().items():
  det,cur=loadline(params)
  dat=data[cfg]=dict(恒端压=det,电压下垂=cur,通信=can(cfg))
  samples=[o for o in det if o['额定同时路数']==3 and o['效率']==.90 and o['辅助负载']==10.]
  debug(cfg,'case',[(v['变换器输入端压'],v['要求输入电流'])for v in samples])
  params['额定输出机械瓦每路']=round(params['转矩']*params['额定转速']*math.pi/30.,3)
  params['三路额定瓦']=params['额定输入电流']*72.
  params['三路空载转速输入瓦']=round(params['空载电流']*72.,2)
  dat['串联通路损耗']=[dict(直流安=a,回路毫欧=m,压降伏=round(a*m*.001,4),发热瓦=round(a*a*m*.001,4))for a,m in itertools.product([9.,15.,20.,30.,40.,60.],[1,2,5,10,20])]
  assert len(det)==81 and len(cur)==405
  assert (samples[0]['要求输入电流']>40.)==(cfg==CONFIGS[1])
  assert (params['三路额定瓦']>360.)==(cfg==CONFIGS[1])
  debug('CAN',dat['通信']['建议'])
  debug([q for q in cur if q['额定同时路数']==3 and q['效率']==.9 and q['辅助负载']==10. and q['开路电压']==14.4 and q['总串联欧姆']==.074])
 write(P0/'供电和通信参数复算.json',data)
if __name__=='__main__':run()
