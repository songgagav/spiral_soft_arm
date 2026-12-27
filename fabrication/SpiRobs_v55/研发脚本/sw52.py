from cache52 import *
import shutil
d=Path('_sw_motion_studies/v52');d.mkdir(exist_ok=True)
src=d.parent/'v44'
for cfg in ['M2006_544mm','M3508_1000mm']:
 model=cfg[:5];P=load(cfg);m=d/model;m.mkdir(exist_ok=True)
 for f in (src/'portable'/model).glob('*.SLD*'):
  if not f.name.startswith('~'):shutil.copy2(f,m/f.name)
 (m/(model+'.built')).touch()
 seams=[136.15238050564,276.57975145877,397.442507727025] if model=='M2006' else [180.933643395,362.06766183504,572.55157621286,783.76879550728]
 for j,z in enumerate([seams[0]]+seams):
  s=P['arm_module_arm_segment_0'+str(j+1)].translate((0,0,-z));cq.exporters.export(s,str(d/(model+'_v52arm'+str(j)+'.step')))
for f in ['import.ps1','Import44.cs','run_cases.ps1']:shutil.copy2(src/f,d/f)
s=(src/'confirm.ps1').read_text().replace('v44','v52').replace('Stress($swPid,$d,','Stress($swPid,"$d\\$m",')
(d/'confirm.ps1').write_text(s)
s=(src/'confirm.cs').read_text();i=s.index('   if(!existing){doc.EditRebuild3()')
s=s[:i]+'''   if(!File.Exists(Path.Combine(d,"arm.done"))){
   if(!mgr.ActivateMotionStudy("Range test A"))throw new Exception("study");
   var study=C<IMotionStudy>(mgr.GetMotionStudy("Range test A"));study.Activate();study.SetTime(0);
   for(int j=0;j<(model=="M2006"?4:5);j++){
    var target=Find(all,model+"_spatial_link_"+j,null);string key=model+"_v52arm"+j;
    string path=Path.Combine(d,key+".SLDPRT");
    var loaded=app.OpenDoc6(path,1,1,"",ref e,ref w) as IModelDoc2;if(loaded==null)throw new Exception("open "+key);
    app.ActivateDoc3(doc.GetTitle(),false,0,ref ae);
    var item=assy.AddComponent5(path,0,"",false,"",0,0,0) as IComponent2;
    if(item==null)throw new Exception("add "+key);
    item.Transform2=target.Transform2;doc.ClearSelection2(true);
    if(!target.Select4(false,null,false)||!item.Select4(true,null,false))throw new Exception("select "+key);
    int er=0;var mate=assy.AddMate5(16,2,false,0,0,0,1,1,0,0,0,false,false,0,out er);
    doc.ClearSelection2(true);if(mate==null||er!=1)throw new Exception("mate "+key+" "+er);
    target.Visible=0;Log(d,key+" locked");app.CloseDoc(loaded.GetTitle());
   }
   doc.EditRebuild3();doc.SetSaveFlag();if(!doc.Save3(1,ref e,ref w))throw new Exception("save "+e);File.WriteAllText(Path.Combine(d,"arm.done"),"ok");}
'''+s[i:]
(d/'confirm.cs').write_text(s)
