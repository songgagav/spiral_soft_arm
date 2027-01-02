<p align="center">
  <img src="docs/showcase/spirobs.jpg" width="100%" alt="SpiRobs 三腱软体机械臂。M2006 短臂的去罩装配视图，臂体由根部向梢端逐级收合。">
</p>

<p align="center">
  <a href="fabrication/SpiRobs_v59/首件制作/制作须知.md"><strong>制作须知</strong></a>　 · 　<a href="fabrication/SpiRobs_v59/首件制作/硬件与制造清单.pdf"><strong>硬件清单</strong></a>　 · 　<a href="fabrication/SpiRobs_v59/首件制作/装配说明书.pdf"><strong>装配图册</strong></a>　 · 　<a href="fabrication/SpiRobs_v59/运动复查/先读我.md"><strong>运动算例</strong></a>　 · 　<a href="design-tool/README.md"><strong>设计工具</strong></a>
</p>

**SpiRobs** 用三根独立收放的腱线控制一条逐渐收细的软臂。三套电机和线盘留在基座内，腱线从臂根穿过凹三角单元，在梢端打结固定。改变三根线的相对长度，就能改变臂体弯曲的方向和幅度。

## 选择一套装配

首台样机选用 **544 mm 短臂**。两款机型共用一份装配说明书。先选定一行，再取对应的电机、电调、托板和臂段。

| 配置 | 臂体 | 驱动 | STEP 总装 | X1C 打印盘 |
| :--- | :--- | :--- | :--- | :--- |
| **短臂 · 首件** | 544 mm · 4 段 | M2006 + C610 | [短臂总装 ↗](fabrication/SpiRobs_v59/首件制作/试配总装/M2006_544mm试配总装.step.zip) | [电机模块](fabrication/SpiRobs_v59/首件制作/打印盘/02_电机模块/M2006/) · [臂段](fabrication/SpiRobs_v59/首件制作/打印盘/03_机械臂模块/544mm/) |
| **长臂** | 1000 mm · 5 段 | M3508 + C620 | [长臂总装 ↗](fabrication/SpiRobs_v59/首件制作/试配总装/M3508_1000mm试配总装.step.zip) | [电机模块](fabrication/SpiRobs_v59/首件制作/打印盘/02_电机模块/M3508/) · [臂段](fabrication/SpiRobs_v59/首件制作/打印盘/03_机械臂模块/1000mm/) |

两套都需要一份[通用打印盘](fabrication/SpiRobs_v59/首件制作/打印盘/01_通用/)。单件补打、外购和 CNC 加工可按[独立零件模型](fabrication/SpiRobs_v59/首件制作/零件模型/)查找。总装文件下载后解压，用支持 STEP 的软件打开。

> **版本说明**　上表链接指向 [V59 断电试配资料](fabrication/SpiRobs_v59/)。封面和下图取自 V64 研发模型，部分外罩和支承件已隐藏。选件、孔位与装配顺序请以同版图册和模型为准。

## 一根腱线怎样带动臂体

![V64 结构分解。左为伞齿和光面线盘，中为三条腱线从线盘进入臂根的路径，右为三路电机、电调和线束。](docs/showcase/assemblies.jpg)

1. **换向与收线**　电机轴带动主动伞齿，经过 90° 换向驱动光面线盘。腱线穿过盘孔固定，预留安全圈后从盘底引出。
2. **导向与弯曲**　三根线从不同方向进入臂根，各走一条通道。中图的彩线沿模型中心线绘制，显示被臂体遮住的路径。
3. **分路维护**　每路电机、电调和反馈线装在同一块托板上。检修时按路号分开供电与 CAN 接头，目标托板可单独取出。

## 相同收线量下，梢端移动了多远？

在 V59 的 `DA` 算例中，A 盘收线 **10.25 mm**，B、C 盘各放线 **5.125 mm**。经过 1 秒，短臂梢端沿 X 轴移动 **154.39 mm**，长臂移动 **290.85 mm**。

![两套 SolidWorks Motion 算例的梢端横移曲线。每条曲线使用 101 帧，圆点间隔 0.25 秒。](docs/showcase/v59-tip-travel.svg)

图中每条曲线使用 101 帧，圆点间隔 0.25 秒。数据来自分段刚体运动算例，反映给定驱动下的几何位移。实物负载能力和 TPU 应力需单独验证。

[短臂原始数据](fabrication/SpiRobs_v59/运动复查/时程/M2006_544mm/DA.csv)　·　[长臂原始数据](fabrication/SpiRobs_v59/运动复查/时程/M3508_1000mm/DA.csv)　·　[全部 18 个算例](fabrication/SpiRobs_v59/运动复查/先读我.md)　·　[工程复查](fabrication/SpiRobs_v59/工程复查/首件复查结论与边界.md)

<details>
<summary><strong>查看三维回放或在 SolidWorks 中复算</strong></summary>

下载[双机型三腱回放](fabrication/SpiRobs_v59/运动复查/双机型三腱回放.html)后，在本地浏览器中打开。选择机型和工况，切换“放大传动”和“连续重建”，对照线盘转动与整臂轮廓。

复算时，保留[原生装配](fabrication/SpiRobs_v59/运动复查/原生装配/)中同一机型的完整文件。打开对应的 `.SLDASM`，启用 SOLIDWORKS Motion，选中 `V59 DA` 并点击**计算**。移动目录后直接播放可能看不到运动。

</details>

<details>
<summary><strong>从仓库复原整套制作包</strong></summary>

在完整仓库根目录运行以下命令。脚本按[交付索引](fabrication/SpiRobs_v59/交付索引.json)校验 190 个制作文件，并在 `V59制作` 下生成 ZIP。

```bash
python fabrication/SpiRobs_v59/复原交付包.py --only 首件制作 --output V59制作
```

[首件试片](fabrication/SpiRobs_v59/首件制作/首件试片/) · [制作包目录](fabrication/SpiRobs_v59/首件制作/) · [其他版本](fabrication/)

</details>

## 参数化设计

用 [OpenSpiRobs 设计工具](design-tool/README.md)调整对数螺旋轮廓和腱线布局，导出 STEP、STL 或 MuJoCo XML。使用 Python 3.10 或更高版本，在仓库根目录运行

```bash
cd design-tool
python -m pip install -r requirements.txt
python DesignTool.py
```

[螺旋几何](design-tool/spiral_robot/spiral.py) · [CAD 导出](design-tool/spiral_robot/export_cad.py) · [MuJoCo 导出](design-tool/xml_generator.py) · [SolidWorks 工程](local/spiral-soft-arm/solidworks/) · [硬件资料](local/spiral-soft-arm/hardware/)

---

### 研究来源与许可

本项目基于 [Open Spiral Robots](https://github.com/ZhanchiWang/Open-Spiral-Robots) 的设计工具开展模块化机械设计与装配研究。

Wang, Z., Freris, N. M. & Wei, X. [*SpiRobs: Logarithmic spiral-shaped robots for versatile grasping across scales*](https://doi.org/10.1016/j.device.2024.100646). **Device** 3, 100646 (2025).

仓库采用 [PolyForm Noncommercial 1.0.0](LICENSE)。[参考论文](related-papers/README.md)、第三方模型及供应商资料分别适用其原始许可。
