---
name: git-delivery
description: Takes work that is done to a branch, a commit, a pull request and the merge, in any repository — creates the branch, commits and pushes, opens the PR finished and tells the user where to review, fixes it until the checks are green, merges after the approval, syncs branches and cleans the merged ones. Use when the user says "open the PR", "push this", "commit this", "merge the PR", "update the PR", "clean the merged branches", "abre o PR", "sobe isso", "faz o merge", "apaga as branches mergeadas". A project with its own git skill starts there, and that skill points here for the steps.
---

# Git delivery

This skill holds the **steps**. The **rules** (branch names, title, body, labels, language, evidence, merge
method) are the repository's: its `AGENTS.md` or `CLAUDE.md`, the docs it points to, its PR
template, or the project's own git skill. Nothing written → follow the last
merged PRs of that repository.

| Step | Who |
|---|---|
| Decide branch, base, title, body, labels, who signs | This session |
| Branch, commit, push, cleaning merged branches | `git-operator` agent |
| Open, edit, audit or merge a PR | `pr-operator` agent |
| Review the PR and approve it | **Only the user** |

The agents run on a small model: give them **every value resolved**. They decide nothing and stop on anything
unexpected.

## Who signs

- All the code was written by the AI → the **Kings Agent** signs commits, push and PR, so the user can approve
  it: `AGENT_OWNER` for `git-operator`, nothing for `pr-operator`
- The user wrote part of it → their name: no `AGENT_OWNER`, and `AS_USER: yes`

## Open a PR

1. Resolve the values from the repository's rules. A value only the user has (a card number, for instance) is
   asked, never invented
2. `git-operator`: `create-branch`, then `commit-push`
3. `pr-operator` with `ACTION: open`. **The PR is opened directly**, with no preview in the chat: the user
   reviews it on GitHub. It opens as draft only when the work isn't finished or the repository says so
4. Wait for the checks. A failure that comes from the PR is fixed before the user is called
5. Send the link, with what changed in one or two lines

A change asked in the review → commit on the same branch; title or body → `ACTION: edit`.

## Merge

1. The user approved **that** PR, on GitHub or in the chat, and every check is green. An approval never covers
   another PR; "wrap it up" is not an approval. A project may give a standing permission (sync PRs, for
   instance): it is written in the project's rules
2. `pr-operator` with `ACTION: merge` and the repository's method. A PR that lists no checks is refused as not
   green; `NO_CHECKS: yes` is only for a repository or PR known to have none
3. The card, when there is one, is closed with the `board` skill

## Stacked PRs

Two ordinary PRs, the second with the branch of the first as its base. Merge from the top of the stack down to
the base. A repository whose CI only runs for PRs to `main` gives the second one no checks until the first is
merged: say it, and merge it with `NO_CHECKS: yes`.

## Sync a branch

A PR whose head is the upper branch itself (`main` → `develop`), merged with a **merge commit**, never squash:
the two branches keep a shared history and the next sync shows only new commits.

## Clean merged branches

`git-operator` with `ACTION: clean-merged` lists the branches whose PR was merged with the same last commit.
Show the list; after the ok, run it again with `CONFIRM: yes`.

## Avoid

- Merging with a red or pending check
- Retrying a failed check until it passes without reading why it failed
- `git push --force` on a branch someone else uses
