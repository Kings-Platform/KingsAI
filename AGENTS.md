# KingsAI — instruções pra IA

- **O que é e como instalar:** [README.md](README.md).
- **Decisões e fases:** `docs/`, local e fora do git — o repo é feito pra poder ser público. Se a pasta existir, `docs/Roadmap.md` é o ponto de partida.

## Regras do repo

- Conteúdo dos plugins (skills, agentes, `claude-md/`) e README em **inglês**; docs de decisão em `docs/` em português.
- **Nada que cite empresa, cliente ou pessoa** — isso vai pra marketplace privado (ex.: `Acme-AI`) ou pro arquivo pessoal privado.
- Skill: a `description` é o gatilho — dizer **quando** usar, com as frases que o usuário falaria.
- Agente: `tools` mínimo pro trabalho dele.
- Validar antes de commitar e testar instalação num config temporário: seção [Validating](https://kings-platform.github.io/KingsAI/guides/Maintenance.html#text-validating) do site.

## Versionamento

- **Uma versão por plugin**, no `version` do `plugins/<nome>/.claude-plugin/plugin.json`, escrita pelo bot da release — não editar à mão. Tag `x.y.z-<sigla>` (ex.: `1.0.1-core`; siglas `core`, `general`, `swift`, `workspace`): número primeiro, sigla no mapa `suffixes` do `release.yml`.
- O tipo vem do **título do PR**: `[KTK-1][MINOR] Título` (card opcional), `MAJOR|MINOR|PATCH|NONE`, ou label `no-version`. O merge é **squash** (o assunto do commit é o título).
- O `release.yml` (KingsActions `plugin-release`) versiona só os plugins que o push mudou: um **único** commit de bot na `main` com os `plugin.json` e o `RELEASES.md`, e uma release por plugin nesse commit.
- Cada plugin tem uma label com a sigla (`.github/labeler.yml`), colocada sozinha no PR. O `kings-career` vem de outro repo e não é versionado aqui.
- **CI no PR:** um workflow só, o `pr.yml`: `Verify` (título, validação, lint, auditoria) → `Eval` de cada plugin → `Result`, o único check obrigatório. Depois do `Result`, o `Self-update` mergeia sozinho um PR do Kings Agent que só mexe em `.github/` e não pede release. Padrão em [KingsActions](https://github.com/Kings-Platform/KingsActions/blob/main/.github/workflows/README.md).
- **Eval:** roda no `pr.yml` quando o PR mexe em plugin e não está em draft, depois que o `Verify` passa. Pra repetir, "Re-run" do job; avulso, o `eval.yml` manual. Gasta a cota da assinatura Claude do Gui; a anotação *Eval usage* mostra tokens e o equivalente em US$.

## Git

- **PR sempre aberto como draft.** Nenhum workflow automático roda em draft. Só passa pra *ready for review* quando estiver tudo ok: sair do draft inicia o pipeline e, se o PR mexe em plugin, o eval automático, que gasta a cota da assinatura do Gui (cerca de US$ 1,66 equivalente por rodada completa no KingsCareer). Cada push com o PR fora do draft roda de novo. Eval que falha deixa o `Result` vermelho e bloqueia o merge.
- **Nunca mergear com check vermelho ou pendente**, eval incluído. O `Result` trava o merge; a regra é esperar a pipe terminar e tratar a falha: corrigir o código, corrigir o teste ou, se for problema da CI, corrigir a CI. Só então mergear.
- Trunk-based: branch curta a partir do `main`, PR, o Gui mergeia no GitHub.
- A IA faz os commits; o Gui revisa.
- **Wiki junto com o PR:** mudança que afeta um guia (o que a skill ou o agente não conta sozinho) leva a atualização da wiki na branch
  `pr-<número do PR>` de `KingsAI.wiki.git`, nunca direto na `master`; o `wiki-sync` publica e
  apaga a branch no merge.
- **Site de documentação:** https://kings-platform.github.io/KingsAI/, gerado pelo Agents Atlas a cada
  release. Skills, agentes e plugins saem do próprio repo; a wiki só tem os guias (o que não dá pra gerar),
  na ordem do `_Sidebar.md`. Mudou só a wiki: rodar o `site-publish` à mão.
- Mensagem de commit curta e direta, em inglês.
