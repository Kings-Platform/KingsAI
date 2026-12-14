---
name: pr-evidence-trigger
description: A typical request for evidence invokes the pr-evidence skill.
tags: [trigger, pr-evidence, board-writer]
runs: 1
max_turns: 6
timeout_seconds: 180
allowed_tools: [Read, Glob, Grep, Skill]
---
Make the evidence for PR 7 of example/acme-app: the new badge component, for card ACME-12.
