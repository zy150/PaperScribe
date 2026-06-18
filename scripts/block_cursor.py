#!/usr/bin/env python3
"""Cursor utility for reading one parsed paper block at a time.

Use with parse_latex_blocks.py output. It keeps a small state file so each
`next` call returns exactly one block and advances the cursor.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def load_blocks(blocks_json: Path) -> list[dict]:
    data = json.loads(blocks_json.read_text(encoding="utf-8"))
    flat = []
    for section_index, section in enumerate(data.get("sections", []), start=1):
        blocks = section.get("blocks", [])
        for block_index, block in enumerate(blocks, start=1):
            flat.append({
                "global_index": len(flat) + 1,
                "section_index": section_index,
                "section_title": section.get("title", ""),
                "section_level": section.get("level"),
                "section_file": section.get("file"),
                "section_line": section.get("line"),
                "block_index": block_index,
                "block_count_in_section": len(blocks),
                "word_count": block.get("word_count", 0),
                "source_range": block.get("source_range", {}),
                "paragraphs": block.get("paragraphs", []),
            })
    return flat


def state_path_for(blocks_json: Path, state_path: str | None) -> Path:
    if state_path:
        return Path(state_path).expanduser()
    return blocks_json.with_suffix(blocks_json.suffix + ".cursor.json")


def read_state(path: Path) -> dict:
    if not path.exists():
        return {"next_index": 1}
    return json.loads(path.read_text(encoding="utf-8"))


def write_state(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def render_markdown(block: dict, total: int) -> str:
    lines = [
        f"# BLOCK {block['global_index']} / {total}",
        "",
        f"section_index: {block['section_index']}",
        f"section_title: {block['section_title']}",
        f"section_level: {block['section_level']}",
        f"block_index_in_section: {block['block_index']} / {block['block_count_in_section']}",
        f"word_count: {block['word_count']}",
        f"source_range: {block['source_range']}",
        "",
        "## raw_latex",
        "",
    ]
    for index, paragraph in enumerate(block.get("paragraphs", []), start=1):
        lines.append(f"### paragraph {index}")
        lines.append("")
        lines.append(paragraph.get("raw_latex", ""))
        lines.append("")
    lines.extend([
        "## required_output_format",
        "",
        "1. If this is the first block of a section, write the mapped Markdown heading.",
        "2. Translate the raw_latex above closely into Chinese. Do not add a `译文` heading.",
        "3. Preserve formulas and math commands.",
        "4. Remove citation commands/parenthetical citations.",
        "5. End with the styled HTML summary block.",
    ])
    return "\n".join(lines).rstrip() + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Read one parsed paper block at a time")
    parser.add_argument("blocks_json")
    parser.add_argument("command", choices=["status", "next", "peek", "reset", "get"])
    parser.add_argument("--state", help="Cursor state path; defaults to <blocks_json>.cursor.json")
    parser.add_argument("--index", type=int, help="1-based global block index for get")
    parser.add_argument("--output", help="Write selected block markdown to file")
    args = parser.parse_args()

    blocks_json = Path(args.blocks_json).expanduser().resolve()
    blocks = load_blocks(blocks_json)
    state_path = state_path_for(blocks_json, args.state)
    state = read_state(state_path)

    if args.command == "reset":
        state = {"next_index": 1}
        write_state(state_path, state)
        print(json.dumps({"state": str(state_path), "next_index": 1, "total_blocks": len(blocks)}, ensure_ascii=False, indent=2))
        return

    if args.command == "status":
        print(json.dumps({"state": str(state_path), "next_index": state.get("next_index", 1), "total_blocks": len(blocks), "remaining": max(0, len(blocks) - state.get("next_index", 1) + 1)}, ensure_ascii=False, indent=2))
        return

    if args.command == "get":
        if not args.index:
            raise SystemExit("--index is required for get")
        selected_index = args.index
        advance = False
    else:
        selected_index = int(state.get("next_index", 1))
        advance = args.command == "next"

    if selected_index < 1 or selected_index > len(blocks):
        print(json.dumps({"done": True, "selected_index": selected_index, "total_blocks": len(blocks)}, ensure_ascii=False, indent=2))
        return

    block = blocks[selected_index - 1]
    rendered = render_markdown(block, len(blocks))
    if args.output:
        output = Path(args.output).expanduser()
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered, encoding="utf-8")
        print(json.dumps({"output": str(output), "block": selected_index, "total_blocks": len(blocks)}, ensure_ascii=False, indent=2))
    else:
        print(rendered, end="")

    if advance:
        state["next_index"] = selected_index + 1
        write_state(state_path, state)


if __name__ == "__main__":
    main()
