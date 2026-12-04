import zipfile, sys, re
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
P=r"E:/Spiral_Robots/参考文件/OpenSpiRobs/02_原始论文与打印模型/打印模型/A1_仓库示例打印工程.3mf"
z=zipfile.ZipFile(P)
print(z.read("Metadata/plate_1.json").decode("utf-8", "replace"))
print()
print(z.read("3D/3dmodel.model").decode("utf-8","replace")[:3000])
