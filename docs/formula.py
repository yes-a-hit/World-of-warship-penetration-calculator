# -*- coding: utf-8 -*-
"""战舰世界（WoWS）穿深 / 标伤公式 —— 由两份实测数据反推

用法：
    python wows_formula.py                      # 示例表
    python wows_formula.py 406 1225 762 2520 0.352 15
        # 口径mm 弹重kg 初速m/s 硬度K 风阻 距离km
    from wows_formula import pen0, pen_at, dmg_he, dmg_ap, dmg_sap
"""
import math, sys

# ---------------- AP 穿深 ----------------
# 出膛穿深：pen0 = 1e-7 · m^0.69 · v0^1.38 · d^-1.07 · K     （d 用米）
# 距离衰减：v(x) = v0/(1+c·x)  →  pen(x) = pen0/(1+c·x)^1.38  （x 用 km）
# c = 7080 · drag^1.21 · d^2.54 · m^-1.26
PEN = dict(C=1e-7, m=0.69, v=1.38, d=-1.07, K=1.0, B=1.38,
           cA=6582.0, cP=1.25,
           cC=7080.0, cdrag=1.21, cd=2.54, cm=-1.26)


def pen0(mass_kg, v0, cal_mm, K):
    d = cal_mm / 1000.0
    return PEN["C"] * mass_kg**PEN["m"] * v0**PEN["v"] * d**PEN["d"] * K**PEN["K"]


def c_coef(drag, cal_mm, mass_kg):
    """主式：c = 6582 · (drag·d²/m)^1.25（d 用米）。误差 2%，够用。"""
    d = cal_mm / 1000.0
    return PEN["cA"] * (drag * d * d / mass_kg) ** PEN["cP"]


def c_coef_refined(drag, cal_mm, mass_kg):
    """精式：三指数各自拟合，MAPE 1.5%。"""
    d = cal_mm / 1000.0
    return PEN["cC"] * drag**PEN["cdrag"] * d**PEN["cd"] * mass_kg**PEN["cm"]


def pen_at(dist_km, mass_kg, v0, cal_mm, K, drag):
    c = c_coef(drag, cal_mm, mass_kg)
    return pen0(mass_kg, v0, cal_mm, K) / (1 + c * dist_km) ** PEN["B"]


def pen_profile(mass_kg, v0, cal_mm, K, drag, dists=(0, 5, 10, 14, 18, 22)):
    return {x: round(pen_at(x, mass_kg, v0, cal_mm, K, drag), 1) for x in dists}


# ---------------- 标伤 ----------------
# AP : 由弹重与初速决定（口径只是通过弹重间接进入）
#      D = 46.647 · m^0.4767 · v^0.3432      CV 4.1%，中位误差 0.4%
#      缺弹重时回退口径式 2.333 · cal^1.4327  CV 7.0%
# HE : D = 13.605 · cal^1.0050 × nation_mult  （cal 用 mm，基准=美国）
# SAP: D = 2.676  · cal^1.4211
HE_A, HE_P = 13.6048, 1.0049
HE_NATION = {"美国": 1.000, "日本": 1.156, "英国": 1.121, "泛亚": 1.018, "法国": 1.007,
             "苏联": 1.006, "英联邦": 1.001, "泛美": 0.998, "欧洲": 0.995, "荷兰": 0.995,
             "西班牙": 0.986, "意大利": 0.981, "德国": 0.825}
AP_C, AP_M, AP_V = 46.6468, 0.4767, 0.3432
AP_A, AP_P = 2.3331, 1.4327

# 同弹重同初速下的家族修正（AP，631 艘船残差中位）
AP_FAMILY = {"泛美战列": 0.90, "德系轻巡150": 1.20, "一战老巡洋152": 0.80,
             "德系重巡203": 1.15, "荷兰128": 1.24}
SAP_A, SAP_P = 2.6758, 1.4211
HE_PLAIN_A, HE_PLAIN_P = 10.9946, 1.0432


def _r50(x):
    return int(round(x / 50.0) * 50)


def dmg_he(cal_mm, nation="美国", round50=True):
    v = HE_A * cal_mm**HE_P * HE_NATION.get(nation, 1.0)
    return _r50(v) if round50 else v


def dmg_ap(cal_mm=None, mass_kg=None, v0=None, family=None, round50=True):
    if mass_kg and v0:
        v = AP_C * mass_kg**AP_M * v0**AP_V
    else:
        v = AP_A * cal_mm**AP_P
    if family:
        v *= AP_FAMILY.get(family, 1.0)
    return _r50(v) if round50 else v


def mass_from_damage(cal_mm, v0, D):
    """由 AP 标伤反推弹重：m = (D / (46.6468·v^0.3432))^(1/0.4767)"""
    return (D / (AP_C * v0**AP_V))**(1.0 / AP_M)


def mass_from_pen0(cal_mm, v0, K, pen0_mm):
    """由出膛穿深反推弹重：m = (pen₀·d^1.07 / (1e-7·v^1.38·K))^(1/0.69)"""
    d = cal_mm / 1000.0
    return (pen0_mm * d**1.07 / (1e-7 * v0**1.38 * K))**(1.0 / 0.69)


def dmg_sap(cal_mm, round50=True):
    v = SAP_A * cal_mm**SAP_P
    return _r50(v) if round50 else v


if __name__ == "__main__":
    if len(sys.argv) >= 7:
        cal, m, v0, K, drag, km = [float(x) for x in sys.argv[1:7]]
        print(f"{cal:g}mm {m:g}kg {v0:g}m/s K={K:g} drag={drag:g}")
        print(f"  pen0 = {pen0(m, v0, cal, K):.1f} mm")
        for x in (0, 5, 10, 14, 18, 22):
            print(f"  {x:>2} km: {pen_at(x, m, v0, cal, K, drag):7.1f} mm")
        print(f"  HE {dmg_he(cal)}  AP {dmg_ap(cal)}  SAP {dmg_sap(cal)}")
    else:
        print("口径   HE(美)  HE(日)  AP     SAP")
        for cal in (127, 152, 203, 254, 305, 356, 406, 460):
            print(f"{cal:4d}  {dmg_he(cal):6d}  {dmg_he(cal,'日本'):6d}  {dmg_ap(cal):6d}  {dmg_sap(cal):6d}")
        print("\n穿深示例（406mm 1225kg 762m/s K=2520 drag=0.352）:")
        print("  ", pen_profile(1225, 762, 406, 2520, 0.352))
