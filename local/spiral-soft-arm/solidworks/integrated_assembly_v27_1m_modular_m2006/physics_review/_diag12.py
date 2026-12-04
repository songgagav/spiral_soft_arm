"""The arm's material along its axis: where can a connector grip?

Scans the outer radius of the arm at fine steps, using the 2D drum
profile (cheap), and reports where it dips. Then, at selected
stations, measures the ACTUAL material (core + wall) radially from
the built geometry.
"""
import math, sys, io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8',errors='replace')
import cadquery as cq
from v28_build import CORE_SCALE, Dovetail, build_arm
from v28_design import solve_paper_1m, core_profile_uniform_curl
from v28_arm import _outer_radius_at

lay=solve_paper_1m()
cr=core_profile_uniform_curl(lay,scale=CORE_SCALE)
dw=Dovetail(width_mm=12.0,height_mm=4.0,length_mm=16.0,clearance_mm=0.25)
a=build_arm(layout=lay,segment_target_mm=250.0,segment_count=5,wall_thickness_mm=1.2,dovetail=dw,core_radii=cr)
arm=a.arm; arm2d=arm.arm2d; n=lay.unit_count

# unit boundaries in the arm frame (root-first layout index)
bnd={}
for k in range(n):
    u=arm2d.units[n-1-k]; bnd[k]=(u.x_start,u.x_end)

def r_at(x):
    for j,u in enumerate(arm2d.units):
        if u.x_start-1e-9<=x<=u.x_end+1e-9:
            return _outer_radius_at(u.poly,x)
    return None

print('outer radius profile near unit boundaries (k = layout index):')
for k in (3,4,8,9,16,17):
    xs,xe=bnd[k]
    print('  unit k=%2d  x %8.3f..%8.3f'%(k,xs,xe))
    for frac in (0.0,0.02,0.05,0.1,0.25,0.5,0.75,0.9,0.95,0.98,1.0):
        x=xs+(xe-xs)*frac
        print('      frac %.2f  x=%9.3f  r_out=%8.3f'%(frac,x,r_at(x)))
    print()

# the actual material at a boundary vs at a barrel centre
def scan(x, label):
    probe=cq.Workplane('XY').sphere(0.05).val()
    for az in (0.0,60.0):
        best=None; runs=[]; hit=[]
        azr=math.radians(az); r=0.1; rmax=r_at(x)
        while r<rmax+0.5:
            s=probe.translate((x,r*math.cos(azr),r*math.sin(azr)))
            if arm.unit_bodies[0].intersect(s).Volume()>0: pass
            r+=0.2
        print('   %s x=%.2f az=%.0f  (r_out %.2f)'%(label,x,az,rmax))
    return

print('material at a unit boundary vs at a barrel centre:')
for x,lab in ((bnd[8][0],'k=8 start (boundary)'),(bnd[8][0]+10.0,'k=8 +10 (barrel)')):
    # find the unit body containing x
    for j,u in enumerate(arm2d.units):
        if u.x_start-1e-9<=x<=u.x_end+1e-9:
            break
    probe=cq.Workplane('XY').sphere(0.05).val()
    for az in (0.0,60.0):
        azr=math.radians(az); hit=[]; r=0.1; rmax=r_at(x)
        while r<rmax+0.5:
            s=probe.translate((x,r*math.cos(azr),r*math.sin(azr)))
            if arm.unit_bodies[j].intersect(s).Volume()>1e-12: hit.append(round(r,2))
            r+=0.2
        runs=[]
        if hit:
            st=hit[0]; pv=hit[0]
            for h in hit[1:]:
                if h-pv>0.35: runs.append((st,pv)); st=h
                pv=h
            runs.append((st,pv))
        print('   %-22s az=%3.0f  material runs: %s'%(lab,az,runs))
