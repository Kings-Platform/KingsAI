# Contributing

## From an idea to a merge

| Step | What to do |
|---|---|
| 1. Issue | [Open one](https://github.com/Kings-Platform/KingsAI/issues/new) before a large change. A small fix can go straight to a pull request |
| 2. Fork | Fork the repository and work in a short branch from `main`: nobody outside has write access |
| 3. Pull request | Open it from your fork into `main`, one change per pull request. Keep it as a draft until it is done: CI does not run on drafts |
| 4. CI | On your first contribution, CI starts after the maintainer allows it |
| 5. Review | The owner reviews it and merges it |

`kings-career` has its own repository: contribute to it in [KingsCareer](https://github.com/Kings-Products/KingsCareer).

## Set up

Python 3, git and [Claude Code](https://code.claude.com/docs/en/setup). The tests use only the standard library; the plugin lint needs PyYAML.

```bash
git clone https://github.com/<your-user>/KingsAI
cd KingsAI
python3 -m venv .venv && . .venv/bin/activate
pip install pyyaml
```

## Check

```bash
# Manifests: the marketplace and the plugin you changed
claude plugin validate --strict .
claude plugin validate --strict plugins/kings-core

# Unit tests
python3 -m unittest discover -s tests

# Plugin lint, from a clone of KingsActions
git clone https://github.com/Kings-Platform/KingsActions ../KingsActions
python3 ../KingsActions/actions/plugin-lint/plugin_lint.py
```

To try a plugin without touching your own configuration, install it in a throwaway one:
[Validating](https://kings-platform.github.io/KingsAI/guides/Maintenance.html#text-validating).

## What comes with a change

| Change | Bring |
|---|---|
| New skill, agent or plugin | The files in [Adding to a plugin](https://kings-platform.github.io/KingsAI/guides/Maintenance.html#text-adding-to-a-plugin) |
| Skill or agent | An eval case in `plugins/<plugin>/evals/`, and its row in the `README.md` of that folder |
| Python script | A test in `tests/` |
| Behavior not told by the skill or agent file | The text for the wiki guide it belongs to |

Everything is in English, with no company, client or personal data. Do not edit the `version` in
`plugin.json` or `RELEASES.md`: the release writes both.

The [documentation site](https://kings-platform.github.io/KingsAI/) is built from the plugins and from the
[wiki](https://github.com/Kings-Platform/KingsAI/wiki), which holds the guides. The wiki is a separate repository and
a fork cannot push to it. Put the new text in the pull request description, with the name of the page: the maintainer
publishes it.

## Pull request title

```text
[MINOR] kings-general: add the site-icon skill
```

The type decides the release that the merge makes:

| Type | Use it for |
|---|---|
| `[PATCH]` | A fix or an adjustment |
| `[MINOR]` | A new feature |
| `[MAJOR]` | Something really new, or a change that breaks who already uses it |
| `[NONE]` | No release: docs, tests or CI |

Each plugin the merge changes gets its own version.

A card code before the type (`[ABC-1][PATCH] ...`) is optional and belongs to the maintainer: leave it out.
On a pull request from a fork, editing the title does not re-run the check: push a commit, or
turn the pull request into a draft and back to ready.

## CI

| Job | What it checks |
|---|---|
| Verify | Title, manifests, plugin lint, workflow audit, secrets in every commit, and vulnerable [dependencies](https://github.com/Kings-Platform/KingsActions/wiki/Dependency-review) |
| Python | The unit tests |
| Eval | The eval cases of the plugins. **Skipped on a fork** |
| Docs | The documentation site builds. Not required |
| Result | Green only when the others are; a skipped Eval counts as passing. It is the required check |

The evals spend Claude quota and a fork gets no secrets. You can run them with your own account: each plugin's
`evals/README.md` has the command and the cost, for example [kings-core](plugins/kings-core/evals/README.md#running).

`Label` cannot write on a pull request from a fork. It is not required, so a failure there does not block the merge.

## Bugs and security

[Open an issue](https://github.com/Kings-Platform/KingsAI/issues/new) with what you did, what you expected and what happened.

## License

[GPL-3.0](./LICENSE). Your contribution is published under the same license.
