---
name: fig-layout-trigger
description: A typical request for fig-layout invokes the fig-layout skill.
tags: [trigger, fig-layout]
runs: 1
max_turns: 6
timeout_seconds: 150
allowed_tools: [Read, Glob, Grep, Skill]
---
Here's the layout the designer exported: ~/Downloads/acme-checkout.fig. Look at the Figma and tell me the hierarchy and spacing of the checkout screen.
