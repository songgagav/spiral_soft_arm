import math, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
from v29_arm import layout_fractional, c_factor

P=0.5; DTH=30.0; ELASTIC=10.0; GAP_OVER_CORE=0.528; PAD=0.02

def unit_data(b,N):
    prim=layout_fractional(1.0,b,DTH,N)
    tip=2.0*max(y for x,y in prim[0]); base=2.0*max(y for x,y in prim[-1])
    cs=[];hs=[];ajs=[];bjs=[]
    for poly in prim:
        P0,P1,Q1,Q0=poly; xo=Q0[0]
        cs.append(Q1[0]-xo); hs.append(P0[1]); ajs.append(P0[0]-xo); bjs.append(P1[0]-xo)
    return tip,base,cs,hs,ajs,bjs,prim

def build(b,N,a):
    tip,base,cs,hs,ajs,bjs,prim = unit_data(b,N)
    eb=math.exp(2*math.pi*b); cf=c_factor(b)
    taper=2*math.atan(b*(eb-1)/(math.sqrt(1+b*b)*(eb+1)))
    m=math.tan(ELASTIC/100.0*taper/2)
    l_vtip=cf*a*math.sqrt(1+b*b)/b
    def core_r(x): return max(m*(x+l_vtip),0.20)
    rows=[]; X=0.0
    for j in range(N):
        c_j=cs[j]*a; h_j=hs[j]*a; a_j=ajs[j]*a; b_j=bjs[j]*a
        rc=core_r(X+0.5*c_j); r_bore=rc+PAD; gap=GAP_OVER_CORE*rc
        x_lo=a_j*r_bore/h_j; x_hi=c_j-(c_j-b_j)*r_bore/h_j
        rows.append(dict(x0=X+x_lo,x1=X+x_hi,L=x_hi-x_lo,r_out=h_j,r_bore=r_bore,gap=gap,rc=rc))
        X=X+c_j+gap
    return rows,X,tip*a,base*a,m,l_vtip,taper,prim

def solve_b_for_length(N, target=1000.0, tipdia=5.0):
    def length_for(b):
        tip,_,_,_,_,_,_ = unit_data(b,N)
        a=tipdia/tip
        rows,L,_,_,_,_,_,_=build(b,N,a)
        return L
    lo,hi=0.08,0.25
    if length_for(lo)*length_for(hi)>0: return None
    for _ in range(80):
        mid=0.5*(lo+hi)
        if length_for(lo)*length_for(mid)<=0: hi=mid
        else: lo=mid
    return 0.5*(lo+hi)

print("=== THE ROBUSTNESS OF THE RESULT ===")
print()
print("Vary the assumptions and see what the base's diameter comes out at:")
print()
rows=[]
for label, dth, gapk, elastic, tipd in (
        ("the baseline (dTheta 30, gap 0.528r, 10%, tip 5)", 30.0, 0.528, 10.0, 5.0),
        ("the gap 0.40 r", 30.0, 0.40, 10.0, 5.0),
        ("the gap 0.65 r", 30.0, 0.65, 10.0, 5.0),
        ("the gap 0.528 r, the elastic 5%", 30.0, 0.528, 5.0, 5.0),
        ("the gap 0.528 r, the elastic 15%", 30.0, 0.528, 15.0, 5.0),
        ("dTheta 29 deg", 29.0, 0.528, 10.0, 5.0),
        ("dTheta 31 deg", 31.0, 0.528, 10.0, 5.0),
        ("the tip's dia 5.5", 30.0, 0.528, 10.0, 5.5),
        ("the tip's dia 4.5", 30.0, 0.528, 10.0, 4.5),
    ):
    # redo the solve with this dtheta
    def ud(b,N):
        prim=layout_fractional(1.0,b,dth,N)
        tip=2.0*max(y for x,y in prim[0]); base=2.0*max(y for x,y in prim[-1])
        cs=[];hs=[];ajs=[];bjs=[]
        for poly in prim:
            P0,P1,Q1,Q0=poly; xo=Q0[0]
            cs.append(Q1[0]-xo);hs.append(P0[1]);ajs.append(P0[0]-xo);bjs.append(P1[0]-xo)
        return tip,base,cs,hs,ajs,bjs
    def bld(b,N,a):
        tip,base,cs,hs,ajs,bjs=ud(b,N)
        eb=math.exp(2*math.pi*b); cf=c_factor(b)
        taper=2*math.atan(b*(eb-1)/(math.sqrt(1+b*b)*(eb+1)))
        m=math.tan(elastic/100.0*taper/2); l_vtip=cf*a*math.sqrt(1+b*b)/b
        cr=lambda x: max(m*(x+l_vtip),0.20)
        rows_=[];X=0.0
        for j in range(N):
            c_j=cs[j]*a;h_j=hs[j]*a;a_j=ajs[j]*a;b_j=bjs[j]*a
            rc=cr(X+0.5*c_j);rb=rc+PAD;g=gapk*rc
            xl=a_j*rb/h_j; xh=c_j-(c_j-b_j)*rb/h_j
            rows_.append((X+xl,X+xh,xh-xl,h_j,rb,g,rc)); X=X+c_j+g
        return rows_,X,tip*a,base*a,m,l_vtip,taper
    def L_for(b):
        tip,_,_,_,_,_=ud(b,42); a=tipd/tip
        return bld(b,42,a)[1]
    lo,hi=0.08,0.25
    for _ in range(70):
        mid=0.5*(lo+hi)
        if L_for(lo)*L_for(mid)<=0: hi=mid
        else: lo=mid
    b=0.5*(lo+hi)
    tip,_,_,_,_,_=ud(b,42); a=tipd/tip
    rws,L,tipd2,based,m,lv,taper=bld(b,42,a)
    print("  %-52s b=%.6f  the base's dia=%8.3f  (the taper %.3f deg)"
          % (label, b, based, math.degrees(taper)))
