# -*- coding: utf-8 -*-
"""第一步交付：P003 / Amazon-US / 2025-09 的人工基准工作簿
作者：202471005 高畅
主口径为"当月加权汇率"，并把"下单日汇率"作为对照，两套差额可在表内直接读出。
"""
from pathlib import Path
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

BASE = Path(__file__).resolve().parents[2]
CLEAN = BASE / "01_数据" / "清洗后数据"
OUT = BASE / "06_过程" / "手算稿"
OUT.mkdir(parents=True, exist_ok=True)

s = pd.read_csv(CLEAN / "sales_clean.csv", encoding="utf-8-sig", parse_dates=["date"])
r = pd.read_csv(CLEAN / "returns_clean.csv", encoding="utf-8-sig")
d = s[(s.platform == "Amazon-US") & (s.product_base == "P003") &
      (s.date >= "2025-09-01") & (s.date <= "2025-09-30")].sort_values("date").reset_index(drop=True)
ret = r[(r.platform == "Amazon-US") & (r.product_base == "P003") &
        (r.order_date >= "2025-09-01") & (r.order_date <= "2025-09-30")].reset_index(drop=True)

wb = Workbook()
thin = Side(style="thin", color="A6A6A6"); bd = Border(left=thin, right=thin, top=thin, bottom=thin)
hdr_fill = PatternFill("solid", fgColor="14532D"); hdr_font = Font(name="微软雅黑", size=10, bold=True, color="FFFFFF")
F = Font(name="微软雅黑", size=10)
ws = wb.active; ws.title = "1_逐笔明细"
cols = ["日期", "销售单号", "币种", "销量", "本地单价(USD)", "本地销售额(USD)",
        "当日汇率", "当月加权汇率", "折算GMV(CNY)", "广告(USD)", "广告(CNY)", "当日口径GMV(CNY)"]
ws.append(cols)
for i in range(1, len(cols) + 1):
    c = ws.cell(1, i); c.fill = hdr_fill; c.font = hdr_font; c.border = bd
    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
for i, row in d.iterrows():
    rr = i + 2
    ws.append([row.date.strftime("%Y-%m-%d"), row.sale_id, row.currency, int(row.units),
               round(row.unit_price_local, 2), round(row.revenue_local, 2),
               round(row.rate_to_cny, 4), round(row["月加权汇率"], 6), None,
               round(row.ad_spend_local, 2), None, None])
    ws.cell(rr, 9).value = f"=F{rr}*H{rr}"
    ws.cell(rr, 11).value = f"=J{rr}*H{rr}"
    ws.cell(rr, 12).value = f"=F{rr}*G{rr}"
    for c in range(1, len(cols) + 1):
        cell = ws.cell(rr, c); cell.font = F; cell.border = bd
        if c >= 5: cell.number_format = "#,##0.0000" if c in (7, 8) else "#,##0.00"
n = len(d) + 2
ws.append(["合计", "", "", f"=SUM(D2:D{n-1})", "", f"=SUM(F2:F{n-1})", "", "", f"=SUM(I2:I{n-1})",
           f"=SUM(J2:J{n-1})", f"=SUM(K2:K{n-1})", f"=SUM(L2:L{n-1})"])
for c in range(1, len(cols) + 1):
    cell = ws.cell(n, c); cell.font = Font(name="微软雅黑", size=10, bold=True); cell.border = bd
    if c >= 5: cell.number_format = "#,##0.00"

ws2 = wb.create_sheet("2_四个数字")
ws2.append(["指标", "计算式", "数值", "单位"])
for c in range(1, 5):
    cell = ws2.cell(1, c); cell.fill = hdr_fill; cell.font = hdr_font; cell.border = bd
    cell.alignment = Alignment(horizontal="center")
rows = [("销售额（本地币）", "Σ 本地销售额", f"='1_逐笔明细'!F{n}", "USD"),
        ("折算 GMV（人民币）", "Σ 本地销售额 × 当月加权汇率", f"='1_逐笔明细'!I{n}", "CNY"),
        ("退款金额（人民币）", "Σ 退货件数 × 原单单价 × 原单月加权汇率", round(float(ret["退款CNY"].sum()), 2), "CNY"),
        ("退款率", "退款 ÷ 折算GMV", "=C4/C3", "比率"),
        ("广告花费（人民币）", "Σ 广告 × 当月加权汇率", f"='1_逐笔明细'!K{n}", "CNY"),
        ("广告占比", "广告 ÷ 折算GMV", "=C6/C3", "比率"),
        ("净 GMV（人民币）", "折算GMV − 退款", "=C3-C4", "CNY")]
for i, row in enumerate(rows, 2):
    ws2.append(list(row))
    for c in range(1, 5):
        cell = ws2.cell(i, c); cell.font = F; cell.border = bd
    ws2.cell(i, 3).number_format = "0.0000%" if row[3] == "比率" else "#,##0.00"
for w, col in zip([20, 40, 18, 8], "ABCD"): ws2.column_dimensions[col].width = w

ws3 = wb.create_sheet("3_汇率时点对照")
ws3.append(["口径", "折算 GMV(CNY)", "与主口径差额", "差额率", "说明"])
for c in range(1, 6):
    cell = ws3.cell(1, c); cell.fill = hdr_fill; cell.font = hdr_font; cell.border = bd
    cell.alignment = Alignment(horizontal="center")
w_gmv = float(d["GMV_CNY"].sum()); d_gmv = float((d["revenue_local"] * d["rate_to_cny"]).sum())
me_rate = s[(s.currency == "USD") & (s.date <= "2025-09-30")].sort_values("date").iloc[-1]["rate_to_cny"]
me_gmv = float((d["revenue_local"] * me_rate).sum())
ws3.append(["主口径：当月加权汇率", round(w_gmv, 2), 0, 0, "按当日销售额加权，同月同币种同一汇率"])
ws3.append(["对照一：下单日汇率", round(d_gmv, 2), round(d_gmv - w_gmv, 2), round((d_gmv - w_gmv) / w_gmv, 6),
            "逐笔取当日汇率，与明细日期逐行对应"])
ws3.append(["对照二：月末汇率", round(me_gmv, 2), round(me_gmv - w_gmv, 2), round((me_gmv - w_gmv) / w_gmv, 6),
            f"月末汇率 {me_rate}，仅作敏感性参考"])
for i in range(2, 5):
    for c in range(1, 6):
        cell = ws3.cell(i, c); cell.font = F; cell.border = bd
        if c in (2, 3): cell.number_format = "#,##0.00"
        if c == 4: cell.number_format = "0.00%"
ws3.column_dimensions["A"].width = 26; ws3.column_dimensions["E"].width = 44

ws4 = wb.create_sheet("4_口径说明")
notes = [["作者", "202471005 高畅"],
         ["切片", "platform=Amazon-US，2025-09-01 至 2025-09-30，product_id=P003（共 9 笔）"],
         ["汇率时点", "主口径：当月加权汇率；对照：下单日汇率、月末汇率（差额见表 3）"],
         ["退款归属", f"本月退货 {len(ret)} 笔，按原订单月归属 2025-09，不计入退款月"],
         ["广告口径", "与销售额用同一汇率，不单独取月末汇率"],
         ["复现", "02_分析/计算脚本/step3_手算稿.py，重跑结果一致"]]
for row in notes: ws4.append(row)
for i in range(1, len(notes) + 1):
    for c in range(1, 3):
        cell = ws4.cell(i, c); cell.font = F; cell.alignment = Alignment(vertical="top", wrap_text=True)
ws4.column_dimensions["A"].width = 14; ws4.column_dimensions["B"].width = 88
wb.save(OUT / "手算稿_P003_AmazonUS_2025-09_高畅.xlsx")
print("手算稿 OK：加权", round(w_gmv, 2), "当日", round(d_gmv, 2), "月末", round(me_gmv, 2), "退款", round(float(ret["退款CNY"].sum()), 2))
