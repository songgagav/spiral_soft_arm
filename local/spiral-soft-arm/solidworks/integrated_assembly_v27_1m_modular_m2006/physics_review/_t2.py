import sys,json,math
sys.path.insert(0,'.')
import cadquery as cq
import _v29_cad as cad
import v30_layout as vl, v30_drum as vd
lay=vl.the_layout()
rows={r['j']:r for r in json.loads(open('_v30_cad.json',encoding='utf-8').read())['the_rows']}
print(" j  r_out  r_bore  waist   concave-solids  hub-solids")
for j in (0,5,10,14,21,28,35,41):
    r=rows[j]; u=lay.unit(j)
    # the CONCAVE section (what v30_cad.py uses)
    wires=[cad._wire(cad.measured_section(u.outer_radius(xl)), xl) for xl in u.stations()]
    s=cq.Solid.makeLoft(wires, ruled=True)
    bore=[cad._wire(cad.core_points(r['r_bore']), xl) for xl in u.stations()]
    s=s.cut(cq.Solid.makeLoft(bore, ruled=True))
    n_conc=len(s.Solids())
    # the HUB section (what v30_drum.py uses)
    wires=[cad._wire(vd.the_hub_section(u.outer_radius(xl), min(r['r_face'],u.outer_radius(xl))), xl) for xl in u.stations()]
    h=cq.Solid.makeLoft(wires, ruled=True)
    h=h.cut(cq.Solid.makeLoft(bore, ruled=True))
    n_hub=len(h.Solids())
    waist=0.4748*u.r_out_max
    print("%2d %6.2f %6.2f %6.2f  %10d %11d %s"%(j,u.r_out_max,r['r_bore'],waist,n_conc,n_hub,
        "  <== SPLIT" if n_conc>1 else ""))
    sys.stdout.flush()
