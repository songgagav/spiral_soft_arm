from pathlib import Path
import shutil,csv,sys
sw=Path(__file__).resolve().parents[2]/'_sw_motion_studies'
def make(case,m='M2006'):
 old=sw/'v54'/m;fresh=sw/'v58'/m
 dest=sw/'v58'/'lab'/case/m
 dest.mkdir(parents=True,exist_ok=True)
 rows=list(csv.reader((fresh/'mapping.tsv').open(encoding='utf8'),delimiter='\t'))
 active={r[0]:r for r in rows}
 n=0
 for p in old.glob('*.SLD*'):
  if p.name.startswith('~'):continue
  t=p
  if p.name in active:
   a=active[p.name];q=a[4]
   if case=='fresh' or (case=='density' and not q) or (case=='solid' and q) or (case=='arm' and 'arm_module_' in q) or (case=='rot' and 'arm_module_' not in q and q) or (case=='onlyref' and '配合引用' in a[-1]) or (case=='few' and '代理' in a[-1]):
    t=fresh/p.name;n+=1
  dst=dest/p.name
  if not dst.exists():shutil.copyfile(t,dst)
 print(m,case,n,len(list(dest.glob('*.SLD*'))))
if __name__=='__main__':
 for c in sys.argv[1:]:make(c)
