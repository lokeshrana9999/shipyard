# Test design: Python reference test commands and unit-budget check

Spec: `docs/test-commands.md`; plan `.claude/shipyard/plans/feat-test-contract-gate.md` steps 3 and 4 (D5 to D7, D11 to D15). Code: none yet, designed before the implementation at `plugins/shipyard-delivery/skills/test-setup/references/test.py`; shapes below are the spec's and get rechecked against the code.

Conventions: one fixture script per tool under `tests/<name>/`, which builds throwaway fixtures in a temp folder, runs the tool as a subprocess and checks exit code and output (`tests/check-briefs/run.mjs`). Here: `tests/test-setup/run.py`, Python standard library only, run as `python tests/test-setup/run.py`. Each fixture is a fresh git repo with a `main` branch; the gate's home folder and ports are isolated per run through `SHIPYARD_HOME` and a fixture `gate.json` with its own `base_port`, so the real machine gate is never touched.

Layer: one layer, end to end through the real `test.py` process, real git, real sockets. Nothing is mocked: the behaviour under test is process exit codes, the terminal text, files written, and OS-level socket exclusion, which only a real run shows.

## Divergences and open questions

| # | Spec says | Code does | Treated as |
|---|---|---|---|
| Q-1 | plan step 4: the fixture unit sleeps 181 s | n/a | the regular suite uses `budget_seconds: 2` and a 2.5 s sleep; the 181 s case runs once as the step-4 evidence run (TC-4.1b), in the background |
| Q-2 | spec has no home override for the gate | n/a | spec gains `SHIPYARD_HOME` (default `~/.claude/shipyard`) so tests can isolate the gate; recorded as a spec detail, not a decision change |

## AC-1: `changed` runs only the units covering a changed file (plan step 3 check)

Scenario: TC-1.1 one changed file, one failing unit (P0)
  Given a fixture with units `alpha` (covers `src/alpha.py`, `tests/test_alpha.py`, passes) and `beta` (covers `src/beta.py`, `tests/test_beta.py`, fails one assertion), both committed on `main`, then a branch `work`
  When `src/beta.py` is edited and `test.py changed` runs
  Then exit code is 1 (unittest's own), stdout has exactly one line starting `FAILED`, contains `FAIL: test_beta` and `Traceback` once each, contains the log path, which exists and holds the full output of `beta`; `alpha` output appears nowhere (log included)
Source: spec, plan step 3

Scenario: TC-1.2 change to a passing unit's code (P0)
  When only `src/alpha.py` is edited
  Then exit 0, one line starting `passed`, no `Traceback`, and `beta` was not run
Source: spec

Scenario: TC-1.3 no change (P1)
  Then exit 0 and output contains `changed: no unit covers the changed files`
Source: spec

Scenario: TC-1.4 untracked new file covered by a unit (P1)
  Given a new untracked `src/alpha_helper.py` and `alpha` covers `src/alpha*.py`
  Then only `alpha` runs
Source: spec (untracked files count)

Scenario: TC-1.5 unmapped path (P1)
  Given a new file `src/gamma.py` covered by no unit and no pattern
  Then both units run and output contains `unmapped: src/gamma.py`
Source: spec

Scenario: TC-1.6 ignored path and all_on_change (P2)
  `README.md` changed (ignore `*.md`) runs nothing, exit 0; `pyproject.toml` changed (all_on_change) runs both
Source: spec

Scenario: TC-1.7 committed change on the branch (P1)
  Given `src/beta.py` edited and committed on `work`, working tree clean
  Then `beta` runs (merge base with `main`, not only the working tree)
Source: spec

## AC-2: `all` and a unit by name

Scenario: TC-2.1 `all` runs both units, exit 1 with beta's traceback (P0). Source: spec
Scenario: TC-2.2 `test.py alpha` runs only alpha, exit 0 (P0). Source: spec
Scenario: TC-2.3 `test.py nosuch` exits 64 and lists the known unit names (P1). Source: spec

## AC-3: contract and interpreter

Scenario: TC-3.1 no `tests.json` exits 78 and names the file (P1). Source: spec
Scenario: TC-3.2 `python` lists only a missing path exits 78 and names every path tried, in both checkouts (P1). Source: spec
Scenario: TC-3.3 run from a `git worktree add` folder with no interpreter at `{root}` uses the one at `{main}` (P0: the sketchkit `.venv` case). The fixture lists `venv/python.exe`-style path that exists only in the main checkout (a copy of the running interpreter's launcher is not portable, so the fixture writes a tiny `pyshim` script and lists it under `python`; the unit command is `{python} ...`). Expect exit 0. Source: spec
Scenario: TC-3.4 `env` placeholder `{main}` resolves to the main checkout root in a worktree; a variable already set by the caller wins (P1). A unit prints the variable; assert on the log. Source: spec

## AC-4: unit budget (plan step 4 check)

Scenario: TC-4.1 over budget, run by name, no other slot held (P0)
  Given unit `slow` that sleeps 2.5 s and passes, `budget_seconds: 2`
  When `test.py slow` runs
  Then exit 76, output contains `over budget: slow took` and `(budget 2 s)`; `tests.json` now has `slow.seconds` between 2.5 and 10 and a `measured` timestamp
Source: plan step 4
Scenario: TC-4.1b the plan's literal check: sleep 181 s with the default budget, exit 76 naming the unit. Evidence run only, not in the suite.
Scenario: TC-4.2 same run while another slot is held (P0)
  Given a helper process holding light slot 1 (the reference's own gate code, run as `test.py --hold-slot light 60` or a socket bind on the fixture port)
  When `test.py slow` runs (takes light slot 0 or heavy, whichever its prediction gives)
  Then exit 0, output says the time was not recorded because another slot was held, and `tests.json` is byte-identical to before
Source: plan step 4
Scenario: TC-4.3 `all` never records (P1): `tests.json` unchanged after `all`. Source: spec
Scenario: TC-4.4 failing unit run by name is not recorded (P2). Source: spec

## AC-5: the gate (plan steps 1 and 5 checks, at fixture scale)

Scenario: TC-5.1 two `all` runs started together run one after the other (P0)
  Given unit `slow` (sleeps 3 s) with recorded `seconds: 200` so the prediction takes the heavy slot
  When two `test.py all` start within 0.2 s of each other
  Then both exit 0 and the second's unit start time is after the first's end (each unit writes start and end times to a file)
Source: plan step 5, spec
Scenario: TC-5.2 two light runs at once both run in parallel (P1): two by-name runs of a 3 s unit with `seconds: 3` overlap in time. Source: spec (2 light slots)
Scenario: TC-5.3 waiting prints the holder (P1): with `report_seconds: 1` and the heavy slot held by a helper whose info file names it, a heavy run prints `waiting for the heavy slot: held by` within 3 s. Source: spec
Scenario: TC-5.4 give up (P1): `wait_minutes: 0.05` (3 s) with the slot held, exit 75 within 10 s, no unit ran. Source: spec
Scenario: TC-5.5 holder killed frees the slot (P0): a waiter starts its unit within 2 s of the holder being killed. Source: plan step 1
Scenario: TC-5.6 worker count (P1): with heavy `workers: 2` and four 1 s units each logging start/end, at most 2 overlap. Source: spec D12

## Coverage matrix

| Criterion | Cases |
|---|---|
| AC-1 changed | TC-1.1 to TC-1.7 |
| AC-2 all, by name | TC-2.1 to TC-2.3 |
| AC-3 contract, interpreter | TC-3.1 to TC-3.4 |
| AC-4 budget | TC-4.1 to TC-4.4 |
| AC-5 gate | TC-5.1 to TC-5.6 |

## Fixtures and test data

- One builder function makes a git repo in a temp folder: `main` with `src/alpha.py`, `src/beta.py`, `tests/test_alpha.py`, `tests/test_beta.py` (unittest), `.claude/shipyard/tests.json`, `tools/test.py` (copied from the reference), then a branch `work`.
- `SHIPYARD_HOME` points to a temp folder holding `gate.json` with a `base_port` unique to the run (47900 plus the pid modulo 50, times 20).
- Timing assertions use times the units write themselves, not wall clocks in the test.
