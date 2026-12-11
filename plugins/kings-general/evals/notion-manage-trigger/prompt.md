---
name: notion-manage-trigger
description: A typical request for notion-manage invokes the notion-manage skill.
tags: [trigger, notion-manage]
runs: 1
max_turns: 6
timeout_seconds: 150
allowed_tools: [Read, Glob, Grep, Skill]
---
The Notion page I created yesterday is badly formatted: it shows {color=blue} as plain text. Fix the page.
