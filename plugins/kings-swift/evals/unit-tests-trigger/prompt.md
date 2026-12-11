---
name: unit-tests-trigger
description: A typical request for unit-tests invokes the unit-tests skill.
tags: [trigger, unit-tests, unit-tests-run, unit-tests-write]
runs: 1
max_turns: 6
timeout_seconds: 150
allowed_tools: [Read, Glob, Grep, Skill]
---
Write unit tests for CartViewModel in my iOS app, with a spy for the CartService.
