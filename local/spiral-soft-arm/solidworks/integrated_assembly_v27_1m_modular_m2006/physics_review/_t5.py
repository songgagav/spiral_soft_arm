import sys,json,math
sys.path.insert(0,'.')
import v30_layout as vl, v30_cad as vc3
from v30_spine import Spine
lay=vl.the_layout(); sp=Spine(lay)
rows={r['j']:r for r in json.loads(open('_v30_cad.json',encoding='utf-8').read())['the_rows']}
for j in (21,35,41):
    r=rows[j]
    s=vc3.build_v30_drum_at(lay,j,r['r_face'],r['r_bore'],sp)
    print("j=%2d  vol=%9.0f  solids=%d"%(j,s.Volume(),len(s.Solids())))
    sys.stdout.flush()
