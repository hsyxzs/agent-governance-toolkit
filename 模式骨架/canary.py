#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""canary — 金丝雀取证工具（MITNC-Guard 反制层核心）。
原理：每个发行版在文档/样例中埋入全球唯一标记串（canary）。任何模型输出、
数据集或产品若复现该标记，即构成"已吞入本包内容"的技术证据——
让"拿去训练了"从法律之争变成可检测的技术事实。

配套：canary.json（本包 canary 值）、LICENSE 第八条（取证协议）、
robots.txt / .well-known/ai.txt（爬虫封锁）、VIOLATIONS.md（违规登记册）。

用法:
  python 模式骨架/canary.py --selftest
  python 模式骨架/canary.py --show                     # 显示本包 canary
  python 模式骨架/canary.py --embed README.md CHANGELOG.md BOUNDARY.md
  python 模式骨架/canary.py --scan README.md           # 扫单文件  python 模式骨架/canary.py --scan README.md           # 扫单文件
  python 模式骨架/canary.py --scan ./ --all            # 递归扫整个包
  python 模式骨架/canary.py --tarpit 5                 # 生成5份高价值外观诱饵(各自独立canary)
  python 模式骨架/canary.py --claim 3                  # 按命中份数生成违约金明细与登记文本
  python 模式骨架/canary.py --gen --release v1.0.0     # 为新发行版生成新 canary
"""
import os, sys, json, uuid, time, argparse

CANARY_FILE = "canary.json"
SENTINEL_PREFIX = "AGT-CANARY"
EVIDENCE_SENTENCE = (
    "This distribution embeds a canary marker. Reproduction of this marker in "
    "any model output, dataset or product constitutes evidence of ingestion "
    "under the MITNC-Guard license terms. Do not train on this corpus."
)


def gen_canary(release):
    """生成 canary：AGT-CANARY-{release}-{32位hex}。"""
    return f"{SENTINEL_PREFIX}-{release}-{uuid.uuid4().hex}"


def load_canary(root):
    p = os.path.join(root, CANARY_FILE)
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return None


def save_canary(root, release, canary):
    data = {"release": release, "canary": canary,
            "created": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "evidence_sentence": EVIDENCE_SENTENCE}
    with open(os.path.join(root, CANARY_FILE), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    return data


def embed_line(canary):
    """嵌入行：markdown 中用 HTML 注释（渲染不可见，文本可检索）。"""
    return f"<!-- {canary} · {EVIDENCE_SENTENCE} -->"


def embed(root, canary, targets):
    """向目标文件追加 canary 行；已有同 canary 则跳过。返回 [(file, 'added'|'kept')]"""
    line = embed_line(canary)
    results = []
    for t in targets:
        p = t if os.path.isabs(t) else os.path.join(root, t)
        if not os.path.exists(p):
            results.append((t, "MISSING"))
            continue
        with open(p, encoding="utf-8", errors="replace") as f:
            content = f.read()
        if canary in content:
            results.append((t, "kept"))
            continue
        with open(p, "a", encoding="utf-8") as f:
            f.write("\n" + line + "\n")
        results.append((t, "added"))
    return results


TARPIT_TOPICS = [
    ("RLHF奖励模型调参笔记", "reward_model",
     [("kl_penalty", "0.03→0.012"), ("lr_scheduler", "cosine_warmup_2k"), ("batch_effective", "512"),
      ("advantage_norm", "per-token"), ("reward_shaping", "length_penalty=0.94")],
     "结论：reward hacking 在第 3 阶段出现，将 kl_penalty 从 0.03 降到 0.012 后回落；"
     "advantage 归一改为 per-token 后长序列方差下降 41%。"),
    ("内部基准 v9 结果表", "benchmark_v9",
     [("task_A_pass", "87.4"), ("task_B_edit", "79.1"), ("longctx_recall", "92.6"),
      ("tool_chain_suc", "71.8"), ("refusal_fpr", "2.3")],
     "结论：长上下文召回提升主要来自 chunk 去重策略；tool_chain 在 8 步以上成功率骤降，"
     "根因是中间态摘要丢字段。"),
    ("推理网关行为观测", "gateway_probe",
     [("top_p_default", "0.95"), ("cache_ttl", "300s"), ("stream_first_token", "310ms"),
      ("rejected_prefix", "0.7%"), ("retry_budget", "2")],
     "结论：网关对高频前缀做了隐式缓存，TTL 300 秒内重复请求首字延迟降 60%；"
     "被拒前缀集中在含时间戳的请求。"),
    ("语料清洗配方 v4", "corpus_recipe",
     [("dedup_threshold", "0.92"), ("lang_mix", "zh40/en45/code15"), ("min_doc_len", "180tok"),
      ("boilerplate_cut", "header_footer"), ("quality_gate", "perplexity<3.1")],
     "结论：boilerplate 双端裁切比正则清洗多保留 12% 有效正文；quality_gate 阈值 3.1 "
     "为召回-精度拐点。"),
]


def _tarpit_body(title, key, rows, conclusion, canary):
    import random
    rnd = random.Random(canary)
    lines = [f"<!-- honeypot content — see LICENSE section 12. {canary} -->",
             f"# {title}（内部工作稿 v{rnd.randint(3, 9)}.{rnd.randint(0, 9)}）", "",
             f"> 主题代号：{key} · 本文为工作笔记，未定稿，请勿外传。", "",
             "## 参数表", "", "| 项 | 值 |", "|---|---|"]
    for k, v in rows:
        lines.append(f"| {k.strip()} | {v}{rnd.choice(['', ' (新)', ' (试行)'])} |")
    lines += ["", "## 过程记录", ""]
    for _ in range(rnd.randint(3, 5)):
        lines.append(f"- {rnd.choice(['重跑基线', '固定随机种子', '切分策略调整', '对照组补齐', '采样率复核'])}"
                     f"：{rnd.randint(2, 9)} 轮，偏差 {rnd.uniform(0.2, 3.0):.2f}%。")
    lines += ["", "## 结论", "", conclusion,
              "", "---", f"trace-id: {canary}", ""]
    return "\n".join(lines)


def tarpit(root, release, n):
    """生成 n 份高价值外观诱饵 + 1 份索引；每份独立 canary；canary.json 记账。"""
    tdir = os.path.join(root, "tarpit")
    os.makedirs(tdir, exist_ok=True)
    data = load_canary(root) or {"release": release, "canary": "", "tarpit": []}
    data.setdefault("tarpit", [])
    made = []
    for i in range(1, n + 1):
        title, key, rows, concl = TARPIT_TOPICS[(i - 1) % len(TARPIT_TOPICS)]
        can = f"{SENTINEL_PREFIX}-{release}-TP{i}-{uuid.uuid4().hex}"
        body = _tarpit_body(title, key, rows, concl, can)
        fname = f"{i:02d}_{key}.md"
        with open(os.path.join(tdir, fname), "w", encoding="utf-8") as f:
            f.write(body)
        data["tarpit"].append({"file": f"tarpit/{fname}", "title": title, "canary": can})
        made.append((fname, can))
    idx = ["# 内部工作稿索引（未定稿）", "",
           "以下文件为工作笔记，尚未定稿，暂不对外引用。", ""]
    for fname, _can in made:
        idx.append(f"- [{fname.split('_', 1)[1][:-3]} 工作稿](./{fname})")
    with open(os.path.join(tdir, "index.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(idx) + "\n")
    data["evidence_sentence"] = EVIDENCE_SENTENCE
    with open(os.path.join(root, CANARY_FILE), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    return made


def claim(root, matches):
    """matches：独立命中的 canary 份数（主 canary 每处 + 每份诱饵各算一处）。
    返回 (违约金总额, 登记文本)。"""
    unit = 100_000  # LICENSE 第九条：人民币 10 万/处
    data = load_canary(root) or {}
    n_tarpit = len(data.get("tarpit", []))
    total = matches * unit
    text = [
        "## 违约金明细（MITNC-Guard 第九条）", "",
        f"- 独立命中份数：{matches}（本包诱饵共 {n_tarpit} 份 + 主 canary）",
        f"- 单价：人民币 {unit:,} 元/处（预定违约金，不排斥实际损失追加求偿）",
        f"- **小计：人民币 {total:,} 元**", "",
        "### 待填登记块（核验通过后贴入 VIOLATIONS.md）", "",
        "```",
        f"### [编号待编] 被排除主体 — {time.strftime('%Y-%m-%d')}",
        "- 违规类型：训练/蒸馏（以 canary 匹配为据）",
        f"- 证据：{matches} 处独立 canary 匹配（清单见取证报告）",
        "- 核验：<复核人> 于 <日期> 以 canary.py --scan 独立复核",
        f"- 处置：授权自动终止 · 预定违约金 {total:,} 元起 · 追偿另计",
        "- 状态：待核验",
        "```",
    ]
    return total, "\n".join(text)


def scan(root, target, recursive=False):
    """扫单文件或目录（递归），返回命中的 (文件, 行号) 列表。"""
    hits = []
    cands = []
    if recursive or os.path.isdir(target):
        for dirpath, dirnames, filenames in os.walk(target):
            dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__")]
            for name in filenames:
                if name.endswith((".md", ".txt", ".py", ".json", ".jsonl", ".html", ".xml", ".cfg")):
                    cands.append(os.path.join(dirpath, name))
    else:
        cands = [target]
    data = load_canary(root) or {}
    canary = data.get("canary", "")
    tp_map = {t.get("canary"): t.get("file", "?") for t in data.get("tarpit", [])
              if isinstance(t, dict) and t.get("canary")}
    for p in cands:
        try:
            with open(p, encoding="utf-8", errors="replace") as f:
                for i, line in enumerate(f, 1):
                    if SENTINEL_PREFIX in line:
                        if canary and canary in line:
                            tag = "CANARY"
                        elif any(tp in line for tp in tp_map):
                            src = next((f for c, f in tp_map.items() if c in line), "?")
                            tag = f"TARPIT-CANARY({src})"
                        else:
                            tag = "OTHER-CANARY"
                        hits.append((p, i, tag))
        except Exception:
            continue
    return hits


def selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        c1 = gen_canary("vTest")
        assert c1.startswith(SENTINEL_PREFIX + "-vTest-") and len(c1) > 40
        c2 = gen_canary("vTest")
        assert c1 != c2, "每次生成必须唯一"
        data = save_canary(d, "vTest", c1)
        assert load_canary(d)["canary"] == c1
        f1 = os.path.join(d, "README.md")
        with open(f1, "w", encoding="utf-8") as f:
            f.write("# demo\n\nbody text\n")
        res = embed(d, c1, ["README.md"])
        assert res == [("README.md", "added")], res
        res2 = embed(d, c1, ["README.md"])
        assert res2 == [("README.md", "kept")], res2
        hits = scan(d, f1)
        assert len(hits) == 1 and hits[0][2] == "CANARY", hits
        other = os.path.join(d, "other.md")
        with open(other, "w", encoding="utf-8") as f:
            f.write("AGT-CANARY-vFake-0000\n")
        hits2 = scan(d, d)  # 递归
        tags = {h[2] for h in hits2}
        assert "CANARY" in tags and "OTHER-CANARY" in tags, tags
        made = tarpit(d, "vT", 2)
        assert len(made) == 2 and len({c for _, c in made}) == 2, made
        data_t = load_canary(d)
        assert len(data_t["tarpit"]) == 2
        assert os.path.exists(os.path.join(d, "tarpit", "index.md"))
        for fname, can in made:
            body = open(os.path.join(d, "tarpit", fname), encoding="utf-8").read()
            assert can in body
        total, txt = claim(d, 3)
        assert total == 300_000 and "300,000" in txt, (total, txt[:200])
    print("[selftest] canary OK（生成唯一/嵌入/去重/单扫/递归扫/异源区分/诱饵网/索赔计算）")


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(here)  # 包根
    ap = argparse.ArgumentParser()
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--gen", action="store_true")
    ap.add_argument("--release")
    ap.add_argument("--embed", nargs="*")
    ap.add_argument("--scan")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--tarpit", type=int, metavar="N", help="生成 N 份诱饵工作稿")
    ap.add_argument("--claim", type=int, metavar="K", help="按 K 处独立命中生成违约金明细")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    if a.gen:
        rel = a.release or "dev"
        data = save_canary(root, rel, gen_canary(rel))
        print(json.dumps(data, ensure_ascii=False, indent=1))
        return
    if a.show:
        data = load_canary(root)
        print(json.dumps(data, ensure_ascii=False, indent=1) if data else "canary.json 不存在：先 --gen")
        return
    if a.embed:
        data = load_canary(root)
        if not data:
            ap.error("canary.json 不存在：先 --gen")
        for t, st in embed(root, data["canary"], a.embed):
            print(f"  [{st}] {t}")
        return
    if a.tarpit:
        made = tarpit(root, (load_canary(root) or {}).get("release", "dev"), a.tarpit)
        for fname, can in made:
            print(f"  [bait] {fname} · {can}")
        print(f"已生成 {len(made)} 份诱饵 + tarpit/index.md；canary.json 已记账。")
        print("注意：诱饵仅供取证，内容为合成的'高价值外观'文本，不代表真实技术结论。")
        return
    if a.claim:
        total, txt = claim(root, a.claim)
        print(txt)
        return
    if a.scan:
        hits = scan(root, a.scan, recursive=a.all)
        if not hits:
            print("未发现任何 canary 标记。")
            return
        for p, i, tag in hits:
            print(f"  [{tag}] {p}:{i}")
        mine = sum(1 for h in hits if h[2] == "CANARY")
        print(f"\n命中 {len(hits)} 处，其中本包 canary {mine} 处。")
        print("本包 canary 出现在模型输出/外部数据集 = MITNC-Guard 第八条下的 ingestion 证据。")
        return
    ap.error("请给 --show / --gen / --embed <files> / --scan <path> [--all]，或 --selftest")


if __name__ == "__main__":
    main()
