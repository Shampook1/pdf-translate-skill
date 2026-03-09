#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
from pathlib import Path


def known_engine_locations(engine: str) -> list[Path]:
    local_appdata = os.environ.get("LOCALAPPDATA", "")
    candidates: list[Path] = []
    if local_appdata:
        candidates.append(
            Path(local_appdata) / "Programs" / "MiKTeX" / "miktex" / "bin" / "x64" / f"{engine}.exe"
        )
    return candidates


def choose_engine(requested: str) -> str | None:
    if requested != "auto":
        which_hit = shutil.which(requested)
        if which_hit:
            return which_hit
        for candidate in known_engine_locations(requested):
            if candidate.exists():
                return str(candidate)
        return None

    for engine in ("xelatex", "lualatex", "tectonic", "pdflatex"):
        which_hit = shutil.which(engine)
        if which_hit:
            return which_hit
        for candidate in known_engine_locations(engine):
            if candidate.exists():
                return str(candidate)
    return None


def run_command(command: list[str], log_path: Path, cwd: Path) -> None:
    completed = subprocess.run(
        command,
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    log_path.write_text(
        f"$ {' '.join(command)}\n\nSTDOUT:\n{completed.stdout}\n\nSTDERR:\n{completed.stderr}",
        encoding="utf-8",
    )
    if completed.returncode != 0:
        raise RuntimeError(f"Command failed with exit code {completed.returncode}: {' '.join(command)}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compile a LaTeX project with the best available engine.")
    parser.add_argument("--project-dir", required=True, type=Path, help="Directory containing main.tex.")
    parser.add_argument("--tex-file", default="main.tex", help="Main tex filename. Defaults to main.tex.")
    parser.add_argument(
        "--engine",
        default="auto",
        choices=("auto", "xelatex", "lualatex", "pdflatex", "tectonic"),
        help="LaTeX engine. Defaults to auto.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    project_dir = args.project_dir.resolve()
    tex_file = project_dir / args.tex_file
    if not tex_file.exists():
        raise SystemExit(f"Missing TeX file: {tex_file}")

    engine = choose_engine(args.engine)
    if not engine:
        checked = args.engine if args.engine != "auto" else "xelatex, lualatex, tectonic, pdflatex"
        raise SystemExit(f"No LaTeX engine found. Checked: {checked}")

    build_dir = project_dir / "build"
    logs_dir = build_dir / "logs"
    build_dir.mkdir(parents=True, exist_ok=True)
    logs_dir.mkdir(parents=True, exist_ok=True)

    if engine == "tectonic":
        command = [engine, "--keep-intermediates", "--outdir", str(build_dir), str(tex_file)]
        run_command(command, logs_dir / "tectonic.log", project_dir)
    else:
        base_command = [
            engine,
            "-interaction=nonstopmode",
            "-halt-on-error",
            "-file-line-error",
            "-output-directory",
            str(build_dir),
            str(tex_file),
        ]
        run_command(base_command, logs_dir / f"{engine}-pass1.log", project_dir)
        run_command(base_command, logs_dir / f"{engine}-pass2.log", project_dir)

    pdf_path = build_dir / f"{tex_file.stem}.pdf"
    if not pdf_path.exists():
        raise SystemExit(f"Compilation finished but no PDF was found at {pdf_path}")

    print(f"Built PDF at {pdf_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
