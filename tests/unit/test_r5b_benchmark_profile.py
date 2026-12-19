"""Benchmark reports record the machine profile they were measured on.

Two reports measured on two different machines with the same pandas / numpy
stack must get different profile ``id`` values, and equal profiles must get
equal ids. Oracle: synthetic ``environment`` blocks shaped like the ones
``scripts/benchmark_suite.py`` writes (generic machine names, no real hosts).
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[2]

_DEPENDENCIES = {
    "matplotlib": "3.11.2",
    "numpy": "2.5.2",
    "openpyxl": "3.1.5",
    "pandas": "3.0.5",
    "pyarrow": "not installed",
    "scikit-learn": "1.9.0",
    "scipy": "1.18.0",
}

#: A 16-core desktop-class Windows machine.
_MACHINE_A = {
    "cpu_count": 16,
    "cpu_model": "Example CPU A (16 threads)",
    "declared_source_sha": None,
    "dependency_versions": dict(_DEPENDENCIES),
    "git_dirty": True,
    "git_sha": "1" * 40,
    "library_version": "0.1.0a1",
    "machine": "AMD64",
    "os_name": "Windows",
    "os_release": "11",
    "platform": "Windows-11-10.0.26200-SP0",
    "python_implementation": "CPython",
    "python_version": "3.12.16",
    "ram_available_bytes": 4562923520,
    "ram_total_bytes": 16857817088,
}

#: A 4-core Linux laptop-class machine.
_MACHINE_B = {
    "cpu_count": 4,
    "cpu_model": "Example CPU B @ 2.50GHz",
    "declared_source_sha": "2" * 40 + "+worktree",
    "dependency_versions": dict(_DEPENDENCIES),
    "git_dirty": True,
    "git_sha": "3" * 40,
    "library_version": "0.1.0a1",
    "machine": "x86_64",
    "os_name": "Linux",
    "os_release": "6.8.0-generic",
    "platform": "Linux-6.8.0-generic-x86_64-with-glibc2.39",
    "python_implementation": "CPython",
    "python_version": "3.12.14",
    "ram_available_bytes": 2907754496,
    "ram_total_bytes": 7686737920,
}

#: Machine A again, another run: different commit, free memory and dirtiness.
_MACHINE_A_OTHER_RUN = {
    **_MACHINE_A,
    "declared_source_sha": "4" * 40,
    "git_dirty": False,
    "git_sha": "4" * 40,
    "ram_available_bytes": 2696110080,
}

#: An older report format: no cpu_model, RAM under another key.
_OLD_FORMAT = {
    "cpu_count": 16,
    "dependency_versions": {
        "numpy": "2.5.2",
        "pandas": "3.0.5",
        "scipy": "1.18.0",
        "sklearn": "1.9.0",
    },
    "git_sha": "5" * 40,
    "machine": "AMD64",
    "platform": "Windows-11-10.0.26200-SP0",
    "processor": "Example processor family",
    "python_version": "3.12.16",
    "ram_bytes": None,
}


@pytest.fixture(scope="module")
def suite() -> ModuleType:
    spec = importlib.util.spec_from_file_location("r5b_benchmark_suite", ROOT / "scripts" / "benchmark_suite.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_profiles_of_two_machines(suite: ModuleType) -> None:
    a = suite.machine_profile(json.loads(json.dumps(_MACHINE_A)))
    b = suite.machine_profile(json.loads(json.dumps(_MACHINE_B)))
    assert a["id"] != b["id"]  # different machines
    for profile in (a, b):
        fields = profile["fields"]
        assert (fields["pandas_version"], fields["numpy_version"]) == ("3.0.5", "2.5.2")
    assert a["fields"]["cpu_model"] == "Example CPU A (16 threads)"
    assert b["fields"]["cpu_model"] == "Example CPU B @ 2.50GHz"
    assert b["fields"]["cpu_count"] == 4
    # Same machine and stack -> same id, whatever the run.
    same = suite.machine_profile(json.loads(json.dumps(_MACHINE_A_OTHER_RUN)))
    assert same["id"] == a["id"]


def test_old_reports_keep_unknown_fields_unknown(suite: ModuleType) -> None:
    profile = suite.machine_profile(dict(_OLD_FORMAT), "baseline")
    assert profile["fields"]["cpu_model"] is None
    assert profile["fields"]["ram_total_bytes"] is None
    line = suite.describe_profile(profile)
    assert "(baseline)" in line and "CPU unknown x16" in line and "RAM unknown" in line
    assert "pandas 3.0.5, numpy 2.5.2" in line


def test_a_run_records_profile_and_load(suite: ModuleType, tmp_path: Path) -> None:
    out = tmp_path / "report.json"
    code = suite.main([
        "--case", "multi_value_frequencies", "--sizes", "1000", "--repeats", "1",
        "--no-trace", "--quiet", "--machine-profile", "ci-test", "--out", str(out),
    ])
    assert code == 0
    report = json.loads(out.read_text(encoding="utf-8"))
    profile = report["run_parameters"]["machine_profile"]
    assert profile == suite.machine_profile(report["environment"], "ci-test")
    import numpy
    import pandas

    assert profile["fields"]["pandas_version"] == pandas.__version__
    assert profile["fields"]["numpy_version"] == numpy.__version__
    for key in ("load_average_at_start", "load_average_at_end"):
        value = report["run_parameters"][key]
        assert value is None or (len(value) == 3 and all(v >= 0 for v in value))
