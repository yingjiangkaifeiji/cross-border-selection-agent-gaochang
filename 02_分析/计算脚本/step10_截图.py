# -*- coding: utf-8 -*-
"""生成代码截图（pygments + chromium），带作者标识
作者：202471005 高畅
"""
import subprocess, html, tempfile, os
from pathlib import Path
from pygments import highlight
from pygments.lexers import PythonLexer
from pygments.formatters import HtmlFormatter

B = Path(__file__).resolve().parents[2]
OUT = B / "06_过程/截图"; OUT.mkdir(parents=True, exist_ok=True)
FMT = HtmlFormatter(style="friendly", linenos="table", linenostart=1)
CSS = FMT.get_style_defs(".hl")
JOBS = [("step1_清洗.py", "01_数据/清洗脚本/step1_清洗.py", "① 清洗：汇率逐日匹配、退款双锚点、同款判定"),
        ("step2_指标.py", "02_分析/计算脚本/step2_指标.py", "② 指标：8 指标、生命周期、评分卡"),
        ("step4_图表.py", "02_分析/计算脚本/step4_图表.py", "③ 图表：6 图脚本绘制"),
        ("step5_看板.py", "02_分析/计算脚本/step5_看板.py", "④ 看板：单文件 HTML 生成")]

def shot(name, src, title, first=1, n=34):
    lines = Path(B / src).read_text(encoding="utf-8").splitlines()
    seg = "\n".join(lines[first-1:first-1+n])
    code = highlight(seg, PythonLexer(), FMT).replace("<table", '<table style="border-spacing:0"')
    h = 1500
    page = f"""<html><head><meta charset="utf-8"><style>
body{{margin:0;background:#eef2f7;font-family:'Noto Sans CJK SC',sans-serif}}
.card{{margin:18px;background:#fff;border-radius:10px;box-shadow:0 4px 18px rgba(15,23,42,.12);overflow:hidden}}
.bar{{background:#0f172a;color:#e2e8f0;padding:12px 18px;font-size:15px;display:flex;justify-content:space-between}}
.bar b{{color:#7dd3fc;font-weight:600}} .bar span{{color:#94a3b8;font-size:13px}}
.hl{{padding:12px 16px;font-size:13px;line-height:20px;font-family:'Noto Sans Mono CJK SC',monospace}}
td.linenos .normal{{color:#94a3b8}} {CSS}
</style></head><body><div class="card">
<div class="bar"><div><b>{html.escape(src)}</b>　{html.escape(title)}</div>
<div><span>作者：202471005 高畅　｜　第 {first}—{first+n-1} 行 / 共 {len(lines)} 行</span></div></div>
{code}</div></body></html>"""
    tmp = Path(tempfile.gettempdir()) / f"shot_{name}.html"
    tmp.write_text(page, encoding="utf-8")
    png = OUT / f"代码_{name.replace('.py','')}.png"
    subprocess.run(["/usr/local/bin/chromium", "--headless", "--no-sandbox", "--disable-gpu",
                    "--hide-scrollbars", f"--window-size=1200,{h}", f"--screenshot={png}", f"file://{tmp}"],
                   capture_output=True)
    from PIL import Image
    im = Image.open(png).convert("RGB"); w, hh = im.size; px = im.load()
    bg = px[2, 2]; bottom = hh - 1
    while bottom > 0:
        row = [px[x, bottom] for x in range(0, w, 7)]
        if any(abs(c[0]-bg[0])+abs(c[1]-bg[1])+abs(c[2]-bg[2]) > 12 for c in row): break
        bottom -= 1
    im2 = im.crop((0, 0, w, min(hh, bottom + 14))); im2.save(png)
    print(png.name, im2.size, png.stat().st_size // 1024, "KB")

for name, src, title in JOBS:
    shot(name, src, title, 1, 30 if name.startswith("step5") else 32)
