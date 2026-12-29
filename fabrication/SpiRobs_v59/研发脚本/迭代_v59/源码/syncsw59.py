from model import *
import shutil,csv
root=R/'_sw_motion_studies'
old=root/'v58'
def update(c):
 m=c[:5];j=3+CONFIGS.index(c)
 source=old/'solved'/m;d=old/'release59'/m
 (d/'confirmed58').mkdir(exist_ok=True,parents=True)
 (d/'input').mkdir(exist_ok=True)
 orig=root/'v54'/m
 target=m+'_v52arm'+str(j)+'.SLDPRT'
 for f in source.glob('*.SLDPRT'):
  if f.name.startswith('~'):continue
  p=d/f.name
  if not p.exists():shutil.copyfile(f if f.name!=target else orig/f.name,p)
 asm=m+'_spatial_integrated.SLDASM'
 if not (d/asm).exists():shutil.copyfile(orig/asm,d/asm)
 rows=list(csv.reader((source/'mapping.tsv').open(encoding='utf-8'),delimiter='\t'))
 check=read(D/'运动复查/切片有效体积.json')
 for row in rows:
  if row[0]==target:
   mass=check[c+'柔性臂段 %02d'%(j+1)]['体积分数']
   q=final(c)[row[4]]
   z=397.442507727025 if j==3 else 783.76879550728
   v=q.translate((0,0,-z));row[1]='v59_end_'+m+'.step'
   row[2]=str(round(1200.*mass,8));row[3]=str(v.Volume(1.e-6)*1.e-9);row[5]='V59末段有效密度'
   cq.exporters.export(v.Solids()[0],str(d/'input'/row[1]))
   debug(c,row,round(float(row[2])*float(row[3])*1000.,5))
  else:
   marker=row[0]+'.txt';shutil.copyfile(source/'confirmed58'/marker,d/'confirmed58'/marker)
   assert (source/row[0]).read_bytes()==(d/row[0]).read_bytes()
 with (d/'mapping.tsv').open('w',encoding='utf8',newline='')as f:csv.writer(f,delimiter='\t').writerows(rows)
 write(D/'运动复查'/(c+'运动件映射.json'),rows)
 shutil.copyfile(R/'迭代_v58/运动复查'/(m+'参考惯量处理.json'),D/'运动复查'/(m+'参考惯量处理.json'))
for c in CONFIGS:update(c)
s=(old/'Solver58.cs').read_text(encoding='utf-8-sig').replace('Solver58','Solver59').replace('V58 ','V59 ').replace('study58_','study59_')
s=s.replace('new double[]{0,0,0}};','new double[]{0,0,0}};')
(old/'Solver59.cs').write_text(s,encoding='utf-8')
