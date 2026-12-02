"""Incrementally generates Windows Task Scheduler .bat launchers for all pipelines."""

from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PIPELINES_DIR = PROJECT_ROOT / "src" / "pipelines"
BATS_DIR = PROJECT_ROOT / "bats" / "pipelines"

TEMPLATE = """@echo off
chcp 65001 >nul
setlocal
call "%~dp0..\\run_pipeline.bat" "{code}" %*
exit /b %ERRORLEVEL%
"""


def generate() -> None:
    BATS_DIR.mkdir(parents=True, exist_ok=True)
    expected: set[Path] = set()
    for py_file in sorted(PIPELINES_DIR.glob("*.py")):
        if py_file.name == "__init__.py":
            continue
        code = py_file.stem.split("_")[0].upper()
        bat_path = BATS_DIR / f"{py_file.stem}.bat"
        expected.add(bat_path.resolve())
        content = TEMPLATE.format(code=code).replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8")
        if not bat_path.exists() or bat_path.read_bytes() != content:
            bat_path.write_bytes(content)

    for existing in BATS_DIR.glob("*.bat"):
        if existing.resolve() not in expected:
            existing.unlink()

    print(f"Synchronized {len(expected)} launcher(s) in {BATS_DIR.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    generate()
