from model import *
def run():
 p=final(CONFIGS[1]);q=p['v30_C620_controller_01_envelope']
 for k,v in enumerate(q.Solids()):
  if abs(v.Volume()-235.05)>.1:continue
  for j,(s,opt) in enumerate([(v,{}),(v.fix(),{}),(v,{'write_pcurves':False}),(v,{'precision_mode':-1}),(v.clean(),{})]):
   path=TMP/f'plug_{j}.step'
   cq.exporters.export(s,str(path),opt=opt)
   z=cq.Compound.makeCompound(cq.importers.importStep(str(path)).vals());debug(j,z.isValid(),z.Volume(),len(z.Solids()))
  path=TMP/'plug_asm.step';a=cq.Assembly(name='C620');a.add(q,name='Controller');a.export(str(path));z=cq.Compound.makeCompound(cq.importers.importStep(str(path)).vals());debug('assembly',z.isValid(),len(z.Solids()),z.Volume())
if __name__=='__main__':run()
