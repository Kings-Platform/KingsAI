---
name: google-calendar-trigger
description: A typical request for google-calendar invokes the google-calendar skill.
tags: [trigger, google-calendar]
runs: 1
max_turns: 6
timeout_seconds: 150
allowed_tools: [Read, Glob, Grep, Skill]
---
I have a weekly scheduled job that creates an all-day "Office" event every Monday in my team calendar. Make it a plain script that runs without AI: how should the script create and delete the events?
