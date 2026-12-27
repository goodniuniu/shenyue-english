# -*- coding: utf-8 -*-
"""
build_site.py — 把 Markdown 内容源构建为 GitHub Pages 静态网站（输出到 docs/）

用法：python build_site.py

内容源（修改这些文件后重新运行本脚本即可更新网站）：
  - 中秋3天辅导计划_9月25-27日.md          -> docs/plan.html
  - 家长支持/家长英语速成指南_阅读与写作篇.md -> docs/parent-guide.html
  - 知识库/**/*.md                          -> docs/kb/**/*.html（镜像目录结构）
  - 项目状态.json                           -> 首页横幅 / 待办 / 时间线（缺失则用内置默认值）
"""
import json
import os
import re
import shutil
import html as html_mod
import urllib.parse
from datetime import date
from pathlib import Path

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / "docs"
KB = ROOT / "知识库"
STATUS_JSON = ROOT / "项目状态.json"

MD = MarkdownIt("gfm-like").disable("linkify")

SITE_NAME = "申悦学习 · AI 指导英语学习"

CSS = """
:root{
  --ink:#1f2430; --muted:#6b7280; --line:#e8e3d8; --paper:#fdfcf8;
  --accent:#b4540a; --accent-soft:#fdf0e2; --brand:#274690; --brand-soft:#eef2fb;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;
  color:var(--ink);background:var(--paper);line-height:1.75;font-size:16.5px}
a{color:var(--brand);text-decoration:none}
a:hover{text-decoration:underline}

.site-header{position:sticky;top:0;z-index:10;background:rgba(253,252,248,.94);backdrop-filter:blur(6px);
  border-bottom:1px solid var(--line)}
.site-header .wrap{max-width:960px;margin:0 auto;padding:.7rem 1.2rem;display:flex;align-items:center;gap:1rem;flex-wrap:wrap}
.brand{font-weight:700;color:var(--ink);white-space:nowrap}
.brand:hover{text-decoration:none}
.site-nav{margin-left:auto;display:flex;gap:.2rem;flex-wrap:wrap}
.site-nav a{padding:.35rem .8rem;border-radius:999px;color:var(--muted);font-size:.95rem}
.site-nav a:hover{background:var(--brand-soft);color:var(--brand);text-decoration:none}

main{max-width:820px;margin:0 auto;padding:2.2rem 1.4rem 4rem}
.page h1{font-size:1.9rem;line-height:1.35;margin:.2em 0 .6em}
.page h2{font-size:1.35rem;margin:1.8em 0 .5em;padding-bottom:.25em;border-bottom:2px solid var(--line)}
.page h3{font-size:1.12rem;margin:1.4em 0 .4em}
.page blockquote{margin:1em 0;padding:.6em 1em;background:var(--accent-soft);border-left:4px solid var(--accent);
  border-radius:0 8px 8px 0;color:#5b3a12}
.page code{background:#f1ede3;padding:.12em .4em;border-radius:5px;font-size:.92em;
  font-family:"Cascadia Code",Consolas,"Courier New",monospace}
.page pre{background:#23272f;color:#e8e6e3;padding:1em 1.2em;border-radius:10px;overflow:auto;line-height:1.55}
.page pre code{background:none;padding:0;color:inherit}
.page table{border-collapse:collapse;width:100%;margin:1em 0;font-size:.95rem;display:block;overflow-x:auto}
.page th,.page td{border:1px solid var(--line);padding:.45em .8em;text-align:left;vertical-align:top}
.page th{background:var(--brand-soft)}
.page hr{border:none;border-top:1px solid var(--line);margin:2.2em 0}
.page ul,.page ol{padding-left:1.4em}
.page img{max-width:100%}
.page .katex{font-size:1.05em}

.footer{border-top:1px solid var(--line);color:var(--muted);font-size:.9rem}
.footer .wrap{max-width:960px;margin:0 auto;padding:1.4rem;display:flex;flex-wrap:wrap;gap:.5rem;justify-content:space-between}

/* 首页 */
.hero{max-width:960px;margin:0 auto;padding:3.2rem 1.4rem 1rem;text-align:center}
.hero h1{font-size:2.1rem;margin:.2em 0}
.hero p.sub{color:var(--muted);font-size:1.08rem;max-width:36em;margin:.6em auto}
.hero p.stage-label{color:var(--brand);font-size:.95rem;font-weight:600;max-width:36em;margin:.35em auto 0;
  background:var(--brand-soft);border-radius:10px;padding:.45em .9em}
.chip{display:inline-block;background:var(--brand-soft);color:var(--brand);border-radius:999px;
  padding:.25em 1em;font-size:.92rem;margin:.15em}
.cards{max-width:960px;margin:0 auto;padding:1.6rem 1.4rem;display:grid;gap:1rem;
  grid-template-columns:repeat(auto-fit,minmax(240px,1fr))}
.card{display:block;background:#fff;border:1px solid var(--line);border-radius:14px;padding:1.2rem 1.3rem;
  color:var(--ink);transition:box-shadow .15s,transform .15s}
.card:hover{box-shadow:0 6px 18px rgba(31,36,48,.08);transform:translateY(-2px);text-decoration:none}
.card .icon{font-size:1.5rem}
.card h3{margin:.35em 0 .3em;font-size:1.1rem}
.card p{margin:0;color:var(--muted);font-size:.95rem;line-height:1.6}
.timeline{max-width:720px;margin:0 auto;padding:.4rem 1.4rem 2rem}
.timeline table{font-size:.95rem}
.section-title{max-width:960px;margin:0 auto;padding:2.4rem 1.4rem 0;font-size:1.25rem;font-weight:700}
.support-band{max-width:960px;margin:0 auto 2rem;padding:0 1.4rem}
.support-band .inner{background:linear-gradient(135deg,var(--brand-soft),#fff);border:1px solid var(--line);
  border-radius:14px;padding:1.2rem 1.4rem;color:var(--muted)}
.support-band strong{color:var(--ink)}

.print-btn{position:fixed;right:1.2rem;bottom:1.2rem;background:var(--accent);color:#fff;border:none;
  border-radius:999px;padding:.7em 1.4em;font-size:1rem;cursor:pointer;box-shadow:0 4px 14px rgba(180,84,10,.35)}

@media print{
  .site-header,.footer,.print-btn{display:none}
  body{background:#fff;font-size:11.5pt;line-height:1.6}
  main{max-width:none;padding:0}
  .page h1{font-size:18pt}
  .page h2{font-size:14pt;page-break-after:avoid}
  .page h3{font-size:12pt;page-break-after:avoid}
  .page table,.page pre,.page blockquote{page-break-inside:avoid}
  .page pre{white-space:pre-wrap;background:#f5f5f5;color:#000;border:1px solid #ddd}
  @page{margin:1.5cm}
}
"""

NAV = """<nav class="site-nav">
<a href="{base}index.html">首页</a>
<a href="{base}plan.html">3天辅导计划</a>
<a href="{base}parent-guide.html">家长速成指南</a>
<a href="{base}holiday-framework.html">长假专项框架</a>
<a href="{base}kb/index.html">知识库</a>
<a href="{base}kb/复盘追踪/每周自测清单_2026-12-27.html">本周自测清单</a>
<a href="{base}kb/复盘追踪/下周复习计划_12月28日-2027年1月3日.html">下周计划</a>
</nav>"""

KATEX = """
<link rel="stylesheet" href="__BASE__assets/katex/katex.min.css">
<script defer src="__BASE__assets/katex/katex.min.js"></script>
<script defer src="__BASE__assets/katex/auto-render.min.js"
  onload="renderMathInElement(document.body,{delimiters:[
    {left:'$$',right:'$$',display:true},
    {left:'$',right:'$',display:false}
  ]});"></script>
"""


def extract_title(text, fallback):
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return fallback


def build_out_map(singles):
    """建立「源 md 绝对路径 -> 输出 html 相对 docs 根的路径」映射。

    站点输出结构与源码结构并不一致：
      - 知识库/**/*.md      -> kb/**/*.html（镜像）
      - 家长支持/xxx.md     -> xxx.html（提升到 docs 根，作为单页）
      - 中秋3天辅导计划.md  -> plan.html（提升到 docs 根）
    因此不能只把 .md 换成 .html，必须按真实输出位置重算相对路径。
    """
    out_map = {}
    for src, out, _title, _desc in singles:
        out_map[src.resolve()] = Path(out)
    for src in sorted(KB.rglob("*.md")):
        rel = src.relative_to(KB)
        out_map[src.resolve()] = (Path("kb") / rel).with_suffix(".html")
    return out_map


def make_link_rewriter(src_md, out_rel, out_map):
    """返回把渲染结果中的 href 重写到正确输出相对路径的函数。

    做法：把 href 按「源 md 所在目录」解析成真实文件路径 → 查 out_map 得到输出位置
    → 从当前页面的输出目录反算相对路径。指向站外的链接原样保留。
    """
    src_dir = src_md.parent
    out_dir = out_rel.parent

    def rewrite(href):
        if href.startswith(("http://", "https://", "#", "mailto:", "data:")):
            return href
        decoded = urllib.parse.unquote(href)
        try:
            target = (src_dir / decoded).resolve()
        except (OSError, ValueError):
            return href
        mapped = out_map.get(target)
        if mapped is None:
            return href
        new_rel = os.path.relpath(mapped, out_dir).replace("\\", "/")
        return urllib.parse.quote(new_rel, safe="/._-~()!*'")

    def repl(match):
        return 'href="' + rewrite(match.group(1)) + '"'

    return lambda body: re.sub(r'href="([^"]+)"', repl, body)


def page_html(title, body_html, base, desc="", extra_after=""):
    t = html_mod.escape(title, quote=True)
    d = html_mod.escape(desc, quote=True)
    katex = KATEX.replace("__BASE__", base)
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t} · {SITE_NAME}</title>
<meta name="description" content="{d}">
<link rel="stylesheet" href="{base}assets/style.css">
{katex}
</head>
<body>
<header class="site-header"><div class="wrap">
<a class="brand" href="{base}index.html">📖 {SITE_NAME}</a>
{NAV.format(base=base)}
</div></header>
<main class="page">
{body_html}
</main>
{extra_after}
<footer class="footer"><div class="wrap">
<span>陪伴申悦一路到 2028 高考</span>
<span>内容维护：修改 Markdown 源文件后运行 <code>python build_site.py</code> 重新生成</span>
</div></footer>
</body>
</html>
"""


def render_md(md_path, out_rel=None, out_map=None):
    text = md_path.read_text(encoding="utf-8")
    title = extract_title(text, md_path.stem)
    body = MD.render(text)
    if out_map is not None and out_rel is not None:
        body = make_link_rewriter(md_path, out_rel, out_map)(body)
    return title, body


def load_status():
    """读取 项目状态.json；缺失或损坏时回退到内置默认值，保证构建不中断。"""
    defaults = {
        "当前阶段": {
            "标签": "建库完成",
            "横幅": ["📍 当前：知识库已建成，等待月考错题入库"],
            "副标题": "用知识库积累词汇、错题与方法，陪伴申悦到 2028 年高考。",
            "首页描述": "陪伴申悦到2028年高考的英语学习项目",
        },
        "待办": [],
        "时间线": [],
    }
    if not STATUS_JSON.exists():
        return defaults
    try:
        data = json.loads(STATUS_JSON.read_text(encoding="utf-8"))
    except Exception as exc:
        print("WARN 项目状态.json 解析失败，使用默认值:", exc)
        return defaults
    for key, fallback in defaults.items():
        data.setdefault(key, fallback)
    return data


def count_cards():
    """统计英语知识库卡片，自动反映建卡进度，避免首页数字与实际漂移。

    规则：统计 知识库/英语 下的 .md，排除索引、模板、语料库与词汇表
    （这些是参考材料而非知识卡，不计入「卡片」总数）。
    """
    en_dir = KB / "英语"
    if not en_dir.exists():
        return {"total": 0, "dims": {}, "corpus": 0}

    dims = {}
    corpus = 0
    for src in en_dir.rglob("*.md"):
        rel = src.relative_to(en_dir)
        parts = rel.parts
        # 语料库 / 词汇表：参考材料而非知识卡，另计。
        # 这两类位于三级目录（素材与拓展/作文语料库、素材与拓展/词汇），故需检查所有层级。
        if any(p in ("作文语料库", "词汇") for p in parts):
            corpus += 1
            continue
        # 索引与卡片模板不算内容卡
        if "索引" in src.name or src.name.startswith("0"):
            continue
        label = parts[0] if len(parts) > 1 else "素材与拓展"
        dims[label] = dims.get(label, 0) + 1

    total = sum(dims.values())
    return {"total": total, "dims": dims, "corpus": corpus}


def card_breakdown(counts):
    """把各维度卡片数拼成「核心知识网络 3 + 典型题型与方法 4 + …」。"""
    preferred = ["核心知识网络", "典型题型与方法", "易错警示与辨析",
                 "概念检验", "素材与拓展"]
    ordered = [d for d in preferred if d in counts["dims"]]
    ordered += [d for d in sorted(counts["dims"]) if d not in preferred]
    parts = [f"{d} {counts['dims'][d]}" for d in ordered]
    return " + ".join(parts) if parts else "暂无卡片"


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def main():
    if DOCS.exists():
        shutil.rmtree(DOCS)
    (DOCS / "assets").mkdir(parents=True)
    write(DOCS / "assets" / "style.css", CSS)
    shutil.copytree(ROOT / "assets" / "katex", DOCS / "assets" / "katex")
    write(DOCS / ".nojekyll", "")

    # 打印包 PDF 同步到 docs/print/，供网站下载
    print_src = ROOT / "打印包"
    if print_src.exists():
        (DOCS / "print").mkdir(exist_ok=True)
        for pdf in print_src.glob("*.pdf"):
            shutil.copy2(pdf, DOCS / "print" / pdf.name)

    # 首页打印包页数自动读取，避免与 PDF 实际页数漂移
    print_pages = " "
    print_name = "中秋打印包_英语.pdf"
    try:
        from pypdf import PdfReader
        print_pages = f" 共 {len(PdfReader(str(print_src / print_name)).pages)} 页，"
    except Exception:
        pass

    # 卡片数与项目状态自动读取，避免首页数字/文案与实际漂移
    counts = count_cards()
    status = load_status()
    stage = status["当前阶段"]
    chips = "".join(f"\n<span class=\"chip\">{html_mod.escape(c)}</span>" for c in stage.get("横幅", []))
    todo_items = status.get("待办", [])
    todo_html = ""
    if todo_items:
        rows = "".join(
            f"<tr><td>{html_mod.escape(str(t.get('标题', '')))}</td>"
            f"<td>{html_mod.escape(str(t.get('说明', '')))}</td></tr>"
            for t in todo_items
        )
        todo_html = (
            '<div class="section-title">🔧 当前待办</div>'
            '<div class="timeline"><table>'
            '<tr><th>事项</th><th>说明</th></tr>'
            f"{rows}</table></div>"
        )
    tl_rows = "".join(
        f"<tr><td>{html_mod.escape(str(r.get('时间', '')))}</td>"
        f"<td>{html_mod.escape(str(r.get('里程碑', '')))}</td></tr>"
        for r in status.get("时间线", [])
    )
    timeline_html = (
        '<div class="section-title">🗓️ 项目时间线</div>'
        '<div class="timeline"><table>'
        '<tr><th>时间</th><th>里程碑</th></tr>'
        f"{tl_rows}</table></div>"
    )

    n = 0

    # 1) 根级单页
    singles = [
        (ROOT / "中秋3天辅导计划_9月25-27日.md", "plan.html", "中秋3天英语辅导计划", "中秋假期3天英语辅导：真光卷摸底、阅读主线突破、二中卷模拟与错题复盘"),
        (ROOT / "家长支持" / "家长英语速成指南_阅读与写作篇.md", "parent-guide.html", "家长英语速成指南 · 阅读与写作篇",
         "写给多年没碰英语的家长：阅读三问批改法、词汇两轮听写、作文三眼看稿"),
        (ROOT / "家长支持" / "家长提问卡_费曼回话题库.md", "parent-questions.html", "家长提问卡 · 费曼回话题库",
         "家长照原话问、看关键词打钩：语法12问+阅读完形11问+作文词汇7问，每天睡前15分钟"),
        (ROOT / "家长支持" / "错题入库速查_考后三步.md", "mistake-intake.html", "考后错题入库速查",
         "月考后三步走：拍照→发给AI→查看失分分析，错题按词汇/语法/逻辑三型自动变卡片"),
        (ROOT / "家长支持" / "长假专项复习设计框架.md", "holiday-framework.html", "长假专项复习设计框架",
         "英语小长假/长假专项复习通用模板：五步法 + 日拱四件 + 3天/7天日程模板，国庆专项按此生成"),
    ]
    # 建立源文件 -> 输出位置的映射，供链接重写使用
    out_map = build_out_map(singles)

    extra_guide = '<button class="print-btn" onclick="window.print()">🖨️ 打印速查表</button>'
    for src, out, fb_title, desc in singles:
        if not src.exists():
            print("WARN missing:", src.name)
            continue
        title, body = render_md(src, Path(out), out_map)
        write(DOCS / out, page_html(title, body, "", desc,
                                    extra_after=(extra_guide if out.startswith("parent") else "")))
        n += 1

    # 2) 知识库镜像
    kb_index_html = ""
    print_card = '<button class="print-btn" onclick="window.print()">🖨️ 打印本页</button>'
    for src in sorted(KB.rglob("*.md")):
        rel = src.relative_to(KB)
        out_rel = (Path("kb") / rel).with_suffix(".html")
        out = DOCS / out_rel
        title, body = render_md(src, out_rel, out_map)
        # 页面位于 docs/kb/<rel>，base 需包含 kb/ 这一层：目录数 = len(rel.parts)
        base = "../" * len(rel.parts)
        html = page_html(title, body, base, f"知识库 · {title}",
                         extra_after=(print_card if "索引" not in src.name and src.name[0] != "0" else ""))
        write(out, html)
        n += 1
        if src.name == "00_知识库总索引.md":
            # docs/kb/index.html 在 kb/ 下，base 为上一级
            kb_index_html = page_html(title, body, "../", f"知识库 · {title}")

    if kb_index_html:
        write(DOCS / "kb" / "index.html", kb_index_html)
        n += 1

    # 3) 首页
    home = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{SITE_NAME}</title>
<meta name="description" content="{html_mod.escape(stage.get('首页描述', ''), quote=True)}">
<link rel="stylesheet" href="assets/style.css">
</head>
<body>
<header class="site-header"><div class="wrap">
<a class="brand" href="index.html">📖 {SITE_NAME}</a>
{NAV.format(base="")}
</div></header>

<section class="hero">
{chips}
<h1>把每一次"读不懂"，<br>变成一张讲得清楚的卡片</h1>
<p class="sub">{html_mod.escape(stage.get('副标题', ''))}</p>
<p class="stage-label">当前阶段：{html_mod.escape(stage.get('标签', ''))}</p>
</section>

<section class="cards">
<a class="card" href="print/{print_name}" download><div class="icon">🖨️</div><h3>打印包 · 点击下载</h3>
<p>A4{print_pages}四部分：语法与词汇过关 30 问（含答案）+ 高频易混词 30 组 + 作文句型速查 + 家长提问卡 30 问，打印店打开本页即可下载打印。</p></a>
<a class="card" href="plan.html"><div class="icon">📅</div><h3>中秋 3 天英语辅导计划</h3>
<p>9.25 真光卷摸底 + 语法地基 → 9.26 阅读主线突破 + 应用文机动 → 9.27 二中卷限时模拟与错题复盘，每天约 4 小时。</p></a>
<a class="card" href="holiday-framework.html"><div class="icon">🏗️</div><h3>长假专项复习设计框架</h3>
<p>中秋专项是首期实例：五步法 + 日拱四件 + 3天/7天模板。下一期专项按此框架生成。</p></a>
<a class="card" href="parent-guide.html"><div class="icon">👨‍👧</div><h3>家长英语速成指南 · 阅读与写作篇</h3>
<p>多年没碰英语也能陪学：阅读"三问批改法"、词汇"两轮听写"、作文"三眼看稿"，零基础也能用。</p></a>
<a class="card" href="kb/英语/素材与拓展/高二深化_英语_素材与拓展_广州三校高二上月考真题分析报告.html"><div class="icon">📊</div><h3>三校真题分析报告</h3>
<p>广州三校月考真题逐题归纳：阅读+七选五是最大公约数，应用文三校全考。<b>2026-12-27 已用当届（2026-2027）三校卷复核，主线不变</b>，并新增当届的听力、背诵段落填空两块提示；<b>期末考 2027.1.25–1.29</b>。</p></a>
<a class="card" href="kb/index.html"><div class="icon">📚</div><h3>英语知识库</h3>
<p>{counts['total']} 张卡片：{html_mod.escape(card_breakdown(counts))}，另有作文语料库与词汇表共 {counts['corpus']} 份，张张可打印。</p></a>
<a class="card" href="parent-questions.html"><div class="icon">🎤</div><h3>家长提问卡 · 30 问</h3>
<p>您照原话问、看关键词打钩：每天睡前 15 分钟费曼回讲（中文讲文章、讲方法），零英语基础也能用。</p></a>
<a class="card" href="kb/复盘追踪/艾宾浩斯复习日历_中秋起.html"><div class="icon">🗓️</div><h3>艾宾浩斯复习日历</h3>
<p>按 1/2/4/7/15 天记忆曲线排好的打卡表，12.28 起为单选周：每天必做只有 20 分钟。<b>已按官方校历接入期末倒计时——高中期末考 2027.1.25–1.29，1.30 起放寒假</b>，题目和答案由 AI 直接写进计划；孩子自己读题，家长全程不用读英语。</p></a>
<a class="card" href="kb/复盘追踪/每周自测清单_2026-12-27.html"><div class="icon">🎯</div><h3>本周自测清单 · 单选周</h3>
<p>59 问覆盖 10 张卡，本周必问 7 问、加餐 7 问；新问全是「现场题」——对着她当天刚做完的那 2 道单选题问，<b>每问都锚定了具体题号</b>。<b>卡 2（三大从句）与卡 3（非谓语）加问</b>：本周 10 道单选里 6 道考从句、3 道考非谓语。另附本周 V/G/L 分流靶子（逐题 10 行），<b>答案经 pypdf 逐题语义验证 + 详解考点逐条核对，10/10 通过</b>。</p></a>
<a class="card" href="kb/复盘追踪/下周复习计划_12月28日-2027年1月3日.html"><div class="icon">✅</div><h3>下周复习计划（单选周 · 期末前第 4 周）</h3>
<p>每天陪做题 20 分钟：<b>执信卷单项选择 10 题全文 + 答案 + 每题在考什么（中文）+ 干扰项错在哪，全部直接写在计划里</b>——不用翻 PDF、不用找页码、<b>家长全程不用读英语</b>，只做「计时」和「听她讲」两件事。这是三校卷里唯一我们从没做过的题型。<b>周日请拍 3 道题 + 拍课本目录页</b>（学校拼写题考的是课本单元词表）。</p></a>
<a class="card" href="mistake-intake.html"><div class="icon">📥</div><h3>考后错题入库</h3>
<p>月考后三步走：拍照 → 发给 AI → 收失分分析，错题按词汇型/语法型/逻辑型自动变卡片滚雪球。</p></a>
</section>

{todo_html}

{timeline_html}

<div class="support-band"><div class="inner">
<strong>给家长的话：</strong>您不需要会英语。您需要的一切都在<a href="parent-guide.html">《家长英语速成指南 · 阅读与写作篇》</a>里——
阅读三问批改法、词汇两轮听写、作文三眼看稿。您的角色是"提问的记者"，不是"讲课的老师"；
她的角色是"讲课的小老师"。先有关系，才有成绩。
</div></div>

<footer class="footer"><div class="wrap">
<span>陪伴申悦一路到 2028 高考</span>
<span>内容维护：修改 Markdown 源文件后运行 <code>python build_site.py</code> 重新生成</span>
</div></footer>
</body>
</html>
"""
    write(DOCS / "index.html", home)
    n += 1

    print(f"OK: built {n} pages -> {DOCS}")


if __name__ == "__main__":
    main()
