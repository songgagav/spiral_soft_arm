from escplate import *
from scipy.optimize import differential_evolution
def matrix2(angle):
 a=np.deg2rad(angle);return np.array([[np.cos(a),np.sin(a)],[-np.sin(a),np.cos(a)]])
def corners(v):
 b=box(v);return np.array([[b[i],b[j]] for i in [0,3] for j in [1,4]])
parts=snaps()
def find(bx,cy1,cy2):
 sets=[v for v in parts]
 base=np.array([corners(v) for v in sets])
 base[7,:,0]+=bx+4.95
 base[0,:,1]+=cy1+6.5
 base[4,:,1]+=cy2-16.2
 plug=np.array([[x,y] for x in [1.95,10.65] for y in [-42.,-21.]])
 def score(opt,show=False):
  x,y,t=opt;r=matrix2(t);pos=np.array([x,y])
  b=base@r+pos
  bx=b[:,:,0];by=b[:,:,1]
  h=np.min(np.stack([np.sqrt(bx*bx+by*by)-80.,(127.-bx-by*.57735)*.866,.5*bx-.866025*by]),axis=(0,2))
  lap=(np.array([80.639,52.33])-pos)@r.T
  dist=np.linalg.norm(np.maximum(abs(lap-[0,.1])-[11.2,25.1],0))-4.6
  m=(np.array([110.,-29])-pos)@r.T
  gap=np.linalg.norm(np.maximum(abs(m-[6.30,-31.5])-[4.35,10.5],0))-16.60
  if show:debug('contact',h.round(2),'d',dist,'g',gap,'center',opt)
  return -min(h.min()+.45,dist,gap)+np.sum(np.minimum(h,0)**2)*.04
 q=differential_evolution(score,[(86,96),(12,28),(-27.,1.)],seed=321,tol=.0003)
 score(q.x,True)
if __name__=='__main__':
 for bx,cy1,cy2 in [(-4.95,-6.5,16.2),(4.8,-6.5,16.2),(4.8,-4.5,13.5),(4.8,-3.6,12.5),(4.8,-2.8,12.0),(4.8,-2.5,11.45)]:find(bx,cy1,cy2)
