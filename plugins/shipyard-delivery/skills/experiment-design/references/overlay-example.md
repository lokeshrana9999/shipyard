# Project settings example

A project keeps these optional defaults in `.claude/shipyard/experiment-design.md`. Apply them within the current request and any binding project constraints.

```markdown
# experiment-design settings

- trial budget: one staffed session
- available materials: training samples and a reusable timing sheet
- guardrails: practice stock only, with no external participants or permanent changes
- decision criteria: reduce setup time while meeting the existing quality requirement
- observation record: use the project's trial log headings
```

- `trial budget` sets the default time, sample or resource ceiling. Use the requested budget when given. Otherwise use a scope justified by the available resources and mark uncertain estimates.
- `available materials` names the inputs the project ordinarily has for trials. Use the inputs available for this decision and flag critical gaps.
- `guardrails` names binding project constraints, such as unacceptable effects or exposure limits. Confirm execution scope from the request.
- `decision criteria` supplies known priorities or thresholds. Use the criteria agreed for this decision. If competing priorities have no agreed tradeoff, present the point where the choice changes.
- `observation record` names an existing format. By default, provide a compact observation sheet with conditions, results and anomalies.
