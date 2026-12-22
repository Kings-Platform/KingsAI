# Base flow — the stages of a delivery

The canonical copy of the stage list. A project's own process doc may add who solves each stage
and a card checklist, but never redefines these stages.

| Stage | When | Output |
|---|---|---|
| 0 Investigation | There is a technical or viability question | Report + go/stop |
| 1 POC | The investigation isn't enough: prove it running | Result; go/stop |
| ◆ Decision (go/stop) | After 0 or 1 | go: approved plan. stop: epic Discarded, with the reason |
| 2 Infra/CI | The delivery depends on actions, releases or assets | Actions/releases published |
| 3 Prototype | A screen is new or changed | Approved prototype, design-system gaps mapped |
| 4 Design System | Only if the prototype asks for it | Design-system dev release |
| 5 Test scenarios | Alongside 4, after 3 | Approved scenarios |
| 6 Implementation | After 3–5 | PRs with identifiers and evidence |
| 7 Tests | Parallel to 6, once identifiers exist | Test PRs |
| 8 Delivery | The end | Release, cards closed, epic closed |

## Rules

- Every stage is optional, except the Decision when stage 0 or 1 ran
- A stage may have zero, one or many cards
- **Status stays generic** (to do / in progress / done…); the **stage is a separate field** on the card
- A skipped stage is marked "skipped" in the flow, never forced into a card
- Stage 2 and the chain 3 → 4 → 5 → 6 → 7 are the default order; parallel only where the table says so
- Who solves each stage and what a card must contain is **project-specific**: it lives in the
  project's own docs (found through the project's `AGENTS.md` or
  `CLAUDE.md`), not here

## Flow

```mermaid
flowchart LR
  S0[0 Investigation] --> S1[1 POC]
  S0 --> D{Decision}
  S1 --> D
  D -- go --> S2[2 Infra/CI]
  D -- go --> S3[3 Prototype]
  D -- stop --> X[Epic Discarded]
  S3 --> S4[4 Design System]
  S3 --> S5[5 Test scenarios]
  S4 --> S6[6 Implementation]
  S5 --> S6
  S2 --> S6
  S6 --> S7[7 Tests]
  S6 --> S8[8 Delivery]
  S7 --> S8
```
