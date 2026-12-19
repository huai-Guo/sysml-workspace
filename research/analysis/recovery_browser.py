"""Standalone local evidence viewer. All model text is escaped before embedding."""

from __future__ import annotations

import difflib
import sys
from html import escape as esc
from pathlib import Path

from research.analysis.recovery_panel import ROOT, sha
from research.analysis.recovery_replication import DIR, responses, tasks2
from research.analysis.recovery_score import proposals
from research.analysis.recovery_summary import read

TITLES = {
    "gain": "双评改进",
    "disagree": "评审分歧",
    "fallback": "编译失败，回退",
    "unchanged": "未修改",
    "loss": "双评退化",
    "mixed": "得失混合",
    "unknown": "证据不足",
    "equal": "无差异",
    "format_error": "补丁格式错误",
}
METHODS = {
    "history": "带前稿",
    "single": "仅通过稿",
    "direct": "直接复核",
    "evidence": "差分与反例",
    "intersection": "共同修改",
    "unanimous": "整稿一致",
}
STYLE = """
*{box-sizing:border-box}body{margin:0;background:#f3f6f6;color:#183747;font:16px/1.65 system-ui,sans-serif}
main{max-width:1060px;margin:auto;padding:35px 20px 90px}small{color:#256d6d;letter-spacing:1.3px}
h1{font-size:clamp(24px,4vw,35px);margin:7px 0}h2{font-size:22px}p{max-width:900px}
nav{display:flex;gap:10px;flex-wrap:wrap;align-items:center;position:sticky;top:0;padding:12px 0;background:#f3f6f6;z-index:1}
input,select{border-radius:7px;border:1px solid #b2c7cb;padding:9px;background:white;color:#183747;font:inherit;font-size:14px}
input{flex:1;min-width:160px}
article{background:white;padding:16px 22px;border:1px solid #d8e1e3;border-radius:10px;margin:12px 0}
summary{cursor:pointer;font-weight:600}article>details>summary{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}
summary span{font-size:13px;color:#48646b}b{font-weight:600}i{color:#086656;font-style:normal}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f4f7fa;padding:15px;border-radius:6px;font:13px/1.55 monospace}
section{padding:16px 0;border-top:1px solid #dae3e7}section p{font-size:14px}section b{margin-right:10px}
ins,del{text-decoration:none;display:block}ins{background:#dcf5e6;color:#105334}del{background:#ffe3db;color:#832d1b}
pre span{display:block}details details summary{font-size:14px;color:#3a6477}em{font-style:normal;font-size:13px}
"""


def diff(a, b):
    rows = []
    for line in difflib.unified_diff(a.splitlines(), b.splitlines(), n=2, lineterm=""):
        tag = {"+": "ins", "-": "del"}.get(line[:1], "span")
        rows.append(f"<{tag}>{esc(line)}</{tag}>")
    return "<pre>" + "".join(rows) + "</pre>"


def reviews(prefix):
    votes = {}
    for who in "UV":
        mapping = read(prefix + who + ".map")
        for v in read(prefix + who + ".json"):
            m = mapping[v["id"]]
            chosen = v["verdict"]
            label = (
                ("改稿" if m["new"] == chosen else "原稿")
                if chosen in "AB"
                else TITLES[chosen]
            )
            votes.setdefault(m["ticket"], []).append(
                f"<p>评审 {who} · {label}　{esc(v['reason'])}</p>"
            )
    return votes


def page():
    cards = []
    raw = {}
    for n, r, reader, method, text in tasks2():
        patch, _meta = responses(n, r, reader, text, DIR / "replies")
        raw.setdefault(n, (r, {}))[1][method] = patch
    h3 = {n: (r, v) for n, r, v, _ in proposals(ROOT / "replies") if r["set"] == "H"}
    for prefix, source in [("replication/", raw), ("", h3)]:
        group = "复验" if prefix else "H3"
        scores = read(prefix + "summary.json")
        votes = reviews(prefix)
        for row in read(prefix + "results.json"):
            if row["n"] not in source:
                continue
            n = row["n"]
            r, variants = source[n]
            base = r["candidate"] if row.get("label") != "invalid" else r["before"]
            labels = []
            sections = []
            for method, proposal in variants.items():
                o = row["outputs"][method]
                assert o["proposal"] == sha(proposal)
                label = (
                    scores[method]["results"][n]
                    if prefix
                    else scores["history"][method]["rows"][n]["outcome"]
                )
                labels.append(METHODS[method] + " " + TITLES[label])
                msg = "".join(votes.get(o.get("ticket"), []))
                if not o["valid"]:
                    msg += "<p>未采用。" + esc(" / ".join(o["errors"])) + "</p>"
                delta = diff(base, proposal) if proposal != base else ""
                sections.append(
                    f"<section><b>{METHODS[method]}</b><i>{TITLES[label]}</i>{msg}{delta}</section>"
                )
            alarm = (row["outputs"]["history"] if prefix else row["replies"]["direct"])[
                "loss"
            ]
            alert = "有退化告警" if alarm else "无退化告警"
            title = esc(f"{group} {n}　{row['sample']} · {row['model']}")
            note = " ｜ ".join(labels[:2])
            cards.append(f"""<article data-set="{group}" data-alert="{int(alarm)}"><details><summary>{title}<span>{note}</span></summary>
            <p>{esc(r["requirement"])}</p><p>带历史的直接复核判定为{alert}。这只反映修复者当时的判断。</p>
            <details><summary>查看原策略实际保留稿</summary><pre>{esc(base)}</pre></details>
            {"".join(sections)}</details></article>""")
    assert len(cards) == 45
    return f"""<!DOCTYPE html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>SysML v2 语义修复证据</title>
    <style>{STYLE}</style><main><small>SYSML V2　 /　开发集　 /　PILOT 0.63.1</small>
    <h1>编译通过后，哪些需求仍没实现？</h1>
    <p>24 份独立需求复验中，带前稿复核有 15 份获双评改进，其中 11 份没有新增退化告警。另收录 H3 的 21 对历史样本。建议从 043、072、083 或 084 开始核查。</p>
    <p>展开每份记录可见书面需求、原策略输出、代码差异和两名匿名模型评审的理由。红色为删除，绿色为新增。编译失败的差异只供诊断。各方法相同的结果共用评审。双评改进只表示相对改善。</p>
    <nav><select id="batch"><option value="">全部批次</option><option>复验</option><option>H3</option></select><select id="alarm"><option value="">全部告警状态</option><option value="0">无退化告警</option><option value="1">有退化告警</option></select><input type="search" id="query" placeholder="搜索需求编号、模型或代码"><em id="count">45 份</em></nav>
    {"".join(cards)}</main>
    <script>const el=id=>document.getElementById(id);function update(){{let n=0;for(const a of document.querySelectorAll("article")){{a.hidden=!!((el('batch').value&&el('batch').value!==a.dataset.set)||(el('alarm').value&&el('alarm').value!==a.dataset.alert)||!a.textContent.toLowerCase().includes(el('query').value.toLowerCase().trim()));if(!a.hidden)n++}}el('count').textContent=n+' 份'}}document.addEventListener('input',update);document.addEventListener('change',update)</script></html>"""


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(page(), encoding="utf8")
