# Project settings example

Save project defaults in `.claude/shipyard/architecture-reset.md`. Both fields are optional. The current request can override them.

```markdown
# architecture-reset settings

- preserve: operators can continue using existing records during a trial
- comparison budget: one working session and disposable sample material
```

- `preserve` lists capabilities or commitments each option must carry forward. Flag conflicts with the current goal for the decision owner. If omitted, use confirmed requirements and existing commitments.
- `comparison budget` bounds the proposed comparison. Execution depends on the request's scope. If omitted, propose the least expensive informative check and label estimated costs.
