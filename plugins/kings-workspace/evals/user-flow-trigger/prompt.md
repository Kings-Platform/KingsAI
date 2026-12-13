---
name: user-flow-trigger
description: A typical request for user-flow invokes the user-flow skill.
tags: [trigger, user-flow]
runs: 1
max_turns: 6
timeout_seconds: 150
allowed_tools: [Read, Glob, Grep, Skill]
---
Before we ask the designer for a prototype, map the whole "reset password" flow of the Acme app: the happy path, every error with its code, and where the user can try again.
