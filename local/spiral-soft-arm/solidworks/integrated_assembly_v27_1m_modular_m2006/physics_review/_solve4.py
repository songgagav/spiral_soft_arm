import math, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
from v29_arm import layout_fractional, c_factor

def arm(dth, gapk, elastic, N=42, tipdia=5.0, target=1000.0):
    def ud(b):
        prim=layout_fractional(1.0,b,dth,N)
        tip=2.0*max(y for x,y in prim[0])
        cs=[];hs=[];ajs=[];bjs=[]
        for poly in prim:
            P0,P1,Q1,Q0=poly; xo=Q0[0]
            cs.append(Q1[0]-xo);hs.append(P0[1]);ajs.append(P0[0]-xo);bjs.append(P1[0]-xo)
        return tip,cs,hs,ajs,bjs
    def bld(b):
        tip,cs,hs,ajs,bjs=ud(b); a=tipdia/tip
        eb=math.exp(2*math.pi*b); cf=c_factor(b)
        taper=2*math.atan(b*(eb-1)/(math.sqrt(1+b*b)*(eb+1)))
        m=math.tan(elastic/100.0*taper/2); l_vtip=cf*a*math.sqrt(1+b*b)/b
        cr=lambda x: max(m*(x+l_vtip),0.20)
        rows=[];X=0.0
        for j in range(N):
            c_j=cs[j]*a;h_j=hs[j]*a;a_j=ajs[j]*a;b_j=bjs[j]*a
            rc=cr(X+0.5*c_j);rb=rc+0.02;g=gapk*rc
            xl=a_j*rb/h_j;xh=c_j-(c_j-b_j)*rb/h_j
            rows.append(dict(x0=X+xl,x1=X+xh,L=xh-xl,r_out=h_j,r_bore=rb,gap=g,rc=rc))
            X=X+c_j+g
        base=2.0*max(y for x,y in layout_fractional(1.0,b,dth,N)[-1])*a
        return X, base, rows, m, l_vtip, taper, a
    # bisect b for the length
    lo,hi=0.05,0.30
    flo=bld(lo)[0]-target; fhi=bld(hi)[0]-target
    if flo*fhi>0: return None
    for _ in range(90):
        mid=0.5*(lo+hi); fm=bld(mid)[0]-target
        if flo*fm<=0: hi=mid; fhi=fm
        else: lo=mid; flo=fm
    b=0.5*(lo+hi)
    L,base,rows,m,lv,taper,a=bld(b)
    return b,L,base,rows,m,lv,taper,a

print("=== THE 1 m ARM: 42 units, the tip's dia 5 mm, the length 1000 mm ===")
print("the base's diameter that results, under different assumptions:")
print()
cases=[("the baseline (dTheta 30, gap 0.528 r, elastic 10%)",30.0,0.528,10.0),
       ("the gap 0.40 r",30.0,0.40,10.0),
       ("the gap 0.45 r",30.0,0.45,10.0),
       ("the gap 0.60 r",30.0,0.60,10.0),
       ("the gap 0.70 r",30.0,0.70,10.0),
       ("the elastic 5%",30.0,0.528,5.0),
       ("the elastic 12.5%",30.0,0.528,12.5),
       ("dTheta 29",29.0,0.528,10.0),
       ("dTheta 28",28.0,0.528,10.0),
       ("dTheta 31",31.0,0.528,10.0)]
for label,dth,gapk,el in cases:
    r=arm(dth,gapk,el)
    if r is None: print("  %-50s no root" % label); continue
    b,L,base,rows,m,lv,taper,a=r
    print("  %-50s b=%.6f  the base's dia=%8.3f  the taper=%5.2f deg  a=%.4f"
          % (label,b,base,math.degrees(taper),a))
print()
print("the paper says: 42 units, the tip's dia 5 mm, the base's dia 12 cm, the length 1 m")
