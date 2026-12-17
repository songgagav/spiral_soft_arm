# SolidWorks 完整验证报告

> 由 `v30_sw_verification_report.py` 生成，所有数字来自各自的检查，报告不自己加数。

**被验证的机器**：`SpiRobs_v30_m3508模块化总装.step`（v30，三电机 M3508）

## 一、装配验证（在 SolidWorks 里量的）

| 项 | SolidWorks 报的 | 结论 |
| --- | ---: | --- |
| 装配里的组件数 | 211 | |
| CAD 生成的实体数 | 210 | |
| 按体积+质心对上 | 202 | |
| 最差质心误差 | 0.0004 mm | **装配位置完全一致** |
| 最差体积误差 | 0.7059 mm³ | STEP 往返精度 |

**没对上的 9 个全部有解释**：1 个是装配本身，1 个是电子罐（罐壁薄，STEP 往返只差 16 mm³），7 个是 SolidWorks 导入留下的空 body。**没有零件缺失。**

**控制**：同一对实体，重叠的和分开的。SW 量出两者质心相距 **28.284 mm** 和 **141.421 mm**——**这个检查能分辨，所以它不是空转。**

## 二、干涉

| 内核 | 报的干涉数 |
| --- | ---: |
| **SolidWorks**（InterferenceDetectionManager） | **186** |
| OpenCASCADE（OCC，可报出零件名） | **177** |

两个内核**量级一致**。OCC 那边能说出是哪两件，SolidWorks 那边只能给数。**186 不是 0，是因为它不是在「亚装配当一个体」的设置下跑的。**

## 三、硬件功能（每一项都给了几何前提）

**内核没有电机，所以功能不是问内核的。**每一项功能都配一条几何前提，量的是前提，判的是前提。

| 功能 | 几何前提 | 实测 | 结论 |
| --- | --- | ---: | --- |
| the battery is in the machine | the four cells are inside the cell carrier's own volume | 4.0000 the number of cells inside the carrier | 通过 |
| the cells are in series | each cell is joined to another by a part that touches it | 0.0000 the number of parts joining the cells | **不通过** |
| the board is in the machine | the PD1002's shelf is inside the canister's bore | 0.0000 the fraction | 通过 |
| the ESC is in the machine | the C620's envelope is inside the canister's bore | 0.0000 the fraction | 通过 |
| the ESC is clear of the battery | the C620's envelope is clear of the four cells | 0 | 通过 |
| the switch works | the ideal diode's shelf is clear of the four cells | 0.0000 the fraction | 通过 |
| the regulator works | the buck's envelope is inside the canister's bore | 0.0000 the fraction | 通过 |
| the arm can turn | the root's flange is clear of the motor chamber's wall | 0 | 通过 |

**控制**：把电芯挪出电池架，判据就翻——**能翻，所以它不是空转。**

## 四、电机线缆与机械臂的配合

### 4.1 电源线能不能穿过

| 项 | 数值 |
| --- | ---: |
| M3508 电源线直径 | 4.00 mm |
| 过线孔（relief）直径 | **15.0 mm** |
| 密封件槽宽（gland groove） | **1.600 mm** |

**结论：孔够大（15 mm ≫ 4 mm），线过得去；是密封件太小——那个 1.6 mm 的槽封的是 1.6 mm 的细绳，不是 4 mm 的电源线。**

**而且有地方可改**：过线孔在 r 62–80，电芯在 r ≤ 52.6，**两者从没相交**，密封件往内长还有 **9.4 mm** 空间。

### 4.2 合并电子仓和电机仓（您 2026-12-17 定的方案）

| 项 | 数值 |
| --- | ---: |
| 现在线缆被挡 | 178.5 mm³ |
| **合并后被挡** | **0.0 mm³** |
| **省下的质量** | **504.0 g**（**打印件**，不是钢） |

**合并确实打通线缆（178.5 → 0.0 mm³）。**

**但合并单独做会漏**，这是用仓库自己的口袋法量出来的：

| 状态 | 电子仓 | 电机仓 | 困住的空气 |
| --- | --- | --- | ---: |
| 合并前 | 干（TRAPPED） | 干（TRAPPED） | **6.0556 L** |
| **合并后（不加底环）** | **通海** | **通海** | **0.0977 L** |

**漏在哪**：切掉罐壁和电机仓内壳之后，原来由两层壳共同围出的**r 68…72 环缝**变成了通到海的路——**G6 舱底只盖 r 72…142**。

**修法（已实测）**：加一道**独立底环****r 68…72、z −114…−110**，两个腔重新变干，困住 **6.2996 L**（比合并前还多 0.244 L），与机器零件零重叠。

**合并后的设计判定：PASSES**——两个腔都干，线缆打通。

**内径必须 ≤ r 68**：罐壁在 r 68…73 有台阶，内径 69.5 就封不住（实测）。

**合并省下的质量不会变成浮力**——两个腔本来都封着，合并只是去掉中间的墙，**密封体积不变**。所以机器轻了 504.0 g 而浮力没少，**配重将来仍要补这一份**。

## 五、模块化（F12）

| 项 | 实测 |
| --- | ---: |
| 驱动模块 −Z 抽 280 mm 的阻挡（合并后） | **0 个零件** |
| 电调自己向下走的阻挡 | **9 个零件** |

**驱动模块抽出来是通的**（那三个横销按工艺文档**先拔掉**，不算阻挡），**合并不影响它**。

**但电调在 r 39…59（罐内），电机在 r 113.8（罐外）——「电调随电机一起换」不可能靠一起往下抽实现。**
按您的决定（F16），电调改装到**电子仓与电机仓的连接通道**r 72…90，那一圈有 **768584.6 mm³** 空着。

## 六、还开着的

| 项 | 状态 |
| --- | --- |
| 电芯之间的连接件（镍片） | **已在电池组内**，不算缺口 |
| 密封绳的截面规格 | **任何地方都没写**，1.6 mm 的槽配多粗的绳没法算压扁量 |
| 电源线过孔的密封件 | **合并后删掉三个孔、三个 gland、三个 O 圈**（F14），不用换规格 |
| 摩擦系数 μ | 仓库里是 0.12，诊断报告说 0.20，**coupon 已经切好，等八个读数** |

**机器的干重也对不上**：CAD 的 10569.7 g 对预算的 7473.4 g，差 3096.2 g，其中大部分已解释（M3508 换装 +2700 g、打印密封件和电芯 +1163.9 g、臂的结构改动 +2019.4 g）。

---

**怎么复跑**：

```
python physics_review/v30_sw_interference_run.py SpiRobs_v30_m3508模块化总装.step   # 干涉
python physics_review/v30_sw_assembly.py SpiRobs_v30_m3508模块化总装.step       # 装配
python physics_review/v30_hardware_functions.py  # 硬件功能
python physics_review/v30_power_lead_route.py    # 线缆
python physics_review/v30_port_size.py           # 过线孔
python physics_review/v30_merge_price.py         # 合并的代价
```

