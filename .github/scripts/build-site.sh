#!/usr/bin/env bash
# Builds the documentation site into build/site. Needs agents-atlas installed.
# DOCS_WIKI: folder of the KingsAI wiki, whose pages become the guides.
# KINGS_CAREER: local copy of KingsCareer; cloned when empty.
set -euo pipefail

: "${DOCS_WIKI:?set it to the folder of the wiki}"
wiki="$(cd "$DOCS_WIKI" && pwd)"
career="${KINGS_CAREER:-}"
if [ -n "$career" ]; then career="$(cd "$career" && pwd)"; fi
cd "$(dirname "$0")/../.."

if [ -z "$career" ]; then
  tmp="$(mktemp -d)"
  trap 'rm -rf "$tmp"' EXIT
  career="$tmp/KingsCareer"
  # Full history: the dates of last change come from it.
  git clone --quiet https://github.com/Kings-Products/KingsCareer.git "$career"
fi

agents-atlas build . --output build/site --repository Kings-Platform/KingsAI --site-name KingsAI \
  --guides "$wiki" --plugin-path "kings-career=$career"
