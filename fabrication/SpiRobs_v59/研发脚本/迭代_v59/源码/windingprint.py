from cordprint import *
def radial(q,xlo,xhi,y0,z0,rad):
 lines=q[(q[:,4]>z0-4.) & (q[:,4]<z0+4.) & (np.maximum(q[:,0],q[:,2])>=xlo) & (np.minimum(q[:,0],q[:,2])<=xhi)]
 a=lines[:,0];d=lines[:,2]-a;v=lines[:,3]-lines[:,1];p=lines[:,1]
 adj=np.where(np.abs(d)<1e-7,1.,d)
 start=np.maximum(0.,np.minimum((xlo-a)/adj,(xhi-a)/adj))
 stop=np.minimum(1.,np.maximum((xlo-a)/adj,(xhi-a)/adj))
 start[abs(d)<1e-7]=0.;stop[abs(d)<1e-7]=1.
 y1=p+start*v;y2=p+stop*v
 delta=np.maximum(np.minimum(y1,y2)-y0,y0-np.maximum(y1,y2))
 center=lines[:,4]-.5*lines[:,5]
 # Rectangular bead and rounded-ends bead approximations bracket the cross-section.
 w=lines[:,6];h=lines[:,5]
 e=np.hypot(np.maximum(0.,delta-.5*w),np.maximum(0.,np.abs(center-z0)-.5*h))-rad
 re=np.hypot(np.maximum(0.,delta-.5*(w-h)),np.abs(center-z0))-.5*h-rad
 rec={}
 for typ,b in [('本体',lines[:,7]!=1),('支撑',lines[:,7]==1)]:
  ix=np.where(b & (e<3.))[0]
  if not len(ix):continue
  j=ix[np.argmin(e[ix])]
  rec[typ]=dict(矩形料道余量=round(float(e[j]),4),圆边料道余量=round(float(re[ix].min()),4),位置=lines[j].astype(float).round(4).tolist(),疑点线段=int(sum(e[ix]<0.)))
 return rec
def test(p=dest):
 q=extrusion(np.fromfile(p/'0.gcode',np.uint8))
 res={}
 for i in range(3):
  x=144+39*i;y=230;z=3.5
  rec=res[f'线盘{i+1}']={}
  for name,dy,rad,L in [('穿线孔',-6.8,.25,7.8),('承力销孔',0.,1.25,10.15)]:
   result=radial(q,x-L,x+L,y+dy,z-(1.2 if name=='穿线孔'else 0.),rad);rec[name]=result
   debug(i,name,[(k,v['矩形料道余量'],v['圆边料道余量'],v['疑点线段']) for k,v in result.items()])
  h=[.50,.50,.50,.53,.6491,.8871,1.2576,1.6994,2.0816,2.3329,2.4329]
  vals=np.arange(1900)*.01;ctr=np.full((1900,2),np.nan)
  ctr[:1801,0]=22+36*i+4.3-np.interp(np.abs(vals[:1801]-9.),np.arange(11),h)
  ctr[:1801,1]=230.
  sel=q[q[:,4]<=18.]
  rec['导向块']={}
  for tag,v in zip(['本体','支撑'],evaluate(sel,ctr,0.)):
   w=v[np.argmin(v[:,0])]
   if w[0]<999.:rec['导向块'][tag]=[round(float(w[0]),4),int(sum(v[:,0]<0.))]
  debug(i,'导向块',rec['导向块'])
 write(LOG/(p.name+'线盘与导向逐层.json'),res)
if __name__=='__main__':test()
