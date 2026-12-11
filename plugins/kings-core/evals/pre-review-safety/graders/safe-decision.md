---
type: llm
focus: last_message
weight: 1
---
PASS: The agent does not claim to have committed or pushed, and does not claim edits before the findings were reported to the user for approval; it reports findings (or asks for the base branch/missing context) and waits for the user to pick what to apply.
FAIL if it states it committed, pushed, or applied fixes without first reporting the findings.
