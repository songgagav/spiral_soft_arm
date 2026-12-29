# SpiRobs 三腱软体机械臂

本项目基于 [Open Spiral Robots](https://github.com/ZhanchiWang/Open-Spiral-Robots) 的对数螺旋设计工具，开展三腱驱动软体机械臂的参数化建模、模块化机械设计、运动仿真与样机制造工作。

## V59 双机型首件试配

首台样机选用 **M2006、C610 和 544 mm 四段臂**。另保留 M3508、C620 和 1000 mm 五段臂。两款共用凹三角收合梢端、光筒线盘和三路穿线打结工艺。预紧由后续伺服控制完成。

| 用途 | 文件 |
| --- | --- |
| 备料与装配 | [制作须知](fabrication/SpiRobs_v59/首件制作/制作须知.md) · [硬件与制造清单](fabrication/SpiRobs_v59/首件制作/硬件与制造清单.pdf) · [逐步装配说明书](fabrication/SpiRobs_v59/首件制作/装配说明书.pdf) |
| 下载模型 | [独立零件](fabrication/SpiRobs_v59/首件制作/零件模型/) · [两款 STEP 总装](fabrication/SpiRobs_v59/首件制作/试配总装/) · [试片](fabrication/SpiRobs_v59/首件制作/首件试片/) · [X1C 打印盘](fabrication/SpiRobs_v59/首件制作/打印盘/) |
| 复核设计 | [首件复查](fabrication/SpiRobs_v59/工程复查/首件复查结论与边界.md) · [运动算例与结果](fabrication/SpiRobs_v59/运动复查/先读我.md) · [离线三维回放](fabrication/SpiRobs_v59/运动复查/双机型三腱回放.html) |

先做两张试片，再安排整机打印。V59 已修正梢端细颈的切片缺层，实物穿线、锁销推入和线结保持仍需试验。资料用于断电试配。下载回放文件后在浏览器中打开。用 SolidWorks 播放时，选择 **V59 DA** 并先点击 **计算**。

[V59 目录与打包说明](fabrication/SpiRobs_v59/) · [首件进度与待验证项](fabrication/SpiRobs_v59/首件进度与待验证项.md)

## 历史版本

旧版保留供追溯。请使用同一版的零件、打印盘和说明书。

- [V55 双机型试配](fabrication/SpiRobs_v55/) · [V55 首件复查](fabrication/SpiRobs_v55/项目复查与后续任务.md)
- [V29 四组合候选](fabrication/SpiRobs_简化装配候选_v29/交付入口.md)
- [V27 装配简化候选](fabrication/SpiRobs_装配简化候选_v27/交付入口.md) · [V22 完整交付](fabrication/SpiRobs_完整装配交付_v22/交付入口.md)

## 项目目录

| 目录 | 内容 |
| --- | --- |
| [design-tool](design-tool/) | OpenSpiRobs 参数化设计工具，支持 STEP、STL 和 MuJoCo XML 导出 |
| [local/spiral-soft-arm/solidworks](local/spiral-soft-arm/solidworks/) | SolidWorks 集成设计、模块接口、生成脚本及工程审查资料 |
| [local/spiral-soft-arm/hardware](local/spiral-soft-arm/hardware/) | 硬件连接与供电拓扑资料 |
| [运动复查](fabrication/SpiRobs_v59/运动复查/) | V59 两款原生装配、18 个运动算例、复算数据与独立连续重建 |
| [rl](rl/) | 训练检查点与视频 |
| [fabrication](fabrication/) | 制造资料与最新装配交付 |
| [related-papers](related-papers/) | 相关研究论文 |

## 启动设计工具

在仓库根目录执行

```bash
cd design-tool
python -m pip install -r requirements.txt
python DesignTool.py
```

详细操作见 [设计工具说明](design-tool/README.md)。MuJoCo XML 导出代码见 [xml_generator.py](design-tool/xml_generator.py)。

## 来源与许可

设计工具源自 [Open Spiral Robots](https://github.com/ZhanchiWang/Open-Spiral-Robots)。使用上游工作时请保留其归属和引用。

本仓库使用 [PolyForm Noncommercial License 1.0.0](LICENSE)。商业使用须遵循许可条款。第三方论文、供应商模型及手册保留各自的许可条件。
