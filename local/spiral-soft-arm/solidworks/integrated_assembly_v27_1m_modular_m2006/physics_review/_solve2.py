import math, sys
import numpy as np
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
from v29_arm import layout_fractional, c_factor

P=0.5
TIP_DIA=5.0; BASE_DIA=120.0; LENGTH=1000.0
DTH=30.0
ELASTIC=10.0
GAP_OVER_CORE=0.528
PAD=0.02

def unit_data(b, N):
    """for a=1: the tip's dia, the base's dia, the unit's c_j, the h_j"""
    prim=layout_fractional(1.0,b,DTH,N)
    tip = 2.0*max(y for x,y in prim[0])
    base= 2.0*max(y for x,y in prim[-1])
    cs=[]; hs=[]
    for poly in prim:
        P0,P1,Q1,Q0=poly; xo=Q0[0]
        cs.append(Q1[0]-xo); hs.append(P0[1])
    return tip, base, cs, hs, prim

def build(b, N, a):
    """lay out the units with the measured gap law; return the geometry"""
    tip,base,cs,hs,prim = unit_data(b,N)
    eb=math.exp(2*math.pi*b); cf=c_factor(b)
    taper=2*math.atan(b*(eb-1)/(math.sqrt(1+b*b)*(eb+1)))
    m=math.tan(ELASTIC/100.0*taper/2)
    l_vtip=cf*a*math.sqrt(1+b*b)/b
    def core_r(x): return max(m*(x+l_vtip), 0.20)
    rows=[]; X=0.0
    for j in range(N):
        c_j=cs[j]*a; h_j=hs[j]*a
        # the bore follows the core at the unit's mid
        mid=X+0.5*c_j
        rc=core_r(mid); r_bore=rc+PAD
        gap=GAP_OVER_CORE*rc
        # the unit's ends are cut at the bore's radius
        # a_j and b_j from the layout
        P0,P1,Q1,Q0=prim[j]; xo=Q0[0]
        a_j=(P0[0]-xo)*a; b_j=(P1[0]-xo)*a
        x_lo=a_j*r_bore/h_j
        x_hi=c_j-(c_j-b_j)*r_bore/h_j
        rows.append(dict(x0=X+x_lo, x1=X+x_hi, L=x_hi-x_lo, r_out=h_j,
                         r_bore=r_bore, gap=gap, rc=rc))
        X=X+c_j+gap
    return rows, X, tip*a, base*a, m, l_vtip, taper

def errors(b,N):
    """(length error, base-diameter error) for the given b, N"""
    tip0,_,_,_,_ = unit_data(b,N)
    a = TIP_DIA/tip0
    rows, Ltot, tipd, based, m, lv, taper = build(b,N,a)
    return (Ltot-LENGTH, based-BASE_DIA), rows, a, (m,lv,taper)

# the base's dia / tip's dia = B/T; and the length / tip's dia
# scan N and b
print("   N     b        the length    the base's dia   the tip's dia")
cands=[]
for N in range(30,70):
    # for each N find the b that gives the length 1000 (bisect on the length)
    lo,hi=0.08,0.22
    f=lambda bb: errors(bb,N)[0][0]
    if f(lo)*f(hi)>0: continue
    for _ in range(60):
        mid=0.5*(lo+hi)
        if f(lo)*f(mid)<=0: hi=mid
        else: lo=mid
    b=0.5*(lo+hi)
    e,rows,a,extra = errors(b,N)
    cands.append((abs(e[1]), N, b, e[0], e[1], extra, a))
    if N%2==0:
        print("  %3d  %.6f   %10.3f    %10.3f" % (N,b,e[0]+LENGTH,e[1]+BASE_DIA))
cands.sort()
print()
print("the best N (the base's diameter closest to 120):")
for err,N,b,eL,eB,extra,a in cands[:6]:
    print("   N=%3d  b=%.7f  the length=%.3f (err %+.3f)  the base's dia=%.3f (err %+.3f)"
          % (N,b,eL+LENGTH,eL,eB+BASE_DIA,eB))
