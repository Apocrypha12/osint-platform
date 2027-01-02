#!/usr/bin/env python3
"""CLI smoke tests. Offline. Must end 0 failed."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

os.environ["PII_DB"] = str(Path(tempfile.mkdtemp()) / "c.db")
P = F = 0


def ok(n, c):
    global P, F
    if c:
        P += 1
    else:
        F += 1
        print("FAIL", n)


def run(*args, stdin=None):
    return subprocess.run(
        [sys.executable, "-m", "piilocal.cli"] + list(args),
        capture_output=True,
        text=True,
        input=stdin,
        env={**os.environ}
    )


# Basic CLI behavior
ok("help_exits_0", run("--help").returncode == 0)

# Phone command
r = run("phone", "773-555-0117")
ok("phone_exits_0", r.returncode == 0)
ok("phone_valid", '"valid": true' in r.stdout)
ok("phone_npa", '"773"' in r.stdout)

# DEA command
r = run("dea", "BB1234563")
ok("dea_exits_0", r.returncode == 0)
ok("dea_valid", '"valid": true' in r.stdout)
ok("dea_type", '"hospital' in r.stdout)

# Alias command
r = run("alias", "John Smith")
ok("alias_exits_0", r.returncode == 0)
ok("alias_returns_list", isinstance(json.loads(r.stdout), list))

# Budget report
r = run("budget")
ok("budget_exits_0", r.returncode == 0)
ok("budget_returns_json", isinstance(json.loads(r.stdout), list))
ok("budget_has_sources", len(json.loads(r.stdout)) > 0)

# Missing required arg should fail
ok("missing_arg_fails", run("phone").returncode != 0)

print(f"\n{P} passed, {F} failed")
sys.exit(1 if F else 0)
