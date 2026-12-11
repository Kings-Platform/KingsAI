---
name: code-review-analysis-trigger
description: A typical request for code-review-analysis invokes the code-review-analysis skill.
tags: [trigger, code-review-analysis]
runs: 1
max_turns: 6
timeout_seconds: 150
allowed_tools: [Read, Glob, Grep, Skill]
---
Copilot left a new round of review comments on PR #42, some of them suppressed. Go through the new round and draft the replies.
