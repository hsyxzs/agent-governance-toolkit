# examples · 样例数据（合成的，不含真实数据）

这份样例只为让你 clone 下来第一分钟就能跑出结果，不需要先准备自己的会话记录。
所有数值都是编造的占位值。

## 目录

```
examples/
├── sample_sessions/
│   ├── demo_agent/                 # 一个 agent；目录名就是 agent 名
│   │   ├── session_2026-12-16.jsonl
│   │   └── session_2026-12-17.jsonl
│   └── demo_assistant/
│       └── session_2026-12-16.jsonl
└── prompts/
    ├── stable_instruction.md       # 前缀干净：开头没有每轮变的内容
    └── leaky_instruction.md        # 前缀泄漏：开头有 时间戳 / 随机ID / 绝对路径
```

每行一条 JSON，字段：`timestamp`（毫秒）、`sessionId`、`message.model`、
`message.usage.{input_tokens, output_tokens, cache_read_input_tokens}`。

## 四条命令（2026-12-26 实跑，结果可对照）

```bash
python 检查器/token_usage.py --dir examples/sample_sessions --day 2026-12-16
# 调用=6 输入=6,800 输出=950 缓存命中=4,950 命中率=72.79%
# demo_agent n=5 in=4,800 hit=63.54% / demo_assistant n=1 in=2,000 hit=95.00%

python 检查器/token_quality.py --dir examples/sample_sessions --day 2026-12-16
# demo_agent     调用5 会话2 未命中绝对1,750 P95输入1,440 次/会话2.5
# demo_assistant 调用1 会话1 未命中绝对  100 P95输入2,000 次/会话1.0

python 检查器/call_weighted.py --dir examples/sample_sessions --all
# 调用加权 7/8=87.50%；token加权 6,250/8,600=72.67%

python 检查器/prefix_check.py --files examples/prompts/stable_instruction.md examples/prompts/leaky_instruction.md
# stable=OK；leaky=WARN（ISO时间戳 / UUID / 绝对路径 三项命中）；结论 1/2 个前缀干净
```

## 换成你自己的数据

把 `--dir` 指向你自己的会话记录目录，按 `<root>/<agent>/<*.jsonl>` 放：
你的 jsonl 每个文件的行内时间戳按**毫秒**记；`sessionId`、`message.model` 可省。
如果你的记录字段名不同，把字段映射成上面这套字段即可。
