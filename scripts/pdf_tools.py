#!/usr/bin/env python3
"""Small PDF utilities for paper-scribe.

This script intentionally provides mechanical extraction/rendering only. The model
must still decide what content belongs in the final note.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import fitz


def inspect_pdf(pdf_path: Path, min_chars_per_page: int = 80) -> dict:
    doc = fitz.open(pdf_path)
    pages = []
    total_chars = 0
    sparse_pages = 0
    for index, page in enumerate(doc, start=1):
        text = page.get_text("text") or ""
        chars = len(text.strip())
        total_chars += chars
        if chars < min_chars_per_page:
            sparse_pages += 1
        pages.append({"page": index, "text_chars": chars})
    return {
        "pdf_path": str(pdf_path.resolve()),
        "page_count": doc.page_count,
        "total_text_chars": total_chars,
        "sparse_pages": sparse_pages,
        "likely_scanned_or_image_pdf": doc.page_count > 0 and sparse_pages / doc.page_count > 0.8,
        "pages": pages,
    }


def extract_text(pdf_path: Path, output: Path) -> None:
    doc = fitz.open(pdf_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    chunks = []
    for index, page in enumerate(doc, start=1):
        chunks.append(f"\n\n--- Page {index} ---\n\n")
        chunks.append(page.get_text("text") or "")
    output.write_text("".join(chunks), encoding="utf-8")


def render_pages(pdf_path: Path, output_dir: Path, dpi: int = 180) -> list[str]:
    doc = fitz.open(pdf_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    zoom = dpi / 72
    matrix = fitz.Matrix(zoom, zoom)
    paths = []
    for index, page in enumerate(doc, start=1):
        pixmap = page.get_pixmap(matrix=matrix, alpha=False)
        path = output_dir / f"page-{index:03d}.png"
        pixmap.save(path)
        paths.append(str(path.resolve()))
    return paths


def extract_images(pdf_path: Path, output_dir: Path) -> list[dict]:
    doc = fitz.open(pdf_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    results = []
    counter = 0
    seen = set()
    for page_index, page in enumerate(doc, start=1):
        for image in page.get_images(full=True):
            xref = image[0]
            if xref in seen:
                continue
            seen.add(xref)
            counter += 1
            data = doc.extract_image(xref)
            ext = data.get("ext", "png")
            path = output_dir / f"embedded-{counter:03d}.{ext}"
            path.write_bytes(data["image"])
            results.append({"page": page_index, "xref": xref, "path": str(path.resolve()), "width": data.get("width"), "height": data.get("height")})
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="PDF utilities for paper-scribe")
    subparsers = parser.add_subparsers(dest="command", required=True)

    inspect_parser = subparsers.add_parser("inspect")
    inspect_parser.add_argument("pdf")

    text_parser = subparsers.add_parser("text")
    text_parser.add_argument("pdf")
    text_parser.add_argument("--output", required=True)

    render_parser = subparsers.add_parser("render-pages")
    render_parser.add_argument("pdf")
    render_parser.add_argument("--output-dir", required=True)
    render_parser.add_argument("--dpi", type=int, default=180)

    images_parser = subparsers.add_parser("extract-images")
    images_parser.add_argument("pdf")
    images_parser.add_argument("--output-dir", required=True)

    args = parser.parse_args()
    pdf = Path(args.pdf).expanduser()

    if args.command == "inspect":
        result = inspect_pdf(pdf)
    elif args.command == "text":
        extract_text(pdf, Path(args.output).expanduser())
        result = {"output": str(Path(args.output).expanduser().resolve())}
    elif args.command == "render-pages":
        result = {"pages": render_pages(pdf, Path(args.output_dir).expanduser(), args.dpi)}
    else:
        result = {"images": extract_images(pdf, Path(args.output_dir).expanduser())}

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
