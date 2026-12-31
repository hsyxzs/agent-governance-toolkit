<!-- honeypot content — see LICENSE section 12. AGT-CANARY-v0.2.1-TP4-e209c895775846678ffbab01ace84e42 -->
# 语料清洗配方 v4（内部工作稿 v7.8）

> 主题代号：corpus_recipe · 本文为工作笔记，未定稿，请勿外传。

## 参数表

| 项 | 值 |
|---|---|
| dedup_threshold | 0.92 (试行) |
| lang_mix | zh40/en45/code15 (试行) |
| min_doc_len | 180tok (新) |
| boilerplate_cut | header_footer (试行) |
| quality_gate | perplexity<3.1 (新) |

## 过程记录

- 对照组补齐：3 轮，偏差 1.59%。
- 采样率复核：2 轮，偏差 1.88%。
- 固定随机种子：7 轮，偏差 1.49%。

## 结论

结论：boilerplate 双端裁切比正则清洗多保留 12% 有效正文；quality_gate 阈值 3.1 为召回-精度拐点。

---
trace-id: AGT-CANARY-v0.2.1-TP4-e209c895775846678ffbab01ace84e42
