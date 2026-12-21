"""Verify local MIMIC-IV files against the release SHA256SUMS.txt."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MIMIC = Path(r"D:\DATA2\mimic-iv-3.1\mimic-iv-3.1")
OUTPUT = ROOT / "outputs" / "audit"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--mimic-root", type=Path, default=DEFAULT_MIMIC)
    args = parser.parse_args()
    OUTPUT.mkdir(parents=True, exist_ok=True)

    checksum_file = args.mimic_root / "SHA256SUMS.txt"
    rows = []
    for line in checksum_file.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        expected, rel = line.split(maxsplit=1)
        path = args.mimic_root / rel
        if not path.exists():
            rows.append(
                {
                    "relative_path": rel,
                    "status": "missing",
                    "expected_sha256": expected,
                    "observed_sha256": "",
                    "bytes": None,
                }
            )
            continue
        observed = sha256_file(path)
        rows.append(
            {
                "relative_path": rel,
                "status": "verified" if observed == expected else "mismatch",
                "expected_sha256": expected,
                "observed_sha256": observed,
                "bytes": path.stat().st_size,
            }
        )

    df = pd.DataFrame(rows)
    df.to_csv(OUTPUT / "mimic_sha256_verification.csv", index=False, encoding="utf-8")
    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "mimic_root": str(args.mimic_root),
        "listed_files": len(df),
        "verified": int((df["status"] == "verified").sum()),
        "mismatches": int((df["status"] == "mismatch").sum()),
        "missing": int((df["status"] == "missing").sum()),
        "total_bytes_verified": int(df.loc[df["status"] == "verified", "bytes"].sum()),
    }
    with (OUTPUT / "mimic_sha256_summary.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

