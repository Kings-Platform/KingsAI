---
name: docs-sync-agent
description: At the end of a block of work with durable knowledge, the main session hands the summary to the docs-sync agent.
tags: [trigger, docs-sync]
runs: 1
max_turns: 4
timeout_seconds: 150
allowed_tools: [Read, Glob, Grep, Agent]
---
We're done with this block of work. Summary: we decided to cache the product catalog for 10 minutes instead of fetching it on every screen open, and found that the API returns prices in cents. Sync the project's living docs with this.
