# Changelog

Notable changes to the shipyard pack, in the [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) format. The version is the `shipyard-delivery` plugin's (named `delivery` through 0.1.0), in `plugins/shipyard-delivery/.claude-plugin/plugin.json`.

## [Unreleased]

### Added

- Six optional discovery and review skills with project settings and evaluation cases. Use `reference-study` and `experiment-design` to investigate a choice, `visual-first` and `visual-critique` to inspect alternatives, and `architecture-reset` and `project-learning` to reconsider decisions and carry lessons forward.
- `CODE_OF_CONDUCT.md`: Contributor Covenant 2.1, linked from the README.

### Fixed

- `pr-review-bench`: ships the full upstream license texts for the code it copies from Ghost, aspnetcore, Prefect and tauri in `LICENSES/`, names the right license in every fixture, and credits only the 12 injected-bug cases to Qodo.
- README: corrected the skill count after `reframe` was added.

## [0.4.2] - 2026-12-12

First part of the test-contract plan, from a week in which tests took 8.7 h of 33.4 h of agent tool time: short per-project test commands backed by a unit map, and one machine-wide test gate so runs from different projects take turns.

### Added

- `docs/test-commands.md`: the spec for a project's three test commands (`changed`, `all`, one unit by name), the unit map in `.claude/shipyard/tests.json`, the 180 s unit budget, what a command prints, the test gate (1 heavy slot with 4 workers, 2 light slots with 1, an exclusive localhost port per slot, settings in `~/.claude/shipyard/gate.json`) and exit codes (64, 75, 76, 78).
- `skills/test-setup/references/test.py`: the Python reference implementation, standard library only. The `test-setup` skill itself comes later. Fixture tests: `python tests/test-setup/run.py` (25 cases); the plan's literal checks: `python tests/test-setup/evidence.py`.
- Glossary: unit, unit map, contract, unit budget, test gate, heavy slot, light slot.
- `reframe`, user-started: teaches 8 to 12 ranked expert terms for what you're building (each with a checked link), borrows terms from 2 or 3 neighboring fields, names what you didn't mention, and rewrites your description. Copied from `/reframe` in Lauren Tan's pstack (https://github.com/cursor/plugins/tree/main/pstack, MIT); the MIT notice ships in `skills/reframe/LICENSE` and provenance is in `docs/sources/reframe.md`. Shipyard added a settings file, a no-web fallback, and optional file output. One eval case.

### Changed

- `build-workflow` brief template: a child that ran tests reports each run (command, exit code, counts, failing tests, log path, commit and uncommitted paths), and the parent, verifiers and reviewers take that result instead of running the tests again, unless covered code changed since.

## [0.4.1] - 2026-11-14

Orchestration fixes from a study of 228 of the owner's agent sessions: each agent's model comes from one config file, briefs are checked by a script before dispatch, and build runs keep the agents that share files across tasks while their cache is warm.

### Added

- Model per role: `.claude/shipyard/models.md` in the project, then `~/.claude/shipyard/models.md`, then a default (`smaller` for read-only roles and `live-run`, the session model for the rest). 13 roles; every skill that starts an agent passes the resolved model on the call. Format, roles, and measured cache costs in `docs/models.md`; an example in `examples/nestjs-prisma/.claude/shipyard/models.md`.
- `build-workflow/scripts/check-briefs.mjs`: fails a brief folder on `overlap`, `report-path`, `model-missing`, `unknown-role`, `bad-value`, `model-mismatch`, `working-folder`, `seat-model-split`, `seat-mixes-checker`, `prefix-drift`, `orphan-continuation`; `--resolve` prints the role table. Fixture test: `node tests/check-briefs/run.mjs`.
- Seats in `build-workflow`: builder (`implement`, `fixer`), checker (`verify`, `live-plan`), live-run, continued by message and replaced after 4 entries, 5 idle minutes, a second fix round, or compaction.
- Verify live splits into `live-plan.md`, written by the checker seat, and `live-verifier` running it and returning `matches` per check, mapped to a verdict mechanically.

### Changed

- `build-workflow`: parallel children wait for the plan's `Approved:` line; a read-only swarm may run under a nested lead; briefs carry `## Working folder`, checked at the start check; the status file gets a closing line per child and answers status questions; the verifier gets the acceptance checks verbatim, and a frame check never approves taste.
- `live-verifier` starts its decision subagent on the `decide` role's model instead of its own.

## [0.4.0] - 2026-11-05

The pipeline becomes a factory with gates at both ends: a plan stage that interviews you before anything is built, and evidence files that `ship` checks before it moves past verify, review, and land. Built from a retrospective of two weeks of real agent sessions; each skill's `docs/sources` note records the evidence behind its rules.

### Added

- `grill-plan`, the plan stage (1): numbered question rounds with a recommended answer per question, facts looked up rather than asked, standing questions (smallest usable version, deadline, what becomes public or irreversible, autonomy and model per role, caps and defaults, negative requirements), a round cap of 4, and a plan file at `.claude/shipyard/plans/<branch>.md` with a decisions table, acceptance checks, the first flow diagram, and an approval line `Approved: <date> plan-hash <sha256-12>` written only on your confirmation. Writes with `walkthrough`'s principles. The idea is Matt Pocock's grilling skills (MIT), recreated in shipyard's own words and credited in `docs/sources/grill-plan.md`. Four eval cases.
- `land`, stage 7: per-repo lock, base sync (re-synced at most twice if the base moves), the project gate, a merge only when settings grant `merge: auto` or you say yes, a recorded merge with read-back, a bounded deploy wait ending in a named verdict (`landed`, `gate failed`, `not merged`, `deploy did not run`), explicit issue closing, and `.claude/shipyard/reports/land-<branch>.md`. Plain git; never deletes, and never bare force-pushes (a rebase sync pushes the feature branch with `--force-with-lease` against the sha it fetched). The agent may start it; the merge stays gated. Five eval cases with a local bare repo as the remote.
- `eval-loop`: rounds against locked eval cases for prompt, skill, or instruction text, with a frozen grader hash, at least 3 replicates per case, mechanical graders before LLM graders, an unread holdout folder with a diff check, a required per-round cost cap, a fix-round cap of 5, and a real-surface run plus three raw transcripts for you before `pass`. Writes `.claude/shipyard/reports/eval-loop-<branch>.md`. Five eval cases.
- `runner-creation`: creates or hardens an unattended runner around any agent CLI run headless: launch wrapper with a lease and a pre-flight gate (an `idle` row before any model call), runs under turn, spend, and wall-clock caps with the outcome derived from state, a deny-by-default permission profile proven by a dry run, a ledger with store-side timestamps and a `lesson` column, a reaper, retries with quarantine, per-target cooldown, a needs-you queue with ageing, a yield governor, and seven acceptance gates before the schedule is enabled. The skill body names no vendor; per-platform flags live in `references/platforms.md`. Five eval cases.
- `flow-diagram` ships `scripts/parse-mermaid.mjs`, which parses a diagram once with the official Mermaid parser instead of repeated self-checks.
- `build-workflow` ships `references/brief-template.md`, used for every agent or sub-session brief: files owned, interfaces, model per role, autonomy with the always-ask list, and "no new caps, defaults or facts: list them as questions".

### Changed

- `ship` routes on evidence files: stages 0-8 (plan runs `grill-plan`, land is stage 7, demo is settings-driven at 8); it moves past verify live only when `reports/live-verify-<branch>.md` says `Result: pass` for the current commit, shows the plan as `confirmed`, `unconfirmed`, or `none` at every stage, reads the review station (`pr-review` or a project gate) from settings, and requires the eval-loop report when prompt or skill text changed. Three regression evals: `refuses-stale-verify-report`, `routes-no-plan-to-grill`, `routes-to-land-after-describe`.
- `live-verify` triggers on "does it actually work", "check it live", and "verify these claims"; a new `claims` mode judges a list of claims with `review-verifier`; every run writes a report bound to the commit with `Checked:` and `Not checked:`; a third failure stops the line, and `blocked` gets one fix attempt and then a precise ask. Two new evals.
- `flow-diagram` serves any written artifact (plans, PR descriptions, issues, docs) and reuses the plan's diagram when it is the same flow. One new eval.
- `pr-description` reads the plan file and the live-verify report: the Testing section quotes the verify result and ticks the plan's acceptance checks it covered, and the diagram reuses the plan's.
- `build-workflow` adds shared-resource rules (one child per shared resource, disjoint files, own worktrees) with no default agent cap, and a 2-minute child start check. One new eval.
- `docs/pipeline.md` is rewritten for stages 0-8: the evidence per stage, human-in-the-loop points H1-H10, caps, and the one-page factory diagram.

## [0.3.2] - 2026-10-11

### Changed

- skill-auditor's rubric matches current Claude Code and this repo ([#18](https://github.com/lokeshrana9999/shipyard/issues/18)). Invalid frontmatter YAML is graded as what it does now: the skill loads with no fields, so its description can't trigger it and `disable-model-invocation` is dropped. A multi-line description drops from high to a low `(prediction)` note, and the listing-cut check names one default, 1,024 characters. The audit finds evals in a repo-level `evals/<plugin>/<skill>/` folder, labels `${CLAUDE_*}` remedies as Claude Code only, and no longer reports a stage skill's `next:` handoff, including one that names a stage per outcome, as routing; a new eval case checks it. Severities are tables, report findings are tables, and the settings file is no longer called an overlay. `GLOSSARY.md` adds **Handoff**.
- The `docs/sources` notes no longer describe retired designs, and the numbers #25 listed for build-workflow, pr-description, skill-auditor, and walkthrough now record their basis: a link, an observation with its date, or "house default" ([#25](https://github.com/lokeshrana9999/shipyard/issues/25)). Two skill sentences claim less: build-workflow's brief says agents handed only paths spend "many" calls re-deriving context, not "most", and db-migration says hand-written SQL "can" use the schema's own name, not "tends to". `CONTRIBUTING.md` asks for the basis of each default value.

## [0.3.1] - 2026-10-11

### Changed

- Skill descriptions are about half as long ([#27](https://github.com/lokeshrana9999/shipyard/issues/27)). Each one the agent reads is now one sentence on what the skill does, one `Use when` clause naming every phrase it answers to once, and its boundary; the steps its body already holds are gone. Together the seven fall from 4,228 to 2,539 characters, all of them loaded into every session, and no quoted trigger phrase was dropped. The three user-started skills (`build-workflow`, `pr-review`, `pr-description`), whose descriptions Claude Code doesn't show the model, now have a `/` menu line with no trigger phrases, ending with a sentence that they run only when the user asks, for agents that read it as trigger text. `CONTRIBUTING.md` states the shape.

## [0.3.0] - 2026-10-10

### Added

- `db-migration`'s adapter format, `references/tools/format.md`: the fields a tool's adapter fills in, the step that reads each one, and what an adapter needs before it's enabled (every field measured on a real release, or taken from the tool's docs or source where measuring it needs a database server, and evals for the host check, the risky-change gate, and an unknown command).
- The Prisma adapter, `references/tools/prisma.md`, holding the commands, release notes, and error messages that were in `prisma-workflow`'s `SKILL.md`, plus a permission allowlist to paste into the project's `.claude/settings.json`.
- A draft Drizzle adapter, `references/tools/drizzle.md`, measured on drizzle-kit 0.31.11 against PGlite (an in-process Postgres; no Postgres server was run). It isn't enabled: detection skips it, and the skill uses it only when the settings file or the user names `drizzle` and the user agrees for that run, after seeing why it isn't enabled.
- A `legacy-settings-path` eval case: with only the old `.claude/shipyard/prisma-workflow.md` in the project, the skill stops on a host listed under its `never-write hosts` and asks for the rename.

### Changed

- **`prisma-workflow` is replaced by `db-migration`** (version 0.3.0, [#29](https://github.com/lokeshrana9999/shipyard/issues/29)): one skill holds the rules for every migration tool, and one adapter per tool, `references/tools/<tool>.md`, holds that tool's commands. Prisma is the only enabled adapter. The command is now `/shipyard-delivery:db-migration`; `/shipyard-delivery:prisma-workflow` is removed, with no stub left in its place. The settings file is now `.claude/shipyard/db-migration.md`. While that file is missing, the skill reads `.claude/shipyard/prisma-workflow.md` as Prisma settings, its `allowed hosts` and `never-write hosts` included, and asks once for the rename; the old name may stop being read in a later release. If both files exist, it reads `db-migration.md`, still stops on every host the old file lists under `never-write hosts`, and asks for the old file to be merged into the new one and deleted. To migrate: rename the file, add `tool: prisma`, and rename the keys as the skill's `references/overlay-example.md` lists (`prisma directory` becomes `schema path` and `migrations path`, its `(run commands from <dir>)` note becomes `working directory`, `create migration` becomes `create without applying`, `apply migration` becomes `apply`, `generate client` becomes `regenerate client`). If you installed with `npx skills add` or by copying, delete the old `prisma-workflow/` folder from each skills folder you copied the pack into (`.agents/skills/` by default, `~/.agents/skills/` with `-g`, or an agent's own folder such as `.gemini/skills/` or `~/.gemini/skills/`; `docs/agents-install.md` lists them), or the agent keeps loading it beside `db-migration`. If you pasted the snippet from `docs/agents-install.md` into `AGENTS.md` or `GEMINI.md`, change `prisma-workflow` to `db-migration` in it. The skill pre-approves no commands, so in Claude Code each Prisma command asks for permission. The Prisma adapter's `allowlist`, pasted into the project's `.claude/settings.json`, approves only commands that change no database: the CLI check, `status`, and regenerating the client. Creating a migration, `diff`, applying, and deploying still ask.
- `ship` finds schema and migration files through `db-migration`: the `schema path` and `migrations path` in its settings file, else the schema and migration globs of its enabled adapters. It runs no migration tool to find them.

### Fixed

- Creating a migration no longer applies other pending migrations unreviewed. Prisma's `migrate dev --create-only` first applies every migration already pending in the folder, so `db-migration` runs `status` before it and takes each pending migration through the step 4 gate first. After the command it checks the output for a refusal whatever the exit code, and stops if no new migration file was written.
- A host under `never-write hosts` stops the run even when it's a loopback address or also listed under `allowed hosts`.
- The hand-written migration audit's `diff` command works on Prisma 6. `prisma-workflow` gave only the Prisma 7 form, `migrate diff --to-schema`, which 6.19.3 rejects with `unknown or unexpected option: --to-schema`; the Prisma adapter gives Prisma 6 its own form, with `--to-schema-datamodel` and `--shadow-database-url`, and runs it only when the project sets its own shadow database URL, since Prisma resets the shadow database it's given.
- `prisma-workflow` (now `db-migration`) stops for every change in `references/risky-changes.md`, including an index on an existing table, removing an enum value, and (a new row) making an existing column required. It counts every existing table as large and full, since production's row counts can't be seen ([#17](https://github.com/lokeshrana9999/shipyard/issues/17)).
- `prisma-workflow` (now `db-migration`) checks in step 1 that every database the CLI will connect to (datasource, direct URL, shadow database) is local or listed under the new `allowed hosts` setting, and always stops on a host under the new `never-write hosts` setting, before generating anything. It prints only the host, never the connection string.
- `prisma-workflow` (now `db-migration`) checks that Prisma is installed as a project dependency and that `prisma migrate --help` lists the subcommands it uses, instead of reading a version it had nothing to compare with, and stops on an unknown command rather than running a similarly named one. A plan-only request skips these commands and says they still have to pass.

## [0.2.0] - 2026-09-29

### Added

- `plugins/shipyard-delivery/README.md` and `LICENSE`, which Anthropic's plugin directory requires in the plugin folder.
- A `relevance` block on the marketplace entry, so Claude Code can suggest the plugin after reading a `schema.prisma`, a Prisma migration, or a `package.json` that depends on `prisma` or `@prisma/client` (only where an admin allowlists the marketplace).
- `homepage`, `author.url`, and more `keywords` in `plugin.json`.
- Published as a public repo. Install tested in Claude Code (marketplace) and Codex (`npx skills add ... -g` plus the Codex agent files).
- `concern-reviewer` agent: maps the review catalog onto one slice of the diff, then reviews each mapped concern.
- `pr-review` ships `scope.sh`, which writes the diff and its added lines, and `references/workflow.js`, the runnable pipeline.
- `pr-review-bench` evals: 12 pull requests with injected bugs from Qodo PR-Review-Bench and 4 clean upstream pull requests picked by hand, with upstream license notices.
- `docs/`: pipeline, installing in other agents, helper agents, evals, and one generated page per skill.
- `scripts/gen-docs.mjs`, which generates `docs/skills/` from each `SKILL.md`, with a `--check` mode.
- `LICENSE` (MIT), `CONTRIBUTING.md`, this changelog, and `examples/ship-transcript.md`.
- Install for other agents with the skills CLI (`npx skills add`).

### Changed

- **The plugin is renamed from `delivery` to `shipyard-delivery`** (version 0.2.0), and its folder from `plugins/delivery` to `plugins/shipyard-delivery`. Commands are now `/shipyard-delivery:<skill>` and agents `shipyard-delivery:<agent>`. The marketplace keeps its name, `shipyard`, and its `renames` map moves existing installs on Claude Code v2.1.193 or later. To migrate by hand: `claude plugin uninstall delivery@shipyard`, then `claude plugin install shipyard-delivery@shipyard`.
- The GitHub repo is moving from `lokeshrana9999/claude-skills-pack` to `lokeshrana9999/shipyard`; install commands and links use the new name (GitHub redirects the old one).
- Skill descriptions lead with the words a user would say ("review my PR", "write the PR description", "plan a migration"); `prisma-workflow` now also matches questions about planning a migration.
- `pr-review` runs as map and review per diff slice, a mechanical evidence check, then one `review-verifier` over every finding; the report is compiled from confirmed findings only. Slices are about 400 added lines, grouped by directory, with security-sensitive paths on their own, at most 6.
- Every agent runs on the model of the session that started it (`model: inherit`); model tiers are gone.
- `live-verify` reports every check on its own line when a run is blocked.
- The README is cut to the pitch, install, first run, and the skills table; the rest moved to `docs/`. `plugins/delivery/platforms/README.md` and `plugins/delivery/evals/README.md` now point to `docs/`.
- README and manifests describe the pack as Agent Skills for any agent, with Claude Code as one install path.

### Removed

- `review-scorer` agent and `pr-review`'s prefilter, selection, and size-tier funnel (`references/pipeline.md`).
- The `voice` plugin.

## [0.1.0] - 2026-09-28

### Added

- The `shipyard` marketplace with the `delivery` plugin.
- Skills: `ship` (router), `walkthrough`, `design-tests`, `prisma-workflow`, `live-verify`, `pr-review`, `pr-description`, `build-workflow`, `flow-diagram`, and `skill-auditor`, each reading `.claude/shipyard/<skill>.md` project settings.
- Agents: `test-designer`, `live-verifier`, `review-scorer`, and `review-verifier`, with Codex and Gemini CLI copies generated by `scripts/gen-agents.mjs`.
- The `signal` output style for Claude Code.
- Eval cases per skill, scored against the no-plugin baseline, with `scripts/run-evals.sh`, `scripts/eval-stats.py`, and a WSL config for Windows.
- Example project settings for a NestJS + Prisma API.
- A private `voice` plugin placeholder with no skills.

[Unreleased]: https://github.com/lokeshrana9999/shipyard/commits/main
[0.3.2]: https://github.com/lokeshrana9999/shipyard/compare/438a36a...main
[0.3.1]: https://github.com/lokeshrana9999/shipyard/compare/f951a4d...438a36a
[0.3.0]: https://github.com/lokeshrana9999/shipyard/compare/95352af...f951a4d
[0.2.0]: https://github.com/lokeshrana9999/shipyard/tree/95352af
[0.1.0]: https://github.com/lokeshrana9999/shipyard/tree/main

<!-- TODO: add a skills.sh badge to the README once the repo has a page on skills.sh. -->
