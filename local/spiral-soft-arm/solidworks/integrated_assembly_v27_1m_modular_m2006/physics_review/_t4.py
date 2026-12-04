import sys,json,math
sys.path.insert(0,'.')
import cadquery as cq
import _v29_cad as cad, v29_arm
import v30_layout as vl, v30_cad as vc3
lay=vl.the_layout()
rows={r['j']:r for r in json.loads(open('_v30_cad.json',encoding='utf-8').read())['the_rows']}
j=41; r=rows[j]; u=lay.unit(j)
print("j=41 u.x_start=%.3f u.length=%.3f r_out=%.2f"%(u.x_start,u.length,u.r_out_max))
for xl in (0.0, u.length*0.5, u.length):
    x=u.x_start+xl
    print("  xl=%7.3f x=%8.3f  the channel's axis=%8.3f  the radius=%6.3f"%(xl,x,
        v29_arm.the_channel_axis(lay,x), v29_arm.the_channel_radius(lay,x)))
print("u.cable_hole_r=%.3f d=%.3f"%(u.cable_hole_r,u.cable_hole_d))
print()
# where does the channel's axis actually sit vs the drum's section?
for j in (0,21,41):
    u=lay.unit(j); r=rows[j]
    x=u.x_start+0.5*u.length
    print("j=%2d  the channel's axis %7.3f  the lobe r_out %6.2f  the hub r_face %6.2f  the waist %6.2f"%(
        j, v29_arm.the_channel_axis(lay,x), u.r_out_max, r['r_face'], 0.4748*u.r_out_max))
