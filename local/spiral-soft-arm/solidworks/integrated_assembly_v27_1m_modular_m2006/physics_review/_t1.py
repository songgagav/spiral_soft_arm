import sys,json,math
sys.path.insert(0,'.')
import v30_layout as vl
import v30_hollow as vh
lay=vl.the_layout()
rows={r['j']:r for r in json.loads(open('_v30_cad.json',encoding='utf-8').read())['the_rows']}
for j in (41,35,21):
    r=rows[j]
    s,vs=vh.build_hollowed(lay,j,r['r_face'],r['r_bore'],3.0,solid_mode=True)
    h,vh_=vh.build_hollowed(lay,j,r['r_face'],r['r_bore'],3.0,solid_mode=False)
    print("j=%2d r_out=%6.2f r_bore=%6.2f  solid=%9.0f hollow=%9.0f  save=%5.1f%%  solids=%s"%(
        j,lay.unit(j).r_out_max,r['r_bore'],vs,vh_,100*(1-vh_/vs), len(h.Solids()) if h is not None else -1))
    sys.stdout.flush()
