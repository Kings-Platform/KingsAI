---
name: board-review-trigger
description: A request to review a project's cards invokes the board skill.
tags: [trigger, board]
runs: 1
max_turns: 6
timeout_seconds: 150
allowed_tools: [Read, Glob, Grep, Skill]
---
Review the board of the Acme project: many cards are empty or have the wrong status, and I want them all in our standard.
