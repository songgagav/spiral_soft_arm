"""PATCH: the contract's cable-bend table was measured on the WRONG QUANTITY.

*** (2026-12-01) *** The contract's §7.6b has a table of "the rope
*** hole's radius" and "d/D" per unit, and it says the tip is at
*** d/D = 6.0 -- which is exactly the requirement, so the table
*** reported the tip as MARGINAL rather than as a defect.
***
*** THAT TABLE MEASURED THE HOLE's AXIS RADIUS. *** `unit.cable_hole_r`
*** is the hole's AXIS -- the position of the channel off the drum's
*** axis, which is the MOMENT ARM (0.60 of the arm's radius).  The
*** rope does not bend there.
***
*** *** THE ROPE BENDS IN THE GAP. *** The channel is straight through
*** each drum (it is a loft along the drum's axis), so the rope is
*** STRAIGHT inside a drum.  All the bending happens across the gap,
*** where the rope turns `dTheta` while advancing axially by the gap's
*** length.  So the bend's radius is set by the GAP's LENGTH:
***
***     the chord model:  2 R sin(theta/2) = g   ->  R = g / (2 sin(theta/2))
***     the axial model:      R sin(theta)   = g   ->  R = g / sin(theta)
***
*** They differ by 7 % at the tip, and BOTH fail the rope's 3.0 mm, so
*** the finding does not depend on the modelling choice.  The verdict
*** uses the MORE PERMISSIVE of the two.
***
*** And the measurement is in `v30_cable_bend.py`, which measures it
*** against the layout's own geometry.
"""
import ast

P = "V29参数契约.md"
src = open(P, "rb").read().decode("utf-8")
nl = "\r\n" if "\r\n" in src else "\n"

START = "**⚠️ 弯曲寿命真正的驱动量是最小弯曲半径，而模型里没有这一项：**"
END = "**这一项必须进模型：把绳的弯曲循环数折算成关节的允许循环数。**"

i = src.index(START)
j = src.index(END) + len(END)
OLD = src[i:j]
assert src.count(OLD) == 1
assert "绳孔半径" in OLD and "d/D = 6" in OLD, "the wrong table is not the one"

NEW = """**⚠️ 弯曲寿命真正的驱动量是最小弯曲半径 —— 而上面那张表量错了量，
所以它把尖端判成了"刚好合格"。**

**那张表量的"绳孔半径"是绳孔的**轴线半径**（`unit.cable_hole_r`），
也就是缆绳通道离鼓轴的距离 —— **那是力臂，不是弯曲半径。
缆绳不在那里弯曲。**

**缆绳在间隙里弯曲。** 通道在每个鼓内是直的（沿鼓轴的放样），
所以**缆绳在鼓内是直的；全部弯曲都发生在间隙里** —— 缆绳在跨越
间隙时转过 `dTheta`。所以弯曲半径由**间隙的长度**决定：

```
弦模型：  2 R sin(θ/2) = g   ->  R = g / (2 sin(θ/2))
轴模型：      R sin(θ)  = g   ->  R = g / sin(θ)
```

**两个模型在尖端相差 7 %（1.70 vs 1.83 mm），而两个都不满足 UHMWPE
的 3.0 mm —— 所以这个结论不依赖建模的选择。判定取更宽松的那个。**

**24 单元设计点上的实测（`v30_cable_bend.py`，量的是布局自己的几何）：**

| 关节 | 间隙 (mm) | R 弦 (mm) | R 轴 (mm) | d/D | 判定 |
|---|---|---|---|---|---|
| **0（最紧）** | **1.232** | 1.702 | 1.826 | **3.65** | **不合格** |
| 1 | 1.375 | 1.900 | 2.038 | 4.08 | 不合格 |
| 2 | 1.534 | 2.120 | 2.274 | 4.55 | 不合格 |
| 3 | 1.712 | 2.367 | 2.538 | 5.08 | 不合格 |
| 4 | 1.911 | 2.642 | 2.834 | 5.67 | 不合格 |
| 5 | 2.134 | 2.949 | 3.163 | 6.33 | 合格 |
| 25 | 18.902 | 26.127 | 28.025 | 56.05 | 合格 |

**所以尖端的前 5 个关节全部不合格，最紧的是尖端那个：d/D = 3.65，
而 UHMWPE 要 6.0。间隙必须从 1.232 mm 加长到 2.700 mm（+119 %）。**

**而间隙的长度不是自由的 —— 它由布局的间隙律决定，所以这个缺陷
是可以修的，而修它的杠杆是**尖端直径**：尖端直径 → 尖端鼓半径 →
间隙律 → 间隙长度。**实测：尖端直径 7.0 mm 时尖端的间隙是 2.422 mm，
d/D = 6.03，恰好合格。**

**还有一个更硬的缺口：`v30_cad._cut_the_channel` 只在**鼓内**切通道，
**没有任何东西把缆绳引过间隙。** 所以缆绳在关节处的路径在 CAD 里
是未定义的 —— **而关节恰恰是缆绳疲劳最集中的地方。** 这是设计缺口，
不是调参问题。**"""

src = src[:i] + NEW.replace("\n", nl) + src[j:]
open(P, "wb").write(src.encode("utf-8"))
print("the contract's cable-bend table is corrected (%d chars -> %d)"
      % (len(OLD), len(NEW)))
