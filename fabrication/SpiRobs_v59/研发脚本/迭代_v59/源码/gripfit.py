from transit import *
def test(cfg,i,want=60):
 Q=final(cfg);v={k:s for k,s in Q.items()if not k.startswith(('fixed_cover_','cover_mount'))}
 bb={k:box(s) for k,s in v.items()}
 def gap(q,t=2.0):
  b=box(q)
  return min([t]+[q.distance(v[k]) for k in v if overlap(b,bb[k],t)])
 out=[];col=[]
 for dist in [91.,89.,87.,93.,95.,90.,88.]:
  for shift in [15.,15.5,16.,17.,14.5]:
   for angle in [-16.,-17.,-18.,-19.,-20.,-15.,-14.,-12.]:
    c=move30(i,[dist,shift,-174]);u=vector(120*i+30+angle,ex);side=np.cross(ez,u);d=coupling(i,True)[1]
    b=obb(c,u,ez,*d)
    tool=cyl([5.,-96.,-272.],ez,3.5,153.)
    stem=boxsweep(b,-200*ez)
    clear=tool.distance(stem)
    if clear<.65:continue
    if gap(stem)<.85:continue
    probes=[]
    for sign in [1,-1]:
     for dz in [0.,-8.,8.]:
      p=c+side*(d[1]*.5+7.)*sign+dz*ez-u*(d[0]*.5+2.)
      obj=cyl(p,u,6.7,75.+d[0]*.5+2.)
      g=min(gap(obj),obj.distance(boxproxy(i,False)))
      probes.append(g)
      if g<.45:break
     if min(probes)<.45:break
    if min(probes)<.45:continue
    out.append((round(min(probes+[clear]),3),dist,shift,angle,round(clear,3),round(min(probes),3)))
    debug('good',out[-1])
    if len(out)>=want:break
   if len(out)>=want:break
  if len(out)>=want:break
 debug(sorted(out,reverse=True)[:10])
 write(TMP/(cfg+'中接优选.json'),out)
if __name__=='__main__':test(CONFIGS[1],2,30)
