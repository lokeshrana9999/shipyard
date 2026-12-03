# Sources: reframe

Provenance for `skills/reframe/` (SKILL.md, references/overlay-example.md, LICENSE). Kept outside the skill folder so it never loads into context.

## The original: Lauren Tan's pstack `/reframe` (MIT)

The skill is copied from `pstack/skills/reframe/SKILL.md` in https://github.com/cursor/plugins (pstack by Lauren Tan, MIT, copyright 2026 Lauren Tan), as read on 2026-12-04 at commit `9e278fe4d4ecd8bfe98b1b79bf4be662efb338cc`. Unlike `grill-plan`, which took only an idea, this skill keeps the original's text: the opening paragraph, the ambiguity paragraph, the four numbered steps, and the closing link-check rule are verbatim. The MIT notice ships beside it as `skills/reframe/LICENSE`, so the notice travels with the folder when the skill is installed alone.

Kept from the original:

- User-started only (`disable-model-invocation: true`).
- Start from the operator's own files and words, not a summary.
- Disambiguate first when the description could name two or three problems.
- 8 to 12 terms ranked by how much each changes what gets built, each with a checked link.
- 2 or 3 neighboring fields, with where each analogy breaks.
- The unmentioned concerns, then the rewrite.
- Open every link; cut what can't be confirmed.

## What shipyard changed, and why

- `description` rewritten to the pack's `/` menu-line rule for user-started skills (CONTRIBUTING.md): what it does, what its argument takes, and a closing "run only when the user asks" sentence for agents that ignore the flag.
- A settings file, `.claude/shipyard/reframe.md`, as every pack skill has. House default; fields in `references/overlay-example.md`.
- A no-web fallback. The pack doesn't depend on one agent (CONTRIBUTING.md), and the original's "open every link" assumes a browsing tool. Without one, the skill drops links and says no citation was checked, instead of citing unchecked links.
- An optional file output, for projects that keep research on disk. House default: chat only.

No specifics were removed: the original names no tool, version or platform.
