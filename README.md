<p align="center"><img src="docs/assets/banner.png" alt="shipyard" width="100%"></p>

# shipyard

Shipyard provides 21 agent skills for discovery, review and software delivery. Its nine-stage delivery workflow takes a code change from question to merged pull request. Ask `ship` where your branch stands and what comes next.

What you get:

- A router, `ship`, that reads your branch and names the next stage.
- A skill for each stage that has one, each ending with a `next:` line that names the stage after it.
- A `pr-review` that checks every finding against the diff and has a second agent validate it.
- Per-project settings files, so each skill follows your team's conventions.

The skills use the open [Agent Skills](https://agentskills.io) format (a folder with a `SKILL.md`). They are built and evaluated in Claude Code. In Codex, installing the skills and agents and having Codex find them is tested; running the stages end to end there isn't yet.

## Quick start

### Claude Code

```sh
claude plugin marketplace add lokeshrana9999/shipyard
claude plugin install shipyard-delivery@shipyard
```

The first command adds this repo as a marketplace named `shipyard`. The second installs the `shipyard-delivery` plugin at user scope (add `-s project` to it for one project): the 21 skills, four [helper agents](docs/helper-agents.md) that `pr-review` and `build-workflow` start as subagents, and the `signal` output style (answer first, one next step), which you pick in Claude Code's settings. Update with `claude plugin update shipyard-delivery@shipyard`; remove with `claude plugin uninstall shipyard-delivery@shipyard`. Before 0.2.0 the plugin was named `delivery`; if you installed it then, see the migration note in [CHANGELOG.md](CHANGELOG.md#020---2026-09-28).

### Codex, Gemini CLI, Cursor, GitHub Copilot, OpenCode, and others

From your project root, with Node.js installed:

```sh
npx skills add lokeshrana9999/shipyard --skill '*' --agent codex -y
```

Replace `codex` with your agent (`cursor`, `gemini-cli`, ...). This uses the [skills CLI](https://github.com/vercel-labs/skills) to copy all the skills into `.agents/skills/`. Add `-g` to install for all your projects (into `~/.agents/skills/`) instead of one. Tested with `--agent codex -g` before 0.4.0: all ten skills of that release installed, and Codex listed them.

Then paste the short snippet from [docs/agents-install.md](docs/agents-install.md#3-paste-the-agentsmd-snippet) into your project's `AGENTS.md` (`GEMINI.md` for Gemini CLI). It gives the agent the stage order and tells it not to start `pr-review`, `pr-description`, or `build-workflow` unless you ask, which Claude Code enforces on its own and other agents don't. The same page covers updating, the optional helper agents, and a manual copy without the CLI.

### First run

On the branch you're working on, run `/shipyard-delivery:ship` in Claude Code, or say "ship this" in another agent. On a branch that adds a rate limiter and its tests to a small library, and ticks the only entry in its plan file `PLAN.md`, it prints:

```
Stage: 3 implement — src/rate-limit.ts and its tests in the diff; PLAN.md's one entry ticked
Skipped: 4 verify live (a library, no app to boot)
next: 5 review — /shipyard-delivery:pr-review
Then: 6 describe, 7 land, 8 demo
```

It then asks before starting the next stage, or, for a stage only you can start, prints the command to run. An annotated run is in [examples/ship-transcript.md](examples/ship-transcript.md). To see open pull requests, `ship` needs your code host's CLI (such as `gh`) installed and signed in; without it, it reports "PR: unknown".

## How it works

<p align="center"><img src="docs/assets/pipeline-illustration.png" alt="Eight of the nine stage icons in order: explain, plan, test design, implement, verify live, review, describe, demo; land, between describe and demo, has no icon yet" width="100%"></p>

```mermaid
graph LR
    S0["0 explain"]:::logic --> S1["1 plan"]:::logic
    S1 --> S2["2 test design"]:::logic
    S2 --> S3["3 implement"]:::logic
    S3 --> S4["4 verify live"]:::logic
    S4 --> S5(["5 review"]):::ui
    S5 --> S6(["6 describe"]):::ui
    S6 --> S7["7 land"]:::logic
    S7 --> S8["8 demo"]:::logic
    classDef logic fill:#52514e,color:#fff,stroke:#888,stroke-width:1.5px
    classDef ui    fill:#0072B2,color:#fff,stroke:#888,stroke-width:1.5px
```

A rectangle is a stage you or the agent can start; a pill is one only you can start, by running its skill by name. Stage names are not skill names: explain runs `walkthrough`, plan runs `grill-plan`, describe runs `pr-description`, land runs `land`, implement happens in your agent's normal session (with `db-migration` when a database schema changes), and demo runs whatever skill your `ship` settings name (none ships here).

`ship` only routes. It reads the branch with cheap read-only checks (changed files, tests, the plan file, stage reports, an open pull request), runs no builds or tests, and reports the current stage, any skipped ones, and the next one. It moves past verify live only when `.claude/shipyard/reports/live-verify-<branch>.md` says `Result: pass` for the current commit; a report for an older commit counts as not verified. `/shipyard-delivery:ship all` instead prints a `/shipyard-delivery:build-workflow` command for you to run, which runs the remaining stages as one multi-agent run. When demo comes next and no demo skill is set, `ship` says so and stops.

The stage-to-skill table, the routing rules, each skill's handoff, and how `pr-review` works are in [docs/pipeline.md](docs/pipeline.md).

## Skills

| Skill | Stage | What it does | Who starts it |
|---|---|---|---|
| `ship` | any | Places the branch in the pipeline and names the next stage | you or the agent |
| `walkthrough` | 0 explain | Writes explanations and documents answer-first, with one next action | you or the agent |
| `grill-plan` | 1 plan | Interviews you in numbered rounds, a recommended answer per question, and writes the plan file later stages enforce, with its first flow diagram and your approval line | you or the agent |
| `design-tests` | 2 test design | Writes a test-design document from the spec and the real code; writes no test code | you or the agent |
| `db-migration` | 3 implement, when a database schema changes | Makes a database schema change through the project's migration tool, with generated migrations reviewed before they're applied; ships with a Prisma adapter | you or the agent |
| `live-verify` | 4 verify live | Boots the app, drives the changed flow over HTTP or in a browser, and reports each check with evidence | you or the agent |
| `pr-review` | 5 review | Reviews a branch against the project's recurring review concerns; `/shipyard-delivery:pr-review mine` builds that list from past review comments | you only |
| `pr-description` | 6 describe | Drafts the PR title and body, shows it for approval, then creates or updates the PR | you only |
| `land` | 7 land | Syncs the base, runs the project gate, merges as the project's settings allow, records the merge with a read-back, waits a bounded time for the deploy, and reports a named verdict | you or the agent; the merge asks unless settings say `merge: auto` |
| `eval-loop` | with verify live, when the change is prompt or skill text | Improves prompt, skill, or instruction text in scored rounds: frozen grader hash, replicates, holdout cases, and your read of raw transcripts before pass | you or the agent |
| `runner-creation` | any, entered through plan | Creates or hardens an unattended runner around any agent CLI: wrapper with a pre-flight gate, permission profile, ledger, watchdog, caps, needs-you queue | you or the agent |
| `build-workflow` | several at once | Runs several stages as one multi-agent run, with capped fix loops and a separate verifier | you only |
| `flow-diagram` | any written artifact: plans, PR descriptions, issues, docs | Draws flowcharts, sequence, and state diagrams in the syntax the destination renders, reusing the plan's diagram when it's the same flow | you or the agent |
| `skill-auditor` | any | Audits `SKILL.md` files and writes a scored report with fixes | you or the agent |
| `reframe` | before plan, when you can't name what you're building | Teaches 8 to 12 expert terms for your problem with checked links, borrows terms from neighboring fields, and rewrites your description with them; adapted from Lauren Tan's pstack (MIT) | you only |
| `reference-study` | when comparing precedents | Traces observations to sources and identifies which findings transfer to your decision | you or the agent |
| `experiment-design` | before committing to an approach | Designs a small trial with a baseline, limits and actions for each possible result | you or the agent |
| `visual-first` | before choosing a visual direction | Shows comparable studies and records which features you choose | you or the agent |
| `visual-critique` | when inspecting an artifact | Locates visible problems, distinguishes risk from preference and suggests how to recheck fixes | you or the agent |
| `architecture-reset` | when reconsidering a design | Compares keeping, repairing and replacing an approach, including transition costs | you or the agent |
| `project-learning` | at a milestone or before related work | Reconstructs decisions and turns outcomes into conditional lessons for future work | you or the agent |

"You only" means the skill sets `disable-model-invocation`, so Claude Code won't start it on its own; run it as `/shipyard-delivery:<skill>`. In other agents, ask for it by name ("run pr-review against main"); Codex also takes `$<skill>` and Cursor `/<skill>`. Arguments for each skill are in [docs/skills/](docs/skills/README.md).

## Discovery and review

Use any of the six discovery skills on its own, even outside a Git repository. They leave the nine delivery stages unchanged. For example, when redesigning a timetable you could ask:

- ?Use `reference-study` to compare these examples. Which patterns depend on having a large display??
- ?Use `visual-first` to show two pocket versions with the same departures.? Once you have a proof, try `visual-critique` to check the reading order at actual size.
- ?Use `experiment-design` to plan how we could tell which version helps readers find the last train. Don't run it yet.?

If the format itself is in doubt, `architecture-reset` compares a targeted fix with changing the format. At the next edition, `project-learning` can recover the choices and check which lessons still apply. These recommendations do not approve a plan or authorize delivery.

## Configuration

Each skill reads an optional settings file at `.claude/shipyard/<skill>.md` in your project root, and its values win over the skill's defaults. The path is the same in every agent, not only Claude Code. The fields each file accepts are listed on the skill's page in [docs/skills/](docs/skills/README.md), and [examples/nestjs-prisma/.claude/shipyard/](examples/nestjs-prisma/.claude/shipyard/) holds a worked set to copy and edit.

## Documentation

| Page | Read it when |
|---|---|
| [docs/pipeline.md](docs/pipeline.md) | you want the stages, how `ship` routes, each handoff, or how `pr-review` works |
| [docs/agents-install.md](docs/agents-install.md) | you install in an agent other than Claude Code |
| [docs/helper-agents.md](docs/helper-agents.md) | you want to know what the four helper agents do |
| [docs/skills/](docs/skills/README.md) | you need one skill's arguments, settings, or handoff |
| [docs/evals.md](docs/evals.md) | you change a skill and need to run or write its evals |

## Contributing and license

[CONTRIBUTING.md](CONTRIBUTING.md) has the repo layout and the rules for changing a skill; [CHANGELOG.md](CHANGELOG.md) lists what changed between versions. Everyone taking part follows the [code of conduct](CODE_OF_CONDUCT.md).

MIT, see [LICENSE](LICENSE). The eval fixtures under `evals/shipyard-delivery/pr-review-bench/` include diffs from other projects under their own licenses, listed in [its README](evals/shipyard-delivery/pr-review-bench/README.md#license-and-attribution).
