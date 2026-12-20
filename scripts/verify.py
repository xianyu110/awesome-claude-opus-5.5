#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Integrity check + index rebuild for curated case collections.

This repo's cases come from a curated X-thread dataset (no GitHub upstream to
sync). The daily Action verifies data integrity and rebuilds the derived index
so the collection stays consistent and reproducible.

Writes:
  SYNCED_CASES.md  case index (rebuilt from cases.json)
  data/health.json integrity report
"""
import os, json, time, hashlib, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CASES = os.path.join(ROOT, "cases.json")
INDEX = os.path.join(ROOT, "SYNCED_CASES.md")
HEALTH = os.path.join(ROOT, "data", "health.json")


def load_cases():
    with open(CASES, encoding="utf-8") as f:
        d = json.load(f)
    return d if isinstance(d, list) else d.get("cases", [])


def check(cases):
    issues = []
    seen_ids, seen_urls = set(), set()
    required = ["id", "category", "title_zh", "url"]
    for i, c in enumerate(cases):
        for k in required:
            if not c.get(k):
                issues.append("case[%d] missing %s" % (i, k))
        cid = str(c.get("id"))
        if cid in seen_ids:
            issues.append("duplicate id: " + cid)
        seen_ids.add(cid)
        u = c.get("url", "")
        if u and u in seen_urls:
            issues.append("duplicate url: " + u[:60])
        seen_urls.add(u)
    return {
        "total": len(cases),
        "with_demo": sum(1 for c in cases if c.get("demo_url")),
        "with_prompt": sum(1 for c in cases if c.get("prompt_included") == "yes" or c.get("prompt")),
        "categories": len(set(c.get("category") for c in cases)),
        "issues": issues[:50],
        "issue_count": len(issues),
    }


def write_index(cases, stats):
    lines = ["# Opus 5.5 案例索引", "",
             "> 共 **%d** 条案例，校验：**%s**。" % (stats["total"], stats["checked_at"]),
             "", "## 分类统计", "", "| 分类 | 案例数 |", "|---|---:|"]
    by_cat = {}
    for c in cases:
        by_cat.setdefault(c.get("category") or "Other", []).append(c)
    for cat in sorted(by_cat):
        lines.append("| %s | %d |" % (cat, len(by_cat[cat])))
    lines += ["", "## 案例目录", ""]
    for cat in sorted(by_cat):
        lines.append("### %s（%d）" % (cat, len(by_cat[cat])))
        lines.append("")
        for c in by_cat[cat]:
            title = c.get("title_zh") or c.get("title") or str(c.get("id"))
            url = c.get("url") or ""
            bits = ["- [%s](%s)" % (title, url)] if url else ["- %s" % title]
            if c.get("author"):
                bits.append(" — %s" % c["author"])
            if c.get("demo_url"):
                bits.append(" · [试玩](%s)" % c["demo_url"])
            lines.append("".join(bits))
        lines.append("")
    with open(INDEX, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main():
    cases = load_cases()
    stats = check(cases)
    stats["checked_at"] = time.strftime("%Y-%m-%d %H:%M (UTC+8)", time.gmtime(time.time() + 8 * 3600))
    stats["digest"] = hashlib.sha256(
        json.dumps(cases, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()[:16]
    os.makedirs(os.path.dirname(HEALTH), exist_ok=True)
    with open(HEALTH, "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)
        f.write("\n")
    write_index(cases, stats)
    print("[verify] cases=%d categories=%d issues=%d digest=%s" %
          (stats["total"], stats["categories"], stats["issue_count"], stats["digest"]))
    if stats["issues"]:
        for s in stats["issues"][:10]:
            print("[verify] issue:", s)


if __name__ == "__main__":
    main()
