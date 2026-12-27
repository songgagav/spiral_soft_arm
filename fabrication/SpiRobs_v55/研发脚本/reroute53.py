from cache52 import *
from OCP.BRepExtrema import BRepExtrema_DistShapeShape as D
root=R/'复核_v53'
for cfg in ['M2006_544mm','M3508_1000mm']:
 P=load(cfg);P['v25_bottom_lid_with_M28_recess']=cq.Shape.importBrep(str(out.parent/'lid.brep'))
 B={n:box(t) for n,t in P.items()}
 data=json.loads((R/'首件优化_v44/线束'/(cfg+'_路径坐标.json')).read_text('utf8'))
 wires=[]
 for k,x in data.items():
  if 'points' not in x:continue
  p=np.array(x['points'],float);p0=p.copy();r=x['radius']
  for it in range(16):
   w=cq.Wire.makePolygon([V(*a) for a in p]);bb=box(w)+np.r_[-np.ones(3),np.ones(3)]*(r+1)
   hits=[]
   for n,s in P.items():
    if not intersects(bb,B[n]) or (k.startswith('M28') and n in ['v24_ideal_diode_envelope','m28_terminal_assumed']):continue
    d=D(w.wrapped,s.wrapped);g=d.Value()-r
    if g<.099:
     a=V(d.PointOnShape1(1));b=V(d.PointOnShape2(1));hits.append((n,g,np.array(a.toTuple()),np.array((a-b).toTuple())))
   if not hits or it==15:break
   for n,g,a,v in hits:
    p+=np.exp(-np.sum((p-a)**2,axis=1)/18)[:,None]*v/max(np.linalg.norm(v),.001)*(.16-g)
  x['points']=p.tolist();x['length']=w.Length();x['端点偏移mm']=np.linalg.norm((p-p0)[[0,-1]],axis=1).tolist()
  print(cfg,k,round(np.linalg.norm(p-p0,axis=1).max(),3),x['端点偏移mm'],[(n,g) for n,g,a,v in hits],flush=True)
  wires.append(w)
 (root/(cfg+'候选路径.json')).write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
 cq.exporters.export(cq.Compound.makeCompound(wires),str(root/(cfg+'候选线束.step')))
