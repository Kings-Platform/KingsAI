# KingsAI

![Claude Code](https://img.shields.io/badge/Claude_Code-D97757?logo=claude&logoColor=white)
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
| [Other tools](https://github.com/Kings-Platform/KingsAI/wiki) | Some skills, listed on the page of their plugin |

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
| [`kings-core`](https://github.com/Kings-Platform/KingsAI/wiki/kings-core) | Any project: living docs, reviews, new demands, READMEs |
| [`kings-general`](https://github.com/Kings-Platform/KingsAI/wiki/kings-general) | Utilities: Notion, WhatsApp Web, remote sessions, disk space |
| [`kings-swift`](https://github.com/Kings-Platform/KingsAI/wiki/kings-swift) | Swift and iOS: code style and unit tests |
| [`kings-workspace`](https://github.com/Kings-Platform/KingsAI/wiki/kings-workspace) | Delivery: planning, board cards, user flows, pull requests |
| [`kings-career`](https://github.com/Kings-Products/KingsCareer) | Job search, from finding roles to interviews (own repository) |

## Documentation

- [Install and updates](https://github.com/Kings-Platform/KingsAI/wiki/Install-and-updates): scopes and auto-update
- [Global instructions](https://github.com/Kings-Platform/KingsAI/wiki/Global-instructions): point the skills to your own guides
- [Maintenance](https://github.com/Kings-Platform/KingsAI/wiki/Maintenance): structure, adding a skill, validating and releases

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
