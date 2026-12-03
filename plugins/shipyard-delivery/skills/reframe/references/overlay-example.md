# Project settings example

A project keeps this at `.claude/shipyard/reframe.md`. Every setting is optional; anything left out keeps the default in SKILL.md.

```markdown
# reframe settings

- terms: 6 to 8
- fields: 2
- output: file .claude/shipyard/reframe/
- known terms: event sourcing, CQRS
```

- `terms` replaces the 8 to 12 default.
- `fields` replaces the 2 or 3 neighboring fields default.
- `output: file <path>` also writes the answer to that path; a folder gets `<topic>.md` inside it. The default is chat only.
- `known terms` lists words the team already uses; they are not taught again, and the rewrite keeps them.
