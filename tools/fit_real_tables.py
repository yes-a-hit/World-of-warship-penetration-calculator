# -*- coding: utf-8 -*-
"""现实射表验证（修正版）：用真实苏联射表，而不是游戏表

数据源：122mm Д-25Т 的 «Таблица бронепробиваемости»，угол встречи 90°（垂直靶），
      100 / 300 / 500 / 1000 / 1500 / 2000 / 3000 m。
      数值引自 ru.wikipedia「ИС-3」条目「Боеприпасы пушки Д-25Т」章节（原表出自射击表）。
"""
import numpy as np, json

C, EM, EV, ED = 1e-7, 0.69, 1.38, -1.07
B = 1.38

SHELLS = [
    dict(name="BR-471B", kind="APHEBC 钝头被帽", cal=122, mass=25.0, v0=781,
         xs=[0.100, 0.300, 0.500, 1.000, 1.500, 2.000, 3.000],
         tab=[165, 160, 155, 145, 135, 125, 105]),
    dict(name="BR-471", kind="APHE 尖头", cal=122, mass=25.0, v0=781,
         xs=[0.100, 0.300, 0.500, 1.000, 1.500, 2.000, 3.000],
         tab=[164, 157, 150, 130, 115, 100, 75]),
    dict(name="BR-471D", kind="APCBC 尖头带帽", cal=122, mass=25.0, v0=781,
         xs=[0.500, 1.000, 1.500, 2.000, 3.000],
         tab=[185, 170, 155, 145, 125]),
]


def pen0(cal, m, v, K):
    return C * m ** EM * v ** EV * (cal / 1000.0) ** ED * K


def c_of(cal, m, drag):
    return 6582 * (drag * (cal / 1000.0) ** 2 / m) ** 1.25


def pen(x, cal, m, v, K, drag):
    return pen0(cal, m, v, K) / (1 + c_of(cal, m, drag) * x) ** B


out = []
print(f"{'弹种':<10}{'K':>6}{'风阻':>7}{'MAPE':>8}{'max':>7}   逐点误差(%)")
for s in SHELLS:
    xs = np.array(s["xs"]); tab = np.array(s["tab"], float)
    best = None
    for K in np.arange(600, 4000, 2):
        for drag in np.arange(0.05, 0.70, 0.001):
            pr = pen(xs, s["cal"], s["mass"], s["v0"], K, drag)
            e = np.abs(pr / tab - 1).mean()
            if best is None or e < best[0]:
                best = (e, K, drag)
    e, K, drag = best
    pr = pen(xs, s["cal"], s["mass"], s["v0"], K, drag)
    err = (pr / tab - 1) * 100
    print(f"{s['name']:<10}{K:>6.0f}{drag:>7.3f}{e*100:>7.2f}%{np.abs(err).max():>6.2f}%   "
          + " ".join(f"{x:+.1f}" for x in err))
    out.append(dict(name=s["name"], kind=s["kind"], cal=s["cal"], mass=s["mass"], v0=s["v0"],
                    xs=[round(x, 3) for x in s["xs"]], table=s["tab"],
                    K=int(K), drag=round(float(drag), 3),
                    pred=[round(float(v), 1) for v in pr],
                    mape=round(float(e * 100), 2), maxerr=round(float(np.abs(err).max()), 2),
                    pen0=round(float(pen0(s["cal"], s["mass"], s["v0"], K)), 1)))

json.dump(out, open(r"E:\NA\out_wows\real_shells.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("\nwrote real_shells.json")
for o in out:
    print(f"  {o['name']}: pen0(0m)={o['pen0']} K={o['K']} drag={o['drag']} MAPE={o['mape']}%")
