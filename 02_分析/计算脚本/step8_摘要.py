# -*- coding: utf-8 -*-
"""生成一页纸摘要（A4 单页）＋ 05_演示 视频稿
作者：202471005 高畅
"""
import json
from pathlib import Path
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

B = Path(__file__).resolve().parents[2]
k = json.load(open(B / "02_分析/中间结果/kpi.json", encoding="utf-8"))
v1 = k["全期"]
SONG, HEI = "宋体", "黑体"

doc = Document()
s = doc.sections[0]
s.page_height, s.page_width = Cm(29.7), Cm(21.0)
s.top_margin = Cm(1.6); s.bottom_margin = Cm(1.4); s.left_margin = Cm(1.8); s.right_margin = Cm(1.8)
st = doc.styles["Normal"]; st.font.name = SONG; st.font.size = Pt(9.5)
st.element.rPr.rFonts.set(qn("w:eastAsia"), SONG)

def run(p, t, size=9.5, name=SONG, bold=False):
    r = p.add_run(t); r.font.name = name; r.font.size = Pt(size); r.bold = bold
    r._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    return r

def para(parts, size=9.5, indent=False, after=2, spacing=1.16, align=None):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0); p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = spacing
    if indent: p.paragraph_format.first_line_indent = Pt(size * 2)
    if align is not None: p.alignment = align
    if isinstance(parts, str): parts = [(parts, False)]
    if parts and isinstance(parts[0], str): parts = [(t, False) for t in parts]
    for t, b in parts: run(p, t, size, HEI if b else SONG, b)
    return p

def block(title, parts):
    para([(title, True)], 10, False, 1, 1.18)
    para(parts, 9.3, True, 4, 1.18)

para([("一页纸摘要", True)], 16, align=WD_ALIGN_PARAGRAPH.CENTER, after=2, spacing=1.0)
para(["跨境电商选品与商品生命周期分析助手　｜　题目 G　｜　202471005　高畅　｜　24级电商（商务智能方向）班"],
     9, align=WD_ALIGN_PARAGRAPH.CENTER, after=6, spacing=1.0)

block("【问题】",
      "澜途出海同时经营 Amazon-US、Shopee-SG、TikTokShop-UK，三种结算币种，管理层面对一张“销售额一路上涨”的报表，"
      "却回答不了三个问题：利润为什么没跟上、爆款为什么速生速死、同款异码到底哪个 SKU 赚钱。"
      "待答：① 哪些商品值得加码；② 哪些该清仓；③ 广告预算应投到哪个平台与品类。")

block("【方法】",
      f"① 口径先行：汇率用当月加权（销售额加权）折算，另算下单日、月末两套口径做对照；退款冲减原订单下单月；"
      f"同款异码按“名称一致＋成本差≤5%＋标价差≤5%”判定（仅 P005B→P005 合并）。"
      f"② 人工基准：取 P003 / Amazon-US / 2025-09 的 9 笔订单逐笔核算，得销售额 5,731.31 USD、折算 GMV 41,118.85 元、"
      f"退款 851.60 元（2.0710%）、广告 4,322.73 元（10.5124%），与脚本、看板三方对账。"
      f"③ 指标与模型：8 个指标覆盖规模/盈利/增长/质量/效率；生命周期用“归一化销量斜率＋峰值保有率”分三档"
      f"（60 个 SKU 为成长 9 / 成熟 38 / 衰退 13，按平台展开为 180 个组合）；评分卡按利润优先赋权 15/40/20/15/10；"
      f"决策规则为“评分×生命周期×库存周转”。④ 呈现：单文件 HTML 看板（2,700 行事实表、四类筛选联动、可导出切片）＋ 6 张图＋ 9 步脚本。")

block("【关键发现】",
      f"1. 三平台规模几乎相同（GMV 446.7 / 442.9 / 449.0 万元，差 1.4%），差距全在双重损耗：净额率 Shopee 96.72% > Amazon 96.33% > "
      f"TikTok 95.95%，TikTok 广告占比 7.69%、退款率 4.05% 均为最高。"
      f"2. “成熟期为主”稳健（三档阈值下均约 2/3），但成长与衰退的具体名单对阈值敏感（成长 18 / 9 / 2）。"
      f"3. 退款不集中：退款额前 5 名仅覆盖 11.55%，“抓大户”治理失效。"
      f"4. 广告不是增长杠杆：SKU 广告占比与近 3 月环比 Spearman ρ=-0.022；“广告越多增长越快”被推翻。"
      f"5. 头部稳健、边缘敏感：换等权/增长优先权重后排名相关 0.894 / 0.856，TOP20 重合 15/20。")

block("【建议】",
      "① 加码 9 个组合（净 GMV 合计 123.7 万元，占 9.6%），其中 P002 在 Amazon 与 TikTok 均为平台第一（88.7 / 87.8），"
      "是唯一三平台同时入选的商品，可作统一主推款；P046 跨 Amazon 与 TikTok 同时入选。"
      "② 清仓 25 个组合，释放在手库存 3,446 件，全部满足“衰退或周转>120 天”；其中 P006、P040 属高周转而非衰退，"
      "应以折扣去库存为主。③ 把 TikTok 约 30% 广告预算迁往 Shopee，品类优先补健身器材与厨房小电（Shopee 净 GMV 96.5 / 80.0 万元，退款率低于平台均值）。"
      "④ 治理重心从“抓退款大户”改为按退款原因与平台规则治理；⑤ 每季度按滚动 3 个月重算生命周期，防止边缘名单漂移。")

block("【限制】",
      "库存快照仅覆盖 40 个 SKU（P041—P060 缺失），周转天数对这 20 个商品不可算；成本仅含 CIF，缺物流、仓储、佣金与退货处理费，"
      "毛利率整体偏高（59.6%），只做平台横向比较，不与行业对标；增量期（2026-12—2027-02）退货未回传，v2 退款率下降是分母扩大所致，不代表改善；"
      "生命周期阈值为经验值，只主张“成熟为主”，不主张单个 SKU 阶段标签绝对可靠。")

p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(3); p.paragraph_format.space_after = Pt(0)
p.add_run().add_picture(str(B / "图表/图1_三平台GMV与净GMV对比.png"), width=Cm(9.0))
para("图　三平台 GMV 与净 GMV（2025-06—2026-11，当月加权汇率；右列为退款率）", 8, align=WD_ALIGN_PARAGRAPH.CENTER, after=0, spacing=1.0)

out = B / "04_报告/一页纸摘要.docx"
out.parent.mkdir(parents=True, exist_ok=True)
doc.save(out)
print("摘要已生成")
