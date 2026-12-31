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
| Review only, nothing edited | The same agent, in review mode |
| Move what left to the wiki, site or docs, and fix the links to it from other repositories | This session, **before** the new README is merged |
| Show the result and get the user's ok | This session |

A one-line fix doesn't need the agent. Give the agent the repository path, a local clone
of its wiki when there is one, the language, the author
values, the demonstration files, where else to look for links to this README and any instruction from
the user. Author values: the block of the current README, then the user's personal context; missing →
ask once.

## The blocks, in order

| # | Block | Rule |
|---|---|---|
| 1 | Name and badges | CI, when the repository has it, plus up to 5 badges, only what helps to decide: version, platform, language, documentation, license |
| 2 | What it is | One or two sentences: what it does and for whom. No history or motivation. When the name misleads (a backend with no server), say so in a callout |
| 3 | Demonstration (optional) | Right after the sentence |
| 4 | Index | Inside a toggle, Author included; skip it with two sections or fewer, not counting Author |
| 5 | Requirements | Always a table, never bullets. What only some cases need is marked optional |
| 6 | Install, run or use | One path and the smallest example that works |
| 7 | What is here (optional) | Only for a repository with many items or capabilities. With a site: a short paragraph on the kinds of item. Without one: a table, each row a link |
| 8 | Documentation (optional) | With a site: one callout to it, nothing else. Without one: links to the wiki or docs |
| 9 | Author | Photo table, always last |

The smallest example (block 6), by kind of repository:

| Kind | Example |
|---|---|
| App | Where to get it, then how to run the code |
| Library | Install and one call |
| Command line | Install and one command |
| Actions and workflows | One `uses:` block |
| Collection of items | How to use or try one of them |

Some kinds change the order or the blocks:

| Kind | Difference |
|---|---|
| Product | A tool or library other people install: [its own order](#product) |
| Template | Numbered steps, from creating the repository to checking it |
| Docs repository | Without a site, the list of pages is the product |
| Collection of items | The item table may come before Requirements |
| Assets or files for several languages | An "Overview" before Install: what is generic and what is generated for each one. May keep a short "Add a file" task when adding files is the normal use |
| Tool that acts on the user's accounts | A short "Risks" block, before Documentation |
| Organization page (`profile/README.md` of `.github`) | One sentence, the project table and links; no badges, index or requirements |
| Private | Also says who has access, when that is needed to start |

The names of the sections follow the task ("Install", "Run the code", "Quick usage"). A block with
nothing to say is left out, never empty and never "coming soon".

### Product

A product shows itself before it explains itself. The order:

| # | Block | Rule |
|---|---|---|
| 1 | Top, centred | Logo as the title, one sentence, a line of three or four links, the badges |
| 2 | Demonstration | A tour of the product in use, see [Look](#look). A second image, of a result seen outside the product, may follow it: then each one has a caption |
| 3 | Index | In its toggle |
| 4 | Highlights | Four to six lines, `**[Name](page):** what it does`, each one linked to its page of the site. A limit that decides whether it serves the reader comes first, in one sentence |
| 5 | Live examples | Real results anyone can open, in a toggle: `Site`, `What it documents`, `Start with`. Left out when there is none; "used by" is only for third parties |
| 6 | Requirements, Install, Quick start, Documentation | As above |
| 7 | Third-party software | In a toggle; what the licences ask to stay visible stays outside it |
| 8 | Author | Last |

The demonstration follows the highlights, in the same order and with the same names.

**A site is the single source.** When the repository publishes one (catalog, API reference, design
system, help), the README doesn't list its pages, components or options, and doesn't link the wiki
as documentation beside it. A requirement may still link its own setup page:

```markdown
> [!IMPORTANT]
> The [catalog](https://<owner>.github.io/<repo>/) has the complete documentation.
```

## What stays out

| Content | Where it goes |
|---|---|
| Every input, option or command; the full catalog | Site, wiki, `action.yml`, `--help` |
| Architecture, folder tree, internal standards | Wiki or docs |
| CI, release and versioning process | Wiki or docs |
| Troubleshooting, limits, exceptions, FAQ | Wiki or docs |
| Migration and news | Release notes or wiki; a link under Documentation is fine |
| How to contribute, not even a link | `CONTRIBUTING.md`: GitHub shows it beside the README. Missing → report it |

**Nothing is lost.** The agent returns the full text of what has no destination, or is only partly
there; this session moves it, or puts it back, before the merge. When there is no obvious place,
the user decides. A repository without a wiki uses its docs folder, when that folder is in git.

## Writing

- Portuguese for Brazilian or personal-business projects, even when the code is in English; English
  for libraries, public tools and portfolio. Badge labels always in English
- Short, direct sentences, one idea each. No marketing, no emoji, no exclamation marks
- Say the fact, not the reasoning behind it: the *why* belongs to the wiki
- A table cell holds a few words. A cell that needs a full explanation is content for the wiki
- Headings in sentence case; paragraphs wrapped at about 120 columns
- Never mention a company, client or private context in a repository that may become public

## Look

**Badges** (shields.io, flat style): version `orange` linked to the release, license `brightgreen`
linked to `LICENSE`, language `blue`, platform or tool in its brand color, the last two with `logo=`.
No release yet: no version badge.

```markdown
[![Version](https://img.shields.io/badge/version-1.2.0-orange)](https://github.com/<owner>/<repo>/releases/tag/1.2.0)
[![CI](https://img.shields.io/github/actions/workflow/status/<owner>/<repo>/<workflow>.yml?branch=main&event=push&label=CI)](https://github.com/<owner>/<repo>/actions/workflows/<workflow>.yml?query=branch%3Amain)
![Python](https://img.shields.io/badge/python-3.13+-blue?logo=python)
![macOS](https://img.shields.io/badge/macOS-000000?logo=apple&logoColor=white)
[![Documentation](https://img.shields.io/badge/GitHub_Pages-documentation-8250df?logo=githubpages&logoColor=white)](https://<owner>.github.io/<repo>/)
[![License](https://img.shields.io/badge/license-GPL--3.0-brightgreen)](./LICENSE)
```

- **Documentation:** only with a site. The left side is the platform that hosts it, always clickable
- **CI:** right after the version. `<workflow>` is the one that runs the tests on a push to the default branch, never
  the one of the pull requests. No such workflow, or a private repository: no CI badge
- **Version:** a dynamic badge (`github/v/release`, `pypi/v`) when the release is automatic; the
  fixed one when the release updates it. A repository used by major tag shows the tag
  (`release-v2`); one where each item has its own version shows none

**Published as a package** (PyPI, npm): the README is also the package's page, so links and images are
absolute. A callout shows there as a plain quote.

**Index:** the summary is "Índice" in Portuguese, "Index" in English. Keep the blank lines, or the
list doesn't render.

```html
<details>
<summary>Index</summary>

- [Requirements](#requirements)
- [Quick usage](#quick-usage)

</details>
```

**Top of a product:** the badges stay in Markdown inside the centred block, with blank lines around them.

```html
<h1 align="center">
    <img width="380" src="<logo-url>" alt="<Name>"/>
</h1>

<div align="center">

One sentence that says what it does.

[Documentation](<site>) · [Getting started](<site>/getting-started/) · [PyPI](<package>)

[![Version](<badge>)](<release>)

</div>
```

**Table in a toggle:** the heading stays outside, and the summary says what is inside.

```html
## Live examples

<details>
<summary>Sites in use, generated by <Name></summary>

| Site | What it documents | Start with |
|---|---|---|

</details>
```

**Demonstration:**

- An app, a visual component or a terminal tool almost always deserves one; a library, a set of
  actions or a docs repository doesn't
- Image by default. An animation when using the product is what explains it: the main tasks in 20 to 30
  seconds, visible pointer, a pause on each result, a loop with no jump, a few MB
- An animation is a lossless WebP: smaller than a GIF, with the exact colours, and it plays on GitHub and PyPI
- A product's tour carries a label with the name of the highlight on screen
- One file for the light theme and one for the dark theme when the product has both
- The files live in the `images/` folder of the wiki, so a new recording doesn't grow the repository. A
  repository without a wiki, or a private one, keeps them in its docs folder
- Made-up data only, never a real customer's
- Desktop at 97% width; phone screens side by side in one line, at 24–32% each

```html
<p align="center">
    <picture>
        <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/wiki/<owner>/<repo>/images/demo-dark.webp"/>
        <img width="97%" src="https://raw.githubusercontent.com/wiki/<owner>/<repo>/images/demo-light.webp" alt="What the animation shows"/>
    </picture>
</p>
```

**Caption**, centred under the image, a few words with no period: before `</p>`, add `<br>` and `<sub>Example of a generated site</sub>`.

An image of the wiki only answers after the wiki is published: until then, show the user a rendered copy of
the README with the local files.

**Code:** always with a language on the fence. One `#` comment per step or per system.

**Author:** heading `## Autor` / `## Author`, one cell per person. In Portuguese the image says
`alt="Foto do <Name> no GitHub"`.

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

Whoever writes the README:

- [ ] The first screen says what the project is
- [ ] The commands and examples were checked against the repository
- [ ] Every link opens and every index anchor matches its heading
- [ ] Each block passes the "someone who just arrived" test
- [ ] Tests and scripts that read the README still pass (`grep -rn README` in tests and workflows)

This session, before the merge:

- [ ] What left the README exists somewhere else, and nothing still links to a heading that is gone
- [ ] A wiki page or image the README links to is published with it, not after
- [ ] The user saw the README rendered, with its demonstration, in both themes
