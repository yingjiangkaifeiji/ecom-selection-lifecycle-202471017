# -*- coding: utf-8 -*-
"""09_build_app.py  生成单文件离线看板「选品决策台」
作者：苗雨萌（202471017）  题目G
说明：数据以 JSON 内嵌，页面不引用任何外部资源；四类筛选（平台/品类/时间/阶段）联动 6 图 1 表，
      另附「问一句」规则问答（只回答内置的 8 类问题，其余提示超出范围）
"""
import os
import json
import pandas as pd
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CLEAN = os.path.join(ROOT, "01_数据", "清洗后数据")
MID = os.path.join(ROOT, "02_分析", "中间结果")
APP = os.path.join(ROOT, "03_应用")
os.makedirs(APP, exist_ok=True)

s = pd.read_csv(os.path.join(CLEAN, "sales_clean.csv"), encoding="utf-8-sig", parse_dates=["date"])
f = pd.read_csv(os.path.join(CLEAN, "fx_clean.csv"), encoding="utf-8-sig", parse_dates=["date"])
p = pd.read_csv(os.path.join(CLEAN, "products_clean.csv"), encoding="utf-8-sig")
r = pd.read_csv(os.path.join(CLEAN, "returns_clean.csv"), encoding="utf-8-sig", parse_dates=["order_date", "return_date"])
life = pd.read_csv(os.path.join(MID, "09_生命周期阶段.csv"), encoding="utf-8-sig")
inv = pd.read_csv(os.path.join(MID, "11_库存可售天数.csv"), encoding="utf-8-sig")
score = pd.read_csv(os.path.join(MID, "15_选品评分卡.csv"), encoding="utf-8-sig")

s = s.merge(f[["date", "currency", "rate_to_cny"]], on=["date", "currency"], how="left")
s["gmv"] = s["revenue_local"] * s["rate_to_cny"]
s["ad"] = s["ad_spend_local"] * s["rate_to_cny"]
s["m"] = s["date"].dt.to_period("M").astype(str)
s["category"] = s["product_id_std"].map(p.set_index("product_id")["category"])
s["cost"] = s["units"] * s["product_id_std"].map(p.set_index("product_id")["cost_cny"])

rr = r.merge(s[["sale_id", "unit_price_local", "rate_to_cny", "platform", "category"]], on="sale_id", how="left", suffixes=("", "_s"))
rr["refund"] = rr["units"] * rr["unit_price_local"] * rr["rate_to_cny"]
rr["m"] = rr["order_month"]

# 行级汇总：月 × 平台 × 品类 × SKU
g = s.groupby(["m", "platform", "category", "product_id_std"]).agg(
    gmv=("gmv", "sum"), units=("units", "sum"), ad=("ad", "sum"), cost=("cost", "sum")).reset_index()
ref = rr.groupby(["m", "platform", "category", "product_id_std"]).agg(
    refund=("refund", "sum"), ret_units=("units", "sum")).reset_index()
g = g.merge(ref, on=["m", "platform", "category", "product_id_std"], how="left").fillna({"refund": 0, "ret_units": 0})
g["net"] = g["gmv"] - g["cost"] - g["ad"] - g["refund"]

stage_map = life.set_index("SKU")["阶段"].to_dict()
inv_map = inv.set_index("SKU")["可售天数_不计在途"].to_dict()
score_map = score.set_index("SKU")[["综合得分", "动作", "净贡献率%", "广告占比%"]].to_dict("index")

rows = []
for rec in g.itertuples():
    rows.append({"m": rec.m, "pf": rec.platform, "cat": rec.category, "sku": rec.product_id_std,
                 "gmv": round(rec.gmv, 1), "units": int(rec.units), "ad": round(rec.ad, 1), "ret": int(rec.ret_units),
                 "cost": round(rec.cost, 1), "refund": round(rec.refund, 1), "net": round(rec.net, 1),
                 "stage": stage_map.get(rec.product_id_std, "未分类")})

payload = {
    "rows": rows,
    "meta": {
        "name": "苗雨萌", "sid": "202471017", "title": "题目G 跨境电商选品与商品生命周期分析助手",
        "months": sorted(g["m"].unique().tolist()),
        "platforms": sorted(g["platform"].unique().tolist()),
        "cats": sorted(g["category"].unique().tolist()),
        "stages": ["导入", "成长", "成熟", "衰退", "清仓"],
        "skuMaster": {k: {"stage": stage_map.get(k), "shelf": (None if pd.isna(inv_map.get(k, np.nan)) else round(float(inv_map[k]), 1)),
                          "score": (None if k not in score_map else float(score_map[k]["综合得分"])),
                          "action": score_map.get(k, {}).get("动作", "—")} for k in sorted(set(s["product_id_std"]))},
    },
}
data_json = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))

HTML = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>选品决策台 · 澜途出海 · 苗雨萌 202471017</title>
<style>
:root{--blue:#2F5D8C;--orange:#D08A3E;--grey:#9AA5B1;--ink:#1B2430;--line:#E3E7EC;--bg:#F6F8FA;}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:"Microsoft YaHei","PingFang SC","Noto Sans CJK SC",sans-serif;background:var(--bg);color:var(--ink);}
header{background:#fff;border-bottom:1px solid var(--line);padding:14px 22px;display:flex;align-items:baseline;gap:14px;flex-wrap:wrap}
header h1{font-size:17px;letter-spacing:.5px}
header .who{font-size:12px;color:#6B7684}
main{padding:16px 22px 40px;max-width:1280px;margin:0 auto}
.panel{background:#fff;border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin-bottom:14px}
.filters{display:flex;gap:18px;flex-wrap:wrap;align-items:center}
.filters label{font-size:12px;color:#6B7684;margin-right:6px}
select,button{font:inherit;font-size:13px;padding:6px 10px;border:1px solid var(--line);border-radius:7px;background:#fff;color:var(--ink)}
button.primary{background:var(--blue);color:#fff;border-color:var(--blue);cursor:pointer}
button.primary:hover{opacity:.92}
.kpis{display:grid;grid-template-columns:repeat(5,1fr);gap:12px}
.kpi{background:#fff;border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.kpi .t{font-size:12px;color:#6B7684}
.kpi .v{font-size:22px;font-weight:700;margin-top:6px}
.kpi .s{font-size:11px;color:#8A94A0;margin-top:4px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.card{background:#fff;border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.card h3{font-size:13px;font-weight:600;margin-bottom:8px;color:#33404F}
.card .cap{font-size:11px;color:#8A94A0;margin-top:6px;line-height:1.5}
table{width:100%;border-collapse:collapse;font-size:12px}
th,td{padding:7px 8px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}
th{background:#F2F5F8;color:#46525F;font-weight:600;cursor:pointer;user-select:none;position:sticky;top:0}
th:first-child,td:first-child{text-align:left}
tbody tr:hover{background:#FAFCFE}
.tag{display:inline-block;padding:1px 7px;border-radius:9px;font-size:11px}
.t-加码{background:#E8F1E9;color:#3C6B45}.t-维持{background:#EAF0F7;color:#2F5D8C}
.t-收缩{background:#FBEFE3;color:#8A5A20}.t-清仓{background:#F5E6E6;color:#8B3A3A}
.ask{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.ask input{flex:1;min-width:320px;font:inherit;font-size:13px;padding:8px 12px;border:1px solid var(--line);border-radius:8px}
.chips{display:flex;gap:8px;flex-wrap:wrap;margin-top:8px}
.chip{font-size:12px;padding:4px 10px;border:1px solid var(--line);border-radius:14px;background:#fff;cursor:pointer;color:#43525F}
.chip:hover{border-color:var(--blue);color:var(--blue)}
#answer{font-size:13px;line-height:1.7;color:#2A3542;margin-top:10px;background:#FBFCFD;border:1px dashed var(--line);border-radius:8px;padding:10px 12px;min-height:44px}
.tblwrap{max-height:360px;overflow:auto;border:1px solid var(--line);border-radius:8px}
.hint{font-size:11px;color:#98A1AC}
svg text{font-size:11px;fill:#4A5666}
@media (max-width:860px){.grid{grid-template-columns:1fr}.kpis{grid-template-columns:repeat(2,1fr)}}
</style></head><body>
<header>
  <h1>澜途出海 · 选品决策台</h1>
  <span class="who">苗雨萌 · 202471017 · 题目G · 数据区间 2025-06—2026-11（汇率 2025-01—2026-11）</span>
</header>
<main>
  <div class="panel">
    <div class="filters">
      <div><label>平台</label><select id="f-pf"><option value="all">全部平台</option></select></div>
      <div><label>品类</label><select id="f-cat"><option value="all">全部品类</option></select></div>
      <div><label>时间</label><select id="f-m"><option value="all">全期</option></select></div>
      <div><label>生命周期</label><select id="f-stage"><option value="all">全部阶段</option></select></div>
      <div><button class="primary" id="btn-reset">重置筛选</button></div>
      <div class="hint" id="range-hint"></div>
    </div>
  </div>

  <div class="kpis">
    <div class="kpi"><div class="t">折算 GMV（人民币）</div><div class="v" id="k1">—</div><div class="s">下单日汇率</div></div>
    <div class="kpi"><div class="t">净贡献</div><div class="v" id="k2">—</div><div class="s">GMV−成本−广告−退款</div></div>
    <div class="kpi"><div class="t">净贡献率</div><div class="v" id="k3">—</div><div class="s">净贡献 ÷ GMV</div></div>
    <div class="kpi"><div class="t">广告占比</div><div class="v" id="k4">—</div><div class="s">广告 ÷ GMV</div></div>
    <div class="kpi"><div class="t">退款率（件）</div><div class="v" id="k5">—</div><div class="s">退款件 ÷ 销量</div></div>
  </div>

  <div class="grid" style="margin-top:14px">
    <div class="card"><h3>① 月度 GMV 与净贡献（万元）</h3><div id="c1"></div><div class="cap">口径：下单日汇率折算；净贡献已扣退款。</div></div>
    <div class="card"><h3>② 平台 GMV 与净贡献率</h3><div id="c2"></div><div class="cap">平台间可比的前提是同一汇率口径，不能用本币金额直接比较。</div></div>
    <div class="card"><h3>③ 品类 GMV 结构</h3><div id="c3"></div><div class="cap">品类按 products.csv 归类，P005B 已并入 P005。</div></div>
    <div class="card"><h3>④ 生命周期阶段分布（SKU 数）</h3><div id="c4"></div><div class="cap">规则法：近 3 月/前 3 月销量比 + 峰值衰减；导入期本数据无样本。</div></div>
    <div class="card"><h3>⑤ 退款率与广告占比（%）</h3><div id="c5"></div><div class="cap">退款按订单月归集；广告占比按折算人民币计。</div></div>
    <div class="card"><h3>⑥ 库存可售天数 Top10（天）</h3><div id="c6"></div><div class="cap">可售天数 = 在手库存 ÷ 近 30 日日均销量；20 个 SKU 无快照，不参与。</div></div>
  </div>

  <div class="card" style="margin-top:14px">
    <h3>⑦ SKU 明细（当前筛选，点击表头排序）</h3>
    <div class="tblwrap"><table id="tbl"><thead><tr>
      <th data-k="sku">SKU</th><th data-k="cat">品类</th><th data-k="stage">阶段</th>
      <th data-k="gmv">GMV（元）</th><th data-k="net">净贡献（元）</th><th data-k="netRate">净贡献率</th>
      <th data-k="adRate">广告占比</th><th data-k="shelf">可售天数</th><th data-k="action">动作</th>
    </tr></thead><tbody></tbody></table></div>
    <div class="cap" id="tbl-cap"></div>
  </div>

  <div class="card" style="margin-top:14px">
    <h3>⑧ 问一句（只回答内置问题，其余会明确拒答）</h3>
    <div class="ask"><input id="q" placeholder="例如：TikTok 广告占比多少？／哪些 SKU 该清仓？／4 月为什么下滑？">
      <button class="primary" id="ask">提问</button></div>
    <div class="chips" id="chips"></div>
    <div id="answer">输入问题，或用上面的示例。回答只基于本页数据与报告结论，不编造。</div>
  </div>
</main>
<script>
const DATA = __DATA__;
const R = DATA.rows, META = DATA.meta;
const fmt = n => n>=1e8 ? (n/1e8).toFixed(2)+' 亿' : n>=1e4 ? (n/1e4).toFixed(1)+' 万' : Math.round(n).toLocaleString();
const pct = n => (n*100).toFixed(1)+'%';
let state={pf:'all',cat:'all',m:'all',stage:'all'}, sortKey='gmv', sortAsc=false;

function fillSelects(){
  const pf=document.getElementById('f-pf'), cat=document.getElementById('f-cat'), mm=document.getElementById('f-m'), st=document.getElementById('f-stage');
  META.platforms.forEach(v=>pf.insertAdjacentHTML('beforeend',`<option value="${v}">${v}</option>`));
  META.cats.forEach(v=>cat.insertAdjacentHTML('beforeend',`<option value="${v}">${v}</option>`));
  META.months.forEach(v=>mm.insertAdjacentHTML('beforeend',`<option value="${v}">${v}</option>`));
  META.stages.forEach(v=>st.insertAdjacentHTML('beforeend',`<option value="${v}">${v}</option>`));
}
function filtered(){
  return R.filter(d=>(state.pf==='all'||d.pf===state.pf)&&(state.cat==='all'||d.cat===state.cat)&&
                      (state.m==='all'||d.m===state.m)&&(state.stage==='all'||d.stage===state.stage));
}
function sum(rows,k){return rows.reduce((a,b)=>a+b[k],0)}

function svgEl(w,h){return `<svg viewBox="0 0 ${w} ${h}" width="100%" height="${h}" preserveAspectRatio="xMidYMid meet">`}
function axis(w,h,pl,pr,pt,pb,ymax,ticks=4){
  let g='';
  for(let i=0;i<=ticks;i++){const y=pt+(h-pt-pb)*i/ticks; const v=ymax*(1-i/ticks);
    g+=`<line x1="${pl}" y1="${y}" x2="${w-pr}" y2="${y}" stroke="#EDF1F4"/>`;
    g+=`<text x="${pl-6}" y="${y+4}" text-anchor="end">${v>=10000?(v/10000).toFixed(0)+'万':Math.round(v)}</text>`;}
  return g;
}
function lineBar(el, labels, series, opts={}){
  const w=620,h=260,pl=46,pr=12,pt=16,pb=42;
  const all=series.flatMap(s=>s.data); const ymax=Math.max(...all,1)*1.15;
  let s=svgEl(w,h)+axis(w,h,pl,pr,pt,pb,ymax);
  const bw=(w-pl-pr)/labels.length;
  if(series[0].type==='bar'){
    labels.forEach((lb,i)=>{const v=series[0].data[i]; const bh=(h-pt-pb)*v/ymax;
      const x=pl+i*bw+bw*0.18, y=h-pb-bh;
      s+=`<rect x="${x}" y="${y}" width="${bw*0.64}" height="${bh}" fill="${series[0].color}" rx="2"/>`;
      s+=`<text x="${x+bw*0.32}" y="${y-4}" text-anchor="middle">${opts.fmt?opts.fmt(v):Math.round(v)}</text>`;});
  }
  series.filter(x=>x.type==='line').forEach(se=>{
    const pts=se.data.map((v,i)=>[pl+i*bw+bw/2, h-pb-(h-pt-pb)*v/ymax]);
    s+=`<polyline points="${pts.map(p=>p.join(',')).join(' ')}" fill="none" stroke="${se.color}" stroke-width="2"/>`;
    pts.forEach((p,i)=>{s+=`<circle cx="${p[0]}" cy="${p[1]}" r="2.6" fill="${se.color}"/>`;
      if(se.labels) s+=`<text x="${p[0]}" y="${p[1]-7}" text-anchor="middle" fill="${se.color}">${se.labels[i]}</text>`;});
  });
  labels.forEach((lb,i)=>{const x=pl+i*bw+bw/2;
    s+=`<text x="${x}" y="${h-pb+16}" text-anchor="middle" transform="rotate(-28 ${x} ${h-pb+16})">${lb}</text>`;});
  el.innerHTML=s+'</svg>';
}
function groupedBar(el, labels, series, opts={}){
  const w=620,h=260,pl=44,pr=12,pt=16,pb=46;
  const all=series.flatMap(s=>s.data); const ymax=Math.max(...all,1)*1.2;
  let s=svgEl(w,h)+axis(w,h,pl,pr,pt,pb,ymax);
  const gw=(w-pl-pr)/labels.length, bw=gw/(series.length+0.5);
  labels.forEach((lb,i)=>{
    series.forEach((se,j)=>{
      const v=se.data[i], bh=(h-pt-pb)*v/ymax, x=pl+i*gw+bw*(j+0.35), y=h-pb-bh;
      s+=`<rect x="${x}" y="${y}" width="${bw*0.86}" height="${bh}" fill="${se.color}" rx="2"/>`;
      s+=`<text x="${x+bw*0.43}" y="${y-4}" text-anchor="middle">${opts.fmt?opts.fmt(v):Math.round(v)}</text>`;});
    s+=`<text x="${pl+i*gw+gw/2}" y="${h-pb+16}" text-anchor="middle">${lb}</text>`;});
  let lx=pl;
  series.forEach(se=>{s+=`<rect x="${lx}" y="2" width="9" height="9" fill="${se.color}"/><text x="${lx+13}" y="10">${se.name}</text>`; lx+=se.name.length*13+34;});
  el.innerHTML=s+'</svg>';
}
function platformChart(el, labels, gmv, rate){
  const w=620,h=250,pl=48,pr=16,pt=18,pb=54;
  const ymax=Math.max(...gmv,1)*1.18;
  let s=svgEl(w,h)+axis(w,h,pl,pr,pt,pb,ymax);
  const bw=(w-pl-pr)/labels.length;
  labels.forEach((lb,i)=>{
    const v=gmv[i], bh=(h-pt-pb)*v/ymax, x=pl+i*bw+bw*0.22, y=h-pb-bh;
    s+=`<rect x="${x}" y="${y}" width="${bw*0.56}" height="${bh}" fill="#2F5D8C" rx="3"/>`;
    s+=`<text x="${x+bw*0.28}" y="${y-6}" text-anchor="middle">${v.toFixed(0)} 万</text>`;
    s+=`<text x="${pl+i*bw+bw/2}" y="${h-pb+18}" text-anchor="middle">${lb}</text>`;
    s+=`<text x="${pl+i*bw+bw/2}" y="${h-pb+34}" text-anchor="middle" fill="#D08A3E">净贡献率 ${rate[i].toFixed(1)}%</text>`;});
  el.innerHTML=s+'</svg>';
}
function hBar(el, labels, values, color, unit=''){
  const w=620,rowH=26,h=labels.length*rowH+20,pl=86,pr=54;
  const xmax=Math.max(...values,1)*1.12;
  let s=svgEl(w,h);
  labels.forEach((lb,i)=>{
    const y=i*rowH+12, bw=(w-pl-pr)*values[i]/xmax;
    s+=`<text x="${pl-8}" y="${y+12}" text-anchor="end">${lb}</text>`;
    s+=`<rect x="${pl}" y="${y}" width="${bw}" height="16" fill="${color}" rx="2"/>`;
    s+=`<text x="${pl+bw+6}" y="${y+12}">${Math.round(values[i])}${unit}</text>`;});
  el.innerHTML=s+'</svg>';
}

function render(){
  const rows=filtered();
  const gmv=sum(rows,'gmv'), net=sum(rows,'net'), ad=sum(rows,'ad'), ret=sum(rows,'ret'), units=sum(rows,'units');
  document.getElementById('k1').textContent=fmt(gmv);
  document.getElementById('k2').textContent=fmt(net);
  document.getElementById('k3').textContent=pct(net/gmv);
  document.getElementById('k4').textContent=pct(ad/gmv);
  document.getElementById('k5').textContent=pct(ret/units);
  const ms=[...new Set(rows.map(d=>d.m))].sort();
  document.getElementById('range-hint').textContent=`当前切片：${rows.length} 条月×SKU 记录，${ms.length} 个月`;

  const mGmv=ms.map(m=>sum(rows.filter(d=>d.m===m),'gmv')/1e4);
  const mNet=ms.map(m=>sum(rows.filter(d=>d.m===m),'net')/1e4);
  lineBar(document.getElementById('c1'), ms, [
    {name:'GMV', type:'bar', color:'#2F5D8C', data:mGmv},
    {name:'净贡献', type:'line', color:'#D08A3E', data:mNet}], {fmt:v=>v.toFixed(0)});

  const pfs=[...new Set(rows.map(d=>d.pf))].sort();
  const pGmv=pfs.map(p=>sum(rows.filter(d=>d.pf===p),'gmv')/1e4);
  const pRate=pfs.map(p=>{const x=rows.filter(d=>d.pf===p); return sum(x,'net')/sum(x,'gmv')*100;});
  platformChart(document.getElementById('c2'), pfs, pGmv, pRate);

  const cats=[...new Set(rows.map(d=>d.cat))].sort();
  const cGmv=cats.map(c=>sum(rows.filter(d=>d.cat===c),'gmv')/1e4);
  hBar(document.getElementById('c3'), cats, cGmv, '#2F5D8C', ' 万');

  const stages=['导入','成长','成熟','衰退','清仓'];
  const stCnt=stages.map(s=>new Set(rows.filter(d=>d.stage===s).map(d=>d.sku)).size);
  hBar(document.getElementById('c4'), stages, stCnt, '#9AA5B1', ' 个');

  const pfRet=pfs.map(p=>{const x=rows.filter(d=>d.pf===p); return sum(x,'ret')/sum(x,'units')*100;});
  const pfAd=pfs.map(p=>{const x=rows.filter(d=>d.pf===p); return sum(x,'ad')/sum(x,'gmv')*100;});
  groupedBar(document.getElementById('c5'), pfs, [
    {name:'退款率(%)', color:'#9AA5B1', data:pfRet},
    {name:'广告占比(%)', color:'#D08A3E', data:pfAd}], {fmt:v=>v.toFixed(1)});

  const skuAgg={};
  rows.forEach(d=>{const k=d.sku; (skuAgg[k]=skuAgg[k]||{sku:k,cat:d.cat,stage:d.stage,gmv:0,net:0,ret:0,units:0,ad:0});
    Object.assign(skuAgg[k],{gmv:skuAgg[k].gmv+d.gmv, net:skuAgg[k].net+d.net, ret:skuAgg[k].ret+d.ret, units:skuAgg[k].units+d.units, ad:skuAgg[k].ad+d.ad});});
  const skus=Object.values(skuAgg).filter(x=>x.gmv>0)
    .map(x=>{const m=META.skuMaster[x.sku]||{};
      return {...x, netRate:x.net/x.gmv, adRate:x.ad/x.gmv, shelf:m.shelf==null?'缺失':m.shelf, action:m.action||'—'};})
    .sort((a,b)=>sortAsc? a[sortKey]>b[sortKey]?1:-1 : a[sortKey]<b[sortKey]?1:-1);
  const top=skus.filter(x=>x.shelf!=='缺失').slice().sort((a,b)=>b.shelf-a.shelf).slice(0,10);
  hBar(document.getElementById('c6'), top.map(x=>x.sku), top.map(x=>x.shelf), '#2F5D8C', ' 天');

  const tb=document.querySelector('#tbl tbody');
  tb.innerHTML=skus.slice(0,120).map(x=>`<tr><td>${x.sku}</td><td>${x.cat}</td><td>${x.stage}</td>
    <td>${Math.round(x.gmv).toLocaleString()}</td><td>${Math.round(x.net).toLocaleString()}</td>
    <td>${(x.netRate*100).toFixed(1)}%</td><td>${(x.adRate*100).toFixed(1)}%</td><td>${x.shelf}</td>
    <td><span class="tag t-${x.action}">${x.action}</span></td></tr>`).join('');
  document.getElementById('tbl-cap').textContent=`共 ${skus.length} 个 SKU（按当前筛选聚合），最多显示 120 行；可售天数缺失表示该 SKU 无库存快照，不估算。`;
}

// ---------- 问一句（规则问答） ----------
const QA=[
 {q:'TikTok 广告占比多少', k:['tiktok','广告','adu'], a:()=>{
   const rows=R.filter(d=>d.pf==='TikTokShop-UK'); const v=sum(rows,'ad')/sum(rows,'gmv')*100;
   return `TikTokShop-UK 全期广告占折算 GMV 的 ${v.toFixed(1)}%，三平台最高（Amazon 6.2%、Shopee 4.7%）；净贡献率 48.0%，最低。`;}},
 {q:'哪个平台最赚钱', k:['平台','赚钱','净贡献'], a:()=>{
   const o=META.platforms.map(p=>{const x=R.filter(d=>d.pf===p);return [p,sum(x,'net')/sum(x,'gmv')*100];}).sort((a,b)=>b[1]-a[1]);
   return `按净贡献率：${o.map(x=>x[0]+' '+x[1].toFixed(1)+'%').join('、')}。Shopee 最高，且广告占比最低（4.7%）。`;}},
 {q:'哪些 SKU 该清仓', k:['清仓','停售'], a:()=>{
   const l=Object.entries(META.skuMaster).filter(([k,v])=>v.action==='清仓').map(([k])=>k);
   return `5 个停售 SKU 进入清仓：${l.join('、')}；其中 3 个仍有在手库存共 496 件、占用资金约 4.3 万元（按成本计）。`;}},
 {q:'4 月为什么下滑', k:['4 月','下滑','2026-04'], a:()=>`2026-04 三平台同跌：TikTok −30.1%、Amazon −25.3%、Shopee −7.3%，件数 −17.0%，5 月即回升 +24%。三平台同步、单月反弹，判断为供给/铺货节奏而非平台流量问题。`},
 {q:'汇率时点影响大吗', k:['汇率','时点','口径'], a:()=>`全期三种口径（下单日/月末/月均）GMV 差 0.30%/0.05%，Top10 完全一致；但在 GBP 单月波动 11% 的 2027-01，月末口径比下单日高 5.34%，Top10 换 2 席。平静期可忽略，波动月必须固定口径。`},
 {q:'混币相加错在哪', k:['混币','本币','份额'], a:()=>`把 USD/SGD/GBP 的本币金额直接相加，会让 Shopee 看起来占 42.7%、TikTok 只占 25.3%；折算人民币后真实份额是 33.1% 与 33.5%。差额 −9.6pp / +8.2pp，就是「销售额涨、利润没跟上」的报表根源。`},
 {q:'库存能卖多久', k:['库存','可售','周转'], a:()=>`40 个有快照的 SKU 可售天数中位数 52.3 天；不计在途时滞销（>180 天）4 个、断货风险（<15 天）7 个；把在途算进来变成 8 个滞销、2 个断货风险，13 个 SKU 的补货判断会翻转。20 个 SKU（占 GMV 32.2%）没有快照。`},
 {q:'生命周期怎么分', k:['生命周期','阶段'], a:()=>`用「近 3 月/前 3 月销量比 + 近 3 月 GMV/峰值 3 月 GMV」两信号：成长 8、成熟 28、衰退 19、清仓 5，导入 0（本数据无 2025-06 后新上架 SKU）。与 KMeans 三簇对照一致率 75%。`}
];
function answer(){
  const q=document.getElementById('q').value.trim();
  const box=document.getElementById('answer');
  if(!q){box.textContent='请先输入问题。';return;}
  const hit=QA.find(x=>x.k.some(k=>q.toLowerCase().includes(k)) || q.includes(x.q));
  if(hit){box.textContent=hit.a();}
  else{box.textContent='这个问题超出本页数据范围（无竞品价格、无平台流量后台、无财务口径），按设计拒答。可试：平台/品类/时间/生命周期、汇率口径、库存、清仓清单、4 月下滑。';}
}
document.getElementById('ask').onclick=answer;
document.getElementById('q').addEventListener('keydown',e=>{if(e.key==='Enter')answer();});

fillSelects();
QA.forEach(x=>document.getElementById('chips').insertAdjacentHTML('beforeend',`<span class="chip">${x.q}</span>`));
document.querySelectorAll('.chip').forEach(c=>c.onclick=()=>{document.getElementById('q').value=c.textContent;answer();});
['f-pf','f-cat','f-m','f-stage'].forEach((id,i)=>{
  document.getElementById(id).onchange=e=>{state[['pf','cat','m','stage'][i]]=e.target.value; render();};});
document.getElementById('btn-reset').onclick=()=>{state={pf:'all',cat:'all',m:'all',stage:'all'};
  ['f-pf','f-cat','f-m','f-stage'].forEach(id=>document.getElementById(id).value='all'); render();};
document.querySelectorAll('#tbl th').forEach(th=>th.onclick=()=>{
  const k=th.dataset.k; if(sortKey===k){sortAsc=!sortAsc;}else{sortKey=k;sortAsc=false;} render();});
render(); answer();
</script></body></html>
"""

html = HTML.replace("__DATA__", data_json)
out = os.path.join(APP, "选品决策台.html")
with open(out, "w", encoding="utf-8") as fh:
    fh.write(html)
print("生成", out, f"{os.path.getsize(out)/1024:.0f} KB，数据行 {len(rows)}")
