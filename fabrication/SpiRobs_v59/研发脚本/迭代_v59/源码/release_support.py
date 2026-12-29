from validation import *
from printaudit import path_map
from sliceplates import plates
import shutil
def update():
 src=TMP/'isoxy115'/plates[0].name
 old=path_map(plates[0]);new=path_map(src)
 assert set(old)==set(new)
 for k,v in old.items():assert np.array_equal(v.vertices,new[k].vertices) and np.array_equal(v.faces,new[k].faces)
 shutil.copyfile(src,plates[0])
 details={}
 for i in [23,24,26,27,28]:
  r=read(TMP/'support_wide45'/f'{i}_result.json')
  assert not r['左下区'] and not r['越界']
  assert all(a['孔内']==0 and a['本体不通']==0 for a in r.values()if isinstance(a,dict)and '孔内'in a)
  details[str(plates[i].relative_to(PRINT))]=r
 result=read(LOG/'isoxy115线盘与导向逐层.json')
 for a in result.values():
  for k in ['穿线孔','承力销孔']:
   assert all(x['疑点线段']==0 for x in a[k].values())
  assert '支撑'not in a['导向块']
 details['通用01']=dict(通孔=result,复切=read(TMP/'isoxy115/rows.json'))
 write(LOG/'最终支撑方案.json',details)
 p=PRINT/'制作须知.md'
 t=p.read_text(encoding='utf-8-sig')
 note="""## 打印之前先设支撑

以下设置优先于通用切片预设。3MF 不保证在拓竹软件内保留逐件工艺。导入后按对象复核，未确认前不要直接开打。

| 盘或物体 | 设置 |
|---|---|
| 两种臂长 TPU 01、TPU 02 与梢端试片 | 支撑与模型的 XY 间距 0.45 mm。全局支撑，保留单元间的外部托料。逐层检查三条腱孔内部必须留空。特别检查根部前 60 mm。 |
| 通用 01 的三只光筒线盘 | 只对线盘设支撑 XY 间距 1.15 mm、支撑间距 1.0 mm、强制支撑层数 0。保留上挡边下的支撑。小穿线孔、横向传动销孔和中心孔要留空。 |
| 通用 01 的三个导向块 | 关闭这三个对象的自动与强制支撑。保持盘内孔口朝上方向。 |
| 通用 01 的六边形防护件 | 该件仍启用支撑，支撑 XY 间距 0.22 mm。不要将整盘改为仅从热床生成支撑。 |

参考试切采用 PrusaSlicer 2.8.1 的贴合式支撑，阈值 55°、接触距离 0.16 mm、界面 3 层、普通支撑间距 1.6 mm，前 17 层强制支撑，线盘和导向块除外。不同切片器的角度和参数含义可能不同，以逐层预览为准。TPU 02 使用三层底筏。长臂 TPU 01 重点看约 102 mm 高度的悬垂，先试片，再单盘试打。拆除开放单元间的支撑后逐段穿线，遇阻退回清理。

"""
 if '## 打印之前先设支撑' not in t:t=t.replace('## 取件',note+'## 取件')
 p.write_text(t,encoding='utf-8-sig')
 (LOG/'支撑修订说明.md').write_text("""# 首件打印复查

制作包采用《制作须知》逐件设置。最终支撑方案.json 覆盖早期同盘记录。其他盘沿用全盘挤出路径核对及逐层承托复核。PrusaSlicer 试切仅核对数字路径，未向打印机发送指令。

逐层将挤出中心线与 0.5 mm 腱线名义路径比对，在 3MF 截面向 24 个方向探测，1 mm 内至少 22 个方向遇壁计为孔内。两种臂长第一段原支撑干涉疑点分别为 228 和 260 个通道层次，调整 XY 间距后均为零。孔口和开放区仍需拆除支撑。该判据不能排除小范围堵孔、拉丝或热收缩。

三只线盘和三个导向块复切后未检出穿线和传动销路径上的料道侵入。销孔按矩形料道估计最小余量约 0.011 mm，不能据此保证压配。线盘挡边最长连续无承托段估计 6.68 mm，长臂 TPU 01 悬垂局部约 8.20 mm，打印后检查塌边。尚未完成实物试打、实物穿线、真实线束装拆和新版 SW 动力学验证。
""",encoding='utf8')
 archive()
if __name__=='__main__':update()
