# SpiRobs 三腱软体机械臂

本项目基于 [Open Spiral Robots](https://github.com/ZhanchiWang/Open-Spiral-Robots) 的对数螺旋设计工具，开展三腱驱动软体机械臂的参数化建模、模块化机械设计、运动仿真与样机制造工作。

## 最新试配版 v55

[首件复查与后续任务](fabrication/SpiRobs_v55/项目复查与后续任务.md)

[进入制作目录](fabrication/SpiRobs_v55/) · [双机型 STEP 总装](fabrication/SpiRobs_v55/试配总装/) · [打印盘](fabrication/SpiRobs_v55/打印盘/)

首件采用 M2006、C610 与 544 mm 臂，另保留 M3508、C620 与 1000 mm 臂。v55 采用轴用挡圈、标准圆柱销和一体定位上罩板。制作前请先看目录中的两份变更说明。当前用于断电试配。

## 历史装配候选 v29

[简化装配候选 v29](fabrication/SpiRobs_简化装配候选_v29/交付入口.md) 包含 M2006、M3508 和 544 mm、1000 mm 臂长的四种组合。电机模块与臂长模块分别选配。

| 电机 | 驱动控制器 | 臂长 |
| --- | --- | --- |
| M2006 | C610 | 544 mm、1000 mm |
| M3508 | C620 | 544 mm、1000 mm |

机械臂采用连续柔性臂体和三路腱线。线盘与梢端使用贯穿孔和止挡结。根部采用一体固定导向块，预紧交给伺服软件。每台比 v27 减少 15 件独立零件。

- [四配置总装 STEP](fabrication/SpiRobs_简化装配候选_v29/01_四配置总装/)
- [全部独立零件模型](fabrication/SpiRobs_简化装配候选_v29/模型目录.md)
- [X1C 打印索引](fabrication/SpiRobs_简化装配候选_v29/03_X1C打印盘/打印索引.md)
- [中文装配说明书](fabrication/SpiRobs_简化装配候选_v29/04_装配说明/装配说明书.pdf)
- [硬件与制造清单](fabrication/SpiRobs_简化装配候选_v29/06_硬件清单/)
- [逐件简化复查](fabrication/SpiRobs_简化装配候选_v29/05_复核资料/逐件简化复查.md)

本版用于首件试装。结头保持力、实际线径配合、卡扣保持力及打印效果需用实物确认。[v27 候选](fabrication/SpiRobs_装配简化候选_v27/交付入口.md) 与 [v22 完整交付](fabrication/SpiRobs_完整装配交付_v22/交付入口.md) 保留供追溯。

## 项目目录

| 目录 | 内容 |
| --- | --- |
| [design-tool](design-tool/) | OpenSpiRobs 参数化设计工具，支持 STEP、STL 和 MuJoCo XML 导出 |
| [local/spiral-soft-arm/solidworks](local/spiral-soft-arm/solidworks/) | SolidWorks 集成设计、模块接口、生成脚本及工程审查资料 |
| [local/spiral-soft-arm/hardware](local/spiral-soft-arm/hardware/) | 硬件连接与供电拓扑资料 |
| [运动复核](fabrication/SpiRobs_v55/复核/) | v54 分段刚体轨迹与受力估算 |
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
