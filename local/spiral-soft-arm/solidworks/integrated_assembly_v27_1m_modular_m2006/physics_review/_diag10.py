"""Where is the drum's wall, really? Full azimuth scan at the cut plane.

The rib must anchor in the wall, and the wall sits at a FLAT. The scan
finds, for every azimuth, the radial runs of material at the cut plane.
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
a=build_arm(layout=lay,segment_target_mm=230.0,wall_thickness_mm=1.2,dovetail=dw,core_radii=cr)
arm=a.arm

def runs_at(ub, x, az_deg, rmax):
    probe=cq.Workplane('XY').sphere(0.04).val()
    az=math.radians(az_deg)
    hit=[]; r=0.1
    while r<rmax:
        s=probe.translate((x,r*math.cos(az),r*math.sin(az)))
        if ub.intersect(s).Volume()>1e-12: hit.append(round(r,2))
        r+=0.2
    if not hit: return []
    out=[]; st=hit[0]; pv=hit[0]
    for h in hit[1:]:
        if h-pv>0.35: out.append((st,pv)); st=h
        pv=h
    out.append((st,pv))
    return out

for jrec in a.report['joints']:
    x=jrec['x_cut_mm']; ap=jrec['flat_apothem_mm']
    for j,u in enumerate(arm.arm2d.units):
        if u.x_start-1e-9<=x<=u.x_end+1e-9:
            r_out=_outer_radius_at(u.poly,x)
            print('\n=== joint %d x=%.2f  outerR %.3f  reported apothem %.3f'%(jrec['index'],x,r_out,ap))
            print('   unit j=%d x %.2f..%.2f  coreR %.3f'%(j,u.x_start,u.x_end,jrec['core_radius_mm']))
            # the ROOT half (what this segment carries)
            for jh,half in enumerate([u for u in arm.arm2d.units]):
                pass
            # scan the whole arm's unit bodies at this x
            for az in range(0,360,10):
                rr=runs_at(arm.unit_bodies[j],x,az,r_out+0.5)
                if rr:
                    print('      az %3d: %s'%(az,rr))
            break
