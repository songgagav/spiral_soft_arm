from supportmatrix import *
from windingprint import test
if __name__=='__main__':
 jobs=[(0,o)for o in [('hole01',.45,55,0,False,False),('hole02',.45,42,0,True,False),('hole03',.7,42,0,True,True),('hole04',.45,42,0,False,True),('hole05',.6,55,0,True,False),('hole06',1.3,55,0,False,False)]]
 res={}
 with cf.ThreadPoolExecutor(2)as e:
  for i,p in e.map(slicejob,jobs):
   test(p);r=spans(p,i);debug(p.name,r['桥接最长空段'][0],r['悬垂最长空段'][0]);res[p.name]=r
 write(LOG/'线盘去孔内支撑对照.json',res)
