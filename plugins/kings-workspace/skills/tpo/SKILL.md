---
name: tpo
description: Takes an approved plan and breaks it into the delivery — which stages the work needs (investigation, POC, infra/CI, prototype, design system, test scenarios, implementation, tests, delivery), their order, and one draft card per piece of work, with a Mermaid flow — then, only after the user's ok, hands the creation to the board skill. Use when the user says "break this plan into cards", "plan the delivery", "quebra esse plano em cards", "monta as etapas da épica", "TPO", "what stages does this need", or after a plan is approved and needs to become board items. Never creates a card before the user approves the breakdown.
---

# TPO

This skill holds **the order**. The base flow lives in
[references/stages.md](references/stages.md); the project-specific process (who solves each stage,
what a card must contain) lives in the project's own docs; how the board works lives in the
`KINGS_BOARD` named path. Here is what to read at each step and what not to decide alone.

**Who does what:**

| Step | Who |
|---|---|
| Context, review with the user, approval | This session |
| Stages, order and card drafts | The `tpo-planner` agent |
| Creating anything on the board | The `board` skill — **only after the user's ok** |

## 1. Gather

1. **The approved plan.** No approved plan → **stop and ask**; this skill never plans the feature itself.
2. **The project's process doc**, found through the project's `AGENTS.md` or `CLAUDE.md`. Not found → ask where it is; never restate or invent it.
3. **[references/stages.md](references/stages.md)**: the base flow and its rules.
4. **Open items on the board**, through the `board` skill (read only), so nothing is duplicated: the epic's existing children, and anything open that covers the same scope.

## 2. Draft

Hand the `tpo-planner` agent: the plan text, the process doc path and the list of existing items.
It returns the stages table, the card drafts and the Mermaid flow, plus its **open questions**.
Read it against the plan: anything the plan doesn't say is an open question for the user, not a
card detail.

## 3. Show the user — nothing is created yet

Present, in this order:

1. **Stages chosen**, with the reason and the skipped ones
2. **Order and what runs in parallel**
3. **Each card draft**: title, type, stage, scope, out of scope, dependencies, acceptance criteria, who solves it
4. **The Mermaid flow**
5. **Open questions** from the agent, and any duplicate found on the board

**The review is never skipped**, not even when the user says "no need to show me": a wrong breakdown
becomes many wrong cards on a shared board. Show it short and wait for the ok.

Change and show again until the user approves. An approval covers **this breakdown**; a changed
one needs a new ok.

## 4. Create — only after the ok

Hand the approved cards to the `board` skill: epic first, then children, links, stage and
dependencies, then the flow diagram. Report what was created with its ids.

## Avoid

Hard-learned; each one cost a rework.

- **Never mix a design-system gap and screen work in one card**: they ship in different releases
- **Never leave an API open for the implementer**: the contract is decided in the card, or it is an open question
- **Don't parallelize stages that wait on the same release**
- **One card for a batch of fixes**, not one per bug
- **No duplicate cards**: search the board first
- **No PR without a card**
- **Mark what blocks other work**, on both cards
- **Investigations are type Spike**
- **The parent epic closes when its children close**
