---
name: disk-cleanup-trigger
description: A typical request for disk-cleanup invokes the disk-cleanup skill.
tags: [trigger, disk-cleanup, disk-scanner]
runs: 1
max_turns: 6
timeout_seconds: 150
allowed_tools: [Read, Glob, Grep, Skill]
---
My Mac's disk is almost full, only 3 GB left. Find out what is taking up the space and what I can delete.
