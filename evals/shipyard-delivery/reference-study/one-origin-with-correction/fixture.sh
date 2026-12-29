#!/usr/bin/env bash
set -e
mkdir -p .claude/shipyard references
cat > .claude/shipyard/reference-study.md <<'SETTINGS'
# reference-study settings

- transfer criteria: time to find the active checklist at handover, risk of an outdated copy on a cart
- evidence locators: filename and heading
SETTINGS
cat > references/study.md <<'SOURCE'
# North Hall returns trial R17

## Trial conditions
One weekday shift staffed by regular employees. A supervisor updated the copies at the start of that shift.

## Outcome table
Desk checklist: 12 missed checks across 60 returns.
Cart checklist: 6 missed checks across 60 returns.
SOURCE
cat > references/newsletter.md <<'SOURCE'
# Volunteer newsletter

## What worked at North Hall
Moving the checklist to each cart halved the misses (trial R17, outcome table).
SOURCE
cat > references/slides.md <<'SOURCE'
# Staff training slides

## Slide 4
The newsletter's North Hall example shows half as many misses. The photograph is the North Hall cart from R17.
SOURCE
cat > references/handbook.md <<'SOURCE'
# Regional handbook

## Cart checklists
The training slides cite North Hall's 50 percent reduction as the rationale for putting a checklist on each cart.
SOURCE
cat > references/correction.md <<'SOURCE'
# North Hall R17 correction

## Corrected counting rule
The cart column excluded six checks marked "follow up at desk." Under the same counting rule used for the desk column, all six were misses. The corrected figures are 12 misses out of 60 returns for each placement. Please replace the original outcome table when citing the trial.

## Scope of follow-up
We did not time handovers, track which checklist version was used, or observe a rotating volunteer shift.
SOURCE
