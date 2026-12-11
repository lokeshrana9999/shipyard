# Shipyard

Agent Skills that take a code change through a delivery pipeline. These terms are the ones the skills, docs, and settings files share.

## Language

**Stage**:
One step of the delivery pipeline (explain, plan, test design, implement, verify live, review, describe, demo), run by one skill or by the agent's normal session.
_Avoid_: step, phase

**Handoff**:
The line that ends a stage skill by naming the stage that comes next, or one stage per outcome; it names stages, it never starts them.
_Avoid_: routing, next step

**User-started skill**:
A skill the agent never starts on its own; only the user starts it, with its command in Claude Code or by asking for it by name in other agents.
_Avoid_: user-invoked, user-only, manual skill

**Settings file**:
A project's `.claude/shipyard/<skill>.md`, whose values win over a skill's defaults.
_Avoid_: overlay, config

**House default**:
A default value or rule the maintainers chose by judgment, with no source or measurement behind it.
_Avoid_: guess, arbitrary default, unsourced default

**Adapter**:
The tool-specific part of the migration skill: which tool a project uses, how it is detected, and the commands that create, apply, and check migrations. Shipped per tool, overridden by the settings file.
_Avoid_: driver, provider, backend

**Role**:
A named job an agent does in a run (`implement`, `verify`, `live-run`, and the rest of the 13 in `docs/models.md`); the unit a model is configured per.
_Avoid_: agent type, persona

**Model layer**:
One of the places a role's model is read from, in order: the project's `.claude/shipyard/models.md`, the user's `~/.claude/shipyard/models.md`, the default.
_Avoid_: model config level, tier

**Seat**:
One agent continued by message across several tasks of a run, so the files it read stay in its context; replaced, not resumed, once its cache has expired.
_Avoid_: persistent agent, worker, task agent

**Development database**:
A database whose data can be lost without harming anyone. Defined by that role, not by where it is hosted.
_Avoid_: local database, dev DB

**Risky change**:
A schema change whose generated migration can lose data or lock a busy table. The migration skill lists them in one table and stops for every one.
_Avoid_: dangerous change, destructive change

**Gate**:
A point in a skill where the agent stops, shows what it is about to do, and waits for the user to choose.
_Avoid_: checkpoint, approval step

**Unit**:
A group of a project's tests that runs with one command and is selected or skipped as a whole: in a Python project a test module with its recorded dependencies, in a JavaScript workspace one package.
_Avoid_: test group, shard, bucket

**Unit map**:
The list of a project's units in `.claude/shipyard/tests.json`: each unit's name, the code it covers, its command, and its last measured seconds.
_Avoid_: test index, test manifest

**Contract**:
A project's committed `.claude/shipyard/tests.json`, the unit map plus the settings its test commands read; a project without one has no test commands yet.
_Avoid_: test config, tests file

**Unit budget**:
The 180 s a unit may take when run alone by name on a quiet machine. It binds each unit, never a whole `changed` or `all` run.
_Avoid_: time limit, test timeout

**Test gate**:
The machine-wide queue every project's test commands pass through, so runs from different projects and worktrees take turns; its settings are in `~/.claude/shipyard/gate.json`. Not the same as a gate in a skill.
_Avoid_: test lock, test queue, semaphore

**Heavy slot**:
The test gate's one slot for a run predicted to take over 180 s; its holder runs with 4 workers.
_Avoid_: full slot, big slot

**Light slot**:
One of the test gate's two slots for a run predicted to take 180 s or less; its holder runs with 1 worker.
_Avoid_: fast slot, small slot
