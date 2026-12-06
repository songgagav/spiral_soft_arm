import io

# ---------------------------------------------------------------- the
# the risk DOC.
P = 'v29_risk_m3508_impact.md'
src = io.open(P, encoding='utf-8', newline='').read()
OLD = '''| 契约的杠杆 | **1 kg 钢珠使重心移动 279 mm** |'''
NEW = '''| 契约的杠杆 | ~~1 kg 钢珠使重心移动 279 mm~~ **← 这个数是错的，见下** |
| **实测**（`v30_pitch.py`，2026-11-30） | **满载 11.64 kg 把重心从 z = +29.72 mm 拉到 z = −97.84 mm，即下降 127.56 mm（合 10.96 mm/kg）** |'''
assert OLD.replace('\r\n', '\n') in src.replace('\r\n', '\n')
src = src.replace(OLD.replace('\r\n', '\n'), NEW.replace('\r\n', '\n'), 1)

OLD2 = '''电机的 480 g 增量，对重心的影响**远小于钢珠**。'''
NEW2 = '''> **⚠️ 那个 279 mm 的数在算术上不可能**（整机加臂 6493 g，1 kg 钢珠
> 最多把重心移动 26 mm；满载 303 mm，不是 3252 mm）。**它被引用在三
> 处，一处也没算过。** 实测值见上表，详见契约 §7.5a。

电机的 480 g 增量，对重心的影响**远小于钢珠**。'''
assert OLD2.replace('\r\n', '\n') in src.replace('\r\n', '\n')
src = src.replace(OLD2.replace('\r\n', '\n'), NEW2.replace('\r\n', '\n'), 1)
io.open(P, 'w', encoding='utf-8', newline='').write(src)
print('the risk doc is corrected')

# ---------------------------------------------------------------- the
# the risk SCRIPT.
P2 = 'v29_risk_m3508_impact.py'
s2 = io.open(P2, encoding='utf-8', newline='').read()
OLD3 = '''    print("     and the contract says 1 kg of shot moves the CG by 279 mm.")'''
NEW3 = '''    print("     *** THE CONTRACT's 279 mm/KG WAS WRONG (2026-11-30) ***")
    print("     *** 1 kg of shot can move the CG by at most ~26 mm; the")
    print("     *** FULL 11.64 kg moves it 127.56 mm, not 3252 mm. ***")
    print("     *** The measured numbers are in `_v30_pitch.json`. ***")'''
assert OLD3.replace('\r\n', '\n') in s2.replace('\r\n', '\n')
s2 = s2.replace(OLD3.replace('\r\n', '\n'), NEW3.replace('\r\n', '\n'), 1)
io.open(P2, 'w', encoding='utf-8', newline='').write(s2)
print('the risk script is corrected')
