from validation import *
import shutil
P0=D/'P0复查'
def release():
 paths={}
 def add(folder,root,names):
  for name in names.split():
   p=root/name
   assert p.is_file(),p
   rel=folder+('/'if folder else '')+p.name
   assert rel not in paths
   paths[rel]=p
 add('',P0,'首件复查结论与边界.md')
 add('01_制作包核对',LOG,'制作压缩包.json 制作版本核对.json 制作文件校验值.json 装配书目录与工序.json 清单复查.json 独立零件核对.json 逐件物料映射.json')
 add('02_线束与安装',P0,'电池软线与降盖拔插.json C610板端挡块.json')
 add('03_打印与穿线',P0,'锁销与横孔双侧切片匹配.json 短臂方母和锁销.json 锁销横孔试穿.json 线盘孔位与排线对比.json')
 add('03_打印与穿线',LOG,'打印盘初筛.json 打印盘光筒孔口轴向偏移.json 切片参数.json 按对象支撑设置.json 逐层承托复核.json 全盘挤出路径核对.json 逐件打印来源与体积差.json 腱线逐层试穿.json 最终支撑方案.json')
 add('03_打印与穿线',P0,'梢段与试片逐层出料.json')
 add('04_传动与卡持',LOG,'C610扣入与止退.json C620退扣与开关.json 齿面一周初筛.json 伞齿轮安装误差响应.json')
 add('06_供电与通信',P0,'供电和通信复查.md 供电和通信参数复算.json')
 for c in CONFIGS:
  for folder,base,suffixes in [
   ('01_制作包核对',LOG,'回读总装 整机几何复查'),('02_线束与安装',P0,'总线束实体复核 总线束路径 外部插拔与手指 带线工具空间 装入与抽出连续扫掠'),('03_打印与穿线',P0,'实绕几何 燕尾锁销止退带 压配与横销止退边界 末段横孔与梢段过渡'),('04_传动与卡持',P0,'轴承与一体定位 轴承进场和外圈压套 轮位与轴肩 外轴筒三件同孔 外轴筒逐件压套与进场 下罩板卡持与释放 下罩板拆装手位'),('05_装配回放',P0,'竖直托持 同工序分件进场 正装反拆复装'),('05_装配回放',LOG,'逐步进场投影 逐钉工具空间 关键进场实体复核 装配次序')]:
   add(folder+'/'+c,base,' '.join(c+s+'.json' for s in suffixes.split()))
  add('02_线束与安装/'+c,P0,c+'总线束中心线与接头.step')
  parts=read(P0/(c+'实绕几何.json'))
  assert len(parts)==6 and all(not v['干涉'] and not v.get('结头包络干涉') for v in parts.values())
  assert len(read(P0/(c+'正装反拆复装.json'))['物料状态'])==3*len(build(c))
 h=read(LOG/'齿面一周初筛.json')
 assert len(h)==6 and all(len(v)==720 and max(val for _,val in v)<1.e-4 for v in h.values())
 a=read(LOG/'制作压缩包.json')
 assert digest(R/a['包'])==a['sha256']
 tmp=TMP/'audit58.tmp';path=R/'SpiRobs_v59_双机型工程复查包.zip'
 title='SpiRobs_v59_工程复查/'
 hashes={}
 with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
  for name,p in sorted(paths.items()):
   data=p.read_bytes()
   if p.suffix=='.json':
    obj=json.loads(data.decode('utf-8-sig'))
    def scrub(x):
     if isinstance(x,list):return [scrub(t)for t in x]
     if isinstance(x,dict):return {k:scrub(v)for k,v in x.items()}
     if isinstance(x,str)and re.match('^[A-Za-z]:',x):return Path(x).name
     return x
    data=json.dumps(scrub(obj),ensure_ascii=False,indent=1,allow_nan=False).encode('utf-8')
   hashes[name]=hashlib.sha256(data).hexdigest()
   z.writestr(title+name,data)
  z.writestr(title+'复查文件校验值.json',json.dumps(hashes,ensure_ascii=False,indent=1).encode())
 with zipfile.ZipFile(tmp)as z:
  assert not z.testzip() and len(z.namelist())==len(hashes)+1
  ref=json.loads(z.read(title+'复查文件校验值.json'))
  for k,v in ref.items():assert hashlib.sha256(z.read(title+k)).hexdigest()==v
 tmp.replace(path)
 out=dict(包=path.name,文件=len(hashes)+1,字节=path.stat().st_size,sha256=digest(path),配套制作包=a['sha256'])
 write(LOG/'工程复查压缩包.json',out);debug(out)
if __name__=='__main__':release()
