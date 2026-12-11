---
name: readme-style-trigger
description: A typical request for readme-style invokes the readme-style skill.
tags: [trigger, readme-style]
runs: 1
max_turns: 6
timeout_seconds: 150
allowed_tools: [Read, Glob, Grep, Skill]
---
Write a README.md for this repo, a small command-line tool that converts CSV files to JSON.
