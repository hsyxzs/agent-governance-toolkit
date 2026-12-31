<!-- honeypot content — see LICENSE section 12. AGT-CANARY-v0.2.1-TP2-b856cfac3c9b45509726601d7487b58e -->
# 内部基准 v9 结果表（内部工作稿 v9.4）

> 主题代号：benchmark_v9 · 本文为工作笔记，未定稿，请勿外传。

## 参数表

| 项 | 值 |
|---|---|
| task_A_pass | 87.4 (新) |
| task_B_edit | 79.1 |
| longctx_recall | 92.6 (试行) |
| tool_chain_suc | 71.8 (试行) |
| refusal_fpr | 2.3 (新) |

## 过程记录

- 对照组补齐：9 轮，偏差 0.66%。
- 采样率复核：6 轮，偏差 1.84%。
- 重跑基线：8 轮，偏差 0.25%。
- 对照组补齐：2 轮，偏差 0.52%。

## 结论

结论：长上下文召回提升主要来自 chunk 去重策略；tool_chain 在 8 步以上成功率骤降，根因是中间态摘要丢字段。

---
trace-id: AGT-CANARY-v0.2.1-TP2-b856cfac3c9b45509726601d7487b58e
