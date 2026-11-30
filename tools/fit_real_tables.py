# -*- coding: utf-8 -*-
"""现实射表验证：用 WoWS 反推出来的两个式子去拟合真实坦克炮射表"""
import numpy as np, itertools, json

AC, AM, AV = 1e-7, 0.69, 1.38   # 穿深式：C, m^0.69, v^1.38, d^-1.07
B = 1.38
XS = np.array([0.010, 0.100, 0.500, 1.000, 1.500, 2.000])   # km

SHELLS = [
    # name, 口径mm, 弹重kg, 初速m/s, 射表(10/100/500/1000/1500/2000 m)
    ("BR-471 (APHE, D-25T)",      122, 25.00, 781, [205, 201, 182, 161, 143, 126]),
    ("BR-471B (APHEBC, D-25T)",   122, 25.00, 795, [205, 203, 192, 178, 166, 155]),
    ("BR-471D (APCBC, D-25T)",    122, 25.00, 800, [230, 227, 215, 200, 186, 173]),
    ("PzGr 39/43 (APCBC, KwK43)",  88, 10.16, 1000, [237, 234, 222, 207, 193, 180]),
    ("PzGr 39 (APCBC, KwK36)",     88, 10.16, 773, [120, 119, 110, 100, 91, 83]),
]


def pen0(cal, m, v, K):
    return AC * m ** AM * v ** AV / (cal / 1000) ** 1.07 * K


def c_of(cal, m, drag):
    return 6582 * (drag * (cal / 1000) ** 2 / m) ** 1.25


def pen(x, cal, m, v, K, drag):
    return pen0(cal, m, v, K) / (1 + c_of(cal, m, drag) * x) ** B


print(f"{'弹种':<28}{'口径':>5}{'弹重':>7}{'初速':>6}{'K':>7}{'风阻':>7}{'MAPE':>8}{'max':>7}")
out = []
for nm, cal, m, v, tab in SHELLS:
    tab = np.array(tab, float)
    best = None
    for K in np.arange(800, 4200, 5):
        for drag in np.arange(0.10, 0.60, 0.002):
            pr = pen(XS, cal, m, v, K, drag)
            e = np.abs(pr / tab - 1)
            score = e.mean()
            if best is None or score < best[0]:
                best = (score, K, drag)
    score, K, drag = best
    pr = pen(XS, cal, m, v, K, drag)
    e = np.abs(pr / tab - 1)
    print(f"{nm:<28}{cal:>5}{m:>7}{v:>6}{K:>7.0f}{drag:>7.3f}{score*100:>7.2f}%{e.max()*100:>6.2f}%")
    out.append(dict(name=nm, cal=cal, mass=m, v0=v, K=round(float(K)), drag=round(float(drag), 3),
                    table=tab.tolist(), pred=[round(float(x), 1) for x in pr],
                    mape=round(float(score * 100), 2), maxerr=round(float(e.max() * 100), 2)))

# 固定 drag=0.28（用户在页面上试的那个值）时 K 只需一参数
print("\n固定风阻 0.28 只拟合 K：")
for nm, cal, m, v, tab in SHELLS:
    tab = np.array(tab, float)
    best = min(((np.abs(pen(XS, cal, m, v, K, 0.28) / tab - 1).mean(), K) for K in np.arange(500, 5000, 1)))
    pr = pen(XS, cal, m, v, best[1], 0.28)
    print(f"  {nm:<28} K={best[1]:.0f}  MAPE {best[0]*100:.2f}%")

json.dump(out, open(r"E:\NA\out_wows\real_shells.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\nwrote out_wows/real_shells.json")
