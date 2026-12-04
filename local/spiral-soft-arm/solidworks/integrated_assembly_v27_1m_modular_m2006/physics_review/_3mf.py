import zipfile, sys, re, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
P=r"E:/Spiral_Robots/参考文件/OpenSpiRobs/02_原始论文与打印模型/打印模型/A1_仓库示例打印工程.3mf"
z=zipfile.ZipFile(P)
names=z.namelist()
print("the entries: %d" % len(names))
for n in names[:40]: print("   %-50s %8d" % (n, z.getinfo(n).file_size))
