# SpiRobs 三腱软体机械臂

本项目基于 [Open Spiral Robots](https://github.com/ZhanchiWang/Open-Spiral-Robots) 的对数螺旋设计工具，开展三腱驱动软体机械臂的参数化建模、模块化机械设计、运动仿真与样机制造工作。

## 最新装配交付

[完整装配交付 v22](fabrication/SpiRobs_完整装配交付_v22/交付入口.md) 包含两种电机与两种臂长的四种组合。

| 电机 | 驱动控制器 | 臂长 |
| --- | --- | --- |
| M2006 | C610 | 544 mm、1000 mm |
| M3508 | C620 | 544 mm、1000 mm |

机械臂采用连续柔性臂体和三路腱线。基座集成电机、直角传动、线盘、轴封及电气仓。电机模块和臂长模块分别选配。

交付目录包含

- [四配置总装 STEP](fabrication/SpiRobs_完整装配交付_v22/01_四配置总装/)
- [独立零件模型](fabrication/SpiRobs_完整装配交付_v22/模型目录.md)，按通用、电机和臂长分类，涵盖打印件、CNC 件和外购件参考模型
- [X1C 打印盘](fabrication/SpiRobs_完整装配交付_v22/03_X1C打印盘/打印索引.md)，按配置选取 3MF 文件
- [中文装配说明书](fabrication/SpiRobs_完整装配交付_v22/04_装配说明/装配说明书.pdf)
- [硬件与制造清单](fabrication/SpiRobs_完整装配交付_v22/06_硬件清单/)
- [装配复核资料](fabrication/SpiRobs_完整装配交付_v22/05_复核资料/)

打印时选择通用盘、一种电机盘和一种臂长盘。下罩采用定位销与弹性卡销的试装方案。请同时阅读清单修订说明和 PDF 前三页的工序更新。

## 项目目录

| 目录 | 内容 |
| --- | --- |
| [design-tool](design-tool/) | OpenSpiRobs 参数化设计工具，支持 STEP、STL 和 MuJoCo XML 导出 |
| [local/spiral-soft-arm/solidworks](local/spiral-soft-arm/solidworks/) | SolidWorks 集成设计、模块接口、生成脚本及工程审查资料 |
| [local/spiral-soft-arm/hardware](local/spiral-soft-arm/hardware/) | 硬件连接与供电拓扑资料 |
| [local/spiral-soft-arm/simulation](local/spiral-soft-arm/simulation/) | 本地仿真模型与研究资料 |
| [rl](rl/) | MuJoCo 模型、参数生成、仿真与测试脚本 |
| [fabrication](fabrication/) | 制造资料与最新装配交付 |
| [related-papers](related-papers/) | 相关研究论文 |

## 启动设计工具

在仓库根目录执行

```bash
cd design-tool
python -m pip install -r requirements.txt
python DesignTool.py
```

详细操作见 [设计工具说明](design-tool/README.md)。MuJoCo 仿真脚本及其依赖见 [rl 目录](rl/)。

## 来源与许可

设计工具源自 [Open Spiral Robots](https://github.com/ZhanchiWang/Open-Spiral-Robots)。使用上游工作时请保留其归属和引用。

本仓库使用 [PolyForm Noncommercial License 1.0.0](LICENSE)。商业使用须遵循许可条款。第三方论文、供应商模型及手册保留各自的许可条件。
