"""Does the rib actually anchor into the shell wall?

Measures the rib's common volume with the drum's shell, and the shell's
own radial extent at the cut, so the overlap can be checked rather
than assumed.
"""
import math, sys, io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8',errors='replace')
import cadquery as cq
from v28_build import CORE_SCALE, Dovetail, build_arm, _flat_apothem_at
from v28_design import solve_paper_1m, core_profile_uniform_curl

lay=solve_paper_1m()
cr=core_profile_uniform_curl(lay,scale=CORE_SCALE)
dw=Dovetail(width_mm=12.0,height_mm=4.0,length_mm=16.0,clearance_mm=0.25)
a=build_arm(layout=lay,segment_target_mm=230.0,wall_thickness_mm=1.2,dovetail=dw,core_radii=cr)
arm=a.arm
n=lay.unit_count

for jrec in a.report['joints']:
    x=jrec['x_cut_mm']; ap=jrec['flat_apothem_mm']
    print('\n=== joint %d at x=%.2f  apothem %.3f  drumR %.3f  coreR %.3f'
          %(jrec['index'],x,ap,jrec['drum_radius_mm'],jrec['core_radius_mm']))
    print('   rib wall engagement (design): %.3f mm'%jrec['rib_wall_engagement_mm'])
    # the shell's radial extent at x, measured
    u=None
    for uu in arm.arm2d.units:
        if uu.x_start-1e-9<=x<=uu.x_end+1e-9: u=uu; break
    from v28_arm import _outer_radius_at
    r_out=_outer_radius_at(u.poly,x)
    print('   drum outer radius at x: %.3f mm (apothem is %.1f%% of it)'%(r_out,100*ap/r_out))
    # a radial probe at azimuth 60 deg (the flat's normal), scanning r
    probe=cq.Workplane('XY').sphere(0.06).val()
    az=math.radians(60.0)
    row=[]
    r=0.5
    while r<r_out+2:
        s=probe.translate((x, r*math.cos(az), r*math.sin(az)))
        inside = arm.unit_bodies[n-1-(n-1-(n-1))].intersect(s).Volume()>1e-9 if False else False
        row.append((r, None))
        r+=0.5
    # simpler: intersect the root unit body with a thin cylinder shell at that az
    print('   (radial scan follows)')
    for r in [ap-4,ap-3,ap-2,ap-1,ap,ap+0.5,ap+1,ap+2]:
        if r<=0: continue
        cyl=cq.Workplane('XY').circle(r+0.05).circle(max(0.02,r-0.05)).extrude(1.0).val()\
            .rotate((0,0,0),(0,1,0),90).translate((x-0.5,0,0))
        inter=arm.unit_bodies[0].intersect(cyl)
        print('      r=%6.2f  material in the shell ring: %9.4f mm3'%(r,inter.Volume()))
