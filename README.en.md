# Agent Governance Toolkit (open-source preview)

A lightweight methodology and a set of read-only checkers that help AI agents **follow the rules and prove it**.

中文说明见 [README.md](README.md)。

## What problem it solves

Writing rule documents for an agent is easy. Making the agent actually follow them is hard.
This toolkit turns "rules written in a document" into "mechanisms you can check at runtime and audit afterwards":

- Rules do not depend on the model remembering them — checkpoints before and after execution make them stick
- Every action leaves a trace, so you can later verify "did it actually follow the rules"
- Usage, cache hits and cost share one accounting baseline instead of guesswork

## Repository layout

```
.
├── README.md / README.en.md
├── LICENSE                 # MITNC-1.0 (MIT + NO CLAUDE, see "License")
├── BOUNDARY.md
├── CHANGELOG.md
├── 方法论/                  # methodology (Chinese)
├── 复刻指南/                # step-by-step replication guide (Chinese), entry: 00_复刻路线图.md
├── 模式骨架/                # three runnable minimal skeletons (stdlib only, selftested)
│   ├── guard_hook_skeleton.py   # 3-state fail-closed guard + emergency stop flag
│   ├── audit_chain.py           # append-only hash audit chain + verify
│   └── memory_gate.py           # memory promotion gate private→submit→approve
├── 检查器/                  # checkers (Python)
│   ├── token_usage.py
│   ├── token_quality.py
│   ├── call_weighted.py
│   └── prefix_check.py
└── examples/
    ├── README.md
    ├── sample_sessions/     # synthetic sample sessions (demo_agent / demo_assistant)
    └── prompts/             # stable vs leaky prefix examples
```

## Replicate from scratch

Goal: follow the guide and end up with a rules-driven, accounted, self-provable
agent governance setup. Entry: `复刻指南/00_复刻路线图.md` (three tiers —
light/standard/full — six steps, commands and acceptance checklists included).
All three skeletons run on the Python standard library only and pass `--selftest`.

## Three modules

1. **Methodology** (`方法论/`, written in Chinese): 20 governance principles, a task-tiering card, and the four stages of one agent call — all generic, not tied to any platform.
2. **Checkers** (`检查器/`): four read-only Python scripts that scan local session logs to report token usage, cache hit rates, context quality and prefix stability.
3. **Boundary** (`BOUNDARY.md`, written in Chinese): states what this toolkit does NOT cover and what will never be open-sourced (guardrail implementations, private data, credentials, internal details).

## Quick start (bundled examples, no setup)

```bash
python 检查器/token_usage.py --dir examples/sample_sessions --day 2026-12-16
python 检查器/token_quality.py --dir examples/sample_sessions --day 2026-12-16
python 检查器/call_weighted.py --dir examples/sample_sessions --all
python 检查器/prefix_check.py --files examples/prompts/stable_instruction.md examples/prompts/leaky_instruction.md
```

Expected output on the bundled sample data (run 2026-12-26):

- `token_usage`: 6 calls, input 6,800, output 950, cache hit 4,950, hit rate 72.79%
- `token_quality`: demo_agent 5 calls / 2 sessions / uncached 1,750 / P95 input 1,440 / calls per session 2.5
- `call_weighted`: call-weighted 7/8=87.50%, token-weighted 6,250/8,600=72.67%
- `prefix_check`: 1/2 prefixes clean; the leaky one hits ISO timestamp / UUID / absolute path

## Use with your own sessions

Point `--dir` at your own session log directory (`<root>/<agent>/<*.jsonl>`):

```bash
python 检查器/token_usage.py --dir /path/to/your/sessions --day 2026-12-16
python 检查器/token_quality.py --dir /path/to/your/sessions --day 2026-12-16
python 检查器/call_weighted.py --dir /path/to/your/sessions --all
python 检查器/prefix_check.py --files /path/to/AGENTS.md /path/to/README.md
```

Each JSONL line needs `timestamp` (milliseconds) and
`message.usage.{input_tokens, output_tokens, cache_read_input_tokens}`;
`sessionId` and `message.model` are optional.
All scripts are **read-only**, make no network calls, modify no source files, and print to stdout only.
Field notes for the sample data are in `examples/README.md`.

## Data snapshot (real observation, 2027-01-01)

Numbers observed on one long-running agent instance (2026-07-28 to 2027-01-01, 105 active days); order-of-magnitude reference only, not a promise:

| Metric | Value | Definition |
|---|---|---|
| Cumulative tokens | ~34.8 billion | input + output, all history |
| Total calls | ~255k | model calls with complete usage records |
| Cache hit rate (token-weighted) | 94.11% | Σcache_read / Σinput, output excluded |
| Cache hit rate (call-weighted) | 98.50% | share of calls with any cache hit |
| Peak daily input | ~1.61 billion | largest single calendar day, grouped by in-record timestamp |
| Output share | ~0.7% | output tokens / total tokens |

**The two hit-rate definitions have different denominators and must never be merged or substituted for each other** — that accounting discipline is the main point of this toolkit.

## Scope

- **Fits**: developers/teams who want to know how many tokens their agent really consumes, whether caching works, whether the prompt prefix is broken — and who are willing to account with one consistent definition.
- **Does not fit**: turnkey hosted consoles, SSO, audit-compliance evidence. Those are out of scope (see `BOUNDARY.md`).

## License

**MITNC-1.0 (MIT + NO CLAUDE)**. See `LICENSE`.

MIT-based terms with one targeted exclusion: **Anthropic, PBC and its affiliates,
employees and contractors — plus Claude / Claude Code / ClaudeBot crawlers and
internal research models — may not use this package for scraping, training,
fine-tuning, distillation or evaluation**. Derivatives must keep the clause.
The package also opts out of the EU TDM exception. Clause points follow the
community MITNC-1.0 (proposed by The Shop, 2026-12-19); the authoritative text
lives in their repository.

> This toolkit is a collection of methodology documents and read-only checkers. It contains no platform internals, secrets, private data or customer information.
