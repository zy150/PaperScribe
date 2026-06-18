#!/usr/bin/env python3
"""Check paper-scribe runtime dependencies and local config."""

from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import sys
from pathlib import Path

REQUIRED_MODULES = {
    "fitz": "pymupdf",
    "PIL": "pillow",
    "bs4": "beautifulsoup4",
    "lxml": "lxml",
    "requests": "requests",
    "pypdf": "pypdf",
}
OPTIONAL_COMMANDS = ["pdftotext", "pdfimages", "pdftoppm", "pdfinfo"]
REQUIRED_CONFIG_KEYS = ["note_output_dir", "pdf_download_dir"]


def load_config(skill_dir: Path) -> tuple[dict, list[str]]:
    config_path = skill_dir / "config.local.json"
    if not config_path.exists():
        return {}, [f"Missing {config_path}. Copy config.example.json to config.local.json and fill it."]
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {}, [f"Invalid JSON in {config_path}: {exc}"]
    errors = []
    for key in REQUIRED_CONFIG_KEYS:
        value = str(config.get(key, "")).strip()
        if not value:
            errors.append(f"Missing required config key: {key}")
        elif not Path(value).expanduser().exists():
            errors.append(f"Configured path does not exist for {key}: {value}")
    assets_dir = str(config.get("assets_dir", "")).strip()
    if assets_dir and not Path(assets_dir).expanduser().exists():
        errors.append(f"Configured assets_dir does not exist: {assets_dir}")

    warnings = []
    zotero_db = str(config.get("zotero_db", "")).strip()
    zotero_storage = str(config.get("zotero_storage", "")).strip()
    if zotero_db or zotero_storage:
        if not zotero_db or not Path(zotero_db).expanduser().exists():
            warnings.append(f"Zotero DB not found or not configured: {zotero_db or '(empty)'}")
        if not zotero_storage or not Path(zotero_storage).expanduser().exists():
            warnings.append(f"Zotero storage not found or not configured: {zotero_storage or '(empty)'}")
    else:
        warnings.append("Zotero paths are empty; Zotero lookup is disabled until configured or auto-detected by init_config.py.")
    config["_warnings"] = warnings
    return config, errors


def main() -> None:
    parser = argparse.ArgumentParser(description="Check paper-scribe environment")
    parser.add_argument("--skill-dir", default=str(Path(__file__).resolve().parents[1]))
    args = parser.parse_args()
    skill_dir = Path(args.skill_dir).expanduser().resolve()

    missing_modules = [package for module, package in REQUIRED_MODULES.items() if importlib.util.find_spec(module) is None]
    optional_commands = {command: shutil.which(command) for command in OPTIONAL_COMMANDS}
    config, config_errors = load_config(skill_dir)
    python_config = config.get("python") or {}

    print("Python dependencies:")
    conda_env_name = str(python_config.get("conda_env_name", "")).strip()
    python_executable = str(python_config.get("executable", "")).strip()
    print(f"  Current executable: {sys.executable}")
    if conda_env_name:
        print(f"  Configured Conda env: {conda_env_name}")
    if python_executable:
        print(f"  Configured Python executable: {python_executable}")
        if not Path(python_executable).expanduser().exists():
            print("  WARN: configured Python executable does not exist")
    if missing_modules:
        print("  Missing: " + ", ".join(missing_modules))
        print("  Install: pip install " + " ".join(sorted(set(missing_modules))))
    else:
        print("  OK")

    print("Optional Poppler commands:")
    for command, path in optional_commands.items():
        print(f"  {command}: {path or 'not found'}")

    print("Config:")
    if config_errors:
        for error in config_errors:
            print(f"  ERROR: {error}")
        raise SystemExit(1)
    print("  OK")
    for warning in config.get("_warnings", []):
        print(f"  WARN: {warning}")


if __name__ == "__main__":
    main()
