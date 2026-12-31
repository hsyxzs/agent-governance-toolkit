#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""audit_chain — append-only 哈希审计链（最小可复刻实现）。
每行 = {"ts", "prev", "hash", "event"}；hash = sha256(prev + 规范化 event)。
只允许追加；篡改任意一行，其后的全部哈希断链，verify 必然报 FAIL 并给出断点。

敏感参数只记哈希不记明文（args_hash = sha256(明文)），审计文件本身不泄密。
用法:
  python audit_chain.py --selftest
  python audit_chain.py --file ./audit.jsonl append --event '{"event":"DENY","tool":"shell"}'
  python audit_chain.py --file ./audit.jsonl verify
"""
import os, sys, json, hashlib, time, argparse

GENESIS = "GENESIS"


def _h(prev, event):
    canon = json.dumps(event, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256((prev + canon).encode("utf-8")).hexdigest()


class AuditChain:
    def __init__(self, path):
        self.path = path
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    def append(self, event):
        prev = GENESIS
        if os.path.exists(self.path) and os.path.getsize(self.path) > 0:
            with open(self.path, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        prev = json.loads(line)["hash"]
        row = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "prev": prev,
               "hash": _h(prev, event), "event": event}
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        return row["hash"]

    def verify(self):
        """返回 (ok, first_bad_lineno)。行号从 1 起；ok=True 时 bad 为 None。"""
        prev = GENESIS
        bad = None
        if not os.path.exists(self.path):
            return True, None
        with open(self.path, encoding="utf-8") as f:
            for i, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                row = json.loads(line)
                if row.get("prev") != prev or row.get("hash") != _h(prev, row.get("event")):
                    if bad is None:
                        bad = i
                    return False, bad
                prev = row["hash"]
        return True, None

    def args_hash(self, plaintext):
        return hashlib.sha256(plaintext.encode("utf-8")).hexdigest()[:16]


def selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "audit.jsonl")
        ac = AuditChain(p)
        ac.append({"event": "TOOL_CALL", "tool": "read_file"})
        ac.append({"event": "DENY", "tool": "shell", "why": "blocklist"})
        ac.append({"event": "EMERGENCY_STOP_ON"})
        ok, bad = ac.verify()
        assert ok and bad is None, (ok, bad)
        lines = open(p, encoding="utf-8").read().splitlines()
        tampered = json.loads(lines[1])
        tampered["event"]["why"] = "清洗成正常"
        lines[1] = json.dumps(tampered, ensure_ascii=False)
        open(p, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        ok, bad = ac.verify()
        assert not ok and bad == 2, (ok, bad)
        ac2 = AuditChain(os.path.join(d, "b.jsonl"))
        assert len(ac2.args_hash("secret123")) == 16
    print("[selftest] audit_chain OK（追加/校验/篡改必被发现/参数脱敏）")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default="./audit.jsonl")
    ap.add_argument("cmd", nargs="?", choices=["append", "verify"])
    ap.add_argument("--event", help='JSON 字符串，如 \'{"event":"DENY"}\'')
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    ac = AuditChain(a.file)
    if a.cmd == "append":
        if not a.event:
            ap.error("append 需要 --event '<JSON>'")
        print("appended:", ac.append(json.loads(a.event)))
    elif a.cmd == "verify":
        ok, bad = ac.verify()
        print("chain OK" if ok else f"CHAIN BROKEN at line {bad} —— 存在篡改或断链")
        sys.exit(0 if ok else 1)
    else:
        ap.error("请给出命令：append 或 verify（或 --selftest）")


if __name__ == "__main__":
    main()
