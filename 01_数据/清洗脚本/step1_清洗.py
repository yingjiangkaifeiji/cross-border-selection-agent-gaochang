# -*- coding: utf-8 -*-
"""题目G 第一步：数据装载与清洗
作者：202471005 高畅
设计要点：
  1) 汇率不做任何"最新汇率"替代，一律按 (date, currency) 精确匹配，缺失单独记录；
  2) 退货保留"原订单日"和"退款日"两个时间锚点，后续两套口径都能算；
  3) 0 销量记录不删除，只打标（断货/无需求/漏记），避免把断货当需求消失；
  4) 疑似同款异码先量化打分再决定合并，不凭名称感觉。
输出：01_数据/清洗后数据/*.csv + 清洗体检表.csv + 清洗日志.json
"""
import json
from pathlib import Path
import pandas as pd
import numpy as np

BASE = Path(__file__).resolve().parents[2]
RAW = BASE / "01_数据" / "原始数据"
OUT = BASE / "01_数据" / "清洗后数据"
OUT.mkdir(parents=True, exist_ok=True)

def load(name, folder=RAW):
    return pd.read_csv(folder / name, encoding="utf-8-sig", dtype={"sale_id": str, "return_id": str, "product_id": str})

check = []   # 体检表：项目/数值/说明

# ---------- 1. 装载 ----------
prod = load("products.csv")
sales = load("sales_daily.csv")
fx = load("fx_rates.csv", RAW)
inv = load("inventory.csv")
ret = load("returns.csv")
sales_ext = load("sales_daily_tiktok_ext.csv", RAW / "增量")
fx_ext = load("fx_rates_ext.csv", RAW / "增量")

for n, d in [("products", prod), ("sales_daily", sales), ("fx_rates", fx), ("inventory", inv), ("returns", ret),
             ("sales_ext", sales_ext), ("fx_ext", fx_ext)]:
    check.append([n, len(d), "原始行数"])

sales["date"] = pd.to_datetime(sales["date"])
sales_ext["date"] = pd.to_datetime(sales_ext["date"])
fx["date"] = pd.to_datetime(fx["date"])
fx_ext["date"] = pd.to_datetime(fx_ext["date"])
inv["snapshot_date"] = pd.to_datetime(inv["snapshot_date"])
ret["order_date"] = pd.to_datetime(ret["order_date"])
ret["return_date"] = pd.to_datetime(ret["return_date"])
prod["launch_date"] = pd.to_datetime(prod["launch_date"])

# ---------- 2. 主键与关联校验 ----------
dup_sales = sales["sale_id"].duplicated().sum()
dup_ext = sales_ext["sale_id"].duplicated().sum()
check.append(["sale_id 重复数", int(dup_sales + dup_ext), "主键唯一性校验"])

sales_all = pd.concat([sales, sales_ext], ignore_index=True).drop_duplicates("sale_id", keep="first")
check.append(["合并增量后行数", len(sales_all), "去重后"])

orphan_ret = (~ret["sale_id"].isin(sales_all["sale_id"])).sum()
check.append(["退货无法关联销售", int(orphan_ret), "应为 0，任取一条退货须能找到原单"])

# ---------- 3. 汇率匹配（逐日、逐币种） ----------
fx_all = pd.concat([fx, fx_ext], ignore_index=True).drop_duplicates(["date", "currency"], keep="last")
sales_all = sales_all.merge(fx_all, on=["date", "currency"], how="left")
miss_rate = sales_all["rate_to_cny"].isna().sum()
check.append(["汇率未匹配行", int(miss_rate), "按 date+currency 精确匹配，缺失不回填"])

# 汇率覆盖诊断：每个平台/币种在销售期内的缺失日期数
span = pd.date_range(sales_all["date"].min(), sales_all["date"].max(), freq="D")
cover = []
for cur in sales_all["currency"].unique():
    have = set(fx_all.loc[fx_all.currency == cur, "date"])
    cover.append([cur, len(span), len([d for d in span if d in have]), len([d for d in span if d not in have])])
cover = pd.DataFrame(cover, columns=["currency", "日历天数", "有汇率天数", "缺口天数"])
cover.to_csv(OUT / "币种汇率覆盖.csv", index=False, encoding="utf-8-sig")

# ---------- 4. 汇率时点标记：当月加权 ----------
# 定义：某币种某月的加权汇率 = Σ(当日该币种销售额 × 当日汇率) / Σ(当日该币种销售额)
def monthly_weighted_rate(df):
    d = df.dropna(subset=["rate_to_cny"]).copy()
    d["本地额"] = d["revenue_local"].clip(lower=0)
    d["月"] = d["date"].dt.to_period("M").astype(str)
    g = d.groupby(["currency", "月"]).apply(
        lambda x: (x["本地额"] * x["rate_to_cny"]).sum() / x["本地额"].sum() if x["本地额"].sum() > 0 else np.nan,
        include_groups=False).reset_index(name="月加权汇率")
    return g

mrate = monthly_weighted_rate(sales_all)
sales_all["月"] = sales_all["date"].dt.to_period("M").astype(str)
sales_all = sales_all.merge(mrate, on=["currency", "月"], how="left")
sales_all["rate_used"] = sales_all["月加权汇率"].fillna(sales_all["rate_to_cny"])
check.append(["月加权汇率缺失行", int(sales_all["rate_used"].isna().sum()), "回退当日汇率后仍缺失"])

# ---------- 5. 0 销量标记（断货 / 无需求 / 漏记） ----------
inv_sorted = inv.sort_values("snapshot_date")
def stock_at(pid, day):
    s = inv_sorted[(inv_sorted.product_id == pid) & (inv_sorted.snapshot_date <= day)]
    if s.empty:
        return None, None
    last = s.iloc[-1]
    return float(last.on_hand), float(last.in_transit)

zero = sales_all[sales_all["units"] == 0].copy()
flags = []
for _, r in zero.iterrows():
    oh, it = stock_at(r.product_id, r.date)
    if oh is None:
        tag = "无库存快照"
    elif oh <= 0 and (it == 0 or np.isnan(it)):
        tag = "断货"
    elif r.ad_spend_local > 0:
        tag = "有投放未转化"
    else:
        tag = "上架未起量"
    flags.append(tag)
zero["零销标记"] = flags
sales_all["零销标记"] = ""
sales_all.loc[zero.index, "零销标记"] = flags
zero.groupby("零销标记").size().rename("条数").reset_index().to_csv(OUT / "零销量分类.csv", index=False, encoding="utf-8-sig")
check.append(["0 销量记录", len(zero), "保留并打标，不参与需求计算但计入供给诊断"])

# ---------- 6. 疑似同款异码（量化判定） ----------
p = prod.copy()
p["名称键"] = p.product_name.str.strip()
pairs = []
for i in range(len(p)):
    for j in range(i + 1, len(p)):
        a, b = p.iloc[i], p.iloc[j]
        if a.category != b.category:
            continue
        name_same = a.名称键 == b.名称键
        cost_gap = abs(a.cost_cny - b.cost_cny) / max(a.cost_cny, 1)
        price_gap = abs(a.list_price_cny - b.list_price_cny) / max(a.list_price_cny, 1)
        if name_same and cost_gap <= 0.05 and price_gap <= 0.05:
            pairs.append({"编码A": a.product_id, "编码B": b.product_id, "品类": a.category,
                          "成本差%": round(cost_gap * 100, 2), "标价差%": round(price_gap * 100, 2),
                          "名称": a.product_name, "判定": "同款异码-合并"})
pairs = pd.DataFrame(pairs)
pairs.to_csv(OUT / "同款异码判定.csv", index=False, encoding="utf-8-sig")
check.append(["疑似同款异码对", len(pairs), "名称一致且成本、标价差均≤5%"])

mapping = {}
if len(pairs):
    for _, r in pairs.iterrows():
        mapping[r["编码B"]] = r["编码A"]
sales_all["product_base"] = sales_all["product_id"].map(lambda x: mapping.get(x, x))
sales_all["原编码"] = sales_all["product_id"]
check.append(["合并到主编码的记录", int((sales_all.product_id != sales_all.product_base).sum()), "保留原编码列"])

# ---------- 7. 退款双口径 ----------
ret2 = ret.merge(sales_all[["sale_id", "platform", "product_base", "date", "rate_used", "currency", "unit_price_local"]],
                 on="sale_id", how="left", suffixes=("", "_o"))
ret2["订单月"] = ret2["order_date"].dt.to_period("M").astype(str)
ret2["退款月"] = ret2["return_date"].dt.to_period("M").astype(str)
ret2["退款CNY"] = ret2["units"] * ret2["unit_price_local"] * ret2["rate_used"]
# 若 unit_price_local 缺失则回退：用原单单价
# 单价一律取原订单单价（退货表本身不含价格）
ret2["退款CNY"] = ret2["units"] * ret2["unit_price_local"] * ret2["rate_used"]
check.append(["退款金额合计(万元)", round(ret2["退款CNY"].sum() / 1e4, 2), "按原订单月加权汇率折算"])

# ---------- 8. 落盘 ----------
sales_all["GMV_CNY"] = sales_all["revenue_local"] * sales_all["rate_used"]
sales_all["广告CNY"] = sales_all["ad_spend_local"] * sales_all["rate_used"]
cols = ["sale_id", "date", "platform", "product_id", "product_base", "原编码", "currency", "units",
        "unit_price_local", "revenue_local", "ad_spend_local", "rate_to_cny", "月加权汇率", "rate_used",
        "GMV_CNY", "广告CNY", "零销标记", "月"]
sales_all[cols].to_csv(OUT / "sales_clean.csv", index=False, encoding="utf-8-sig")
prod.to_csv(OUT / "products_clean.csv", index=False, encoding="utf-8-sig")
fx_all.to_csv(OUT / "fx_clean.csv", index=False, encoding="utf-8-sig")
inv.to_csv(OUT / "inventory_clean.csv", index=False, encoding="utf-8-sig")
ret2.to_csv(OUT / "returns_clean.csv", index=False, encoding="utf-8-sig")

pd.DataFrame(check, columns=["检查项", "数值", "说明"]).to_csv(OUT / "清洗体检表.csv", index=False, encoding="utf-8-sig")
json.dump({"作者": "202471005 高畅", "校验": check,
           "清洗后行数": len(sales_all), "同款映射": mapping},
          open(OUT / "清洗日志.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("清洗完成", len(sales_all), "行；同款映射", mapping, "；退款", round(ret2['退款CNY'].sum()/1e4,2), "万元")
