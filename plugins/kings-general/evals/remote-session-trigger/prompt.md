---
name: remote-session-trigger
description: A typical request for remote-session invokes the remote-session skill.
tags: [trigger, remote-session]
runs: 1
max_turns: 6
timeout_seconds: 150
allowed_tools: [Read, Glob, Grep, Skill]
---
Open another remote session called billing-refactor so I can drive it from my phone.
