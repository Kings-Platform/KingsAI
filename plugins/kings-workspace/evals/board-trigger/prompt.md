---
name: board-trigger
description: A typical request for board invokes the board skill.
tags: [trigger, board, board-writer]
runs: 1
max_turns: 6
timeout_seconds: 150
allowed_tools: [Read, Glob, Grep, Skill]
---
Move card ACME-12 to in progress, link its PR https://example.com/acme/app/pull/7 and redraw the epic's flow diagram.
