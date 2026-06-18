#!/usr/bin/env python3
"""Download arXiv PDFs and optional source bundles."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlparse

import requests

ARXIV_RE = re.compile(r"(?P<id>(?:\d{4}\.\d{4,5})(?:v\d+)?|[a-z\-]+(?:\.[A-Z]{2})?/\d{7}(?:v\d+)?)", re.I)


def skill_dir_from_script() -> Path:
    return Path(__file__).resolve().parents[1]


def load_config(skill_dir: Path) -> dict:
    config_path = skill_dir / "config.local.json"
    if not config_path.exists():
        return {}
    return json.loads(config_path.read_text(encoding="utf-8"))


def proxies_from_config(config: dict) -> dict | None:
    network = config.get("network") or {}
    if not network.get("use_proxy"):
        return None
    proxies = {}
    if network.get("http_proxy"):
        proxies["http"] = network["http_proxy"]
    if network.get("https_proxy"):
        proxies["https"] = network["https_proxy"]
    return proxies or None


def extract_arxiv_id(value: str) -> str:
    value = value.strip()
    parsed = urlparse(value)
    if parsed.netloc.endswith("arxiv.org"):
        parts = [part for part in parsed.path.split("/") if part]
        if len(parts) >= 2 and parts[0] in {"abs", "pdf", "html", "e-print", "src"}:
            return parts[1].removesuffix(".pdf")
    match = ARXIV_RE.search(value)
    if not match:
        raise ValueError(f"Could not extract arXiv ID from: {value}")
    return match.group("id").removesuffix(".pdf")


def download(url: str, output: Path, *, timeout: int, proxies: dict | None) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(url, stream=True, timeout=timeout, proxies=proxies) as response:
        response.raise_for_status()
        with output.open("wb") as file:
            for chunk in response.iter_content(chunk_size=1024 * 256):
                if chunk:
                    file.write(chunk)


def main() -> None:
    parser = argparse.ArgumentParser(description="Download arXiv PDF/source")
    parser.add_argument("arxiv", help="arXiv URL or ID")
    parser.add_argument("--pdf-dir", required=True, help="Directory to save PDFs")
    parser.add_argument("--source-dir", help="Directory to save source tarballs")
    parser.add_argument("--source", action="store_true", help="Also download e-print/source tarball")
    parser.add_argument("--skill-dir", default=str(skill_dir_from_script()), help="Skill directory containing config.local.json")
    parser.add_argument("--timeout", type=int, default=60, help="PDF download timeout in seconds")
    parser.add_argument("--source-timeout", type=int, help="Source download timeout in seconds")
    args = parser.parse_args()

    config = load_config(Path(args.skill_dir).expanduser().resolve())
    network = config.get("network") or {}
    proxies = proxies_from_config(config)
    source_timeout = args.source_timeout or int(network.get("source_timeout_seconds") or args.timeout)

    arxiv_id = extract_arxiv_id(args.arxiv)
    canonical_abs = f"https://arxiv.org/abs/{arxiv_id}"
    pdf_url = f"https://arxiv.org/pdf/{arxiv_id}"
    pdf_path = Path(args.pdf_dir).expanduser() / f"{arxiv_id}.pdf"
    download(pdf_url, pdf_path, timeout=args.timeout, proxies=proxies)

    result = {
        "arxiv_id": arxiv_id,
        "arxiv_url": canonical_abs,
        "pdf_url": pdf_url,
        "pdf_path": str(pdf_path.resolve()),
        "proxy_enabled": bool(proxies),
    }

    if args.source:
        source_dir = Path(args.source_dir or args.pdf_dir).expanduser()
        source_path = source_dir / f"{arxiv_id}.tar"
        try:
            download(f"https://arxiv.org/e-print/{arxiv_id}", source_path, timeout=source_timeout, proxies=proxies)
            result["source_path"] = str(source_path.resolve())
        except Exception as exc:
            result["source_error"] = str(exc)
            result["source_warning"] = "Source download failed or timed out; continue with PDF-only reading."

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
