# -*- coding: utf-8 -*-
"""题目 G：单文件选品看板（四类筛选联动 + 6 图 + 1 表）
作者：202471005 高畅
"""
import json
from pathlib import Path
import pandas as pd

BASE = Path(__file__).resolve().parents[2]
MID = BASE / "02_分析" / "中间结果"
APP = BASE / "03_应用"
APP.mkdir(exist_ok=True)

f = pd.read_csv(MID / "事实表_月平台SKU.csv", encoding="utf-8-sig")
sku = pd.read_csv(MID / "选品评分卡.csv", encoding="utf-8-sig")
key = sku.set_index(["platform", "product_base"])
info = sku.drop_duplicates("product_base").set_index("product_base")[["品类", "生命周期", "总分", "决策"]]
info.columns = ["品类", "生命周期", "评分", "决策"]
f = f.merge(info, left_on="product_base", right_index=True, how="left")
f["品类"] = f["品类"].fillna("未分类")
f = f[f["期"] == "v1"]

rows = []
for r in f.itertuples():
    rows.append([r.月, r.platform, r.品类, r.product_base, round(float(r.GMV), 2), round(float(r.净GMV), 2),
                 round(float(r.退款), 2), round(float(r.广告), 2), int(r.销量), r.生命周期 or "—",
                 round(float(r.评分), 1) if pd.notna(r.评分) else None, r.决策 or "—"])
cols = ["月", "平台", "品类", "SKU", "GMV", "净GMV", "退款", "广告", "销量", "生命周期", "评分", "决策"]

HTML = """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<title>跨境电商选品与生命周期看板 · 202471005 高畅</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#F5F7F8;color:#1F2933;font-family:"Microsoft YaHei","PingFang SC",system-ui,sans-serif}
header{background:#0F766E;color:#fff;padding:16px 24px}
header h1{margin:0;font-size:19px;font-weight:600}
header p{margin:4px 0 0;font-size:12px;opacity:.85}
.wrap{padding:16px 24px 40px;max-width:1280px;margin:0 auto}
.filters{display:flex;gap:14px;flex-wrap:wrap;background:#fff;border:1px solid #DDE3E6;border-radius:8px;padding:12px 14px}
.filters label{font-size:12px;color:#52606D;display:flex;flex-direction:column;gap:4px}
select{border:1px solid #CBD2D9;border-radius:5px;padding:5px 8px;font-size:13px;background:#fff;min-width:130px}
.kpis{display:grid;grid-template-columns:repeat(6,1fr);gap:10px;margin:14px 0}
.kpi{background:#fff;border:1px solid #DDE3E6;border-radius:8px;padding:10px 12px}
.kpi b{display:block;font-size:18px;color:#0F766E;font-weight:600}
.kpi span{font-size:11px;color:#7B8794}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.card{background:#fff;border:1px solid #DDE3E6;border-radius:8px;padding:10px 12px 6px}
.card h3{margin:2px 0 8px;font-size:13px;font-weight:600;color:#334E68}
.card .note{font-size:10.5px;color:#7B8794;margin:4px 0 6px}
.full{grid-column:1/-1}
table{width:100%;border-collapse:collapse;font-size:12px}
th,td{padding:5px 6px;border-bottom:1px solid #EDF0F2;text-align:right}
th:first-child,td:first-child,th:nth-child(2),td:nth-child(2),th:nth-child(3),td:nth-child(3){text-align:left}
th{background:#F0F4F5;color:#334E68;font-weight:600;position:sticky;top:0}
.tblwrap{max-height:300px;overflow:auto}
button{border:1px solid #0F766E;background:#fff;color:#0F766E;border-radius:5px;padding:5px 10px;font-size:12px;cursor:pointer}
button:hover{background:#0F766E;color:#fff}
footer{padding:14px 24px;font-size:11px;color:#7B8794;text-align:center}
</style></head><body>
<header><h1>跨境电商选品与生命周期分析看板</h1>
<p>澜途出海 · Amazon-US / Shopee-SG / TikTokShop-UK · 2025-06—2026-11 · 金额按当月加权汇率折算人民币 · 作者 202471005 高畅</p></header>
<div class="wrap">
<div class="filters">
<label>平台<select id="fPlat"></select></label>
<label>品类<select id="fCat"></select></label>
<label>时间<select id="fMonth"></select></label>
<label>生命周期<select id="fLife"></select></label>
<label style="justify-content:flex-end"><button id="btnCsv">导出当前切片 CSV</button></label>
</div>
<div class="kpis" id="kpis"></div>
<div class="grid">
  <div class="card"><h3>三平台 GMV 与净 GMV（万元）</h3><div id="c1"></div><div class="note">同一口径下比较规模与退款损耗</div></div>
  <div class="card"><h3>生命周期阶段分布（组合数）</h3><div id="c2"></div><div class="note">斜率＋峰值保有率法；空白说明该阶段无组合</div></div>
  <div class="card"><h3>退款率与广告占比（%）</h3><div id="c3"></div><div class="note">点间距越大，广告投入与退款损耗越不匹配</div></div>
  <div class="card"><h3>月度净 GMV 与退款率</h3><div id="c4"></div><div class="note">退款按原订单月冲减，与净额同月匹配</div></div>
  <div class="card"><h3>评分 × 毛利率（气泡＝净 GMV）</h3><div id="c5"></div><div class="note">虚线为 65 分与 55% 毛利率参考线</div></div>
  <div class="card"><h3>平台 × 品类 净 GMV（万元）</h3><div id="c6"></div><div class="note">颜色越深净额越大，空白为未经营</div></div>
  <div class="card full"><h3>切片明细（前 200 行）</h3><div class="tblwrap"><table id="tbl"></table></div></div>
</div></div>
<footer>数据源：课程材料包 90_原始数据（sales_daily / returns / fx_rates / inventory / products）+ 第三步增量 · 口径卡见报告表 1</footer>
<script>
const DATA = __DATA__, COLS = __COLS__;
const by=(k)=>[...new Set(DATA.map(r=>r[COLS.indexOf(k)]))].filter(v=>v!=null);
const fill=(id,arr,label)=>{const s=document.getElementById(id);s.innerHTML=`<option value="">${label}</option>`+arr.sort().map(v=>`<option>${v}</option>`).join('')};
fill('fPlat',by('平台'),'全部平台');fill('fCat',by('品类'),'全部品类');fill('fMonth',by('月'),'全期');fill('fLife',by('生命周期'),'全部阶段');
const fmt=n=>n>=1e8?(n/1e8).toFixed(2)+'亿':n>=1e4?(n/1e4).toFixed(1)+'万':n.toFixed(0);
const sum=(rows,k)=>rows.reduce((a,r)=>a+(r[COLS.indexOf(k)]||0),0);
function filtered(){
 const p=fPlat.value,c=fCat.value,m=fMonth.value,l=fLife.value;
 return DATA.filter(r=>(!p||r[1]===p)&&(!c||r[2]===c)&&(!m||r[0]===m)&&(!l||r[9]===l));
}
function kpi(rows){
 const g=sum(rows,'GMV'),n=sum(rows,'净GMV'),rf=sum(rows,'退款'),ad=sum(rows,'广告'),u=sum(rows,'销量');
 const box=[['GMV',fmt(g)+' 元'],['净 GMV',fmt(n)+' 元'],['退款率',(g?(rf/g*100):0).toFixed(2)+'%'],
  ['广告占比',(g?(ad/g*100):0).toFixed(2)+'%'],['销量',u.toLocaleString()+' 件'],['退款额',fmt(rf)+' 元']];
 document.getElementById('kpis').innerHTML=box.map(b=>`<div class="kpi"><b>${b[1]}</b><span>${b[0]}</span></div>`).join('');
}
const svg=(w,h)=>`<svg viewBox="0 0 ${w} ${h}" width="100%" height="${h}">`;
function bars(rows){
 const g={};rows.forEach(r=>{g[r[1]]=g[r[1]]||{g:0,n:0,rf:0};g[r[1]].g+=r[4];g[r[1]].n+=r[5];g[r[1]].rf+=r[6]});
 const ks=Object.keys(g),W=460,H=200,pad=42,bw=(W-pad-20)/ks.length*.34,max=Math.max(...ks.map(k=>g[k].g))||1;
 let s=svg(W,H);
 ks.forEach((k,i)=>{const x=pad+i*(W-pad-20)/ks.length;
  const h1=g[k].g/max*130,h2=g[k].n/max*130;
  s+=`<rect x="${x}" y="${150-h1}" width="${bw}" height="${h1}" fill="#0F766E"/>`;
  s+=`<rect x="${x+bw+4}" y="${150-h2}" width="${bw}" height="${h2}" fill="#B45309"/>`;
  s+=`<text x="${x+bw}" y="${145-h1}" font-size="8" fill="#334E68" text-anchor="middle">${(g[k].g/1e4).toFixed(0)}</text>`;
  s+=`<text x="${x+bw*1.5+4}" y="${145-h2}" font-size="8" fill="#334E68" text-anchor="middle">${(g[k].n/1e4).toFixed(0)}</text>`;
  s+=`<text x="${x+bw}" y="164" font-size="8" fill="#52606D" text-anchor="middle">${k.replace('Shopee-SG','Shopee').replace('TikTokShop-UK','TikTok').replace('Amazon-US','Amazon')}</text>`;
  s+=`<text x="${x+bw}" y="176" font-size="7" fill="#9AA5B1" text-anchor="middle">退款${(g[k].rf/g[k].g*100).toFixed(1)}%</text>`;});
 s+=`<line x1="${pad-6}" y1="150" x2="${W-10}" y2="150" stroke="#CBD2D9"/>`;
 s+=`<rect x="${pad}" y="8" width="9" height="9" fill="#0F766E"/><text x="${pad+13}" y="16" font-size="8" fill="#52606D">GMV</text>`;
 s+=`<rect x="${pad+58}" y="8" width="9" height="9" fill="#B45309"/><text x="${pad+71}" y="16" font-size="8" fill="#52606D">净GMV</text>`;
 return s+'</svg>';
}
function donut(rows){
 const g={成长期:0,成熟期:0,衰退期:0};const seen=new Set();
 rows.forEach(r=>{const k=r[3]+'|'+r[1];if(seen.has(k))return;seen.add(k);if(g[r[9]]!=null)g[r[9]]++;else g[r[9]]=1;});
 const ks=Object.keys(g).filter(k=>g[k]>0),tot=ks.reduce((a,k)=>a+g[k],0)||1,COL={成长期:'#0F766E',成熟期:'#475569',衰退期:'#B45309'};
 const W=420,H=210,cx=118,cy=104,R=78,r0=48;let s=svg(W,H),ang=-Math.PI/2;
 ks.forEach(k=>{const a2=ang+g[k]/tot*2*Math.PI;
  const x1=cx+R*Math.cos(ang),y1=cy+R*Math.sin(ang),x2=cx+R*Math.cos(a2),y2=cy+R*Math.sin(a2);
  const x3=cx+r0*Math.cos(a2),y3=cy+r0*Math.sin(a2),x4=cx+r0*Math.cos(ang),y4=cy+r0*Math.sin(ang);
  const laf=(a2-ang)>Math.PI?1:0;
  s+=`<path d="M${x1} ${y1} A${R} ${R} 0 ${laf} 1 ${x2} ${y2} L${x3} ${y3} A${r0} ${r0} 0 ${laf} 0 ${x4} ${y4} Z" fill="${COL[k]||'#94A3B8'}"/>`;
  ang=a2;});
 s+=`<text x="${cx}" y="${cy-2}" font-size="20" font-weight="600" fill="#1F2933" text-anchor="middle">${tot}</text>`;
 s+=`<text x="${cx}" y="${cy+14}" font-size="8" fill="#7B8794" text-anchor="middle">个组合</text>`;
 ks.forEach((k,i)=>{s+=`<rect x="235" y="${58+i*22}" width="9" height="9" fill="${COL[k]}"/><text x="249" y="${66+i*22}" font-size="9" fill="#334E68">${k} ${g[k]} 个（${(g[k]/tot*100).toFixed(0)}%）</text>`;});
 return s+'</svg>';
}
function dumbbell(rows){
 const g={};rows.forEach(r=>{g[r[1]]=g[r[1]]||{rf:0,g:0,ad:0};g[r[1]].rf+=r[6];g[r[1]].g+=r[4];g[r[1]].ad+=r[7]});
 const ks=Object.keys(g),W=460,H=180,pad=96,gap=42;
 const v=k=>[g[k].rf/g[k].g*100,g[k].ad/g[k].g*100];
 const max=Math.max(...ks.map(k=>Math.max(...v(k))))*1.25||1;
 let s=svg(W,H);
 ks.forEach((k,i)=>{const y=42+i*gap,[a,b]=v(k),x1=pad+a/max*(W-pad-30),x2=pad+b/max*(W-pad-30);
  s+=`<text x="8" y="${y+4}" font-size="9" fill="#334E68">${k}</text>`;
  s+=`<line x1="${x1}" y1="${y}" x2="${x2}" y2="${y}" stroke="#CBD2D9" stroke-width="4"/>`;
  s+=`<circle cx="${x1}" cy="${y}" r="5.5" fill="#B45309"/><circle cx="${x2}" cy="${y}" r="5.5" fill="#0F766E"/>`;
  s+=`<text x="${x1-8}" y="${y+3}" font-size="8" fill="#B45309" text-anchor="end">${a.toFixed(2)}%</text>`;
  s+=`<text x="${x2+8}" y="${y+3}" font-size="8" fill="#0F766E">${b.toFixed(2)}%</text>`;});
 s+=`<circle cx="${pad}" cy="14" r="5" fill="#B45309"/><text x="${pad+10}" y="18" font-size="8" fill="#52606D">退款率</text>`;
 s+=`<circle cx="${pad+70}" cy="14" r="5" fill="#0F766E"/><text x="${pad+80}" y="18" font-size="8" fill="#52606D">广告占比</text>`;
 return s+'</svg>';
}
function line(rows){
 const g={};rows.forEach(r=>{g[r[0]]=g[r[0]]||{n:0,g:0,rf:0};g[r[0]].n+=r[5];g[r[0]].g+=r[4];g[r[0]].rf+=r[6]});
 const ks=Object.keys(g).sort(),W=470,H=190,pad=40;
 const max=Math.max(...ks.map(k=>g[k].n))||1,maxR=Math.max(...ks.map(k=>g[k].g?g[k].rf/g[k].g*100:0))||1;
 const X=i=>pad+i*(W-pad-20)/Math.max(ks.length-1,1), Y=v=>150-v/max*110, Y2=v=>150-v/maxR*110;
 let s=svg(W,H),path='',path2='';
 ks.forEach((k,i)=>{const x=X(i);path+=`${i?'L':'M'}${x} ${Y(g[k].n)} `;path2+=`${i?'L':'M'}${x} ${Y2(g[k].g?g[k].rf/g[k].g*100:0)} `;});
 s+=`<path d="${path}" fill="none" stroke="#0F766E" stroke-width="2"/>`;
 s+=`<path d="${path2}" fill="none" stroke="#B45309" stroke-width="1.4" stroke-dasharray="4 3"/>`;
 ks.forEach((k,i)=>{if(i%3===0)s+=`<text x="${X(i)}" y="166" font-size="7" fill="#7B8794" text-anchor="middle">${k.slice(2)}</text>`;});
 s+=`<line x1="${pad-4}" y1="150" x2="${W-10}" y2="150" stroke="#CBD2D9"/>`;
 s+=`<text x="${pad}" y="16" font-size="8" fill="#0F766E">净GMV</text><text x="${pad+50}" y="16" font-size="8" fill="#B45309">退款率</text>`;
 return s+'</svg>';
}
function scatter(rows){
 const g={};rows.forEach(r=>{const k=r[3]+'|'+r[1];if(g[k]){g[k].n+=r[5];g[k].g+=r[4];g[k].rf+=r[6];}else g[k]={n:r[5],g:r[4],rf:r[6],score:r[10],cat:r[2],dec:r[11]};});
 const pts=Object.values(g).filter(p=>p.score!=null),W=460,H=210,pad=42;
 const COL={'加码':'#0F766E','维持':'#475569','观察':'#94A3B8','清仓':'#B45309'};
 const maxG=Math.max(...pts.map(p=>p.n))||1;
 let s=svg(W,H);
 s+=`<line x1="${pad}" y1="${H-30}" x2="${W-12}" y2="${H-30}" stroke="#CBD2D9"/><line x1="${pad}" y1="12" x2="${pad}" y2="${H-30}" stroke="#CBD2D9"/>`;
 s+=`<line x1="${pad+ (65/100)*(W-pad-20)}" y1="12" x2="${pad+(65/100)*(W-pad-20)}" y2="${H-30}" stroke="#7E22CE" stroke-dasharray="4 3"/>`;
 pts.forEach(p=>{const x=pad+(p.score/100)*(W-pad-20),y=(H-30)-(p.g/maxG)*160+6;
  s+=`<circle cx="${x}" cy="${y}" r="${3+8*Math.sqrt(p.n/maxG)}" fill="${COL[p.dec]||'#94A3B8'}" opacity=".72"/>`;});
 s+=`<text x="${pad}" y="${H-14}" font-size="8" fill="#7B8794">评分 0</text><text x="${W-30}" y="${H-14}" font-size="8" fill="#7B8794">100</text>`;
 s+=`<text x="${pad+4}" y="20" font-size="8" fill="#7B8794">净GMV 高</text>`;
 let lx=pad+150;Object.entries(COL).forEach(([k,c])=>{s+=`<circle cx="${lx}" cy="16" r="4" fill="${c}"/><text x="${lx+7}" y="19" font-size="8" fill="#52606D">${k}</text>`;lx+=56;});
 return s+'</svg>';
}
function heat(rows){
 const cats=[...new Set(rows.map(r=>r[2]))].sort(),plats=[...new Set(rows.map(r=>r[1]))].sort();
 const m={};rows.forEach(r=>{const k=r[1]+'|'+r[2];m[k]=(m[k]||0)+r[5];});
 const max=Math.max(...Object.values(m))||1,W=460,H=40+cats.length*26,pad=78;
 let s=svg(W,H);
 plats.forEach((p,j)=>s+=`<text x="${pad+j*((W-pad-14)/plats.length)+8}" y="18" font-size="8" fill="#52606D">${p.replace('Shopee-SG','Shopee').replace('TikTokShop-UK','TikTok').replace('Amazon-US','Amazon')}</text>`);
 cats.forEach((c,i)=>{s+=`<text x="6" y="${40+i*26+12}" font-size="8" fill="#334E68">${c}</text>`;
  plats.forEach((p,j)=>{const v=m[p+'|'+c]||0,a=Math.pow(v/max,0.6),x=pad+j*((W-pad-14)/plats.length),y=32+i*26,w=(W-pad-14)/plats.length-3;
   const col=`rgba(15,118,110,${0.08+0.85*a})`;
   s+=`<rect x="${x}" y="${y}" width="${w}" height="22" rx="2" fill="${col}"/>`;
   if(v)s+=`<text x="${x+w/2}" y="${y+14}" font-size="8" fill="${a>0.55?'#fff':'#334E68'}" text-anchor="middle">${(v/1e4).toFixed(0)}</text>`;});});
 return s+'</svg>';
}
function table(rows){
 const head=['月','平台','品类','SKU','GMV','净GMV','退款','广告','销量','生命周期','评分','决策'];
 let h='<thead><tr>'+head.map(x=>`<th>${x}</th>`).join('')+'</tr></thead><tbody>';
 rows.slice(0,200).forEach(r=>{h+='<tr>'+r.map((v,i)=>{
   if(i===4||i===5||i===6||i===7)return `<td>${Number(v).toLocaleString(undefined,{maximumFractionDigits:0})}</td>`;
   if(i===8)return `<td>${Number(v).toLocaleString()}</td>`;return `<td>${v??''}</td>`;}).join('')+'</tr>';});
 document.getElementById('tbl').innerHTML=h+'</tbody>';
}
function draw(){
 const rows=filtered();
 kpi(rows);
 c1.innerHTML=bars(rows);c2.innerHTML=donut(rows);c3.innerHTML=dumbbell(rows);
 c4.innerHTML=line(rows);c5.innerHTML=scatter(rows);c6.innerHTML=heat(rows);
 table(rows);
}
['fPlat','fCat','fMonth','fLife'].forEach(id=>document.getElementById(id).onchange=draw);
document.getElementById('btnCsv').onclick=()=>{
 const rows=filtered();const csv=[COLS.join(',')].concat(rows.map(r=>r.join(','))).join('\\n');
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\\ufeff'+csv],{type:'text/csv'}));a.download='切片_高畅_202471005.csv';a.click();};
draw();
</script></body></html>"""

html = HTML.replace("__DATA__", json.dumps(rows, ensure_ascii=False)).replace("__COLS__", json.dumps(cols, ensure_ascii=False))
(APP / "选品看板.html").write_text(html, encoding="utf-8")
print("看板已生成", round(len(html)/1024), "KB；事实行", len(rows))
