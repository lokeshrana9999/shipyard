#!/usr/bin/env python3
"""The plan's literal checks for steps 3 and 4, printed in full as evidence (takes about 7 minutes).

    python tests/test-setup/evidence.py

Step 3: on a fixture with two units, one passing and one failing, `changed` after touching the failing unit's
code runs only that unit, prints one summary line, one traceback and the log path, and exits 1.
Step 4: a unit that sleeps 181 s, run by name with no other slot held, exits 76 naming the unit; the same run
with another slot held exits 0 and records nothing.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run import BASE_PORT, FAILING, PASSING, TIMED, Fixture  # noqa: E402


def show(title, code, out):
    print(f"\n### {title}\nexit code: {code}\n{out.rstrip()}\n", flush=True)


f = Fixture([("alpha", PASSING, {}), ("beta", FAILING, {})])
try:
    (f.root / "src" / "beta.py").write_text("def value():\n    return 1  # touched\n")
    show("step 3: touch src/beta.py, then `python tools/test.py changed`", *f.run("changed"))
finally:
    f.cleanup()

f = Fixture([("sleeper", TIMED, {})])
try:
    show("step 4a: `python tools/test.py sleeper`, sleeps 181 s, no other slot held",
         *f.run("sleeper", timeout=400, SLEEP_sleeper="181"))
    print("contract after 4a:", f.contract()["units"][0], flush=True)
    data = f.contract()
    data["units"][0].pop("seconds"), data["units"][0].pop("measured")
    f.write_contract(data)
    holder = f.hold(BASE_PORT + 11, seconds=400)
    try:
        show("step 4b: same run while another process holds light slot 1",
             *f.run("sleeper", timeout=400, SLEEP_sleeper="181"))
    finally:
        holder.kill()
        holder.wait()
    print("contract after 4b:", f.contract()["units"][0], flush=True)
finally:
    f.cleanup()
