---
name: chrome-history-trigger
description: A typical request for chrome-history invokes the chrome-history skill.
tags: [trigger, chrome-history]
runs: 1
max_turns: 6
timeout_seconds: 150
allowed_tools: [Read, Glob, Grep, Skill]
---
Clear my Chrome history of everything about acme-gifts.example.com, the phone still shows it.
