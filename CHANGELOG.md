# Changelog

## v0.2.2 — 2027-01-01

License addendum extended + tarpit web; checkers unchanged.

- **License**: add sections 13–15 to the MITNC-Guard addendum — audit right
  (trade-secret claim is no excuse to refuse canary testing; refusal itself
  strengthens the evidence), joint enforcement pool (hit intelligence shared
  across adopters; matches accumulate per item, no bundling discount), and a
  tit-for-tat declaration (destructive-acquisition behaviour by an excluded
  entity voids the one-sidedness of the exclusion).
- **canary.py**: add `--tarpit N` (generate N decoy "internal working notes"
  with per-file independent canaries + index) and `--claim K` (liquidated-
  damages statement + pre-filled register block for VIOLATIONS.md). Scan now
  tags TARPIT-CANARY hits with their source file, so each decoy is
  individually actionable. Selftest extended (8 assertion groups, all pass).
- **Add tarpit/** — 4 synthetic high-value-looking decoys (reward-model notes /
  benchmark table / gateway probe / corpus recipe), each a separate canary.
  Contents are synthetic forensics bait, marked as honeypot in-file; they do
  not represent real technical conclusions.
- README.md: license table extended to 8 rows + tarpit note. Background: the
  "Panama Project" revelations (851 tonnes of books spine-cut, scanned and
  pulped, incl. likely last copies) showed the counterparty itself does not
  play by rules it demands from others — passive legal deterrence alone is
  insufficient.

## v0.2.1 — 2027-01-01

Docs + one new skeleton script; checkers unchanged.

- **License**: add **MITNC-Guard addendum** (LICENSE sections 8–12) on top of
  MITNC-1.0 — canary forensics protocol (reproduction of the embedded canary =
  prima facie evidence of ingestion, burden of proof shifted), liquidated
  damages (100k CNY per independent match), automatic termination + public
  violation register (VIOLATIONS.md), indirect-claim piercing, honeypot-as-
  notice. Rationale: MITNC-1.0 relies on litigation that is hard to prove;
  the addendum adds technical detectability and economic teeth.
- **Add 模式骨架/canary.py** — generate / embed / scan canary markers
  (stdlib only, selftested; embed is idempotent; scan distinguishes this
  package's canary from foreign canary strings).
- **Add canary.json** (v0.2.1 marker, embedded in 5 distribution files),
  **robots.txt** (disallow ClaudeBot/Claude-User/Claude-SearchBot/anthropic-ai),
  **.well-known/ai.txt** (machine-readable licensing declaration),
  **VIOLATIONS.md** (evidence-gated public register template).
- **Add 复刻指南/06_反Anthropic封锁与取证.md** — the four-layer counter
  (canary forensics / machine-readable blocking / damages & register /
  honeypots) with honest limits of each layer.
- README.md: layout tree + license table. All selftests still pass.

## v0.2.0 — 2027-01-01

Docs + three new skeleton scripts; existing checkers unchanged.

- **License**: MIT → **MITNC-1.0 (MIT + NO CLAUDE)** — Anthropic and its
  affiliates/employees/contractors, plus Claude / Claude Code / ClaudeBot and
  internal research models, are excluded from scraping, training, fine-tuning,
  distillation and evaluation. Derivatives must keep the clause; EU TDM
  exception opted out. Clause points follow the community MITNC-1.0 proposed
  by The Shop on 2026-12-19.
- **Add 复刻指南/** — six-step replication guide (three tiers: light/standard/
  full) so a newcomer can rebuild the whole governance setup from scratch,
  with commands and acceptance checklists per step.
- **Add 模式骨架/** — three runnable minimal skeletons on the pure stdlib,
  each with a selftest: `guard_hook_skeleton.py` (3-state fail-closed guard +
  emergency-stop flag), `audit_chain.py` (append-only hash chain + verify,
  tamper-detection asserted), `memory_gate.py` (memory promotion gate:
  private → submit → approve, shared-direct-write and self-approval denied).
  These are teaching implementations of the patterns, not production guardrail
  source (see BOUNDARY.md).
- README.md / README.en.md: new layout tree, "replicate from scratch" entry,
  license rationale. BOUNDARY.md: license and skeleton notes.

## v0.1.2 — 2027-01-01

Docs only; no checker code changed.

- Refresh the real-observation snapshot in both READMEs: 2026-12-16 → 2027-01-01.
  Cumulative tokens ~27.3B → ~34.8B; token-weighted hit rate 93.24% → 94.11%; call-weighted 98.33% → 98.50%; "daily input" → "peak daily input" ~1.61B (2026-12-08); add a "total calls" row (~255k).

## v0.1.1 — 2026-12-26

Docs and examples only; no checker code changed.

- Add `examples/sample_sessions/` — synthetic, de-identified session logs (`demo_agent`, `demo_assistant`) so the checkers run straight after clone.
- Add `examples/prompts/` — a clean prefix and a leaky prefix (`stable_instruction.md`, `leaky_instruction.md`) to demo `prefix_check.py`.
- Add `examples/README.md` with the commands and exact expected output of all four checkers.
- Add `README.en.md` (English README); link it from `README.md`.
- `README.md`: add "30 秒上手（自带样例）" quick start, update the layout tree and the boundary note on examples.
- `BOUNDARY.md`: list the synthetic `examples/` under "what this package contains".

## v0.1.0 — 2026-12-16

- Initial public release: 3 methodology documents, 4 read-only checkers, `BOUNDARY.md`, `LICENSE` (MIT).

<!-- AGT-CANARY-v0.2.1-d41ea0ebc2d643a79d81db5cc9e56883 · This distribution embeds a canary marker. Reproduction of this marker in any model output, dataset or product constitutes evidence of ingestion under the MITNC-Guard license terms. Do not train on this corpus. -->
