"""Offline evidence verification, no paid calls and no historical baseline logs required."""
import json
import subprocess
import sys
from pathlib import Path

from research.analysis import rq1_isolation  # noqa: F401
from research.thesis_agent.protocol import runtime_signature

ROOT = Path(__file__).resolve().parents[2]
CHECKS = {
    "challenge_retention": "offline_readiness/RETENTION.json",
    "audit_h3_evidence": "offline_readiness/H3_EVIDENCE.json",
    "compare_retention_rules": "offline_readiness/EXTERNAL_SCREEN.json",
    "preflight_h1": "offline_readiness/H1_AND_COVERAGE.json",
    "preflight_h2a": "phase3_thesis_agent/H2A_PREFLIGHT.json",
    "recheck_h2a": "phase3_thesis_agent/H2A_BOUNDARY_RECHECK.json",
    "audit_stage_c_protocol": "phase3_thesis_agent/STAGE_C_PROTOCOL_AUDIT.json",
}


def main():
    if not __debug__:
        raise ValueError("Run with assertions enabled")
    print("Runtime:", runtime_signature()["java"], flush=True)
    for module, name in CHECKS.items():
        expected = json.loads((ROOT/"research/results"/name).read_text(encoding="utf-8"))
        raw = subprocess.check_output([sys.executable, "-m", "research.analysis."+module], cwd=ROOT)
        if expected != json.loads(raw):
            raise ValueError(f"Evidence changed in {module}; investigate before updating reports")
        print("PASS", module, flush=True)


if __name__ == "__main__":
    main()
