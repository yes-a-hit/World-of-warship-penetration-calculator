# -*- coding: utf-8 -*-
"""生成 World of Warships 火炮计算器（单文件 HTML）"""
import io, json, os
import pandas as pd, numpy as np

OUT = r"E:\NA\out_wows"
SITE = r"E:\NA\wows-calc"
os.makedirs(SITE, exist_ok=True)

pen = pd.read_csv(os.path.join(OUT, "pen_raw.csv"))
dmg = pd.read_csv(os.path.join(OUT, "dmg_raw.csv")).drop_duplicates(subset=["name", "cal"])
j = pen.merge(dmg, on="name", suffixes=("_p", "_d"))
j = j[(j.cal_p * 1000 - j.cal_d).abs() < 1]

AC, AM, AV = 46.6468, 0.4767, 0.3432

TYP = [
    dict(max=130, mass=33, v0=861, K=1700, drag=0.234),
    dict(max=160, mass=51, v0=870, K=2258, drag=0.321),
    dict(max=210, mass=125, v0=845, K=2468, drag=0.321),
    dict(max=260, mass=207, v0=900, K=2882, drag=0.270),
    dict(max=330, mass=415, v0=865, K=2432, drag=0.283),
    dict(max=400, mass=800, v0=820, K=2434, drag=0.314),
    dict(max=460, mass=1157, v0=788, K=2539, drag=0.299),
    dict(max=999, mass=2336, v0=765, K=2050, drag=0.308),
]
typ = lambda cal: next((t for t in TYP if cal <= t["max"]), TYP[-1])

want = ["大和", "藏王", "丰后", "雷神", "敷岛", "路易斯安那", "得梅因", "安艺", "斯维亚",
        "科尔伯特", "蒙冲", "田纳西", "伊皮兰加", "安第斯", "自由", "瓦尔帕莱索",
        "武尊", "彼得罗巴甫洛夫斯克", "古斯塔夫大帝", "施里芬"]
PANAM_BB = ("伊皮兰加", "安第斯", "自由")

presets = []
for nm in want:
    r = j[j.name == nm]
    if len(r) == 0:
        continue
    r = r.iloc[0]
    presets.append(dict(
        name=nm, nation=r.nation, cal=int(round(r.cal_d)), mass=round(float(r["mass"]), 1),
        v0=int(r.v0), K=int(r.K), drag=round(float(r.drag), 3),
        ap=(int(r.ap) if pd.notna(r.ap) else None), he=(int(r.he) if pd.notna(r.he) else None),
        fam=("panamBB" if nm in PANAM_BB else ("germDyn" if r.nation == "德国" else "standard")),
        real=[round(float(r.p0), 1), round(float(r.p10), 1), round(float(r.p14), 1),
              round(float(r.p18), 1), round(float(r.p22), 1)]))

# ---- 泛美重巡（新家族，T5–超级；弹重由标伤反推，K/风阻取同口径典型值）----
PANAM_CR = [
    ("五月二十五日 T5", 190, 936, 2050, 4150),
    ("因豪马 T6", 203, 814, 2200, 4750),
    ("埃拉苏里斯总统 T7", 203, 840, 2200, 4800),
    ("哈瓦那 T8", 220, 965, 2350, 5200),
    ("圭梅斯将军 T9", 203, 900, 2200, 4800),
    ("萨尔瓦多 T10", 203, 853, 2200, 4800),
    ("布兰科·恩卡拉达 S", 210, 870, 2250, 5100),
]
for nm, cal, v0, he, ap in PANAM_CR:
    m = (ap / 1.02 / (AC * v0 ** AV)) ** (1 / AM)
    t = typ(cal)
    presets.append(dict(name=nm, nation="泛美", cal=cal, mass=round(m, 1), v0=v0,
                        K=t["K"], drag=t["drag"], ap=ap, he=he, fam="panamCR",
                        real=None, est=True))

EXTRA = [
    # name, nation, cal, mass, v0, drag, K, ap, he
    ("施瓦本 T11", "德国", 533, 2200.0, 820, 0.205, 2050, 23300, 6700),
    ("塞德利茨 T11", "德国", 450, 1325.3, 831, 0.320, 2434, 14400, 5400),
    ("洛林 T10", "德国", 380, 800.0, 820, 0.2763, 2434, 11600, None),
    ("汉诺威 T11", "德国", 483, 1734.0, 810, 0.320, 2050, 17300, 5500),
]
for nm, nat, cal, m, v0, drag, K, ap, he in EXTRA:
    if any(p["name"] == nm.split(" ")[0] for p in presets):
        continue
    presets.append(dict(name=nm, nation=nat, cal=cal, mass=m, v0=v0, K=K, drag=drag,
                        ap=ap, he=he, fam="germDyn", real=None, est=True))

TPL = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>WoWS 火炮计算器 · World of Warships Gun Calculator</title>
<meta name="description" content="由 638 门炮实测数据反推的战舰世界穿深 / 标伤估算器">
<style>
:root{
  --bg:#0a111d; --card:#121d2e; --line:#1e2c42;
  --txt:#e8eef7; --dim:#8fa3bd; --accent:#4ea8de; --accent2:#f4a261;
  --red:#e05c4b; --green:#48b07a;
}
*{box-sizing:border-box}
body{margin:0;background:radial-gradient(1200px 600px at 50% -10%,#16283f 0%,var(--bg) 60%);
  color:var(--txt);font:15px/1.6 "Segoe UI","Microsoft YaHei",system-ui,sans-serif;min-height:100vh}
header{padding:38px 24px 10px;text-align:center}
h1{margin:0;font-size:clamp(24px,3.4vw,38px);letter-spacing:.06em;font-weight:700}
h1 span{color:var(--accent)}
.sub{color:var(--dim);font-size:13px;margin-top:8px;letter-spacing:.08em}
.wrap{max-width:1180px;margin:0 auto;padding:18px 20px 60px;display:grid;
  grid-template-columns:380px 1fr;gap:18px;align-items:start}
@media(max-width:900px){.wrap{grid-template-columns:1fr}}
.card{background:linear-gradient(180deg,rgba(30,44,66,.55),rgba(18,29,46,.9));
  border:1px solid var(--line);border-radius:14px;padding:18px 18px 20px;margin-bottom:18px;
  box-shadow:0 10px 30px rgba(0,0,0,.28)}
.card h2{margin:0 0 14px;font-size:13px;letter-spacing:.16em;color:var(--dim);font-weight:600;text-transform:uppercase}
label{display:block;font-size:12.5px;color:var(--dim);margin:12px 0 5px;letter-spacing:.04em}
input,select{width:100%;background:#0a1421;border:1px solid var(--line);color:var(--txt);
  border-radius:9px;padding:9px 11px;font-size:15px;font-variant-numeric:tabular-nums;outline:none}
input:focus,select:focus{border-color:var(--accent);box-shadow:0 0 0 3px rgba(78,168,222,.15)}
.row{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.hint{font-size:11.5px;color:#6e8299;margin-top:6px;line-height:1.75}
.btns{display:flex;gap:10px;margin-top:16px}
button{flex:1;background:#16283f;color:var(--txt);border:1px solid var(--line);border-radius:9px;
  padding:10px;font-size:14px;cursor:pointer;transition:.15s}
button:hover{border-color:var(--accent);color:var(--accent)}
button.primary{background:linear-gradient(180deg,#2f6f9e,#1f4d70);border-color:#3c86bd}
button.primary:hover{color:#fff;border-color:#5aa8e0}
.res{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}
.stat{background:#0c1724;border:1px solid var(--line);border-radius:11px;padding:13px 14px}
.stat .k{font-size:11.5px;color:var(--dim);letter-spacing:.08em}
.stat .v{font-size:26px;font-weight:700;font-variant-numeric:tabular-nums;margin-top:3px}
.stat .u{font-size:12px;color:var(--dim);font-weight:400;margin-left:3px}
.stat .note{font-size:11.5px;color:#6e8299;margin-top:2px;line-height:1.45}
.stat.ap .v{color:var(--red)} .stat.he .v{color:var(--accent2)} .stat.pen .v{color:var(--accent)}
canvas{width:100%;height:340px;display:block}
.legend{display:flex;gap:18px;flex-wrap:wrap;font-size:12.5px;color:var(--dim);margin-top:10px}
.legend i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px}
table{width:100%;border-collapse:collapse;font-size:13.5px;font-variant-numeric:tabular-nums}
th,td{padding:7px 8px;border-bottom:1px solid var(--line);text-align:right}
th:first-child,td:first-child{text-align:left;color:var(--dim)}
th{color:var(--dim);font-weight:500;font-size:12px;letter-spacing:.05em}
code{background:#0a1421;border:1px solid var(--line);border-radius:5px;padding:1px 6px;font-size:12.5px;color:#a9c7e6}
.formula{font-family:ui-monospace,Consolas,monospace;font-size:13px;color:#a9c7e6;line-height:2}
.formula b{color:var(--accent2);font-weight:600}
footer{max-width:1180px;margin:0 auto;padding:0 20px 40px;color:#6e8299;font-size:12px;line-height:1.9}
.warn{color:var(--accent2)}
</style>
</head>
<body>
<header>
  <h1>World of <span>Warships</span> 火炮计算器</h1>
  <div class="sub">638 门炮 · 631 艘船 · 纯数据拟合，误差 1.9%（穿深）/ 0.4%（AP 标伤）</div>
  <div class="sub" style="margin-top:8px"><a href="index.html" style="color:var(--dim);text-decoration:none">← 首页</a>　·　<a href="solver.html" style="color:var(--accent);text-decoration:none">反推器：从标伤倒算弹重 →</a></div>
</header>

<div class="wrap">
  <div>
    <div class="card">
      <h2>输入</h2>
      <label>预设（真实舰炮）</label>
      <select id="preset"><option value="">— 手动输入 —</option></select>

      <div class="row">
        <div><label>口径 (mm)</label><input id="cal" type="number" value="406" step="1"></div>
        <div><label>弹重 (kg)</label><input id="mass" type="number" value="1225" step="0.1"></div>
      </div>
      <div class="row">
        <div><label>初速 (m/s)</label><input id="v0" type="number" value="762" step="1"></div>
        <div><label>硬度 K</label><input id="K" type="number" value="2520" step="1"></div>
      </div>
      <div class="row">
        <div><label>风阻 (0.2–0.6)</label><input id="drag" type="number" value="0.352" step="0.001"></div>
        <div><label>距离 (km)</label><input id="dist" type="number" value="15" step="0.5" min="0" max="30"></div>
      </div>
      <div class="row">
        <div><label>国家（影响 HE）</label>
          <select id="nation">
            <option>美国</option><option>日本</option><option>英国</option><option>德国</option>
            <option>苏联</option><option>法国</option><option>意大利</option><option>泛亚</option>
            <option>荷兰</option><option>泛美</option><option>欧洲</option><option>西班牙</option><option>英联邦</option>
          </select></div>
        <div><label>家族修正</label>
          <select id="fam">
            <option value="standard">无（标准）</option>
            <option value="panamCR">泛美重巡（HE ×0.78）</option>
            <option value="panamBB">泛美战列（AP ×0.90）</option>
            <option value="germCL">德系轻巡 150（AP ×1.20）</option>
            <option value="old152">一战老巡洋 152（AP ×0.80）</option>
            <option value="germCA">德系重巡 203（AP ×1.15）</option>
            <option value="dutch128">荷兰 128（AP ×1.24）</option>
            <option value="germDyn">德系（AP 随口径：150×1.28 → 406×1.02）</option>
          </select></div>
      </div>
      <div class="btns">
        <button id="autoBtn">按口径填典型值</button>
        <button class="primary" id="calcBtn">计算</button>
      </div>
      <div class="hint">改任何输入都会自动重算。「按口径填典型值」用同口径段的中位弹重/初速/硬度/风阻。</div>
    </div>

  </div>

  <div>
    <div class="card">
      <h2>结果</h2>
      <div class="res">
        <div class="stat pen"><div class="k">出膛穿深</div><div class="v" id="oPen0">—<span class="u">mm</span></div><div class="note">0 km</div></div>
        <div class="stat pen"><div class="k">当前距离穿深</div><div class="v" id="oPenX">—<span class="u">mm</span></div><div class="note" id="oPenXn">—</div></div>
        <div class="stat ap"><div class="k">AP 标伤</div><div class="v" id="oAp">—</div><div class="note" id="oApn">—</div></div>
        <div class="stat he"><div class="k">HE 标伤</div><div class="v" id="oHe">—</div><div class="note" id="oHen">—</div></div>
        <div class="stat"><div class="k">SAP 标伤</div><div class="v" id="oSap">—</div><div class="note" id="oSapn">独立口径律，不是 AP×常数</div></div>
        <div class="stat"><div class="k">落弹时间</div><div class="v" id="oTime">—<span class="u">s</span></div><div class="note" id="oTimeN">积分自 v(x)</div></div>
      </div>
    </div>

    <div class="card">
      <h2>穿深 — 距离曲线</h2>
      <canvas id="chart"></canvas>
      <div class="legend">
        <span><i style="background:#4ea8de"></i>公式曲线</span>
        <span><i style="background:#f4a261"></i>预设炮的实测点</span>
        <span><i style="background:#e05c4b"></i>当前距离</span>
      </div>
    </div>

    <div class="card">
      <h2>关键距离表</h2>
      <table id="tbl">
        <thead><tr><th>距离</th><th>0</th><th>5</th><th>10</th><th>14</th><th>18</th><th>22</th><th>26</th><th>30 km</th></tr></thead>
        <tbody></tbody>
      </table>
    </div>

    <div class="card">
      <h2>公式</h2>
      <div class="formula">
        出膛穿深 <b>pen₀ = 1e-7 · m^0.69 · v^1.38 · K / d^1.07</b><br>
        衰减系数 <b>c = 6582 · (风阻 · d² / m)^1.25</b>　（d 用米、m 用 kg、c 单位 1/km）<br>
        任意距离 <b>pen(x) = pen₀ / (1 + c·x)^1.38</b><br>
        落弹时间 <b>t(x) = (x + c·x²/2) / v · 1000</b><br>
        AP 标伤 <b>D = 46.647 · m^0.4767 · v^0.3432 × 家族</b> → 取整到 50<br>
        HE 标伤 <b>D = 13.605 · cal^1.0049 × 国别 × 家族</b>
          <span style="color:#f0a860">⚠ 手工填写，上式只是同口径平均</span><br>
        SAP 标伤 <b>D = 2.676 · cal^1.4211</b>　—— 自己一套口径律，不是 AP×常数
      </div>
      <div class="hint" style="margin-top:12px">
        <b>家族修正来自残差中位数：</b>泛美重巡 HE ×0.778（7 艘新船全是这个数，范围 0.766–0.778）、
        泛美战列 AP ×0.90、德系轻巡 150 AP ×1.20、一战老巡洋 152 AP ×0.80、德系重巡 203 AP ×1.15、荷兰 128 AP ×1.24。
      </div>
      <div class="hint" style="margin-top:12px">
        <b style="color:#f0a860">同一门炮，HE 也能不一样：</b>
        高粱 150mm（41kg / 930 m/s）HE 2,350，同款炮的淀 2,850（+21%）；
        457mm 里 普鲁士 5,450、佛蒙特 6,450、雷神 8,200（+50%）。
        626 条 HE 数据里，同口径相对中位的散布是 <b>+18.9% / −10.3%</b>。
        所以 HE 那一栏只能当「这个口径大概值多少」，不是能反推的物理量。
      </div>
      <div class="hint" style="margin-top:12px">
        <b>为什么 SAP 不能写成 AP×1.15：</b>同舰实测的 SAP/AP 比在口径上不是常数，还非单调 ——
      </div>
      <table style="margin-top:6px">
        <thead><tr><th>口径 mm</th><th>150–152</th><th>203</th><th>305</th><th>320</th><th>381</th><th>406</th><th>457</th></tr></thead>
        <tbody><tr><td>SAP/AP 中位</td><td>1.28</td><td>1.07</td><td><span class="warn">0.97</span></td><td>1.06</td><td><span class="warn">1.00</span></td><td>1.08</td><td>1.11</td></tr></tbody>
      </table>
      <div class="hint">
        305mm 的 SAP 反而比 AP 低；381mm 全系一律 1.00×（哥伦布这批被砍到和 AP 同值）；
        152mm 又能到 1.28×。所以只能按「口径幂律 + 逐舰修正」来处理。<br>
        标伤卡片的「取整前 → 取整后」就是剩余误差的来源：游戏里的标伤一律是 50 的整数倍。
      </div>
    </div>
  </div>
</div>

<footer>
  数据：638 门 AP 炮（出膛 + 10/14/18/22 km 穿深、落弹时间、弹重、口径、风阻、初速、硬度）、697 艘船的 HE/SAP/AP 标伤，
  外加泛美重巡 T5–超级 7 艘的官方预览数据 —— 那 7 艘的弹重是<b>由标伤反推</b>的估算值，
  硬度/风阻取同口径典型值。纯娱乐项目，非官方数据。
</footer>

<script>
const PRESETS = __PRESETS__;
const TYP = __TYP__;
const NATION = __NATION__;
const FAM = {standard:{ap:1,he:1}, panamCR:{ap:1.02,he:0.778}, panamBB:{ap:0.90,he:1},
             germCL:{ap:1.20,he:1}, old152:{ap:0.80,he:1}, germCA:{ap:1.15,he:1}, dutch128:{ap:1.24,he:1},
             germDyn:{ap:'dyn',he:1}};
// 德系 AP 加成随口径衰减：150mm ×1.28 → 406mm ×1.02 → 460+ ×1.01
const germAp = cal => 1 + 0.28 * Math.exp(-(cal - 150) / 105);
const famAp = (f, cal) => (f.ap === 'dyn' ? germAp(cal) : f.ap);

const $ = id => document.getElementById(id);
const pen0 = o => 1e-7 * Math.pow(o.mass, 0.69) * Math.pow(o.v0, 1.38) / Math.pow(o.cal/1000, 1.07) * o.K;
const cCoef = o => 6582 * Math.pow(o.drag * Math.pow(o.cal/1000, 2) / o.mass, 1.25);
const penAt = (o, x) => pen0(o) / Math.pow(1 + cCoef(o) * x, 1.38);
const timeAt = (o, x) => (x + cCoef(o) * x * x / 2) / o.v0 * 1000;
const r50 = v => Math.round(v / 50) * 50;
const apRaw = (o, f) => 46.6468 * Math.pow(o.mass, 0.4767) * Math.pow(o.v0, 0.3432) * (f || 1);
const heRaw = (o, nat, f) => 13.6048 * Math.pow(o.cal, 1.0049) * (NATION[nat] || 1) * (f || 1);
const sapRaw = o => 2.6758 * Math.pow(o.cal, 1.4211);
const massTyp = cal => 16584.774 * Math.pow(cal / 1000, 3.07);
const typOf = cal => TYP.find(t => cal <= t.max) || TYP[TYP.length-1];

const read = () => ({
  cal: +$('cal').value || 0, mass: +$('mass').value || 0, v0: +$('v0').value || 0,
  K: +$('K').value || 0, drag: +$('drag').value || 0,
  dist: +$('dist').value || 0, nation: $('nation').value, fam: $('fam').value || 'standard'
});

let curReal = null;

function render(){
  const o = read();
  if (!(o.cal > 0 && o.mass > 0 && o.v0 > 0 && o.K > 0 && o.drag > 0)) return;
  const f = FAM[o.fam] || FAM.standard;
  const p0 = pen0(o), px = penAt(o, o.dist);
  const fa = famAp(f, o.cal);
  const ap = apRaw(o, fa), he = heRaw(o, o.nation, f.he), sap = sapRaw(o);

  $('oPen0').innerHTML = p0.toFixed(0) + '<span class="u">mm</span>';
  $('oPenX').innerHTML = px.toFixed(0) + '<span class="u">mm</span>';
  $('oPenXn').textContent = o.dist.toFixed(1) + ' km · 衰减 ' + (px/p0*100).toFixed(0) + '%';

  $('oAp').innerHTML = r50(ap).toLocaleString();
  $('oApn').textContent = ap.toFixed(0) + ' → 取整 ' + r50(ap) +
    (fa !== 1 ? ' · 家族 ×' + fa.toFixed(2) + (f.ap === 'dyn' ? '（随口径）' : '') : '');
  $('oHe').innerHTML = r50(he).toLocaleString();
  $('oHen').textContent = he.toFixed(0) + ' → ' + r50(he) + ' · ' + o.nation +
    ' ×' + (NATION[o.nation]||1).toFixed(3) + (f.he !== 1 ? ' · 家族 ×' + f.he : '') +
    ' · 参考 ' + Math.round(r50(he) * 0.85 / 50) * 50 + '–' + Math.round(r50(he) * 1.15 / 50) * 50;
  $('oSap').innerHTML = r50(sap).toLocaleString();
  $('oSapn').textContent = 'SAP/AP = ' + (sap / apRaw(o, 1)).toFixed(2) +
    (sap / apRaw(o, 1) < 0.99 ? '（SAP 反而更低）' : '');
  $('oTime').innerHTML = timeAt(o, o.dist).toFixed(2) + '<span class="u">s</span>';
  $('oTimeN').textContent = 'c = ' + cCoef(o).toFixed(5) + ' /km';

  const dists = [0, 5, 10, 14, 18, 22, 26, 30];
  document.querySelector('#tbl tbody').innerHTML =
    '<tr><td>穿深 mm</td>' + dists.map(x => '<td>' + penAt(o, x).toFixed(0) + '</td>').join('') + '</tr>' +
    '<tr><td>落弹 s</td>' + dists.map(x => '<td>' + timeAt(o, x).toFixed(2) + '</td>').join('') + '</tr>';

  draw(o);
}

function draw(o){
  const cv = $('chart'), dpr = window.devicePixelRatio || 1;
  const W = cv.clientWidth, H = cv.clientHeight;
  cv.width = W * dpr; cv.height = H * dpr;
  const g = cv.getContext('2d'); g.setTransform(dpr,0,0,dpr,0,0);
  g.clearRect(0,0,W,H);

  const L=56,R=18,T=18,B=34, xmax=30;
  const p0 = pen0(o);
  let ymax = Math.max(p0 * 1.05, 100); ymax = Math.ceil(ymax/100)*100;
  const sx = x => L + (x / xmax) * (W - L - R);
  const sy = y => H - B - (y / ymax) * (H - T - B);

  g.strokeStyle='#1e2c42'; g.lineWidth=1; g.font='11px "Segoe UI",sans-serif'; g.fillStyle='#7d92ab';
  g.textAlign='right';
  for (let i=0;i<=5;i++){
    const y = ymax*i/5, yy = sy(y);
    g.beginPath(); g.moveTo(L, yy); g.lineTo(W-R, yy); g.stroke();
    g.fillText(Math.round(y), L-8, yy+4);
  }
  g.textAlign='center';
  for (let x=0;x<=xmax;x+=5){
    const xx = sx(x);
    g.beginPath(); g.moveTo(xx, T); g.lineTo(xx, H-B); g.stroke();
    g.fillText(x + (x===xmax?' km':''), xx, H-B+18);
  }
  g.textAlign='left';

  g.beginPath();
  for (let x=0;x<=xmax;x+=0.25){
    const xx=sx(x), yy=sy(penAt(o,x));
    x===0 ? g.moveTo(xx,yy) : g.lineTo(xx,yy);
  }
  g.strokeStyle='#4ea8de'; g.lineWidth=2.5; g.stroke();

  g.lineTo(sx(xmax), sy(0)); g.lineTo(sx(0), sy(0)); g.closePath();
  const grad = g.createLinearGradient(0,T,0,H-B);
  grad.addColorStop(0,'rgba(78,168,222,.22)'); grad.addColorStop(1,'rgba(78,168,222,0)');
  g.fillStyle = grad; g.fill();

  if (curReal){
    const xs=[0,10,14,18,22];
    curReal.forEach((v,i)=>{
      g.beginPath(); g.arc(sx(xs[i]), sy(v), 4, 0, Math.PI*2);
      g.fillStyle='#f4a261'; g.fill();
    });
  }

  const x = Math.min(o.dist, xmax);
  g.setLineDash([5,5]); g.strokeStyle='#e05c4b'; g.lineWidth=1.5;
  g.beginPath(); g.moveTo(sx(x), T); g.lineTo(sx(x), H-B); g.stroke(); g.setLineDash([]);
  g.beginPath(); g.arc(sx(x), sy(penAt(o, x)), 5, 0, Math.PI*2);
  g.fillStyle='#e05c4b'; g.fill();
}

function fillTypical(){
  const cal = +$('cal').value || 0;
  const t = typOf(cal);
  $('mass').value = t.mass; $('v0').value = t.v0; $('K').value = t.K; $('drag').value = t.drag;
}

const sel = $('preset');
PRESETS.forEach((p,i)=>{
  const op = document.createElement('option');
  op.value = i;
  op.textContent = p.name + ' · ' + p.cal + 'mm' + (p.est ? '（弹重估算）' : '');
  sel.appendChild(op);
});
sel.addEventListener('change', ()=>{
  const i = sel.value;
  if (i === ''){ curReal = null; render(); return; }
  const p = PRESETS[+i];
  $('cal').value = p.cal; $('mass').value = p.mass; $('v0').value = p.v0;
  $('K').value = p.K; $('drag').value = p.drag; $('nation').value = p.nation;
  $('fam').value = p.fam;
  curReal = p.real || null;
  render();
});

['cal','mass','v0','K','drag','dist','nation','fam'].forEach(id=>{
  ['input','change'].forEach(ev => $(id).addEventListener(ev, ()=>{ curReal = null; render(); }));
});
$('autoBtn').addEventListener('click', ()=>{ fillTypical(); curReal = null; sel.value=''; render(); });
$('calcBtn').addEventListener('click', render);
window.addEventListener('resize', ()=>draw(read()));

// ---------------- 从 solver.html 带参进来 ----------------
(function fromQuery(){
  const q = new URLSearchParams(location.search);
  if (!q.has('mass')) return;
  const set = (id, v) => { if (v !== null && v !== '') $(id).value = v; };
  set('cal', q.get('cal')); set('mass', q.get('mass')); set('v0', q.get('v0'));
  set('K', q.get('K')); set('drag', q.get('drag'));
  set('nation', q.get('nation')); set('fam', q.get('fam'));
  if (q.get('dist')) $('dist').value = q.get('dist');
  sel.value = ''; curReal = null;
})();

render();
</script>
</body>
</html>
"""

def build(TPL_STR, extra_js=""):
    return (TPL_STR.replace("__PRESETS__", json.dumps(presets, ensure_ascii=False))
                    .replace("__TYP__", json.dumps(TYP, ensure_ascii=False))
                    .replace("__NATION__", json.dumps(NATION, ensure_ascii=False)))


NATION = {"美国": 1.000, "日本": 1.156, "英国": 1.121, "泛亚": 1.018, "法国": 1.007,
          "苏联": 1.006, "英联邦": 1.001, "泛美": 0.998, "欧洲": 0.995, "荷兰": 0.995,
          "西班牙": 0.986, "意大利": 0.981, "德国": 0.825}

html = build(TPL)
io.open(os.path.join(SITE, "calc.html"), "w", encoding="utf-8").write(html)
css = html.split("<style>")[1].split("</style>")[0]

SOLVER = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>反推器 · WoWS 火炮计算器</title>
<style>__CSS__</style>
</head>
<body>
<header>
  <h1>反推器 <span>Solver</span></h1>
  <div class="sub">开发日志只给「口径 + 初速 + 标伤」—— 弹重、硬度、风阻都能倒着算</div>
  <div class="sub" style="margin-top:8px"><a href="calc.html" style="color:var(--accent);text-decoration:none">← 回到计算器</a></div>
</header>

<div class="wrap" style="grid-template-columns:1fr 1fr;max-width:980px">
  <div class="card">
    <h2>输入</h2>
    <div class="row">
      <div><label>口径 (mm)</label><input id="rCal" type="number" value="203" step="1"></div>
      <div><label>初速 (m/s)</label><input id="rV0" type="number" value="853" step="1"></div>
    </div>
    <label>AP 标伤</label>
    <input id="rAp" type="number" value="4800" step="50">
    <label>系别</label>
    <select id="rFam">
      <option value="美国|standard">美国</option>
      <option value="日本|standard">日本</option>
      <option value="英国|standard">英国</option>
      <option value="德国|germDyn">德国（AP 随口径）</option>
      <option value="苏联|standard">苏联</option>
      <option value="法国|standard">法国</option>
      <option value="意大利|standard">意大利</option>
      <option value="泛亚|standard">泛亚</option>
      <option value="荷兰|standard">荷兰</option>
      <option value="欧洲|standard">欧洲</option>
      <option value="西班牙|standard">西班牙</option>
      <option value="英联邦|standard">英联邦</option>
      <option value="泛美|standard">泛美（普通）</option>
      <option value="泛美|panamCR" selected>泛美重巡（HE ×0.78）</option>
      <option value="泛美|panamBB">泛美战列（AP ×0.90）</option>
      <option value="德国|germCL">德系轻巡 150（AP ×1.20）</option>
      <option value="德国|germCA">德系重巡 203（AP ×1.15）</option>
      <option value="荷兰|dutch128">荷兰 128（AP ×1.24）</option>
      <option value="其他|old152">一战老巡洋 152（AP ×0.80）</option>
    </select>
    <div class="btns"><button class="primary" id="rBtn">反推弹重</button>
      <button id="rGo">在计算器中打开 →</button></div>
    <div class="hint">
      只吃 <code>口径 + 初速 + AP 标伤 + 系别</code>，不需要硬度 / 风阻 / 穿深：<br>
      <code>m = (D / (AP家族系数 · 46.647 · v^0.3432))^(1/0.4767)</code><br>
      「在计算器中打开」会把反推弹重连同同口径典型硬度/风阻一起带进计算器，直接出穿深曲线。
    </div>
  </div>

  <div>
    <div class="card">
      <h2>结果</h2>
      <div class="res" style="grid-template-columns:1fr 1fr">
        <div class="stat"><div class="k">反推弹重</div><div class="v" id="rMass">—<span class="u">kg</span></div><div class="note" id="rNote">—</div></div>
        <div class="stat"><div class="k">同口径典型弹重</div><div class="v" id="rTyp">—<span class="u">kg</span></div><div class="note" id="rTypN">16585 · d^3.07</div></div>
      </div>
      <div class="res" style="margin-top:12px;grid-template-columns:1fr 1fr">
        <div class="stat he"><div class="k">HE 参考标伤</div><div class="v" id="rHe">—</div><div class="note" id="rHen">按系别系数估算</div></div>
        <div class="stat ap"><div class="k">AP 复核</div><div class="v" id="rAp2">—</div><div class="note" id="rAp2n">代回公式应等于输入</div></div>
      </div>
    </div>

    <div class="card">
      <h2>家族 / 系别系数</h2>
      <table>
        <thead><tr><th>系别 / 家族</th><th>AP</th><th>HE</th></tr></thead>
        <tbody>
          <tr><td>标准</td><td>×1.00</td><td>×1.00</td></tr>
          <tr><td>泛美重巡</td><td>×1.02</td><td><span class="warn">×0.78</span></td></tr>
          <tr><td>泛美战列</td><td><span class="warn">×0.90</span></td><td>×1.00</td></tr>
          <tr><td>德系（随口径）</td><td>150mm ×1.28 → 406mm ×1.02</td><td>×1.00</td></tr>
          <tr><td>德系轻巡 150</td><td>×1.20</td><td>×1.00</td></tr>
          <tr><td>一战老巡洋 152</td><td>×0.80</td><td>×1.00</td></tr>
          <tr><td>国别（HE）</td><td>—</td><td>德 0.825 · 日 1.156 · 英 1.121</td></tr>
        </tbody>
      </table>
      <div class="hint">HE 参考 = 13.605 · cal^1.0049 × 国别 × 家族。用它可以直接对照开发日志给的 HE 数值。</div>
    </div>
  </div>
</div>

<footer>
  反推是把标伤公式 <code>D = 46.647 · m^0.4767 · v^0.3432</code> 对 m 求反解；
  弹重、口径、初速三者构成一个闭式，不需要穿深数据。
</footer>

<script>
const TYP = __TYP__;
const NATION = __NATION__;
const FAM = {standard:{ap:1,he:1}, panamCR:{ap:1.02,he:0.778}, panamBB:{ap:0.90,he:1},
             germCL:{ap:1.20,he:1}, old152:{ap:0.80,he:1}, germCA:{ap:1.15,he:1},
             dutch128:{ap:1.24,he:1}, germDyn:{ap:'dyn',he:1}};
const germAp = cal => 1 + 0.28 * Math.exp(-(cal - 150) / 105);
const famAp = (f, cal) => (f.ap === 'dyn' ? germAp(cal) : f.ap);
const $ = id => document.getElementById(id);
const massTyp = cal => 16584.774 * Math.pow(cal / 1000, 3.07);
const typOf = cal => TYP.find(t => cal <= t.max) || TYP[TYP.length-1];
const r50 = v => Math.round(v / 50) * 50;
const heRaw = (o, nat, f) => 13.6048 * Math.pow(o.cal, 1.0049) * (NATION[nat] || 1) * (f || 1);

function famOf(){
  const v = $('rFam').value.split('|');
  return {nation: v[0], key: v[1], f: FAM[v[1]] || FAM.standard};
}

let last = null;

function reverse(){
  const cal = +$('rCal').value, v0 = +$('rV0').value, D = +$('rAp').value;
  const {nation, key, f} = famOf();
  const t = massTyp(cal);
  $('rTyp').innerHTML = t.toFixed(1) + '<span class="u">kg</span>';
  if (!(cal > 0 && v0 > 0 && D > 0)){
    $('rMass').innerHTML = '—'; $('rNote').textContent = '填口径 / 初速 / 标伤';
    last = null; return;
  }
  const fa = famAp(f, cal);
  const m = Math.pow(D / (fa * 46.6468 * Math.pow(v0, 0.3432)), 1 / 0.4767);
  const ratio = m / t;
  const tag = ratio > 1.3 ? '超重弹 +' + ((ratio-1)*100).toFixed(0) + '%'
            : ratio < 0.72 ? '轻弹 ' + ((ratio-1)*100).toFixed(0) + '%'
            : '正常范围';
  $('rMass').innerHTML = m.toFixed(1) + '<span class="u">kg</span>';
  $('rNote').textContent = '×' + ratio.toFixed(2) + ' · ' + tag +
    (fa !== 1 ? ' · AP×' + fa.toFixed(2) : '');
  $('rTypN').textContent = '×' + ratio.toFixed(2) + ' · 16585·d^3.07';

  const he = heRaw({cal}, nation, f.he);
  $('rHe').innerHTML = r50(he).toLocaleString();
  $('rHen').textContent = nation + ' ×' + (NATION[nation]||1).toFixed(3) +
    (f.he !== 1 ? ' · 家族 ×' + f.he : '');
  const apc = 46.6468 * Math.pow(m, 0.4767) * Math.pow(v0, 0.3432) * fa;
  $('rAp2').innerHTML = r50(apc).toLocaleString();
  $('rAp2n').textContent = '输入 ' + D.toLocaleString() + ' → 取整 ' + r50(apc).toLocaleString();

  const ty = typOf(cal);
  last = {cal, v0, m, K: ty.K, drag: ty.drag, nation, key};
}

$('rBtn').addEventListener('click', reverse);
$('rGo').addEventListener('click', ()=>{
  reverse();
  if (!last) return;
  const q = new URLSearchParams({
    cal: last.cal, mass: last.m.toFixed(1), v0: last.v0,
    K: last.K, drag: last.drag, nation: last.nation, fam: last.key, dist: 15
  });
  location.href = 'calc.html?' + q.toString();
});
['rCal','rV0','rAp'].forEach(id => $(id).addEventListener('input', reverse));
$('rFam').addEventListener('change', reverse);
reverse();
</script>
</body>
</html>
"""

solver = (SOLVER.replace("__CSS__", css)
                .replace("__TYP__", json.dumps(TYP, ensure_ascii=False))
                .replace("__NATION__", json.dumps(NATION, ensure_ascii=False)))
io.open(os.path.join(SITE, "solver.html"), "w", encoding="utf-8").write(solver)
print("wrote index.html %d chars, solver.html %d chars, %d presets" % (len(html), len(solver), len(presets)))

LANDING = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>WoWS 火炮数据实验室</title>
<meta name="description" content="从 638 门炮的实测数据反推战舰世界的穿深与标伤公式">
<style>__CSS__
.hero{text-align:center;padding:64px 20px 8px}
.hero h1{font-size:clamp(30px,5vw,52px);margin:0;letter-spacing:.04em}
.hero h1 em{font-style:normal;color:var(--accent)}
.hero p{color:var(--dim);margin:16px auto 0;max-width:640px;font-size:15px;line-height:1.9}
.stats{display:flex;justify-content:center;gap:44px;flex-wrap:wrap;margin:36px 0 8px}
.stats div{text-align:center}
.stats b{display:block;font-size:26px;color:var(--txt);font-variant-numeric:tabular-nums}
.stats span{font-size:12px;color:var(--dim);letter-spacing:.12em}
.nav{max-width:980px;margin:26px auto 0;padding:0 20px;display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:18px}

a.big{display:block;text-decoration:none;color:inherit;background:linear-gradient(180deg,rgba(34,52,78,.75),rgba(16,26,42,.95));
  border:1px solid var(--line);border-radius:16px;padding:26px 24px;transition:.18s;position:relative;overflow:hidden}
a.big:hover{border-color:#3c86bd;transform:translateY(-3px);box-shadow:0 18px 40px rgba(0,0,0,.4)}
a.big .tag{font-size:11px;letter-spacing:.18em;color:var(--accent)}
a.big h3{margin:8px 0 8px;font-size:22px}
a.big p{margin:0;color:var(--dim);font-size:13.5px;line-height:1.8}
a.big .go{position:absolute;right:20px;bottom:16px;color:var(--accent);font-size:13px}
.sec{max-width:980px;margin:56px auto 0;padding:0 20px}
.sec h2{font-size:13px;letter-spacing:.18em;color:var(--dim);font-weight:600;margin:0 0 16px}
.facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px}
.fact{background:#0c1724;border:1px solid var(--line);border-radius:12px;padding:16px 18px;font-size:13.5px;line-height:1.85}
.fact b{color:var(--accent2);display:block;margin-bottom:6px;font-size:13px}
.gal{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:14px}
.gal a{display:block;border:1px solid var(--line);border-radius:12px;overflow:hidden;background:#0c1724;text-decoration:none}
.gal img{width:100%;height:200px;object-fit:contain;display:block;background:#0b1622;padding:8px}
.gal span{display:block;padding:9px 12px;font-size:12.5px;color:var(--dim)}
.gal a:hover span{color:var(--accent)}
.links{display:flex;gap:22px;flex-wrap:wrap;margin:14px 0 0}
.links a{color:var(--accent);text-decoration:none;font-size:13.5px}
.links a:hover{text-decoration:underline}
</style>
</head>
<body>
<div class="hero">
  <h1>WoWS <em>火炮数据实验室</em></h1>
  <p>638 门炮、631 艘船的实测数据，纯拟合反推战舰世界的穿深与三弹种标伤。
     没有扒代码、没有解包，只有一个式子对一对数据。</p>
  <div class="stats">
    <div><b>638</b><span>门 AP 炮</span></div>
    <div><b>697</b><span>艘船</span></div>
    <div><b>1.90%</b><span>穿深 MAPE</span></div>
    <div><b>0.40%</b><span>AP 标伤中位误差</span></div>
  </div>
</div>

<div class="nav">
  <a class="big" href="calc.html">
    <div class="tag">CALCULATOR</div>
    <h3>火炮计算器</h3>
    <p>输入口径 / 弹重 / 初速 / 硬度 / 风阻，得到 0–30km 的穿深曲线、落弹时间，以及 AP / HE / SAP 三种标伤。</p>
    <span class="go">打开 →</span>
  </a>
  <a class="big" href="solver.html">
    <div class="tag">SOLVER</div>
    <h3>反推器</h3>
    <p>开发日志只给「口径 + 初速 + 标伤」时，用它倒算弹重，再一键带进计算器出曲线。</p>
    <span class="go">打开 →</span>
  </a>
  <a class="big" href="real.html">
    <div class="tag">REAL BALLISTICS</div>
    <h3>现实射表</h3>
    <p>同一套式子去拟合真实坦克炮射表：D-25T 的 BR-471 系列、88mm PzGr 39/43，五发弹全部 &lt;0.8%。</p>
    <span class="go">打开 →</span>
  </a>
</div>

<div class="sec">
  <h2>四条结论</h2>
  <div class="facts">
    <div class="fact"><b>AP 跟的不是口径</b>
      口径、弹重、初速一起回归，口径项系数是 −0.02 ≈ 0：AP 标伤 <code>46.647·m^0.4767·v^0.3432</code>，因为 <code>m ∝ d^3.07</code>，口径早就藏在弹重里。</div>
    <div class="fact"><b>HE 是手填的</b>
      加弹重、初速毫无改善，HE 是装药逻辑：<code>13.605·cal^1.0049 × 国别</code>（德国 0.825、日本 1.156）。</div>
    <div class="fact"><b>SAP 不是 AP 的倍数</b>
      同舰 SAP/AP 在 305mm 只有 0.97、381mm 恰好 1.00、152mm 能到 1.28 —— 它自己一套口径律 <code>2.676·cal^1.4211</code>。</div>
    <div class="fact"><b>德系 AP 随口径衰减</b>
      <code>×[1+0.28·e^(−(cal−150)/105)]</code>：150mm +28%，406mm 以上只剩 +1~2%。战列的高 AP 其实来自弹重本身。</div>
  </div>
</div>

<div class="sec">
  <h2>图表</h2>
  <div class="gal">
    <a href="docs/figs/fig1_pen_vs_distance.png"><img src="docs/figs/fig1_pen_vs_distance.png" alt=""><span>穿深随距离衰减：实测点 vs 公式曲线</span></a>
    <a href="docs/figs/fig2_pen_parity.png"><img src="docs/figs/fig2_pen_parity.png" alt=""><span>穿深预测 vs 实测（638 门 × 5 个距离，MAPE 1.62%）</span></a>
    <a href="docs/figs/fig4_c_collapse.png"><img src="docs/figs/fig4_c_collapse.png" alt=""><span>衰减系数 c 的物理坍缩：c ∝ (风阻·d²/m)^1.25</span></a>
    <a href="docs/figs/fig5_ap_vs_mass.png"><img src="docs/figs/fig5_ap_vs_mass.png" alt=""><span>AP 标伤 vs 弹重：弹重才是驱动量</span></a>
    <a href="docs/figs/fig3_damage_caliber.png"><img src="docs/figs/fig3_damage_caliber.png" alt=""><span>三种炮弹标伤 vs 口径</span></a>
    <a href="docs/figs/fig6_weird_shells.png"><img src="docs/figs/fig6_weird_shells.png" alt=""><span>口径式 vs 弹重式：同一批「怪弹」的误差</span></a>
    <a href="docs/figs/fig7_panamax.png"><img src="docs/figs/fig7_panamax.png" alt=""><span>泛美战列 AP：四舰 −10%，两舰不受影响</span></a>
    <a href="docs/figs/fig8_german_ap.png"><img src="docs/figs/fig8_german_ap.png" alt=""><span>德系 AP 加成随口径衰减</span></a>
    <a href="docs/figs/fig9_real_tables.png"><img src="docs/figs/fig9_real_tables.png" alt=""><span>同一套式子拟合现实坦克炮射表（5 发弹 &lt;0.8%）</span></a>
  </div>
</div>

<div class="sec">
  <h2>更多</h2>
  <div class="links">
    <a href="https://github.com/yes-a-hit/World-of-warship-penetration-calculator/blob/main/docs/report.md">完整分析报告（Markdown）</a>
    <a href="https://github.com/yes-a-hit/World-of-warship-penetration-calculator/blob/main/docs/formula.py">Python 实现 formula.py</a>
    <a href="https://github.com/yes-a-hit/World-of-warship-penetration-calculator">GitHub 仓库</a>
  </div>
</div>

<footer style="margin-top:56px">
  非官方项目，与 Wargaming 无关。数据来自公开的炮弹/舰船表，拟合方法为对数空间 Huber 稳健回归 + 逐炮网格拟合。
  标伤一律取整到 50，这也是残差的主要来源。
</footer>
</body>
</html>
"""

landing = (LANDING.replace("__CSS__", css))
io.open(os.path.join(SITE, "index.html"), "w", encoding="utf-8").write(landing)
print("wrote landing index.html %d chars" % len(landing))

REAL_TPL = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>现实射表 · WoWS 火炮计算器</title>
<style>__CSS__
.pick{display:flex;gap:10px;flex-wrap:wrap;margin-top:6px}
.pick button{flex:0 0 auto;padding:8px 14px;font-size:13.5px}
.pick button.on{background:linear-gradient(180deg,#2f6f9e,#1f4d70);border-color:#3c86bd;color:#fff}
.rows{display:grid;grid-template-columns:1fr 1fr;gap:8px 10px;margin-top:10px}
.rows input{width:100%}
.rowhead{display:grid;grid-template-columns:1fr 1fr;gap:10px;font-size:11.5px;color:var(--dim);margin-top:12px}
.act{display:flex;gap:10px;margin-top:12px}
.act button{flex:1}
</style>
</head>
<body>
<header>
  <h1>同一套式子，去拟合 <span>真实射表</span></h1>
  <div class="sub">122mm Д-25Т 的苏联射表（着角 90°，100 m – 3000 m），每发弹只调 K 与风阻</div>
  <div class="sub" style="margin-top:8px">
    <a href="index.html" style="color:var(--dim);text-decoration:none">← 首页</a>　·　
    <a href="calc.html" style="color:var(--dim);text-decoration:none">计算器</a>　·　
    <a href="solver.html" style="color:var(--accent);text-decoration:none">反推器</a>
  </div>
</header>

<div class="wrap" style="grid-template-columns:360px 1fr;max-width:1200px">
  <div>
    <div class="card">
      <h2>选一发弹</h2>
      <div class="pick" id="pick"></div>
      <div class="res" style="margin-top:16px;grid-template-columns:1fr 1fr">
        <div class="stat"><div class="k">硬度 K</div><div class="v" id="oK">—</div><div class="note">拟合值</div></div>
        <div class="stat"><div class="k">风阻</div><div class="v" id="oDrag">—</div><div class="note">拟合值</div></div>
      </div>
      <div class="res" style="margin-top:12px;grid-template-columns:1fr 1fr">
        <div class="stat pen"><div class="k">MAPE</div><div class="v" id="oMape">—</div><div class="note">全距离平均</div></div>
        <div class="stat"><div class="k">最大单点</div><div class="v" id="oMax">—</div><div class="note">最差那一个</div></div>
      </div>
      <div class="hint" id="oInfo"></div>
    </div>

    <div class="card" style="border-color:#3c6f9b">
      <h2>反推：输入实测穿深</h2>
      <div class="hint" style="margin:0 0 10px;font-size:12.5px">
        给「口径 / 弹重 / 初速」和若干「距离–垂直穿深」，反解 K 与风阻。留空的点会被跳过。<br>
        <span style="color:#f0a860">⚠ 目前只对<b>坦克炮</b>（平射、3 km 内）验证过。
        舰炮的大口径、远距离落角、以及曲线弹道，这套两参数拟合不适用。</span>
      </div>
      <div class="rows">
        <div><div class="k" style="font-size:11.5px;color:var(--dim);margin-bottom:4px">口径 (mm)</div><input id="fCal" value="122"></div>
        <div><div class="k" style="font-size:11.5px;color:var(--dim);margin-bottom:4px">弹重 (kg)</div><input id="fMass" value="25"></div>
        <div><div class="k" style="font-size:11.5px;color:var(--dim);margin-bottom:4px">初速 (m/s)</div><input id="fV0" value="781"></div>
        <div></div>
      </div>
      <div class="rowhead"><span>距离 (m)</span><span>垂直穿深 (mm)</span></div>
      <div class="rows" id="pts"></div>
      <div class="act">
        <button class="primary" id="fitBtn">反推 K 与风阻</button>
        <button id="clrBtn">回到预设</button>
      </div>
      <div class="hint" id="fitOut" style="margin-top:12px">还没有数据。</div>
    </div>
  </div>

  <div>
    <div class="card">
      <h2>穿深 — 距离</h2>
      <canvas id="chart"></canvas>
      <div class="legend">
        <span><i style="background:#4ea8de"></i>模型曲线</span>
        <span><i style="background:#f4a261"></i>实测点</span>
      </div>
    </div>

    <div class="card">
      <h2>逐点对照</h2>
      <table id="tbl">
        <thead></thead>
        <tbody></tbody>
      </table>
      <div class="hint" style="margin-top:10px">误差 = 模型 / 实测 − 1。3 km 那一点是外推，误差会明显变大。</div>
    </div>

    <div class="card">
      <h2>K 是什么</h2>
      <div class="hint" style="font-size:12.5px">
        K 不是「炮弹硬度」，是<b>综合修正值</b>：弹体钢材硬度、热处理、装药量（弹体被掏空多少）、
        弹头构型（尖头 / 钝头）、有没有被帽，全都压在这一个数里。<br><br>
        所以同一门口径相同的炮，不同的弹会拿到完全不同的 K：
        BR-471B（钝头被帽，战时软钢）1954、BR-471（尖头无被帽）2016、
        BR-471D（战后带帽，工艺改善）2368。<br><br>
        换句话说：<b>K 高 = 这发弹更「耐磨」</b>，同样的口径与速度能多啃几毫米钢板，
        跟它是不是「硬」只是间接相关。
      </div>
    </div>

    <div class="card">
      <h2>为什么能对上</h2>
      <div class="hint" style="font-size:12.5px">
        从 638 门舰炮反推出来的式子：<br>
        <code>pen₀ = 1e-7·m^0.69·v^1.38/d^1.07·K</code><br>
        而 1870 年代德马尔（de Marre）的经验式是<br>
        <code>b ∝ m^0.5·v^1.4/d^1.1</code><br>
        指数几乎是同一组：v 1.38 vs 1.4、d −1.07 vs −1.1，只有弹重项更陡。
        这套「游戏公式」本来就是德马尔式的现代复刻。
      </div>
    </div>

    <div class="card">
      <h2>数据从哪来</h2>
      <div class="hint" style="font-size:12.5px">
        122mm Д-25Т 的 «Таблица бронепробиваемости»，着角 90°（垂直靶），
        100 / 300 / 500 / 1000 / 1500 / 2000 / 3000 m。<br>
        引自 ru.wikipedia「ИС-3」的「Боеприпасы пушки Д-25Т」章节（原表即苏联射击表）。<br><br>
        <b style="color:var(--accent2)">注意</b>：这是「半无限均质靶、90° 着角」的判据。打 80mm 的
        豹式首上（55°）时，122mm 对 80mm 属于 d/t ≈ 1.5 的过度匹配，有效厚度会从 140mm 掉到 120mm 上下 ——
        所以表上「145mm @ 1000m」并不意味着打不穿 140mm 的倾斜装甲。
      </div>
    </div>
  </div>
</div>

<footer>
  口径、弹重、初速取历史值（122mm、25.0 kg、781 m/s）；K 与风阻由射表反解，不做人工微调。
  三发弹的 K 落在 1954–2368，和 WoWS 数据（1350–3400）同一量级；风阻 0.27–0.48，也对得上舰炮的 0.20–0.58。<br>
  <b>适用范围：只限坦克炮</b>（直射、平弹道、3 km 内）。舰炮的远距离落角与曲线弹道不在这个模型的验证范围内。
</footer>

<script>
const SHELLS = __SHELLS__;
const $ = id => document.getElementById(id);
let cur = 0, custom = null;
const active = () => custom || SHELLS[cur];

const pen0f = (cal, m, v, K) => 1e-7 * Math.pow(m, 0.69) * Math.pow(v, 1.38) / Math.pow(cal/1000, 1.07) * K;
const cOf = s => 6582 * Math.pow(s.drag * Math.pow(s.cal/1000, 2) / s.mass, 1.25);
const penAt = (s, x) => pen0f(s.cal, s.mass, s.v0, s.K) / Math.pow(1 + cOf(s) * x, 1.38);

/* ---------- 拟合 ---------- */
function mapeAt(cal, m, v, K, drag, pts){
  const c = 6582 * Math.pow(drag * Math.pow(cal/1000, 2) / m, 1.25);
  const p0 = pen0f(cal, m, v, K);
  let e = 0;
  for (const q of pts) e += Math.abs(p0 / Math.pow(1 + c * q.x, 1.38) / q.pen - 1);
  return e / pts.length;
}

function fit(cal, m, v, pts){
  if (pts.length === 1){
    // 只有一个点：风阻定死，只解 K
    const drag = 0.30, q = pts[0];
    let lo = 1e-3, hi = 1e4;
    for (let i = 0; i < 200; i++){
      const mid = Math.sqrt(lo * hi);
      const p = pen0f(cal, m, v, mid) / Math.pow(1 + 6582 * Math.pow(drag * Math.pow(cal/1000,2)/m, 1.25) * q.x, 1.38);
      if (p < q.pen) lo = mid; else hi = mid;
    }
    return { K: Math.sqrt(lo*hi), drag: drag, mape: mapeAt(cal, m, v, Math.sqrt(lo*hi), drag, pts) * 100 };
  }
  let best = null;
  for (let K = 600; K <= 4000; K += 6){
    for (let d = 0.05; d <= 0.70001; d += 0.004){
      const e = mapeAt(cal, m, v, K, d, pts);
      if (!best || e < best.e) best = { e, K, d };
    }
  }
  let b2 = best;
  for (let K = Math.max(100, best.K - 6); K <= best.K + 6; K += 1){
    for (let d = Math.max(0.02, best.d - 0.004); d <= best.d + 0.0041; d += 0.0005){
      const e = mapeAt(cal, m, v, K, d, pts);
      if (e < b2.e) b2 = { e, K, d };
    }
  }
  return { K: b2.K, drag: b2.d, mape: b2.e * 100 };
}

/* ---------- 输入行 ---------- */
const DEFAULTS = [[500, 155], [1000, 145], [1500, 135], [2000, 125], [3000, 105]];

function buildRows(){
  const box = $('pts');
  box.innerHTML = '';
  DEFAULTS.forEach(([x, p], i) => {
    const di = document.createElement('input'); di.value = x; di.id = 'd' + i; di.style.width = '100%';
    const pi = document.createElement('input'); pi.value = p; pi.id = 'p' + i; pi.style.width = '100%';
    box.appendChild(di); box.appendChild(pi);
  });
}

function readPts(){
  const pts = [];
  DEFAULTS.forEach((_, i) => {
    const x = parseFloat($('d' + i).value), p = parseFloat($('p' + i).value);
    if (isFinite(x) && isFinite(p) && x > 0 && p > 0) pts.push({ x: x / 1000, pen: p });
  });
  return pts;
}

function doFit(){
  const cal = parseFloat($('fCal').value), m = parseFloat($('fMass').value), v = parseFloat($('fV0').value);
  const pts = readPts();
  if (!(cal > 0 && m > 0 && v > 0)){ $('fitOut').innerHTML = '口径 / 弹重 / 初速 要填正数。'; return; }
  if (!pts.length){ $('fitOut').innerHTML = '至少要填一个「距离 + 穿深」。'; return; }

  const r = fit(cal, m, v, pts);
  const s = { name: '你的弹', kind: cal + ' mm · ' + m + ' kg · ' + v + ' m/s', cal, mass: m, v0: v,
              K: Math.round(r.K), drag: Math.round(r.drag * 1000) / 1000,
              xs: pts.map(q => q.x), table: pts.map(q => q.pen) };
  const p0 = pen0f(cal, m, v, s.K);
  s.pen0 = Math.round(p0 * 10) / 10;
  s.mape = Math.round(r.mape * 100) / 100;
  s.maxerr = Math.round(Math.max(...pts.map(q => Math.abs(p0 / Math.pow(1 + cOf(s) * q.x, 1.38) / q.pen - 1))) * 1000) / 10;

  custom = s;
  render();

  const n = pts.length;
  let tip;
  if (n === 1) tip = '只有 1 个点：K 与风阻无法分离，风阻按 0.30 固定，K 只是等效值。';
  else if (n === 2) tip = '2 个点刚好够定两个参数，但任何一个点测偏都会把 K 和风阻带歪。';
  else if (n <= 4) tip = n + ' 个点：参数已经稳了，继续加点主要在压误差。';
  else tip = n + ' 个点：拟合很稳，剩下的误差基本是射表本身的口径差。';
  $('fitOut').innerHTML =
    'K = <b style="color:var(--accent2)">' + s.K + '</b>　风阻 = <b style="color:var(--accent2)">' + s.drag.toFixed(3) + '</b>'
    + '　出膛 ' + s.pen0 + ' mm<br>MAPE ' + s.mape.toFixed(2) + '%　最大单点 ' + s.maxerr.toFixed(1) + '%（' + n + ' 个点）<br>'
    + '<span style="color:var(--dim)">' + tip + '</span>';
}

/* ---------- 渲染 ---------- */
function pick(){
  const box = $('pick');
  box.innerHTML = '';
  SHELLS.forEach((s, i) => {
    const b = document.createElement('button');
    b.textContent = s.name;
    b.className = (!custom && i === cur) ? 'on' : '';
    b.onclick = () => { custom = null; cur = i; render(); };
    box.appendChild(b);
  });
}

function render(){
  const s = active();
  $('oK').textContent = s.K;
  $('oDrag').textContent = s.drag.toFixed(3);
  $('oMape').innerHTML = s.mape.toFixed(2) + '<span class="u">%</span>';
  $('oMax').innerHTML = s.maxerr.toFixed(1) + '<span class="u">%</span>';
  $('oInfo').innerHTML = (s.kind || '') + '<br>' + s.cal + ' mm · ' + s.mass + ' kg · ' + s.v0
    + ' m/s · 出膛 ' + s.pen0 + ' mm';

  const er = s.xs.map((x, i) => (penAt(s, x) / s.table[i] - 1) * 100);
  $('tbl').querySelector('thead').innerHTML =
    '<tr><th>距离 (m)</th>' + s.xs.map(x => '<th>' + Math.round(x*1000) + '</th>').join('') + '</tr>';
  $('tbl').querySelector('tbody').innerHTML =
    '<tr><td>实测 mm</td>' + s.table.map(v => '<td>' + v + '</td>').join('') + '</tr>' +
    '<tr><td>模型 mm</td>' + er.map((e, i) => '<td>' + (s.table[i] * (1 + e/100)).toFixed(0) + '</td>').join('') + '</tr>' +
    '<tr><td>误差</td>' + er.map(e => '<td>' + (e >= 0 ? '+' : '') + e.toFixed(1) + '%</td>').join('') + '</tr>';

  pick();
  draw(s);
}

function draw(s){
  const cv = $('chart'), dpr = window.devicePixelRatio || 1;
  const W = cv.clientWidth, H = cv.clientHeight;
  cv.width = W * dpr; cv.height = H * dpr;
  const g = cv.getContext('2d'); g.setTransform(dpr,0,0,dpr,0,0);
  g.clearRect(0,0,W,H);

  const xEnd = Math.max(3, ...s.xs.map(x => x * 1.05));
  const L=56,R=20,T=18,B=36;
  const p0 = pen0f(s.cal, s.mass, s.v0, s.K);
  const raw = p0 * 1.1 / 5;
  const mag = Math.pow(10, Math.floor(Math.log10(raw)));
  const step = [1,2,2.5,5,10].map(k => k*mag).find(k => k >= raw) || 50;
  const ymax = Math.ceil(p0 * 1.1 / step) * step;
  const sx = x => L + x / (xEnd * 1.02) * (W - L - R);
  const sy = y => H - B - y / ymax * (H - T - B);

  g.strokeStyle='#1e2c42'; g.lineWidth=1; g.font='11px "Segoe UI",sans-serif'; g.fillStyle='#7d92ab';
  g.textAlign='right';
  for (let y=0; y<=ymax+1e-9; y+=step){
    const yy = sy(y);
    g.beginPath(); g.moveTo(L,yy); g.lineTo(W-R,yy); g.stroke();
    g.fillText(Math.round(y), L-8, yy+4);
  }
  g.textAlign='center';
  for (let x=0; x<=xEnd; x+=0.5){
    const xx = sx(x);
    g.beginPath(); g.moveTo(xx,T); g.lineTo(xx,H-B); g.stroke();
    g.fillText(x === xEnd ? xEnd.toFixed(1) + ' km' : x, xx, H-B+18);
  }
  g.textAlign='left';

  g.beginPath();
  for (let x=0;x<=xEnd;x+=0.01){
    const xx=sx(x), yy=sy(penAt(s,x));
    x===0 ? g.moveTo(xx,yy) : g.lineTo(xx,yy);
  }
  g.strokeStyle='#4ea8de'; g.lineWidth=2.5; g.stroke();

  s.xs.forEach((x,i)=>{
    const cx=sx(x), cy=sy(s.table[i]);
    g.beginPath(); g.arc(cx,cy,5,0,Math.PI*2);
    g.fillStyle='#f4a261'; g.fill();
    g.strokeStyle='#fff'; g.lineWidth=1.5; g.stroke();
  });
}

buildRows();
$('fitBtn').onclick = doFit;
$('clrBtn').onclick = () => { custom = null; $('fitOut').textContent = '已回到预设。'; render(); };
render();
window.addEventListener('resize', () => draw(active()));
</script>
</body>
</html>
"""

real_html = (REAL_TPL.replace("__CSS__", css)
                     .replace("__SHELLS__", json.dumps(
                         json.load(io.open(r"E:\NA\out_wows\real_shells.json", encoding="utf-8")),
                         ensure_ascii=False)))
io.open(os.path.join(SITE, "real.html"), "w", encoding="utf-8").write(real_html)
print("wrote real.html %d chars" % len(real_html))
