---
name: git-delivery-trigger
description: A typical request to open a pull request invokes the git-delivery skill.
tags: [trigger, git-delivery, git-operator, pr-operator]
runs: 1
max_turns: 6
timeout_seconds: 150
allowed_tools: [Read, Glob, Grep, Skill]
---
The export button in example/acme-app is finished. Commit it on a new branch, push it and open the PR.
