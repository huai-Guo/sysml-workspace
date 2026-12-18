"""Make separate first-repair packets and validate their pairing without any answers."""

import argparse
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from research.analysis.depth_proxy import READERS, study_schedule
from research.analysis.stage4_ablation import _messages_sha256


def export(bundle, output):
    wrapper = (Path(__file__).resolve().parents[1] / "docs/EXECUTOR_ONLY.txt").read_text(
        encoding="utf-8"
    )
    output.mkdir(parents=True, exist_ok=False)
    for i, reader in enumerate(READERS):
        label = "XY"[i]
        with ZipFile(output / f"{label}.zip", "x", ZIP_DEFLATED) as z:
            for batch in (1, 2):
                folder = bundle / f"batch{batch}"
                records = json.loads((folder / "trace.json").read_text(encoding="utf-8"))
                for number, row, swap in study_schedule(batch == 2):
                    f = (
                        bundle / "panel" / reader / (number + ".txt")
                        if batch == 1
                        else folder / reader / (number + "-01.txt")
                    )
                    text = f.read_text(encoding="utf-8")
                    system, separator, user = text.removeprefix("[system]\n").partition(
                        "\n\n[user]\n"
                    )
                    messages = [
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ]
                    (record,) = [
                        r for r in records if r["reader"] == reader and r["sample"] == row["sample"]
                    ]
                    if not separator or _messages_sha256(messages) != record["events"][0]["prompt"]:
                        raise ValueError("Prompt mismatch")
                    z.writestr(f"{label}-{number}.txt", wrapper + "\n" + text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    export(args.bundle, args.output)
