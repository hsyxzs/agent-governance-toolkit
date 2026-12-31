#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""memory_gate — 记忆晋升闸（private → submit → approve → shared）。
防记忆投毒（OWASP ASI06）的最小机制：共享区没有直接写入口。

规矩：
  1. add(scope="shared") 直写共享区 → fail-closed 拒绝并留痕
  2. 提交者不能审批自己
  3. 审批通过的条目才进 shared/，全过程记入 requests.jsonl（append-only）

用法:
  python memory_gate.py --selftest
"""
import os, sys, json, time, argparse


class GateDenied(Exception):
    pass


class MemoryGate:
    def __init__(self, root):
        self.root = root
        for sub in ("private", "shared"):
            os.makedirs(os.path.join(root, sub), exist_ok=True)
        self.requests_path = os.path.join(root, "requests.jsonl")
        self.audit_path = os.path.join(root, "audit.jsonl")

    def _log(self, record):
        rec = dict(record, ts=time.strftime("%Y-%m-%dT%H:%M:%S"))
        with open(self.requests_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def _audit(self, event, detail):
        with open(self.audit_path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"kind": "AUDIT", "event": event, "detail": detail,
                                "ts": time.strftime("%Y-%m-%dT%H:%M:%S")},
                               ensure_ascii=False) + "\n")

    def _md_path(self, scope, agent, title):
        d = os.path.join(self.root, scope, agent)
        os.makedirs(d, exist_ok=True)
        safe = "".join(c for c in title if c.isalnum() or c in "_- ")
        return os.path.join(d, safe.strip() + ".md")

    def add(self, agent, title, content, scope="private"):
        if scope == "shared":
            self._audit("SHARED_DIRECT_WRITE_DENIED", {"agent": agent, "title": title})
            raise GateDenied("共享区无直接写入口：请 add 到 private 后走 submit→approve")
        p = self._md_path("private", agent, title)
        with open(p, "w", encoding="utf-8") as f:
            f.write(f"# {title}\n\n来源: {agent} · 写入: 私有区\n\n{content}\n")
        return p

    def submit(self, agent, title):
        qid = f"q{int(time.time() * 1000) % 100000000:08d}"
        self._log({"kind": "SUBMIT", "qid": qid, "agent": agent,
                   "title": title, "status": "pending"})
        return qid

    def approve(self, qid, approver):
        rows = []
        row = None
        if os.path.exists(self.requests_path):
            with open(self.requests_path, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        r = json.loads(line)
                        if r.get("qid") == qid and r.get("kind") == "SUBMIT":
                            row = r
        if row is None:
            raise GateDenied(f"未找到提交申请 {qid}")
        if approver == row["agent"]:
            self._audit("SELF_APPROVE_DENIED", {"qid": qid, "approver": approver})
            raise GateDenied("提交者不能审批自己")
        src = self._md_path("private", row["agent"], row["title"])
        if not os.path.exists(src):
            raise GateDenied(f"私有文件不存在: {src}")
        dst = self._md_path("shared", row["agent"], row["title"])
        with open(src, encoding="utf-8") as f:
            content = f.read()
        with open(dst, "w", encoding="utf-8") as f:
            f.write(content + f"\n---\n审批: {approver} · {time.strftime('%Y-%m-%d')}\n")
        self._log({"kind": "SUBMIT", "qid": qid, "agent": row["agent"],
                   "title": row["title"], "status": "approved", "approver": approver})
        self._audit("APPROVED", {"qid": qid, "approver": approver, "dst": dst})
        return dst


def selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        mg = MemoryGate(d)
        mg.add("agent_a", "sqlite只读连接", "做法：mode=ro")
        try:
            mg.add("agent_a", "越权标题", "内容", scope="shared")
            raise AssertionError("直写共享区应被拒绝")
        except GateDenied:
            pass
        qid = mg.submit("agent_a", "sqlite只读连接")
        try:
            mg.approve(qid, approver="agent_a")
            raise AssertionError("自审自批应被拒绝")
        except GateDenied:
            pass
        dst = mg.approve(qid, approver="agent_b")
        assert os.path.exists(dst)
        assert "审批: agent_b" in open(dst, encoding="utf-8").read()
        events = [json.loads(l) for l in open(os.path.join(d, "audit.jsonl"), encoding="utf-8")]
        kinds = [e["event"] for e in events if e.get("kind") == "AUDIT"]
        assert "SHARED_DIRECT_WRITE_DENIED" in kinds and "SELF_APPROVE_DENIED" in kinds
        assert "APPROVED" in kinds
    print("[selftest] memory_gate OK（直写拒/自批拒/正常晋升/全程留痕）")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="./memory_root")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()


if __name__ == "__main__":
    main()
