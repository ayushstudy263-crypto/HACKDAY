from __future__ import annotations

import argparse
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STATIC_FILES = (
    "index.html",
    "home.css",
    "app.json",
    "official-projects.json",
    "project-images.json",
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage the dependency-free portal for static hosting.")
    parser.add_argument("--output-dir", default="dist", help="Output directory (default: dist)")
    args = parser.parse_args()

    output = Path(args.output_dir)
    if not output.is_absolute():
        output = ROOT / output
    output = output.resolve()
    try:
        output.relative_to(ROOT)
    except ValueError as exc:
        raise ValueError("The static-site output directory must be inside the project.") from exc
    if output == ROOT:
        raise ValueError("The project root cannot be used as the output directory.")
    asset_source = (ROOT / "assets").resolve()
    if output == asset_source or asset_source in output.parents:
        raise ValueError("The static-site output directory cannot be inside the source assets.")
    if output.relative_to(ROOT).parts[0] in {
        ".git",
        ".venv",
        ".vercel",
        ".github",
        "backend",
        "docs",
        "open-source",
        "portal",
        "supabase",
        "tools",
    }:
        raise ValueError("The static-site output directory cannot be inside a source or configuration folder.")

    output.mkdir(parents=True, exist_ok=True)
    for filename in STATIC_FILES:
        shutil.copy2(ROOT / filename, output / filename)
    shutil.copytree(ROOT / "assets", output / "assets", dirs_exist_ok=True)
    print(f"Static site staged in {output}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError) as error:
        raise SystemExit(f"Static-site build failed: {error}")
