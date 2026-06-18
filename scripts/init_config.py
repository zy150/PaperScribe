#!/usr/bin/env python3
"""Initialize paper-scribe config.local.json.

Creates config.local.json, asks for the two required directories, and lets the
user choose how to configure Zotero: skip, auto-detect, or manually provide paths.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path


def skill_dir_from_script() -> Path:
    return Path(__file__).resolve().parents[1]


def candidate_zotero_dirs() -> list[Path]:
    home = Path.home()
    candidates = [
        home / "Zotero",
        home / "Documents" / "Zotero",
        home / "Library" / "Application Support" / "Zotero",
    ]
    appdata = os.environ.get("APPDATA")
    if appdata:
        candidates.append(Path(appdata) / "Zotero" / "Zotero" / "Profiles")
    return candidates


def detect_zotero() -> tuple[str, str]:
    for base in candidate_zotero_dirs():
        direct_db = base / "zotero.sqlite"
        direct_storage = base / "storage"
        if direct_db.exists() and direct_storage.exists():
            return str(direct_db), str(direct_storage)

        if base.exists() and base.name == "Profiles":
            for profile in base.glob("*"):
                db = profile / "zotero.sqlite"
                storage = profile / "storage"
                if db.exists() and storage.exists():
                    return str(db), str(storage)

    return "", ""


def prompt_path(label: str, default: str = "", create_allowed: bool = True, required: bool = True) -> str:
    suffix = f" [{default}]" if default else ""
    while True:
        value = input(f"{label}{suffix}: ").strip() or default
        if not value:
            if required:
                print("  This path is required.")
                continue
            return ""
        path = Path(value).expanduser()
        if create_allowed and not path.exists():
            create = input(f"  Create if missing? {path} [Y/n]: ").strip().lower()
            if create in {"", "y", "yes"}:
                path.mkdir(parents=True, exist_ok=True)
        if path.exists() and path.is_dir():
            return str(path.resolve())
        print("  Directory does not exist. Please enter a valid directory.")


def prompt_existing_file(label: str, default: str = "", required: bool = False) -> str:
    suffix = f" [{default}]" if default else ""
    while True:
        value = input(f"{label}{suffix}: ").strip() or default
        if not value:
            if required:
                print("  This file path is required.")
                continue
            return ""
        path = Path(value).expanduser()
        if path.exists() and path.is_file():
            return str(path.resolve())
        print("  File does not exist. Leave empty to skip Zotero or enter a valid file path.")
        if not required:
            retry = input("  Try again? [Y/n]: ").strip().lower()
            if retry in {"n", "no"}:
                return ""


def prompt_existing_dir(label: str, default: str = "", required: bool = False) -> str:
    return prompt_path(label, default=default, create_allowed=False, required=required)


def choose_zotero_interactive() -> tuple[str, str]:
    print("\nZotero setup:")
    print("  1) Skip Zotero for now")
    print("  2) Auto-detect default Zotero paths")
    print("  3) Manually enter Zotero paths")
    choice = input("Choose Zotero setup [2]: ").strip() or "2"

    if choice == "1":
        return "", ""
    if choice == "2":
        detected_db, detected_storage = detect_zotero()
        if detected_db and detected_storage:
            print(f"  Detected Zotero DB: {detected_db}")
            print(f"  Detected Zotero storage: {detected_storage}")
            accept = input("  Use these paths? [Y/n]: ").strip().lower()
            if accept in {"", "y", "yes"}:
                return detected_db, detected_storage
            print("  Falling back to manual entry.")
        else:
            print("  Zotero was not detected. You can enter paths manually or leave empty.")
    elif choice != "3":
        print("  Unknown choice; skipping Zotero.")
        return "", ""

    db = prompt_existing_file("Zotero database path (zotero.sqlite, empty to skip)", required=False)
    if not db:
        return "", ""
    storage = prompt_existing_dir("Zotero storage directory", required=False)
    if not storage:
        print("  Zotero storage was not set; Zotero lookup will be disabled until both paths are valid.")
        return db, ""
    return db, storage


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialize paper-scribe config.local.json")
    parser.add_argument("--skill-dir", default=str(skill_dir_from_script()))
    parser.add_argument("--note-output-dir", help="Obsidian note output directory")
    parser.add_argument("--pdf-download-dir", help="Directory for downloaded arXiv PDFs")
    parser.add_argument("--conda-env-name", help="Optional Conda environment name used by the agent, for example env_3.10")
    parser.add_argument("--python-executable", help="Optional explicit Python executable path")
    parser.add_argument("--zotero-mode", choices=["skip", "auto", "manual"], help="Zotero setup mode")
    parser.add_argument("--zotero-db", help="Manual path to zotero.sqlite")
    parser.add_argument("--zotero-storage", help="Manual path to Zotero storage directory")
    parser.add_argument("--force", action="store_true", help="Overwrite existing config.local.json")
    args = parser.parse_args()

    skill_dir = Path(args.skill_dir).expanduser().resolve()
    example_path = skill_dir / "config.example.json"
    local_path = skill_dir / "config.local.json"

    if local_path.exists() and not args.force:
        print(f"Config already exists: {local_path}")
        print("Use --force to overwrite it.")
        return

    config = json.loads(example_path.read_text(encoding="utf-8"))

    note_output_dir = args.note_output_dir or prompt_path("Obsidian note output directory")
    pdf_download_dir = args.pdf_download_dir or prompt_path("PDF download directory")
    conda_env_name = args.conda_env_name
    python_executable = args.python_executable

    if conda_env_name is None and python_executable is None:
        print("\nPython setup:")
        print("  Leave empty if the default python command is the environment Codex/Claude should use.")
        conda_env_name = input("Conda environment name, e.g. env_3.10 (optional): ").strip()
        if not conda_env_name:
            python_executable = input("Python executable path (optional): ").strip()

    if args.zotero_mode == "skip":
        zotero_db, zotero_storage = "", ""
    elif args.zotero_mode == "auto":
        zotero_db, zotero_storage = detect_zotero()
    elif args.zotero_mode == "manual":
        zotero_db = args.zotero_db or prompt_existing_file("Zotero database path (zotero.sqlite)", required=False)
        zotero_storage = args.zotero_storage or prompt_existing_dir("Zotero storage directory", required=False)
    else:
        zotero_db, zotero_storage = choose_zotero_interactive()

    config["note_output_dir"] = note_output_dir
    config["pdf_download_dir"] = pdf_download_dir
    config["assets_dir"] = config.get("assets_dir", "") or ""
    config.setdefault("python", {})
    config["python"]["conda_env_name"] = conda_env_name or ""
    config["python"]["executable"] = python_executable or ""
    config["zotero_db"] = zotero_db or ""
    config["zotero_storage"] = zotero_storage or ""

    local_path.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\nWrote {local_path}")
    if config["zotero_db"] and config["zotero_storage"]:
        print(f"Zotero DB: {config['zotero_db']}")
        print(f"Zotero storage: {config['zotero_storage']}")
    elif config["zotero_db"] or config["zotero_storage"]:
        print("Zotero paths are incomplete. Zotero lookup will fail until both zotero_db and zotero_storage are valid.")
    else:
        print("Zotero skipped. Local PDF and arXiv workflows still work.")


if __name__ == "__main__":
    main()
