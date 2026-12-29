#!/usr/bin/env bash
set -e
mkdir -p .claude/shipyard
cat > .claude/shipyard/experiment-design.md <<'SETTINGS'
# experiment-design settings

- trial budget: 45 minutes total for this session
- available materials: six distinct practice kit recipes, duplicate stock for each, one packer, one checker and one known-incomplete practice kit
- guardrails: practice stock only. Any missed required item that escapes the normal final check rules out rollout.
- decision criteria: compare packer time and omissions caught at the final check separately. The shift lead has not agreed how much faster packing must be to accept an extra caught omission.
SETTINGS
