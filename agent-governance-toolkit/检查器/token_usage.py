#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""session token 用量聚合（只读）。
扫指定目录下所有 .jsonl，逐行取 message.usage 的 input/output/cache_read 聚合。
归日用行内 timestamp（毫秒），不用文件 mtime（跨天会话会偏向最后写入日）。
用法: python token_usage.py --dir <会话目录> [--day YYYY-MM-DD] [--selftest]
"""
import os, sys, json, glob, time, collections, argparse

def aliases_from(path):
    if not path or not os.path.exists(path):
        return {}
    try:
        return json.load(open(path, encoding="utf-8")).get("aliases", {})
    except Exception:
        return {}

def agent_of(path, root, aliases):
    rel = os.path.relpath(path, root).replace("\\", "/")
    proj = rel.split("/")[0]
    return aliases.get(proj, proj)

def collect(root, day, aliases):
    total = [0, 0, 0, 0]  # n,in,out,cached
    by_agent = collections.defaultdict(lambda: [0, 0, 0, 0])
    for path in glob.glob(os.path.join(root, "**", "*.jsonl"), recursive=True):
        agent = agent_of(path, root, aliases)
        try: fh = open(path, encoding="utf-8", errors="replace")
        except Exception: continue
        with fh:
            for line in fh:
                if '"usage"' not in line or '"timestamp"' not in line: continue
                try: o = json.loads(line)
                except Exception: continue
                if not isinstance(o, dict): continue
                u = (o.get("message") or {}).get("usage") if isinstance(o.get("message"), dict) else None
                ts = o.get("timestamp")
                if not isinstance(u, dict) or "input_tokens" not in u: continue
                if not isinstance(ts, (int, float)) or ts <= 1e12: continue
                d = time.strftime("%Y-%m-%d", time.localtime(ts / 1000.0))
                if day and d != day: continue
                a = int(u.get("input_tokens") or 0)
                b = int(u.get("output_tokens") or 0)
                c = int(u.get("cache_read_input_tokens") or 0)
                for r in (total, by_agent[agent]):
                    r[0] += 1; r[1] += a; r[2] += b; r[3] += c
    return total, by_agent

def pct(c, i):
    return 100.0 * c / i if i else 0

def selftest():
    assert pct(80, 100) == 80.0
    assert pct(0, 0) == 0.0
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        sub = os.path.join(d, "projA", "s.jsonl")
        os.makedirs(os.path.dirname(sub), exist_ok=True)
        row = {"timestamp": 1765000000000, "message": {"usage": {
            "input_tokens": 1000, "output_tokens": 100, "cache_read_input_tokens": 800}}}
        with open(sub, "w", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
        total, by = collect(d, None, {})
        assert total == [1, 1000, 100, 800], total
        assert "projA" in by
    print("[selftest] token_usage OK")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", help="会话 jsonl 根目录")
    ap.add_argument("--day", help="只统计某天 YYYY-MM-DD")
    ap.add_argument("--alias", help="可选：agent 归并映射 JSON")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        selftest(); return
    if not args.dir:
        ap.error("请提供 --dir <会话目录>，或 --selftest")
    aliases = aliases_from(args.alias)
    total, by = collect(args.dir, args.day, aliases)
    print(f"== token 用量（范围={args.day or '全部'}）==")
    print(f"调用={total[0]:,} 输入={total[1]:,} 输出={total[2]:,} 缓存命中={total[3]:,} "
          f"命中率={pct(total[3], total[1]):.2f}%")
    print(f"归并后 agent 数={len(by)}")
    for a, r in sorted(by.items(), key=lambda x: -x[1][1])[:20]:
        print(f"  {a[:30]:<30s} n={r[0]:<6d} in={r[1]:>12,d} hit={pct(r[3], r[1]):.2f}%")

if __name__ == "__main__":
    main()
