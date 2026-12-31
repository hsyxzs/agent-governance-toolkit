#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""稳定前缀检查器（只读）：扫指令文件开头，检出动态内容是否混进静态前缀。
原理：缓存命中依赖前缀稳定；开头放了时间戳/随机ID/每轮变的内容，会让整条前缀失效。
用法: python prefix_check.py --files <文件1> <文件2> ... [--lines 15] [--selftest]
"""
import os, sys, re, argparse

PATS = [
    ("ISO时间戳", re.compile(r"20\d{2}-\d{2}-\d{2}[T ]\d{2}:\d{2}")),
    ("UUID/随机ID", re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I)),
    ("长随机串", re.compile(r"\b[0-9a-f]{16,}\b", re.I)),
    ("绝对路径", re.compile(r"([A-Za-z]:\\|/(Users|home|root)/)")),
    ("每轮变标记", re.compile(r"current_time|每次检索结果|每轮刷新", re.I)),
]

def check_file(path, n):
    if not os.path.exists(path):
        return {"file": path, "status": "MISSING", "hits": []}
    lines = open(path, encoding="utf-8", errors="replace").read().splitlines()[:n]
    hits = []
    for i, ln in enumerate(lines, 1):
        for name, pat in PATS:
            if pat.search(ln):
                hits.append((i, name, ln.strip()[:70]))
    return {"file": path, "status": "WARN" if hits else "OK", "hits": hits}

def selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        good = os.path.join(d, "good.md")
        bad = os.path.join(d, "bad.md")
        open(good, "w", encoding="utf-8").write("# Title\n\nA stable prefix.\n")
        open(bad, "w", encoding="utf-8").write("# Title\n\n2026-12-16T12:00 id=550e8400-e29b-41d4-a716-446655440000\n")
        assert check_file(good, 15)["status"] == "OK"
        r = check_file(bad, 15)
        assert r["status"] == "WARN" and len(r["hits"]) >= 2, r
    print("[selftest] prefix_check OK")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--files", nargs="*", help="要检查的指令文件")
    ap.add_argument("--lines", type=int, default=15, help="检查开头几行，默认15")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest: selftest(); return
    if not args.files: ap.error("请提供 --files <文件...>，或 --selftest")
    print("== 稳定前缀检查（文件开头）==")
    ok = 0
    for f in args.files:
        r = check_file(f, args.lines)
        print(f"[{r['status']}] {f}")
        for line, kind, text in r["hits"]:
            print(f"    L{line} {kind}: {text}")
        ok += (r["status"] == "OK")
    print(f"\n结论：{ok}/{len(args.files)} 个前缀干净。")
    print("注：本检查只看文件开头文本，不是平台实际注入的实测；命中需人工确认是否真进前缀。")

if __name__ == "__main__":
    main()
