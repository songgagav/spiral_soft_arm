from cache52 import *
P=load('M2006_544mm')
for n,s in P.items():
 if n.endswith('_01') and re.search('shaft|drive|spool|ring|sleeve|seal|bearing|cap|cartridge|collar|stop|retai',n):
  print(n,box(s).round(2),len(s.Solids()))
  if n.startswith(('retainer_half_a','fixed_output_shaft','fixed_wet_spool','inner_cap_m3','service_cap_m3')):
   print([(round(f._geomAdaptor().Cylinder().Radius(),3),box(f).round(2).tolist()) for f in s.Solids()[0].Faces() if f.geomType()=='CYLINDER'][:14])
