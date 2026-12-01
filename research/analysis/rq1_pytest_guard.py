"""Opt-in pytest plugin: forbid blind-file reads and non-loopback sockets.

python -m pytest -p research.analysis.rq1_pytest_guard backend/tests research/tests -v
The four legacy data-integrity tests are skipped because all access blind inputs.
"""

import ipaddress
import os
import sys

import pytest


def audit(event, args):
    if event == "open" and isinstance(args[0], (str, bytes, os.PathLike)):
        path = os.fsdecode(args[0]).lower()
        if any(name in path for name in ("split2a_blind_sysmbench", "split2b_blind_revise", "split1_dev_val")):
            raise PermissionError("RQ1 isolation: blind input access forbidden")
    if event == "socket.connect":
        address = args[1]
        if isinstance(address, tuple):
            host = address[0]
            try:
                local = ipaddress.ip_address(host).is_loopback
            except ValueError:
                local = host == "localhost"
            if not local:
                raise PermissionError(
                    "RQ1 offline verification: external connection forbidden"
                )


def pytest_configure(config):
    sys.addaudithook(audit)


def pytest_collection_modifyitems(items):
    for item in items:
        if item.path.name == "test_dataset_integrity.py":
            item.add_marker(
                pytest.mark.skip(reason="RQ1 red line: legacy test reads Split 2")
            )
