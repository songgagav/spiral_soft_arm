from fullwire import *
def record():
 cfg=CONFIGS[0];P=final(cfg);C,W=combine(cfg)
 shell={k:v for k,v in P.items()if isfixed(k)}
 lid={k:v for k,v in P.items()if k not in shell and k.startswith(('v24_','v25_','v27_STM','M12','m28','pad_','cabinet_lid'))}
 basew={k:v for k,v in W.items()if k.startswith(('母线','CAN主控','M12','M28','保护板','PD至','电源板','UPS','降压'))}
 bank={k:(CADwire(v['p']),v['r'])for k,v in basew.items()}
 B={n:box(v)for n,v in {**shell,**lid,**{k:t for k,(t,r)in bank.items()}}.items()}
 states=read(TMP/'底盖降落线样.json');rep={};prev={};rr=[]
 for tag,lines in states.items():
  drop,pull=map(int,tag.split('_'))
  sock=sockets(0,pull);pr=sockets(drop,pull)
  item=rep[tag]=dict(线样={},插接件={},工具={})
  wires={}
  for k,v in lines.items():
   r=v['r'];q=np.array(v['p'])
   a=CADwire(q);b=a.translate(tuple(drop*ez));wires[k]=a,r
   bs=box(a);bl=box(b)
   g={}
   for n,s in shell.items():
    if overlap(bs,B[n],r+5.):g[n]=a.distance(s)-r
   for n,s in lid.items():
    if overlap(bl,B[n],r+5.):g[n]=b.distance(s)-r
   for n,s in sock.items():
    t=endtrim(q+drop*ez,r,False,True) if n.startswith(k) else b
    g[n]=t.distance(s)-r
   for n,(c,w)in bank.items():
    if overlap(bl,B[n],r+w+4.):g[n]=b.distance(c)-r-w
   for n,(c,w) in wires.items():
    if k!=n:g[n]=a.distance(c)-r-w
   diff=normrows(q-prev[k]).max() if k in prev else 0.
   prev[k]=q
   j=min(g,key=g.get);row=item['线样'][k]=dict(长度=round(length(q),3),最小半径估计=v['z']['minR'],相邻帧最大点位变化=round(float(diff),3),最近对象=j,净距=round(g[j],4),近邻={k1:round(y,4)for k1,y in g.items() if y<1.50})
   if row['净距']<0:debug(tag,k,row['近邻'])
   rr.append(row['净距'])
  for n,s in sock.items():
   stat=sweepcheck(s,lid,B);other=sweepcheck(pr[n],shell,B)
   for k,(w,r)in bank.items():
    if overlap(box(s),B[k],r+.2):
     gap=w.distance(s)-r
     if gap<0:stat[k]=round(gap,3)
   item['插接件'][n]={**stat,**other}
   if stat or other:debug(tag,n,stat,other)
  if drop==52:
   for k,(wire,r)in wires.items():
    c,d=socket(k,drop,pull)
    for sign in [-1,1]:
     o=c+sign*(.5*d[0]+3.35)*ex
     tool=cyl(o,ey,3.,97.)
     h=sweepcheck(tool,shell,B);j=tool.translate(tuple(drop*ez));h.update(sweepcheck(j,lid,B))
     for n,(w,t)in bank.items():
      if overlap(box(j),B[n],t+.2):
       g=w.distance(j)-t
       if g<0:h[n]=round(g,3)
     for n,(w,t)in wires.items():
      g=w.distance(tool)-t
      if g<0:h[n]=round(g,3)
     item['工具'][k+str(sign)]=h
     if h:debug('tool',tag,k,sign,h)
  write(P0/'电池软线与降盖拔插.json',rep)
  debug(tag,'%.3f'%min(x['净距']for x in item['线样'].values()))
 debug('min',min(rr))
if __name__=='__main__':record()
