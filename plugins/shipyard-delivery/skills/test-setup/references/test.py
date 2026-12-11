#!/usr/bin/env python3
"""Run this project's tests through the machine-wide test gate.

    python tools/test.py changed     the units whose covered code differs from the base branch
    python tools/test.py all         every unit
    python tools/test.py <unit>      one unit, by its name in the unit map

Reads the unit map in .claude/shipyard/tests.json. Spec: docs/test-commands.md in the shipyard repo
(claude-skills-pack). Python standard library only; any Python 3.8+ can start it, and the units run with the
interpreter the contract names, found in this checkout or else in the main checkout.

Exit codes: 0 passed (or nothing selected); the first failing unit's own code; 64 usage; 75 gave up waiting
for the gate; 76 a recorded unit time is over the unit budget; 78 contract problem; 130 interrupted.
"""
import datetime
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

EXIT_USAGE, EXIT_GATE_TIMEOUT, EXIT_OVER_BUDGET, EXIT_CONTRACT, EXIT_INTERRUPTED = 64, 75, 76, 78, 130
CONTRACT = Path(".claude") / "shipyard" / "tests.json"
POOL_THRESHOLD = 180.0          # D13: predicted seconds above this take the heavy slot
UNMEASURED_SECONDS = 180.0      # D13: a unit with no recorded time counts as this
LOGS_KEPT = 20
TAIL_LINES = 40
GATE_DEFAULTS = {"base_port": 47800, "heavy": {"slots": 1, "workers": 4}, "light": {"slots": 2, "workers": 1},
                 "wait_minutes": 30, "report_seconds": 30}
NAME_RE = re.compile(r"^[A-Za-z0-9_.-]+$")
RUNNERS = ("unittest", "pytest", "vitest", "other")


class Stop(Exception):
    """Leave with this exit code after printing the message."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def say(text=""):
    print(text, flush=True)


def now_iso():
    return datetime.datetime.now().replace(microsecond=0).isoformat()


# ------------------------------------------------------------------------------------------ git and checkouts

def git(root, *args):
    r = subprocess.run(["git", "--no-optional-locks", "-C", str(root), *args], capture_output=True)
    if r.returncode != 0:
        raise subprocess.CalledProcessError(r.returncode, args, r.stdout, r.stderr)
    return r.stdout


def checkouts(cwd):
    """(root of this checkout, root of the main checkout, git common dir)."""
    try:
        root = Path(os.fsdecode(git(cwd, "rev-parse", "--show-toplevel")).strip()).resolve()
        common = Path(os.fsdecode(git(cwd, "rev-parse", "--git-common-dir")).strip())
    except (OSError, subprocess.CalledProcessError):
        raise Stop(EXIT_CONTRACT, f"test: {cwd} is not inside a git checkout")
    if not common.is_absolute():
        common = (Path(cwd) / common).resolve()
    main = common.parent if common.name == ".git" else root
    return root, main, common


def changed_paths(root, base):
    """Paths that differ between the merge base with `base` and the working tree, plus untracked files.
    Returns (paths, None) or (None, reason to run everything)."""
    ref = None
    for candidate in (base, f"origin/{base}"):
        try:
            git(root, "rev-parse", "--verify", "--quiet", candidate + "^{commit}")
            ref = candidate
            break
        except subprocess.CalledProcessError:
            continue
    if ref is None:
        return None, f"base branch {base!r} not found (nor origin/{base})"
    try:
        merge_base = git(root, "merge-base", "HEAD", ref).decode().strip()
        diff = git(root, "diff", "--name-only", "--no-renames", "-z", merge_base, "--")
        untracked = git(root, "ls-files", "--others", "--exclude-standard", "-z")
    except subprocess.CalledProcessError as e:
        return None, f"git could not compare with {ref} ({e.stderr.decode(errors='replace').strip()})"
    paths = {os.fsdecode(p) for p in (diff + untracked).split(b"\0") if p}
    return sorted(paths), None


# ----------------------------------------------------------------------------------------------- the contract

def glob_regex(pattern):
    """`*` within a folder, `**` zero or more whole folders, `?` one character; no `/` means any folder."""
    if "/" not in pattern:
        pattern = "**/" + pattern
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif pattern.startswith("**", i):
            out, i = out + ".*", i + 2
        elif pattern[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif pattern[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(pattern[i]), i + 1
    return re.compile(out + r"\Z")


def matches(patterns, path):
    return any(glob_regex(p).match(path) for p in patterns)


def load_contract(root):
    path = root / CONTRACT
    if not path.is_file():
        raise Stop(EXIT_CONTRACT, f"test: no contract at {path}. Build the test commands with the test-setup skill "
                                  "before running tests here.")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Stop(EXIT_CONTRACT, f"test: {path} cannot be read: {e}")
    problems = []
    if not isinstance(data, dict) or data.get("version") != 1:
        problems.append("`version` must be 1")
        data = data if isinstance(data, dict) else {}
    units = data.get("units")
    if not isinstance(units, list) or not units:
        problems.append("`units` must be a non-empty list")
        units = []
    seen = set()
    for n, unit in enumerate(units):
        if not isinstance(unit, dict):
            problems.append(f"units[{n}] is not an object")
            continue
        name = unit.get("name")
        if not isinstance(name, str) or not NAME_RE.match(name):
            problems.append(f"units[{n}].name is missing or has characters other than letters, digits, _ - .")
        elif name in seen:
            problems.append(f"unit name {name!r} appears twice")
        seen.add(name)
        if not (isinstance(unit.get("covers"), list) and all(isinstance(c, str) for c in unit["covers"])):
            problems.append(f"units[{n}].covers must be a list of path patterns")
        if not (isinstance(unit.get("command"), list) and unit["command"]
                and all(isinstance(c, str) for c in unit["command"])):
            problems.append(f"units[{n}].command must be a non-empty list of strings")
        if unit.get("runner", "other") not in RUNNERS:
            problems.append(f"units[{n}].runner must be one of {', '.join(RUNNERS)}")
    if data.get("runner", "other") not in RUNNERS:
        problems.append(f"`runner` must be one of {', '.join(RUNNERS)}")
    for key in ("python", "node", "all_on_change", "ignore"):
        value = data.get(key, [])
        if not (isinstance(value, list) and all(isinstance(v, str) for v in value)):
            problems.append(f"`{key}` must be a list of strings")
    if not isinstance(data.get("env", {}), dict):
        problems.append("`env` must be an object")
    if problems:
        raise Stop(EXIT_CONTRACT, f"test: {path} is not a valid contract: " + "; ".join(problems))
    return path, data


class Placeholders:
    def __init__(self, root, main, contract, jobs):
        self.values = {"root": str(root), "main": str(main), "jobs": str(jobs)}
        self.root, self.main, self.contract = root, main, contract

    def tool(self, key):
        if key not in self.values:
            tried = []
            for base in (self.root, self.main):
                for rel in self.contract.get(key, []):
                    candidate = base / rel
                    tried.append(str(candidate))
                    if candidate.is_file() and key not in self.values:
                        self.values[key] = str(candidate)
                if key in self.values:
                    break
            if key not in self.values:
                raise Stop(EXIT_CONTRACT, f"test: no {key} interpreter found; tried: " + (", ".join(tried) or
                                          f"nothing (the contract lists no `{key}` paths)"))
        return self.values[key]

    def expand(self, text):
        def one(m):
            key = m.group(1)
            return self.tool(key) if key in ("python", "node") else self.values[key]
        return re.sub(r"\{(root|main|jobs|python|node)\}", one, text)


# --------------------------------------------------------------------------------------------------- the gate

def gate_home():
    return Path(os.environ.get("SHIPYARD_HOME") or Path.home() / ".claude" / "shipyard")


def gate_settings():
    settings = json.loads(json.dumps(GATE_DEFAULTS))
    path = gate_home() / "gate.json"
    if path.is_file():
        try:
            user = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            raise Stop(EXIT_CONTRACT, f"test: {path} cannot be read: {e}")
        for key, value in user.items():
            if isinstance(value, dict) and isinstance(settings.get(key), dict):
                settings[key].update(value)
            else:
                settings[key] = value
    return settings


def slot_ports(settings, pool):
    offset = 0 if pool == "heavy" else 10
    return [settings["base_port"] + offset + i for i in range(settings[pool]["slots"])]


def try_bind(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
        s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    try:
        s.bind(("127.0.0.1", port))
        s.listen(16)
    except OSError:
        s.close()
        return None
    s.set_inheritable(False)
    return s


def is_held(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.3):
            return True
    except OSError:
        return False


def holder_text(pool, index):
    try:
        info = json.loads((gate_home() / "gate" / f"{pool}-{index}.json").read_text(encoding="utf-8"))
        return f"{info.get('project')} {info.get('command')} (pid {info.get('pid')}) since {info.get('since')}"
    except (OSError, ValueError):
        return "an unknown holder"


class Slot:
    """A held slot: the listening socket, plus a thread that accepts and drops probe connections."""

    def __init__(self, sock, pool, index, port, workers):
        self.sock, self.pool, self.index, self.port, self.workers = sock, pool, index, port, workers
        threading.Thread(target=self._accept, daemon=True).start()

    def _accept(self):
        while True:
            try:
                conn, _ = self.sock.accept()
                conn.close()
            except OSError:
                return

    def release(self):
        try:
            self.sock.close()
        except OSError:
            pass


def acquire(settings, pool, description):
    ports = slot_ports(settings, pool)
    deadline = time.monotonic() + float(settings["wait_minutes"]) * 60
    next_report = time.monotonic() + float(settings["report_seconds"])
    while True:
        for index, port in enumerate(ports):
            sock = try_bind(port)
            if sock is not None:
                info_dir = gate_home() / "gate"
                info_dir.mkdir(parents=True, exist_ok=True)
                (info_dir / f"{pool}-{index}.json").write_text(json.dumps(dict(description, since=now_iso())),
                                                                 encoding="utf-8")
                return Slot(sock, pool, index, port, int(settings[pool]["workers"]))
        now = time.monotonic()
        if now >= deadline:
            raise Stop(EXIT_GATE_TIMEOUT, f"test: gave up after {settings['wait_minutes']} minutes waiting for the "
                                          f"{pool} slot: held by " + "; ".join(holder_text(pool, i)
                                                                             for i in range(len(ports))))
        if now >= next_report:
            next_report = now + float(settings["report_seconds"])
            say(f"waiting for the {pool} slot: held by " + "; ".join(holder_text(pool, i) for i in range(len(ports))))
        time.sleep(0.5)


def other_slot_held(settings, own_port):
    return any(is_held(p) for pool in ("heavy", "light") for p in slot_ports(settings, pool) if p != own_port)


# ---------------------------------------------------------------------------------------------- running units

class Run:
    def __init__(self, unit, argv, root, env, scratch):
        self.unit, self.name = unit, unit["name"]
        self.out_path = Path(scratch) / f"{self.name}.out"
        self.started = time.monotonic()
        self.ended = None
        with open(self.out_path, "wb") as out:
            try:
                self.proc = subprocess.Popen(argv, cwd=str(root), env=env, stdin=subprocess.DEVNULL, stdout=out,
                                             stderr=subprocess.STDOUT, start_new_session=sys.platform != "win32")
                self.start_error = None
            except OSError as e:
                self.proc, self.start_error = None, f"could not start {argv[0]}: {e}"
                self.ended = self.started

    def poll(self):
        if self.ended is None and self.proc.poll() is not None:
            self.ended = time.monotonic()
        return self.ended is not None

    @property
    def code(self):
        if self.start_error:
            return 127
        c = self.proc.returncode
        return c if 0 <= c <= 255 else 1

    @property
    def seconds(self):
        return (self.ended or time.monotonic()) - self.started

    def output(self):
        text = self.out_path.read_bytes().decode("utf-8", "replace") if self.out_path.exists() else ""
        return (self.start_error + "\n" + text) if self.start_error else text

    def stop(self):
        if self.proc is None or self.proc.poll() is not None:
            return
        if sys.platform == "win32":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(self.proc.pid)], capture_output=True)
        else:
            try:
                os.killpg(self.proc.pid, signal.SIGKILL)
            except OSError:
                pass
        self.proc.kill()
        self.proc.wait()


def run_units(units, build_argv, root, env, workers, watch=None):
    """Run units with at most `workers` at once. `watch` is called about once a second while they run."""
    scratch = tempfile.mkdtemp(prefix="shipyard-test-")
    pending, running, done = list(units), [], []
    last_watch = 0.0
    try:
        while pending or running:
            while pending and len(running) < workers:
                unit = pending.pop(0)
                running.append(Run(unit, build_argv(unit), root, env, scratch))
            for r in [r for r in running if r.poll()]:
                running.remove(r)
                done.append(r)
            if watch and time.monotonic() - last_watch >= 1.0:
                last_watch = time.monotonic()
                watch()
            time.sleep(0.05)
    finally:
        for r in running:
            r.stop()
    order = {u["name"]: i for i, u in enumerate(units)}
    return sorted(done, key=lambda r: order[r.name]), scratch


# ------------------------------------------------------------------------------------------- reading output

RULE_EQ, RULE_DASH = "=" * 70, "-" * 70


def failures_text(runner, output):
    """The failing tests with their tracebacks, as the runner printed them; None if they cannot be read."""
    lines = output.splitlines()
    if runner == "unittest":
        start = next((i for i, l in enumerate(lines) if l.strip() == RULE_EQ), None)
        end = next((i for i in range(len(lines) - 1, -1, -1)
                    if lines[i].strip() == RULE_DASH and i + 1 < len(lines) and lines[i + 1].startswith("Ran ")), None)
        if start is not None and end is not None and end > start:
            return "\n".join(lines[start:end]).rstrip()
    elif runner == "pytest":
        start = next((i for i, l in enumerate(lines) if re.match(r"^=+ (FAILURES|ERRORS) =+$", l)), None)
        if start is not None:
            end = next((i for i in range(start + 1, len(lines))
                        if re.match(r"^=+ (short test summary info|.*\bin [\d.]+s.*) =+$", lines[i])), len(lines))
            return "\n".join(lines[start:end]).rstrip()
    elif runner == "vitest":
        start = next((i for i, l in enumerate(lines) if "Failed Tests" in l), None)
        if start is not None:
            end = next((i for i in range(start + 1, len(lines)) if lines[i].strip().startswith("Test Files")),
                       len(lines))
            return "\n".join(lines[start:end]).rstrip()
    return None


def test_count(runner, output):
    if runner == "unittest":
        found = re.findall(r"^Ran (\d+) tests? in", output, re.M)
        return int(found[-1]) if found else None
    if runner == "pytest":
        lines = re.findall(r"^=+ (.*\bin [\d.]+s.*) =+$", output, re.M)
        if lines:
            return sum(int(n) for n, kind in re.findall(r"(\d+) (passed|failed|error|errors|skipped|xfailed|xpassed)",
                                                        lines[-1]) if kind not in ("skipped",)) or None
    if runner == "vitest":
        m = re.findall(r"^\s*Tests\s+.*\((\d+)\)", output, re.M)
        return int(m[-1]) if m else None
    return None


# ----------------------------------------------------------------------------------------------- the command

def write_log(common, label, runs):
    folder = common / "shipyard-tests"
    folder.mkdir(exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    path = folder / f"{stamp}-{label}.log"
    n = 1
    while path.exists():
        n += 1
        path = folder / f"{stamp}-{label}-{n}.log"
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for r in runs:
            f.write(f"{'#' * 20} {r.name}: exit {r.code}, {r.seconds:.1f}s {'#' * 20}\n{r.output()}\n")
    logs = sorted(folder.glob("*.log"), key=lambda p: p.stat().st_mtime)
    for old in logs[:-LOGS_KEPT]:
        try:
            old.unlink()
        except OSError:
            pass
    return path


def select(contract, command, root):
    units = contract["units"]
    if command == "all":
        return list(units), None
    if command != "changed":
        hit = [u for u in units if u["name"] == command]
        if not hit:
            raise Stop(EXIT_USAGE, f"test: unknown command or unit {command!r}. Commands: changed, all, or one of: "
                                   + ", ".join(u["name"] for u in units))
        return hit, None
    paths, reason = changed_paths(root, contract.get("base", "main"))
    if paths is None:
        return list(units), f"running every unit: {reason}"
    picked, notes = set(), []
    for path in paths:
        if matches(contract.get("all_on_change", []), path):
            return list(units), f"running every unit: {path} changed"
        if matches(contract.get("ignore", []), path):
            continue
        covering = [u["name"] for u in units if matches(u["covers"], path)]
        if not covering:
            notes.append(f"unmapped: {path}")
            picked.update(u["name"] for u in units)
        picked.update(covering)
    for note in notes:
        say(note)
    return [u for u in units if u["name"] in picked], None


def record(contract_path, name, seconds):
    data = json.loads(contract_path.read_text(encoding="utf-8"))
    for unit in data["units"]:
        if unit.get("name") == name:
            unit["seconds"] = round(seconds, 1)
            unit["measured"] = now_iso()
    scratch = contract_path.with_suffix(".json.part")
    scratch.write_bytes((json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    os.replace(scratch, contract_path)


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if len(argv) != 1 or argv[0] in ("-h", "--help"):
        say(__doc__.strip())
        return 0 if argv[:1] in (["-h"], ["--help"]) else EXIT_USAGE
    command = argv[0]
    root, main_root, common = checkouts(Path.cwd())
    contract_path, contract = load_contract(root)
    units, note = select(contract, command, root)
    if note:
        say(note)
    if not units:
        say("changed: no unit covers the changed files")
        return 0

    by_name = command not in ("changed", "all")
    predicted = sum(float(u.get("seconds") or UNMEASURED_SECONDS) for u in units)
    pool = "light" if predicted <= POOL_THRESHOLD else "heavy"
    settings = gate_settings()
    slot = acquire(settings, pool, {"pid": os.getpid(), "project": main_root.name, "command": command,
                                    "checkout": str(root)})
    try:
        places = Placeholders(root, main_root, contract, slot.workers)
        env = dict(os.environ)
        for key, value in contract.get("env", {}).items():
            if key not in os.environ:
                env[key] = places.expand(str(value))
        argvs = {u["name"]: [places.expand(a) for a in u["command"]] for u in units}   # resolve before starting
        names = ", ".join(u["name"] for u in units) if len(units) <= 8 else f"{len(units)} units"
        say(f"test {command}: {len(units)} of {len(contract['units'])} units ({names}); {pool} slot {slot.index}, "
            f"{slot.workers} worker{'s' if slot.workers != 1 else ''}, predicted {predicted:.0f}s")
        disturbed = [by_name and other_slot_held(settings, slot.port)]

        def watch():
            if by_name and not disturbed[0]:
                disturbed[0] = other_slot_held(settings, slot.port)

        start = time.monotonic()
        runs, scratch = run_units(units, lambda u: argvs[u["name"]], root, env, min(slot.workers, len(units)),
                                  watch if by_name else None)
        if by_name and not disturbed[0]:
            disturbed[0] = other_slot_held(settings, slot.port)
        wall = time.monotonic() - start
    except KeyboardInterrupt:
        say("\ninterrupted: running units were stopped")
        return EXIT_INTERRUPTED
    finally:
        slot.release()

    log = write_log(common, command, runs)
    failed = [r for r in runs if r.code != 0]
    for r in failed:
        runner = r.unit.get("runner", contract.get("runner", "other"))
        say(f"\n{'-' * 20} {r.name} failed (exit {r.code}, {r.seconds:.1f}s) {'-' * 20}")
        text = failures_text(runner, r.output())
        say(text if text else "\n".join(r.output().splitlines()[-TAIL_LINES:]) or "(the unit printed nothing)")

    code = failed[0].code if failed else 0
    budget = float(contract.get("budget_seconds", 180))
    if by_name:
        r = runs[0]
        if r.code != 0:
            say(f"\n{r.name}: {r.seconds:.1f}s (not recorded: the unit failed)")
        elif disturbed[0]:
            say(f"\n{r.name}: {r.seconds:.1f}s (not recorded: another test-gate slot was held during the run)")
        else:
            record(contract_path, r.name, r.seconds)
            say(f"\n{r.name}: {r.seconds:.1f}s alone, recorded in {CONTRACT.as_posix()}")
            if r.seconds > budget:
                say(f"over budget: {r.name} took {r.seconds:.1f} s alone (budget {budget:g} s)")
                code = code or EXIT_OVER_BUDGET

    counts = [test_count(r.unit.get("runner", contract.get("runner", "other")), r.output()) for r in runs]
    tests = f", {sum(counts)} tests" if counts and all(c is not None for c in counts) else ""
    word = "FAILED" if failed else "passed"
    say(f"\n{word}: {len(runs) - len(failed)} of {len(runs)} units passed{tests}, {wall:.1f}s; log: {log}")
    shutil.rmtree(scratch, ignore_errors=True)
    return code


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Stop as e:
        print(str(e), file=sys.stderr, flush=True)
        sys.exit(e.code)
    except KeyboardInterrupt:
        sys.exit(EXIT_INTERRUPTED)
