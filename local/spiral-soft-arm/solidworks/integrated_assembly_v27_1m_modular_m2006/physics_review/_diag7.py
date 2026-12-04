"""Why do some segments have 2 solids? Which part is separate?"""
import math, sys, io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8',errors='replace')
import cadquery as cq
from v28_build import CORE_SCALE, Dovetail, build_arm
from v28_design import solve_paper_1m, core_profile_uniform_curl

lay=solve_paper_1m()
cr=core_profile_uniform_curl(lay,scale=CORE_SCALE)
dw=Dovetail(width_mm=12.0,height_mm=4.0,length_mm=16.0,clearance_mm=0.25)
a=build_arm(layout=lay,segment_target_mm=230.0,wall_thickness_mm=1.2,dovetail=dw,core_radii=cr)
for i,s in enumerate(a.segments):
    ss=s.Solids()
    if len(ss)<=1: 
        print('seg %d: %d solids'%(i+1,len(ss))); continue
    print('seg %d: %d solids'%(i+1,len(ss)))
    for j,so in enumerate(ss):
        bb=so.BoundingBox()
        print('   solid %d: vol %9.3f cm3  x %8.2f..%8.2f  y %7.2f..%7.2f z %7.2f..%7.2f'
              %(j,so.Volume()/1000.0,bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax))
