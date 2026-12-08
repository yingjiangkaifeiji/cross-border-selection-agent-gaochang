# -*- coding: utf-8 -*-
"""题目G 第二步：8 个核心指标、生命周期、选品评分
作者：202471005 高畅
口径声明：
  K01 GMV_CNY      = Σ 本地销售额 × 当月加权汇率（按当日销售额加权，非最新汇率）
  K02 净GMV_CNY    = GMV_CNY − 退款（退款归原订单下单月）
  K03 退款率        = 退款CNY(订单月) / 同月 GMV_CNY
  K04 广告占比      = 广告CNY / GMV_CNY
  K05 净销量        = 销量 − 退款件数
  K06 毛利          = 净GMV − 净销量 × 单位成本（成本为 CIF 口径）
  K07 库存周转天数  = 期末在手 ÷ 近 90 天日均净销量
  K08 选品评分      = 规模15 + 盈利40 + 增长20 + 质量15 + 效率10（利润优先权重）
生命周期：归一化销量斜率 + 峰值保有率，阈值做 ±5pp 敏感性
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[2]
CLEAN = BASE / "01_数据" / "清洗后数据"
OUT = BASE / "02_分析" / "中间结果"
OUT.mkdir(parents=True, exist_ok=True)

s = pd.read_csv(CLEAN / "sales_clean.csv", encoding="utf-8-sig", parse_dates=["date"])
r = pd.read_csv(CLEAN / "returns_clean.csv", encoding="utf-8-sig")
prod = pd.read_csv(CLEAN / "products_clean.csv", encoding="utf-8-sig")
_mapping = json.load(open(CLEAN / "清洗日志.json", encoding="utf-8"))["同款映射"]
prod["product_base"] = prod["product_id"].map(lambda x: _mapping.get(x, x))
inv = pd.read_csv(CLEAN / "inventory_clean.csv", encoding="utf-8-sig", parse_dates=["snapshot_date"])
s["月"] = s["date"].dt.to_period("M").astype(str)

# ============ 月度 × 平台 × SKU 事实表 ============
base = s.groupby(["月", "platform", "product_base"], as_index=False).agg(
    销量=("units", "sum"), GMV=("GMV_CNY", "sum"), 广告=("广告CNY", "sum"))

ref_order = (r.groupby(["订单月", "platform", "product_base"], as_index=False)
             .agg(退款=("退款CNY", "sum"), 退款件=("units", "sum"))
             .rename(columns={"订单月": "月"}))
ref_month = (r.groupby(["退款月", "platform", "product_base"], as_index=False)
             .agg(退款_按退款月=("退款CNY", "sum"))
             .rename(columns={"退款月": "月"}))

b = base.merge(ref_order, on=["月", "platform", "product_base"], how="left") \
        .merge(ref_month, on=["月", "platform", "product_base"], how="left")
for c in ["退款", "退款件", "退款_按退款月"]:
    b[c] = b[c].fillna(0)
b["净GMV"] = b["GMV"] - b["退款"]
b["净销量"] = b["销量"] - b["退款件"]
b["退款率"] = np.where(b["GMV"] > 0, b["退款"] / b["GMV"], 0)
b["广告占比"] = np.where(b["GMV"] > 0, b["广告"] / b["GMV"], 0)
b["期"] = np.where(b["月"] <= "2026-11", "v1", "增量")
b.to_csv(OUT / "事实表_月平台SKU.csv", index=False, encoding="utf-8-sig")
b1 = b[b["期"] == "v1"].copy()   # 主口径：2025-06—2026-11

# ============ 全期 KPI ============
def agg(df):
    gmv = df["GMV"].sum(); ref = df["退款"].sum(); ad = df["广告"].sum()
    return {"GMV": round(gmv, 2), "净GMV": round(gmv - ref, 2), "退款": round(ref, 2),
            "退款率": round(ref / gmv, 5), "广告": round(ad, 2), "广告占比": round(ad / gmv, 5),
            "销量": int(df["销量"].sum()), "退款件": int(df["退款件"].sum())}

kpi = {"作者": "202471005 高畅", "口径": "GMV 用当月加权汇率；退款归原订单下单月"}
kpi["全期"] = agg(b1)
kpi["含增量"] = agg(b)
kpi["平台"] = {p: agg(d) for p, d in b1.groupby("platform")}

# ============ 品类 / 月 / 平台×品类 ============
cat = prod.drop_duplicates("product_base").set_index("product_base")["category"]
b["品类"] = b["product_base"].map(cat).fillna("未分类")
b1 = b[b["期"] == "v1"].copy()
for name, keys in [("汇总_平台", ["platform"]), ("汇总_品类", ["品类"]), ("汇总_月度", ["月"]),
                   ("汇总_平台品类月", ["platform", "品类", "月"])]:
    g = b1.groupby(keys, as_index=False).agg(GMV=("GMV", "sum"), 退款=("退款", "sum"), 广告=("广告", "sum"),
                                            销量=("销量", "sum"), 净GMV=("净GMV", "sum"))
    g["退款率"] = np.where(g.GMV > 0, g.退款 / g.GMV, 0)
    g["广告占比"] = np.where(g.GMV > 0, g.广告 / g.GMV, 0)
    g.to_csv(OUT / f"{name}.csv", index=False, encoding="utf-8-sig")
    if name == "汇总_平台":
        kpi["平台净GMV占比"] = {k: round(v["净GMV"] / v["GMV"], 4) for k, v in kpi["平台"].items()}

# ============ 库存周转（K07） ============
last_snap = inv.sort_values("snapshot_date").groupby("product_id").tail(1).set_index("product_id")
recent = s[s["date"] >= s["date"].max() - pd.Timedelta(days=90)]
daily = recent.groupby("product_base")["units"].sum() / 90.0
turn = []
for pid, row in last_snap.iterrows():
    d = daily.get(pid, 0)
    turn.append({"product_base": pid, "期末在手": row.on_hand, "在途": row.in_transit,
                 "近90天日均净销量": round(float(d), 4),
                 "周转天数": round(float(row.on_hand) / d, 1) if d > 0 else np.nan})
turn = pd.DataFrame(turn)
turn.to_csv(OUT / "库存周转.csv", index=False, encoding="utf-8-sig")

# ============ 生命周期（斜率 + 峰值保有率） ============
m = b1.groupby(["product_base", "月"], as_index=False)["净销量"].sum().sort_values(["product_base", "月"])
life_rows = []
thr = (0.02,0.55,0.40)   # (斜率阈值, 成长保有率, 衰退保有率)
for pid, d in m.groupby("product_base"):
    y = d["净销量"].values.astype(float)
    if len(y) < 6:
        life_rows.append({"product_base": pid, "生命周期": "数据不足", "斜率": np.nan, "保有率": np.nan}); continue
    x = np.arange(len(y))
    slope = np.polyfit(x, y, 1)[0]
    norm_slope = slope / (np.mean(y) if np.mean(y) > 0 else 1)
    peak = np.max(pd.Series(y).rolling(3).mean().fillna(pd.Series(y).mean()))
    hold = np.mean(y[-3:]) / peak if peak > 0 else 0
    if norm_slope > thr[0] and hold >= thr[1]:
        stage = "成长期"
    elif norm_slope < -thr[0] or hold < thr[2]:
        stage = "衰退期"
    else:
        stage = "成熟期"
    life_rows.append({"product_base": pid, "生命周期": stage, "斜率": round(float(norm_slope), 4),
                      "保有率": round(float(hold), 4)})
life = pd.DataFrame(life_rows)
life.to_csv(OUT / "生命周期.csv", index=False, encoding="utf-8-sig")
kpi["生命周期分布"] = life["生命周期"].value_counts().to_dict()

# 阈值敏感性：三个方向各偏移 5pp
sens = []
for ds, dh1, dh2 in [(0.01, 0.50, 0.35), (0.02, 0.55, 0.40), (0.03, 0.60, 0.45)]:
    cnt = {"成长期": 0, "成熟期": 0, "衰退期": 0}
    for _, x in life.dropna(subset=["斜率"]).iterrows():
        if x.斜率 > ds and x.保有率 >= dh1:
            cnt["成长期"] += 1
        elif x.斜率 < -ds or x.保有率 < dh2:
            cnt["衰退期"] += 1
        else:
            cnt["成熟期"] += 1
    cnt["数据不足"] = int((life.生命周期 == "数据不足").sum())
    sens.append({"阈值方案": f"斜率±{ds:.0%}/保有率{dh1:.0%}·{dh2:.0%}", **cnt})
pd.DataFrame(sens).to_csv(OUT / "生命周期_阈值敏感性.csv", index=False, encoding="utf-8-sig")

# ============ 选品评分（K08，利润优先） ============
sku = b1.groupby(["platform", "product_base"], as_index=False).agg(
    GMV=("GMV", "sum"), 净GMV=("净GMV", "sum"), 退款=("退款", "sum"), 广告=("广告", "sum"),
    销量=("销量", "sum"), 退款件=("退款件", "sum"))
sku["退款率"] = np.where(sku.GMV > 0, sku.退款 / sku.GMV, 0)
sku["广告占比"] = np.where(sku.GMV > 0, sku.广告 / sku.GMV, 0)
cost = prod.drop_duplicates("product_base").set_index("product_base")["cost_cny"]
sku["净销量"] = sku.销量 - sku.退款件
sku["COGS"] = sku.净销量 * sku.product_base.map(cost)
sku["毛利"] = sku.净GMV - sku.COGS
sku["毛利率"] = np.where(sku.净GMV > 0, sku.毛利 / sku.净GMV, 0)
sku["品类"] = sku.product_base.map(cat)

last3 = b1[b1.月 >= "2026-09"].groupby(["platform", "product_base"])["净GMV"].sum()
pre3 = b1[(b1.月 >= "2026-06") & (b1.月 <= "2026-08")].groupby(["platform", "product_base"])["净GMV"].sum()
sku["近3月净GMV"] = sku.set_index(["platform", "product_base"]).index.map(last3).fillna(0)
sku["前3月净GMV"] = sku.set_index(["platform", "product_base"]).index.map(pre3).fillna(0)
sku["环比"] = np.where(sku.前3月净GMV > 0, (sku.近3月净GMV - sku.前3月净GMV) / sku.前3月净GMV, 0)

def pr(sr, asc=True):
    return sr.rank(pct=True, ascending=asc) * 100

W = {"规模": 0.15, "盈利": 0.40, "增长": 0.20, "质量": 0.15, "效率": 0.10}
sku["分_规模"] = pr(sku.净GMV) * W["规模"]
sku["分_盈利"] = pr(sku.毛利率) * W["盈利"]
sku["分_增长"] = pr(sku.环比) * W["增长"]
sku["分_质量"] = pr(sku.退款率, False) * W["质量"]
sku["分_效率"] = pr(sku.广告占比, False) * W["效率"]
sku["总分"] = (sku[["分_规模", "分_盈利", "分_增长", "分_质量", "分_效率"]].sum(axis=1)).round(1)
sku["评级"] = pd.cut(sku.总分, [0, 35, 50, 65, 80, 101],
                   labels=["清仓", "观察", "维持", "加码", "重点加码"], right=False)
sku["生命周期"] = sku.product_base.map(life.drop_duplicates("product_base").set_index("product_base")["生命周期"])
sku["周转天数"] = sku.product_base.map(turn.drop_duplicates("product_base").set_index("product_base")["周转天数"])
# 决策规则：评分 × 生命周期 × 库存
def decide(row):
    slow = pd.notna(row.周转天数) and row.周转天数 > 120
    if row.总分 < 50 and (row.生命周期 == "衰退期" or slow):
        return "清仓"
    if row.总分 < 50:
        return "观察"
    if row.总分 >= 80 and row.生命周期 != "衰退期":
        return "加码"
    return "维持"
sku["决策"] = sku.apply(decide, axis=1)
sku.round(4).to_csv(OUT / "选品评分卡.csv", index=False, encoding="utf-8-sig")
kpi["评分分布"] = sku.评级.value_counts().astype(int).to_dict()
kpi["决策分布"] = sku.决策.value_counts().astype(int).to_dict()
kpi["评分权重"] = W

# 权重敏感性
alt = []
for name, w in {"利润优先(现行)": W,
                "等权": {k: 0.2 for k in W},
                "增长优先": {"规模": 0.15, "盈利": 0.20, "增长": 0.40, "质量": 0.15, "效率": 0.10}}.items():
    sc = (pr(sku.净GMV) * w["规模"] + pr(sku.毛利率) * w["盈利"] + pr(sku.环比) * w["增长"]
          + pr(sku.退款率, False) * w["质量"] + pr(sku.广告占比, False) * w["效率"])
    alt.append({"方案": name, "TOP20": set(sku.assign(s=sc).nlargest(20, "s").index),
                "加码数": int((sc >= 80).sum()), "清仓数": int((sc < 35).sum()), "分数": sc})
base_s = alt[0]
for a in alt[1:]:
    rho = base_s["分数"].corr(a["分数"], method="spearman")
    kpi.setdefault("权重敏感性", []).append({
        "方案": a["方案"], "Spearman": round(float(rho), 3),
        "TOP20重合": len(base_s["TOP20"] & a["TOP20"]),
        "加码数变化": f"{base_s['加码数']}→{a['加码数']}", "清仓数变化": f"{base_s['清仓数']}→{a['清仓数']}"})

kpi["平台毛利率"] = {p: round(float(d.groupby("platform").apply(
    lambda x: (x["净GMV"].sum() - (x["净销量"] * x["product_base"].map(cost)).sum()) / x["净GMV"].sum(),
    include_groups=False).iloc[0]), 4) for p, d in b1.groupby("platform")}
kpi["平台品类"] = {f"{a}|{c}": round(float(v), 0) for (a, c), v in b.groupby(["platform", "品类"])["净GMV"].sum().items()}
json.dump(kpi, open(OUT / "kpi.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
print(json.dumps({k: kpi[k] for k in ["全期", "平台毛利率", "生命周期分布", "评分分布", "决策分布", "权重敏感性"]},
                 ensure_ascii=False, indent=1, default=str))
