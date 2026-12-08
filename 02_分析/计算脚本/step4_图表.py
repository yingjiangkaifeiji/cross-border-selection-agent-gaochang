# -*- coding: utf-8 -*-
"""题目 G 可视化：6 张图（图N_图名.png）
作者：202471005 高畅
所有金额为当月加权汇率折算的人民币口径；退款归原订单下单月。
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import matplotlib.font_manager as fm

BASE = Path(__file__).resolve().parents[2]
MID = BASE / "02_分析" / "中间结果"
OUT = BASE / "图表"
OUT.mkdir(exist_ok=True)
CLEAN = BASE / "01_数据" / "清洗后数据"

for cand in ["Noto Sans CJK SC", "Noto Serif CJK SC", "AR PL UKai CN"]:
    try:
        fm.findfont(fm.FontProperties(family=cand), fallback_to_default=False)
        plt.rcParams["font.family"] = cand; break
    except Exception:
        continue
plt.rcParams["axes.unicode_minus"] = False
INK, GRID = "#1F2933", "#D8DEE4"
TEAL, AMBER, SLATE, PLUM = "#0F766E", "#B45309", "#475569", "#7E22CE"
PALETTE = [TEAL, AMBER, SLATE]

plat = pd.read_csv(MID / "汇总_平台.csv", encoding="utf-8-sig")
life = pd.read_csv(MID / "生命周期.csv", encoding="utf-8-sig")
sku = pd.read_csv(MID / "选品评分卡.csv", encoding="utf-8-sig")
mon = pd.read_csv(MID / "汇总_月度.csv", encoding="utf-8-sig")
pc = pd.read_csv(MID / "汇总_平台品类月.csv", encoding="utf-8-sig")

def style(ax):
    for s in ["top", "right"]: ax.spines[s].set_visible(False)
    for s in ["left", "bottom"]: ax.spines[s].set_color(GRID)
    ax.tick_params(colors=INK, labelsize=9)
    ax.yaxis.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True)

wan = FuncFormatter(lambda v, _: f"{v/1e4:,.0f}")

# 图1 三平台 GMV 与净 GMV（横向棒棒糖式对比）
fig, ax = plt.subplots(figsize=(9.2, 4.4), dpi=200)
y = np.arange(len(plat)); h = 0.34
ax.barh(y + h/2, plat.GMV / 1e4, height=h, color=TEAL, label="GMV（万元）")
ax.barh(y - h/2, plat.净GMV / 1e4, height=h, color=AMBER, label="净 GMV（万元，扣退款）")
for i, (g, ng) in enumerate(zip(plat.GMV / 1e4, plat.净GMV / 1e4)):
    ax.text(g + 4, i + h/2, f"{g:,.1f}", va="center", fontsize=8, color=INK)
    ax.text(ng + 4, i - h/2, f"{ng:,.1f}", va="center", fontsize=8, color=INK)
ax.set_yticks(y); ax.set_yticklabels(plat.platform)
ax.set_xlabel("人民币万元（当月加权汇率折算）", fontsize=9, color=INK)
ax.set_title("图1　三平台 GMV 与净 GMV 对比（2025-06—2026-11）", fontsize=11, color=INK, pad=10)
xr = max(plat.GMV / 1e4) * 1.26
for i, (g_, r_) in enumerate(zip(plat.GMV, plat.退款)):
    ax.text(xr, i, f"退款率 {r_/g_:.2%}", va="center", ha="left", fontsize=8, color=SLATE)
ax.set_xlim(0, max(plat.GMV / 1e4) * 1.42); style(ax)
ax.legend(frameon=False, fontsize=8.5, ncol=2, loc="lower center", bbox_to_anchor=(0.5, -0.30))
fig.text(0.01, 0.01, "注：金额为当月加权汇率折算，退款按原订单下单月冲减。支持结论 I1：规模接近，差别在退款与广告。",
         fontsize=7.5, color=SLATE)
fig.tight_layout(rect=[0, 0.10, 1, 1]); fig.savefig(OUT / "图1_三平台GMV与净GMV对比.png", bbox_inches="tight"); plt.close(fig)

# 图2 生命周期阶段分布（环形 + SKU 数）
fig, ax = plt.subplots(figsize=(8.4, 4.6), dpi=200)
cnt = life["生命周期"].value_counts()
order = [k for k in ["成长期", "成熟期", "衰退期"] if k in cnt.index]
vals = [cnt[k] for k in order]; colors = [TEAL, SLATE, AMBER][:len(order)]
wedges, _ = ax.pie(vals, colors=colors, startangle=90, counterclock=False,
                   wedgeprops=dict(width=0.42, edgecolor="white", linewidth=2))
ax.text(0, 0.08, f"{sum(vals)}", ha="center", va="center", fontsize=20, color=INK, weight="bold")
ax.text(0, -0.14, "个 SKU", ha="center", va="center", fontsize=8.5, color=SLATE)
for w, k, v in zip(wedges, order, vals):
    ang = (w.theta1 + w.theta2) / 2
    cx, cy = np.cos(np.deg2rad(ang)), np.sin(np.deg2rad(ang))
    ax.annotate(f"{k}　{v} 个（{v/sum(vals):.0%}）",
                xy=(cx * 1.16, cy * 1.16), ha="left" if cx >= 0 else "right",
                va="center", fontsize=9, color=INK)
ax.set_title("图2　商品生命周期阶段分布（斜率＋峰值保有率法）", fontsize=11, color=INK, pad=8)
fig.text(0.01, 0.01, "注：斜率阈值 ±2%、保有率 55%/40%；阈值敏感性见图注与附表。支持结论 I2：多数组合已进入成熟期，成长端供给偏薄。",
         fontsize=7.5, color=SLATE)
fig.tight_layout(rect=[0, 0.05, 1, 1]); fig.savefig(OUT / "图2_生命周期阶段分布.png", bbox_inches="tight"); plt.close(fig)

# 图3 退款率与广告占比（哑铃图）
fig, ax = plt.subplots(figsize=(9.0, 4.2), dpi=200)
p3 = plat.sort_values("退款率")
yy = np.arange(len(p3))
ax.hlines(yy, p3.退款率 * 100, p3.广告占比 * 100, color=GRID, lw=4, zorder=1)
ax.scatter(p3.退款率 * 100, yy, s=110, color=AMBER, label="退款率（%）", zorder=3)
ax.scatter(p3.广告占比 * 100, yy, s=110, color=TEAL, label="广告占比（%）", zorder=3)
for i, (a, b) in enumerate(zip(p3.退款率 * 100, p3.广告占比 * 100)):
    ax.text(b + 0.16, i, f"{b:.2f}%", va="center", fontsize=8.5, color=TEAL)
    ax.text(a - 0.16, i, f"{a:.2f}%", va="center", ha="right", fontsize=8.5, color=AMBER)
ax.set_yticks(yy); ax.set_yticklabels(p3.platform)
ax.set_xlabel("占 GMV 比例（%），当月加权汇率口径", fontsize=9, color=INK)
ax.set_title("图3　三平台退款率与广告占比对比", fontsize=11, color=INK, pad=8)
ax.set_xlim(min(p3.退款率.min(), p3.广告占比.min()) * 100 - 0.8, max(p3.退款率.max(), p3.广告占比.max()) * 100 + 0.8)
style(ax); ax.legend(frameon=False, fontsize=8.5, ncol=2, loc="lower right")
fig.text(0.01, 0.01, "注：两率同轴对比，点间距越大说明“广告投入与退款损耗”越不匹配。支持结论 I4：TikTok 广告最高而退款率并非最低。",
         fontsize=7.5, color=SLATE)
fig.tight_layout(rect=[0, 0.04, 1, 1]); fig.savefig(OUT / "图3_退款率与广告占比对比.png", bbox_inches="tight"); plt.close(fig)

# 图4 月度净 GMV 与退款率（面积 + 折线）
fig, ax = plt.subplots(figsize=(10.2, 4.2), dpi=200)
mon = mon.sort_values("月")
ax.fill_between(range(len(mon)), mon.净GMV / 1e4, color=TEAL, alpha=0.18)
ax.plot(range(len(mon)), mon.净GMV / 1e4, color=TEAL, lw=1.8, label="净 GMV（万元）")
ax.set_xticks(range(len(mon))); ax.set_xticklabels(mon.月, rotation=45, ha="right", fontsize=7.5)
ax.set_ylabel("净 GMV（万元）", fontsize=9, color=INK); style(ax)
ax2 = ax.twinx()
ax2.plot(range(len(mon)), mon.退款率 * 100, color=AMBER, lw=1.6, marker="o", ms=3.2, label="退款率（%）")
ax2.set_ylabel("退款率（%）", fontsize=9, color=AMBER); ax2.tick_params(colors=AMBER, labelsize=8)
ax2.spines["top"].set_visible(False)
ax.set_title("图4　月度净 GMV 与退款率走势（2025-06—2026-11）", fontsize=11, color=INK, pad=10)
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, frameon=False, fontsize=8, loc="upper left")
fig.text(0.01, 0.01, "注：退款按原订单下单月冲减，故退款率与净额同月匹配。支持结论 I3：单月退款率波动大于趋势变化，需看滚动值。",
         fontsize=7.5, color=SLATE)
fig.tight_layout(rect=[0, 0.05, 1, 1]); fig.savefig(OUT / "图4_月度GMV与退款率走势.png", bbox_inches="tight"); plt.close(fig)

# 图5 选品决策矩阵（四象限散点）
fig, ax = plt.subplots(figsize=(8.4, 5.0), dpi=200)
colmap = {"加码": TEAL, "维持": SLATE, "观察": "#94A3B8", "清仓": AMBER}
for dec, d_ in sku.groupby("决策"):
    ax.scatter(d_.总分, d_.毛利率 * 100, s=np.clip(d_.净GMV / 3000, 12, 180),
               alpha=0.75, color=colmap.get(dec, SLATE), label=f"{dec}（{len(d_)}）", edgecolors="white", lw=0.5)
ax.axvline(65, color=PLUM, ls="--", lw=1); ax.axvline(50, color=GRID, ls=":", lw=1)
ax.axhline(55, color=GRID, ls=":", lw=1)
ax.text(66, ax.get_ylim()[1] * 0.97, "评分 65 分界线", fontsize=7.5, color=PLUM, va="top")
ax.set_xlabel("选品总分（利润优先权重）", fontsize=9, color=INK)
ax.set_ylabel("毛利率（%）", fontsize=9, color=INK)
ax.set_title("图5　选品决策矩阵：评分 × 毛利率 × 净 GMV", fontsize=11, color=INK, pad=10)
style(ax); ax.legend(frameon=False, fontsize=8, loc="lower right")
fig.text(0.01, 0.01, "注：气泡面积表示净 GMV；颜色为决策建议。支持结论 I5：高毛利不等于高评分，需与增长、退款联动判断。",
         fontsize=7.5, color=SLATE)
fig.tight_layout(rect=[0, 0.04, 1, 1]); fig.savefig(OUT / "图5_选品决策矩阵.png", bbox_inches="tight"); plt.close(fig)

# 图6 平台×品类 净 GMV 热力图
piv = pc.pivot_table(index="品类", columns="platform", values="净GMV", aggfunc="sum").fillna(0) / 1e4
fig, ax = plt.subplots(figsize=(8.0, 4.4), dpi=200)
im = ax.imshow(piv.values, cmap="YlGnBu", aspect="auto")
ax.set_xticks(range(len(piv.columns))); ax.set_xticklabels(piv.columns, fontsize=8.5)
ax.set_yticks(range(len(piv.index))); ax.set_yticklabels(piv.index, fontsize=8.5)
vmax = piv.values.max()
for i in range(piv.shape[0]):
    for j in range(piv.shape[1]):
        v = piv.values[i, j]
        ax.text(j, i, f"{v:,.0f}", ha="center", va="center", fontsize=8,
                color="white" if v > vmax * 0.6 else INK)
cb = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02); cb.set_label("净 GMV（万元）", fontsize=8)
cb.ax.tick_params(labelsize=7.5)
ax.set_title("图6　平台 × 品类 净 GMV 热力图", fontsize=11, color=INK, pad=10)
fig.text(0.01, 0.01, "注：空白格为平台未经营该品类；数值为 18 个月累计。支持结论 I4：预算应流向“净额高且退款低”的格子。",
         fontsize=7.5, color=SLATE)
fig.tight_layout(rect=[0, 0.05, 1, 1]); fig.savefig(OUT / "图6_平台品类净GMV热力图.png", bbox_inches="tight"); plt.close(fig)
print("6 张图已输出：", [p.name for p in sorted(OUT.glob("图*.png"))])
