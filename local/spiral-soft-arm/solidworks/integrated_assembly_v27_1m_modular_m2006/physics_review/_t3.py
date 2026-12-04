import sys,json,math
sys.path.insert(0,'.')
import cadquery as cq
import _v29_cad as cad
import v30_layout as vl, v30_drum as vd, v30_cad as vc3
lay=vl.the_layout()
rows={r['j']:r for r in json.loads(open('_v30_cad.json',encoding='utf-8').read())['the_rows']}
print("=== v30_cad.py's ACTUAL drum (as _v30_cad.json was built)")
for j in (10,21,41):
    r=rows[j]
    from v30_spine import Spine
    sp=Spine(lay)
    s=vc3.build_v30_drum_at(lay,j,r['r_face'],r['r_bore'],sp)
    ss=s.val() if hasattr(s,'val') else s
    print("  j=%2d  solids=%d  vol=%.0f"%(j,len(ss.Solids()),ss.Volume()))
    sys.stdout.flush()
print("=== v30_drum.py's drum (the repaired hub section + channel)")
for j in (10,21,41):
    r=rows[j]
    d=vd.build_v30_drum(lay,j,r['r_face'],r['r_bore'])
    dd=d.val() if hasattr(d,'val') else d
    print("  j=%2d  solids=%d  vol=%.0f"%(j,len(dd.Solids()),dd.Volume()))
    sys.stdout.flush()
