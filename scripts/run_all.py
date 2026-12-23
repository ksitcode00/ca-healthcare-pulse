#!/usr/bin/env python3
"""Run the entire California Healthcare Pulse pipeline end-to-end."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STEPS = [
    "scripts/01_ingest_public_data.py",
    "scripts/02_build_warehouse.py",
    "scripts/03_statistical_models.py",
    "scripts/04_build_charts_and_brief.py",
    "scripts/05_export_dashboard_data.py",
]


def main() -> int:
    for step in STEPS:
        print(f"\n========== Running {step} ==========", flush=True)
        proc = subprocess.run([sys.executable, step], cwd=str(ROOT))
        if proc.returncode != 0:
            print(f"Pipeline stopped at {step} (exit {proc.returncode})", file=sys.stderr)
            return proc.returncode
    print("\nPipeline completed successfully.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
