#!/usr/bin/env python3
"""Parse arXiv LaTeX source into translation blocks for paper-scribe.

This is intentionally conservative: it expands \input/\include from main.tex,
finds section-like commands, strips common environments, and groups natural
paragraphs without splitting paragraphs.
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, asdict
from pathlib import Path

SECTION_LEVELS = {
    "section": 2,
    "subsection": 3,
    "subsubsection": 4,
    "paragraph": 5,
    "subparagraph": 6,
}
SECTION_RE = re.compile(r"\\(section|subsection|subsubsection|paragraph|subparagraph)\*?\s*\{")
INPUT_RE = re.compile(r"\\(?:input|include)\s*\{([^{}]+)\}")
BEGIN_DOC_RE = re.compile(r"\\begin\{document\}")
BIB_RE = re.compile(r"\\(?:bibliography|bibliographystyle|begin\{thebibliography\}|printbibliography)\b")
APPENDIX_RE = re.compile(r"\\appendix\b")
CAPTION_RE = re.compile(r"\\caption(?:\[[^\]]*\])?\s*\{")
INCLUDEGRAPHICS_RE = re.compile(r"\\includegraphics(?:\[[^\]]*\])?\s*\{([^{}]+)\}")
LABEL_RE = re.compile(r"\\label\s*\{([^{}]+)\}")
REF_RE = re.compile(r"\\(?:ref|autoref|cref|Cref)\s*\{([^{}]+)\}")
CITE_RE = re.compile(r"~?\\cite\w*\s*(?:\[[^\]]*\]){0,2}\s*\{[^{}]*\}")
COMMENT_RE = re.compile(r"(?<!\\)%.*")

SKIP_ENVIRONMENTS = {
    "figure", "figure*", "table", "table*", "algorithm", "algorithm*",
    "tabular", "tabular*", "tabularx", "thebibliography"
}


@dataclass
class SourceLine:
    file: str
    line: int
    text: str


@dataclass
class Heading:
    command: str
    level: int
    title: str
    file: str
    line: int
    index: int


@dataclass
class Figure:
    label: str | None
    path: str | None
    caption: str | None
    file: str
    line: int


def read_balanced(text: str, open_brace_index: int) -> tuple[str, int]:
    assert text[open_brace_index] == "{"
    depth = 0
    out = []
    i = open_brace_index
    while i < len(text):
        char = text[i]
        if char == "\\":
            if depth > 0:
                out.append(char)
            i += 1
            if i < len(text) and depth > 0:
                out.append(text[i])
        elif char == "{":
            depth += 1
            if depth > 1:
                out.append(char)
        elif char == "}":
            depth -= 1
            if depth == 0:
                return "".join(out), i + 1
            out.append(char)
        else:
            if depth > 0:
                out.append(char)
        i += 1
    return "".join(out), i


def strip_comments(line: str) -> str:
    return COMMENT_RE.sub("", line).rstrip()


def resolve_tex_path(root: Path, current: Path, target: str) -> Path:
    target_path = Path(target)
    if target_path.suffix == "":
        target_path = target_path.with_suffix(".tex")
    candidates = [current.parent / target_path, root / target_path]
    for candidate in candidates:
        if candidate.exists():
            return candidate.resolve()
    return (current.parent / target_path).resolve()


def expand_file(path: Path, root: Path, seen: set[Path]) -> list[SourceLine]:
    path = path.resolve()
    if path in seen or not path.exists():
        return []
    seen.add(path)
    result: list[SourceLine] = []
    for line_no, raw in enumerate(path.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
        line = strip_comments(raw)
        match = INPUT_RE.search(line)
        if match:
            child = resolve_tex_path(root, path, match.group(1))
            result.extend(expand_file(child, root, seen))
        else:
            result.append(SourceLine(str(path.relative_to(root)), line_no, line))
    return result


def latex_to_plain(text: str) -> str:
    text = CITE_RE.sub("", text)
    text = text.replace("~", " ")
    replacements = {
        r"\textbf": "", r"\emph": "", r"\textit": "", r"\texttt": "",
        r"\url": "", r"\href": "", r"\text": "\\text",
        r"\&": "&", r"\%": "%", r"\_": "_",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    text = re.sub(r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])?", "", text)
    text = text.replace("{", "").replace("}", "")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def split_paragraphs(lines: list[SourceLine]) -> list[dict]:
    paragraphs = []
    current: list[SourceLine] = []
    in_skip_env = 0
    display_math = False

    def flush() -> None:
        nonlocal current
        if not current:
            return
        raw = "\n".join(line.text for line in current).strip()
        current = []
        if not raw:
            return
        plain = latex_to_plain(raw)
        if plain or "\\[" in raw or "\\begin{equation" in raw or "$$" in raw:
            words = re.findall(r"[A-Za-z]+(?:[-'][A-Za-z]+)?", plain)
            paragraphs.append({
                "file": current_file,
                "start_line": start_line,
                "end_line": end_line,
                "raw_latex": raw,
                "plain_text": plain,
                "word_count": len(words),
                "refs": REF_RE.findall(raw),
            })

    current_file = ""
    start_line = 0
    end_line = 0
    for line in lines:
        stripped = line.text.strip()
        begin_match = re.match(r"\\begin\{([^{}]+)\}", stripped)
        end_match = re.match(r"\\end\{([^{}]+)\}", stripped)
        if begin_match and begin_match.group(1) in SKIP_ENVIRONMENTS:
            flush()
            in_skip_env += 1
            continue
        if end_match and in_skip_env and end_match.group(1) in SKIP_ENVIRONMENTS:
            in_skip_env -= 1
            continue
        if in_skip_env:
            continue
        if not stripped:
            flush()
            continue
        if SECTION_RE.search(stripped) or BIB_RE.search(stripped) or APPENDIX_RE.search(stripped):
            flush()
            continue
        if stripped.startswith("\\label"):
            continue
        if not current:
            current_file = line.file
            start_line = line.line
        end_line = line.line
        current.append(line)
    flush()
    return paragraphs


def group_blocks(paragraphs: list[dict], max_paragraphs: int, continue_below_words: int, stop_at_words: int) -> list[dict]:
    blocks = []
    current = []
    words = 0

    def flush() -> None:
        nonlocal current, words
        if not current:
            return
        blocks.append({
            "paragraphs": current,
            "word_count": words,
            "source_range": {
                "file": current[0]["file"],
                "start_line": current[0]["start_line"],
                "end_line": current[-1]["end_line"],
            },
        })
        current = []
        words = 0

    for paragraph in paragraphs:
        if current and (len(current) >= max_paragraphs or words >= stop_at_words):
            flush()
        current.append(paragraph)
        words += paragraph["word_count"]
        if len(current) >= max_paragraphs or words >= stop_at_words:
            flush()
        elif words >= continue_below_words:
            flush()
    flush()
    return blocks


def parse_headings(lines: list[SourceLine]) -> list[Heading]:
    headings = []
    in_body = False
    for index, line in enumerate(lines):
        if BEGIN_DOC_RE.search(line.text):
            in_body = True
        if not in_body and line.file == "main.tex":
            continue
        if BIB_RE.search(line.text) or APPENDIX_RE.search(line.text):
            break
        match = SECTION_RE.search(line.text)
        if not match:
            continue
        command = match.group(1)
        brace_index = line.text.find("{", match.end() - 1)
        title, _ = read_balanced(line.text, brace_index)
        headings.append(Heading(command, SECTION_LEVELS[command], latex_to_plain(title), line.file, line.line, index))
    return headings


def parse_figures(lines: list[SourceLine]) -> list[Figure]:
    figures = []
    env_lines: list[SourceLine] = []
    in_figure = False
    for line in lines:
        if "\\begin{figure" in line.text or "\\begin{table" in line.text or "\\begin{algorithm" in line.text:
            in_figure = True
            env_lines = [line]
            continue
        if in_figure:
            env_lines.append(line)
            if "\\end{figure" in line.text or "\\end{table" in line.text or "\\end{algorithm" in line.text:
                text = "\n".join(x.text for x in env_lines)
                path_match = INCLUDEGRAPHICS_RE.search(text)
                label_match = LABEL_RE.search(text)
                caption = None
                cap_match = CAPTION_RE.search(text)
                if cap_match:
                    brace_index = text.find("{", cap_match.end() - 1)
                    caption, _ = read_balanced(text, brace_index)
                    caption = latex_to_plain(caption)
                figures.append(Figure(
                    label_match.group(1) if label_match else None,
                    path_match.group(1) if path_match else None,
                    caption,
                    env_lines[0].file,
                    env_lines[0].line,
                ))
                in_figure = False
    return figures


def main() -> None:
    parser = argparse.ArgumentParser(description="Parse LaTeX source into translation blocks")
    parser.add_argument("source_dir")
    parser.add_argument("--main", default="main.tex")
    parser.add_argument("--max-paragraphs", type=int, default=3)
    parser.add_argument("--continue-below-words", type=int, default=270)
    parser.add_argument("--stop-at-words", type=int, default=450)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    root = Path(args.source_dir).expanduser().resolve()
    lines = expand_file(root / args.main, root, set())
    headings = parse_headings(lines)
    figures = parse_figures(lines)

    body_stop = len(lines)
    for index, line in enumerate(lines):
        if BIB_RE.search(line.text) or APPENDIX_RE.search(line.text):
            body_stop = index
            break

    sections = []
    for idx, heading in enumerate(headings):
        next_index = headings[idx + 1].index if idx + 1 < len(headings) else body_stop
        next_index = min(next_index, body_stop)
        if heading.index >= body_stop:
            continue
        section_lines = lines[heading.index + 1:next_index]
        paragraphs = split_paragraphs(section_lines)
        blocks = group_blocks(paragraphs, args.max_paragraphs, args.continue_below_words, args.stop_at_words)
        sections.append({**asdict(heading), "blocks": blocks})

    result = {
        "source_dir": str(root),
        "sections": sections,
        "figures": [asdict(figure) for figure in figures],
    }
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(args.output)
    print(f"sections={len(sections)} blocks={sum(len(s['blocks']) for s in sections)} figures={len(figures)}")


if __name__ == "__main__":
    main()
