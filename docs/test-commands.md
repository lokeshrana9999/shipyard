# Test commands and the test gate

Every project an agent tests in has three short test commands, backed by a unit map in `.claude/shipyard/tests.json`, and every run on the machine passes through one test gate, so runs from different projects and worktrees take turns instead of slowing each other down. This page is the spec: a reference implementation in Python lives in `plugins/shipyard-delivery/skills/test-setup/references/test.py`, and an implementation in any other language must behave as described here.

## the three commands

Each project spells them in its own idiom. In a Python project:

| Command | Runs |
|---|---|
| `python tools/test.py changed` | the units whose covered code differs from the base branch |
| `python tools/test.py all` | every unit |
| `python tools/test.py <unit>` | one unit, by its name in the unit map |

A JavaScript project uses npm scripts instead (`npm run test:changed`, `npm run test:all`, `npm run test -- <unit>`). There is no `fast` or `full` tier and no shared `shipyard test` command.

The command runs from the project's root or any folder below it, in the main checkout or any worktree, with no environment set by hand.

## the contract: `.claude/shipyard/tests.json`

Committed in each project. A project without this file has no test commands yet; an agent builds them with the `test-setup` skill before it runs any test.

```json
{
  "version": 1,
  "base": "main",
  "budget_seconds": 180,
  "runner": "unittest",
  "python": [".venv/Scripts/python.exe", ".venv/bin/python"],
  "env": {"SKETCHKIT_PROJECT": "{main}/../sabun-sets", "PYTHONIOENCODING": "utf-8"},
  "all_on_change": ["pyproject.toml", "requirements*.txt"],
  "ignore": ["docs/**", "out/**", "*.md"],
  "units": [
    {
      "name": "test_layers",
      "covers": ["sketchkit/layers.py", "sketchkit/tests/test_layers.py"],
      "command": ["{python}", "-m", "unittest", "sketchkit.tests.test_layers"],
      "seconds": 12.4,
      "measured": "2026-12-12T10:04:31"
    }
  ]
}
```

| Field | Required | Meaning |
|---|---|---|
| `version` | yes | `1` |
| `base` | no, `main` | the branch `changed` compares against |
| `budget_seconds` | no, `180` | the unit budget |
| `runner` | no, `other` | how failures are read from a unit's output: `unittest`, `pytest`, `vitest` or `other`; a unit may override it with its own `runner` |
| `python` | no | interpreter paths, relative to a checkout root, tried in order; the first that exists fills `{python}` |
| `node` | no | the same for `{node}` |
| `env` | no | variables set for every unit command; values may use the placeholders below; a variable already set in the caller's environment wins and is passed through unexpanded |
| `all_on_change` | no | path patterns whose change selects every unit |
| `ignore` | no | path patterns whose change selects no unit |
| `units` | yes | the unit map, a list in run order |
| `units[].name` | yes | unique; letters, digits, `_`, `-`, `.` |
| `units[].covers` | yes | path patterns of the code the unit tests, its own test files included |
| `units[].command` | yes | argument list; run from the checkout root; exit 0 means the unit passed |
| `units[].seconds` | no | last recorded seconds run alone; written by the commands, never by hand |
| `units[].measured` | no | local time of that recording, ISO 8601 to the second |
| `units[].runner` | no | overrides the top-level `runner` for this unit |

Duplicate or invalid unit names, a missing required field, or JSON that does not parse is a contract problem (exit 78).

Path patterns are relative to the checkout root, with `/` as separator: `*` matches within one folder, `**` matches zero or more whole folders (`docs/**` matches `docs/a.md` and `docs/x/a.md`), `?` matches one character. A pattern with no `/` matches the file name in any folder.

Placeholders, in `command` and `env` values:

| Placeholder | Becomes |
|---|---|
| `{root}` | the root of the checkout the command runs in |
| `{main}` | the root of the main checkout (the parent of `git rev-parse --git-common-dir`) |
| `{python}`, `{node}` | the first path in `python` or `node` that exists under `{root}`; only if none does, the first that exists under `{main}` |
| `{jobs}` | the slot's worker count |

If `{python}` or `{node}` is used and no listed path exists in either checkout, the command stops with exit 78 and names every path it tried. This is how a worktree with no `.venv` uses the main checkout's.

## how `changed` picks units

1. The changed paths are: the files that differ between the merge base of `HEAD` and `base` and the working tree, plus untracked files not ignored by git. If `base` does not exist locally, `origin/<base>` is used; if neither exists, every unit runs and the command says why.
2. A changed path that matches `all_on_change` selects every unit.
3. A changed path that matches `ignore` selects nothing.
4. Otherwise the path selects every unit whose `covers` matches it.
5. A changed path that no unit covers and no pattern names selects every unit, and the command prints it as `unmapped: <path>`, so the map gets fixed instead of a test being skipped.
6. If nothing is selected, the command prints `changed: no unit covers the changed files` and exits 0.

Selected units run in map order.

## the unit budget

A unit, run alone on a quiet machine, finishes within `budget_seconds` (180 s). The budget binds each unit, never a whole `changed` or `all` run.

After a run by name (`<unit>`), the command records the unit's seconds and `measured` in the contract, but only when all of these hold: the unit passed, and no other test-gate slot, in any project, was held at any time during the run (checked at start, every second, and at the end). Otherwise it prints the time with the reason it was not recorded. Runs of `changed` and `all` print times and record nothing, so they never exit 76.

When a recorded time exceeds the budget, the command prints `over budget: <unit> took <s> s alone (budget 180 s)` and exits 76. A unit over budget is split by a subagent, by cutting dependencies, with no assertion removed; if it cannot, the user decides.

## what a command prints

The whole output of every unit goes to a log file under `<git-common-dir>/shipyard-tests/`, named `<YYYYmmdd-HHMMSS>-<command>.log`, where `<command>` is `changed`, `all` or the unit name; the newest 20 are kept. The terminal gets:

1. One start line: the units selected, the slot taken and its worker count.
2. While waiting for the gate, one line every 30 s naming who holds the slot.
3. For each failing unit, each failing test with its traceback (read per `runner`; with `other`, or when nothing can be read, the last 40 lines of the unit's combined stdout and stderr).
4. One summary line: `passed` or `FAILED`, units passed and failed, tests run when the runner reports them, wall seconds, and the log path.

Then it exits with the code below. Never pipe it through `tail`, `grep` or `Select-Object`: the failure and the log path are already in the output.

## the test gate

One gate per machine, shared by every project and language. It hands out slots; it does not start or limit processes itself.

| Pool | Slots | Workers per slot | Taken by |
|---|---|---|---|
| heavy | 1 | 4 | a run predicted to take more than 180 s |
| light | 2 | 1 | a run predicted to take 180 s or less |

The prediction is the sum of the selected units' `seconds`, counting 180 for a unit with none. The threshold is a fixed 180 s, whatever the contract's `budget_seconds`. The pool follows from the prediction; a caller never chooses. Both pools run at the same time, so with the defaults at most 6 worker processes run, leaving 2 of the laptop's 8 physical cores free; change `gate.json` on a machine with fewer. The command passes the slot's worker count to the runner itself: the reference runs at most that many unit commands at once, and `{jobs}` gives it to a runner that parallelises inside one command.

**Mechanism.** A slot is an exclusive listen on a fixed 127.0.0.1 TCP port: on Windows set `SO_EXCLUSIVEADDRUSE` before binding; elsewhere bind without `SO_REUSEADDR` or `SO_REUSEPORT`; in Node use `listen({exclusive: true})`. Holding the listening socket is holding the slot, so the operating system frees the slot the moment the holder exits or is killed, and there is no stale lock to clean up. The socket must not be inherited by child processes. Slots are numbered from 0: heavy slot `i` is port `base_port + i`, light slot `i` is port `base_port + 10 + i`. A light run tries every light slot; a heavy run every heavy slot. Neither borrows from the other pool.

**Who holds it.** After taking a slot, the holder overwrites `<home>/gate/<pool>-<i>.json`: `pid`, `project` (the main checkout's folder name), `command`, `checkout`, `since` (local time, ISO 8601 to the second). It is never deleted. A waiter reads that file only while the port is held, so a leftover file from a dead holder is never believed.

**Checking without taking.** To see whether a slot is held, connect to its port: a connection that succeeds means it is held. The budget check uses this on every slot except the run's own.

**Waiting.** A run that finds every slot of its pool held retries twice a second, prints `waiting for the <pool> slot: held by <project> <command> (pid <pid>) since <time>` every 30 s, and gives up after 30 minutes with exit 75.

`<home>` is `~/.claude/shipyard`, or the folder in the environment variable `SHIPYARD_HOME` when set (tests use it to keep off the real gate). Settings live in `<home>/gate.json`, and the pool table above gives their defaults; every field is optional and a missing file means all defaults:

```json
{"base_port": 47800, "heavy": {"slots": 1, "workers": 4}, "light": {"slots": 2, "workers": 1}, "wait_minutes": 30, "report_seconds": 30}
```

A run predicted over 180 s outlives the 180 s tool limit of an agent's foreground call, so skills and briefs start it in the background and wait for its exit notice; they never poll with sleep.

## exit codes

| Code | Meaning |
|---|---|
| 0 | every selected unit passed, or `changed` selected none |
| the runner's own | at least one unit failed: the exit code of the first failing unit in map order |
| 64 | usage error: unknown command or unit name |
| 75 | gave up waiting for the gate |
| 76 | every unit passed, and a recorded time is over the unit budget |
| 78 | contract problem: no or invalid `tests.json`, or no interpreter found |
| 130 | interrupted; running units were stopped |

A unit failure outranks 76: when both happen, the runner's code is returned and the over-budget line is still printed.
