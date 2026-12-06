"""The rib's actual engagement with the shell wall."""
import math, sys, io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8',errors='replace')
import cadquery as cq
from v28_build import CORE_SCALE, Dovetail, build_arm, _flat_apothem_at
from v28_design import solve_paper_1m, core_profile_uniform_curl
from v28_connector import build_rib, flat_azimuths
from v28_arm import _outer_radius_at

lay=solve_paper_1m()
cr=core_profile_uniform_curl(lay,scale=CORE_SCALE)
dw=Dovetail(width_mm=12.0,height_mm=4.0,length_mm=16.0,clearance_mm=0.25)
a=build_arm(layout=lay,segment_target_mm=230.0,wall_thickness_mm=1.2,dovetail=dw,core_radii=cr)
arm=a.arm

for jrec in a.report['joints']:
    x=jrec['x_cut_mm']; ap=jrec['flat_apothem_mm']
    az=flat_azimuths(3)[0]
    print('\n=== joint %d x=%.2f apothem %.3f'%(jrec['index'],x,ap))
    # which unit holds x?
    for j,u in enumerate(arm.arm2d.units):
        if u.x_start-1e-9<=x<=u.x_end+1e-9:
            r_out=_outer_radius_at(u.poly,x)
            print('   unit j=%d (tip-first) x %.2f..%.2f  outer r at x = %.3f'%(j,u.x_start,u.x_end,r_out))
            ub=arm.unit_bodies[j]
            # the shell ring at the flat's azimuth: sample the body's radial extent
            ring=cq.Workplane('XY').circle(ap+0.06).circle(ap-0.06).extrude(0.8).val()\
                .rotate((0,0,0),(0,1,0),90).translate((x-0.4,0,0))
            inter=ub.intersect(ring)
            print('   material in the ring at r=apothem (all az): %.4f mm3'%inter.Volume())
            # the rib itself
            rib=build_rib(x_cut=x,apothem_mm=ap,azimuth_deg=az,
                          embed_mm=dw.length_mm,protrusion_mm=dw.width_mm)
            ri=ub.intersect(rib)
            print('   rib volume %.3f mm3 ; rib x %.2f..%.2f'%(rib.Volume(),rib.BoundingBox().xmin,rib.BoundingBox().xmax))
            print('   rib INSIDE the unit: %.4f mm3  (that is the anchor)'%ri.Volume())
            # where does the shell wall actually sit at the flat's azimuth?
            probe=cq.Workplane('XY').sphere(0.05).val()
            hit=[]
            r=0.2
            while r<r_out+1.0:
                s=probe.translate((x,r*math.cos(math.radians(az)),r*math.sin(math.radians(az))))
                if ub.intersect(s).Volume()>1e-12: hit.append(round(r,2))
                r+=0.2
            if hit:
                print('   material along the flat normal at radii: %s .. %s'%(hit[0],hit[-1]))
                # contiguous?
                runs=[]; start=hit[0]; prev=hit[0]
                for h in hit[1:]:
                    if h-prev>0.35: runs.append((start,prev)); start=h
                    prev=h
                runs.append((start,prev))
                print('   contiguous runs: %s'%runs)
            break
