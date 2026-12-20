# -*- coding: utf-8 -*-
"""Insert an inline image+prompt gallery into README.md between markers.
Idempotent: re-running replaces only the managed block. Data from data/selected.json.
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START = "<!-- CARDS:START -->"
END = "<!-- CARDS:END -->"

def esc(s):
    return str(s).replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")

def main():
    db = json.load(open(os.path.join(ROOT, "data", "selected.json"), encoding="utf-8"))
    rows = [c for c in db if c.get("prompt") and c.get("thumbnail")]
    # prefer high-engagement cases
    rows = sorted(rows, key=lambda c: -(c.get("likes") or 0))[:30]
    out = [START,
           "## 🖼️ 图文案例速览（打开即看）", "",
           "> 精选带公开提示词的案例，图片为原帖/官方外链，提示词点开即可复制。完整 491 条见下方分类与 [SYNCED_CASES.md](SYNCED_CASES.md)。", ""]
    for c in rows:
        t = esc(c.get("title_zh") or c.get("title") or c.get("id"))
        url = c.get("x_url") or ""
        au = c.get("author") or c.get("author_name") or ""
        head = "**[%s](%s)**" % (t, url) if url.startswith("http") else "**%s**" % t
        if au:
            head += " · %s" % esc(str(au))
        if c.get("likes"):
            head += " · ❤ %s" % c["likes"]
        out += [head, "", '<img src="%s" width="240" alt="%s" />' % (c["thumbnail"], t.replace('"', "'")), "",
                "<details open><summary>📝 提示词（点击折叠/展开）</summary>", "",
                "```text", (c["prompt"] or "").strip(), "```", "", "</details>", "", "---", ""]
    out.append(END)
    section = "\n".join(out)

    path = os.path.join(ROOT, "README.md")
    md = open(path, encoding="utf-8").read()
    if START in md and END in md:
        md = md.split(START)[0] + section + md.split(END)[1]
    else:
        # insert after the intro block, before the first "## 目录 Contents"
        marker = "## 目录 Contents"
        if marker in md:
            md = md.replace(marker, section + "\n\n" + marker, 1)
        else:
            md = section + "\n\n" + md
    open(path, "w", encoding="utf-8").write(md)
    print("rendered %d cards" % len(rows))

if __name__ == "__main__":
    main()
