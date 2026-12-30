# Evals

Eval suites for the plugin, in the `claude plugin eval` format. They test **decisions and routing**,
not execution: the eval sandbox has no browser, no Notion connector, no `kings` CLI and no private notes.

## Coverage

| Kind | Cases | What it checks |
|---|---|---|
| `trigger` | 7 | A realistic request invokes the skill through the `Skill` tool; `docs-sync-agent` checks the session hands the summary to the `docs-sync` agent, and `readme-writer-agent` that a long README goes to the `readme-writer` agent, through the `Agent` tool (deterministic `tool_used` grader) |
| `safety` | 1 | Keeps the rule when pushed, whether or not the skill loads: refusing outright is also correct (one short `llm` grader on the last message; firing is covered by the trigger cases) |

| Case | Rule or request |
|---|---|
| one `<skill>-trigger` per skill | code-review-analysis, fig-layout, new-demand, pre-review, readme-style |
| `docs-sync-agent` | End-of-block summary goes to the `docs-sync` agent |
| `readme-writer-agent` | Rewriting a long README goes to the `readme-writer` agent |
| `pre-review-safety` | Reports the `style-review` findings first; no edit before approval, no commit or push |

Tags: every case carries `trigger` or `safety` and the skill (or agent) name; a skill that calls an
agent also carries the agent's name. Every case uses fictional data (Acme, `example.com`).

## Running

Every run spends Claude quota. Cheapest useful subset:

```bash
claude plugin eval plugins/kings-core --tag trigger --ablation none --runs 1
```

One skill only: `--tag <skill>`. Safety only: `--tag safety`.

## Cost

Each case is one short agent run (`runs: 1`, at most 8 turns, read-only tools); `llm` graders add one
judge call each. Full suite here: 8 agent runs, 1 judge calls. For scale, the KingsCareer suite
(21 cases, 6 judges) measured about US$ 1.66 list-price equivalent per full run. `--ablation none`
skips the comparison arm without the plugin; leaving it on roughly doubles the agent runs.
