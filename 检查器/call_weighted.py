#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""调用加权命中率 + 模型版本对照（只读）。
关键：逐调用记录里 model 字段常在 providerData 内（字段名因平台而异），先探再取，不写死路径。
口径：调用加权=有缓存命中的调用数/总调用数；token加权=Σ缓存/Σ输入。两者分母不同，必须分开列。
用法: python call_weighted.py --dir <会话目录> [--day YYYY-MM-DD | --all] [--selftest]
"""
import os, sys, json, glob, time, collections, argparse

def find_model(obj):
    """在一条记录里找模型名：先看 message.model，再看 providerData.model/requestModelName。"""
    m = obj.get("message")
    if isinstance(m, dict) and m.get("model"): return str(m["model"])
    pd = obj.get("providerData")
    if isinstance(pd, dict):
        for k in ("requestModelName", "model", "requestModelId"):
            if pd.get(k): return str(pd[k])
    return "未知"

def collect(root, day, all_time):
    total = [0, 0, 0, 0]  # calls, hit_calls, in, cached
    by_model = collections.defaultdict(lambda: [0, 0, 0, 0])
    for path in glob.glob(os.path.join(root, "**", "*.jsonl"), recursive=True):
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
                if not all_time and d != day: continue
                a = int(u.get("input_tokens") or 0)
                c = int(u.get("cache_read_input_tokens") or 0)
                hit = 1 if c > 0 else 0
                for r in (total, by_model[find_model(o)]):
                    r[0] += 1; r[1] += hit; r[2] += a; r[3] += c
    return total, by_model

def selftest():
    assert find_model({"message": {"model": "m1"}}) == "m1"
    assert find_model({"providerData": {"requestModelName": "m2"}}) == "m2"
    assert find_model({}) == "未知"
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        day = time.strftime("%Y-%m-%d")
        p = os.path.join(d, "projA", "s.jsonl")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        rows = [
            {"timestamp": time.time()*1000, "providerData": {"model": "m1"}, "message": {"usage": {"input_tokens": 100, "cache_read_input_tokens": 80, "output_tokens": 10}}},
            {"timestamp": time.time()*1000, "providerData": {"model": "m1"}, "message": {"usage": {"input_tokens": 100, "cache_read_input_tokens": 0, "output_tokens": 10}}},
        ]
        with open(p, "w", encoding="utf-8") as f:
            for r in rows: f.write(json.dumps(r)+"\n")
        total, by = collect(d, day, False)
        assert total == [2, 1, 200, 80], total
    print("[selftest] call_weighted OK")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", help="会话 jsonl 根目录")
    ap.add_argument("--day", help="YYYY-MM-DD")
    ap.add_argument("--all", action="store_true", help="全量")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest: selftest(); return
    if not args.dir: ap.error("请提供 --dir，或 --selftest")
    day = args.day or time.strftime("%Y-%m-%d")
    total, by = collect(args.dir, day, args.all)
    scope = "全量" if args.all else day
    print(f"== 调用加权命中率（{scope}）==")
    print(f"调用加权 = {total[1]:,}/{total[0]:,} = {total[1]/total[0]*100 if total[0] else 0:.2f}%（每次算一票，cache_read>0 即命中）")
    print(f"token加权 = {total[3]:,}/{total[2]:,} = {total[3]/total[2]*100 if total[2] else 0:.2f}%（Σ命中/Σ输入，不含输出）")
    print("两口径分母不同、数值必然不同，分开列不互相替代。\n")
    print(f"{'模型':<22s} {'调用':>7s} {'调用命中':>9s} {'token命中':>10s}")
    for m, r in sorted(by.items(), key=lambda x: -x[1][2])[:20]:
        print(f"{m[:22]:<22s} {r[0]:>7,d} {r[1]/r[0]*100 if r[0] else 0:>8.2f}% {r[3]/r[2]*100 if r[2] else 0:>9.2f}%")

if __name__ == "__main__":
    main()
