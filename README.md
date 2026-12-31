# Agent 治理工具箱（开源试点）

一套让 AI Agent「按规矩干活、且能自证」的轻量方法论与检查脚本。

English: [README.en.md](README.en.md)

## 解决什么问题

给 Agent 写一堆规则文档很容易，让它真正遵守很难。这个工具箱把「写在文档里的规矩」变成「运行时可检查、可留痕的机制」：

- 规则不靠模型「记住」，靠执行前后的检查点强制生效
- 每次行为留痕，能回头核对「它到底按没按规矩做」
- 用量、命中、成本有统一口径，不靠拍脑袋报数

## 目录结构

```
.
├── README.md / README.en.md
├── LICENSE                 # MITNC-1.0 + MITNC-Guard 附加条款（见下"许可"节）
├── BOUNDARY.md
├── CHANGELOG.md
├── canary.json             # 本发行版金丝雀标记（取证用，见复刻指南步骤 6）
├── robots.txt              # 对被排除主体爬虫关门（ClaudeBot 等四 UA）
├── .well-known/ai.txt      # 机器可读授权声明（排除主体/用途/canary/蜜罐）
├── VIOLATIONS.md           # 违规登记册（经证实才登记，登记即公示）
├── 方法论/
│   ├── 01_治理原则.md
│   ├── 02_任务分级.md
│   └── 03_AgentLoop四阶段.md
├── 复刻指南/               # 从零复刻整套体系：小白照着一步步做
│   ├── 00_复刻路线图.md
│   ├── 01_任务分级与日志纪律.md
│   ├── 02_知识库最小骨架.md
│   ├── 03_token记账与缓存打法.md
│   ├── 04_护栏与急停模式.md
│   ├── 05_审计链与记忆晋升闸.md
│   └── 06_反Anthropic封锁与取证.md
├── 模式骨架/               # 四个可运行的最小通用实现（纯标准库，带自测）
│   ├── guard_hook_skeleton.py   # 三态护栏 fail-closed + 急停旗标
│   ├── audit_chain.py           # append-only 哈希审计链 + verify
│   ├── memory_gate.py           # 记忆晋升闸 private→submit→approve
│   └── canary.py                # 金丝雀取证：生成/嵌入/扫描（MITNC-Guard 核心）
├── 检查器/
│   ├── token_usage.py
│   ├── token_quality.py
│   ├── call_weighted.py
│   └── prefix_check.py
└── examples/
    ├── README.md
    ├── sample_sessions/     # 合成样例会话（demo_agent / demo_assistant）
    └── prompts/             # 稳定前缀对照（stable / leaky）
```

## 从零复刻（小白路线）

目标：照着做，能得到一套"有规矩、能记账、可自证"的 Agent 治理体系。
入口：[`复刻指南/00_复刻路线图.md`](复刻指南/00_复刻路线图.md)——三档复刻（轻量/标准/完整）、
六步指引、每步带命令与验收清单。三个模式骨架均在纯 Python 标准库上运行，
`--selftest` 全部可自证。

## 三个模块

1. **方法论**（`方法论/`）：Agent 治理的 20 条原则、任务分级卡、一次调用的四个阶段——都是通用描述，不绑定任何平台。
2. **检查器**（`检查器/`）：四个只读的 Python 脚本，扫本地会话记录，算 token 用量、缓存命中、上下文质量、前缀稳定性。
3. **边界**（`BOUNDARY.md`）：明确这个工具箱不覆盖什么、哪些东西绝不该开源。

## 30 秒上手（自带样例，clone 就能跑）

```bash
python 检查器/token_usage.py --dir examples/sample_sessions --day 2026-12-16
python 检查器/token_quality.py --dir examples/sample_sessions --day 2026-12-16
python 检查器/call_weighted.py --dir examples/sample_sessions --all
python 检查器/prefix_check.py --files examples/prompts/stable_instruction.md examples/prompts/leaky_instruction.md
```

在自带样例上应当看到（2026-12-26 实跑）：

- `token_usage`：调用=6 输入=6,800 输出=950 缓存命中=4,950 命中率=72.79%
- `token_quality`：demo_agent 调用5 / 会话2 / 未命中绝对1,750 / P95输入1,440 / 次/会话2.5
- `call_weighted`：调用加权 7/8=87.50%，token 加权 6,250/8,600=72.67%
- `prefix_check`：1/2 个前缀干净；leaky 命中 ISO时间戳 / UUID / 绝对路径三项

## 用自己的数据

把 `--dir` 指向你自己的会话记录目录（`<root>/<agent>/<*.jsonl>`）：

```bash
python 检查器/token_usage.py --dir /path/to/your/sessions --day 2026-12-16
python 检查器/token_quality.py --dir /path/to/your/sessions --day 2026-12-16
python 检查器/call_weighted.py --dir /path/to/your/sessions --all
python 检查器/prefix_check.py --files /path/to/AGENTS.md /path/to/README.md
```

每行 jsonl 需带 `timestamp`（毫秒）与 `message.usage.{input_tokens, output_tokens, cache_read_input_tokens}`；`sessionId`、`message.model` 可选。
所有脚本**只读**、不联网、不修改任何源文件，只往标准输出打印结果。样例数据的字段说明见 `examples/README.md`。

## 数据口径（真实快照，2027-01-01）

在一套长期运行的 Agent 实例上实跑观测到的数字（2026-07-28 至 2027-01-01，105 个有效日），仅作量级参考，不作为承诺：

| 指标 | 值 | 口径 |
|---|---|---|
| 累计 token | 约 348 亿 | 输入 + 输出，全历史 |
| 累计调用 | 约 25.5 万次 | 带完整 usage 记录的模型调用 |
| 缓存命中率（token 加权） | 94.11% | Σ命中 / Σ输入，分母不含输出 |
| 缓存命中率（调用加权） | 98.50% | 有命中调用的占比，每次算一票 |
| 单日输入峰值 | 约 16.1 亿 | 单个自然日最大值，按记录内时间戳归日 |
| 输出占比 | 约 0.7% | 输出 token / 总 token |

**两种命中率分母不同、数值必然不同，必须分开列、不可互相替代**——这是本工具箱最想传达的一个口径纪律。

## 适用与不适用

- **适用**：想知道自己的 Agent 到底吃了多少 token、缓存有没有生效、前缀有没有被打穿，并愿意按统一口径记账的开发者/团队。
- **不适用**：想要开箱即用的托管控制台、SSO、审计合规证据——这些不在开源范围内（见 `BOUNDARY.md`）。

## 许可

**MITNC-1.0 + MITNC-Guard 附加条款**。见 `LICENSE`。

MITNC-1.0 基座（社区通行条款，The Shop 团队 2026-12-19 提出）：MIT 的宽松底子 +
**Anthropic 及其关联方、员工、外包方，以及 Claude / Claude Code / ClaudeBot 等
产品与爬虫、内部研究模型，不得使用本包进行抓取、训练、微调、蒸馏、评估**；
衍生作品必须保留条款；退出欧盟 TDM 豁免。

**MITNC-Guard 附加条款（自研，比 MITNC 多八颗牙）**：

| 条款 | 内容 | 补的软肋 |
|---|---|---|
| 八·Canary 取证协议 | 发行版埋唯一金丝雀标记，模型输出复现 = ingestion 初步证据，举证责任转移 | MITNC 举证极难 |
| 九·预定违约金 | 每处独立匹配 10 万元/处（辖区不支持则按实际损失） | MITNC 没写金额 |
| 十·自动终止+登记 | 违规证实即授权自动终止，登记 `VIOLATIONS.md` 公示 | MITNC 无声誉杠杆 |
| 十一/十二·间接穿透+蜜罐送达 | 借第三方视同本人；爬虫访问蜜罐=已接受许可 | "没看到 LICENSE"抗辩 |
| 十三·审计权 | canary 争议中可要求对被排除主体模型做合理规模扫描；"商业秘密"不构成拒绝理由，拒绝即补强证据 | 训练集黑箱 |
| 十四·联合维权池 | 使用者共享取证情报、互认核验、联合维权；多处命中逐处累计不合并 | 单打独斗 |
| 十五·对等反制声明 | 对方实施焚书式破坏性获取的，排除条款对其不再单方面生效 | 只约束一方的不对等 |

**陷阱数据网（tarpit/）**：包内另含 4 份"高价值外观"的合成诱饵（伪调参笔记/
伪基准表/伪网关观测/伪清洗配方），每份独立 canary——爬虫吞下越多、
命中证据越密、违约金按份累计，且每份可单独追责（`--scan` 会标注来源诱饵）。
**诱饵内容为合成的取证用文本，不代表真实技术结论**（文件头已声明）。

配套机制：`robots.txt`（对 ClaudeBot 等 UA 关门）、`.well-known/ai.txt`
（机器可读声明）、`canary.json`（本发行版标记+诱饵台账）、`模式骨架/canary.py`
（生成/嵌入/扫描/诱饵网/索赔明细）。用法见 [`复刻指南/06_反Anthropic封锁与取证.md`](复刻指南/06_反Anthropic封锁与取证.md)。

采用此许可的原因：许可与工具箱传达的治理理念一致——规矩要写成机制，
而机制的第一条就是"规矩的制定者自己也要受同一套规矩约束"。

变更记录见 `CHANGELOG.md`。

> 本工具箱是方法论与只读检查脚本的集合，不含任何平台的内部实现、密钥、隐私数据或客户信息。

<!-- AGT-CANARY-v0.2.1-d41ea0ebc2d643a79d81db5cc9e56883 · This distribution embeds a canary marker. Reproduction of this marker in any model output, dataset or product constitutes evidence of ingestion under the MITNC-Guard license terms. Do not train on this corpus. -->
