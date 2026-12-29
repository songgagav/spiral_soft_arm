using System;
using System.IO;
using System.Globalization;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
public static class Bodies58 {
 static T C<T>(object o){IntPtr p=Marshal.GetIUnknownForObject(o);try{return (T)Marshal.GetTypedObjectForIUnknown(p,typeof(T));}finally{Marshal.Release(p);}}
 static object[] Bodies(IModelDoc2 doc){return (object[])C<IPartDoc>(doc).GetBodies2(0,false)??new object[0];}
 static string N(double x){return x.ToString("R",CultureInfo.InvariantCulture);}
 static double Num(string s){return double.Parse(s,CultureInfo.InvariantCulture);}
 static string Measure(IModelDoc2 doc,double vol,double rho,bool enforce){
  var m=doc.Extension.CreateMassProperty();m.UseSystemUnits=true;
  var a=(double[])m.GetMomentOfInertia(0);
  if(enforce && (Math.Abs(m.Mass/m.Volume-rho)>1e-5*Math.Max(rho,.001)||a[0]<=0||a[4]<=0||a[8]<=0||(vol>0&&Math.Abs(m.Volume/vol-1)>0.0005)))throw new Exception("mass/volume "+m.Volume+" expect "+vol+" density "+m.Mass/m.Volume+" expect "+rho);
  return N(m.Volume)+"\t"+N(m.Mass)+"\t"+N(a[0])+"\t"+N(a[4])+"\t"+N(a[8])+"\t"+N(m.Mass/m.Volume);
 }
 static IBody2 ReadSTEP(ISldWorks sw,string path,double v){
  int e=0;var src=sw.LoadFile4(path,"import",null,ref e) as IModelDoc2;
  if(src==null)throw new Exception("STEP open "+e+" "+path);
  try{
   if(src.GetType()!=1 || Bodies(src).Length!=1)throw new Exception("STEP body count "+path);
   var mp=src.Extension.CreateMassProperty();mp.UseSystemUnits=true;
   if(Math.Abs(mp.Volume/v-1)>.0005)throw new Exception("STEP volume "+mp.Volume+" expected "+v);
   return C<IBody2>(C<IBody2>(Bodies(src)[0]).Copy());
  }finally{sw.CloseDoc(src.GetTitle());}
 }
 public static void Run(int pid,string root,string select){
  var sw=SwJointProbe.Attach(pid);
  if(sw==null||sw.GetDocumentCount()!=0)throw new Exception("not idle");
  string input=Path.Combine(root,"input");string history=Path.Combine(root,"confirmed58");
  Directory.CreateDirectory(history);
  using(var log=File.AppendText(Path.Combine(root,"convert58.log"))){
   foreach(string line in File.ReadAllLines(Path.Combine(root,"mapping.tsv"))){
    string[] v=line.Split('\t');string fn=v[0];
    if(select.Length>0&&!fn.Contains(select))continue;
    string path=Path.Combine(root,fn),marker=Path.Combine(history,fn+".txt");
    if(File.Exists(marker)){if(!File.ReadAllText(marker).StartsWith(line))throw new Exception("Mapping changed "+fn);continue;}
    if(!File.Exists(path)||!String.Equals(Path.GetDirectoryName(path),root,StringComparison.OrdinalIgnoreCase))throw new Exception("path "+fn);
    double rho=Num(v[2]),volume=Num(v[3]);int e=0,w=0;
    log.WriteLine("START "+fn);log.Flush();
    var body=v[1].Length==0?null:ReadSTEP(sw,Path.Combine(input,v[1]),volume);
    string old="",after="";
    for(int pass=0;pass<2;pass++){
     var doc=sw.OpenDoc6(path,1,1,"",ref e,ref w)as IModelDoc2;
     if(doc==null)throw new Exception("open "+fn+" "+e);
     try{
      if(!doc.GetPathName().Equals(path,StringComparison.OrdinalIgnoreCase))throw new Exception("foreign part");
      if(pass==0){
       old=Measure(doc,0,0,false);
       if(body!=null){
        if(Bodies(doc).Length!=1)throw new Exception("count "+fn);
        var prior=C<IBody2>(Bodies(doc)[0]);
        doc.ClearSelection2(true);
        if(!prior.Select2(false,null))throw new Exception("select original body");
        var remove=doc.FeatureManager.InsertDeleteBody2(false);
        if(remove==null||Bodies(doc).Length!=0)throw new Exception("delete original body "+fn+" left "+Bodies(doc).Length);
        doc.ClearSelection2(true);
        var add=C<IPartDoc>(doc).CreateFeatureFromBody3(body,false,0);
        if(add==null||Bodies(doc).Length!=1)throw new Exception("add new body "+fn);
       }
       if(!doc.SetUserPreferenceDoubleValue(7,rho))throw new Exception("density");
       doc.EditRebuild3();doc.SetSaveFlag();Measure(doc,volume,rho,true);
       if(!doc.Save3(1,ref e,ref w))throw new Exception("save "+fn+" "+e);
      }else{
       after=Measure(doc,volume,rho,true);
       File.WriteAllText(marker,line+"\n"+old+"\n"+after+"\n");
       log.WriteLine("OK "+fn+" "+after);log.Flush();
      }
     }finally{sw.CloseDoc(doc.GetTitle());}
    }
   }
  }
 }
}
