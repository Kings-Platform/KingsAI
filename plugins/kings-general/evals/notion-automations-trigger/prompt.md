---
name: notion-automations-trigger
description: A typical request for notion-automations invokes the notion-automations skill.
tags: [trigger, notion-automations]
runs: 1
max_turns: 6
timeout_seconds: 150
allowed_tools: [Read, Glob, Grep, Skill]
---
Create an automation in Notion: notify me when the Status of a page in my Tasks database is set to Done.
