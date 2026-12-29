#!/usr/bin/env bash
set -eu
mkdir -p .claude/shipyard archive
cat > .claude/shipyard/project-learning.md <<'SETTINGS'
- audience: print workshop coordinators
- source pointers: archive/blue-ledger.md, archive/trial.md
SETTINGS
cat > recap.md <<'RECAP'
# Workshop recap, March 20

We switched to numbered trays because the March 12 trial found fewer
pickup mix-ups.
RECAP
cat > archive/blue-ledger.md <<'LEDGER'
# March 3 decision note

Owner: workshop coordinator. Adopt numbered trays starting today.
Set aside the colored-clip proposal. No rationale was recorded.
LEDGER
cat > archive/trial.md <<'TRIAL'
# March 12 trial, one staffed pickup

The trial operator recorded one pickup mix-up with numbered trays and
three with plain trays on comparable small orders. Order was fixed.
Unstaffed pickup and large orders were outside the trial.
TRIAL
