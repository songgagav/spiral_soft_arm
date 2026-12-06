using System;
using System.Collections.Generic;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

namespace SwI
{
    public static class Try
    {
        // Activate the shipped interop coclass: the CLR wraps the COM server using the
        // managed interface vtable metadata (from the good 22.0 typelib at TlbImp time),
        // so no registry typelib lookup is needed.
        public static ISldWorks NewSldWorks()
        {
            object o = Activator.CreateInstance(typeof(SldWorksClass));
            return (ISldWorks)o;
        }

        public static ISldWorks NewSldWorksAlt()
        {
            object o = Activator.CreateInstance(typeof(SldWorksClass), true);
            return (ISldWorks)o;
        }

        public static string Probe(string mode, string path)
        {
            StringBuilder sb = new StringBuilder();
            ISldWorks sw = null;
            try
            {
                if (mode == "coclass") sw = NewSldWorks();
                else
                {
                    Type t = Type.GetTypeFromProgID("SldWorks.Application");
                    object raw = Activator.CreateInstance(t);
                    sb.Append("progid obj type=").Append(raw.GetType().FullName).Append('\n');
                    IntPtr unk = Marshal.GetIUnknownForObject(raw);
                    Type it = typeof(ISldWorks);
                    try { sw = (ISldWorks)Marshal.GetTypedObjectForIUnknown(unk, it); }
                    catch (Exception e) { sb.Append("GetTypedObjectForIUnknown EX: ").Append(e.Message).Append('\n'); }
                    finally { Marshal.Release(unk); }
                }
                if (sw == null) { sb.Append("sw is null\n"); return sb.ToString(); }

                sb.Append("revision=").Append(sw.RevisionNumber()).Append('\n');
                sw.Visible = true;
                sb.Append("visible set ok\n");

                int errs = 0, warns = 0;
                try
                {
                    IModelDoc2 doc = sw.OpenDoc6(path, 1, (int)swOpenDocOptions_e.swOpenDocOptions_Silent, "", ref errs, ref warns);
                    sb.Append("OpenDoc6 -> ").Append(doc == null ? "NULL" : "OK").Append(" errs=").Append(errs).Append(" warns=").Append(warns).Append('\n');
                    if (doc != null)
                    {
                        sb.Append("  title=").Append(doc.GetTitle()).Append('\n');
                        sb.Append("  type=").Append(doc.GetType()).Append('\n');
                    }
                }
                catch (Exception e) { sb.Append("OpenDoc6 EX: ").Append(e.GetType().Name).Append(": ").Append(e.Message).Append('\n'); }

                return sb.ToString();
            }
            catch (Exception e) { sb.Append("FATAL: ").Append(e.GetType().Name).Append(": ").Append(e.Message).Append('\n'); return sb.ToString(); }
            finally
            {
                try { if (sw != null) sw.ExitApp(); } catch { }
            }
        }
    }
}
