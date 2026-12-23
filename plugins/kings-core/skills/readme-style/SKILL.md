---
name: readme-style
description: The owner's README standard — a short summary of what the project is, how to start using it and, when it helps, a demonstration. Use ALWAYS before creating, rewriting, shortening or reviewing a repository's README.md, in any project, and when the user says "write the README", "this README is too long", "update the README", "cria o README", "arruma o README", "o README está muito grande". Says what goes in, what goes to the wiki or site instead, and the look of each block; hands the writing to the readme-writer agent. Not for wiki pages or docs folders.
---

# README standard

A README is the **summary of the project**. It has two goals:

1. Say what the repository is, what it does, and what is needed to start using it
2. Optional: show the product (image or GIF)

Anything that serves neither goal goes somewhere else. There is no line limit: the test for each
block is "does someone who just arrived need this to understand or start?".

## Who does what

| Step | Who |
|---|---|
| Read the repository, write or rewrite the README, list what left it | `readme-writer` agent, one repository per call |
| Move what left to the wiki, site or docs | This session, **before** the new README is merged |
| Show the result and get the user's ok | This session |

A one-line fix doesn't need the agent. Give the agent the repository path, the language, the
available demonstration files and any instruction from the user. The values of the author block come
from the user's personal context; missing → ask once.

## The blocks, in order

| # | Block | Rule |
|---|---|---|
| 1 | Name and badges | Up to 4 badges, only what helps to decide: version, platform, language, license |
| 2 | What it is | One or two sentences: what it does and for whom. No history or motivation |
| 3 | Demonstration (optional) | Right after the sentence |
| 4 | Index | Inside a toggle; skip it with three sections or fewer |
| 5 | Requirements | The minimum, in one line or a short table. What only some cases need is marked optional |
| 6 | Install, run or use | One path and the smallest example that works |
| 7 | What is here (optional) | Only for a repository with many items: a short table, each row a link |
| 8 | Documentation (optional) | Links to the wiki, site or docs that exist and aren't linked above |
| 9 | Author | Photo table, always last |

The names of the sections follow the task ("Install", "Run the code", "Quick usage"). A block with
nothing to say is left out, never empty and never "coming soon".

## What stays out

| Content | Where it goes |
|---|---|
| Every input, option or command; the full catalog | Site, wiki, `action.yml`, `--help` |
| Architecture, folder tree, internal standards | Wiki or docs |
| CI, release and versioning process | Wiki or docs |
| Troubleshooting, limits, exceptions, FAQ | Wiki or docs |
| Migration and news | Release notes |

**Nothing is deleted before it exists at its destination.** Without a destination, the content stays
or the user decides. A link from another file or repository to a heading that leaves is fixed too.

## Writing

- Portuguese for Brazilian or personal-business projects; English for libraries, public tools and
  portfolio. Badge labels always in English
- Short, direct sentences, one idea each. No marketing, no emoji, no exclamation marks
- Say the fact, not the reasoning behind it: the *why* belongs to the wiki
- A table cell holds a few words. A cell that needs a full explanation is content for the wiki
- Headings in sentence case; paragraphs wrapped at about 100 columns
- Never mention a company, client or private context in a repository that may become public

## Look

**Badges** (shields.io, flat style): version `orange` linked to the release, language `blue`,
platform `lightgrey` or the brand color, license `brightgreen` linked to `LICENSE`. No release yet:
no version badge.

**Index:** the summary is "Índice" in Portuguese, "Index" in English. Keep the blank lines, or the
list doesn't render.

```html
<details>
<summary>Index</summary>

- [Requirements](#requirements)
- [Quick usage](#quick-usage)

</details>
```

**Demonstration:**

- An app, a visual component or a terminal tool almost always deserves one; a library, a set of
  actions or a docs repository doesn't
- Image by default. GIF when using the product is what explains it: main tasks only, about 20
  seconds, a few MB
- Made-up data only, never a real customer's
- Desktop at 97% width; phone screens side by side in one line, at 24–32% each

```html
<p align="center"><img width="97%" src="docs/demo.gif" alt="What the image shows"/></p>
```

**Code:** always with a language on the fence. One `#` comment per step or per system.

**Author:** heading `## Autor` / `## Author`, one cell per person.

```html
<table>
    <tr>
        <td align="center">
            <a href="https://github.com/<github-login>">
                <img src="<avatar-url>" width="100px;" alt="<Name>'s profile picture at GitHub"/><br>
                <sub>
                    <b><Name></b>
                </sub>
            </a>
        </td>
    </tr>
</table>
```

## Before delivering

- [ ] The first screen says what the project is
- [ ] The commands and examples were checked against the repository
- [ ] Every link opens and every index anchor matches its heading
- [ ] Each block passes the "someone who just arrived" test
- [ ] What left the README exists somewhere else, and nothing still links to a heading that is gone
