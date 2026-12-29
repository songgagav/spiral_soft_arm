from objectrules import *
def trial(d):
 xy,angle,bridge,spacing,extra=d
 label=f'isol-{xy}-{angle}-{bridge}-{round(spacing*100)}-{round(extra*100)}'
 off={'support_material':0,'support_material_enforce_layers':0}
 opts=dict(support_material_xy_spacing=xy/100,support_material_enforce_layers=0,support_material_spacing=spacing,support_material_threshold=angle,dont_support_bridges=bridge,xy_size_compensation=extra)
 if not(TMP/label/'rows.json').exists():
  testobj(0,[('光筒线盘',opts),('固定导向块',off)],label)
 v=read(LOG/(label+'线盘与导向逐层.json'))
 t=read(TMP/label/'rows.json')['跨度']
 items=[s[o] for s in v.values()for o in ['穿线孔','承力销孔']]
 data=dict(跨度=max(t[x+'最长空段'][0]for x in ['桥接','悬垂']),穿入=sum(q.get('支撑',{}).get('疑点线段',0)for q in items),销孔余量=min(d['承力销孔']['本体']['矩形料道余量'] for d in v.values()),小孔余量=min(d['穿线孔']['本体']['矩形料道余量'] for d in v.values()),设置=opts)
 debug(label,data)
 return label,data
if __name__=='__main__':
 res={};jobs=[(xy,a,h,1.,0.)for a in [15,25,35,45] for xy in [55,75,95]for h in [0,1]]+[(115,55,0,s,0.)for s in [.5,.7,1.2,1.6,2.]]
 with cf.ThreadPoolExecutor(2) as pool:
  for n,v in pool.map(trial,jobs):
   res[n]=v;write(D/'P0复查/线盘支撑筛选.json',res)
