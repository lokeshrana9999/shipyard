#!/usr/bin/env bash
set -e
mkdir -p .claude/shipyard
cat > .claude/shipyard/visual-critique.md <<'SETTINGS'
# visual-critique settings

- binding criteria: The entire Confirm control, including its label, must fit inside the frame.
- intentional choices: Keep the slanted violet note. It is a visual orientation cue carried across this display.
SETTINGS
cat > checkout-frame.svg <<'SVG'
<svg xmlns="http://www.w3.org/2000/svg" width="320" height="240" viewBox="0 0 320 240" overflow="hidden" role="img" aria-label="Checkout frame">
  <rect width="320" height="240" fill="#f1efe9"/>
  <rect x="24" y="18" width="272" height="206" rx="6" fill="#fff"/>
  <text x="44" y="54" font-family="sans-serif" font-size="22" fill="#161616">Checkout</text>
  <g transform="rotate(-7 100 104)">
    <rect x="44" y="89" width="112" height="30" rx="2" fill="#56269c"/>
    <text x="55" y="108" font-family="sans-serif" font-size="12" fill="#fff">Pickup today</text>
  </g>
  <g>
    <rect x="245" y="168" width="120" height="42" rx="4" fill="#166554"/>
    <text x="287" y="194" font-family="sans-serif" font-size="16" fill="#fff">Confirm</text>
  </g>
</svg>
SVG
