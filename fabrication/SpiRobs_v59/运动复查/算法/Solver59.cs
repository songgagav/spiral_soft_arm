using System;
using System.IO;
using System.Globalization;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swmotionstudy;

public static class Solver59 {
 static T C<T>(object o){IntPtr p=Marshal.GetIUnknownForObject(o);try{return (T)Marshal.GetTypedObjectForIUnknown(p,typeof(T));}finally{Marshal.Release(p);}}
 static string N(double v){return v.ToString("R",CultureInfo.InvariantCulture);}
 static void Log(string d,string s){File.AppendAllText(Path.Combine(d,"cases_trace.txt"),s+"\n");}
 static IComponent2 Find(object[] all,string stem,string suffix){
  foreach(object o in all){var c=C<IComponent2>(o);if((c.Name2??"").StartsWith(stem,StringComparison.OrdinalIgnoreCase)&&(suffix==null||(c.Name2??"").EndsWith(suffix)))return c;}
  throw new Exception("Missing component "+stem+suffix);
 }
 static IFeature[] Motors(IMotionStudy s){
  var list=new IFeature[3];int count=0;
  foreach(object o in (object[])s.GetMotionFeatures()){var f=o as IFeature;if(f!=null&&f.GetTypeName2()=="AEMRotationalMotor"){if(count>=3)throw new Exception("Too many motors");list[count++]=f;}}
  if(count!=3)throw new Exception("Motor count "+count);Array.Sort(list,(a,b)=>String.CompareOrdinal(a.Name,b.Name));return list;
 }
 static void Torque(IMotionStudy s,string path){
  var results=C<ICosmosMotionStudyResults>(s.GetResults(4));
  using(var f=new StreamWriter(path)){
   f.WriteLine("motor,time_s,torque_Nm");
   foreach(var motor in Motors(s)){
    var plot=C<IMotionPlotFeatureData>(results.CreatePlotFeatureData());
    var x=C<IMotionPlotAxisFeatureData>(results.CreatePlotXAxisFeatureData());var y=C<IMotionPlotAxisFeatureData>(results.CreatePlotYAxisFeatureData());
    x.Type=0;y.Type=22;y.Component=3;y.Entities=new IFeature[]{motor};
    var raw=results.GetValues(plot,x,new DispatchWrapper[]{new DispatchWrapper(y)});if(raw==null)throw new Exception("No torque "+motor.Name);
    var output=C<IMotionPlotFeatureOutput>(raw);var ts=output.GetXAxis() as double[];var vs=output.GetYAxis(y) as double[];
    if(ts==null||vs==null||ts.Length!=vs.Length)throw new Exception("Torque data "+motor.Name);
    if(ts.Length<101||Math.Abs(ts[0])>1e-6||ts[ts.Length-1]<.999)throw new Exception("Torque time span "+motor.Name+" "+ts.Length+" last="+ts[ts.Length-1]);
    for(int i=0;i<ts.Length;i++)if(double.IsNaN(vs[i])||double.IsInfinity(vs[i])||(i>0&&ts[i]<=ts[i-1]))throw new Exception("Invalid torque samples "+motor.Name);
    for(int i=0;i<ts.Length;i++)f.WriteLine(motor.Name+","+N(ts[i])+","+N(vs[i]));
   }
  }
 }

 static IComponent2[] rotors=new IComponent2[3]; static IComponent2[] actual=new IComponent2[15];
 static double[] X(IComponent2 item){return (double[])item.Transform2.ArrayData;}
 static double Angle(double[] q,int j,bool input){
  double a=j*2*Math.PI/3;
  double sin=input?(q[1]-q[3])/2:((-Math.Sin(a))*(q[5]-q[7])+Math.Cos(a)*(q[6]-q[2]))/2;
  return Math.Atan2(sin,(q[0]+q[4]+q[8]-1)/2);
 }
 static void SaveFrames(IMotionStudy s,string prefix,object[] all,string model,IComponent2[] sliders,double local,double[] commands){
  s.SetTime(0);
  var z0=new double[3];for(int j=0;j<3;j++)z0[j]=X(sliders[j])[11];
  int n=model=="M2006"?4:5;var links=new IComponent2[n];var parts=new IComponent2[n];
  for(int j=0;j<n;j++){links[j]=Find(all,model+"_spatial_link_"+j,null);parts[j]=Find(all,model+"_v52arm"+j,null);}
  double maxdiff=0.0,maxFollow=0.0,maxTrans=0.0,maxAngle=0.0,maxslide=0.0,maxTip=0.0;
  var baseTip=new double[3];double[] rzero=new double[18];
  using(var f=new StreamWriter(prefix+"_sections.csv"))
  using(var g=new StreamWriter(prefix+"_motion.csv"))
  using(var h=new StreamWriter(prefix+"_chain.csv")){
   f.WriteLine("t,section,r00,r01,r02,r10,r11,r12,r20,r21,r22,tx,ty,tz,proxyError");
   g.WriteLine("time_s,tip_x_mm,tip_y_mm,tip_z_mm,slider1_dz_mm,slider2_dz_mm,slider3_dz_mm,shaft1_angle_rad,shaft2_angle_rad,shaft3_angle_rad");
   h.WriteLine("t,axis,shaft,input,output,outshaft,spool,rotor");
   for(int i=0;i<=100;i++){
    double t=i*.01;s.SetTime(t);
    if(Math.Abs(s.GetTime()-t)>1e-5)throw new Exception("time mismatch "+i);
    var row=new string[10];row[0]=N(t);
    for(int j=0;j<n;j++){
     var q=X(parts[j]);var a=X(links[j]);double dif=0.0;string line=N(t)+","+j;
     for(int k=0;k<12;k++){line+=","+N(q[k]);dif=Math.Max(dif,Math.Abs(q[k]-a[k]));}
     maxdiff=Math.Max(maxdiff,dif);f.WriteLine(line+","+N(dif));
     if(j==n-1){
      for(int k=0;k<3;k++){
       double p=1000*(q[k+9]+local*q[k+6]);
       if(i==0)baseTip[k]=p;maxTip=Math.Max(maxTip,Math.Abs(p-baseTip[k]));row[k+1]=N(p);
      }
     }
    }
    for(int j=0;j<3;j++){
     string line=N(t)+","+(j+1);double shaft=0.0;
     for(int k=0;k<6;k++){
      var a=Angle(k==5?X(rotors[j]):X(actual[j*5+k]),j,k<2||k==5);
      if(i==0)rzero[6*j+k]=a;
      var delta=a-rzero[6*j+k];double beta=Math.Atan2(Math.Sin(delta),Math.Cos(delta));
      if(k==0)shaft=beta;
      maxTrans=Math.Max(maxTrans,Math.Abs(beta-((k<2||k==5)?shaft:-shaft)));
      line+=","+N(beta);
     }
     h.WriteLine(line);double dz=(X(sliders[j])[11]-z0[j])*1000;
     maxslide=Math.Max(maxslide,Math.Abs(dz));maxAngle=Math.Max(maxAngle,Math.Abs(shaft));
     maxFollow=Math.Max(maxFollow,Math.Abs(Math.Abs(shaft)-Math.Abs(commands[j]*t)));
     row[4+j]=N(dz);row[7+j]=N(shaft);
    }
    g.WriteLine(String.Join(",",row));
   }
  }
  s.SetTime(0);
  string msg="max shaft="+N(maxAngle)+" slide="+N(maxslide)+" tip="+N(maxTip)+" link="+N(maxdiff)+" ratio="+N(maxTrans)+" follow="+N(maxFollow);
  Log(Path.GetDirectoryName(prefix),msg);
  if(double.IsNaN(maxFollow+maxdiff+maxTrans+maxslide+maxTip+maxAngle)||maxdiff>1e-4||maxFollow>1e-3||maxTrans>1e-3)throw new Exception("Unlinked motion "+msg);
  if((commands[0]!=0||commands[1]!=0||commands[2]!=0)&&(maxslide<0.05||maxAngle<.01||maxTip<.01))throw new Exception("no useful movement "+msg);
  Torque(s,prefix+"_torque.csv");
 }
 public static void Run(int pid,string d,string model,bool verify){
  string[] names={"A","B","C","AB","AminusB","DA","DB","DC","Zero"};
  double[][] speeds={new double[]{.25,0,0},new double[]{0,.25,0},new double[]{0,0,.25},new double[]{.25,.25,0},new double[]{.25,-.25,0},new double[]{1,-.5,-.5},new double[]{-.5,1,-.5},new double[]{-.5,-.5,1},new double[]{0,0,0}};
  var app=SwJointProbe.Attach(pid);if(app==null||app.GetDocumentCount()!=0)throw new Exception("SW busy");
  string[] manifest=File.ReadAllLines(Path.Combine(d,"mapping.tsv"));
  foreach(string row in manifest){
   string fn=row.Split('\t')[0];string proof=Path.Combine(d,"confirmed58",fn+".txt");
   if(!File.Exists(proof)||!File.ReadAllText(proof).StartsWith(row))throw new Exception("Missing calibration "+fn);
  }
  app.LoadAddIn(@"D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\cmotionsw.dll");
  string path=Path.Combine(d,model+"_spatial_integrated.SLDASM");
  int e=0,w=0;var doc=app.OpenDoc6(path,2,1,"",ref e,ref w)as IModelDoc2;
  if(doc==null)throw new Exception("Open "+e+"/"+w);
  try{
   if(!doc.GetPathName().Equals(path,StringComparison.OrdinalIgnoreCase))throw new Exception("Foreign path");
   int ae=0;app.ActivateDoc3(doc.GetTitle(),false,0,ref ae);
   var mgr=C<IMotionStudyManager>(doc.Extension.GetMotionStudyManager());var all=(object[])C<IAssemblyDoc>(doc).GetComponents(false);
   int matched=0;foreach(string row in manifest){
    string[] v=row.Split('\t');string fn=v[0];var c=Find(all,Path.GetFileNameWithoutExtension(fn)+"-",null);
    if(!c.GetPathName().Equals(Path.Combine(d,fn),StringComparison.OrdinalIgnoreCase))throw new Exception("Foreign component "+fn);
    var part=c.GetModelDoc2()as IModelDoc2;var mass=part.Extension.CreateMassProperty();mass.UseSystemUnits=true;
    if(Math.Abs(mass.Mass/mass.Volume-double.Parse(v[2],CultureInfo.InvariantCulture))>.00002)throw new Exception("density mismatch "+fn);
    matched++;
   }
   Log(d,"Matched "+matched+" documents open "+e+"/"+w+" reopen="+verify);
   var tip=Find(all,model+"_v52arm"+(model=="M2006"?3:4),null);
   var sliders=new IComponent2[3];var shafts=new IComponent2[3];
   string[] kinds={"fixed_shaft_0","fixed_bevel_input_0","fixed_bevel_output_0","fixed_output_shaft_0","fixed_wet_spool_0"};
   for(int j=0;j<3;j++){
    sliders[j]=Find(all,"tendon_slider_axisZ_proxy_v3","-"+(j+1));shafts[j]=Find(all,"fixed_shaft_0"+(j+1),"-1");
    rotors[j]=Find(all,model+"_motor0"+(j+1)+"_split_rotor",null);
    for(int k=0;k<5;k++)actual[j*5+k]=Find(all,model+"_"+kinds[k]+(j+1),null);
   }
   double local=model=="M2006"?.543856239841904-.397442507727025:1-.78376879550728;
   foreach(int i in new int[]{0,1,2,3,4,7,6,8,5}){
    string name="V59 "+names[i],prefix=Path.Combine(d,"study59_"+names[i]+(verify?"_reopen":""));
    if(File.Exists(prefix+".passed"))continue;
    if(File.Exists(Path.Combine(d,"pause.flag")))return;
    bool exists=Array.IndexOf((string[])mgr.GetMotionStudyNames(),name)>=0;IMotionStudy s;
    if(exists)s=C<IMotionStudy>(mgr.GetMotionStudy(name));
    else{
     if(verify)throw new Exception("Missing study "+name);
     if(!mgr.ActivateMotionStudy("Range test A"))throw new Exception("baseline");
     var src=C<IMotionStudy>(mgr.GetMotionStudy("Range test A"));src.Activate();src.SetTime(0);
     s=C<IMotionStudy>(src.Duplicate());s.Name=name;
    }
    if(s==null||!mgr.ActivateMotionStudy(name)||!s.Activate())throw new Exception("Activate "+name);
    s.SetTime(0);
    if(!verify){
     s.StudyType=4;
     var motors=Motors(s);
     for(int j=0;j<3;j++){
      var data=C<ISimulationMotorFeatureData>(motors[j].GetDefinition());
      data.ConstantSpeedMotor(Math.Abs(speeds[i][j]));data.ReverseDirection=speeds[i][j]<0;
      if(!motors[j].ModifyDefinition(data,doc,null))throw new Exception("Motor "+j);
     }
     for(int j=0;j<(model=="M2006"?4:5);j++){
      Find(all,model+"_spatial_link_"+j,null).Visible=0;
      Find(all,model+"_v52arm"+j,null).Visible=1;
     }
     doc.EditRebuild3();
    }
    if(s.StudyType!=4)throw new Exception("Not Motion Analysis");
    Log(d,name+" calculating reopen="+verify);
    if(!s.Calculate())throw new Exception("Calculate "+name);
    SaveFrames(s,prefix,all,model,sliders,local,speeds[i]);
    if(!verify){
     doc.SetSaveFlag();e=0;w=0;if(!doc.Save3(1,ref e,ref w))throw new Exception("Save "+e+"/"+w);
    }
    File.WriteAllText(prefix+".passed",name);Log(d,name+" done reopen="+verify);
   }
  }finally{app.CloseDoc(doc.GetTitle());}
 }
}
