# Spiral Soft Arm 研究与工程验证仓库

本仓库基于 [Open Spiral Robots（OpenSpiRobs）](https://github.com/ZhanchiWang/Open-Spiral-Robots) 派生，保留其参数化设计工具，并继续整理本地 B32 三缆对数螺旋软体臂的几何、CAD、仿真、硬件布局和打印前验证工作。仓库由本地项目维护，不代表上游项目的官方版本或研究结论。

项目目前处于**设计与验证阶段**：有已归档的几何模型、仿真和 CAD 候选，但还没有完成整机打印、水下密封或负载任务验证。README 中把设计目标、数字检查、仿真结果和实物证据分开说明。

## 目录

- [项目目标与系统边界](#项目目标与系统边界)
- [B32 几何基线](#b32-几何基线)
- [机械与电子集成候选](#机械与电子集成候选)
- [仿真研究与当前结果](#仿真研究与当前结果)
- [项目模块和目录](#项目模块和目录)
- [安装与运行](#安装与运行)
- [验证状态与下一步](#验证状态与下一步)
- [候选版本和证据管理](#候选版本和证据管理)
- [上游来源、引用与许可](#上游来源引用与许可)

## 项目目标与系统边界

当前 B32 研究目标是构建一套三腱驱动的对数螺旋软体臂，并为淡水和海水环境中的抓取任务建立可追溯的几何、仿真、驱动和制造验证流程。以下是整机设计目标或当前布局假设，**不是已经通过的性能指标**：

| 需求 | 当前方案/假设 | 验证状态 |
| --- | --- | --- |
| 工作环境 | 淡水和海水；目标深度 5 m | 尚无压力舱、密封或水下运行验证 |
| 单次工作时间 | 约 30 分钟 | 尚无整机功耗、温升和续航实测 |
| 岸上供电 | 隔离 24 V；现有脐带缆两芯各 4 mm²、5 m | 三台电机按额定工作点约需 30 A；现有线缆压降估算约 1.3 V，需限流或换粗线，并实测温升 |
| 断电备份 | 4S1P、8 Ah 电池经 BMS 与 24 V 升压进入 UPS；岸电在时关闭升压，岸电失效才启用；备电总输出限流 | 约 15 分钟目标对应降功率模式；三台电机额定负载下所需能量高于当前电池标称能量 |
| 执行器布局 | v23 是三台 M3508 的既有接口候选；另有 V27 的 1 m 三台 M2006 模块化候选，电机竖装、水平切向线盘轴与电机轴互相垂直 | V27 已选 KHK SM1.25-25H 成对齿轮，但 CAD 仅为目录包络、没有齿形；密封、轴承负载、模块拆装和温升均未通过实物验证 |
| 控制与功率电子 | v25采用STM32F407ZGT6、三只C620、4节21700、UPS、PD1002、理想二极管、4S40A保护板、M28岸电口、M12 Type-C辅助口及42×24×5 mm的24→5 V降压模块 | M28图纸尺寸和降压模块已加入模型；保护板孔位、CAN密封走线、线束、散热和水压仍待落实 |
| 电机候选 | 历史 v23 使用 M3508 P19/C620；V27 模块化候选使用 M2006 P36/C610 | 各版本参数和驱动边界不能混用；V27 齿轮初选已闭合（SM1.25-25H，1:1），但低扭矩余量和真实啮合/寿命尚未验证 |
| 电池候选 | 4S1P 松下 NCR21700T；用户确认每节 8 Ah，电池组仍为 8 Ah | BMS、电芯持续放电能力、变换效率和实际续航仍需器件资料与测试 |
| 辅助输入 | USB‑C PD 同时作为 UPS AUX 辅助输入和 4S 备用充电输入；岸电优先充电，Type‑C 输入受 PD 总功率限流 | 双输入防回灌、PD 电压合同、功率分配和满载热设计仍待核对 |

4S1P 按 14.8 V 标称电压与 8 Ah 估算约 118.4 Wh；备电时长仍须在实际负载下验证。当前供电方案见[M3508/C620 供电拓扑重规划](local/spiral-soft-arm/hardware/M3508_C620_供电拓扑重规划_2026-10-25.md)，旧[硬件拓扑图](local/spiral-soft-arm/hardware/硬件连接拓扑图_2026-10-22.png)为 4092/mini ESC 历史方案。

## B32 几何基线

B32 是本地论文构形和打印前研究的主要基线。当前参数记录给出的主体为一体式 TPU 95A 软体结构，包含离散对数螺旋轮廓、连续中央弹性轴和三条腱线通道；它不是由 32 个独立刚性关节组装成的机械臂。MuJoCo 中的刚体单元和等效关节用于降低阶模型分析，不能代替打印件的连续柔性力学。

| 参数 | 当前记录值 | 说明 |
| --- | ---: | --- |
| 螺旋单元数 | 32 | B32 候选标识中的 32 |
| 单元离散角步长 | 30° | 总离散角跨度为 960°，约 2.667 圈 |
| 螺旋增长系数 | `b = 0.13699` | 对数螺旋几何参数 |
| 截面参数 | `p = 0.5` | 本地轮廓插值参数，不是通常意义上的轴向螺距 |
| 名义主体长度 | 550.014 mm | 几何/STEP 记录值 |
| 参考基部直径 | 68 mm | 目标或参考尺寸；不等于最终实体包围盒宽度 |
| STEP 包围盒 | 66.656 × 59.500 × 550.014 mm | 导入回读的实体尺寸 |
| 尖端实际直径 | 7.359 mm | 当前基线几何值 |
| 腱线数量/方位 | 3 根，0° / 120° / 240° | 三路腱索围绕中心轴布置 |
| 弹性层 | 开启，名义占比 10% | 刚度参数仍需按实际打印材料标定 |

冻结参数、公式和适用范围详见[B32 几何参数](local/spiral-soft-arm/preprint/v2/B32几何参数.json)、[参数推导论文](local/spiral-soft-arm/preprint/v1/三缆软臂参数推导论文.md)和[论文构形几何验收记录](local/spiral-soft-arm/preprint/v2/reports/论文构形几何验收.json)。

![设计工具界面示例](design-tool/docs/images/main-ui.png)

*上图为上游设计工具界面示例；截图中的参数不是本地 B32 的冻结参数。*

## 机械与电子集成候选

### V27 1 m 四段臂体与 M2006 模块化总装

[`integrated_assembly_v27_1m_modular_m2006`](local/spiral-soft-arm/solidworks/integrated_assembly_v27_1m_modular_m2006/) 是与 V26 并列保存的新候选，不覆盖 B32/V26 基线。该版本采用 1,000 mm、42 单元、四段打印臂体；螺旋参数由论文中心线长度方程反求（`b=0.140222015932`、`Δθ=30.918497752014°`）。三处燕尾榫切入既有关节单元 5、10、18 内部；第 18 单元切面为保留末段实体连续向根部偏移 6 mm。整根四段臂体从 Ø180 根部快换接口拆换，三台 M2006 连同共同安装板作为另一个模块拆换；电机竖轴经 KHK SM1.25-25H（每路一对、1:1）目录尺寸包络驱动水平切向线盘轴，线盘轴与电机轴垂直。拉索从线盘下侧真实圆柱面切点沿径向直线进入根部线孔；两侧干仓、轴承、轴封/迷宫、输出轴及线盘留在 250 mm 顶盘基座。电子件使用经哈希校验的冻结 STEP 快照，不依赖 V25 旧生成链（[快照清单](v27_electronics_snapshot/V27电子件快照.json)）。目录内提供模块/整机与四段打印 STEP、四个臂段 STL、CAD 审查图、螺旋曲线、[推导报告 PDF](local/spiral-soft-arm/solidworks/integrated_assembly_v27_1m_modular_m2006/V27_5m水深_1m三缆臂螺旋函数推导.pdf) 和计算审计。新增回归检查三路实际线盘表面切点、两轴点积和下侧切向出线。本轮按方案 1 将 M2006 D6 插座与固定输入轴合为一件，保留可拆 Ø2.8 mm 横销；横销本体目前仅为 CAD 圆柱代理，防脱件类型尚未选定且未建模，采购/加工前须确定正向保持方式与工具操作空间；湿侧线盘保持独立可换，使用 Ø10.1 mm 圆形通孔和 Ø2.5 mm 径向驱动销，并增加 Ø10.8×0.8 mm 内止肩、Ø9.6×1.0 mm 卡簧槽和 Ø16 mm 卡簧几何包络。三路线盘正切向 32 mm 拆卸扫掠纳入装配审计。全装配无禁止碰撞及拆卸扫掠通过均是 CAD 候选证据，不代表 CNC 配合或真实维护已验证。齿轮齿形/啮合、卡簧选型与保持力、轴强度、打印强度、水密、30 分钟温升和 1 kg 水下任务仍未验证。

V27 根部外罩采用**六棱阶梯护甲**：每个侧面由上板和下部服务板组成，共 12 块；下段保持竖直至 Z=37 mm，上端再用一段平面收肩至 Z=64 mm，Z=-80 mm 仍是维护拼缝。外凸肋条精简为底部和顶部两道 8 mm 高环带（分成六面板上的平面肋段）；四排 M3 紧固位置保留在 Z=-232、-84、-76、60 mm，中间两排由内侧 24 个局部支撑垫承托。观察口改成下部相对面各一个 110 × 80 mm 大开口，另保留三个电机检修窗与 M12 服务窗。轮廓、接缝、口框及拆装路径见[打印前审查](local/spiral-soft-arm/solidworks/integrated_assembly_v27_1m_modular_m2006/preprint_review/V27打印前审查.md)。含肋条的组件最大径向直径 Ø332 mm、总装包围盒 332 × 287.52 × 300 mm；350 mm 平台居中估算每侧名义余量 9 mm，仍需切片器确认排版、brim 和设备安全距。面板为 2.4 mm 基板、Ø3.4 mm 通孔和 Ø8 × 2.1 mm 浅沉孔，紧固接收方式、局部承载、打印夹紧强度均未验证。驱动板维护需拆下下部 24 颗 M3 螺钉及六块服务板，保留上部面板，沿负 Z 抽出 280 mm。以上为静态 CAD 几何证据，不代表切片、材料强度或水下验证。

本轮在三个无电机窗上板（面法向 30°、150°、270°）内侧加入与上板一体的隐藏固定耳：切向宽 18 mm、Z=0…8 mm、内缘 R=92 mm，Ø3.4 mm 孔对准顶盘 R=100 mm 现有孔。耳底与顶盘 Z=0 面接触；CAD 探针检查 Ø3 mm 螺杆通过、Ø8 mm 上侧工具通道和 Ø6.5×2.4 mm 底侧接收件包络，均未发现阻挡。三块上板各自先拆四颗面板螺丝和一颗顶盘固定螺丝，再径向抽出 120 mm 的采样路径通过。对应轴承筒/支承轴套的 32 mm 轴向抽出路径会被耳板挡住，因此维护时必须先拆该上板，再抽轴承筒；这是 CAD 路径前置条件，实际紧固件接收方式与承载强度仍待确认。[顶盘固定耳连接细节图](local/spiral-soft-arm/solidworks/integrated_assembly_v27_1m_modular_m2006/V27_顶板包覆固定耳连接细节.png)

![V27 阶梯护甲包覆件改版前后对比](local/spiral-soft-arm/solidworks/integrated_assembly_v27_1m_modular_m2006/V27_包覆件改版前后对比.png)

![V27 阶梯护甲不透明外观](local/spiral-soft-arm/solidworks/integrated_assembly_v27_1m_modular_m2006/V27_阶梯护甲外观.png)

半透明总装仍见[总装与包覆预览](local/spiral-soft-arm/solidworks/integrated_assembly_v27_1m_modular_m2006/V27_半透明包覆件总装与拆卸.png)。

### V26 原机械臂与V25电子仓整合总装

[`integrated_assembly_v26_arm_and_v25_electronics`](local/spiral-soft-arm/solidworks/integrated_assembly_v26_arm_and_v25_electronics/) 是当前独立整机候选：保持原B32五实体机械臂、燕尾分段和三路M3508机构不变，完整复用V25电子仓，并输出[整机STEP](local/spiral-soft-arm/solidworks/integrated_assembly_v26_arm_and_v25_electronics/B32_v26_原机械臂与V25电子仓整合总装.step)、[全高预览](local/spiral-soft-arm/solidworks/integrated_assembly_v26_arm_and_v25_electronics/B32_v26_整机半透明预览.png)、[根部接口近景](local/spiral-soft-arm/solidworks/integrated_assembly_v26_arm_and_v25_electronics/B32_v26_根部与电子仓接口近景.png)和[整合审查](local/spiral-soft-arm/solidworks/integrated_assembly_v26_arm_and_v25_electronics/整机整合审查.json)。该版本是静态装配与坐标审查候选，不是打印、水密或运动验证结论。

### v25 当前电源输入与M28接口候选

[`electronics_enclosure_v25_power_input_and_m28`](local/spiral-soft-arm/solidworks/electronics_enclosure_v25_power_input_and_m28/) 在v24布局上加入42×24×5 mm的STM32降压模块，并按用户提供的M28-2芯/50A图纸重做底盖接口。10 mm底盖中心采用局部沉台形成5 mm夹持区，Ø36后装法兰和承力环位于仓内侧；开孔为26.2×28 mm异形孔，并保留Ø33×71.5 mm公插头空间。为避开38.5 mm插座尾部，稳压器及上方电池托架整体上移7 mm。已输出[电子仓STEP](local/spiral-soft-arm/solidworks/electronics_enclosure_v25_power_input_and_m28/B32_v25_选定硬件电子仓.step)、[整机STEP](local/spiral-soft-arm/solidworks/electronics_enclosure_v25_power_input_and_m28/B32_v25_三路M3508与电源接口总装.step)、[半透明预览](local/spiral-soft-arm/solidworks/electronics_enclosure_v25_power_input_and_m28/B32_v25_电子仓半透明装配预览.png)、[M28细节](local/spiral-soft-arm/solidworks/electronics_enclosure_v25_power_input_and_m28/B32_v25_M28沉台与承力环细节.png)和[分层电源图](local/spiral-soft-arm/solidworks/electronics_enclosure_v25_power_input_and_m28/B32_v25_电子仓分层与电源路径图.png)。详见[v25说明](local/spiral-soft-arm/solidworks/electronics_enclosure_v25_power_input_and_m28/README.md)。

### v24 选定硬件电子仓布置基线

[`electronics_enclosure_v24_selected_hardware`](local/spiral-soft-arm/solidworks/electronics_enclosure_v24_selected_hardware/) 沿用 v23 三路 M3508 机构并重新布置 Ø136 mm 中央电子仓。四节 21700 和三只 C620 位于上层；STM32F407ZGT6、UPS 及既有 24 V 稳压器竖装；PD1002、理想二极管与 4S40A 保护板位于底层。M28 两芯岸电口设置在底盖，M12 Type-C 辅助口靠近 PD 区。已输出[电子仓 STEP](local/spiral-soft-arm/solidworks/electronics_enclosure_v24_selected_hardware/B32_v24_选定硬件电子仓.step)、[整机 STEP](local/spiral-soft-arm/solidworks/electronics_enclosure_v24_selected_hardware/B32_v24_三路M3508与选定电子仓总装.step)、[半透明预览](local/spiral-soft-arm/solidworks/electronics_enclosure_v24_selected_hardware/B32_v24_电子仓半透明装配预览.png)和[分层布局](local/spiral-soft-arm/solidworks/electronics_enclosure_v24_selected_hardware/B32_v24_电子仓分层布局图.png)。现为外形布置候选，具体连接器开孔、板卡固定孔、通信穿仓和水密尚未定型；详见[v24 说明](local/spiral-soft-arm/solidworks/electronics_enclosure_v24_selected_hardware/README.md)。

### v23 当前拉索与轴封接口候选

[`electronics_enclosure_v23_cable_and_seal_interfaces`](local/spiral-soft-arm/solidworks/electronics_enclosure_v23_cable_and_seal_interfaces/) 整合三台 M3508、共用干仓、CNC D 轴联轴套、三路湿侧线轮及输出轴封座。线轮上侧切点至顶盘根部入口为直线；顶盘采用 Ø4.2 mm 斜孔，根部前 60 mm 使用平滑导入通道接回 B32 原腱道。电机 D 轴轴套位于干仓内；三只 10×22×7 mm 轴封位于完整 Ø10 输出轴跑道上，集成座孔以打印后精加工到 Ø22 H8 为目标。[总装 STEP](local/spiral-soft-arm/solidworks/electronics_enclosure_v23_cable_and_seal_interfaces/B32_v23_M3508三路拉索与轴封接口总装.step)、[总装预览](local/spiral-soft-arm/solidworks/electronics_enclosure_v23_cable_and_seal_interfaces/B32_v23_M3508三路总装预览.png)、[拉索尺寸图](local/spiral-soft-arm/solidworks/electronics_enclosure_v23_cable_and_seal_interfaces/B32_v23_拉索直线与根部过渡尺寸图.png)及[几何审查说明](local/spiral-soft-arm/solidworks/electronics_enclosure_v23_cable_and_seal_interfaces/README_拉索过渡与轴封接口.md)可供审核。该版完成静态几何核查，尚未通过切片、材料试件、压力或水下运行验证。

### v16 历史根部驱动候选

早期改型保存在 [`electronics_enclosure_v16`](local/spiral-soft-arm/solidworks/electronics_enclosure_v16/)：三台中国大陆可采购的 M3508 P19 原厂减速电机竖装，三块 C620 置于共用干仓底部。电机 Ø10 mm 输出轴通过可拆联轴器连接独立竖轴，再经 KHK 1:1 配对伞齿轮驱动水平切向线盘轴。输出轴由双列角接触轴承支承，穿仓处留有迷宫结构及 10 × 22 × 7 mm 骨架油封座。湿侧卷芯切点至线孔约 13.76 mm，保持径向直线出线。提供[总装 STEP](local/spiral-soft-arm/solidworks/electronics_enclosure_v16/B32_v16_减速电机直角传动总装.step)、[半透明预览](local/spiral-soft-arm/solidworks/electronics_enclosure_v16/B32_v16_半透明总装预览.png)、[俯视图](local/spiral-soft-arm/solidworks/electronics_enclosure_v16/B32_v16_线盘线孔俯视.png)及[布置审计](local/spiral-soft-arm/solidworks/electronics_enclosure_v16/装配布置审计.json)。齿轮齿形仍为商品包络，5 m 水密与三机同时供电尚未验证。

### v15 历史根部驱动候选

[`electronics_enclosure_v15`](local/spiral-soft-arm/solidworks/electronics_enclosure_v15/) 保留三台 M2006 竖装、水平切向线盘轴和仅预留齿轮空间的历史装配候选。该版的 250 mm 六边形顶盘、机械臂分段和倒角线孔作为 v16 的几何基础。

### v14 历史根部驱动候选

[`electronics_enclosure_v14`](local/spiral-soft-arm/solidworks/electronics_enclosure_v14/) 保留竖装电机与同轴竖直线盘的布局。该版的电池、支撑件和仓壁静态空间重排作为 v15 的基础，但线盘轴向由 v15 修正。

### v13 历史根部驱动候选

[`electronics_enclosure_v13`](local/spiral-soft-arm/solidworks/electronics_enclosure_v13/) 保留初次紧凑竖装方案与原预览，作为 v14 重排前的对照。

### v12 历史根部驱动候选

上一版保存在 [`electronics_enclosure_v12`](local/spiral-soft-arm/solidworks/electronics_enclosure_v12/)：三台 M2006 P36 水平收拢于顶盘下方，后端盖经三条干侧接线管通向下移的中央电子仓。该版保留为布置对照资料。

### v11 历史根部驱动候选

前一版保存在 [`electronics_enclosure_v11`](local/spiral-soft-arm/solidworks/electronics_enclosure_v11/)：三台 M2006 P36 位于各自的干式电机筒内，旧预览未显示完整后盖，电机筒也突出外罩。它保留为对照资料，不作为当前水密布局。

### v9 历史根部总装候选

早期 4092 湿侧驱动的根部结构保存在 [`electronics_enclosure_v9`](local/spiral-soft-arm/solidworks/electronics_enclosure_v9/)。该目录提供 STEP 总装、拆分件 STL、生成脚本、参数、几何审计和 SHA‑256 清单。

- 软臂分为三段；燕尾榫切面位于第 6 和第 13 关节单元内部，并用横向锁销代理定位。三段网格轴向长度约为 182.95、185.10、199.96 mm，低于项目提出的 250 mm 有效成型高度；打印方向、XY 占用、切片路径和实际装配还未核验。
- 顶盘为 250 mm 对角尺寸的六边形。含安装耳的审计包围盒约为 221.49 × 250 mm。
- 三台湿侧电机水平放置，轴线沿切向；三只线轮按切线方向出线。顶盘孔和机械臂入口在模型俯视图中对齐，线轮切点到顶盘孔的自由段建成直线代理。
- 外部平面包覆件由分片面板组成，留有电机检修窗和观察开口。外罩与水连通，属于防护/布局件，**不是压力壳，也不构成密封证明**。
- 电子仓和湿侧机构的模型空间已用于排布讨论，但电机真实轴端、线轮锁轴和绕线容量、接插件、线缆导向与密封边界仍未按实物冻结。

![B32 v9 三段燕尾榫与六边形包覆预览](local/spiral-soft-arm/solidworks/electronics_enclosure_v9/B32_三段燕尾榫_六边形包覆预览.png)

v9 的审计状态是“CAD 与预览候选”，并非打印或水下放行。模型还未建成线轮卷绕释放过程、完整圆滑导向和腱线进入臂内通道的可打印过渡结构；动态避让、燕尾疲劳、TPU 蠕变、锁销保持和细连接条强度均未通过实物验证。逐项说明见[v9 设计说明](local/spiral-soft-arm/solidworks/electronics_enclosure_v9/README_水平转位与线轮切线对孔.md)和[分段与装配几何审计](local/spiral-soft-arm/solidworks/electronics_enclosure_v9/分段与装配几何审计.json)。

### 电机、线轮、电子仓与供电

- **当前驱动**：v23 采用三台 DJI M3508 P19 与 C620；电机、齿轮和 CNC D 轴套在共用干仓内，线轮在湿侧。线轮至顶盘为直线，根部用曲面导入段接原腱道。C620 支持 CAN 指令及 PWM；轴封适水性、穿线件和动态负载仍需验证。M2006/C610、4092/mini ESC 为历史候选。
- **控制器**：系统方案采用 STM32 作为中央控制器，由各电调完成三相换相和本地功率保护。仓库目前没有 STM32 固件工程，因此尚未实现三轴闭环、限位、通信超时、故障锁定或急停逻辑。
- **UPS 与电池**：当前拓扑按岸上隔离 24 V、4S1P 松下 NCR21700T（用户确认每节 8 Ah）、BMS 后 9–35 V→24 V/15 A 变换器及限流备电路径绘制。岸上 24 V 与 USB‑C PD 均可通过岸电优先选源级和共用 16.8 V CC/CV 充电级给电池充电；两种输入不直接并联。Type‑C PD 还分支供 UPS AUX，按 PD 合同总功率限制充电与 AUX 负载；任一外部电源有效时关闭电池升压。STM32 从 24 V 控制母线经单级 24→5 V 降压供电。电池实际放电能力、变换器效率、切换时间、再生制动回灌和运行时长仍未实测。
- **包覆与密封**：外部平板包覆件和内部密封电子仓是不同部件。外罩观察口用于检查/排水，不是压力平衡或承压结构的认证；电子仓也没有完成 5 m 压力和渗漏测试。

### 其他保留的机械候选

仓库保留多轮电机安装与电子仓布局，便于比较尺寸、走线和装配方式。`electronics_enclosure_v1` 至 `v16` 为历史设计记录；v18 官方电机 CAD、v20 驱动模组和 v21 CNC 轴套是 v23 的来源，v23 是当前接口几何候选。旧版尺寸或验证状态不能直接套用到 v23。`solidworks/user_3_0/` 是独立一体式几何试验线，`solidworks/v2_rigid_links/` 是刚性连杆姿态模型，二者都不能替代连续 TPU 的 B32 基线。

## 仿真研究与当前结果

水下 MuJoCo 研究通过 B32 基线建立 32 个刚体代理、31 个等效柔性关节、三路腱索和线轮约束，并加入浮力、目标物和现象学流体阻力。`local/spiral-soft-arm/simulation/v3/` 保存仿真脚本、输入配置和逐工况 CSV/JSON；`local/spiral-soft-arm/preprint/v4/` 保存当前较新的参数推导和评估报告。

当前 v4 报告覆盖淡水/海水、1 m/5 m 共四种工况：每种运行 8000 步且状态有限，但四种工况均未达到目标物抬升 5 mm 的任务门槛；候选搜索也没有发现通过全部门槛的可行设计。因此报告不宣称找到了成功的最优参数或合格驱动器。

仿真的关键边界：

- 1 m 与 5 m 运动工况使用相同运动学输入，水深压力作为元数据；压力没有耦合到外壳应力或形变。
- 流体作用是 MuJoCo 的简化模型，不是 CFD；模型未标定实际 TPU 曲线、腱索松弛/弹性、线轮多层绕线、真实电机电流环、密封和材料吸水。
- 使用理想化驱动参数或有限元之外的弹簧/阻尼刚体近似，不能据此证明实物抓取、材料强度、电机温升或水下安全。
- 目标物任务失败属于当前模型和参数范围内的负结果；不能通过单纯提高腱力上限推断实机性能会改善。

详细结论见[v4 水下驱动评估报告](local/spiral-soft-arm/preprint/v4/水下驱动评估报告.md)、[v4 参数推导论文](local/spiral-soft-arm/preprint/v4/B32水下驱动参数推导论文.md)和[逐工况仿真代码](local/spiral-soft-arm/simulation/v3/)。

## 项目模块和目录

| 目录 | 内容 | 当前说明 |
| --- | --- | --- |
| [`design-tool/`](design-tool/) | OpenSpiRobs Python 图形设计工具、螺旋几何模块、CAD/XML 导出和界面截图 | 用于交互式设计与导出；不代表本地 B32 已打印 |
| [`design-tool/blender/`](design-tool/blender/) | Blender 候选生成、几何检查、来源锁定与打样包构建脚本 | 包含 B32、B31、B33 等几何候选；候选比较不等于实物评估 |
| [`local/spiral-soft-arm/stage-a/`](local/spiral-soft-arm/stage-a/) | Blender 阶段 A 的候选 STL、检查脚本与结果 | 几何/拓扑阶段记录 |
| [`local/spiral-soft-arm/preprint/`](local/spiral-soft-arm/preprint/) | v1–v4 参数推导、预打印包、仿真说明和验证记录 | 各版研究边界不同，v2 打印门槛和 v4 水下驱动报告需分别阅读 |
| [`local/spiral-soft-arm/simulation/`](local/spiral-soft-arm/simulation/) | MuJoCo 模型、参数派生、工况运行、候选搜索、结果和图表 | v3 为四种水体/水深工况的主要脚本目录 |
| [`local/spiral-soft-arm/solidworks/`](local/spiral-soft-arm/solidworks/) | STEP/STL、CAD 生成脚本、预览、装配审计和哈希清单 | 保存论文构形、驱动安装、电子仓、包覆件及其他独立候选 |
| [`local/spiral-soft-arm/hardware/`](local/spiral-soft-arm/hardware/) | 当前 M3508/C620 接线候选及历史 M2006/C610、4092 接线、供电与监测资料 | 当前候选的引脚、保护器件和总线限流仍需按实物核验 |
| [`fabrication/`](fabrication/) | STEP/STP/STL 几何分割工具和制造说明 | 可切分并报告包围盒；目前不会自动添加燕尾、销钉或其他装配连接结构 |
| [`extensions/multi-robot-array/`](extensions/multi-robot-array/) | MuJoCo 多机器人阵列 XML 生成器与 PySide6 GUI | 与 B32 单臂打印放行无关的扩展工具 |
| [`rl/`](rl/) | PPO reach 检查点和演示视频 | 当前仓库未包含对应训练脚本、环境定义和评估记录，不能据此声称已复现实验 |
| [`datasets/`](datasets/) | 数据、标定文件和测试物体模型的存放目录 | README 目前为目录说明 |
| [`hardware/reference/`](hardware/reference/) | M2006/C610 供应商参考 CAD 与手册 | 保留供应商原版权和适用条款 |
| [`related-papers/`](related-papers/) | 参考论文 PDF 与书目信息 | 论文副本按其原始许可使用 |

### 关键文件索引

- [v23 当前三路 M3508 拉索与轴封接口总装 STEP](local/spiral-soft-arm/solidworks/electronics_enclosure_v23_cable_and_seal_interfaces/B32_v23_M3508三路拉索与轴封接口总装.step)
- [v16 历史 M3508 减速电机与直角传动总装 STEP](local/spiral-soft-arm/solidworks/electronics_enclosure_v16/B32_v16_减速电机直角传动总装.step)
- [三段机械臂与燕尾接口 STEP](local/spiral-soft-arm/solidworks/electronics_enclosure_v9/B32_三段机械臂_燕尾榫装配.step)
- [v9 分件 STL 与生成脚本](local/spiral-soft-arm/solidworks/electronics_enclosure_v9/)
- [B32 论文构形 STEP/STL](local/spiral-soft-arm/solidworks/paper_v1/)
- [80 mm 基部和尖端 TPU 工艺短样](local/spiral-soft-arm/preprint/v2/process_coupons/)
- [当前打印放行条件](local/spiral-soft-arm/preprint/v2/当前状态与放行条件.md)
- [v16 历史 M3508/C620 机械与电气边界](local/spiral-soft-arm/solidworks/electronics_enclosure_v16/README_大陆可采购减速电机与直角传动.md)
- [当前 M3508/C620 干式驱动拓扑](local/spiral-soft-arm/hardware/M3508_C620_干式驱动拓扑候选_2026-10-25.md)
- [当前 M3508/C620 供电拓扑图（PNG）](local/spiral-soft-arm/hardware/硬件供电拓扑图_M3508_C620_2026-10-25.png)、[SVG 源图](local/spiral-soft-arm/hardware/硬件供电拓扑图_M3508_C620_2026-10-25.svg)与[供电说明](local/spiral-soft-arm/hardware/M3508_C620_供电拓扑重规划_2026-10-25.md)
- [历史 M2006/C610 干式驱动拓扑](local/spiral-soft-arm/hardware/M2006_C610_干式驱动拓扑候选_2026-10-23.md)
- [历史 4092 硬件连接拓扑图（PNG）](local/spiral-soft-arm/hardware/硬件连接拓扑图_2026-10-22.png) 与 [SVG 源文件](local/spiral-soft-arm/hardware/硬件连接拓扑图_2026-10-22.svg)
- [历史 4092 拓扑与接口补充清单](local/spiral-soft-arm/hardware/硬件拓扑与接口补充清单_2026-10-22.md)
- [电机单台验证记录模板](local/spiral-soft-arm/hardware/4092_单台样机验证流程与记录模板.md)

## 安装与运行

不同模块依赖不同的 Python 包，建议分别建立虚拟环境。以下命令以 Windows PowerShell 为例。

### 运行设计工具

```powershell
cd design-tool
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python DesignTool.py
```

设计工具提供二维螺旋草图、参数调整、三维预览及 STEP/STL、MuJoCo XML 等导出功能。更详细的界面操作和截图见[`design-tool/README.md`](design-tool/README.md)。依赖版本和 Python 兼容说明以该目录的 `requirements.txt` 与 README 为准。

### 运行水下仿真

```powershell
cd local/spiral-soft-arm/simulation/v3
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python run_cases.py --output-dir results/reproduction
python sweep_candidates.py --output-dir results/search/reproduction
```

`run_cases.py` 运行淡水/海水 × 1 m/5 m 四工况；`sweep_candidates.py` 执行配置中的几何/驱动候选搜索和敏感性探针。输出是仿真结果，不是水下试验记录。当前锁定依赖见[`simulation/v3/requirements.txt`](local/spiral-soft-arm/simulation/v3/requirements.txt)。

### 使用制造分割器

```powershell
python fabrication/splitter_generator.py <模型.step或模型.stl> --axis z --max-span-mm 150
```

也可通过 `--cut-positions-mm` 指定切割位置，通过 `--build-volume-mm X,Y,Z` 检查分件包围盒。当前分割器执行几何切分，不负责连接件设计、结构强度或打印工艺认证。参数和输出格式见[`fabrication/README.md`](fabrication/README.md)。

### 使用多机器人阵列扩展

在具备 `mujoco` 和 `PySide6` 的 Python 环境中，从仓库根目录运行：

```powershell
python extensions/multi-robot-array/array_gui.py
```

该扩展以已有 MuJoCo XML 为输入，生成阵列 XML；参数说明和命令行入口见[`扩展 README`](extensions/multi-robot-array/README.md)。

## 验证状态与下一步

| 验证层级 | 当前记录 | 尚未证明的内容 |
| --- | --- | --- |
| 几何/CAD | B32 主体基线单独存档；v23 三路 M3508、湿侧线轮、顶盘斜孔、根部导入、CNC 轴套和轴封座已输出 STEP/预览，173 个组件完成静态干涉审查 | 齿轮实物齿形、打印强度、装配公差、导管磨损、轴封寿命和动态间隙 |
| 仿真 | v4 四种淡水/海水工况运行稳定，状态有限 | 5 mm 抬升任务失败；尚不能证明真实水动力、腱索或电机性能 |
| 切片 | 80 mm 基部/尖端短样有几何文件 | 未见供应商切片预览、实际打印批次和打印记录 |
| 材料/腱索 | TPU 95A 与三腱路线为当前研究基线 | 本批 TPU 拉伸/弯曲曲线、孔道摩擦、松弛、回差和疲劳未测 |
| 执行器/电控 | v23 使用 M3508/C620；V27 使用 M2006/C610 模块化驱动候选；STM32 和 UPS 作为控制及电源候选 | 各候选的硬件边界不能混用；V27 真实齿轮、轴承载荷、轴封和 5 m 验证未完成 |
| 负载任务 | 仿真目标为接触并保持目标物 | 当前 100 g 抓取保持未通过；实物台架任务尚未完成 |
| 防水/承压 | 5 m 淡水/海水和 30 分钟运行作为设计目标 | 无压力舱校核、渗漏、腐蚀、绝缘或全时长水下试验 |
| **V30 参数化臂带重设计** | **500–1600 mm 臂带的五约束扫描；钻孔律已改为"核心曲线自身的定律"（中点之间插值核心半径/垂度/倾角），跨度函数的 20.5 mm 跳变已治愈（实测降至 0.0144 mm），内层解现在收敛（45 行，跨度误差 0.000000 mm）；修掉了"间隙律问错对象"这个一直活着的缺陷（关节序号被当成轴向位置，所有间距都按小了十倍的孔径定，根部鼓相撞 535 mm³），修好后 51 个关节干涉全部归零** | **设计点尚未落定；打印件、试样、疲劳和水下验证全部未做** |

##### V30：为什么臂带要重设计，以及这一轮修好了什么

用户在 2026-12-01 定下臂带为 **500–1600 mm**，理由是"2600 mm 过于长，不方便组装及运输"，
优先考虑 500–1000 mm。**2600 mm / 52 单元因此被取代为设计点**（契约 §7.6h），
但 §7.6g 的**机理**（尤其第五约束"钻孔要装得进鼓"）依然有效。

这一轮最重要的一次修复不在参数里，在**律**里：

- **跨度函数曾有一个 20.505 mm 的跳变**（p = 0.3920 处）。二分法假定连续，于是留下约半个跳变的
  残差（实测 9.32–11.04 mm），内层解的停机判据 `abs(span - span_len) < 1e-6` **从不触发**，
  求解器跑满 60 轮并返回最后一轮 —— **错的答案**。
- **根因是钻孔律按单元分段常数**（35 个台阶，最大 31.67 mm），而 `v29_arm._build` 把每个鼓裁到
  `bore_r(x) + END_WALL`：**律的台阶 = 裁切的台阶 = 鼓长的台阶 = 间隙的台阶 = 跨度的台阶。**
- **治法是让钻孔律成为核心曲线自身的定律**：在各单元**中点**之间插值核心半径、垂度和倾角，
  于是律处处连续，而且每个位置的钻孔**就是** `core_radius_at(x) + sag(x) + CLEAR` ——
  **芯被打印在上面那条曲线上，所以钻孔永远装得下芯。**
  **实测：跨度跳变 19.035421 → 0.014410 mm，且内层解收敛（45 行，跨度误差 0.000000 mm）。**
- **间隙定律改用"关节自己的钻孔"** `max(v_j, v_{j+1})`：此前它读 `bore_r(x_joint)`，
  而 `x_joint`落在**间隙里**，所以间隙定律成了带不连续性的不动点，**分离量实测为负**
  （-0.261830 / -19.283103 mm），单元互相重叠。

**然后发现了一个一直活着的严重缺陷：间隙定律问错了对象。**

`v29_arm.solve` 的 `joint_bore` 参数是一个**可调用对象**，而 `v29_arm._build` 把它当
`joint_bore(j)` 调用 —— **j 是关节序号**。**但传进去的对象是钻孔律本身，
它的 `__call__` 收的是轴向位置。** 于是序号 50 被当成"沿臂 50 mm"，
律答了 **4.0520 mm**（一个靠近尖端的孔径），而不是该关节真实的 **41.8384 mm**。

- **后果：臂上每一个间距都是按小了约十倍的孔径定的。** 根部间距出来只有 **1.7231 mm**，
  而律要的是 **17.8759 mm**，**鼓就相撞：verify 测到关节 50 处 535.198129 mm³ 的干涉**
  （其余 50 个关节都是 0.000000 mm³，所以这个失败看起来像"根部的局部问题"）。
- **为什么它躲过了所有检查：** 不动点收敛到残差 **0.000000e+00** ——
  **收敛只证明不动点收敛了，不证明它收敛到了正确的答案。**
- **修法：按对象自己的名字去问**（`joint_bore.the_joint_bore(j)`）。**这个方法本来就存在、
  文档也在**，只是调用点没用它。**实测：间距现在在每个关节上都等于律的间距
  （51 个关节最大偏差 0.000000 mm），根部间距 1.7231 → 15.5994 mm，干涉全部归零。**
  新增回归测试 `_test_gap_law.py`（6 项检查，含负控制和直接检查调用点源码）。

**约束因此迁移了，而杠杆也换了：**

| 约束 | 谁能动它 | 机理 |
|---|---|---|
| **钻孔** | **单元数** | 孔径要装下芯**和芯偏离鼓轴的垂度**，而垂度按 ~1/n² 降 |
| **平衡** | **尖端粗细** | 座面颈部半径被榫头根部限制，而榫头根部又被鼓的半径限制 |
| **核心** | **单元数↑ 会压低它，尖端粗会压低它** | 自由跨距变短则芯变细，而根部力矩不降 |
| **核心** | **臂长** | **根部扭矩不含臂长**，而力臂随臂长增长 —— **所以臂越长核心越好** |

实测（1600 mm，尖端 8.8，根部 45）：**钻孔余量** n=24 是 **−17.61 mm**，
n=30 是 −10.56，n=36 是 −5.75，n=42 是 −2.38，**n=48 是 −0.89** —— **交点在 n ≈ 50**。
**尖端也是杠杆：** n=54 时尖端 8.8 给平衡 1.1582，**尖端 11.0 给 1.2912 且钻孔转正（+0.266 mm）**。

**但那组测量把根部钉在 45、尖端钉在 8.8 —— 是空间的一个角落。**
**放开这两个参数后，真正的图景是三个杠杆在**做交易**：

**单元数是在钻孔和核心之间做交易**（1600 mm，根部 65，尖端 13）：

| n | 核心 | 平衡 | d/D | 钻孔 |
|---|---|---|---|---|
| **40** | **1.3857** | **1.4357** | 10.284 | +0.508 |
| 48 | 1.3354 | 1.3455 | 8.266 | +1.304 |
| 56 | 1.2636 | 1.2668 | 6.989 | +1.822 |

**核心随 n 单调下降，钻孔随 n 上升 —— 钻孔要 n ≈ 48–56，核心要 n ≈ 40。**

**根部直径是第四个杠杆，而且它同时是地板。**
**根部 85 全面优于根部 65；根部 135/160 时 1000 mm 和 1200 mm 的臂直接"不可达"。**
**根部直径决定锥度，而锥度决定根部鼓的长度，根部鼓的长度决定自由弧长，弧长决定芯的半径。**

**第一批可行点（探针 54 点中找到 9 个）：**

| 臂长 | 根部 | 尖端 | n | 核心 | 平衡 | d/D | 钻孔 | 打印段 |
|---|---|---|---|---|---|---|---|---|
| 2000 | 65 | 14 | 48 | **1.5512** | **1.5978** | 10.267 | +0.818 | 10 |
| 2200 | 65 | 14 | 48 | 1.6716 | 1.6005 | 11.082 | +0.391 | 11 |
| 2000 | 85 | 12 | 48 | 1.5164 | 1.5273 | 8.241 | +0.846 | 10 |
| 2200 | 85 | 16 | 48 | 1.6333 | 1.6449 | 10.454 | +1.831 | 11 |

**这九个全在 2000 mm 以上 —— 与用户"优先 500–1000 mm"的偏好有距离。**
**所以下一个问题是：根部直径能不能把长度地板压下去？** 正在扫。

### V30 设计点：**1800 mm / 根部 Ø105 / 尖端 Ø16 / 30 单元 / 转角 42.4138°**

探针测出了臂实际能闭合的地方：

| 强度取值 | 最短可行臂长 |
|---|---|
| **20.58 MPa**（第三方实测的打印件，保守） | **1800 mm** |
| **27.30 MPa**（拓竹 TDS，打印件） | **1200 mm** |
| 1000 mm 需要 | **29.88 MPa** —— **比 TDS 还高** |

**用户想要的 500–1000 mm 在 TPU 95A + 1.5 安全系数下做不出来。**
**这不是几何的必然，是强度取值定的** —— 因为核心裕度 ∝ 强度，同一套几何换个强度数字就换个答案。

**选定的设计点在两个强度取值下都通过，所以它不依赖那个选择：**

| 项 | 实测 | 要求 | |
|---|---|---|---|
| 核心裕度 | **1.5258×**（13.4882 MPa，单元 10） | ≥ 1.5 | ✓ |
| 平衡裕度 | **1.5402×**（单元 8） | ≥ 1.5 | ✓ |
| 绳径比 d/D | **14.3893** | ≥ 6 | ✓ |
| 钻孔余量 | **+0.7495 mm** | ≥ 0 | ✓ |
| 打印分段 | **9 段**，最长 **229.74 mm**，最大 **Ø105.00 mm** | **250×210 床放得下** | ✓ |
| 绑定的约束 | **无** | — | ✓ |

**四个参数为什么各自是这样：**

- **单元数 52 → 30。** 单元数在**钻孔和核心之间做交易**：更多单元垂度更小（钻孔装得下），
  但自由跨距更短（芯更细、应力更高），而根部力矩不降。
- **尖端 8.8 → 16.0。** 座面颈部半径被榫头根部限制、榫头根部又被鼓的半径限制 ——
  所以粗尖端给尖端侧的关节更粗的颈部，**抬高平衡裕度**。
- **臂长 2600 → 1800。** 根部扭矩**不含臂长**（`dTheta·(n−1)` 就是固定的 1230°），
  所以力臂随臂长增长而力矩不降，核心裕度随臂长升。
- **根部 Ø120 → Ø105。** **它从来就不是设计点的一部分**（是 `v29_arm` 的模块全局），
  **现在它从设计点读取** —— 写进常量却没人读，那只是注释。
  机理：根部直径 → 锥度 → 根部鼓长 → 自由弧半径 → 芯半径。
  **而根部同时是长度地板** —— 根部 135/160 时 1000 mm 和 1200 mm 的臂直接"不可达"。

**设计点是证出来的，不是假设的：** 负控制触发（尖端减到 12 钻孔变负），
布局 34 次迭代收敛、残差 6.3e-10 mm，常量自检 17 项 0 失败。

### 臂体架构的一个**矛盾**，以及它的解（2026-12-04）

这一轮查出一个比参数更深的问题：**V30 的"离散鼓 + 独立弹性芯"拓扑本身自相矛盾。**

**三个要求同时压在一个鼓上：**

| # | 要求 | 为什么不能动 |
|---|---|---|
| 1 | **芯在鼓里弯**（垂度 `sag = R·(1−cos a1)`） | 芯的半径律要它：自由跨距是 `R·Θ` |
| 2 | **索道在离**芯中心线 `r_c` 处** | `r_c` **就是力臂**，全部芯半径和应力都由它定 |
| 3 | **鼓的外表面在离鼓轴 `prof` 处** | 布局自己的型线律，关节间隙律也按它算 |

由 1+2，索道离鼓轴是 `sag + r_c`，于是必须 `sag + r_c + r_h ≤ prof`。
**实测：29/29 个鼓都不满足**，单元 28 差 **22.0919 mm**。
负控制触发（放松任一要求矛盾即消失，−5.1353 mm），所以这是真矛盾，不是测量假象。

**三个出路，各自实测：**

- **(A) 挪索道** → 破 (2)：力臂变了，芯半径和应力全变，设计的强度基础动摇。
- **(B) 芯在鼓里走直、弯全部放到间隙** → 破 (1)：自由跨距从 128.365 mm 掉到 32.624 mm，
  **应力 ×2.84**（`σ ∝ l_free^-0.5`）。
- **(C) 截面以芯为心** → 破 (3)：鼓最多**粗 27.2272 mm**，关节间隙律（按端面算）失效。
  ——**这正是 `_v30_curved_drum.py` 做的事，所以曲鼓还不是正确答案。**

**为什么 (1) 成立：** 拓扑 (B) 只把芯**粘在鼓的尖端面**，芯的根部在下一个鼓的孔里**是自由的**，
自由端必须由弧来带。而 `R·sin(a1)` 恰好就是鼓长，所以芯的弧本来就跨过整个鼓。

**解：拓扑 (B')——芯在鼓的**两端面**都粘。** 于是鼓那一段是直的，整个转角在间隙里，
`R = L_gap/sin Θ`，**垂度精确为零**：

- 钻孔变成 `r_core + CLEAR`，根部 **11.0771 mm** 而不是 38.3043 mm（小 3.5 倍）；
- 鼓**不变粗**，关节间隙律**成立**；
- 索道装得下（每个鼓 `r_c + r_h ≤ prof`）；
- **现有的直鼓 CAD 反而变对了** —— 芯走直时，直鼓里 `r_c` 处的索道正是对的。

**但代价是真实的：自由跨距塌缩 3.9 倍，应力 ×2.84（12.028 → 33.602 MPa），
裕度 0.5772× 而不是 V30 声称的 1.5258×。**
**V30 的芯裕度是建立在一个**不可能存在**的自由跨距上的。**

**而且它是可以救回来的：** 间隙律 `g = 2·tan(Θ/2)·r_bore + GAP_DRUM_K·L_drum`，
自由跨距 `l_free = L_gap·Θ/sin Θ`，所以 **`GAP_DRUM_K` 能买到自由跨距而不花鼓长** ——
这正是拓扑 (B) 没有的杠杆。实测：间隙 ×2 给 20.874 MPa，×3 给 15.400 MPa，都在限内。
**所以设计点必须重新求解，而不只是重新核对。**

作者自己的形状正指向这里：他不是"离散件"，而是**沿 Z 的一整圈连续体**，
芯**并入截面**（无孔、无芯鼓界面、无间隙），外表面按
`max(型线, core_r·1.18, 包住索中心线)` 来定 —— **他的芯不弯，所以没有垂度。**

这一轮还清掉了两个**测量错误**（不是模型缺陷）：

- `u.core_r` 曾被测出比核心律小 43%–76%。**在同位置同量上重测，比值在全部 36 个单元上
  都是 1.0000，最大分歧 0.000000000 mm** —— CAD 打印的芯和强度计算用的芯是同一个芯。
- `v30_verify` 的关节转角检查**硬编码了 30°**，而布局的实际转角是 `lay.dtheta_deg`
  （51 单元时 24.1176°），所以它对一条完全正确的脊柱报了 5.88° 误差。
  已改为读布局自身的转角（最差 4.97e-14 deg）**并加了负控制**；该失败在已提交基线上同样复现，
  **不是回归**。

电机选型与臂长**无关**，这一点已实测确认：根部扭矩律
`tau_root = t_tip · r_spool · e^(mu · dTheta · (n−1))` 里 `dTheta·(n−1)` 就是总卷曲 1230°，
**律中没有臂长**。500/700/1000 mm 在 n=24 和 n=38 下都给出**完全相同**的
0.780000 N·m 根部扭矩、3.890775 N 尖端力和 100.00 % 的 M2006 占用率。
**最长臂长由芯的强度定，不由电机定。**

详见契约 [§7.6h](local/spiral-soft-arm/solidworks/integrated_assembly_v27_1m_modular_m2006/physics_review/V29参数契约.md)。

建议的验证顺序是：检查 80 mm 短样切片并打印 → 测量尺寸、穿腱、低张力弯折与回弹 → 标定材料刚度和腱道摩擦 → 单台电机/电调测量转速、力矩、电流、温升和反馈 → 完成三路装配与动态绳路检查 → 台架抓取验证 → 通过结构审查后进行规定深度的压力与水下运行试验。每一阶段都应记录候选版本、源文件/模型哈希、材料批次、设备、参数、原始数据和结果。

当前打印边界详见[打印放行条件](local/spiral-soft-arm/preprint/v2/当前状态与放行条件.md)。v23 CAD 文件即使通过静态几何布置检查，也不等于“可直接打印”或“可下水”。

## 候选版本和证据管理

仓库包含多个几何和驱动候选，文件相似不表示它们是同一版本：

- **B32 论文构形**：当前 550 mm 三腱主体基线；与其配套的 STEP/STL 和几何验收单独存档。
- **Stage A 候选**：Blender 参数探索得到的 A/B 系列几何候选，主要用于比较轮廓和几何门槛。
- **用户 3.0 候选**：独立的一体化几何试验，不是 B32 的尺寸或验证证据。
- **刚性连杆姿态候选**：用于姿态表达/机构比较，不代表连续 TPU 结构的真实变形。
- **电子仓 v1–v10**：根部驱动、线轮、外罩和分段方案的历史迭代；其中 v10 保留 4092 湿侧电机布局。
- **电子仓 v11**：三个独立干式电机筒的历史布局候选；外伸筒体和后盖预览问题促成 v12 改型。
- **电子仓 v12**：三台 M2006 共用干侧空间、三条干侧管路、独立轴、迷宫与骨架油封及湿侧线盘的历史布置候选。
- **电子仓 v13**：首次紧凑竖装方案，保留作历史对照。
- **电子仓 v14**：三台 M2006 竖装于共用干仓、线盘同轴竖装的历史候选。
- **电子仓 v15**：M2006 竖装、水平切向线盘轴和干式直角传动舱的历史候选。
- **电子仓 v16**：M3508 P19/C620 与 1:1 直角齿轮的历史布置候选。
- **电子仓 v23**：三路 M3508、顶盘斜孔、根部导入与 Ø10 输出轴封座的接口几何基线；打印和水密尚未定型。
- **电子仓 v24**：在 v23 机构上重排本轮选定的电池、电调、主控、电源模块和面板接口；尚未完成实物孔位和密封定型。
- **电子仓 v25**：当前电源输入候选，加入24→5 V降压模块、M28异形孔、5 mm局部沉台、承力环和外接插头空间；密封细节和实物端子仍待确认。
- **整机 V27**：1 m、42 单元、四段臂体与三 M2006 整板驱动的模块化候选；固定轴承、轴封、轴和湿侧线轮留在基座。齿轮选用 KHK SM1.25-25H 组成 1:1 直角齿轮对；CAD 仍是目录尺寸包络，未建齿形，H 型目录表面耐久转矩 1.35 N·m 对比 M2006 连续最大 1.0 N·m 余量有限；输出轴承跨距已调整至约 74.5 mm。啮合、轴强度、打印、水密、温升和负载验证尚未完成。
- **整机 V26**：保持原B32机械臂和三路驱动不变，整合V25电子仓并增加全高/根部审查；静态坐标与STEP候选，尚未完成打印、运动和水密验证。
- **MuJoCo 刚体模型**：用于机制与参数分析的降阶模型；其中的单元碰撞 STL 不是打印零件。

本项目使用分阶段证据门槛：**几何检查 → 切片检查 → 短样打印 → 腱线与无负载运动 → 抓取/负载测试 → 水下与压力测试**。网格闭合、STEP 可读、仿真状态有限或图片外观正常，都不能单独证明零件可打印、机构可动、负载可抓取或整机防水。

## 上游来源、引用与许可

设计工具和研究基础来自 [Zhanchi Wang 的 Open-Spiral-Robots](https://github.com/ZhanchiWang/Open-Spiral-Robots)。使用上游工作时请保留归属并按上游项目页面要求引用：

```bibtex
@software{wang_openspirob,
  title        = {OpenSpiRobs: Open Spiral Robots Toolkit},
  author       = {Wang, Zhanchi},
  year         = {2026},
  url          = {https://github.com/ZhanchiWang/Open-Spiral-Robots}
}
```

本仓库适用根目录 [`LICENSE`](LICENSE) 中的 **PolyForm Noncommercial License 1.0.0**；商业用途需按许可条款另行取得许可。`design-tool/LICENSE` 也保留上游许可。

第三方材料不因根目录许可证而改变原有条款：[`related-papers/`](related-papers/) 中未修改的论文副本采用 CC BY-NC-ND 4.0；[`hardware/reference/`](hardware/reference/) 中的供应商 STEP 和手册保留各自版权和使用条件。复用这些文件前请查看对应目录说明。
