---
name: readme-writer-agent
description: Rewriting a README that grew too long goes from the readme-style skill to the readme-writer agent.
tags: [trigger, readme-style, readme-writer]
runs: 1
max_turns: 8
timeout_seconds: 150
allowed_tools: [Read, Glob, Grep, Skill, Agent]
---
The README.md of this repo got far too long. Rewrite it following my README standard. It's a small command-line tool that converts CSV files to JSON; the author is Ana Lima, GitHub login `ana-example`, avatar https://example.com/ana.png. There is no demonstration image. You don't need to read the repo yourself first.
