using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;
using SolidWorks.Interop.sldworks;
public static class SwJointProbe {
 [DllImport("ole32.dll")] static extern int CreateBindCtx(int r,out IBindCtx c);
 public static ISldWorks Attach(int pid) {
  IBindCtx c;CreateBindCtx(0,out c);IRunningObjectTable t;c.GetRunningObjectTable(out t);IEnumMoniker e;t.EnumRunning(out e);var m=new IMoniker[1];
  while(e.Next(1,m,IntPtr.Zero)==0){string n;try{m[0].GetDisplayName(c,null,out n);}catch{continue;}if(n=="SolidWorks_PID_"+pid){object o;t.GetObject(m[0],out o);return o as ISldWorks;}}return null;
 }
 public static void Shutdown(int pid){var app=Attach(pid);if(app==null||app.GetDocumentCount()!=0)throw new Exception("SW not idle");app.ExitApp();}
 public static void Run(int pid,string root,string output){
  var app=Attach(pid);if(app==null||app.ActiveDoc!=null)throw new Exception("SW busy");
  using(var log=new StreamWriter(output)){
   foreach(string model in new[]{"M2006","M3508"})for(int i=1;i<=(model=="M2006"?4:5);i++){
    string path=Path.Combine(root,"native_"+model,"arm_module_arm_segment_"+i.ToString("00")+"_"+(model=="M2006"?"2":"1")+".SLDPRT");
    int e=0,w=0;var doc=app.OpenDoc6(path,1,3,"",ref e,ref w) as IModelDoc2;if(doc==null)throw new Exception("Open "+path);
    try{
     var bodies=((IPartDoc)doc).GetBodies2(0,false) as object[];
     foreach(object o in bodies){var b=(IBody2)o;var box=(double[])b.GetBodyBox();log.WriteLine(model+" "+i+" bodies="+bodies.Length+" box="+String.Join(",",Array.ConvertAll(box,x=>x.ToString("R",System.Globalization.CultureInfo.InvariantCulture))));}
     log.Flush();
    }finally{app.CloseDoc(doc.GetTitle());}
   }
  }
 }
}
