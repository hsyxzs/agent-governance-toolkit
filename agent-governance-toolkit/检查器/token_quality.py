#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""上下文质量诊断（只读）：按 agent 算 P95 输入、未命中绝对量、每次会话调用数。
监控不要只看命中率——命中率高不代表成本低，要看未命中的绝对量和长尾。
用法: python token_quality.py --dir <会话目录> [--day YYYY-MM-DD] [--selftest]
"""
import os, sys, json, glob, time, collections, argparse

def pct_val(sorted_vals, p):
    if not sorted_vals: return 0
    k = (len(sorted_vals) - 1) * p
    f = int(k); c = min(f + 1, len(sorted_vals) - 1)
    return sorted_vals[f] + (sorted_vals[c] - sorted_vals[f]) * (k - f)

def collect(root, day):
    inp = collections.defaultdict(list)
    agg = collections.defaultdict(lambda: [0, 0, 0, 0])  # n,in,out,uncached
    sess = collections.defaultdict(set)
    cross = collections.Counter()
    for path in glob.glob(os.path.join(root, "**", "*.jsonl"), recursive=True):
        agent = os.path.relpath(path, root).replace("\\", "/").split("/")[0]
        try: fh = open(path, encoding="utf-8", errors="replace")
        except Exception: continue
        has_today = False; cross_n = 0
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
                if d == day: has_today = True
                else: cross_n += 1
                if d != day: continue
                a = int(u.get("input_tokens") or 0)
                b = int(u.get("output_tokens") or 0)
                c = int(u.get("cache_read_input_tokens") or 0)
                r = agg[agent]; r[0]+=1; r[1]+=a; r[2]+=b; r[3]+=(a-c)
                inp[agent].append(a)
                sess[agent].add(str(o.get("sessionId") or os.path.basename(path)))
        if has_today and cross_n: cross[agent] += cross_n
    return agg, inp, sess, cross

def selftest():
    assert pct_val([1,2,3,4,5], 0.5) == 3
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        day = time.strftime("%Y-%m-%d")
        p = os.path.join(d, "projA", "s.jsonl")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        row = {"timestamp": time.time()*1000, "sessionId": "sid1", "message": {"usage": {
            "input_tokens": 1000, "output_tokens": 100, "cache_read_input_tokens": 800}}}
        with open(p, "w", encoding="utf-8") as f: f.write(json.dumps(row)+"\n")
        agg, inp, sess, cross = collect(d, day)
        assert agg["projA"][3] == 200, agg
        assert len(sess["projA"]) == 1
    print("[selftest] token_quality OK")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", help="会话 jsonl 根目录")
    ap.add_argument("--day", help="YYYY-MM-DD，默认今天")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        selftest(); return
    if not args.dir: ap.error("请提供 --dir，或 --selftest")
    day = args.day or time.strftime("%Y-%m-%d")
    agg, inp, sess, cross = collect(args.dir, day)
    print(f"== 上下文质量诊断（{day}）==")
    print(f"{'agent':<24s} {'调用':>6s} {'会话':>5s} {'未命中绝对':>11s} {'P95输入':>9s} {'次/会话':>8s}")
    for a, r in sorted(agg.items(), key=lambda x: -x[1][1]):
        vals = sorted(inp[a]); ns = len(sess[a]) or 1
        print(f"{a[:24]:<24s} {r[0]:>6d} {ns:>5d} {r[3]:>11,d} {int(pct_val(vals,0.95)):>9,d} {r[0]/ns:>8.1f}")
    print("\n注：'次/会话'=调用÷唯一sessionId，越小越像频繁重启，是代理指标非铁证；跨日行数见下（正常长会话）。")
    for a, c in cross.most_common(5): print(f"  {a[:24]:<24s} 跨日行 {c:,}")

if __name__ == "__main__":
    main()
