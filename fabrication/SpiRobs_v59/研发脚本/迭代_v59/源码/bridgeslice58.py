from fitpilot58 import *
from model import final,zrot,ex
import fitpilot58 as trial
import zipfile,re
def test(i,dr):
 cfg=CONFIGS[0 if i==27 else 1];idx=3 if i==27 else 4;m=idx+1;n='柔性臂段 %02d'%m
 src=plates[i];folder=TMP/'横孔一体补强';folder.mkdir(parents=True,exist_ok=True);dst=folder/(str(i)+'.3mf')
 orig=path_map(src)[n];info=read(LOG/'腱线逐层试穿.json')[str(i)+'_'+n]
 x,y,z=info['位置'];a=info['方向']+30.;p=read(MDIR/cfg/'index.json')
 z=orig.bounds[1,2]-p[label(m)]['bbox'][5]
 z0=read(TMP/'armfit'/cfg/'index.json')[label(idx)]['高度']
 center=z0+z
 with zipfile.ZipFile(src)as source,zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED,compresslevel=3)as archive:
  for tag in source.namelist():
   raw=source.read(tag)
   if tag.lower().endswith('.model'):
    def resize(item):
     block=item[0]
     if not (('name="'+n+'"').encode()in block):return block
     import trimesh as tm
     direction=np.r_[np.array([1.,0.])@rot(a),0.]
     pt=np.array([x,y,center]);cut=tm.creation.cylinder(1.65+dr,segment=np.array([pt-24.*direction,pt+24.*direction]),sections=180)
     pads=[]
     for j in [0,1]:
      piece=cq.Shape.importBrep(str(folder/(str(i)+'_r'+str(j)+'.brep')))
      vv,ff=zrot(piece,a-30.).translate((x,y,z)).tessellate(.01,.05)
      pad=tm.Trimesh(vertices=np.array([p.toTuple()for p in vv]),faces=np.array(ff))
      assert pad.is_volume
      pads.append(pad)
     new=tm.boolean.difference([tm.boolean.union([orig]+pads,engine='manifold'),cut],engine='manifold')
     assert new.is_volume
     vertices=b''.join(b'<vertex x="%.9f" y="%.9f" z="%.9f"/>'%tuple(v)for v in new.vertices)
     faces=b''.join(b'<triangle v1="%d" v2="%d" v3="%d"/>'%tuple(t)for t in new.faces)
     objxml=b'<mesh><vertices>'+vertices+b'</vertices><triangles>'+faces+b'</triangles></mesh>'
     return re.sub(rb'<mesh>.*?</mesh>',objxml,block,flags=re.S)
    raw=re.sub(rb'<object\s[^>]*>.*?</object>',resize,raw,flags=re.S)
   archive.writestr(tag,raw)
 obj=path_map(dst)[n]
 assert obj.is_volume and obj.volume>orig.volume,(orig.volume,obj.volume,obj.is_watertight)
 g=final(cfg)[label(m)]
 cutter=zrot(cyl(np.array([-24.,0.,z0]),ex,1.65+dr,48.),30.)
 q=cq.Shape.importBrep(str(folder/(str(i)+'.brep')))
 assert q.isValid()and len(q.Solids())==1
 dv=g.Volume(1.e-6)-q.Volume(1.e-6)
 approx=orig.volume-obj.volume
 debug('cut',dv,approx)
 assert abs(approx/dv-1.)<.055,(dv,approx)
 q.exportBrep(str(folder/(str(i)+'.brep')))
 import blockpaint
 clean=folder/(str(i)+'clean.3mf')
 with zipfile.ZipFile(dst)as f,zipfile.ZipFile(clean,'w',zipfile.ZIP_DEFLATED)as z:
  for tag in f.namelist():
   blob=f.read(tag)
   if tag.endswith('.model'):blob=re.sub(rb' paint_supports=\x22[^\x22]*\x22',b'',blob)
   if tag=='Metadata/Slic3r_PE_model.config':
    import xml.etree.ElementTree as ET
    rt=ET.fromstring(blob);found=False
    for vol in rt.findall('object'):
     if vol.find("metadata[@key='name']").get('value')==n:
      vol.find('volume').set('lastid',str(len(obj.faces)-1));found=True
    assert found
    blob=ET.tostring(rt,encoding='utf-8',xml_declaration=True)
   z.writestr(tag,blob)
 fresh=folder/(str(i)+'paint.3mf');blockpaint.paint(i,fresh,src=clean)
 res=trial.assessnew(i,.2,fresh,folder)
 res.update(半径增量=dr,实体增加立方毫米=round(-dv,4),试盘网格增量=round(-approx,4))
 write(folder/(str(i)+'孔.json'),res)
if __name__=='__main__':
 trial.pinset={22:needles(22),25:needles(25)}
 for k in [.05]:
  for i in [27,24]:test(i,k)
