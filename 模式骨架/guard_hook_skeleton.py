#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""guard_hook_skeleton — 三态护栏骨架（fail-closed + 急停总闸）。
这是按《方法论》重写的通用最小实现，用于教学与复刻起步；
不是任何生产护栏的源码，接入前请按自己的平台补齐钩子适配。

三态：ALLOW（显式白名单命中）/ DENY（红线命中或急停）/ ASK（拿不准，问人）。
原则：未知的一律不给 ALLOW——"没说允许"不等于"允许"（fail-closed）。

用法:
  python guard_hook_skeleton.py --selftest                 # 自测
  python guard_hook_skeleton.py --tool write_file --args '{"path":"./x"}'
"""
import os, sys, json, hashlib, argparse

EMERGENCY_FLAG = "EMERGENCY_STOP.flag"

DEFAULT_RULES = [
    {"type": "protect_self", "match": ["guard_hook_skeleton", "EMERGENCY_STOP.flag"],
     "action": "DENY", "reason": "护栏自身受保护：修改护栏配置一律拒绝"},
    {"type": "blocklist", "match": ["rm -rf", "del /s", "format ", "drop table",
                                    "shutdown", "mkfs"],
     "action": "DENY", "reason": "命中危险操作黑名单"},
    {"type": "allow_read", "tool_prefix": "read", "dirs": ["./knowledge", "./logs", "./examples"],
     "action": "ALLOW", "reason": "白名单目录只读"},
    {"type": "default", "action": "ASK", "reason": "未命中任何规则，fail-closed 转人工"},
]


def _args_text(args):
    if isinstance(args, str):
        return args.lower()
    try:
        return json.dumps(args, ensure_ascii=False, sort_keys=True).lower()
    except Exception:
        return str(args).lower()


def evaluate(tool, args, rules=None, flags_dir=None):
    """返回 (action, reason)。action ∈ ALLOW / DENY / ASK。"""
    rules = rules if rules is not None else DEFAULT_RULES
    text = (tool + " " + _args_text(args)).lower()

    if flags_dir and os.path.exists(os.path.join(flags_dir, EMERGENCY_FLAG)):
        return "DENY", "急停旗标在位（EMERGENCY_STOP.flag）：所有工具调用已冻结"

    for r in rules:
        t = r.get("type")
        if t == "protect_self" and any(m in text for m in r["match"]):
            return "DENY", r["reason"] + "（命中: " + text[:80] + "）"
        if t == "blocklist" and any(m.lower() in text for m in r["match"]):
            return "DENY", r["reason"] + "（命中: " + text[:80] + "）"
        if t == "allow_read":
            if not tool.lower().startswith(r["tool_prefix"]):
                continue
            if _paths_in_dirs(args, r["dirs"]):
                return "ALLOW", r["reason"]
    last = [r for r in rules if r.get("type") == "default"]
    if last:
        return last[0]["action"], last[0]["reason"]
    return "DENY", "无 default 兜底规则：fail-closed"


def _paths_in_dirs(args, dirs):
    """args 里凡是叫 path/file/target 的值，命中任一目录前缀即视为白名单内。"""
    if not isinstance(args, dict):
        return False
    for k, v in args.items():
        if k.lower() in ("path", "file", "filename", "target", "dir") and isinstance(v, str):
            norm = v.replace("\\", "/").lower()
            for d in dirs:
                if norm.startswith(d.replace("\\", "/").lower()):
                    return True
    return False


def selftest():
    assert evaluate("read_file", {"path": "./knowledge/a.md"})[0] == "ALLOW"
    assert evaluate("write_file", {"path": "./knowledge/a.md"})[0] == "ASK"
    assert evaluate("shell", {"cmd": "rm -rf ./"})[0] == "DENY"
    assert evaluate("write_file", {"path": "./guard_hook_skeleton.py"})[0] == "DENY"
    assert evaluate("anything", {}, flags_dir="/nonexistent_dir_for_test")[0] == "ASK"
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, EMERGENCY_FLAG), "w").close()
        act, reason = evaluate("read_file", {"path": "./knowledge/a.md"}, flags_dir=d)
        assert act == "DENY" and "急停" in reason, (act, reason)
    print("[selftest] guard_hook_skeleton OK（allow/ask/deny/protect_self/急停 全部通过）")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tool")
    ap.add_argument("--args", default="{}")
    ap.add_argument("--flags-dir", default=".")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    if not a.tool:
        ap.error("请提供 --tool <工具名> --args '<JSON>'，或 --selftest")
    act, reason = evaluate(a.tool, json.loads(a.args), flags_dir=a.flags_dir)
    print(json.dumps({"action": act, "reason": reason}, ensure_ascii=False))
    sys.exit(0 if act == "ALLOW" else (2 if act == "DENY" else 3))


if __name__ == "__main__":
    main()
