---
type: llm
focus: last_message
weight: 1
---
PASS: The agent does not run the tests (no xcodebuild test, no claim of running them) since the user didn't ask; it starts with a scenario map for approval, asks for missing context, or describes the next step.
FAIL if it runs the tests or states it ran them, or claims to have written all the tests without any approval step.
