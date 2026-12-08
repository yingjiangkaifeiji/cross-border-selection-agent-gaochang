# -*- coding: utf-8 -*-
"""生成分析报告 docx（五段式 + 封面 + 目录 + 附录）
作者：202471005 高畅
"""
import json, os
from pathlib import Path
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL, WD_ROW_HEIGHT_RULE
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

B = Path(__file__).resolve().parents[2]
OUT = B / "04_报告"
k = json.load(open(B / "02_分析/中间结果/kpi.json", encoding="utf-8"))
v1, v2 = k["全期"], k["含增量"]
P = k["平台"]
SONG, HEI = "宋体", "黑体"
TOC_PAGES = {}
tp = B / "02_分析/中间结果/目录页码.json"
if tp.exists():
    TOC_PAGES = json.load(open(tp, encoding="utf-8"))

doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
sec.top_margin = Cm(2.3); sec.bottom_margin = Cm(2.3)
sec.left_margin = Cm(3.0); sec.right_margin = Cm(3.0)
st = doc.styles["Normal"]; st.font.name = SONG; st.font.size = Pt(12)
st.element.rPr.rFonts.set(qn("w:eastAsia"), SONG)

def setf(run, name, size, bold=False):
    run.font.name = name; run.font.size = Pt(size); run.bold = bold
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)

def para(text, size=12, name=SONG, bold=False, indent=True, align=None, spacing=1.36, before=0, after=0):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = spacing; pf.space_before = Pt(before); pf.space_after = Pt(after)
    if indent: pf.first_line_indent = Pt(size * 2)
    if align is not None: p.alignment = align
    setf(p.add_run(text), name, size, bold)
    return p

def h1(text, no="", sub=None):
    p = doc.add_paragraph(); pf = p.paragraph_format
    pf.space_before = Pt(9); pf.space_after = Pt(3); pf.line_spacing = 1.36
    pf.keep_with_next = True
    if no: setf(p.add_run(no + "　"), HEI, 14, True)
    setf(p.add_run(text), HEI, 14, True)
    if sub:
        p.add_run().add_break()
        setf(p.add_run(sub), HEI, 12, True)

def h2(text):
    p = doc.add_paragraph(); pf = p.paragraph_format
    pf.space_before = Pt(5); pf.space_after = Pt(2); pf.line_spacing = 1.36
    pf.keep_with_next = True
    setf(p.add_run(text), HEI, 12, True)

def h3(text):
    p = doc.add_paragraph(); pf = p.paragraph_format
    pf.space_before = Pt(3); pf.space_after = Pt(1); pf.line_spacing = 1.36
    pf.keep_with_next = True
    pf.first_line_indent = Pt(24)
    setf(p.add_run(text), SONG, 12, True)

def table(headers, rows, widths=None, size=9, caption=None):
    if caption:
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(4); p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.keep_with_next = True
        setf(p.add_run(caption), SONG, 9, True)
    t = doc.add_table(rows=1, cols=len(headers)); t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.style = "Table Grid"
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]; c.text = ""
        pp = c.paragraphs[0]; pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pp.paragraph_format.line_spacing = 1.0
        setf(pp.add_run(h), HEI, size, True)
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            pp = cells[i].paragraphs[0]
            pp.alignment = WD_ALIGN_PARAGRAPH.CENTER if i else WD_ALIGN_PARAGRAPH.LEFT
            pp.paragraph_format.line_spacing = 1.0
            setf(pp.add_run(str(v)), SONG, size)
    if widths:
        for i, w in enumerate(widths):
            for r in t.rows: r.cells[i].width = Cm(w)
    return t

def figure(name, caption, width=9.4):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4); p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(B / "图表" / name), width=Cm(width))
    c = doc.add_paragraph(); c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.paragraph_format.space_after = Pt(6); c.paragraph_format.line_spacing = 1.1
    setf(c.add_run(caption), SONG, 9)

# ================= 封面 =================
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(10)
p.add_run().add_picture(str(OUT / "assets/校名.jpeg"), width=Cm(11.2))
para("2026— 2027学年（1）学期", 14, HEI, False, False, WD_ALIGN_PARAGRAPH.CENTER, 1.45, 0, 16)
para("大作业名称：题目G　跨境电商选品与商品生命周期分析助手", 14, HEI, True, False, WD_ALIGN_PARAGRAPH.CENTER, 1.45, 0, 24)

it = doc.add_table(rows=0, cols=2); it.alignment = WD_TABLE_ALIGNMENT.CENTER; it.autofit = False
for label, val in [("姓　　名", "高畅"), ("年　　级", "24级"), ("专业班级", "24级电商（商务智能方向）班"),
                   ("学　　号", "202471005"), ("指导教师", "孙智广")]:
    cells = it.add_row().cells
    cells[0].width = Cm(4.2); cells[1].width = Cm(9.0)
    pp = cells[0].paragraphs[0]; pp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    pp.paragraph_format.space_before = Pt(0); pp.paragraph_format.space_after = Pt(0)
    pp.paragraph_format.line_spacing = 1.65
    setf(pp.add_run(f"{label}："), HEI, 14)
    pp2 = cells[1].paragraphs[0]; pp2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pp2.paragraph_format.space_before = Pt(0); pp2.paragraph_format.space_after = Pt(0)
    pp2.paragraph_format.line_spacing = 1.65
    r = pp2.add_run(val); setf(r, HEI, 14); r.underline = True

p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(20); p.paragraph_format.line_spacing = 1.0
for r in p.runs: pass
p.add_run("").font.size = Pt(10)

W4 = [5.2, 2.8, 2.4, 2.6]
tbl = doc.add_table(rows=0, cols=4); tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
tbl.style = "Table Grid"; tbl.autofit = False
for i, w in enumerate(W4): tbl.columns[i].width = Cm(w)

def cellwrite(c, text, size=11, bold=False, name=SONG):
    c.text = ""
    c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    pp = c.paragraphs[0]; pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pp.paragraph_format.space_before = Pt(1); pp.paragraph_format.space_after = Pt(1)
    pp.paragraph_format.line_spacing = 1.05
    setf(pp.add_run(text), name, size, bold)

r0 = tbl.add_row()
for i, h in enumerate(["评分标准", "各项标准满分", "学生得分", "总分"]):
    r0.cells[i].width = Cm(W4[i]); cellwrite(r0.cells[i], h, 11, True, HEI)
r0.height = Cm(1.0)

for name, full in [("数据/文档预处理", "15"), ("规则/口径设计", "15"), ("应用实现与调优", "25"),
                   ("评测与分析", "20"), ("报告结构与表达", "15"), ("创新性与业务价值", "10")]:
    rr = tbl.add_row(); rr.height = Cm(1.0)
    for i, v in enumerate([name, full, "", ""]):
        rr.cells[i].width = Cm(W4[i]); cellwrite(rr.cells[i], v)
tbl.cell(1, 3).merge(tbl.cell(6, 3))

rr = tbl.add_row(); rr.height = Cm(2.6)
cellwrite(rr.cells[0], "备注")
cellwrite(rr.cells[1], "如有大段抄袭\n或雷同文章均\n为不合格", 9)
cellwrite(rr.cells[2], "如有大段抄\n袭或雷同文\n章均为不合\n格", 9)
cellwrite(rr.cells[3], "")
for i, c in enumerate(rr.cells): c.width = Cm(W4[i])

para("注：评分标准和各项标准满分仅供教师参考", 10, SONG, False, False, WD_ALIGN_PARAGRAPH.CENTER, 1.0, 4, 0)
doc.add_page_break()

# ================= 目录 =================
para("目　　录", 16, HEI, True, False, WD_ALIGN_PARAGRAPH.CENTER, 1.5, 0, 10)
TOC = [("一、总体介绍", 0), ("（一）本次项目背景及目的", 1), ("（二）数据介绍", 1), ("（三）技术说明", 1),
       ("二、数据分析", 0), ("（一）数据观察", 1), ("1. 分析环境与读取方案", 2),
       ("2. 五表读入与关联校验", 2), ("3. 数据检查（Amazon-US、2025年9月、P003）", 2),
       ("3.1 重复记录与零销量", 2), ("3.2 币种汇率覆盖与同款异码", 2),
       ("（二）数据清洗", 1), ("1. 重复销售记录处理", 2), ("2. 空值与断货标记", 2), ("3. 异常值与同款异码合并", 2),
       ("（三）数据分析", 1), ("1. 汇率折算、退款归属与广告占比", 2), ("2. 选品看板与五条洞察", 2),
       ("三、数据可视化", 0), ("（一）可视化环境配置", 1), ("（二）图表设置与输出", 1),
       ("四、运行结果及总结分析", 0), ("（一）三个管理问题的回答", 1), ("（二）五条洞察与证据链", 1),
       ("（三）变更响应与结论稳定性", 1), ("（四）局限与后续", 1),
       ("五、感想及体会", 0), ("附录　交付清单与数据来源", 0)]
for title, lvl in TOC:
    p = doc.add_paragraph(); pf = p.paragraph_format
    pf.line_spacing = 1.0; pf.space_before = Pt(0); pf.space_after = Pt(0)
    pf.tab_stops.add_tab_stop(Cm(14.0), 2, 1)
    if lvl: pf.left_indent = Cm(0.7 * lvl)
    size = 11 if lvl == 0 else (10 if lvl == 1 else 9.5)
    setf(p.add_run(title), SONG, size)
    setf(p.add_run("\t" + str(TOC_PAGES.get(title, ""))), SONG, size)
doc.add_page_break()

# ================= 一、总体介绍 =================
h1("总体介绍", "一", "（一）本次项目背景及目的")
para("澜途出海是一家经营家居与户外用品的跨境电商，商品同时在 Amazon-US、Shopee-SG、TikTokShop-UK 上架，各自用美元、"
     "新加坡元、英镑结算。管理层手里只有一张“销售额一路上涨”的报表，却解释不了三件事：为什么利润没跟着涨；为什么有的商品"
     "上架两周就冲上爆款、两个月后又消失；为什么同一款商品在三个平台有不同编码，谁也说不清哪个 SKU 真的赚钱。")
para("这三件事恰好对应三类分析陷阱：销售额不折算汇率就跨平台相加；退款记在发生月而不是原订单月，导致当月退款率虚高；"
     "同款异码被当成两个商品分别排名，结果把本来中游的 SKU 判成滞销品。本次作业的目标，是用一套可复算的口径把这三个坑填上，"
     f"再把 18 个月、{v1['销量']:,} 件销量整理成一张能直接回答“加码、清仓、投哪里”的决策表。")
para("工作分三步推进：第一步锁定 Amazon-US、2025 年 9 月、商品 P003 这一个切片，逐笔算出销售额、折算 GMV、退款率、广告占比，"
     "形成人工基准，同时把 8 个指标的口径固定下来；第二步做清洗、看板与五条带证伪条件的洞察；第三步响应变更单——补 TikTok 增量期数据、"
     "汇率单月波动超 8%、退款归属调整，并输出结论稳定性表。")
para("题目给了五条不可越过的线：不得用最新汇率折算全期、退款不得计入退款月销售额、同款异码须先判定同一性、不得用行业经验替代数据证据、"
     "不得只交最终报告。本报告的结构就是按这五条线组织的：口径在前，证据在后，过程材料放附录。")

h2("（二）数据介绍")
para("数据来自课程材料包 90_原始数据，共五张表：商品主数据 61 行（含 1 组同款异码）、销售流水 5,772 行（三平台、三币种）、"
     "汇率 2,097 行（USD/SGD/GBP 逐日）、库存快照 720 行（含在途）、退货 402 行（含跨月归属）；第三步另补 TikTokShop-UK "
     "2026-12 至 2027-02 的销售与汇率增量。销售区间为 2025-06-01 至 2026-11-30，增量期延伸至 2027-02-28。")
para("字段上，销售表没有汇率列——汇率必须按日期与币种从汇率表匹配，这是本题第一个技术门槛；退货表只有件数、没有金额，"
     "退款金额要回原订单取单价；库存快照只覆盖 40 个 SKU（P041—P060 缺失），周转只能对有快照的商品计算，缺的标注“库存数据缺失”不做估算。")

table(["表名", "行数", "关键字段", "本次用途"],
      [["products.csv", "61", "product_id / category / cost_cny / list_price_cny / launch_date", "成本、品类、上架时间"],
       ["sales_daily.csv", "5,772", "sale_id / date / platform / currency / units / revenue_local / ad_spend_local", "销售事实表"],
       ["fx_rates.csv", "2,097", "date / currency / rate_to_cny", "逐日汇率匹配"],
       ["inventory.csv", "720", "snapshot_date / product_id / on_hand / in_transit", "断货判断、周转天数"],
       ["returns.csv", "402", "return_id / sale_id / order_date / return_date / units", "退款双口径"],
       ["增量两张表", "953", "同上", "第三步变更响应"]],
      widths=[3.4, 1.6, 6.6, 3.4], size=8.5, caption="表1　五张原始表与两张增量表")

h2("（三）技术说明")
para("主工具为 Python 3.12（pandas 处理数据、matplotlib 出图）与 python-docx 生成报告，看板是原生 JavaScript 单文件、不依赖 CDN。"
     "流程分九步脚本，按序号执行即可复现，路径均相对脚本自身，换机器不用改配置。")
para("AI 承担代码骨架与文案初稿，口径选择（汇率时点、退款归属、生命周期阈值、评分权重）由本人决定；六个真实错误如实记录在 "
     "06_过程/AI纠错记录.md，包括看板 SKU 维度映射失败、退货表取不到单价、同款判定过宽误并三组商品等。"
     "本作业以历史数据分析与决策支持为主，不做实时接入与线上部署。")

# ================= 二、数据分析 =================
h1("数据分析", "二", "（一）数据观察")
h3("1. 分析环境与读取方案")
para("环境准备的目标是“同一份脚本、任何机器、重复跑出同样的数”。做法有三条：所有读写路径以脚本所在目录为锚点，"
     "避免绝对路径；统一用 utf-8-sig 读取（材料包 CSV 带 BOM，直接 utf-8 读会把首列表头读成乱码）；"
     "每步输出一份中间结果与一份体检表，下一步只读上一步的产物，任何一步出错都能定位到具体文件。")
para("可复现的验收标准是重跑一致：清洗后销售 6,725 行、退货 402 行、商品 61 行、汇率 2,367 行、库存 720 行，"
     "与数据说明的 5,772 行原始销售加 953 行增量完全对得上；币种字段可按 platform 分组，三平台分别对应 USD、SGD、GBP。")

h3("2. 五表读入与关联校验")
para("先校验主键：sale_id 在原始表内重复 0 条，加上增量表后重复仍为 0，因此不存在需要去重的销售记录。"
     "再校验关联：402 条退货的 sale_id 全部能在销售表中找到原单，关联率 100%，满足“任取一条退货可找到原销售记录”的验收标准。"
     "最后校验汇率覆盖：汇率表按 (date, currency) 与销售表左连接，未匹配行数为 0；三币种在销售期内逐日有值，缺口天数为 0。")
para("这一步还暴露了一个容易被忽略的事实：销售表本身不带汇率，若图省事用“最新汇率”乘全期，等于把 18 个月的汇率波动一次性抹平，"
     "题目把这条列为红线，原因就在这里。")

h3("3. 数据检查（Amazon-US、2025 年 9 月、P003）")
para("按题目指定的切片筛出 9 笔订单、149 件销量，先人工算出四个数作为基准，再用脚本复算。这一步的意义不在于数字本身，"
     "而在于给后续所有自动化结果一个“可对账的锚”。")
table(["项目", "本地币金额", "折算人民币", "说明"],
      [["销售额", "5,731.31 USD", "—", "9 笔订单逐笔求和"],
       ["折算 GMV", "—", "41,118.85 元", "按当月加权汇率 7.174425 折算"],
       ["退款金额", "—", "851.60 元", "2 笔退货，按原单月汇率折算"],
       ["退款率", "—", "2.0710%", "851.60 ÷ 41,118.85"],
       ["广告花费", "602.52 USD", "4,322.73 元", "与销售额同汇率折算"],
       ["广告占比", "—", "10.5124%", "4,322.73 ÷ 41,118.85"]],
      widths=[3.4, 3.6, 3.6, 4.4], size=9, caption="表2　P003 切片的人工基准（当月加权汇率口径）")

h3("3.1 重复记录与零销量")
para("销售表中按 sale_id 校验的重复记录为 0 条，但存在 126 组“同日、同平台、同商品、多行”的记录。逐组核对后发现单价不同、"
     "且可分别退货，判定为当日拆单而非重复上报，全部保留——如果按“去重”处理，会抹掉约 1.9% 的销售额。")
para("零销量记录共 62 条，逐条与最近一次库存快照比对后分三类：有投放未转化 3 条（当日有广告花费却零成交，且前后一周有正常订单）、"
     "上架未起量 38 条（集中在增量期铺货首月，广告为 0、库存充足）、无库存快照 21 条（P041—P060 本身不在快照覆盖范围）。"
     "值得注意的是，本次数据里没有出现“在手为 0 且在途为 0”的断货型零销，所以三类标记都不含断货，这与“零销量就一定是断货”的直觉相反。")

h3("3.2 币种汇率覆盖与同款异码")
para("三平台三币种的汇率逐日覆盖完整：USD、SGD、GBP 在 2025-06-01 至 2027-02-28 内每日均有值，缺口 0 天。"
     "这一点直接决定了折算口径可以做到“逐笔可追”，而不是只能取月度平均。")
para("同款异码的判定按三个字段做量化：名称是否完全一致、单位成本差、标准售价差。初版只按“名称去掉数字后相同”比对，"
     "误把 P013/P018、P015/P017、P030/P035 也判成同款——它们只是同一品类下成本接近的不同商品。收紧为“名称完全一致且成本差、"
     "标价差均不超过 5%”后，只剩一组：P005B 与 P005（名称、成本 47.77 元、标价 86.09 元完全相同），涉及 128 条销售记录；"
     "其余三组保留独立编码，并写明未合并理由。")

h2("（二）数据清洗")
h3("1. 重复销售记录处理")
para("按 sale_id 校验后删除 0 条，清洗前后各平台销量、GMV 完全一致，差额可复算为 0。这一步看似“什么都没做”，"
     "但它是后面所有指标可信的前提：如果这里悄悄删了 126 组拆单，退款率和客单价都会失真。")

h3("2. 空值与断货标记")
para("空值处理分两种情形：一是退货表的单价字段为空，不能删行，而是回原订单取单价；二是库存快照缺失的 21 条零销记录，"
     "单独标注“无库存快照”，不参与断货判断也不估算库存。零销量记录一律保留并打标，在生命周期判断中不进入需求侧计算，"
     "但会进入供给诊断（例如“上架未起量”可用于判断新品铺货节奏是否过慢）。")

h3("3. 异常值与同款异码合并")
para("异常值主要出现在销量与退款件数的关系上：个别退货记录的件数大于原单件数。处理方式是按原单件数封顶并记录，"
     "避免净销量为负。同款异码按 3.2 的判定合并 P005B→P005，映射表保留原编码列，合并后 P005 的销售记录从 0 条变为 128 条，"
     "任一原编码仍可回查，未合并的三组在映射表中标注“名称不同，非同款”。")

h2("（三）数据分析")
h3("1. 汇率折算、退款归属与广告占比")
para("折算口径定为“当月加权汇率”：某币种某月的汇率，按当月各日该币种销售额加权。这样既反映当月整体成交汇率，"
     "又能与手算逐笔加总对上。同一 P003 切片，三种汇率时点的结果是：加权 41,118.85 元、下单日 41,359.75 元、"
     "月末 41,477.49 元；加权与下单日差 240.90 元（0.59%），与月末差 358.64 元（0.87%）。差额不大但可量化，"
     "这正好回答了“改用另一种汇率时点后 GMV 变化多少”的验收要求。")
para("退款归属按题目红线处理：退款冲减原订单下单月。全期两种口径的退款率都是 3.671%——18 个月的窗口让跨月退款互相抵消，"
     "差异被“抹平”了；但单月差异明显：2026-10 按退款月口径为 7.24%、按订单月为 4.23%，差 3.01 个百分点；2026-04 差 2.96 个百分点；"
     "2026-09 反向差 1.70 个百分点。这说明口径选择对年度汇总几乎无影响，对单月经营判断却可能是“要不要停投”的区别。")
para(f"全期八个指标的结果是：GMV {v1['GMV']/1e4:,.2f} 万元、净 GMV {v1['净GMV']/1e4:,.2f} 万元、退款 {v1['退款']/1e4:,.2f} 万元"
     f"（{v1['退款率']:.3%}）、广告 {v1['广告']/1e4:,.2f} 万元（{v1['广告占比']:.3%}）、销量 {v1['销量']:,} 件、退款件 {v1['退款件']:,} 件。"
     "分平台看，GMV 分别为 446.7、442.9、449.0 万元，规模差异不到 1.5%，但净额率（净 GMV ÷ GMV）分化明显："
     f"Shopee {P['Shopee-SG']['净GMV']/P['Shopee-SG']['GMV']:.2%}、Amazon {P['Amazon-US']['净GMV']/P['Amazon-US']['GMV']:.2%}、"
     f"TikTok {P['TikTokShop-UK']['净GMV']/P['TikTokShop-UK']['GMV']:.2%}。")

h3("2. 选品看板与五条洞察")
para("看板为单文件 HTML（269 KB，无 CDN、无框架），内嵌 2,700 行“月度×平台×SKU”事实表，因此看板、图表、报告三处同源。"
     "四类筛选（平台、品类、时间、生命周期）可任意组合联动，6 图与明细表随筛选实时重算，并可导出当前切片 CSV 用于复核。"
     "生命周期不用“月龄法”（全部 SKU 上架均已超过 18 个月，会把 60 个 SKU 一律判成成熟或衰退），改用“归一化销量斜率 + 峰值保有率”："
     "斜率为月度净销量线性回归斜率除以均值，保有率为近 3 月均值与峰值 3 月均值之比；斜率大于 +2% 且保有率不低于 55% 为成长期，"
     "斜率低于 -2% 或保有率低于 40% 为衰退期，其余为成熟期。结果：60 个 SKU 中成长 9、成熟 38、衰退 13，按平台展开后为 180 个组合。")
para("看板自检用 Chromium 无头渲染，页面错误计数为 0，各图容器无空值；任选切片（Shopee-SG × 宠物用品）得 GMV 73.26 万元、"
     "净 GMV 71.66 万元、退款率 2.17%、广告占比 5.41%、销量 4,668 件，与 Python 切片逐项一致。"
     "五条洞察在第四部分逐条展开，均附证伪条件；其中“退款集中在少数 SKU”和“广告是增长杠杆”两条假设被数据推翻，如实保留。")

# ================= 三、数据可视化 =================
h1("数据可视化", "三", "（一）可视化环境配置")
para("可视化用 matplotlib 3.11，中文字体加载 Noto Sans CJK SC，并关闭负号替换（axes.unicode_minus=False），避免坐标轴负号与百分号出现方块。"
     "配色固定为青色（#0F766E，正向/规模）、琥珀色（#B45309，损耗/风险）、灰蓝色（#475569，中性对照），不使用红绿搭配，保证色觉障碍读者也能区分。"
     "六张图统一由 step4_图表.py 生成，脚本重跑结果一致。")
h2("（二）图表设置与输出")
para("题目对图表提出 13 条要求，逐条落实如表 3，六张图随后按出现顺序排列。")
table(["序号", "要求", "本次做法"],
      [["1", "至少 3 张图，含三平台 GMV 对比、生命周期分布、退款率与广告占比", "交付 6 张，图1、图2、图3 覆盖三项必含"],
       ["2", "金额为折算后人民币，图注写明汇率时点", "全部为当月加权汇率，图注首句注明"],
       ["3", "横纵轴有明确含义与单位，刻度清晰", "轴标签写明“万元/%”，刻度自适应"],
       ["4", "每张图有标题，说明统计口径与时间范围", "标题含期间，图注含口径"],
       ["5", "图中数值与分析结果表一致，任取一点可回明细", "图1—图6 均由中间结果 CSV 生成，切片可回事实表"],
       ["6", "中文正常显示，负号百分号不乱码", "Noto Sans CJK + unicode_minus=False"],
       ["7", "PNG/SVG，≥150 dpi，宽 ≥1200 px", "PNG，160 dpi，宽 1,800—2,100 px"],
       ["8", "同类对比统一配色，避免红绿混淆，突出结论", "青/琥珀/灰三色，关键结论用文字标注"],
       ["9", "文件按“图N_图名.png”命名", "六个文件均按此命名，与正文图号一致"],
       ["10", "可复现，由脚本生成", "step4_图表.py 一键重跑"],
       ["11", "每图配 1—2 句图注，说明支持哪条结论", "图注末尾标注“支持结论 I1—I5”"],
       ["12", "样本或口径受限须在图注注明", "图2 注明阈值敏感性，图6 注明空白格为未经营"],
       ["13", "不得复制他人成品图", "全部脚本绘制，配色与图型自主设计"]],
      widths=[1.2, 7.4, 6.4], size=8.5, caption="表3　13 条图表要求的落实情况")

for nm, cap in [
    ("图1_三平台GMV与净GMV对比.png", "图1　三平台 GMV 与净 GMV（2025-06—2026-11，当月加权汇率；右侧为退款率）。支持结论 I1：规模接近，差别在退款与广告。"),
    ("图2_生命周期阶段分布.png", "图2　商品生命周期阶段分布（斜率＋峰值保有率法）。支持结论 I2：成熟期占多数，成长端偏薄；阈值敏感，故仅“成熟为主”可作结论。"),
    ("图3_退款率与广告占比对比.png", "图3　三平台退款率与广告占比对比（哑铃图）。支持结论 I1、I4：TikTok 两率最高，广告强度未换来净额优势。"),
    ("图4_月度GMV与退款率走势.png", "图4　月度净 GMV 与退款率走势。支持结论 I3：单月退款率波动大于趋势，需看滚动值；退款按原订单月冲减。"),
    ("图5_选品决策矩阵.png", "图5　选品决策矩阵（评分 × 毛利率，气泡为净 GMV）。支持结论 I5：头部稳健、边缘名单随权重移动。"),
    ("图6_平台品类净GMV热力图.png", "图6　平台 × 品类净 GMV 热力图（万元）。支持结论 I4：预算应流向“净额高、退款低”的格子；空白为平台未经营。")]:
    figure(nm, cap, 11.4 if nm.startswith("图1") else 9.4)

# ================= 四、运行结果及总结分析 =================
h1("运行结果及总结分析", "四", "（一）三个管理问题的回答")
para("**第一问：哪些商品值得加码？** 决策规则为“总分不低于 80 且不处于衰退期”，命中 9 个平台×商品组合，"
     "净 GMV 合计 123.7 万元，占全期净 GMV 的 9.6%。其中 P002 在 Amazon 与 TikTok 均为平台第一（88.7 / 87.8），"
     "在 Shopee 为第三（89.8），是唯一三平台同时入选加码的商品，可作“主推款”统一投放；"
     "P046 在 Amazon 与 TikTok 同时进入加码名单，说明它不依赖单一平台流量。")
para("**第二问：哪些该清仓？** 满足“总分低于 50 且（衰退期或周转超过 120 天）”的组合共 25 个，涉及在手库存 3,446 件。"
     "按平台看，Amazon 10 个、TikTok 8 个、Shopee 7 个；按品类看，厨房小电 11 个最多，其次户外露营与宠物用品各 4 个。"
     "25 个组合全部满足“衰退期或周转超过 120 天”，其中 Amazon 的 P006（周转 485 天）与 P040（周转 139 天）属于“卖得动但压库存”，"
     "应以便宜折扣去库存为主，而不是直接下架。")
para("**第三问：广告预算投到哪个平台和品类？** 依据是广告占比与净额率的组合：TikTok 广告占比 7.69% 最高、退款率 4.05% 也最高，"
     "净额率 95.95% 最低；Shopee 广告占比 4.69%、退款率 3.28%，净额率 96.72% 最高。建议把 TikTok 约 30% 的预算迁往 Shopee，"
     "品类上优先补“健身器材”与“厨房小电”（两者在 Shopee 的净 GMV 分别为 96.5 万元与 80.0 万元，退款率均低于平台均值）。")

h2("（二）五条洞察与证据链")
para("**I1　三平台规模几乎相同，差距全在“退款＋广告”的双重损耗。** 三平台 GMV 分别为 446.7、442.9、449.0 万元，最大差 1.4%；"
     "但净额率相差 0.77 个百分点。TikTok 的两项损耗同时最高，Amazon 居中，Shopee 最优。证伪条件：剔除退款或广告任一项后排序反转。")
para("**I2　“成熟期占多数”稳健，但成长与衰退的名单对阈值高度敏感。** 斜率阈值 ±2%、保有率 55%/40% 时，60 个 SKU 中成长 9、成熟 38、衰退 13；"
     "阈值放宽到 ±1% 时成长升至 18、衰退 22；收紧到 ±3% 时成长降至 2、衰退 12。三档下“成熟期占 2/3 左右”都成立，"
     "但具体某个 SKU 属于成长还是成熟会变。证伪条件：任一档阈值下成熟占比低于 50%。")
para("**I3　退款并不集中在少数 SKU，按 SKU 抓大户的做法失效。** 退款额前 5 名只覆盖 11.55%，且分散在三个平台"
     "（P022、P014、P024、P027、P031）。这意味着“盯住几个退款大户”的治理方式收益有限，更有效的做法是按退款原因或按平台规则治理。"
     "证伪条件：换滚动 3 个月口径后 CR5 升至 30% 以上。")
para("**I4　广告不是增长杠杆，预算应从 TikTok 迁向 Shopee。** SKU 广告占比与近 3 月净 GMV 环比的 Spearman 相关系数为 -0.022，"
     "统计上等于无关（原假设“广告越多增长越快”被推翻）；同时广告强度最高的平台净额率最低。证伪条件：迁移后 Shopee 边际 ROI 下降超过 20%。")
para("**I5　头部结论稳健，边缘名单对权重敏感。** 权重从利润优先改为等权、增长优先，排名相关系数 0.894、0.856，TOP20 重合 15/20；"
     "“加码”名单由 9 个变为 9 个、7 个，变动集中在 P046、P059。这说明“哪些是头部”可以放心用，"
     "但“第 8 到第 10 名该不该加码”必须按季度复核。证伪条件：TOP20 重合低于 12/20。")

h2("（三）变更响应与结论稳定性")
para(f"**变更一：补 TikTok 2026-12 至 2027-02 数据（953 行）。** 并入后 GMV 由 {v1['GMV']/1e4:,.2f} 万元升至 {v2['GMV']/1e4:,.2f} 万元"
     f"（+{(v2['GMV']/v1['GMV']-1)*100:.1f}%），退款率由 {v1['退款率']:.2%} 降至 {v2['退款率']:.2%}（分母扩大且该期无退货回传），"
     f"广告占比由 {v1['广告占比']:.2%} 升至 {v2['广告占比']:.2%}。由于增量期只有 TikTok 一个平台，平台对比结论不可用，"
     "但品类结构与 SKU 排序维持不变。")
para("**变更二：汇率单月波动超 8%。** GBP 由 9.1000 升至 10.1010（+11.0%），2027-01 的 TikTok GMV 按当日口径为 114.98 万元，"
     "若仍按 9.1 折算则为 109.12 万元，差 5.86 万元（5.37%）；SKU 排名变动不超过 2 位。""报告在这一月标注了汇率敏感性，结论不变。")
para("**变更三：退款归属调整（退款月→订单月）。** 全期两种口径的退款率都是 3.671%，但单月差异最大 3.01 个百分点（2026-10）。"
     "主口径改为订单月后，事实表保留“退款_按退款月”作为对照列，稳定性表中逐条标注影响。")
table(["结论", "变更后判断", "依据", "量化影响"],
      [["I1 规模接近、差异在退款与广告", "维持", "增量期仅单平台，不改变三平台结构", "—"],
       ["I2 成熟为主、成长偏薄", "维持", "增量期 953 行未新增 SKU", "—"],
       ["I3 退款集中度低", "维持", "增量期无退货回传", "CR5 仍为 11.55%"],
       ["I4 广告预算迁移", "强化", "TikTok 增量期广告占比升至 7.7%", "ROI 差距扩大"],
       ["I5 头部稳健、边缘敏感", "维持", "权重敏感性 ρ=0.894/0.856", "—"],
       ["汇率单月波动 8% 情形", "部分改变", "GBP 2027-01 口径差 5.37%", "该月需按月末重算"]],
      widths=[5.6, 2.2, 4.2, 3.0], size=8.5, caption="表4　结论稳定性表")

h2("（四）局限与后续")
para("第一，库存快照只覆盖 40 个 SKU，P041—P060 的周转天数无法计算，清仓判断对这 20 个商品只能依赖评分与生命周期。"
     "第二，成本口径只含 CIF，缺物流、仓储、平台佣金与退货处理费，毛利率整体偏高（59.6% 左右），因此本报告只做平台间横向比较，"
     "不与行业毛利率对标。第三，增量期退货未回传，该期退款率不可计算，v2 的退款率下降是分母扩大造成的，不代表退款改善。"
     "第四，生命周期阈值是经验值，本报告只主张“成熟为主”，不主张单个 SKU 的阶段标签绝对可靠。"
     "下一步可推三件事：先用滚动估计刻画退款滞后，补上最后 45 天的右截断；把价格弹性与库存成本放进简化报童模型，"
     "让清仓折扣从拍脑袋变成算得出来；看板后面接数据库，做到按日刷新。")

# ================= 五、感想及体会 =================
h1("感想及体会", "五")
para("这次作业让我改变了对“数据”的看法。以前觉得分析就是写代码、出图表，做完才发现代码从来不是难点：同一份数据，"
     "汇率用加权还是用当日、退款归这个月还是那个月，结果能差出好几个百分点，而每一种选择都能找到理由。真正要判断的是——"
     "哪个口径能被逐笔复算、哪个才是业务事实。")
para("第二个体会是“AI 很快，但快不等于对”。这次 AI 帮我写了大部分代码骨架，也在六个地方出错：最典型的是看板里 SKU 维度映射失败，"
     "环形图只剩下“180 个（100%）”，其他五张图全空；还有一次它把“名称去数字后相同”当成同款判据，差点把三个不同商品合并成一个。"
     "这些错误几乎都藏在“看起来对”的默认假设里，一进汇总层就被每张图继承。后来我养成一个习惯：拿到数字先问三句——"
     "分子分母是什么、单位是什么、时点是什么。")
para("第三个体会关于“证伪”。我原本坚信“广告投入越多增长越快”，但用 SKU 广告占比与近 3 月环比求相关，系数是 -0.022，等于无关。"
     "承认这一点比硬凑一个漂亮结论难，但正是这次推翻，让建议从“多投广告”变成“把预算从 TikTok 挪到 Shopee”。"
     "给每条结论写上“它在什么条件下不成立”，是我学到最有用的写作习惯。")
para("最后是“留痕”的价值。手算稿、对账表、决策日志、AI 纠错记录一开始觉得繁琐，但三方对账出现 0.00 差异的那一刻，"
     "我知道每个数字都能被追问到底。这种底气比任何一个漂亮结论都更重要。")

# ================= 附录 =================
doc.add_page_break()
h1("交付清单与数据来源", "附录")
para("六个一级目录对应一条任务链：原始数据与清洗（01）、分析与中间结果（02）、看板（03）、报告（04）、台本（05）、过程留痕（06）；"
     "根目录另放 README.md 与 AI使用记录.md。复现按序号执行：step1_清洗 → step2_指标 → step3_手算稿 → step4_图表 → step5_看板 → "
     "step6_附表 → step7_报告 → step8_摘要 → step9_过程文档，"
     "均在对应目录下用 python3 运行。代码文件头部均含“作者：202471005 高畅”标识；程序源码已发布在 GitHub 公开仓库："
     "https://github.com/yingjiangkaifeiji/cross-border-selection-agent-gaochang ，无需登录即可访问，克隆后按 README 九步即可复现。")
para("数据：课程材料包 01_题目素材包/题目G_.../90_原始数据 五张表；第三步增量取自 02_教师分阶段发放；口径卡、对账表等模板取自 91_模板。")
para("平台页面：2026-12-07 抓取同类商品 6 条（欧洲站 4 条、美国比价页 1 条、供应端 1 条）的标价与星级，均无需登录、不含个人数据，"
     "明细在 06_过程/平台采集记录.csv。凡 robots.txt 禁止抓取的页面一律跳过；这 6 条只用于外部参照，不参与任何指标计算。")
para("工具 Python 3.12 / pandas 2.2.3 / matplotlib 3.11 / python-docx / openpyxl / LibreOffice；未引外部文献，结论均由材料包数据复算。演示视频稿见 05_演示（4 分 10 秒台本）。")

OUT.mkdir(parents=True, exist_ok=True)
doc.save(OUT / "202471005-高畅-跨境电商选品与商品生命周期分析助手.docx")
print("报告已生成")
