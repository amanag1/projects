"""Minimal pytest CTRF reporter for the isolated verifier image.

The report intentionally uses the CTRF envelope consumed by Terminal-Bench's
validation pipeline and does not require a third-party pytest reporting plugin.
"""
from __future__ import annotations

import json
import time
from collections import Counter
from pathlib import Path

_STATUSES = ("passed", "failed", "skipped", "pending", "other")


def pytest_addoption(parser):
    parser.addoption(
        "--ctrf",
        action="store",
        default=None,
        help="write a Common Test Report Format JSON report to this path",
    )


def pytest_configure(config):
    config._ctrf_started = time.time()
    config._ctrf_reports = {}


def pytest_runtest_logreport(report):
    entry = pytest_configure_entry(report)
    entry["duration"] += max(0.0, float(report.duration))
    if report.failed:
        entry["phases"].append("failed")
    elif report.skipped:
        entry["phases"].append("skipped")
    elif report.passed:
        entry["phases"].append("passed")


def pytest_configure_entry(report):
    # pytest_configure stores this mapping on the active Config object. The
    # plugin manager exposes it through the report's session-independent hook
    # relay, so use the module-level registry populated by pytest_configure.
    key = report.nodeid
    if key not in _REPORTS:
        _REPORTS[key] = {
            "name": key,
            "duration": 0.0,
            "phases": [],
        }
    return _REPORTS[key]


_REPORTS = {}


def pytest_sessionfinish(session, exitstatus):
    destination = session.config.getoption("--ctrf")
    if not destination:
        return

    tests = []
    for entry in _REPORTS.values():
        phases = entry["phases"]
        if "failed" in phases:
            status = "failed"
        elif "skipped" in phases:
            status = "skipped"
        elif "passed" in phases:
            status = "passed"
        else:
            status = "other"
        tests.append(
            {
                "name": entry["name"],
                "status": status,
                "duration": entry["duration"],
            }
        )

    counts = Counter(test["status"] for test in tests)
    summary = {"tests": len(tests)}
    summary.update({status: counts[status] for status in _STATUSES})
    payload = {
        "results": {
            "tool": {"name": "pytest"},
            "summary": summary,
            "tests": tests,
        }
    }

    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)
