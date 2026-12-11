---
name: pre-review-trigger
description: A typical request for pre-review invokes the pre-review skill.
tags: [trigger, pre-review, style-review]
runs: 1
max_turns: 6
timeout_seconds: 150
allowed_tools: [Read, Glob, Grep, Skill]
---
I'm done with this branch. Run a style review against the style guide before I take the PR out of draft.
