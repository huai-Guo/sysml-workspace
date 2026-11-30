"""Check handoff symbol-map assertions against the pinned local Pilot distribution."""

import asyncio
from dataclasses import asdict

from causal_triage import LIBRARIES, PilotSubprocessValidator
from rq1_common import OUT, ROOT, dump_json


async def main():
    validator = PilotSubprocessValidator(
        tooling_dir=ROOT / "backend/tooling/sysml-validator", use_daemon=True
    )
    rows = []
    try:
        for library, symbols in LIBRARIES.items():
            for symbol in symbols:
                source = f"package SymbolMapAudit {{ alias candidate for {library}::{symbol}; }}"
                result = await validator.validate(source)
                assert result.validator_version == "0.63.1"
                rows.append(
                    {
                        "library": library,
                        "symbol": symbol,
                        "resolves": result.valid,
                        "diagnostics": [asdict(d) for d in result.diagnostics],
                    }
                )
    finally:
        await validator.aclose()
    dump_json(
        OUT / "LIBRARY_SYMBOL_MAP_AUDIT.json",
        {
            "pilot_version": "0.63.1",
            "checks": rows,
            "unresolved_handoff_entries": [
                f"{r['library']}::{r['symbol']}" for r in rows if not r["resolves"]
            ],
            "caution": "The handoff map is not itself proof that a symbol exists in the pinned standard library.",
        },
    )
    print(
        "Unresolved handoff entries:",
        [f"{r['library']}::{r['symbol']}" for r in rows if not r["resolves"]],
    )


if __name__ == "__main__":
    asyncio.run(main())
