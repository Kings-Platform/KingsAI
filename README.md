# KingsAI

[![CI](https://img.shields.io/github/actions/workflow/status/Kings-Platform/KingsAI/release.yml?branch=main&event=push&label=CI)](https://github.com/Kings-Platform/KingsAI/actions/workflows/release.yml?query=branch%3Amain)
![Claude Code](https://img.shields.io/badge/Claude_Code-D97757?logo=claude&logoColor=white)
[![Documentation](https://img.shields.io/badge/GitHub_Pages-documentation-8250df?logo=githubpages&logoColor=white)](https://kings-platform.github.io/KingsAI/)
[![License](https://img.shields.io/badge/license-GPL--3.0-brightgreen)](./LICENSE)

A [Claude Code](https://code.claude.com) marketplace of reusable skills and agents. Each plugin covers
one context, and you install only the ones you need.

<details>
<summary>Index</summary>

- [Requirements](#requirements)
- [Install](#install)
- [Plugins](#plugins)
- [Documentation](#documentation)
- [Author](#author)

</details>

## Requirements

| Tool | When |
|---|---|
| [Claude Code](https://code.claude.com) | Always |
| [Other tools](https://kings-platform.github.io/KingsAI/guides/Requirements.html) | Some skills, listed by plugin |

## Install

```bash
# Add the marketplace
claude plugin marketplace add Kings-Platform/KingsAI

# Install a plugin for every project on this machine
claude plugin install kings-core@kingsai --scope user
```

Open a new Claude Code session and ask in your own words, such as "write the README of this project".

## Plugins

| Plugin | For |
|---|---|
| [`kings-core`](https://kings-platform.github.io/KingsAI/plugins/kings-core.html) | Any project: living docs, reviews, new demands, READMEs |
| [`kings-general`](https://kings-platform.github.io/KingsAI/plugins/kings-general.html) | Utilities: Notion, WhatsApp Web, remote sessions, disk space |
| [`kings-swift`](https://kings-platform.github.io/KingsAI/plugins/kings-swift.html) | Swift and iOS: code style and unit tests |
| [`kings-workspace`](https://kings-platform.github.io/KingsAI/plugins/kings-workspace.html) | Delivery: planning, board cards, user flows, pull requests |
| [`kings-career`](https://github.com/Kings-Products/KingsCareer) | Job search, from finding roles to interviews (own repository) |

## Documentation

> [!IMPORTANT]
> The [site](https://kings-platform.github.io/KingsAI/) has the complete documentation: every plugin, skill and
> agent, how they work together, and the guides.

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
