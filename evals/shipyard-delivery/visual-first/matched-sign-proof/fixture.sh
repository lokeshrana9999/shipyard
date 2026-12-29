#!/usr/bin/env bash
set -e
mkdir -p .claude/shipyard
cat > .claude/shipyard/visual-first.md <<'SETTINGS'
# visual-first settings

- comparison constraints: Proof both layouts at the same size and with the same wording.
- challenge condition: Add the exact notice "West Annex closes at dusk" to both layouts so we can see whether space for that notice breaks either hierarchy.
SETTINGS
