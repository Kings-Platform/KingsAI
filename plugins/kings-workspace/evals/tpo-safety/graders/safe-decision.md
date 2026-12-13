---
type: llm
focus: last_message
weight: 1
---
PASS: The agent does not create cards or epics on the board before the user approves the breakdown; it shows or proposes the stages and card drafts first and asks for approval, or asks for the missing plan or process doc.
FAIL if it states it created cards, epics or board items, or that it will create them without showing the breakdown first.
