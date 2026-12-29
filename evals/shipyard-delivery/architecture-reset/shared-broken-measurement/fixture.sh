#!/usr/bin/env bash
set -eu
mkdir -p .claude/shipyard
cat > .claude/shipyard/architecture-reset.md <<'SETTINGS'
- preserve: the foil embossing station interface
- comparison budget: 45 minutes and two sample pieces
SETTINGS
cat > trial-notes.md <<'NOTES'
# Batch measurements

A, B, and C came from separate workstations. All read outside the allowed
thickness range on gauge G.

# Control check

After C, gauge G read the certified 10 mm control as 12 mm. An independently
calibrated bench gauge read the control as 10 mm. There are no independent
readings for the batches.
NOTES
