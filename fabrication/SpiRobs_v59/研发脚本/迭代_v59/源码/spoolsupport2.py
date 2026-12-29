from objectrules import *
if __name__=='__main__':
 off={'support_material':0,'support_material_enforce_layers':0}
 for n in [55,65,75,85,95,105,115,125]:
  label=f'isoxy{n}'
  opts=dict(support_material_xy_spacing=n/100,support_material_enforce_layers=0,support_material_spacing=1.0)
  testobj(0,[('光筒线盘',opts),('固定导向块',off)],label)
  v=read(LOG/(label+'线盘与导向逐层.json'))
  debug(label,'holes',[(t,rec.get('支撑',{}).get('疑点线段',0)) for t,rec in v['线盘1'].items() if t!='导向块'])
