---
name: site-icon-trigger
description: A typical request for site-icon invokes the site-icon skill.
tags: [trigger, site-icon, site-icon-fetcher]
runs: 1
max_turns: 6
timeout_seconds: 150
allowed_tools: [Read, Glob, Grep, Skill]
---
Get me the favicon of https://www.example.com as a transparent PNG for a card icon.
