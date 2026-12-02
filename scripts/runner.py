"""
Unified CLI pipeline runner with timestamped file + console logging.

Usage:
    python scripts/runner.py --list
    python scripts/runner.py P01
    python scripts/runner.py --all
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PIPELINES_DIR = PROJECT_ROOT / "src" / "pipelines"
LOGS_DIR = PROJECT_ROOT / "logs"


def list_pipelines() -> list[Path]:
    return [
        p
        for p in sorted(PIPELINES_DIR.glob("*.py"))
        if p.name != "__init__.py"
    ]


def extract_code(path: Path) -> str:
    match = re.match(r"^([A-Za-z]\d+)", path.name)
    return match.group(1).upper() if match else path.stem.upper()


def resolve_pipeline(target: str) -> Path:
    direct = Path(target)
    if not direct.is_absolute():
        direct = (PROJECT_ROOT / target).resolve()
    if direct.is_file():
        return direct

    key = target.strip().upper()
    matches = [p for p in list_pipelines() if extract_code(p) == key or key in p.name.upper()]
    if len(matches) == 1:
        return matches[0]
    raise SystemExit(f"Could not uniquely resolve pipeline '{target}'. Use --list to inspect available pipelines.")


def execute_pipeline(script: Path) -> int:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = LOGS_DIR / f"{script.stem}_{ts}.log"

    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"

    print(f"=== Running {script.relative_to(PROJECT_ROOT)} (log: {log_path.name}) ===")
    with log_path.open("w", encoding="utf-8") as lf:
        proc = subprocess.Popen(
            [sys.executable, "-u", str(script)],
            cwd=str(PROJECT_ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
        )
        assert proc.stdout is not None
        for line in proc.stdout:
            sys.stdout.write(line)
            lf.write(line)
        rc = proc.wait()
    print(f"=== Finished {script.stem} | ExitCode={rc} ===\n")
    return rc


def main() -> None:
    parser = argparse.ArgumentParser(description="Automated ETL Reporting Framework Runner")
    parser.add_argument("target", nargs="?", help="Pipeline code (e.g., P01) or script path")
    parser.add_argument("--list", action="store_true", help="List available pipelines")
    parser.add_argument("--all", action="store_true", help="Execute all pipelines sequentially")
    args = parser.parse_args()

    if args.list:
        for p in list_pipelines():
            print(f"  [{extract_code(p)}] {p.relative_to(PROJECT_ROOT)}")
        return

    if args.all:
        exit_codes = [execute_pipeline(p) for p in list_pipelines()]
        sys.exit(max(exit_codes, default=0))

    if not args.target:
        parser.print_help()
        sys.exit(1)

    sys.exit(execute_pipeline(resolve_pipeline(args.target)))


if __name__ == "__main__":
    main()
