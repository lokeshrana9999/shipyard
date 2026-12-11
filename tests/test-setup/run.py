#!/usr/bin/env python3
"""Fixture tests for plugins/shipyard-delivery/skills/test-setup/references/test.py (design: test-design.md here).

Each test builds a throwaway git repo in a temp folder, copies the reference in as tools/test.py, runs it as a
subprocess and checks exit code, output and files. The gate is kept off the real machine gate with SHIPYARD_HOME
and a base_port of its own.

    python tests/test-setup/run.py            the suite (about 1 minute)
    python tests/test-setup/run.py -k budget  one group
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REFERENCE = HERE.parents[1] / "plugins" / "shipyard-delivery" / "skills" / "test-setup" / "references" / "test.py"
BASE_PORT = 47900 + (os.getpid() % 40) * 20
PY = sys.executable.replace("\\", "/")

PASSING = """
import unittest
from src import {name}
class T(unittest.TestCase):
    def test_{name}(self):
        self.assertEqual({name}.value(), 1)
"""
FAILING = """
import unittest
from src import {name}
class T(unittest.TestCase):
    def test_{name}(self):
        self.assertEqual({name}.value(), 2, "{name} is wrong")
"""
TIMED = """
import os, time, unittest
class T(unittest.TestCase):
    def test_{name}(self):
        start = time.time()
        time.sleep(float(os.environ.get("SLEEP_{name}", "{sleep}")))
        with open(os.environ["MARKS"], "a") as f:
            f.write("{name} %f %f\\n" % (start, time.time()))
"""
ENV_PRINT = """
import os, unittest
class T(unittest.TestCase):
    def test_env(self):
        print("FIXTURE_DIR=" + os.environ.get("FIXTURE_DIR", "unset"))
        print("CALLER_VAR=" + os.environ.get("CALLER_VAR", "unset"))
"""

HOLDER = """
import json, os, socket, sys, threading, time
port, info, seconds = int(sys.argv[1]), sys.argv[2], float(sys.argv[3])
s = socket.socket()
if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
    s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
s.bind(("127.0.0.1", port)); s.listen(16)
def accept():
    while True:
        c, _ = s.accept(); c.close()
threading.Thread(target=accept, daemon=True).start()
os.makedirs(os.path.dirname(info), exist_ok=True)
json.dump({"pid": os.getpid(), "project": "holder-project", "command": "all", "checkout": "x",
           "since": "2026-12-11T00:00:00"}, open(info, "w"))
print("holding", flush=True)
time.sleep(seconds)
"""


def git(cwd, *args):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


class Fixture:
    """A git repo on `main` with units, a contract and tools/test.py, then a branch `work`."""

    def __init__(self, units, gate=None, **contract):
        self.tmp = Path(tempfile.mkdtemp(prefix="test-setup-"))
        self.root = self.tmp / "repo"
        self.home = self.tmp / "home"
        self.marks = self.tmp / "marks.txt"
        (self.home).mkdir(parents=True)
        settings = {"base_port": BASE_PORT, "report_seconds": 1}
        settings.update(gate or {})
        (self.home / "gate.json").write_text(json.dumps(settings))
        for d in ("src", "tests", "tools", ".claude/shipyard"):
            (self.root / d).mkdir(parents=True, exist_ok=True)
        (self.root / "src" / "__init__.py").write_text("")
        (self.root / "tests" / "__init__.py").write_text("")
        (self.root / ".gitignore").write_text(".venv/\n")
        (self.root / "README.md").write_text("fixture\n")
        (self.root / "pyproject.toml").write_text("[project]\nname='fixture'\n")
        shutil.copy(REFERENCE, self.root / "tools" / "test.py")
        entries = []
        for name, body, extra in units:
            (self.root / "src" / f"{name}.py").write_text("def value():\n    return 1\n")
            (self.root / "tests" / f"test_{name}.py").write_text(textwrap.dedent(body).format(name=name, sleep=1))
            entry = {"name": name, "covers": [f"src/{name}*.py", f"tests/test_{name}.py"],
                     "command": ["{python}", "-m", "unittest", f"tests.test_{name}"]}
            entry.update(extra)
            entries.append(entry)
        data = {"version": 1, "base": "main", "runner": "unittest", "python": [PY],
                "all_on_change": ["pyproject.toml"], "ignore": ["*.md"], "units": entries}
        data.update(contract)
        self.write_contract(data)
        git(self.root, "init", "-q", "-b", "main")
        git(self.root, "-c", "user.email=f@x", "-c", "user.name=f", "add", "-A")
        git(self.root, "-c", "user.email=f@x", "-c", "user.name=f", "commit", "-q", "-m", "fixture")
        git(self.root, "checkout", "-q", "-b", "work")

    def write_contract(self, data):
        (self.root / ".claude" / "shipyard" / "tests.json").write_text(json.dumps(data, indent=2))

    def contract(self):
        return json.loads((self.root / ".claude" / "shipyard" / "tests.json").read_text())

    def env(self, **extra):
        env = dict(os.environ, SHIPYARD_HOME=str(self.home), MARKS=str(self.marks))
        env.pop("CALLER_VAR", None)
        env.update(extra)
        return env

    def start(self, *args, cwd=None, **env):
        return subprocess.Popen([sys.executable, str(self.root / "tools" / "test.py"), *args], cwd=cwd or self.root,
                                env=self.env(**env), stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

    def run(self, *args, cwd=None, timeout=120, **env):
        p = self.start(*args, cwd=cwd, **env)
        out, _ = p.communicate(timeout=timeout)
        return p.returncode, out.decode("utf-8", "replace")

    def hold(self, port, seconds=30, info="light-1"):
        script = self.tmp / "holder.py"
        script.write_text(HOLDER)
        p = subprocess.Popen([sys.executable, str(script), str(port), str(self.home / "gate" / f"{info}.json"),
                              str(seconds)], stdout=subprocess.PIPE)
        assert p.stdout.readline().strip() == b"holding"
        p.stdout.close()
        return p

    def intervals(self):
        rows = [line.split() for line in self.marks.read_text().splitlines()]
        return [(r[0], float(r[1]), float(r[2])) for r in rows]

    def cleanup(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


def overlap(a, b):
    return a[1] < b[2] and b[1] < a[2]


def two_units(**contract):
    return Fixture([("alpha", PASSING, {}), ("beta", FAILING, {})], **contract)


class Changed(unittest.TestCase):
    def setUp(self):
        self.f = two_units()

    def tearDown(self):
        self.f.cleanup()

    def edit(self, rel, text="def value():\n    return 1  # edited\n"):
        (self.f.root / rel).write_text(text)

    def test_1_1_failing_unit_only(self):
        self.edit("src/beta.py")
        code, out = self.f.run("changed")
        self.assertEqual(code, 1, out)
        self.assertEqual(sum(1 for l in out.splitlines() if l.startswith("FAILED")), 1, out)
        self.assertEqual(out.count("FAIL: test_beta"), 1, out)
        self.assertEqual(out.count("Traceback"), 1, out)
        self.assertIn("1 of 2 units (beta)", out)
        self.assertNotIn("alpha", out.replace("(beta)", ""))
        log = Path(out.rsplit("log: ", 1)[1].strip())
        self.assertTrue(log.is_file(), out)
        text = log.read_text(encoding="utf-8")
        self.assertIn("beta is wrong", text)
        self.assertNotIn("test_alpha", text)

    def test_1_2_passing_unit(self):
        self.edit("src/alpha.py")
        code, out = self.f.run("changed")
        self.assertEqual(code, 0, out)
        self.assertIn("\npassed: 1 of 1 units passed, 1 tests", out)
        self.assertNotIn("Traceback", out)
        self.assertIn("(alpha)", out)

    def test_1_3_nothing_changed(self):
        code, out = self.f.run("changed")
        self.assertEqual(code, 0, out)
        self.assertIn("changed: no unit covers the changed files", out)

    def test_1_4_untracked_covered(self):
        self.edit("src/alpha_helper.py", "X = 1\n")
        code, out = self.f.run("changed")
        self.assertEqual(code, 0, out)
        self.assertIn("1 of 2 units (alpha)", out)

    def test_1_5_unmapped(self):
        self.edit("src/gamma.py", "X = 1\n")
        code, out = self.f.run("changed")
        self.assertEqual(code, 1, out)
        self.assertIn("unmapped: src/gamma.py", out)
        self.assertIn("2 of 2 units", out)

    def test_1_6_ignore_and_all_on_change(self):
        self.edit("README.md", "changed\n")
        code, out = self.f.run("changed")
        self.assertEqual(code, 0, out)
        self.assertIn("no unit covers", out)
        self.edit("pyproject.toml", "[project]\nname='x'\n")
        code, out = self.f.run("changed")
        self.assertEqual(code, 1, out)
        self.assertIn("pyproject.toml changed", out)
        self.assertIn("2 of 2 units", out)

    def test_1_7_committed_on_branch(self):
        self.edit("src/beta.py")
        git(self.f.root, "-c", "user.email=f@x", "-c", "user.name=f", "commit", "-qam", "edit beta")
        code, out = self.f.run("changed")
        self.assertEqual(code, 1, out)
        self.assertIn("1 of 2 units (beta)", out)


class AllAndByName(unittest.TestCase):
    def setUp(self):
        self.f = two_units()

    def tearDown(self):
        self.f.cleanup()

    def test_2_1_all(self):
        code, out = self.f.run("all")
        self.assertEqual(code, 1, out)
        self.assertIn("2 of 2 units", out)
        self.assertIn("FAILED: 1 of 2 units passed, 2 tests", out)
        self.assertEqual(out.count("Traceback"), 1)

    def test_2_2_by_name(self):
        code, out = self.f.run("alpha")
        self.assertEqual(code, 0, out)
        self.assertIn("1 of 2 units (alpha)", out)

    def test_2_3_unknown(self):
        code, out = self.f.run("nosuch")
        self.assertEqual(code, 64, out)
        self.assertIn("alpha, beta", out)


class Contract(unittest.TestCase):
    def setUp(self):
        self.f = Fixture([("alpha", PASSING, {}), ("envy", ENV_PRINT, {})],
                         env={"FIXTURE_DIR": "{main}/data", "CALLER_VAR": "from-contract"})

    def tearDown(self):
        self.f.cleanup()

    def test_3_1_no_contract(self):
        (self.f.root / ".claude" / "shipyard" / "tests.json").unlink()
        code, out = self.f.run("all")
        self.assertEqual(code, 78, out)
        self.assertIn("tests.json", out)

    def test_3_1b_duplicate_name(self):
        data = self.f.contract()
        data["units"][1]["name"] = "alpha"
        self.f.write_contract(data)
        code, out = self.f.run("all")
        self.assertEqual(code, 78, out)
        self.assertIn("appears twice", out)

    def test_3_2_no_interpreter(self):
        data = self.f.contract()
        data["python"] = ["nope/python.exe"]
        self.f.write_contract(data)
        code, out = self.f.run("alpha")
        self.assertEqual(code, 78, out)
        self.assertEqual(out.count("nope"), 2, out)

    def test_3_3_worktree_uses_main_venv(self):
        subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(self.f.root / ".venv")], check=True)
        data = self.f.contract()
        data["python"] = [".venv/Scripts/python.exe", ".venv/bin/python"]
        self.f.write_contract(data)
        git(self.f.root, "-c", "user.email=f@x", "-c", "user.name=f", "commit", "-qam", "venv paths")
        wt = self.f.tmp / "wt"
        git(self.f.root, "worktree", "add", "-q", str(wt), "-b", "wt-branch")
        self.assertFalse((wt / ".venv").exists())
        code, out = self.f.run("envy", cwd=wt)
        self.assertEqual(code, 0, out)
        log = Path(out.rsplit("log: ", 1)[1].strip())
        self.assertIn("FIXTURE_DIR=" + str(self.f.root.resolve()) + "/data", log.read_text())
        self.assertTrue(str(log).startswith(str((self.f.root / ".git").resolve())), log)

    def test_3_4_caller_env_wins(self):
        code, out = self.f.run("envy", CALLER_VAR="from-caller")
        self.assertEqual(code, 0, out)
        log = Path(out.rsplit("log: ", 1)[1].strip()).read_text()
        self.assertIn("CALLER_VAR=from-caller", log)
        code, out = self.f.run("envy")
        log = Path(out.rsplit("log: ", 1)[1].strip()).read_text()
        self.assertIn("CALLER_VAR=from-contract", log)


class Budget(unittest.TestCase):
    def setUp(self):
        self.f = Fixture([("slow", TIMED, {}), ("beta", FAILING, {})], budget_seconds=2)

    def tearDown(self):
        self.f.cleanup()

    def test_4_1_over_budget_recorded(self):
        code, out = self.f.run("slow", SLEEP_slow="2.5")
        self.assertEqual(code, 76, out)
        self.assertIn("over budget: slow took", out)
        self.assertIn("(budget 2 s)", out)
        unit = self.f.contract()["units"][0]
        self.assertGreaterEqual(unit["seconds"], 2.5)
        self.assertLess(unit["seconds"], 10)
        self.assertRegex(unit["measured"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d$")

    def test_4_2_other_slot_held_not_recorded(self):
        before = (self.f.root / ".claude" / "shipyard" / "tests.json").read_bytes()
        holder = self.f.hold(BASE_PORT + 11)
        try:
            code, out = self.f.run("slow", SLEEP_slow="2.5")
        finally:
            holder.kill()
            holder.wait()
        self.assertEqual(code, 0, out)
        self.assertIn("not recorded: another test-gate slot was held", out)
        self.assertEqual((self.f.root / ".claude" / "shipyard" / "tests.json").read_bytes(), before)

    def test_4_2b_slot_taken_mid_run_not_recorded(self):
        before = (self.f.root / ".claude" / "shipyard" / "tests.json").read_bytes()
        p = self.f.start("slow", SLEEP_slow="3")
        time.sleep(1.5)
        holder = self.f.hold(BASE_PORT, seconds=1, info="heavy-0")
        out, _ = p.communicate(timeout=60)
        holder.wait()
        self.assertEqual(p.returncode, 0, out)
        self.assertIn(b"not recorded: another test-gate slot was held", out)
        self.assertEqual((self.f.root / ".claude" / "shipyard" / "tests.json").read_bytes(), before)

    def test_4_3_all_never_records(self):
        before = (self.f.root / ".claude" / "shipyard" / "tests.json").read_bytes()
        code, out = self.f.run("all", SLEEP_slow="2.5")
        self.assertEqual(code, 1, out)
        self.assertNotIn("over budget", out)
        self.assertEqual((self.f.root / ".claude" / "shipyard" / "tests.json").read_bytes(), before)

    def test_4_4_failing_unit_not_recorded(self):
        before = (self.f.root / ".claude" / "shipyard" / "tests.json").read_bytes()
        code, out = self.f.run("beta")
        self.assertEqual(code, 1, out)
        self.assertIn("not recorded: the unit failed", out)
        self.assertEqual((self.f.root / ".claude" / "shipyard" / "tests.json").read_bytes(), before)


class Gate(unittest.TestCase):
    def tearDown(self):
        self.f.cleanup()

    def test_5_1_two_heavy_runs_queue(self):
        self.f = Fixture([("slow", TIMED, {"seconds": 200})])
        a = self.f.start("all", SLEEP_slow="3")
        b = self.f.start("all", SLEEP_slow="3")
        outs = [p.communicate(timeout=60)[0].decode() for p in (a, b)]
        self.assertEqual([a.returncode, b.returncode], [0, 0], outs)
        first, second = sorted(self.f.intervals(), key=lambda r: r[1])
        self.assertGreaterEqual(second[1], first[2], (first, second))
        self.assertTrue(all("heavy slot 0" in o for o in outs), outs)

    def test_5_2_two_light_runs_overlap(self):
        self.f = Fixture([("s1", TIMED, {"seconds": 3}), ("s2", TIMED, {"seconds": 3})])
        a = self.f.start("s1", SLEEP_s1="3")
        b = self.f.start("s2", SLEEP_s2="3")
        outs = [p.communicate(timeout=60)[0].decode() for p in (a, b)]
        self.assertEqual([a.returncode, b.returncode], [0, 0], outs)
        x, y = self.f.intervals()
        self.assertTrue(overlap(x, y), (x, y))

    def test_5_3_and_5_5_waiting_prints_holder_and_kill_frees(self):
        self.f = Fixture([("slow", TIMED, {"seconds": 200})])
        holder = self.f.hold(BASE_PORT, seconds=60, info="heavy-0")
        p = self.f.start("all", SLEEP_slow="0")
        time.sleep(2.5)
        killed_at = time.time()
        holder.kill()
        holder.wait()
        out, _ = p.communicate(timeout=60)
        self.assertEqual(p.returncode, 0, out)
        self.assertIn(b"waiting for the heavy slot: held by holder-project all (pid", out)
        (name, start, end), = self.f.intervals()
        self.assertLess(start - killed_at, 2.0)

    def test_5_4_gives_up(self):
        self.f = Fixture([("slow", TIMED, {"seconds": 200})], gate={"wait_minutes": 0.05})
        holder = self.f.hold(BASE_PORT, seconds=60, info="heavy-0")
        try:
            t0 = time.time()
            code, out = self.f.run("all")
        finally:
            holder.kill()
            holder.wait()
        self.assertEqual(code, 75, out)
        self.assertLess(time.time() - t0, 10)
        self.assertFalse(self.f.marks.exists())

    def test_5_6_worker_count(self):
        units = [(f"w{i}", TIMED, {"seconds": 100}) for i in range(4)]
        self.f = Fixture(units, gate={"heavy": {"workers": 2}})
        code, out = self.f.run("all", **{f"SLEEP_w{i}": "1" for i in range(4)})
        self.assertEqual(code, 0, out)
        rows = self.f.intervals()
        most = max(sum(1 for r in rows if r[1] <= t[1] < r[2]) for t in rows)
        self.assertEqual(most, 2, rows)


if __name__ == "__main__":
    unittest.main(verbosity=2)
