"""Where does each segment's axial extent actually come from?"""
import sys,io,math
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8',errors='replace')
from v28_build import CORE_SCALE, Dovetail, build_arm
from v28_design import solve_paper_1m, core_profile_uniform_curl
from v28_arm import build_arm_2d
lay=solve_paper_1m()
cr=core_profile_uniform_curl(lay,scale=CORE_SCALE)
dw=Dovetail(width_mm=12.0,height_mm=4.0,length_mm=16.0,clearance_mm=0.25)
a=build_arm(layout=lay,segment_target_mm=250.0,segment_count=4,wall_thickness_mm=1.2,dovetail=dw,core_radii=cr)
arm2d=a.arm.arm2d
n=lay.unit_count
us={};ue={}
for k in range(n):
    u=arm2d.units[n-1-k]; us[k]=u.x_start; ue[k]=u.x_end
print('plan joints:')
for j in a.report['joints']: print('   ',j)
print()
print('seg  bbox_x                    len   plan k0..k1  cut')
for i,s in enumerate(a.segments):
    bb=s.BoundingBox()
    print('  %d  %8.2f..%8.2f  %7.2f'%(i+1,bb.xmin,bb.xmax,bb.xlen))
print()
print('unit boundaries (root-first):')
for k in list(range(0,20))+[20,25,30,35,40,41]:
    print('  k=%2d  x %8.3f..%8.3f  len %6.3f'%(k,us[k],ue[k],ue[k]-us[k]))
