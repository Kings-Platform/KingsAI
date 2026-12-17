# KingsAI

![Claude Code](https://img.shields.io/badge/Claude_Code-D97757?logo=claude&logoColor=white)
[![License](https://img.shields.io/badge/license-GPL--3.0-brightgreen)](./LICENSE)

</br>

A [Claude Code](https://code.claude.com) marketplace with reusable agents and skills, one
**plugin** per context — the same idea as [KingsScript](https://github.com/Kings-Platform/KingsScript)
layers, using Claude Code's own plugin system.

- Improve reuse: agents and skills written once, installed on every machine.
- Improve focus: each context (generic, a stack, a company) is a plugin enabled only where it applies.

#### Index

- [Plugins](#plugins)
- [Install](#install)
- [Global instructions](#global-instructions)
- [Structure](#structure)
- [Adding to a plugin](#adding-to-a-plugin)
- [Validating](#validating)
- [CI and releases](#ci-and-releases)
- [Author](#author)

## Plugins

Each plugin has a page in the [wiki](https://github.com/Kings-Platform/KingsAI/wiki) — the source of truth for what it does and how its
pieces fit.

| Plugin | Scope | Documentation |
|---|---|---|
| [`kings-core`](plugins/kings-core/) | Any project: living docs, style review, code review rounds, new demands, README style, Figma files | [wiki](https://github.com/Kings-Platform/KingsAI/wiki/kings-core) |
| [`kings-general`](plugins/kings-general/) | General-purpose utilities, outside any project or workflow: site icons, handing design work to OpenDesign, remote Claude Code sessions, handling Notion pages, databases and automations, creating and deleting Google Calendar events from unattended scripts, reading and editing Strava activities, clearing chosen items from Chrome history, freeing disk space on a Mac | [wiki](https://github.com/Kings-Platform/KingsAI/wiki/kings-general) |
| [`kings-swift`](plugins/kings-swift/) | Swift and iOS: code style and unit tests, driven by the `SWIFT_STYLE_GUIDE` and `SWIFT_UNIT_TESTS` named paths | [wiki](https://github.com/Kings-Platform/KingsAI/wiki/kings-swift) |
| [`kings-workspace`](plugins/kings-workspace/) | The Kings Team, process roles that run a delivery: a TPO that breaks an approved plan into staged cards, a board keeper that creates and updates them with a flow diagram per epic, and user flows drawn in draw.io, with one drawing per test scenario. Also the steps from finished work to a merged pull request. Driven by the `KINGS_BOARD` named path | wiki (to write) |
| [`kings-career`](https://github.com/Kings-Products/KingsCareer) (own repository, listed here) | Job search as an operation: find roles, screen a posting, apply through an ATS or by email, reach out on LinkedIn, triage the inbox, prepare for interviews — with the human approving what goes out. Driven by the `CAREER_PROFILE` named path | [wiki](https://github.com/Kings-Platform/KingsAI/wiki/kings-career) · [getting started](https://github.com/Kings-Platform/KingsAI/wiki/kings-career-getting-started) |

Company-specific plugins live in their own private marketplaces, installed next to this one.

## Install

```bash
# Add the marketplace (or a local clone, to edit plugins in place)
claude plugin marketplace add Kings-Platform/KingsAI

# Install a plugin — user scope: every project on this machine
claude plugin install kings-core@kingsai --scope user
```

| Scope | Where it applies | Setting |
|---|---|---|
| `user` | Every project on the machine | `~/.claude/settings.json` |
| `project` | Everyone in a repo | `<repo>/.claude/settings.json` |
| `local` | Only you, in a repo | `<repo>/.claude/settings.local.json` |

Components are namespaced by plugin: the agent is `kings-core:docs-sync`.

Installed plugins are **copied to a cache, pinned to a commit** — editing the source changes
nothing until an update:

```bash
# From GitHub: fetch the marketplace, then update the plugin
claude plugin marketplace update kingsai
claude plugin update kings-core@kingsai

# From a local clone: commit, then update — it takes the commit checked out, even on a branch
claude plugin update kings-core@kingsai
```

**Auto-update:** `/plugin` → Marketplaces → kingsai → Enable auto-update (or `"autoUpdate": true`
in the marketplace's `extraKnownMarketplaces` entry). Claude Code then checks once per session and
says "Plugin updated · Run /reload-plugins to apply" when there is a new version.

With [KingsScript](https://github.com/Kings-Platform/KingsScript), `kings ai-update` does all of it,
and its daily checkup runs it by itself — skipping a local clone that isn't clean and on its
default branch.

> [!NOTE]
> An update applies to new sessions — restart the running ones.

## Global instructions

Plugins can't carry always-on instructions, so [`claude-md/global.md`](claude-md/global.md) is
linked as the user's `CLAUDE.md`. It imports three files from `~/.kings-ai/`, outside this repo:

| File | What it holds |
|---|---|
| `~/.kings-ai/personal.md` | Personal context — who you are, how you like to work. Private |
| `~/.kings-ai/paths.default.md` | A link to [`claude-md/paths.md`](claude-md/paths.md), the named-path **defaults** |
| `~/.kings-ai/paths.md` | This machine's **path overrides** — see [Named paths](#named-paths). Private |

```bash
# Links ~/.claude/CLAUDE.md to global.md (a previous real file is kept as a dated .bak), links the
# path defaults as ~/.kings-ai/paths.default.md and creates the two private files from their
# templates, if missing. Safe to run again
./KingsAI/install/install.sh
```

Move what's personal from the `.bak` into `personal.md` — the template says what goes where.

### Named paths

Skills cite a **name** instead of a path. Each value points to an **index** (`README.md` /
`index.md`) that maps the pages behind it.

| File | Role |
|---|---|
| [`claude-md/paths.md`](claude-md/paths.md) | **Defaults** — every name, pre-mapped to its original source. Ships with the repo |
| `~/.kings-ai/paths.md` | **Overrides** — only the names that differ on this machine; each becomes the standard for its name |

**Order, topic by topic:** the override is the standard and wins on what it covers; conventions
the project's `CLAUDE.md` points to fill its gaps; the default fills what's left — and is the
standard when there's no override. `global.md` holds only this rule and imports both files (the
defaults through the link `~/.kings-ai/paths.default.md`, created by the install).

A work machine pointing the Swift skills to the company's own guide:

```markdown
| Name | Path |
|---|---|
| `SWIFT_STYLE_GUIDE` | `~/Repos/docs/StyleGuide/README.md` |
| `SWIFT_UNIT_TESTS` | `~/Repos/docs/StyleGuide/unit-tests/README.md` |
```

A source whose file doesn't exist on this machine is skipped and the next one applies; when
nothing resolves, Claude asks — it never guesses another location. New name: add it to
`claude-md/paths.md` with its default.

### Only the named path, in your own `CLAUDE.md`

You don't have to adopt `global.md` (the author's working rules) to use a plugin. Keep your
`CLAUDE.md` and add the names you need, with the same table shape:

```markdown
## Named paths

Skills cite a name instead of a path; each value is the index of what the name maps.

| Name | Path |
|---|---|
| `SWIFT_STYLE_GUIDE` | `~/Repos/docs/StyleGuide/README.md` |
```

That is the whole route: the skills read the name from the instructions in context.
`install.sh` stays for whoever wants `global.md`; it respects `CLAUDE_CONFIG_DIR`, so the route can
be tried in a throwaway config too.

## Structure

| Path | What it is |
|---|---|
| [`.claude-plugin/marketplace.json`](.claude-plugin/marketplace.json) | The marketplace — lists every plugin |
| `plugins/<name>/.claude-plugin/plugin.json` | A plugin's manifest |
| `plugins/<name>/agents/` | Subagents, one `.md` each |
| `plugins/<name>/skills/<skill>/SKILL.md` | Skills |
| [`claude-md/`](claude-md/) | Always-on instructions, linked into `~/.claude/` |
| [`install/`](install/) | Links the instructions and the path defaults, and creates the two private files from [`personal.example.md`](install/personal.example.md) and [`paths.example.md`](install/paths.example.md) |

## Adding to a plugin

- **Skill:** `plugins/<plugin>/skills/<name>/SKILL.md`, with `name` and a `description` that says
  when to use it — the description is what triggers it
- **Agent:** `plugins/<plugin>/agents/<name>.md`, with `name`, `description` and `tools`
- **Plugin:** a folder under `plugins/` with `.claude-plugin/plugin.json`, plus its entry in
  `marketplace.json`
- Nothing that names a company, client or person — that goes to a private marketplace
- Document it in the [wiki](https://github.com/Kings-Platform/KingsAI/wiki): the README only lists the plugins

## Validating

```bash
# Manifests
claude plugin validate .
claude plugin validate plugins/kings-core

# Install in a throwaway config, so the real ~/.claude stays untouched
export CLAUDE_CONFIG_DIR="$(mktemp -d)"
claude plugin marketplace add ./KingsAI
claude plugin install kings-core@kingsai --scope user
claude plugin list

```

</br>

---

## CI and releases

- Every PR runs `claude plugin validate --strict`, the KingsActions `plugin-lint` and a workflow audit; the PR title carries the release type (`[MINOR] Title`, `MAJOR|MINOR|PATCH|NONE`, or the `no-version` label).
- On merge to `main`, each changed plugin gets its own release, tagged `x.y.z-<suffix>` (`core`, `general`, `swift`, `workspace`); one bot commit writes the `plugin.json` versions and `RELEASES.md`.
- The plugin eval (`eval.yml`) runs only by hand: it spends Claude subscription quota.

</br>

---

## Author

<table>
    <tr>
        <td align="center">
            <a href="https://github.com/Gui25Reis">
                <img src="https://avatars1.githubusercontent.com/u/48360732" width="100px;" alt="Gui Reis's profile picture at GitHub"/><br>
                <sub>
                    <b>Gui Reis</b>
                </sub>
            </a>
        </td>
    </tr>
</table>
