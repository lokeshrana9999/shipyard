# Project settings example

A project keeps these optional defaults in `.claude/shipyard/reference-study.md`. The current request and applicable access limits govern the study.

```markdown
# reference-study settings

- source scope: supplied material and the approved reference folder
- transfer criteria: findability on first use, upkeep after revisions
- coverage: sample across audiences and document revisions unless exhaustive coverage is requested
- evidence locators: source title and heading for text, caption and region for images
```

- `source scope` narrows the sources considered by default. Use sources supplied or otherwise authorized for the task when this is omitted.
- `transfer criteria` names recurring comparison dimensions. By default, derive dimensions from the actual decision and target conditions.
- `coverage` sets a default coverage expectation or sampling preference. Explicit requests for complete coverage take precedence. By default, choose depth according to the question, uncertainty and stakes.
- `evidence locators` sets preferred anchors for the project's formats. By default, use the most precise useful anchor available. For restricted material, use the permitted locator or alias.
